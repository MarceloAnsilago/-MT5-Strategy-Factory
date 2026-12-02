"""Offline policy adversarial fixtures. No real compiler or native invocation."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
from unittest.mock import patch
import test_compile_receipt as receipt_fixtures
from strategy_factory.compile_receipt import validate_compile_receipt
from strategy_factory.compile_policy import assess_code1
from strategy_factory.batch_manifest import fingerprint
from strategy_factory.dedicated_sfo09 import validate_launch_gate,_scope

class CompilePolicyTests(unittest.TestCase):
    def setUp(self):
        f=receipt_fixtures.CompilationReceiptTests('test_coherent_cli_read_only_and_no_native_boundary');f.setUp();self.addCleanup(f.doCleanups);self.f=f
        f.record['exit_code']=1
        f.record['compiler']['name']='SYNTHETIC Factory';f.record['compiler']['version']='5.0.0.6363'
        self.log=(f.expected+' : information: compiling '+f.expected+'\r\n'+f.expected+' : information: including C:\\INCLUDES\\Trade\\Trade.mqh\r\n : information: generating code\r\n : information: generating code 50%\r\n : information: generating code 100%\r\n : information: code generated\r\nResult: 0 errors, 0 warnings, 123 ms elapsed, cpu=\'X64 Regular\'\r\n')
        f.record['log']=f.artifact('compile.log',self.log.encode('utf-16'));f.write()
        self.compiler=dict(name='SYNTHETIC Factory',version='5.0.0.6363',build=6363,sha256=f.record['compiler']['executable']['sha256'])
        self.policy=dict(schema_version='sf-o10-code1-offline-1',mode='offline_only',approved_compilers=[self.compiler])
        v=validate_compile_receipt(f.package,f.receipt)
        self.capture=dict(schema_version='compilation-invocation-1',invocation_id='a'*32,evidence_kind='synthetic',receipt_sha256=v['receipt_sha256'],candidate_id=v['candidate']['candidate_id'],package_manifest_sha256=v['package_manifest_sha256'],expected_source_path=f.expected,include_root='C:\\INCLUDES',compiler=self.compiler,source_before=v['source']['sha256'],source_after=v['source']['sha256'],dependencies_before=v['dependencies'],dependencies_after=v['dependencies'],compiler_before=self.compiler['sha256'],compiler_after=self.compiler['sha256'],log_sha256=v['log']['sha256'],ex5_sha256=v['ex5']['sha256'],exit_code=1,launch_count=1,directory_created_exclusively=True,log_absent_before=True,ex5_absent_before=True,process_terminated=True,timed_out=False,started_ns=100,finished_ns=200,ex5_mtime_ns=150,log_mtime_ns=180,timeout_seconds=60)
        self.capture.update(log_complete=True,log_size_bytes=(f.evidence/'compile.log').stat().st_size)

    def assess(self,**kwargs):
        return assess_code1(self.f.package,self.f.receipt,self.capture,expected_capture_sha256=kwargs.pop('expected_capture_sha256',fingerprint(self.capture)),opt_in=kwargs.pop('opt_in',True),policy=self.policy,**kwargs)

    def change_log(self,text):
        self.f.record['log']=self.f.artifact('compile.log',text.encode('utf-16'));self.f.write()
        self.capture.update(log_sha256=self.f.record['log']['sha256'],receipt_sha256=__import__('hashlib').sha256(self.f.receipt.read_bytes()).hexdigest(),log_size_bytes=(self.f.evidence/'compile.log').stat().st_size)

    def test_positive_is_deterministic_read_only_and_never_native_approval(self):
        before={str(p):p.read_bytes() for p in self.f.root.rglob('*') if p.is_file()}
        with patch('subprocess.Popen',side_effect=AssertionError('native')),patch('subprocess.run',side_effect=AssertionError('native')):
            a=self.assess();self.assertEqual(a,self.assess())
        self.assertEqual(a['assessment'],'eligible_offline');self.assertEqual(a['original_exit_code'],1)
        self.assertEqual(a['original_status'],'review_required');self.assertFalse(a['production_approved'])
        self.assertFalse(a['invocation_authenticated']);self.assertFalse(a['native_execution_authorized'])
        self.assertEqual(before,{str(p):p.read_bytes() for p in self.f.root.rglob('*') if p.is_file()})

    def test_opt_in_required(self):
        with self.assertRaises(PermissionError):self.assess(opt_in=False)

    def test_false_freshness_timeout_multiple_launches_and_clocks_rejected(self):
        original=deepcopy(self.capture)
        for key,value in [('log_absent_before',False),('ex5_absent_before',False),('directory_created_exclusively',False),('process_terminated',False),('timed_out',True),('launch_count',2),('launch_count',True),('ex5_mtime_ns',99),('log_mtime_ns',201),('finished_ns',100),('started_ns',True),('timeout_seconds',0),('timeout_seconds',601),('finished_ns',1000*10**9),('log_complete',False),('log_size_bytes',1)]:
            with self.subTest(key=key,value=value):
                self.capture=deepcopy(original);self.capture[key]=value
                self.assertEqual(self.assess()['assessment'],'rejected_offline')

    def test_candidate_receipt_dependencies_and_compiler_swap_rejected_even_rehashed(self):
        original=deepcopy(self.capture)
        for key in ('candidate_id','receipt_sha256','package_manifest_sha256','source_after','compiler_after','ex5_sha256','log_sha256','expected_source_path'):
            with self.subTest(key=key):
                self.capture=deepcopy(original);self.capture[key]='b'*64
                self.assertEqual(self.assess()['assessment'],'rejected_offline')
        self.capture=deepcopy(original);self.capture['dependencies_after']=[]
        self.assertEqual(self.assess()['assessment'],'rejected_offline')

    def test_unapproved_compiler_build_hash_or_name_rejected(self):
        for key,value in [('build',6361),('version','5.0.0.6361'),('sha256','b'*64),('name','unapproved')]:
            with self.subTest(key=key):
                self.policy=deepcopy(dict(schema_version='sf-o10-code1-offline-1',mode='offline_only',approved_compilers=[self.compiler]))
                self.policy['approved_compilers'][0][key]=value
                if key in ('build','version'):
                    with self.assertRaises(ValueError):self.assess()
                else:self.assertEqual(self.assess()['assessment'],'rejected_offline')

    def test_external_capture_anchor_not_silently_replaced(self):
        anchor=fingerprint(self.capture);self.capture['invocation_id']='b'*32
        self.assertEqual(self.assess(expected_capture_sha256=anchor)['reasons'],['capture_anchor_mismatch'])

    def test_unknown_trailing_truncated_duplicate_or_reordered_log_rejected(self):
        variants=[self.log+'unexpected record\r\n',self.log.replace(' : information: code generated\r\n',''),self.log+self.log,self.log.replace('generating code 50%','generating code 100%'),self.log.replace('Result: 0 errors, 0 warnings','Result: 1 errors, 0 warnings'),self.log.replace('0 warnings','1 warnings'),self.log.replace('including C:\\INCLUDES','including C:\\OTHER'),self.log.replace('cpu=\'X64 Regular\'','cpu=\'unknown\'')]
        for text in variants:
            with self.subTest(text=text[-60:]):
                self.change_log(text);self.assertEqual(self.assess()['assessment'],'rejected_offline')

    def test_bytes_tampered_or_missing_reject_without_launch(self):
        for ref in ('source','ex5','log'):
            path=self.f.evidence/self.f.record[ref]['path'];before=path.read_bytes()
            path.write_bytes(before+b'TAMPER')
            self.assertEqual(self.assess()['assessment'],'rejected_offline');path.write_bytes(before)
        path=self.f.evidence/self.f.record['ex5']['path'];path.unlink()
        self.assertEqual(self.assess()['assessment'],'rejected_offline')

    def test_original_code_zero_or_other_divergence_not_reclassified(self):
        for code in (0,2,-1):
            self.f.record['exit_code']=code;self.f.write()
            self.assertEqual(self.assess()['assessment'],'rejected_offline')

    def test_copied_source_disguised_as_ex5_is_rejected_even_with_new_hashes(self):
        raw=(self.f.evidence/self.f.record['source']['path']).read_bytes()
        self.f.record['ex5']=self.f.artifact(self.f.record['ex5']['path'],raw);self.f.write()
        import hashlib
        self.capture.update(ex5_sha256=self.f.record['ex5']['sha256'],receipt_sha256=hashlib.sha256(self.f.receipt.read_bytes()).hexdigest())
        self.assertEqual(self.assess()['reasons'],['ex5_reuses_a_non_binary_input_or_log'])

    def test_eligible_assessment_cannot_satisfy_native_review_gate(self):
        assessment=self.assess();p=dict(candidate={'candidate_id':'g1_test'},package_manifest_sha256='a'*64,receipt_sha256='b'*64,ex5={'sha256':'c'*64},scenario={})
        rid='local_'+'a'*32
        with patch('strategy_factory.dedicated_sfo09.prepare_profile',return_value=p):
            with self.assertRaisesRegex(PermissionError,'pending_explicit_review'):
                validate_launch_gate(p,package='unused',receipt='unused',scenario={},run_id=rid,authorization=dict(_scope(p,rid),authorized=True),review_decision=assessment,scenario_confirmation={'confirmed':True,'scenario':{}})

if __name__=='__main__':unittest.main()
