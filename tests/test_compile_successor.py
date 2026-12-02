"""Successor authorization acceptance; synthetic compilers only, no native processes."""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch
import test_compile_producer as fixtures
from strategy_factory.analysis import write_artifact
from strategy_factory.batch_control import BatchController
from strategy_factory.batch_manifest import fingerprint
from strategy_factory.compile_successor import SuccessorAdmission,PREDECESSOR_BATCH,sha

class SuccessorTests(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.ProducerTests('test_producer_receipt_policy_and_independent_authentication_integrate');self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.r=self.f.produce();self.trust=self.f.trust
        self.old=self.f.plan(self.r);self.old['manifest']['batch_id']=PREDECESSOR_BATCH
        self.pred=self.f.root/'old_worker';controller=BatchController(self.pred);controller.plan(self.old['manifest'])
        write_artifact(self.pred/PREDECESSOR_BATCH/'experiment.json',self.old)
        with controller._db() as db:
            _,state=controller._load(db,PREDECESSOR_BATCH)
            state.update(mode='native',experiment_sha256=fingerprint(self.old),status='executing');controller._save(db,PREDECESSOR_BATCH,state)
            state['status']='blocked';controller._save(db,PREDECESSOR_BATCH,state)
        self.oldrid=self.trust.bind(self.r['attestation'],self.old)
        self.new=deepcopy(self.old);self.new['manifest']['batch_id']='synthetic-final-canary'
        self.new['manifest']['strategies'][0]['ea']['path']=self.trust.authenticated(self.r['attestation'])['compiled_path']
        self.new['manifest']['budget'].update(timeout_batch_seconds=300,max_artifact_bytes=64*1024**2,max_run_artifact_bytes=64*1024**2)
        self.a=SuccessorAdmission(self.trust)
        self.files=[self.pred/'control.sqlite',self.pred/PREDECESSOR_BATCH/'manifest.json',self.pred/PREDECESSOR_BATCH/'experiment.json',self.trust.root/'ledger.sqlite']
        self.hashes={str(p):sha(p) for p in self.files}
    def bind(self):return self.a.bind(self.r['attestation'],self.new,predecessor_root=self.pred)
    def unchanged(self):self.assertEqual(self.hashes,{str(p):sha(p) for p in self.files})

    def test_successor_preserves_predecessor_and_authorizes_exactly_one_consumption(self):
        decision,rid=self.bind();self.assertNotEqual(rid,self.oldrid);self.unchanged()
        with patch.object(self.trust,'check_run',return_value={'assessment':'eligible_offline'}) as verify:
            self.a.check({},rid,decision,consume=True)
            verify.assert_called_with(self.r['attestation'],{},self.oldrid,consume=False)
            self.a.check({},rid,decision)
            with self.assertRaisesRegex(PermissionError,'already_consumed'):self.a.check({},rid,decision,consume=True)
            with self.assertRaisesRegex(PermissionError,'superseded'):self.a.check_original({},self.oldrid,{'attestation':self.r['attestation']},consume=True)
        self.unchanged()
        with self.a.db() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM consumption').fetchone()[0],1)

    def test_second_binding_or_competing_writer_cannot_create_another_successor(self):
        decision,rid=self.bind();other=SuccessorAdmission(self.trust)
        with self.assertRaises(sqlite3.IntegrityError):other.bind(self.r['attestation'],self.new,predecessor_root=self.pred)
        with patch.object(self.trust,'check_run',return_value={}):
            self.a.check({},rid,decision,consume=True)
            with self.assertRaises(PermissionError):other.check({},rid,decision,consume=True)
        self.unchanged()

    def test_wrong_budget_candidate_binary_source_or_inputs_are_rejected(self):
        baseline=deepcopy(self.new)
        for field,value in [('timeout_batch_seconds',180),('timeout_batch_seconds',299),('timeout_per_test_seconds',181),('max_backtests',2)]:
            self.new=deepcopy(baseline);self.new['manifest']['budget'][field]=value
            with self.assertRaises((ValueError,PermissionError)):self.bind()
        for field in ('compiled_sha256','source_sha256'):
            self.new=deepcopy(baseline);self.new['manifest']['strategies'][0]['ea'][field]='a'*64
            with self.assertRaises((ValueError,PermissionError)):self.bind()
        self.new=deepcopy(baseline);self.new['manifest']['runs'][0]['inputs']={'InpRunId':'wrong'}
        with self.assertRaises(PermissionError):self.bind()
        self.unchanged()

    def test_nonzero_old_dispatch_or_attempt_prevents_readmission(self):
        with self.trust.db() as db:db.execute('UPDATE pilot SET dispatched=1')
        with self.assertRaisesRegex(PermissionError,'dispatch_not_zero'):self.bind()
        with self.trust.db() as db:db.execute('UPDATE pilot SET dispatched=0')
        with sqlite3.connect(self.pred/'control.sqlite') as db:
            state=json.loads(db.execute('SELECT state FROM batches').fetchone()[0])
            next(iter(state['runs'].values()))['attempts']=[{'attempt':1}]
            db.execute('UPDATE batches SET state=?',(json.dumps(state),))
        with self.assertRaisesRegex(PermissionError,'unconsumed_blocked'):self.bind()

    def test_rehashed_record_wrong_run_or_code_cannot_authenticate(self):
        decision,rid=self.bind()
        with self.assertRaises(PermissionError):self.a.check({},'local_'+'f'*32,decision)
        bad=deepcopy(decision);bad['successor_sha256']='b'*64
        with self.assertRaises(PermissionError):self.a.check({},rid,bad)
        with patch('strategy_factory.compile_successor.verifier_scope',return_value={}):
            with self.assertRaises(PermissionError):self.a.check({},rid,decision)
        with self.a.db() as db:
            record=json.loads(db.execute('SELECT record FROM successor').fetchone()[0]);record['run_id']='local_'+'f'*32
            db.execute('UPDATE successor SET record=?',(json.dumps(record),))
        with self.assertRaises(PermissionError):self.a.check({},rid,decision)
        self.unchanged()

    def test_predecessor_byte_change_is_detected_even_when_semantics_match(self):
        decision,rid=self.bind()
        path=self.pred/PREDECESSOR_BATCH/'manifest.json'
        path.write_text(json.dumps(json.loads(path.read_text()),separators=(',',':')))
        with self.assertRaisesRegex(PermissionError,'predecessor_evidence_changed'):self.a.check({},rid,decision)

    def test_synthetic_authority_never_becomes_native_permission(self):
        decision,rid=self.bind()
        with self.assertRaisesRegex(PermissionError,'synthetic_trust'):self.a.check({},rid,decision)
        self.unchanged()

if __name__=='__main__':unittest.main()
