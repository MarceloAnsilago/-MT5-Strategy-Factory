"""Mocked native dispatch only; never opens MT5 or uses machine compilation files."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from strategy_factory.analysis import read_artifact
from strategy_factory.batch_control import BatchBlocked
from strategy_factory.dedicated_sfo09 import _scope
from strategy_factory.research.experiment_native import NativeExperimentWorker
from strategy_factory.research.experiment_financial import native_call_contract
from strategy_factory.prepare_profile import admitted_bindings, native_expert
from strategy_factory.prepare import prepare
from strategy_factory.validate_package import validate_package

ROOT=Path(__file__).resolve().parents[1]


class NativeAdmissionTests(unittest.TestCase):
    def test_three_packages_regenerate_exact_pinned_identities_and_destinations(self):
        bindings=[b for b in admitted_bindings() if '/SFO10/' in b['compiled_path'].replace('\\','/')]
        self.assertEqual(len(bindings),3)
        with tempfile.TemporaryDirectory() as temp:
            for periods,binding in zip(('5_20','8_21','9_21'),bindings):
                spec=ROOT/'config/generator/sf_o10_stage3'/('package_ema_'+periods)
                output=Path(temp)/periods
                scenario=read_artifact(spec/'scenario.json');scenario.pop('spread',None)
                prepare(read_artifact(spec/'spec.json'),scenario,
                        output_root=output,generator_version='1.1.0')
                result=validate_package(output)
                self.assertEqual(result['manifest_sha256'],binding['manifest_sha256'])
                self.assertEqual(result['candidate']['source_sha256'],binding['source_sha256'])
                profile=dict(candidate=result['candidate'],receipt_sha256=binding['receipt_sha256'],
                             ex5={'path':result['candidate']['source_file'].replace('.mq5','.ex5')})
                self.assertEqual(str(native_expert(profile)),binding['compiled_path'])

class NativeWorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.plan=read_artifact(ROOT/'config/batches/sf_o10.stage3.native.json')
        self.worker=NativeExperimentWorker(self.root/'ledger',free_bytes=lambda:10**12)
        self.worker.plan(self.plan);self.batch=self.plan['manifest']['batch_id']
        self.profiles={};self.tasks={};self.calls={}
        for run,binding,strategy in zip(self.plan['manifest']['runs'],self.plan['bindings'],self.plan['manifest']['strategies']):
            key=run['run_id'];profile=dict(candidate=dict(candidate_id=run['strategy_id']),
                package_manifest_sha256=binding['candidate_manifest_sha256'],receipt_sha256=binding['receipt_sha256'],
                source_sha256=strategy['ea']['source_sha256'],ex5=dict(sha256=strategy['ea']['compiled_sha256']),
                scenario=dict(run['parameters'],spread=None))
            self.profiles[key]=profile
            call=native_call_contract(self.plan,key,profile=profile,package=key,receipt=key,state_root=self.root)
            task=dict(package=key,receipt=key,scenario=profile['scenario'],
                authorization=dict(_scope(profile,call['run_id']),authorized=True),
                review_decision=dict(receipt_sha256=profile['receipt_sha256'],exit_code=1,decision='accept_this_receipt_divergence'),
                scenario_confirmation=dict(confirmed=True,scenario=profile['scenario']))
            self.tasks[key]=task;self.calls[call['run_id']]=key
        for name in ('strategy_factory.research.experiment_native.prepare_profile','strategy_factory.dedicated_sfo09.prepare_profile'):
            p=patch(name,side_effect=lambda package,receipt,scenario:self.profiles[package]);p.start();self.addCleanup(p.stop)
        self.backend=patch('strategy_factory.research.experiment_native.NativeSFO09Backend').start();self.addCleanup(patch.stopall)
        self.executor=patch('strategy_factory.research.experiment_native.RestrictedSFO09Executor').start().return_value
        def execute(**call):
            directory=self.root/call['run_id'];directory.mkdir();return directory
        self.executor.run_restricted.side_effect=execute
        def collect(directory,**kwargs):
            key=self.calls[directory.name];p=self.profiles[key]
            return dict(evidence_kind='observed',original_status='completed',run_id=directory.name,
                candidate_id=p['candidate']['candidate_id'],compilation_receipt_sha256=p['receipt_sha256'],artifacts={'attempt.json':'a'*64})
        self.collect=patch('strategy_factory.research.experiment_native.collect_sfo09',side_effect=collect).start()

    def test_three_ordered_handoffs_and_no_replay(self):
        state=self.worker.execute(self.batch,self.tasks)
        self.assertEqual(state['status'],'completed')
        self.assertEqual([self.calls[c.kwargs['run_id']] for c in self.executor.run_restricted.call_args_list],list(self.tasks))
        self.assertTrue(all(len(r['attempts'])==1 and r['status']=='completed' for r in state['runs'].values()))
        with self.assertRaises(BatchBlocked):self.worker.execute(self.batch,self.tasks)
        self.assertEqual(self.backend.call_count,3)

    def test_missing_last_receipt_review_blocks_every_dispatch(self):
        self.tasks['ema-9-21']['review_decision']=None
        with self.assertRaisesRegex(PermissionError,'pending_explicit_review'):self.worker.execute(self.batch,self.tasks)
        self.backend.assert_not_called()
        self.assertTrue(all(not r['attempts'] for r in self.worker.status(self.batch)['runs'].values()))

    def test_second_failure_stops_third_and_preserves_first(self):
        original=self.executor.run_restricted.side_effect
        def execute(**call):
            if self.calls[call['run_id']]=='ema-8-21':raise TimeoutError('mock')
            return original(**call)
        self.executor.run_restricted.side_effect=execute
        with self.assertRaises(TimeoutError):self.worker.execute(self.batch,self.tasks)
        state=self.worker.status(self.batch)
        self.assertEqual(state['runs']['ema-5-20']['status'],'completed')
        self.assertEqual(state['runs']['ema-8-21']['status'],'interrupted')
        self.assertFalse(state['runs']['ema-9-21']['attempts'])
        with self.assertRaises(BatchBlocked):self.worker.execute(self.batch,self.tasks)

    def test_forged_or_wrong_task_capture_stops_batch(self):
        self.collect.side_effect=lambda *a,**kw:dict(evidence_kind='synthetic')
        with self.assertRaises(ValueError):self.worker.execute(self.batch,self.tasks)
        self.assertEqual(self.backend.call_count,1)

    def test_binding_mutation_and_limits_rejected(self):
        target=self.root/'ledger'/self.batch/'experiment.json'
        document=json.loads(target.read_text());document['bindings'][0]['receipt_sha256']='b'*64
        target.write_text(json.dumps(document))
        with self.assertRaises(BatchBlocked):self.worker.execute(self.batch,self.tasks)
        bad=deepcopy(self.plan);bad['manifest']['budget']['max_backtests']=4
        with self.assertRaisesRegex(ValueError,'limits'):self.worker.plan(bad)
        self.backend.assert_not_called()

    def test_cancellation_prevents_dispatch(self):
        self.worker.cancel(self.batch)
        with self.assertRaises(BatchBlocked):self.worker.execute(self.batch,self.tasks)
        self.backend.assert_not_called()

    def test_single_task_without_control_time_headroom_rejected_before_planning(self):
        plan=deepcopy(self.plan);m=plan['manifest'];m['batch_id']='no-headroom'
        m['strategies']=m['strategies'][:1];m['runs']=m['runs'][:1];plan['bindings']=plan['bindings'][:1]
        m['budget'].update(max_strategies=1,max_backtests=1,max_attempts_per_test=1,timeout_batch_seconds=180)
        with self.assertRaisesRegex(ValueError,'control_time_headroom'):self.worker.plan(plan)
        self.assertFalse((self.root/'ledger/no-headroom').exists())
        self.backend.assert_not_called()

if __name__=='__main__':unittest.main()
