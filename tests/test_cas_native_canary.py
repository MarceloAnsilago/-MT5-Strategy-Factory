"""Finite adapter tests; native OS entry never runs in this suite."""
from copy import deepcopy
from pathlib import Path
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch,MagicMock

import test_compile_producer as fixtures
from strategy_factory.analysis import read_artifact
from strategy_factory.cas_native_canary import CanaryBridge,ROOT,FREE,DOMAIN


class NativeCASAdapterTests(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.ProducerTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.bridge=CanaryBridge(self.f.root/'bundle',trust_root=self.f.root/'new_trust')
        self.addCleanup(self.bridge.close)
        self.bridge.create_trust(test_key=b'n'*32)

    def compile(self):return self.bridge.compile(self.f.package,backend=self.f.backend)

    def plan(self):
        b=self.bridge;p=b.record['producer'];capture=p['capture']
        doc=read_artifact(ROOT/'config/batches/sf_o10.final_canary.json')
        m=doc['manifest'];m['batch_id']='sf-o11-3b-offline-canary'
        m['budget']['min_free_disk_bytes']=FREE
        m['strategies'][0]['ea'].update(path=p['compiled_path'],compiled_sha256=capture['ex5_sha256'])
        doc['bindings'][0]['receipt_sha256']=capture['receipt_sha256']
        return doc

    def bind(self):
        self.compile();plan=self.plan();tasks=self.bridge.bind(plan)
        return plan,tasks

    def test_official_sources_and_global_modules_not_modified(self):
        import strategy_factory.compile_producer as original
        original_scope=original.SCOPE
        self.compile();self.bridge.verify()
        self.assertEqual(original.SCOPE,original_scope)
        self.assertNotEqual(self.bridge.core.SCOPE,original_scope)
        self.assertEqual(Path(original.__file__).read_bytes(),Path(self.bridge.core.__file__).read_bytes())
        self.assertEqual(self.f.backend.calls,1)

    def test_spec_inputs_are_prepared_and_match_known_manifest_before_native_setup(self):
        from strategy_factory.cas_native_canary import prepare_canary_package
        from strategy_factory.prepare_profile import _BINDING
        output=self.f.root/'fresh_prepared_package'
        with patch('subprocess.Popen',side_effect=AssertionError('native process')):
            valid=prepare_canary_package(output)
        self.assertEqual(valid['manifest_sha256'],_BINDING['manifest_sha256'])
        self.assertTrue((output/'manifest.json').is_file())

    def test_authenticated_gate_accepts_exact_scope_and_preserves_code_one(self):
        plan,tasks=self.bind();b=self.bridge;t=next(iter(tasks.values()))
        profile=b.profile_module.prepare_profile(t['package'],t['receipt'],t['scenario'])
        result=b.gate(profile,**dict(t,run_id=b.run_id))
        self.assertEqual(result['compilation_exit_code'],1)
        self.assertEqual(result['compilation_status'],'review_required')
        with self.assertRaises(PermissionError):b.consume(b.run_id)

    def test_manual_old_token_and_scenario_substitution_are_rejected(self):
        plan,tasks=self.bind();b=self.bridge;t=next(iter(tasks.values()))
        profile=b.profile_module.prepare_profile(t['package'],t['receipt'],t['scenario'])
        for review in ({'decision':'accept_this_receipt_divergence'},
                       {'decision':'accept_authenticated_successor_policy'},{}):
            with self.assertRaises(PermissionError):b.gate(profile,**dict(t,run_id=b.run_id,review_decision=review))
        bad=deepcopy(t);bad['scenario_confirmation']=dict(confirmed=True,scenario=dict(t['scenario'],symbol='OTHER'))
        with self.assertRaises(PermissionError):b.gate(profile,**dict(bad,run_id=b.run_id))

    def test_replay_compile_bind_and_dispatch_rejected(self):
        plan,tasks=self.bind();b=self.bridge
        with self.assertRaises((FileExistsError,sqlite3.IntegrityError)):self.compile()
        with self.assertRaises(PermissionError):b.bind(plan)
        # Transaction-only mock: no native initializer or process is called.
        with patch.object(b,'native',True):
            b.consume(b.run_id)
            with self.assertRaises(PermissionError):b.consume(b.run_id)
        self.assertEqual(self.f.backend.calls,1)

    def test_wrong_budgets_rejected_before_binding(self):
        self.compile();b=self.bridge
        for key,value in [('max_backtests',2),('timeout_batch_seconds',180),('timeout_per_test_seconds',179),('min_free_disk_bytes',FREE-1)]:
            plan=self.plan();plan['manifest']['budget'][key]=value
            with self.assertRaises((PermissionError,ValueError)):b.bind(plan)

    def test_envelope_log_ex5_and_cas_tampering_fail_closed(self):
        self.compile();b=self.bridge
        for name in ('shared_envelope.json','compile.log',next(b.output.glob('*.ex5')).name):
            path=b.output/name;raw=path.read_bytes();path.write_bytes(raw+b'TAMPER')
            with self.assertRaises((PermissionError,ValueError)):b.verify()
            path.write_bytes(raw)
        path=next((b.store.root/'objects').iterdir());path.write_bytes(b'CORRUPT')
        with self.assertRaises(ValueError):b.verify()

    def test_native_namespace_and_acl_guard_refuse_test_paths(self):
        with self.assertRaises(PermissionError):CanaryBridge(self.f.root/'native',native=True)
        with self.assertRaises(PermissionError):self.bridge.acl(self.f.root/'wrong',create=True)
        with self.assertRaises(PermissionError):self.bridge.compile(self.f.package)
        self.assertEqual(self.f.backend.calls,0)

    def test_acl_script_is_fixed_and_dpapi_roundtrip_uses_existing_implementation(self):
        from strategy_factory.cas_native_canary import TRUST
        b=self.bridge
        with patch.object(b,'native',True),patch.object(b.core,'_ps',return_value='verified') as ps:
            b.acl(TRUST,create=True)
            script=ps.call_args.args[0]
            self.assertIn(str(TRUST),script)
            self.assertIn('AreAccessRulesProtected',script)
            self.assertIn('S-1-5-18',script)
        # The original DPAPI method remains byte-identical; the native preflight
        # must execute its real protected write/read roundtrip before compilation.
        import strategy_factory.compile_producer as original
        self.assertEqual(b.core._dpapi.__code__.co_code,original._dpapi.__code__.co_code)

    def test_backend_consumption_precedes_any_os_initialization(self):
        plan,tasks=self.bind();b=self.bridge;t=next(iter(tasks.values()))
        profile=b.profile_module.prepare_profile(t['package'],t['receipt'],t['scenario'])
        with patch.object(b.dedicated.NativeSFO09Backend,'_initialize',side_effect=AssertionError('OS called')):
            with self.assertRaisesRegex(PermissionError,'synthetic authority'):
                b.dedicated.NativeSFO09Backend(profile,**dict(t,run_id=b.run_id))

    def test_runtime_freshness_or_environment_failure_blocks_old_gate(self):
        plan,tasks=self.bind();b=self.bridge;t=next(iter(tasks.values()))
        profile=b.profile_module.prepare_profile(t['package'],t['receipt'],t['scenario'])
        b.runtime_check=MagicMock(side_effect=PermissionError('expired demo or drift'))
        with self.assertRaisesRegex(PermissionError,'expired demo'):
            b.gate(profile,**dict(t,run_id=b.run_id))

    def test_wall_budget_and_stream_budget_fail_closed(self):
        from strategy_factory.run_cas_native_canary import Budget,Storage
        budget=Budget()
        with patch('strategy_factory.run_cas_native_canary.time.monotonic',return_value=budget.started+901):
            with self.assertRaises(TimeoutError):budget.check()
        storage=Storage(Budget(),[],{})
        with patch('strategy_factory.run_cas_native_canary.files',return_value={'new':(513*1024**2,513*1024**2)}):
            with self.assertRaises(ValueError):storage.checkpoint('controlled overbudget')

    def test_demo_900_ttl_requires_complete_worker_plus_margin(self):
        from strategy_factory.run_cas_native_canary import proof_age
        from datetime import datetime
        data=self.f.root/'demo';(data/'logs').mkdir(parents=True)
        (data/'logs/20261202.log').write_text("a\tb\t12:00:00.000\tNetwork\t'123' authorized on MetaQuotes-Demo\n")
        backend=MagicMock();backend.data=data;backend._demo.return_value=True
        backend._identity.return_value=('123','MetaQuotes-Demo')
        epoch=datetime(2026,12,2,12).timestamp()
        with patch('strategy_factory.run_cas_native_canary.time.time',return_value=epoch+540):
            self.assertEqual(proof_age(backend),540)
        with patch('strategy_factory.run_cas_native_canary.time.time',return_value=epoch+541):
            with self.assertRaises(PermissionError):proof_age(backend)

    def test_source_drift_and_wrong_mac_are_not_reanchored(self):
        result=self.compile();b=self.bridge
        fake=dict(result['token'],signature='f'*64)
        with self.assertRaises(PermissionError):b.verify(fake)
        b.scope=dict(b.scope,**{'strategy_factory/compile_policy.py':'0'*64})
        with self.assertRaises(PermissionError):b.verify()

    def test_closed_view_verifies_using_cas_without_persistent_snapshots(self):
        self.bind();b=self.bridge;view=Path(b.record['producer']['receipt']).parent
        b.finish();self.assertFalse(view.exists());b.verify()
        with b.materialized() as receipt:
            p=b.record['producer'];profile=b.profile_module.prepare_profile(p['package'],receipt,dict(p['scenario'],spread=None))
            self.assertEqual(profile['receipt_sha256'],p['capture']['receipt_sha256'])
            self.assertEqual(profile['compiled_path'],p['compiled_path'])
        self.assertFalse(list(b.output.glob('*.snapshot')))

    def test_official_worker_ledger_dispatch_and_no_replay_with_mocked_os(self):
        plan,tasks=self.bind();b=self.bridge
        worker=b.worker_module.NativeExperimentWorker(self.f.root/'worker',free_bytes=lambda:10**12)
        worker.plan(plan)
        profile=b.profile_module.prepare_profile(next(iter(tasks.values()))['package'],next(iter(tasks.values()))['receipt'],next(iter(tasks.values()))['scenario'])
        directory=self.f.root/b.run_id;directory.mkdir()
        captured=dict(evidence_kind='observed',original_status='completed',run_id=b.run_id,
            candidate_id=profile['candidate']['candidate_id'],compilation_receipt_sha256=profile['receipt_sha256'],artifacts={'attempt.json':'a'*64})
        with patch.object(b.worker_module,'NativeSFO09Backend') as backend,patch.object(b.worker_module,'RestrictedSFO09Executor') as executor,patch.object(b.worker_module,'collect_sfo09',return_value=captured):
            executor.return_value.run_restricted.return_value=directory
            state=worker.execute(plan['manifest']['batch_id'],tasks)
            self.assertEqual(state['status'],'completed')
            self.assertEqual(backend.call_count,1)
            with self.assertRaises(b.module('batch_control').BatchBlocked):worker.execute(plan['manifest']['batch_id'],tasks)


if __name__=='__main__':unittest.main()
