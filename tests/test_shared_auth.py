"""Authenticated synthetic producer bridge; no DPAPI bootstrap or native process."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import test_compile_producer as fixtures
from strategy_factory.compile_producer import PilotTrust, NativeCompiler
from strategy_factory.compile_shared_auth import (SharedEnvelopeLedger,
    produce_authenticated_shared, verify_authenticated_shared)
from strategy_factory.content_store import ContentStore


class SharedAuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.ProducerTests();self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.f=self.fixture
        self.store=ContentStore(self.f.root/'cas',opt_in=True,min_free_bytes=0)
        self.addCleanup(self.store.close)
        self.output=self.f.root/'shared_output'

    def produce(self, **kwargs):
        args=dict(store=self.store,trust=self.f.trust,backend=self.f.backend,opt_in=True)
        args.update(kwargs)
        return produce_authenticated_shared(self.f.package,self.output,**args)

    def verify(self,result,**kwargs):
        args=dict(store=self.store,trust=self.f.trust,attestation=result['attestation'],opt_in=True)
        args.update(kwargs)
        return verify_authenticated_shared(self.f.package,self.output,**args)

    def test_authenticated_bridge_retains_all_evidence_without_persistent_snapshots(self):
        with patch('subprocess.Popen',side_effect=AssertionError('native')),patch('subprocess.run',side_effect=AssertionError('native')):
            result=self.produce()
            verified=self.verify(result)
        self.assertTrue(verified['envelope_authenticated'])
        self.assertFalse(verified['native_execution_authorized'])
        self.assertEqual(verified['policy']['assessment'],'eligible_offline')
        self.assertEqual(verified['validation']['status'],'review_required')
        self.assertEqual(self.f.backend.calls,1)
        self.assertFalse(any(p.suffix=='.snapshot' for p in self.output.iterdir()))
        ledger=SharedEnvelopeLedger(self.f.trust,opt_in=True)
        record=ledger.authenticated(result['attestation'])
        self.assertFalse(Path(record['producer_payload']['receipt']).exists())
        self.assertEqual(len(list((self.store.root/'objects').iterdir())),8)
        handoff=ledger.consume_offline(result['attestation'],run_id='synthetic_run_1',package=self.f.package,store=self.store)
        self.assertFalse(handoff['native_execution_authorized'])
        with self.assertRaises(PermissionError):ledger.consume_offline(result['attestation'],run_id='synthetic_run_2',package=self.f.package,store=self.store)

    def test_second_issuance_stops_before_another_invocation(self):
        self.produce()
        self.output=self.f.root/'second_output'
        with self.assertRaises(sqlite3.IntegrityError):self.produce()
        self.assertEqual(self.f.backend.calls,1)

    def test_candidate_rehash_cannot_authenticate_modified_envelope(self):
        result=self.produce()
        path=self.output/'shared_envelope.json'
        envelope=json.loads(path.read_text())
        envelope['shared_inputs'][0]['candidate_id']='other'
        path.write_text(json.dumps(envelope))
        with self.assertRaises(PermissionError):self.verify(result)
        fake=deepcopy(result);fake['attestation']['record_sha256']='f'*64
        with self.assertRaises(PermissionError):self.verify(fake)

    def test_log_ex5_source_and_wrong_key_rejected(self):
        result=self.produce()
        for suffix in ('.log','.ex5','.mq5'):
            path=next(self.output.glob('*'+suffix));raw=path.read_bytes()
            path.write_bytes(raw+b'CORRUPT')
            with self.assertRaises(PermissionError):self.verify(result)
            path.write_bytes(raw)
        wrong=PilotTrust(self.f.trust.root,b'w'*32)
        with self.assertRaises(PermissionError):self.verify(result,trust=wrong)

    def test_cas_corruption_and_changed_scope_rejected(self):
        result=self.produce()
        with patch('strategy_factory.compile_shared_auth.shared_code_scope',return_value={'changed':True}):
            with self.assertRaises(PermissionError):self.verify(result)
        path=next((self.store.root/'objects').iterdir());path.write_bytes(b'bad')
        with self.assertRaises(ValueError):self.verify(result)

    def test_incomplete_production_never_issues_envelope_and_no_automatic_retry(self):
        self.f.backend.mode='interrupt'
        with self.assertRaises(InterruptedError):self.produce()
        ledger=SharedEnvelopeLedger(self.f.trust,opt_in=True)
        with self.assertRaises(PermissionError):ledger.authenticated({})
        self.output=self.f.root/'no_retry'
        with self.assertRaises(sqlite3.IntegrityError):self.produce()
        self.assertEqual(self.f.backend.calls,1)

    def test_native_and_non_opt_in_refused_before_invocation(self):
        with self.assertRaises(PermissionError):self.produce(opt_in=False)
        with self.assertRaises(PermissionError):self.produce(backend=NativeCompiler())
        self.f.trust.native=True
        with self.assertRaises(PermissionError):self.produce()
        self.assertEqual(self.f.backend.calls,0)

    def test_two_independent_new_invocations_share_single_persistent_input_set(self):
        first=self.produce()
        root=self.f.root/'second_trust';root.mkdir()
        second_trust=PilotTrust(root,b't'*32)
        second=self.f.root/'independent_output'
        result=produce_authenticated_shared(self.f.package,second,store=self.store,
            trust=second_trust,backend=self.f.backend,opt_in=True)
        self.assertNotEqual(first['invocation_id'],result['invocation_id'])
        self.assertEqual(self.f.backend.calls,2)
        self.assertEqual(len(list((self.store.root/'objects').iterdir())),8)
        self.assertEqual(len(list((self.store.root/'references').iterdir())),16)
        for folder in (self.output,second):
            self.assertFalse(any(p.suffix=='.snapshot' for p in folder.iterdir()))
        verify_authenticated_shared(self.f.package,second,store=self.store,
            trust=second_trust,attestation=result['attestation'],opt_in=True)

    def test_consumption_rechecks_bytes_and_preserves_candidate_package(self):
        before={p.name:p.read_bytes() for p in self.f.package.iterdir()}
        result=self.produce()
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.f.package.iterdir()})
        path=next(self.output.glob('*.ex5'));path.write_bytes(b'altered before handoff')
        ledger=SharedEnvelopeLedger(self.f.trust,opt_in=True)
        with self.assertRaises(PermissionError):
            ledger.consume_offline(result['attestation'],run_id='bad',package=self.f.package,store=self.store)
        with ledger.ledger.db() as db:
            self.assertEqual(db.execute('SELECT state FROM shared').fetchone()[0],'issued')

    def test_cas_failure_after_compile_never_issues_shared_authority(self):
        self.store.max_bytes=self.store.usage_bytes()
        with self.assertRaises(ValueError):self.produce()
        self.assertEqual(self.f.backend.calls,1)
        ledger=SharedEnvelopeLedger(self.f.trust,opt_in=True)
        with self.assertRaises(PermissionError):ledger.authenticated({})
        retained=list(self.output.parent.glob('.sf_shared_producer_*/quarantine/Compile_*/compiler.snapshot'))
        self.assertEqual(len(retained),1)

    def test_stored_attestation_and_output_alias_cannot_substitute_anchor(self):
        result=self.produce()
        path=self.output/'shared_attestation.json';path.write_text('{}')
        with self.assertRaises(PermissionError):self.verify(result)
        alias=self.f.root/'x'/'..'/'package'/'forbidden'
        self.output=alias
        with self.assertRaises(ValueError):self.produce()

    def test_copied_ledgers_with_same_key_cannot_replay_in_another_issuer_root(self):
        import shutil
        result=self.produce()
        clone=self.f.root/'cloned_issuer'
        shutil.copytree(self.f.trust.root,clone)
        copied=PilotTrust(clone,b't'*32)
        with self.assertRaisesRegex(PermissionError,'issuer namespace'):
            self.verify(result,trust=copied)


if __name__=='__main__':unittest.main()
