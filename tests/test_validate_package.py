"""Prepared-package validation: temporary artifacts and no native execution."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from strategy_factory.analysis import read_artifact
from strategy_factory.prepare import prepare
from strategy_factory.validate_package import main, validate_package


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / 'MQL5/Experts/MT5StrategyFactory/Generated/g1_ff2190c4549a31aa/spec.json'
SCENARIO = ROOT / 'config/generator/offline_scenario.example.json'


class PackageValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.package = self.root / 'prepared'
        self.manifest = prepare(read_artifact(SPEC), read_artifact(SCENARIO),
                                output_root=self.package)

    def write_manifest(self):
        (self.package / 'manifest.json').write_text(json.dumps(self.manifest), encoding='utf-8')

    def update_payload_hash(self, name):
        self.manifest['artifact_sha256'][name] = hashlib.sha256((self.package / name).read_bytes()).hexdigest()
        self.write_manifest()

    def test_cli_and_api_are_read_only_and_never_admit(self):
        before = {p.name: p.read_bytes() for p in self.package.iterdir()}
        targets = ('subprocess.Popen', 'subprocess.run', 'os.system', 'sqlite3.connect',
                   'strategy_factory.prepare._write',
                   'strategy_factory.local_tester.LocalTesterExecutor.run')
        output = io.StringIO()
        with ExitStack() as stack:
            for target in targets:
                stack.enter_context(patch(target, side_effect=AssertionError(target)))
            stack.enter_context(redirect_stdout(output))
            stack.enter_context(patch.dict(sys.modules))
            sys.modules.pop('strategy_factory.validate_package', None)
            stack.enter_context(patch.object(sys, 'argv', ['validate_package', '--package', str(self.package)]))
            runpy.run_module('strategy_factory.validate_package', run_name='__main__')
        result = json.loads(output.getvalue())
        self.assertEqual(result, validate_package(self.package))
        self.assertEqual(result['candidate'], self.manifest['candidate'])
        self.assertEqual(result['scenario'], dict(read_artifact(SCENARIO), spread=None))
        self.assertEqual(result['manifest_sha256'], hashlib.sha256(before['manifest.json']).hexdigest())
        self.assertEqual(result['native_admission'], 'blocked')
        self.assertFalse(result['compilation_authorized'])
        self.assertFalse(result['native_execution_authorized'])
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.package.iterdir()})

    def test_missing_artifact(self):
        (self.package / 'spec.json').unlink()
        with self.assertRaisesRegex(ValueError, 'required artifact missing'):
            validate_package(self.package)

    def test_hash_mismatch(self):
        (self.package / 'scenario.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            validate_package(self.package)

    def test_escape_paths_are_rejected_before_read(self):
        for name in ('../outside.json', '..\\outside.json', str(self.root / 'outside.json'),
                     'C:\\outside.json', 'C:outside.json', '\\\\host\\share\\file', 'file:stream'):
            with self.subTest(name=name):
                self.manifest['specification_file'] = name
                self.write_manifest()
                with self.assertRaisesRegex(ValueError, 'path must stay inside package'):
                    validate_package(self.package)

    def test_escape_in_hash_map(self):
        self.manifest['artifact_sha256']['../outside'] = 'a' * 64
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, 'path must stay inside package'):
            validate_package(self.package)

    def test_incompatible_generator_has_explicit_diagnostic(self):
        self.manifest['candidate']['generator_version'] = '999.0'
        self.write_manifest()
        with redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as error:
            main(['--package', str(self.package)])
        self.assertEqual(error.exception.code, 2)
        self.assertIn('incompatible generator_version', stderr.getvalue())

    def test_source_rehashed_by_attacker_still_rejected(self):
        name = self.manifest['candidate']['source_file']
        with (self.package / name).open('ab') as stream:
            stream.write(b'\n// substituted source\n')
        digest = hashlib.sha256((self.package / name).read_bytes()).hexdigest()
        self.manifest['candidate']['source_sha256'] = digest
        self.update_payload_hash(name)
        with self.assertRaisesRegex(ValueError, 'deterministic source mismatch'):
            validate_package(self.package)

    def test_candidate_identity_tampering(self):
        for key in ('candidate_id', 'spec_sha256', 'template_sha256', 'source_sha256'):
            original = self.manifest['candidate'][key]
            self.manifest['candidate'][key] = 'a' * 64
            self.write_manifest()
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'candidate identity mismatch'):
                validate_package(self.package)
            self.manifest['candidate'][key] = original

    def test_schema_and_state(self):
        for key, value in (('schema_version', '2.0'), ('status', 'completed'),
                           ('native_admission', 'allowed'), ('artifact_type', 'other')):
            original = self.manifest[key]
            self.manifest[key] = value
            self.write_manifest()
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_package(self.package)
            self.manifest[key] = original

    def test_manifest_required_fields_and_hash_coverage(self):
        del self.manifest['artifact_sha256']['spec.json']
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, 'layout mismatch'):
            validate_package(self.package)
        del self.manifest['candidate']
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, 'missing fields'):
            validate_package(self.package)

    def test_invalid_scenario_even_with_recalculated_hash(self):
        scenario = read_artifact(self.package / 'scenario.json')
        for key, value in (('model', 'invalid'), ('symbol', 'EURUSD'), ('timeframe', 'H1')):
            changed = dict(scenario, **{key: value})
            (self.package / 'scenario.json').write_text(json.dumps(changed), encoding='utf-8')
            self.update_payload_hash('scenario.json')
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_package(self.package)

    def test_invalid_spec_even_with_recalculated_hash(self):
        spec = read_artifact(self.package / 'spec.json')
        spec['risk']['sl_percent'] = 0
        (self.package / 'spec.json').write_text(json.dumps(spec), encoding='utf-8')
        self.update_payload_hash('spec.json')
        with self.assertRaises(ValueError):
            validate_package(self.package)

    def test_redirected_artifact_is_rejected(self):
        name = self.manifest['candidate']['source_file']
        original = Path.is_symlink
        with patch.object(Path, 'is_symlink', lambda path: path.name == name or original(path)):
            with self.assertRaisesRegex(ValueError, 'redirected package path'):
                validate_package(self.package)


if __name__ == '__main__':
    unittest.main()
