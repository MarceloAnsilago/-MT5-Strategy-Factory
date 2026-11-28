"""End-to-end synthetic capture/catalog flow in exclusive temporary directories."""
from contextlib import closing, redirect_stdout
import io
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from strategy_factory.capture_sfo09 import capture_and_import, capture_attempt, SyntheticAttemptBackend, main
from strategy_factory.local_tester import LocalTesterExecutor
from strategy_factory.results import persist, sha
from strategy_factory.results_sfo09 import collect_sfo09
import test_prepare_profile as fixtures


class CapturingBackend(SyntheticAttemptBackend):
    def __init__(self, mode='valid'):
        self.mode = mode
        self.calls = 0

    def invoke(self, **kwargs):
        self.calls += 1
        if self.mode == 'interrupt':
            raise InterruptedError('synthetic interrupted capture')
        value = super().invoke(**kwargs)
        if self.mode == 'missing_report':
            value['report'] = None
        if self.mode == 'missing_journal':
            value.pop('tester')
        if self.mode == 'wrong_report':
            value['report'] = value['report'].decode('utf-16').replace(kwargs['run_id'],'local_'+'f'*32).encode('utf-16')
        if self.mode == 'wrong_raw_journal':
            value['tester'] = value['tester'].decode('utf-16').replace('value=-2.82','value=-9.99').encode('utf-16')
        self.captured = value
        return value


class SyntheticCaptureIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.OfflineProfileTests('test_no_native_allowlist_change')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root / 'attempts'
        self.root.mkdir()
        self.db = self.fixture.root / 'catalog.sqlite'

    def capture(self, backend):
        return capture_and_import(self.fixture.package, self.fixture.receipt, self.fixture.scenario,
            output_root=self.root, database=self.db, backend=backend)

    def test_capture_import_origins_binary_hash_and_reimport(self):
        backend = CapturingBackend()
        before = {p.name:p.read_bytes() for p in self.fixture.package.iterdir()}
        with patch('subprocess.Popen',side_effect=AssertionError('native')):
            result = self.capture(backend)
        directory = Path(result['run_directory'])
        self.assertEqual(backend.calls,1)
        self.assertEqual(result['run_id'],directory.name)
        self.assertEqual(result['compilation_status'],'review_required')
        self.assertFalse(result['divergence_accepted'])
        self.assertEqual(result['evidence_kind'],'synthetic')
        self.assertEqual((directory/'tester.journal.txt').read_bytes(),backend.captured['tester'])
        self.assertEqual((directory/(directory.name+'.htm')).read_bytes(),backend.captured['report'])
        self.assertEqual((directory/'terminal.journal.txt').read_bytes(),backend.captured['terminal'])
        self.assertEqual((directory/'inputs.set').read_text(),backend.captured['inputs_set'])
        self.assertTrue((directory/'tester.ini').is_file())
        self.assertFalse((directory/'.attempt.pending.json').exists())
        manifest = json.loads((directory/'attempt.json').read_text())
        for name,digest in manifest['artifact_sha256'].items():
            self.assertEqual(sha((directory/name).read_bytes()),digest)
        record = collect_sfo09(directory,package=self.fixture.package,receipt=self.fixture.receipt)
        self.assertEqual(persist(self.db,record)['status'],'already_imported')
        self.assertEqual(record['compilation_status'],'review_required')
        self.assertEqual(record['evidence_kind'],'synthetic')
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM offline_attempts').fetchone()[0],1)
            payload = json.loads(db.execute('SELECT payload_json FROM offline_attempts').fetchone()[0])
            self.assertEqual(payload['ex5_sha256'],self.fixture.binding['ex5_sha256'])
            self.assertEqual(db.execute("SELECT value,artifact_sha256 FROM offline_metrics WHERE source='report' AND name='trades'").fetchone(),
                             (2,sha(backend.captured['report'])))
            self.assertEqual(db.execute("SELECT value,artifact_sha256 FROM offline_metrics WHERE source='telemetry' AND name='deals'").fetchone(),
                             (4,sha(backend.captured['tester'])))
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.fixture.package.iterdir()})

    def test_real_cli_entrypoint_creates_all_import_artifacts(self):
        scenario = self.fixture.root/'scenario.json'
        scenario.write_text(json.dumps(self.fixture.scenario),encoding='utf-8')
        with redirect_stdout(io.StringIO()) as stdout:
            main(['--package',str(self.fixture.package),'--receipt',str(self.fixture.receipt),
                  '--scenario',str(scenario),'--output-root',str(self.root),'--database',str(self.db)])
        result = json.loads(stdout.getvalue())
        self.assertEqual(result['status'],'imported')
        self.assertTrue((Path(result['run_directory'])/'attempt.json').is_file())

    def test_missing_report_no_completion_marker_or_database(self):
        backend = CapturingBackend('missing_report')
        with self.assertRaises(ValueError):
            self.capture(backend)
        directory = next(self.root.iterdir())
        self.assertTrue((directory/'tester.journal.txt').exists())
        self.assertTrue((directory/'tester.ini').exists())
        self.assertFalse((directory/'attempt.json').exists())
        self.assertFalse(self.db.exists())
        self.assertEqual(backend.calls,1)

    def test_wrong_report_preserved_but_not_marked_complete(self):
        backend = CapturingBackend('wrong_report')
        with self.assertRaisesRegex(ValueError,'InpRunId'):
            self.capture(backend)
        directory = next(self.root.iterdir())
        self.assertEqual((directory/(directory.name+'.htm')).read_bytes(),backend.captured['report'])
        self.assertTrue((directory/'.attempt.pending.json').exists())
        self.assertFalse((directory/'attempt.json').exists())
        with self.assertRaises(ValueError):
            collect_sfo09(directory,package=self.fixture.package,receipt=self.fixture.receipt)
        self.assertEqual(backend.calls,1)
        self.assertFalse(self.db.exists())

    def test_missing_journal_still_preserves_returned_html(self):
        backend = CapturingBackend('missing_journal')
        with self.assertRaisesRegex(ValueError,'raw journal missing'):
            self.capture(backend)
        directory = next(self.root.iterdir())
        self.assertEqual((directory/(directory.name+'.htm')).read_bytes(),backend.captured['report'])
        self.assertFalse((directory/'attempt.json').exists())
        self.assertFalse(self.db.exists())

    def test_interrupted_backend_retains_prepared_artifacts_no_retry(self):
        backend = CapturingBackend('interrupt')
        with self.assertRaises(InterruptedError):
            self.capture(backend)
        directory = next(self.root.iterdir())
        self.assertTrue((directory/'inputs.set').exists())
        self.assertTrue((directory/'tester.ini').exists())
        failure = json.loads((directory/'capture_failure.json').read_text())
        self.assertEqual(failure['invocation_count'],1)
        self.assertEqual(failure['evidence_kind'],'synthetic')
        self.assertFalse((directory/'attempt.json').exists())
        self.assertEqual(backend.calls,1)

    def test_interruption_after_raw_write_retains_raw_evidence(self):
        original = LocalTesterExecutor._capture
        def interrupted(*args,**kwargs):
            original(*args,**kwargs)
            raise OSError('synthetic write interruption')
        with patch.object(LocalTesterExecutor,'_capture',side_effect=interrupted):
            with self.assertRaises(OSError):
                self.capture(CapturingBackend())
        directory = next(self.root.iterdir())
        self.assertTrue((directory/(directory.name+'.htm')).exists())
        self.assertFalse((directory/'attempt.json').exists())
        self.assertFalse(self.db.exists())

    def test_evaluated_and_archived_journal_must_match(self):
        with self.assertRaisesRegex(ValueError,'raw tester journal differs'):
            self.capture(CapturingBackend('wrong_raw_journal'))
        self.assertFalse((next(self.root.iterdir())/'attempt.json').exists())

    def test_ini_change_rehashed_is_rejected(self):
        result = self.capture(CapturingBackend())
        directory = Path(result['run_directory'])
        ini = directory/'tester.ini'
        ini.write_text(ini.read_text().replace('Report='+directory.name,'Report=wrong'),encoding='utf-8')
        manifest = json.loads((directory/'attempt.json').read_text())
        manifest['artifact_sha256']['tester.ini'] = sha(ini.read_bytes())
        (directory/'attempt.json').write_text(json.dumps(manifest),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'INI/profile/run mismatch'):
            collect_sfo09(directory,package=self.fixture.package,receipt=self.fixture.receipt)

    def test_native_backend_and_observed_raw_mode_are_blocked(self):
        backend = CapturingBackend()
        backend.simulated = False
        with self.assertRaises(ValueError):
            self.capture(backend)
        self.assertEqual(backend.calls,0)
        self.assertEqual(list(self.root.iterdir()),[])
        with self.assertRaisesRegex(ValueError,'requires_synthetic'):
            LocalTesterExecutor._capture(self.root,dict(terminal='',tester='',report=None,evidence_kind='observed'),preserve_raw=True)

    def test_exclusive_run_id_never_overwrites_existing_directory(self):
        with patch('strategy_factory.capture_sfo09.uuid.uuid4') as uuid:
            uuid.return_value.hex = 'd'*32
            result = self.capture(CapturingBackend())
            with self.assertRaises(FileExistsError):
                self.capture(CapturingBackend())
        self.assertTrue((Path(result['run_directory'])/'attempt.json').exists())
