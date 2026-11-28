"""SF-O09 preparation contracts; all outputs use disposable directories."""
from contextlib import ExitStack, redirect_stdout, redirect_stderr
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from strategy_factory import prepare as preparation
from strategy_factory.analysis import read_artifact
from strategy_factory.generator import render

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / 'MQL5/Experts/MT5StrategyFactory/Generated/g1_ff2190c4549a31aa/spec.json'
SCENARIO = ROOT / 'config/generator/offline_scenario.example.json'


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.spec = read_artifact(SPEC)
        self.scenario = read_artifact(SCENARIO)

    def test_entry_point_package_and_forbidden_boundaries(self):
        # Any call to the existing native, MCP, compiler/process or SQLite
        # boundaries fails the normal CLI preparation immediately.
        targets = (
            'subprocess.Popen', 'subprocess.run', 'os.system',
            'sqlite3.connect', 'strategy_factory.generator.generate_many',
            'strategy_factory.tester.TesterRunner.run',
            'strategy_factory.mcp.RicoMCP.__init__',
            'strategy_factory.mcp.RicoMCP.__call__',
            'strategy_factory.local_process.NativeLocalBackend.__init__',
            'strategy_factory.local_process.NativeLocalBackend.inspect',
            'strategy_factory.local_process.NativeLocalBackend.launch',
            'strategy_factory.local_tester.LocalTesterExecutor.run',
        )
        output = self.root / 'prepared'
        with ExitStack() as stack:
            for target in targets:
                stack.enter_context(patch(target, side_effect=AssertionError(target)))
            stack.enter_context(redirect_stdout(io.StringIO()))
            stack.enter_context(patch.dict(sys.modules))
            sys.modules.pop('strategy_factory.prepare', None)
            stack.enter_context(patch.object(sys, 'argv', [
                'strategy_factory.prepare', '--spec', str(SPEC),
                '--scenario', str(SCENARIO), '--output', str(output)]))
            runpy.run_module('strategy_factory.prepare', run_name='__main__')
        manifest = read_artifact(output / 'manifest.json')
        self.assertEqual(manifest['status'], 'prepared_offline')
        self.assertEqual(manifest['native_admission'], 'blocked')
        normalized, source, metadata = render(self.spec)
        self.assertEqual(read_artifact(output / 'spec.json'), normalized)
        self.assertEqual((output / metadata['source_file']).read_bytes(), source.encode())
        self.assertEqual(manifest['candidate']['candidate_id'], metadata['candidate_id'])
        self.assertEqual(manifest['candidate']['spec_sha256'], metadata['spec_sha256'])
        self.assertEqual(manifest['candidate']['source_sha256'], metadata['source_sha256'])
        self.assertEqual(set(p.name for p in output.iterdir()),
                         set(manifest['artifact_sha256']) | {'manifest.json'})
        for name, expected in manifest['artifact_sha256'].items():
            self.assertEqual(Path(name).name, name)
            self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), expected)
        requested = read_artifact(output / 'scenario.json')
        self.assertEqual(requested, dict(self.scenario, spread=None))
        self.assertNotIn('expert', requested)
        self.assertNotIn('compiled_sha256', manifest['candidate'])
        self.assertNotIn('result', manifest)

    def test_repeat_is_deterministic_without_registry(self):
        with patch('sqlite3.connect', side_effect=AssertionError('registry access')):
            a = preparation.prepare(self.spec, self.scenario, output_root=self.root / 'a')
            b = preparation.prepare(self.spec, self.scenario, output_root=self.root / 'b')
        self.assertEqual(a, b)
        self.assertEqual((self.root / 'a/manifest.json').read_bytes(),
                         (self.root / 'b/manifest.json').read_bytes())

    def test_invalid_inputs_create_no_output(self):
        bad_spec = deepcopy(self.spec)
        bad_spec['risk']['sl_percent'] = 0
        bad_date = dict(self.scenario, to_date=self.scenario['from_date'])
        cases = [(bad_spec, self.scenario), ([self.spec], self.scenario),
                 (self.spec, bad_date), (self.spec, dict(self.scenario, symbol='EURUSD')),
                 (self.spec, dict(self.scenario, timeframe='M1')),
                 (self.spec, dict(self.scenario, currency='invalid')),
                 (self.spec, dict(self.scenario, expert='C:\\anything.ex5')),
                 (self.spec, {}), (self.spec, None)]
        for spec, scenario in cases:
            with self.subTest(scenario=scenario):
                output = self.root / 'invalid'
                with self.assertRaises((ValueError, TypeError)):
                    preparation.prepare(spec, scenario, output_root=output)
                self.assertFalse(output.exists())

    def test_existing_destinations_preserved(self):
        for kind in ('file', 'empty', 'populated'):
            output = self.root / kind
            if kind == 'file':
                output.write_bytes(b'original')
            else:
                output.mkdir()
                if kind == 'populated':
                    (output / 'manifest.json').write_bytes(b'original')
            with self.assertRaises(FileExistsError):
                preparation.prepare(self.spec, self.scenario, output_root=output)
            if kind == 'empty':
                self.assertEqual(list(output.iterdir()), [])
            else:
                original = output if kind == 'file' else output / 'manifest.json'
                self.assertEqual(original.read_bytes(), b'original')

    def test_write_failures_never_publish_completion(self):
        original_write = preparation._write
        # Fail each payload and the manifest, including after writing partial bytes.
        for failing_index in range(4):
            output = self.root / str(failing_index)
            calls = []
            def failing_write(path, data):
                calls.append(path)
                if len(calls) - 1 == failing_index:
                    original_write(path, data[:10])
                    raise OSError('simulated disk failure')
                original_write(path, data)
            with patch.object(preparation, '_write', side_effect=failing_write):
                with self.assertRaises(OSError):
                    preparation.prepare(self.spec, self.scenario, output_root=output)
            self.assertFalse((output / 'manifest.json').exists())
            with self.assertRaises(FileExistsError):
                preparation.prepare(self.spec, self.scenario, output_root=output)

    def test_failed_publication_never_completes(self):
        output = self.root / 'rename_failure'
        with patch.object(Path, 'rename', side_effect=OSError('publication failure')):
            with self.assertRaises(OSError):
                preparation.prepare(self.spec, self.scenario, output_root=output)
        self.assertFalse((output / 'manifest.json').exists())

    def test_cli_invalid_scenario_exits_without_output(self):
        scenario = self.root / 'bad.json'
        scenario.write_text(json.dumps(dict(self.scenario, model='invalid')), encoding='utf-8')
        output = self.root / 'invalid_cli'
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            preparation.main(['--spec', str(SPEC), '--scenario', str(scenario),
                              '--output', str(output)])
        self.assertEqual(error.exception.code, 2)
        self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
