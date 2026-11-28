"""Synthetic attempts in temporary catalogs; no native execution or reanalysis."""
from contextlib import closing, redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import sqlite3
import unittest

from strategy_factory.results import persist, sha
from strategy_factory.results_sfo09 import collect_sfo09, main
from strategy_factory.telemetry import render_run_set
import test_prepare_profile as profile_fixtures

RUN = profile_fixtures.RUN


class IntegratedResultsTests(unittest.TestCase):
    def setUp(self):
        self.fixture = profile_fixtures.OfflineProfileTests('test_no_native_allowlist_change')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.profile = self.fixture.prepare()
        self.root = self.fixture.root
        self.run = self.make_run(RUN)
        self.db = self.root / 'results.sqlite'

    def make_run(self, rid):
        directory = self.root / rid
        directory.mkdir()
        captured = profile_fixtures.JournalBackend().invoke(inputs_set=render_run_set(rid), run_id=rid,
                                           profile=json.dumps(self.profile))
        p = self.profile
        scenario = p['scenario']
        rows = [('Expert:', Path(p['candidate']['source_file']).stem), ('Symbol:', 'EURUSD'),
                ('Period:', 'M5 (2023.11.01 - 2023.11.02)'), ('Inputs:', 'InpRunId=' + rid),
                ('Total Trades:', '2'), ('Total Deals:', '4'), ('Total Net Profit:', '-2.82')]
        html = '<html><table>' + ''.join('<tr><td>' + k + '</td><td>' + v + '</td></tr>' for k,v in rows) + '</table></html>'
        files = {'inputs.set': render_run_set(rid), 'tester.journal.txt': captured['journal'].encode(),
                 'request.json': json.dumps(scenario).encode(), rid + '.htm': html.encode(),
                 'result.json': json.dumps(dict(run_id=rid, status='simulated', reason='synthetic_fixture', evidence_kind='synthetic')).encode()}
        manifest = dict(schema_version='1.0', artifact_type='sfo09_attempt', run_id=rid,
            evidence_kind='synthetic', package_manifest_sha256=p['package_manifest_sha256'],
            receipt_sha256=p['receipt_sha256'], ex5_sha256=p['ex5']['sha256'],
            candidate_id=p['candidate']['candidate_id'], spec_sha256=p['candidate']['spec_sha256'],
            artifact_sha256={name:sha(data) for name,data in files.items()})
        for name,data in files.items():
            (directory/name).write_bytes(data)
        (directory/'attempt.json').write_text(json.dumps(manifest), encoding='utf-8')
        return directory

    def collect(self, directory=None):
        return collect_sfo09(directory or self.run, package=self.fixture.package, receipt=self.fixture.receipt)

    def rewrite(self, name, text):
        (self.run/name).write_text(text, encoding='utf-8')
        manifest = json.loads((self.run/'attempt.json').read_text())
        manifest['artifact_sha256'][name] = sha((self.run/name).read_bytes())
        (self.run/'attempt.json').write_text(json.dumps(manifest), encoding='utf-8')

    def test_import_query_and_idempotence_without_historical_audit(self):
        before = {p.name:p.read_bytes() for p in self.run.iterdir()}
        record = self.collect()
        self.assertEqual(persist(self.db, record)['status'], 'imported')
        self.assertEqual(persist(self.db, self.collect())['status'], 'already_imported')
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM offline_attempts').fetchone()[0], 1)
            self.assertEqual(dict(db.execute("SELECT name,value FROM offline_metrics WHERE source='report' AND name IN ('trades','deals','net_profit')")), dict(trades=2, deals=4, net_profit=-2.82))
            self.assertEqual(db.execute("SELECT value,availability FROM offline_metrics WHERE source='report' AND name='orders'").fetchone(), (None,'unavailable'))
        self.assertEqual(record['compilation_status'], 'review_required')
        self.assertEqual(record['compilation_exit_code'], 1)
        self.assertEqual(record['reanalysis_status'], 'not_performed')
        self.assertIsNone(record['reanalysis'])
        self.assertFalse(record['native_execution_approved'])
        self.assertEqual(record['candidate_id'], self.profile['candidate']['candidate_id'])
        self.assertEqual(before, {p.name:p.read_bytes() for p in self.run.iterdir()})

    def test_cli_success_and_failure_without_database_creation(self):
        args = ['--run',str(self.run),'--package',str(self.fixture.package),'--receipt',str(self.fixture.receipt),'--database',str(self.db)]
        with redirect_stdout(io.StringIO()) as stdout:
            main(args)
        self.assertIn('imported', stdout.getvalue())
        (self.run/'inputs.set').unlink()
        missing_db = self.root/'missing.sqlite'
        args[-1] = str(missing_db)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(args)
        self.assertFalse(missing_db.exists())

    def test_set_from_another_attempt_even_rehashed(self):
        self.rewrite('inputs.set', 'InpRunId=local_' + 'b'*32 + '\n')
        with self.assertRaises(ValueError):
            self.collect()

    def test_journal_from_another_attempt_even_rehashed(self):
        self.rewrite('tester.journal.txt', (self.run/'tester.journal.txt').read_text().replace(RUN,'local_'+'b'*32))
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            self.collect()

    def test_report_from_another_attempt_even_rehashed(self):
        self.rewrite(RUN+'.htm', (self.run/(RUN+'.htm')).read_text().replace(RUN,'local_'+'b'*32))
        with self.assertRaisesRegex(ValueError, 'InpRunId'):
            self.collect()

    def test_report_duplicate_run_input_or_wrong_context(self):
        original = (self.run/(RUN+'.htm')).read_text()
        for text in (original.replace('</table>','<tr><td>InpRunId='+RUN+'</td></tr></table>'),
                     original.replace('EURUSD','GBPUSD'), original.replace('2023.11.02','2023.11.03')):
            self.rewrite(RUN+'.htm',text)
            with self.assertRaises(ValueError):
                self.collect()

    def test_missing_or_divergent_metrics(self):
        original = (self.run/(RUN+'.htm')).read_text()
        for text in (original.replace('-2.82','-9.99'),original.replace('Total Deals:','Unknown:')):
            self.rewrite(RUN+'.htm',text)
            with self.assertRaisesRegex(ValueError,'metric missing or divergent'):
                self.collect()

    def test_manifest_hash_divergence(self):
        (self.run/'inputs.set').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            self.collect()

    def test_profile_and_scenario_swaps(self):
        self.rewrite('request.json', json.dumps(dict(self.profile['scenario'], deposit=20000)))
        with self.assertRaises(ValueError):
            self.collect()

    def test_conflict_no_overwrite_and_different_run_same_strategy(self):
        persist(self.db,self.collect())
        result = json.loads((self.run/'result.json').read_text())
        result['reason'] = 'changed evidence'
        self.rewrite('result.json',json.dumps(result))
        with self.assertRaisesRegex(ValueError,'conflict'):
            persist(self.db,self.collect())
        other = self.make_run('local_'+'b'*32)
        persist(self.db,self.collect(other))
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM offline_attempts').fetchone()[0],2)
            self.assertEqual(db.execute('SELECT original_reason FROM offline_attempts WHERE run_id=?',(RUN,)).fetchone()[0],'synthetic_fixture')

    def test_zero_explicit_vs_missing_report_metric(self):
        identity = f"candidate={self.profile['candidate']['candidate_id']} run={RUN} spec={self.profile['candidate']['spec_sha256']}"
        journal = '\n'.join(['SFO09 INIT '+identity,
            *[f'SFO09 STAT {identity} name={key} value=0' for key in ('trades','deals','net_profit')],
            f'SFO09 END {identity} requests=0 rejected=0 errors=0 buys=0 sells=0 close_requests=0 closes=0 halted=0'])
        self.rewrite('tester.journal.txt',journal)
        html = (self.run/(RUN+'.htm')).read_text().replace('<td>2</td>','<td>0</td>').replace('<td>4</td>','<td>0</td>').replace('-2.82','0')
        self.rewrite(RUN+'.htm',html)
        record = self.collect()
        self.assertTrue(record['telemetry_assessment']['zero_operations_proven'])
        self.assertEqual(record['report']['metrics']['trades'],0)
        self.rewrite(RUN+'.htm',html.replace('Total Trades:','Unknown:'))
        with self.assertRaises(ValueError):
            self.collect()

    def test_transaction_rollback_after_metric_write_failure(self):
        persist(self.db,self.collect())
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TRIGGER fail_sfo09 BEFORE INSERT ON offline_metrics BEGIN SELECT RAISE(ABORT,'synthetic disk failure'); END")
        other = self.make_run('local_'+'c'*32)
        with self.assertRaises(sqlite3.IntegrityError):
            persist(self.db,self.collect(other))
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM offline_attempts').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT count(*) FROM offline_metrics WHERE run_id=?',('local_'+'c'*32,)).fetchone()[0],0)
