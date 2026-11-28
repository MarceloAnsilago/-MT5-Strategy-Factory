"""Temporary simulated captures only; no native executable is invoked."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from strategy_factory.analysis import read_artifact
from strategy_factory.compile_capture import capture_compilation, SimulatedCompilerBackend, main
from strategy_factory.compile_receipt import validate_compile_receipt
from strategy_factory.prepare import prepare

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / 'MQL5/Experts/MT5StrategyFactory/Generated/g1_ff2190c4549a31aa/spec.json'
SCENARIO = ROOT / 'config/generator/offline_scenario.example.json'


class CountingBackend(SimulatedCompilerBackend):
    def __init__(self, mode='valid'):
        self.calls = 0
        self.mode = mode

    def invoke(self, directory, **request):
        self.calls += 1
        assert not (directory / request['log_name']).exists()
        assert not (directory / request['ex5_name']).exists()
        assert (directory / request['source_name']).is_file()
        if self.mode == 'failure':
            (directory / 'partial.txt').write_bytes(b'synthetic partial evidence')
            raise RuntimeError('synthetic failure')
        if self.mode == 'timeout':
            raise TimeoutError('synthetic timeout')
        result = super().invoke(directory, **request)
        if self.mode == 'missing_log':
            (directory / request['log_name']).unlink()
        if self.mode == 'missing_ex5':
            (directory / request['ex5_name']).unlink()
        if self.mode == 'empty_ex5':
            (directory / request['ex5_name']).write_bytes(b'')
        if self.mode == 'changed_source':
            (directory / request['source_name']).write_bytes(b'changed')
        if self.mode == 'review':
            result['exit_code'] = 1
        if self.mode == 'bad_log':
            (directory / request['log_name']).write_bytes(b'wrong log')
        return result


class SimulatedCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.package = self.root / 'package'
        prepare(read_artifact(SPEC), read_artifact(SCENARIO), output_root=self.package,
                generator_version='1.1.0')
        self.before = {p.name: p.read_bytes() for p in self.package.iterdir()}
        self.output = self.root / 'capture'

    def assert_package_intact(self):
        self.assertEqual(self.before, {p.name: p.read_bytes() for p in self.package.iterdir()})

    def test_valid_one_call_fresh_artifacts_and_read_only_package(self):
        backend = CountingBackend()
        with patch('subprocess.Popen', side_effect=AssertionError('native')), patch('subprocess.run', side_effect=AssertionError('native')):
            result = capture_compilation(self.package, self.output, backend=backend)
        self.assertEqual(backend.calls, 1)
        self.assertEqual(result['status'], 'coherent_offline')
        self.assertTrue(result['simulation'])
        self.assertFalse(result['invocation_proven'])
        self.assertEqual(result['native_admission'], 'blocked')
        self.assertTrue(read_artifact(self.output / 'invocation.json')['log_absent_before'])
        self.assertEqual(read_artifact(self.output / 'capture_result.json')['invocation_count'], 1)
        self.assertFalse((self.output / '.receipt.pending.json').exists())
        validated = validate_compile_receipt(self.package, self.output / 'receipt.json')
        self.assertEqual(validated['status'], 'coherent_offline')
        self.assertEqual(validated['receipt_sha256'], result['receipt_sha256'])
        source_name = validated['source']['path']
        self.assertEqual((self.output / source_name).read_bytes(), self.before[source_name])
        self.assert_package_intact()

    def test_existing_directory_or_file_never_invokes_or_overwrites(self):
        backend = CountingBackend()
        for name, kind in (('existing', 'directory'), ('file', 'file')):
            destination = self.root / name
            if kind == 'directory':
                destination.mkdir()
                (destination / 'compile.log').write_bytes(b'old')
            else:
                destination.write_bytes(b'old')
            with self.assertRaises(FileExistsError):
                capture_compilation(self.package, destination, backend=backend)
            preserved = destination / 'compile.log' if kind == 'directory' else destination
            self.assertEqual(preserved.read_bytes(), b'old')
        self.assertEqual(backend.calls, 0)

    def test_failure_retains_partial_and_never_retries(self):
        backend = CountingBackend('failure')
        with self.assertRaises(RuntimeError):
            capture_compilation(self.package, self.output, backend=backend)
        self.assertEqual((self.output / 'partial.txt').read_bytes(), b'synthetic partial evidence')
        self.assertEqual(read_artifact(self.output / 'capture_failure.json')['invocation_count'], 1)
        self.assertFalse((self.output / 'receipt.json').exists())
        with self.assertRaises(FileExistsError):
            capture_compilation(self.package, self.output, backend=backend)
        self.assertEqual(backend.calls, 1)
        self.assert_package_intact()

    def test_timeout_has_no_final_receipt(self):
        backend = CountingBackend('timeout')
        with self.assertRaises(TimeoutError):
            capture_compilation(self.package, self.output, backend=backend, timeout=1)
        self.assertEqual(backend.calls, 1)
        self.assertEqual(read_artifact(self.output / 'capture_failure.json')['error_type'], 'TimeoutError')
        self.assertFalse((self.output / 'receipt.json').exists())
        self.assert_package_intact()

    def test_missing_log_missing_or_empty_ex5_and_bad_log(self):
        for mode in ('missing_log', 'missing_ex5', 'empty_ex5', 'bad_log'):
            backend = CountingBackend(mode)
            output = self.root / mode
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                capture_compilation(self.package, output, backend=backend)
            self.assertEqual(backend.calls, 1)
            self.assertFalse((output / 'receipt.json').exists())
            self.assertTrue((output / 'capture_failure.json').exists())
            self.assertTrue((output / 'backend_result.json').exists())
            self.assert_package_intact()

    def test_source_changed_during_capture(self):
        backend = CountingBackend('changed_source')
        with self.assertRaisesRegex(ValueError, 'source altered'):
            capture_compilation(self.package, self.output, backend=backend)
        self.assertEqual(backend.calls, 1)
        self.assertFalse((self.output / 'receipt.json').exists())
        self.assert_package_intact()

    def test_nonzero_exit_stays_review_required(self):
        backend = CountingBackend('review')
        result = capture_compilation(self.package, self.output, backend=backend)
        self.assertEqual(result['status'], 'review_required')
        self.assertEqual(result['exit_code'], 1)
        self.assertTrue(result['exit_code_divergence'])
        self.assertEqual(backend.calls, 1)
        self.assertEqual(validate_compile_receipt(self.package, self.output / 'receipt.json')['status'], 'review_required')
        self.assert_package_intact()

    def test_non_simulated_backend_is_refused_before_creation(self):
        backend = CountingBackend()
        backend.simulated = False
        with self.assertRaises(ValueError):
            capture_compilation(self.package, self.output, backend=backend)
        self.assertFalse(self.output.exists())
        self.assertEqual(backend.calls, 0)

    def test_package_nested_output_is_rejected(self):
        with self.assertRaises(ValueError):
            capture_compilation(self.package, self.package / 'capture', backend=CountingBackend())
        self.assert_package_intact()

    def test_cli_only_uses_builtin_simulation(self):
        with redirect_stdout(io.StringIO()) as stdout:
            main(['--package', str(self.package), '--output', str(self.output)])
        self.assertTrue(json.loads(stdout.getvalue())['simulation'])
        self.assert_package_intact()


if __name__ == '__main__':
    unittest.main()
