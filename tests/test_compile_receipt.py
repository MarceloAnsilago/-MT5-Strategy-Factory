"""Synthetic compilation snapshots only; no executable is run."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from strategy_factory.analysis import read_artifact
from strategy_factory.compile_receipt import main, validate_compile_receipt
from strategy_factory.prepare import prepare
from strategy_factory.validate_package import validate_package

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / 'MQL5/Experts/MT5StrategyFactory/Generated/g1_ff2190c4549a31aa/spec.json'
SCENARIO = ROOT / 'config/generator/offline_scenario.example.json'
NATIVE_LOG = ROOT / 'tests/fixtures/compile_receipt/native_absolute.utf16.txt'


class CompilationReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.package = self.root / 'package'
        prepare(read_artifact(SPEC), read_artifact(SCENARIO), output_root=self.package,
                generator_version='1.1.0')
        valid = validate_package(self.package)
        self.evidence = self.root / 'snapshots'
        self.evidence.mkdir()
        self.receipt = self.evidence / 'receipt.json'
        candidate = valid['candidate']
        source_name = candidate['source_file']
        self.expected = 'C:\\exclusive-build\\' + source_name
        self.log = self.expected + " : information: compiling '" + source_name + "'\r\nResult: 0 errors, 0 warnings, 123 msec elapsed\r\n"
        self.record = dict(schema_version='1.0', artifact_type='offline_compilation_receipt',
            package_manifest_sha256=valid['manifest_sha256'], candidate=candidate,
            expected_source_path=self.expected,
            source=self.artifact(source_name, (self.package / source_name).read_bytes()),
            compiler=dict(name='synthetic MetaEditor', version='fixture build 1',
                          executable=self.artifact('compiler.snapshot', b'SYNTHETIC NOT EXECUTABLE')),
            dependencies=[dict(name='Trade/Trade.mqh', artifact=self.artifact('trade.snapshot', b'SYNTHETIC HEADER'))],
            exit_code=0, log=self.artifact('compile.log', self.log.encode('utf-16')),
            ex5=self.artifact(source_name.replace('.mq5', '.ex5'), b'SYNTHETIC EX5 NOT VALID BINARY'))
        self.write()

    def artifact(self, name, data):
        (self.evidence / name).write_bytes(data)
        return dict(path=name, sha256=hashlib.sha256(data).hexdigest())

    def write(self):
        self.receipt.write_text(json.dumps(self.record), encoding='utf-8')

    def validate(self):
        self.write()
        return validate_compile_receipt(self.package, self.receipt)

    def test_coherent_cli_read_only_and_no_native_boundary(self):
        before = {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        output = io.StringIO()
        with patch('subprocess.Popen', side_effect=AssertionError('native')), patch('subprocess.run', side_effect=AssertionError('native')), redirect_stdout(output):
            main(['--package', str(self.package), '--receipt', str(self.receipt)])
        result = json.loads(output.getvalue())
        self.assertEqual(result['status'], 'coherent_offline')
        self.assertFalse(result['invocation_proven'])
        self.assertFalse(result['native_execution_authorized'])
        self.assertEqual(result['native_admission'], 'blocked')
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_nonzero_exit_preserves_divergence(self):
        for code in (1, -1, 2):
            self.record['exit_code'] = code
            result = self.validate()
            self.assertEqual(result['status'], 'review_required')
            self.assertEqual(result['exit_code'], code)
            self.assertTrue(result['exit_code_divergence'])

    def test_swapped_package(self):
        scenario = read_artifact(SCENARIO)
        scenario['deposit'] += 1
        other = self.root / 'other'
        prepare(read_artifact(SPEC), scenario, output_root=other, generator_version='1.1.0')
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            validate_compile_receipt(other, self.receipt)

    def test_changed_package_source(self):
        source = self.package / self.record['source']['path']
        source.write_bytes(source.read_bytes() + b'\n// changed')
        with self.assertRaises(ValueError):
            self.validate()

    def test_changed_staged_source_even_with_rehashed_receipt(self):
        self.record['source'] = self.artifact(self.record['source']['path'], b'changed source')
        with self.assertRaisesRegex(ValueError, 'source differs'):
            self.validate()

    def test_wrong_log_source_or_multiple_compilations(self):
        for text in (self.log.replace('C:\\exclusive-build', 'C:\\other'),
                     self.log.replace("compiling '", "compiling 'other"), self.log + self.log):
            self.record['log'] = self.artifact('compile.log', text.encode())
            with self.assertRaises(ValueError):
                self.validate()

    def test_errors_warnings_and_missing_summary(self):
        for text in (self.log.replace('0 errors', '1 errors'), self.log.replace('0 warnings', '1 warnings'),
                     self.log.split('Result:')[0], self.log + 'file : error 1: bad\n',
                     self.log + 'file : warning 1: bad\n', self.log + 'Result: 0 errors, 0 warnings\n'):
            self.record['log'] = self.artifact('compile.log', text.encode())
            with self.assertRaisesRegex(ValueError, 'zero errors'):
                self.validate()

    def test_ex5_missing_swapped_or_empty(self):
        path = self.evidence / self.record['ex5']['path']
        path.unlink()
        with self.assertRaises(ValueError):
            self.validate()
        path.write_bytes(b'swapped')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            self.validate()
        self.record['ex5'] = self.artifact(path.name, b'')
        with self.assertRaisesRegex(ValueError, 'empty artifact'):
            self.validate()

    def test_external_artifact_paths(self):
        original = deepcopy(self.record['log'])
        for path in ('../compile.log', '..\\compile.log', 'C:\\outside.log', 'file:stream'):
            self.record['log'] = dict(original, path=path)
            with self.assertRaises(ValueError):
                self.validate()

    def test_compiler_and_dependency_hashes(self):
        for reference in (self.record['compiler']['executable'], self.record['dependencies'][0]['artifact'], self.record['log']):
            path = self.evidence / reference['path']
            original = path.read_bytes()
            path.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                self.validate()
            path.write_bytes(original)

    def test_incomplete_schema_identity_and_exit_type(self):
        original = deepcopy(self.record)
        for key in original:
            self.record = deepcopy(original)
            del self.record[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.validate()
        self.record = deepcopy(original)
        self.record['schema_version'] = '2.0'
        with self.assertRaises(ValueError):
            self.validate()
        self.record = deepcopy(original)
        self.record['exit_code'] = True
        with self.assertRaises(ValueError):
            self.validate()
        self.record = deepcopy(original)
        self.record['candidate']['candidate_id'] = 'other'
        with self.assertRaises(ValueError):
            self.validate()

    def test_cli_invalid_receipt_diagnostic(self):
        self.record['dependencies'] = []
        self.write()
        with redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as error:
            main(['--package', str(self.package), '--receipt', str(self.receipt)])
        self.assertEqual(error.exception.code, 2)
        self.assertIn('dependency snapshots required', stderr.getvalue())

    def native_log(self):
        raw = NATIVE_LOG.read_bytes()
        self.assertTrue(raw.startswith(b'\xff\xfe'))
        text = raw.decode('utf-16')
        self.assertIn('\r\n', text)
        return text.replace(r'C:\SANITIZED Factory\MQL5\Experts\Reviewed\Candidate.mq5', self.expected)

    def test_sanitized_native_utf16_bom_log_is_accepted(self):
        self.record['log'] = self.artifact('compile.log', self.native_log().encode('utf-16'))
        self.assertEqual(self.validate()['status'], 'coherent_offline')
        self.record['exit_code'] = 1
        self.assertEqual(self.validate()['status'], 'review_required')

    def test_windows_path_case_and_slash_semantics(self):
        text = self.native_log().replace(self.expected, self.expected.upper().replace('\\', '/'))
        self.record['log'] = self.artifact('compile.log', text.encode('utf-16'))
        self.assertEqual(self.validate()['status'], 'coherent_offline')
        text = self.log.replace(self.expected, self.expected.upper().replace('\\', '/'))
        self.record['log'] = self.artifact('compile.log', text.encode())
        self.assertEqual(self.validate()['status'], 'coherent_offline')

    def test_native_same_name_in_other_directory_rejected_on_either_side(self):
        text = self.native_log()
        other = self.expected.replace('exclusive-build', 'other-directory')
        for changed in (text.replace(self.expected, other),
                        text.replace('compiling ' + self.expected, 'compiling ' + other),
                        text.replace(self.expected + ' :', other + ' :', 1)):
            self.record['log'] = self.artifact('compile.log', changed.encode('utf-16'))
            with self.assertRaisesRegex(ValueError, 'path mismatch'):
                self.validate()

    def test_native_ambiguous_incomplete_and_mixed_logs(self):
        text = self.native_log()
        compile_line = next(line for line in text.splitlines() if 'compiling ' in line)
        for changed in (text + compile_line + '\r\n', text + self.log,
                        text.replace('compiling ' + self.expected, 'compiling'),
                        text.replace(compile_line, ''),
                        text.replace('compiling ' + self.expected, 'compiling ' + Path(self.expected.replace('\\', '/')).name),
                        text.replace('Result: 0 errors, 0 warnings', 'Result:')):
            self.record['log'] = self.artifact('compile.log', changed.encode('utf-16'))
            with self.assertRaises(ValueError):
                self.validate()

    def test_native_errors_and_warnings_are_rejected(self):
        text = self.native_log()
        for changed in (text.replace('0 errors', '1 errors'), text.replace('0 warnings', '1 warnings'),
                        text + self.expected + ' : error 1: synthetic\r\n',
                        text + self.expected + ' : warning 1: synthetic\r\n'):
            self.record['log'] = self.artifact('compile.log', changed.encode('utf-16'))
            with self.assertRaisesRegex(ValueError, 'zero errors'):
                self.validate()

    def test_native_log_disallows_relative_paths_traversal_and_streams(self):
        text = self.native_log()
        for target in ('relative.mq5', 'C:relative.mq5', self.expected + ':stream',
                       self.expected.replace('exclusive-build', 'exclusive-build\\..\\elsewhere')):
            self.record['log'] = self.artifact('compile.log', text.replace('compiling ' + self.expected, 'compiling ' + target).encode('utf-16'))
            with self.assertRaises(ValueError):
                self.validate()


if __name__ == '__main__':
    unittest.main()
