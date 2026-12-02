"""Controlled filesystem/process faults only; no native program is executed."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from strategy_factory.content_store import ContentStore, _encoded


class CASReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='sf_o11_3a_test_')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'cas'
        self.store=ContentStore(self.root,opt_in=True,min_free_bytes=0)
        self.addCleanup(self.store.close)

    def put(self, index=0, data=b'compiler bytes'):
        return self.store.put(data,candidate_id=f'c{index}',compilation_id=f'i{index}',
                              role='compiler_snapshot',name='compiler')

    def append_record(self, ref, phase):
        record=dict(seq=self.store._seq+1,previous=self.store._head,phase=phase,
            path='objects/'+ref['sha256'],size=ref['size_bytes'],digest=ref['sha256'])
        record['hash']=hashlib.sha256(_encoded(record)).hexdigest()
        with (self.root/'index.jsonl').open('ab') as stream:stream.write(_encoded(record)+b'\n')

    def test_committed_object_cannot_be_downgraded_to_intent(self):
        ref=self.put()
        self.append_record(ref,'intent')
        with self.assertRaises(ValueError):self.store.reconcile()

    def test_replayed_commit_rehashed_at_current_head_is_rejected(self):
        ref=self.put()
        self.append_record(ref,'commit')
        with self.assertRaises(ValueError):self.store.reconcile()

    def test_external_change_during_read_is_not_acknowledged_as_own_write(self):
        first=self.put(0)
        other=self.put(1,b'other bytes')
        original=hashlib.sha256
        def change(data=b'', *args, **kwargs):
            result=original(data,*args,**kwargs)
            if data==b'compiler bytes':
                (self.root/'objects'/other['sha256']).write_bytes(b'corrupt external bytes')
            return result
        with patch('strategy_factory.content_store.hashlib.sha256',side_effect=change):
            try:self.store.read(first)
            except ValueError:pass
        with self.assertRaises(ValueError):self.put(2)

    def test_external_staging_growth_enforces_quota_on_reconciliation(self):
        ref=self.put()
        self.store.max_bytes=self.store.usage_bytes()+100
        (self.root/'staging'/('e'*32+'.pending')).write_bytes(b'x'*101)
        with self.assertRaises(ValueError):self.store.read(ref)

    def child(self, checkpoint):
        code='''import os,sys
from strategy_factory.content_store import ContentStore
from strategy_factory.content_index import IndexedStoreMixin
root,point=sys.argv[1:]
original=IndexedStoreMixin._append
def injected(self,phase,relative,size,digest):
    selected=(point=='intent' and phase=='intent' and relative.startswith('objects/')) or (point=='object_published' and phase=='commit' and relative.startswith('objects/')) or (point=='reference_published' and phase=='commit' and relative.startswith('references/'))
    if selected:
        if point=='intent':original(self,phase,relative,size,digest)
        os._exit(81)
    if phase=='recovery' and point.startswith('recovery_'):
        if point=='recovery_before':os._exit(81)
        if point=='recovery_partial':
            with (self.root/'index.jsonl').open('ab') as stream:
                stream.write(b'\\n{"seq":');stream.flush();os.fsync(stream.fileno())
            os._exit(81)
        original(self,phase,relative,size,digest);os._exit(81)
    original(self,phase,relative,size,digest)
    if point=='committed' and phase=='commit' and relative.startswith('references/'):os._exit(81)
IndexedStoreMixin._append=injected
s=ContentStore(root,opt_in=True,min_free_bytes=0)
s.put(b'new process snapshot',candidate_id='child',compilation_id='child',role='compiler_snapshot',name='compiler')
'''
        return subprocess.run([sys.executable,'-c',code,str(self.root),checkpoint],timeout=20)

    def test_process_interruptions_intent_publication_and_commit(self):
        for point in ('intent','object_published','reference_published','committed'):
            with self.subTest(point=point),tempfile.TemporaryDirectory(prefix='sf_cas_fault_') as tmp:
                oldroot=self.root
                self.root=Path(tmp)/'cas'
                fresh=ContentStore(self.root,opt_in=True,min_free_bytes=0);fresh.close()
                self.assertEqual(self.child(point).returncode,81)
                reopened=ContentStore(self.root,opt_in=True,min_free_bytes=0)
                try:
                    before=len(list((self.root/'objects').iterdir()))
                    ref=reopened.put(b'new process snapshot',candidate_id='child',compilation_id='child',role='compiler_snapshot',name='compiler')
                    self.assertEqual(reopened.read(ref),b'new process snapshot')
                    self.assertLessEqual(before,1)
                    self.assertEqual(len(list((self.root/'objects').iterdir())),1)
                    self.assertEqual(reopened.reconcile()['logical_bytes'],reopened.usage_bytes())
                finally:reopened.close();self.root=oldroot

    def test_process_interruption_during_recovery_preserves_evidence(self):
        for point in ('recovery_before','recovery_partial','recovery_after'):
            with self.subTest(point=point),tempfile.TemporaryDirectory(prefix='sf_cas_recovery_') as tmp:
                oldroot=self.root;self.root=Path(tmp)/'cas'
                fresh=ContentStore(self.root,opt_in=True,min_free_bytes=0);fresh.close()
                path=self.root/'index.jsonl'
                with path.open('ab') as stream:stream.write(b'{"interrupted":')
                before=path.read_bytes()
                self.assertEqual(self.child(point).returncode,81)
                interrupted=path.read_bytes()
                self.assertTrue(interrupted.startswith(before))
                if point=='recovery_partial':
                    with self.assertRaises(ValueError):ContentStore(self.root,opt_in=True,min_free_bytes=0)
                    self.assertEqual(path.read_bytes(),interrupted)
                else:
                    reopened=ContentStore(self.root,opt_in=True,min_free_bytes=0)
                    reopened.reconcile();reopened.close()
                    self.assertTrue(path.read_bytes().startswith(before))
                self.root=oldroot

    def test_notification_overflow_forces_full_audit_and_error_fails_closed(self):
        self.put()
        count=self.store.reconciliation_count
        original=self.store._watch.changes
        calls=0
        def overflow():
            nonlocal calls
            calls+=1
            return {'*'} if calls==1 else original()
        with patch.object(self.store._watch,'changes',side_effect=overflow):self.put(1)
        self.assertGreater(self.store.reconciliation_count,count)
        with patch.object(self.store._watch,'changes',side_effect=OSError('notification fault')):
            with self.assertRaises(OSError):self.put(2)
        self.put(2)  # guard released; full revalidation before explicit retry

    def test_quota_or_enospc_during_write_preserves_staging_without_binding(self):
        import errno
        original=os.fsync
        count=0
        def full(fd):
            nonlocal count
            count+=1
            if count==2:raise OSError(errno.ENOSPC,'controlled disk full')
            original(fd)
        with patch('os.fsync',side_effect=full),self.assertRaises(OSError):self.put()
        self.assertEqual(list((self.root/'references').iterdir()),[])
        self.assertTrue(list((self.root/'staging').iterdir()))
        self.assertEqual(self.store.reconcile()['logical_bytes'],self.store.usage_bytes())

    def test_index_hardlink_rejected_before_another_write(self):
        self.put()
        os.link(self.root/'index.jsonl',self.root.parent/'index_alias')
        with self.assertRaises(ValueError):self.put(1)

    def test_second_process_writer_rejected_while_guard_held(self):
        from strategy_factory.local_tester import InstallationLock
        guard=InstallationLock(self.root/'writer');self.assertTrue(guard.enter_guard())
        try:
            code='''import sys
from strategy_factory.content_store import ContentStore
try:ContentStore(sys.argv[1],opt_in=True,min_free_bytes=0)
except BlockingIOError:sys.exit(82)
sys.exit(1)
'''
            result=subprocess.run([sys.executable,'-c',code,str(self.root)],timeout=20)
            self.assertEqual(result.returncode,82)
        finally:guard.close()

    def test_journal_rollback_from_trusted_head_and_malformed_records_rejected(self):
        self.put();path=self.root/'index.jsonl';before=path.read_bytes()
        self.put(1);path.write_bytes(before)
        with self.assertRaises(ValueError):self.store.reconcile()

    def test_corrupt_reference_and_equal_length_object_change_rejected(self):
        ref=self.put()
        path=self.root/'objects'/ref['sha256'];path.write_bytes(b'X'*ref['size_bytes'])
        with self.assertRaises(ValueError):self.store.read(ref)
        path.write_bytes(b'compiler bytes')
        reference=next((self.root/'references').iterdir());reference.write_bytes(b'{}')
        with self.assertRaises(ValueError):self.store.read(ref)

    def test_oversized_corrupt_reference_rejected_before_payload_read(self):
        self.put();path=next((self.root/'references').iterdir())
        path.write_bytes(b'x'*4097)
        from strategy_factory.validate_package import _file
        def bounded(root,name):
            if Path(root)/name==path:raise AssertionError('oversized metadata read')
            return _file(root,name)
        with patch('strategy_factory.content_index._file',side_effect=bounded):
            with self.assertRaises(ValueError):self.store.reconcile()

    def test_measurement_p95_sample_definition_and_budget_bounds(self):
        from strategy_factory.cas_representative_benchmark import distribution,measure
        sample=distribution(list(range(1,21)))
        self.assertEqual(sample['n'],20)
        self.assertEqual(sample['median_seconds'],10.5)
        self.assertEqual(sample['p95_seconds'],19)
        self.assertEqual(distribution([3])['p95_seconds'],3)
        with self.assertRaises(ValueError):measure(self.root/'disabled.json',max_seconds=0)

    def test_symlink_reparse_rejection_with_explicit_privilege_result(self):
        from strategy_factory.content_store import _safe
        ref=self.put();target=self.root/'objects'/ref['sha256']
        alias=self.root/'objects'/('f'*64)
        try:alias.symlink_to(target)
        except OSError as error:
            if os.name!='nt' or error.winerror not in (5,1314):raise
            import stat
            from types import SimpleNamespace
            original=Path.lstat
            def symlink(path,*args,**kwargs):
                if path==target:return SimpleNamespace(st_mode=stat.S_IFLNK,st_file_attributes=0x400)
                return original(path,*args,**kwargs)
            with patch.object(Path,'lstat',symlink),self.assertRaises(ValueError):_safe(target)
            print('symlink_validation=mocked_lstat; native_creation_privilege_unavailable',flush=True)
        else:
            with self.assertRaises(ValueError):self.store.read(ref)
            print('symlink_validation=native_symlink_rejected',flush=True)


if __name__=='__main__':unittest.main()
