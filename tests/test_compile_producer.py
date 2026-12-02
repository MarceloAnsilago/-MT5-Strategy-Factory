"""Synthetic producer/ledger acceptance. No Windows trust bootstrap or native compiler."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch

from strategy_factory.analysis import read_artifact
from strategy_factory.compile_producer import (PilotTrust,NativeCompiler,produce_compilation,
    DEPENDENCIES,SCOPE,code_scope,verify_pilot_review)
from strategy_factory.compile_receipt import validate_compile_receipt
from strategy_factory.prepare import prepare
from strategy_factory.batch_manifest import fingerprint
from strategy_factory.research.experiment_financial import task_identity

ROOT=Path(__file__).resolve().parents[1]

class CompilerFixture:
    simulated=True
    def __init__(self,root,mode='valid'):
        self.root=root;self.mode=mode;self.calls=0
        self.editor=root/'synthetic_compiler';self.editor.write_bytes(b'SYNTHETIC COMPILER NOT EXECUTABLE')
        self.include_root=root/'Include';self.include_root.mkdir()
        for name in DEPENDENCIES:
            p=self.include_root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(('SYNTHETIC '+name).encode())
        self.identity=dict(name='Synthetic Factory',version='5.0.0.6363',build=6363,sha256=hashlib.sha256(self.editor.read_bytes()).hexdigest())
        self.policy=dict(schema_version='sf-o10-code1-offline-1',mode='offline_only',approved_compilers=[self.identity])
    def inspect(self):
        return dict(self.identity,sha256=hashlib.sha256(self.editor.read_bytes()).hexdigest())
    def invoke(self,directory,source,timeout):
        self.calls+=1
        if self.mode=='interrupt':raise InterruptedError('fixture interruption')
        lines=[str(source)+' : information: compiling '+str(source)]
        lines+=[str(source)+' : information: including '+str(self.include_root/name) for name in DEPENDENCIES]
        lines+=[' : information: generating code',' : information: generating code 50%',' : information: generating code 100%',' : information: code generated',"Result: 0 errors, 0 warnings, 1 ms elapsed, cpu='X64 Regular'"]
        text='\r\n'.join(lines)+'\r\n'
        if self.mode=='warning':text=text.replace('0 warnings','1 warnings')
        if self.mode=='error':text=text.replace('0 errors','1 errors')
        if self.mode=='truncated':text='\r\n'.join(lines[:-1])
        (directory/'compile.log').write_bytes(text.encode('utf-16'))
        source.with_suffix('.ex5').write_bytes(b'SYNTHETIC EX5 NOT EXECUTABLE')
        now=time.time_ns()
        for p in (directory/'compile.log',source.with_suffix('.ex5')):os.utime(p,ns=(now,now))
        if self.mode=='compiler_changed':self.editor.write_bytes(b'SWAPPED COMPILER')
        if self.mode=='dependency_changed':(self.include_root/DEPENDENCIES[0]).write_bytes(b'SWAPPED HEADER')
        return 1

class ProducerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.package=self.root/'package';config=ROOT/'config/generator/sf_o10_stage3/package_ema_5_20'
        scenario=read_artifact(config/'scenario.json');scenario.pop('spread',None)
        prepare(read_artifact(config/'spec.json'),scenario,output_root=self.package,generator_version='1.1.0')
        self.store_root=self.root/'independent_trust';self.store_root.mkdir()
        self.trust=PilotTrust(self.store_root,b't'*32)
        self.backend=CompilerFixture(self.root)
    def produce(self):return produce_compilation(self.package,trust=self.trust,backend=self.backend,output=self.root/'quarantine')
    def plan(self,result):
        p=read_artifact(ROOT/'config/batches/sf_o10.stage3.native.json');m=p['manifest'];m['batch_id']='synthetic-producer-pilot'
        m['strategies']=m['strategies'][:1];m['runs']=m['runs'][:1];p['bindings']=p['bindings'][:1]
        m['budget'].update(max_strategies=1,max_backtests=1,max_attempts_per_test=1,timeout_batch_seconds=180)
        m['strategies'][0]['ea'].update(path=str(Path(result['receipt']).with_name(result['capture']['candidate_id']+'.ex5')),compiled_sha256=result['capture']['ex5_sha256'])
        p['bindings'][0]['receipt_sha256']=result['capture']['receipt_sha256']
        return p
    def test_producer_receipt_policy_and_independent_authentication_integrate(self):
        with patch('subprocess.Popen',side_effect=AssertionError('native')),patch('subprocess.run',side_effect=AssertionError('native')):
            r=self.produce()
        self.assertEqual(self.backend.calls,1);self.assertEqual(r['assessment']['assessment'],'eligible_offline')
        self.assertEqual(validate_compile_receipt(self.package,r['receipt'])['status'],'review_required')
        payload=self.trust.authenticated(r['attestation'])
        self.assertEqual(payload['capture'],r['capture']);self.assertFalse(payload['native'])
        self.assertNotIn('signature',json.dumps(payload))
        rid=self.trust.bind(r['attestation'],self.plan(r));self.assertTrue(rid.startswith('local_'))
        with self.assertRaisesRegex(PermissionError,'synthetic_trust'):
            self.trust.check_run(r['attestation'],{},rid)
    def test_replay_second_compilation_and_competing_writer_rejected_before_invocation(self):
        self.produce()
        rival=PilotTrust(self.store_root,b't'*32)
        with self.assertRaises(sqlite3.IntegrityError):
            produce_compilation(self.package,trust=rival,backend=self.backend,output=self.root/'other')
        self.assertEqual(self.backend.calls,1)
    def test_forged_capture_rehash_or_signature_cannot_replace_independent_anchor(self):
        r=self.produce();fake=deepcopy(r['attestation']);fake['payload_sha256']='f'*64
        with self.assertRaisesRegex(PermissionError,'authentication_failed'):self.trust.authenticated(fake)
        fake=deepcopy(r['attestation']);fake['signature']='a'*64
        with self.assertRaises(PermissionError):self.trust.authenticated(fake)
        with self.trust.db() as db:
            payload=json.loads(db.execute('SELECT payload FROM pilot').fetchone()[0]);payload['capture']['ex5_sha256']='f'*64
            db.execute('UPDATE pilot SET payload=?',(json.dumps(payload),))
        with self.assertRaises(PermissionError):self.trust.authenticated(r['attestation'])
    def test_changed_key_or_policy_code_scope_is_rejected(self):
        r=self.produce();wrong=PilotTrust(self.store_root,b'u'*32)
        with self.assertRaises(PermissionError):wrong.authenticated(r['attestation'])
        with patch('strategy_factory.compile_producer.code_scope',return_value={'changed':True}):
            with self.assertRaisesRegex(PermissionError,'scope_changed'):self.trust.authenticated(r['attestation'])
    def test_interruption_and_incomplete_logs_never_publish_an_anchor(self):
        self.backend.mode='interrupt'
        with self.assertRaises(InterruptedError):self.produce()
        with self.assertRaisesRegex(PermissionError,'no_issued'):self.trust.authenticated({})
        with self.assertRaises(sqlite3.IntegrityError):self.produce()
        self.assertEqual(self.backend.calls,1)
    def test_error_warning_truncation_compiler_and_dependency_drift_rejected(self):
        for mode in ('error','warning','truncated','compiler_changed','dependency_changed'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as temp:
                root=Path(temp);backend=CompilerFixture(root,mode);store=root/'trust';store.mkdir();trust=PilotTrust(store,b't'*32)
                with self.assertRaises((ValueError,PermissionError)):
                    produce_compilation(self.package,trust=trust,backend=backend,output=root/'quarantine')
                with self.assertRaises(PermissionError):trust.authenticated({})
                self.assertEqual(backend.calls,1)
    def test_native_backend_cannot_use_test_trust_root(self):
        with self.assertRaisesRegex(PermissionError,'native_trust_store'):
            produce_compilation(self.package,trust=self.trust,backend=NativeCompiler())
        self.assertEqual(self.backend.calls,0)
    def test_backtest_scope_binding_is_unique_and_rejects_artifact_swaps(self):
        r=self.produce();plan=self.plan(r);bad=deepcopy(plan);bad['bindings'][0]['receipt_sha256']='b'*64
        with self.assertRaisesRegex(PermissionError,'scope_mismatch'):self.trust.bind(r['attestation'],bad)
        self.trust.bind(r['attestation'],plan)
        with self.assertRaisesRegex(PermissionError,'already_bound'):self.trust.bind(r['attestation'],plan)
    def test_candidate_side_attestation_and_output_tampering_do_not_authenticate(self):
        r=self.produce();capture=deepcopy(r['capture']);capture['ex5_sha256']='b'*64
        # Candidate may rewrite its capture/attestation, but cannot replace ledger payload.
        p=Path(r['receipt']).parent
        (p/'producer_capture.json').write_text(json.dumps(capture))
        fake=dict(r['attestation'],payload_sha256=fingerprint(capture))
        with self.assertRaises(PermissionError):self.trust.authenticated(fake)
        self.assertEqual(self.trust.authenticated(r['attestation'])['capture'],r['capture'])
    def test_dispatch_consumption_and_receipt_rehash_rejected(self):
        r=self.produce();original=self.trust.authenticated(r['attestation']);rid=self.trust.bind(r['attestation'],self.plan(r))
        # Test only the ledger transition using a mock native attester. Native API
        # never accepts this temporary root or synthetic producer as an authority.
        profile=dict(receipt_sha256=original['capture']['receipt_sha256'],candidate={'candidate_id':original['capture']['candidate_id']},ex5={'sha256':original['capture']['ex5_sha256']},compiled_path=original['compiled_path'],package_manifest_sha256=original['capture']['package_manifest_sha256'],source_sha256=original['capture']['source_before'],scenario=original['scenario'])
        self.trust.native=True
        with patch.object(self.trust,'authenticated',return_value=original),patch('strategy_factory.compile_producer.assess_code1',return_value={'assessment':'eligible_offline'}):
            self.trust.check_run(r['attestation'],profile,rid,consume=True)
            with self.assertRaisesRegex(PermissionError,'already_consumed'):self.trust.check_run(r['attestation'],profile,rid,consume=True)
            with self.assertRaisesRegex(PermissionError,'run_scope'):self.trust.check_run(r['attestation'],profile,'local_'+'f'*32)
        # Rehashed artifact data are still checked against authenticated capture.
        self.trust.native=False
        ex5=Path(original['compiled_path']);ex5.write_bytes(b'TAMPERED')
        from strategy_factory.compile_policy import assess_code1
        v=assess_code1(self.package,r['receipt'],r['capture'],expected_capture_sha256=fingerprint(r['capture']),opt_in=True,policy=self.backend.policy)
        self.assertEqual(v['assessment'],'rejected_offline')

    def test_native_gate_delegates_pilot_authentication_and_preserves_manual_path(self):
        from strategy_factory.dedicated_sfo09 import validate_launch_gate,_scope
        p=dict(candidate={'candidate_id':'g1_test'},package_manifest_sha256='a'*64,
            receipt_sha256='b'*64,ex5={'sha256':'c'*64},scenario={})
        rid='local_'+'a'*32
        args=dict(package='unused',receipt='unused',scenario={},run_id=rid,
            authorization=dict(_scope(p,rid),authorized=True),scenario_confirmation={'confirmed':True,'scenario':{}})
        decision={'decision':'accept_authenticated_pilot_policy','attestation':{'scope':'synthetic'}}
        with patch('strategy_factory.dedicated_sfo09.prepare_profile',return_value=p),patch('strategy_factory.compile_producer.verify_pilot_review') as verify:
            self.assertEqual(validate_launch_gate(p,**args,review_decision=decision),p)
            verify.assert_called_once_with(p,rid,decision)
            verify.side_effect=PermissionError('forged')
            with self.assertRaises(PermissionError):validate_launch_gate(p,**args,review_decision=decision)
            manual=dict(receipt_sha256=p['receipt_sha256'],exit_code=1,decision='accept_this_receipt_divergence')
            self.assertEqual(validate_launch_gate(p,**args,review_decision=manual),p)

    def test_worker_consumes_authentication_before_constructing_backend(self):
        import test_experiment_native as fixtures
        f=fixtures.NativeWorkerTests('test_three_ordered_handoffs_and_no_replay');f.setUp();self.addCleanup(f.doCleanups)
        for t in f.tasks.values():t['review_decision']={'decision':'accept_authenticated_pilot_policy','attestation':{'scope':'synthetic'}}
        consumed=[]
        def verify(profile,rid,decision,*,consume=False):
            if consume:
                self.assertEqual(f.backend.call_count,len(consumed));consumed.append(rid)
        with patch('strategy_factory.compile_producer.verify_pilot_review',side_effect=verify):
            self.assertEqual(f.worker.execute(f.batch,f.tasks)['status'],'completed')
        self.assertEqual(len(consumed),3)

if __name__=='__main__':unittest.main()
