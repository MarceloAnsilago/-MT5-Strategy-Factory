"""Offline storage tests only. No compiler or terminal process is invoked."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from strategy_factory.content_store import ContentStore, validate_reference
from strategy_factory.local_tester import InstallationLock


class ContentStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'cas'
        self.store = self.open()

    def open(self, **kwargs):
        return ContentStore(self.root, opt_in=True, min_free_bytes=0, **kwargs)

    def put(self, data=b'compiler', **kwargs):
        params = dict(candidate_id='candidate_1', compilation_id='compile_1',
                      role='compiler_snapshot', name='compiler')
        params.update(kwargs)
        return self.store.put(data, **params)

    def test_opt_in_default_has_no_side_effect(self):
        path = self.root.parent / 'disabled'
        with self.assertRaises(PermissionError):
            ContentStore(path)
        self.assertFalse(path.exists())

    def test_existing_foreign_directory_is_rejected_without_mutation(self):
        path = self.root.parent / 'historical'
        path.mkdir()
        (path / 'receipt.json').write_bytes(b'historical receipt')
        with self.assertRaises(ValueError):
            ContentStore(path, opt_in=True, min_free_bytes=0)
        self.assertEqual([p.name for p in path.iterdir()], ['receipt.json'])
        self.assertEqual((path / 'receipt.json').read_bytes(), b'historical receipt')

    def test_identical_bytes_shared_across_candidates_and_compilations(self):
        a = self.put()
        b = self.put(candidate_id='candidate_2', compilation_id='compile_2')
        self.assertEqual(a['sha256'], hashlib.sha256(b'compiler').hexdigest())
        self.assertEqual(a['sha256'], b['sha256'])
        self.assertEqual(len(list((self.root / 'objects').iterdir())), 1)
        self.assertEqual(len(list((self.root / 'references').iterdir())), 2)
        self.assertEqual(self.open().read(b), b'compiler')
        self.assertEqual(self.put(), a)

    def test_different_bytes_are_distinct(self):
        a = self.put()
        b = self.put(b'other', candidate_id='candidate_2')
        self.assertNotEqual(a['sha256'], b['sha256'])
        self.assertEqual(len(list((self.root / 'objects').iterdir())), 2)

    def test_corruption_refuses_read_and_republication(self):
        a = self.put()
        path = self.root / 'objects' / a['sha256']
        for data in (b'CORRUPT!', b'truncated'):
            path.write_bytes(data)
            with self.assertRaises(ValueError):
                self.store.read(a)
            with self.assertRaises(ValueError):
                self.put()
            self.assertEqual(path.read_bytes(), data)

    def test_binding_cannot_be_replaced(self):
        a = self.put()
        with self.assertRaisesRegex(ValueError, 'substitution'):
            self.put(b'new compiler')
        self.assertEqual(self.store.read(a), b'compiler')
        self.assertEqual(len(list((self.root / 'objects').iterdir())), 1)

    def test_strict_invalid_references(self):
        a = self.put()
        for key, value in (('sha256', '../outside'), ('schema_version', '1.0'),
                           ('size_bytes', True), ('size_bytes', 0), ('candidate_id', '../escape'),
                           ('compilation_id', 'C:stream'), ('name', 'a/b'),
                           ('role', 'ex5'), ('role', 'log'), ('algorithm', 'md5')):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.store.read(dict(a, **{key: value}))
        with self.assertRaises(ValueError):
            validate_reference(dict(a, path='outside'))
        with self.assertRaises(ValueError):
            self.store.read(dict(a, candidate_id='unknown'))

    def test_reference_tampering(self):
        a = self.put()
        path = next((self.root / 'references').iterdir())
        path.write_bytes(b'{}')
        with self.assertRaises(ValueError):
            self.store.read(a)
        with self.assertRaises(ValueError):
            self.put()

    def test_concurrent_writer_is_rejected_without_partial_publication(self):
        other = self.open()
        guard = InstallationLock(self.root / 'writer')
        self.assertTrue(guard.enter_guard())
        try:
            with self.assertRaises(BlockingIOError):
                self.put()
            with self.assertRaises(BlockingIOError):
                other.put(b'other', candidate_id='c2', compilation_id='c2',
                          role='compiler_snapshot', name='compiler')
            self.assertEqual(list((self.root / 'objects').iterdir()), [])
        finally:
            guard.close()
        self.put()

    def test_actual_process_interruption_before_atomic_publication(self):
        # One child, sequentially awaited: no worker pool or parallel execution.
        code = '''import os,sys
from strategy_factory.content_store import ContentStore
s=ContentStore(sys.argv[1],opt_in=True,min_free_bytes=0)
sync=os.fsync
count=0
def interrupt(fd):
    global count
    count+=1
    if count==2: os._exit(73)
    sync(fd)
os.fsync=interrupt
s.put(b'interrupted',candidate_id='c',compilation_id='i',role='compiler_snapshot',name='compiler')
'''
        result = subprocess.run([sys.executable, '-c', code, str(self.root)], timeout=20)
        self.assertEqual(result.returncode, 73)
        self.assertEqual(list((self.root / 'objects').iterdir()), [])
        self.assertEqual(list((self.root / 'references').iterdir()), [])
        partial = list((self.root / 'staging').iterdir())
        self.assertEqual(len(partial), 1)
        self.assertGreater(self.open().usage_bytes(), partial[0].stat().st_size)
        self.put()  # OS guard released by process exit, staging never consumed

    def test_cross_process_writer_contention(self):
        guard = InstallationLock(self.root / 'writer')
        self.assertTrue(guard.enter_guard())
        code = '''import sys
from strategy_factory.content_store import ContentStore
try:
    ContentStore(sys.argv[1],opt_in=True,min_free_bytes=0)
except BlockingIOError:
    sys.exit(74)
sys.exit(1)
'''
        try:
            result = subprocess.run([sys.executable, '-c', code, str(self.root)], timeout=20)
            self.assertEqual(result.returncode, 74)
            self.assertEqual(list((self.root / 'objects').iterdir()), [])
        finally:
            guard.close()

    def test_interruption_between_object_and_reference_leaves_no_binding(self):
        original = self.store._publish
        def interrupt(folder, name, data):
            if folder == 'references':
                raise OSError('synthetic interruption')
            return original(folder, name, data)
        with patch.object(self.store, '_publish', side_effect=interrupt), self.assertRaises(OSError):
            self.put()
        self.assertEqual(len(list((self.root / 'objects').iterdir())), 1)
        self.assertEqual(list((self.root / 'references').iterdir()), [])
        self.assertEqual(self.store.read(self.put()), b'compiler')

    def test_object_and_total_quotas_include_reference_and_staging(self):
        self.store.max_object_bytes = 2
        with self.assertRaises(ValueError):
            self.put()
        self.store.max_object_bytes = 1024
        self.store.max_bytes = self.store.usage_bytes() + len(b'compiler')
        with self.assertRaisesRegex(ValueError, 'quota'):
            self.put()
        self.assertEqual(list((self.root / 'objects').iterdir()), [])
        (self.root / 'staging' / ('a'*32 + '.pending')).write_bytes(b'x'*1024)
        with self.assertRaisesRegex(ValueError, 'quota'):
            self.put()

    def test_low_free_space_fails_closed(self):
        with patch('strategy_factory.content_store.shutil.disk_usage', return_value=type('Usage', (), {'free': 0})()):
            with self.assertRaisesRegex(ValueError, 'free space'):
                self.put()

    def test_persisted_quota_configuration_cannot_be_silently_changed(self):
        with self.assertRaises(ValueError):
            self.open(max_bytes=2*1024**3)

    def test_hardlink_substitution_rejected(self):
        a = self.put()
        target = self.root / 'objects' / a['sha256']
        backup = self.root.parent / 'hardlink'
        os.link(target, backup)
        with self.assertRaises(ValueError):
            self.store.read(a)

    def test_redirected_root_rejected(self):
        # Windows junctions need no developer-mode symlink privilege.
        link = self.root.parent / 'redirect'
        if os.name == 'nt':
            result = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(self.root)],
                                    capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0)
        else:
            link.symlink_to(self.root, target_is_directory=True)
        try:
            with self.assertRaises(ValueError):
                ContentStore(link, opt_in=True, min_free_bytes=0)
        finally:
            link.rmdir() if os.name == 'nt' else link.unlink()

    def test_historical_receipt_adapter_preserves_all_bytes_and_contract(self):
        from strategy_factory.analysis import read_artifact
        from strategy_factory.compile_capture import capture_compilation, SimulatedCompilerBackend
        from strategy_factory.compile_receipt import validate_compile_receipt
        from strategy_factory.prepare import prepare
        repo = Path(__file__).resolve().parents[1]
        package = self.root.parent / 'package'
        receipt = self.root.parent / 'capture' / 'receipt.json'
        prepare(read_artifact(repo / 'MQL5/Experts/MT5StrategyFactory/Generated/g1_ff2190c4549a31aa/spec.json'),
                read_artifact(repo / 'config/generator/offline_scenario.example.json'),
                output_root=package, generator_version='1.1.0')
        capture_compilation(package, receipt.parent, backend=SimulatedCompilerBackend())
        before = {p: p.read_bytes() for folder in (package, receipt.parent) for p in folder.iterdir()}
        result = validate_compile_receipt(package, receipt)
        refs = self.store.store_validated_inputs(package, receipt, compilation_id='synthetic_1')
        self.assertEqual(len(refs), 2)
        self.assertEqual({r['role'] for r in refs}, {'compiler_snapshot', 'dependency_snapshot'})
        for ref in refs:
            self.store.read(ref)
        self.assertEqual(result, validate_compile_receipt(package, receipt))
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertEqual(result['native_admission'], 'blocked')
        from strategy_factory.compile_receipt import _artifact
        with self.assertRaises(ValueError):
            _artifact(receipt.parent, refs[0])  # v1.0 cannot silently resolve CAS


if __name__ == '__main__':
    unittest.main()
