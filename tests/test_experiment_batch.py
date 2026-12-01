"""Offline SF-O10 contracts; synthetic identifiers/paths, no operational adapters."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from strategy_factory.analysis import read_artifact
from strategy_factory.batch_control import BatchController, BatchBlocked
from strategy_factory.batch_manifest import fingerprint
from strategy_factory.research.experiment_batch import ExperimentBatchController, validate_experiment, scenario_id, VERSION

ROOT=Path(__file__).resolve().parents[1]


def example():
    manifest=read_artifact(ROOT/'config/batches/example.json')
    manifest['batch_id']='synthetic-sfo10'
    manifest['budget'].update(max_strategies=2,max_backtests=8,max_attempts_per_test=2,timeout_batch_seconds=1440,
                              min_free_disk_bytes=0,max_artifact_bytes=2**22,max_run_artifact_bytes=2**20)
    base=manifest['strategies'][0]
    base['strategy_id']='candidate-a';base['ea'].update(source_sha256='a'*64,compiled_sha256=None)
    second=deepcopy(base);second['strategy_id']='candidate-b';second['ea']['source_sha256']='b'*64
    manifest['strategies']=[base,second]
    first=manifest['runs'];manifest['runs']=[];bindings=[]
    for index,strategy in enumerate(manifest['strategies']):
        for n,r in enumerate(first):
            row=deepcopy(r);row.update(run_id=f'task-{index}-{n}',strategy_id=strategy['strategy_id']);manifest['runs'].append(row)
            bindings.append(dict(run_id=row['run_id'],candidate_id=strategy['strategy_id'],
                candidate_manifest_sha256=str(index+1)*64,receipt_sha256=None,
                scenario_id=scenario_id(row['parameters']),scenario_sha256=fingerprint(row['parameters'])))
    return dict(schema_version=VERSION,manifest=manifest,bindings=bindings)


class ExperimentContracts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'offline';self.plan=example()
        self.controller=ExperimentBatchController(self.root);self.key=self.plan['manifest']['batch_id']

    def prepare(self):return self.controller.plan(self.plan)

    def test_contract_is_immutable_and_scenarios_shared_across_candidates(self):
        saved=deepcopy(self.plan);self.assertEqual(validate_experiment(self.plan),saved)
        self.assertEqual(self.plan['bindings'][0]['scenario_id'],self.plan['bindings'][2]['scenario_id'])
        self.assertEqual(self.plan,saved)
        result=validate_experiment(self.plan);result['bindings'][0]['receipt_sha256']='f'*64
        self.assertEqual(self.plan,saved)

    def test_invalid_or_duplicate_binding_cannot_be_planned(self):
        variants=[]
        for field,value in [('candidate_id','unknown'),('scenario_id','sc_invalid'),('scenario_sha256','f'*64),('candidate_manifest_sha256',None),('receipt_sha256','f'*64)]:
            x=deepcopy(self.plan);x['bindings'][0][field]=value;variants.append(x)
        x=deepcopy(self.plan);x['bindings'][1]=deepcopy(x['bindings'][0]);variants.append(x)
        x=deepcopy(self.plan);x['bindings'][1]['candidate_manifest_sha256']='f'*64;variants.append(x)
        x=deepcopy(self.plan);x['bindings'].pop();variants.append(x)
        x=deepcopy(self.plan);x['manifest']['strategies'][1]['ea']['source_sha256']='a'*64;variants.append(x)
        for x in variants:
            with self.subTest(binding=x['bindings'][0]):
                with self.assertRaises(ValueError):self.controller.plan(x)
        self.assertFalse((self.root/self.key).exists())

    def test_sequential_multi_task_failure_does_not_destroy_other_results(self):
        self.prepare();state=self.controller.simulate(self.key,outcomes={'task-0-1':{'status':'failed'}})
        self.assertEqual(state['status'],'failed')
        self.assertEqual([state['runs'][r['run_id']]['status'] for r in self.plan['manifest']['runs']],['simulated','failed','simulated','simulated'])
        self.assertTrue(all(len(r['attempts'])==1 for r in state['runs'].values()))
        consolidated=self.controller.consolidate(self.key)
        self.assertEqual(len(consolidated['tasks']),4)
        self.assertIsNone(consolidated['ranking']);self.assertIsNone(consolidated['portfolio_total'])
        self.assertTrue(all(not row['financially_validated'] for row in consolidated['tasks']))
        self.assertTrue(all(p['classification']=='excluded' for p in consolidated['comparison']['pairs']))
        for run in state['runs'].values():self.assertIn('summary_sha256',run['attempts'][0])

    def test_no_replay_and_explicit_retry_preserves_valid_outputs(self):
        self.prepare();self.controller.simulate(self.key,outcomes={'task-0-0':{'status':'failed'}})
        paths=list((self.root/self.key/'runs').rglob('run_summary.json'));before={str(p):p.read_bytes() for p in paths}
        with self.assertRaises(BatchBlocked):self.controller.simulate(self.key)
        for select in ({'task-0-0':1},{'task-1-0':2}):
            with self.assertRaises(BatchBlocked):self.controller.resume_plan(self.key,select)
        resume=self.controller.resume_plan(self.key,{'task-0-0':2})
        reopened=ExperimentBatchController(self.root)
        self.assertEqual(reopened.simulate(self.key,resume=resume)['status'],'simulated')
        self.assertTrue(all(Path(p).read_bytes()==value for p,value in before.items()))
        with self.assertRaises(BatchBlocked):reopened.simulate(self.key,resume=resume)

    def test_cancellation_boundary_and_explicit_pending_resume(self):
        self.prepare();s=self.controller.simulate(self.key,cancel_after=1)
        self.assertEqual(s['status'],'cancelled')
        self.assertEqual(s['runs']['task-0-0']['status'],'simulated')
        self.assertEqual(s['runs']['task-1-0']['attempts'],[])
        resume=self.controller.resume_plan(self.key,{r['run_id']:1 for r in self.plan['manifest']['runs'][1:]})
        self.assertEqual(self.controller.simulate(self.key,resume=resume)['status'],'simulated')

    def test_ambiguous_execution_stops_and_requires_explicit_reconciliation(self):
        self.prepare();s=self.controller.simulate(self.key,outcomes={'task-0-0':{'status':'ambiguous'}})
        self.assertEqual(s['status'],'interrupted')
        self.assertEqual(s['runs']['task-0-1']['status'],'pending')
        with self.assertRaises(BatchBlocked):self.controller.resume_plan(self.key,{'task-0-0':2})
        self.controller.reconcile_simulation(self.key,'task-0-0',stopped=True)
        self.assertTrue(self.controller.resume_plan(self.key,{'task-0-0':2})['simulation_only'])

    def test_tampered_plan_or_result_stops_instead_of_promoting_financial_data(self):
        self.prepare();self.controller.simulate(self.key)
        f=self.root/self.key/'runs/task-0-0/attempt_1/run_summary.json';s=read_artifact(f)
        s['execution']['status']='completed';s['metrics']['net_profit']['value']=999
        f.write_text(json.dumps(s))
        with self.assertRaises(BatchBlocked):self.controller.consolidate(self.key)
        f=self.root/self.key/'experiment.json';s=read_artifact(f);s['bindings'][0]['candidate_manifest_sha256']='f'*64;f.write_text(json.dumps(s))
        with self.assertRaises(BatchBlocked):self.controller.status(self.key)
        # Cancellation remains possible after an invalid external snapshot.
        self.controller.cancel(self.key)

    def test_declared_resources_and_timeout_policy_are_enforced(self):
        for change in ({'max_concurrency':2},{'max_backtests':1},{'timeout_batch_seconds':1}):
            plan=deepcopy(self.plan);plan['manifest']['budget'].update(change)
            with self.assertRaises(ValueError):self.controller.plan(plan)
        self.prepare();s=self.controller.simulate(self.key,outcomes={'task-0-0':{'duration_seconds':181}})
        self.assertEqual(s['runs']['task-0-0']['status'],'failed')
        self.assertEqual(s['runs']['task-1-1']['status'],'simulated')

    def test_global_storage_failure_blocks_and_preserves_previous_valid_artifacts(self):
        self.prepare();self.controller.simulate(self.key,cancel_after=1)
        f=self.root/self.key/'runs/task-0-0/attempt_1/run_summary.json';before=f.read_bytes()
        self.plan['manifest']['batch_id']='synthetic-resources'
        self.plan['manifest']['budget']['min_free_disk_bytes']=1
        self.controller.plan(self.plan)
        self.controller.free_bytes=lambda:0
        with self.assertRaises(BatchBlocked):self.controller.simulate('synthetic-resources')
        self.assertEqual(f.read_bytes(),before)

    def test_native_backend_injection_and_live_execution_are_not_available(self):
        self.prepare()
        with self.assertRaises(TypeError):self.controller.simulate(self.key,adapter=object())
        with self.assertRaises(PermissionError):self.controller.execute(self.key)

    def test_historical_ledger_and_operational_root_cannot_be_repurposed(self):
        previous=Path(self.tmp.name)/'old';BatchController(previous)
        before=(previous/'control.sqlite').read_bytes()
        with self.assertRaises(BatchBlocked):ExperimentBatchController(previous)
        self.assertEqual((previous/'control.sqlite').read_bytes(),before)
        with self.assertRaises(ValueError):ExperimentBatchController(ROOT/'runs')

    def test_identity_change_under_existing_batch_id_is_rejected(self):
        self.prepare();changed=deepcopy(self.plan)
        for b in changed['bindings']:
            if b['candidate_id']=='candidate-a':b['candidate_manifest_sha256']='f'*64
        with self.assertRaises(BatchBlocked):self.controller.plan(changed)
        self.assertEqual(self.controller.plan(self.plan)['status'],'planned')

    def test_shared_worker_lock_serializes_calls(self):
        self.prepare()
        with self.controller._worker(self.key):
            with self.assertRaises(FileExistsError):self.controller.simulate(self.key)

    def test_compiled_receipt_chain_is_declarative_and_candidate_aliases_rejected(self):
        for s in self.plan['manifest']['strategies']:s['ea']['compiled_sha256']='c'*64
        for b in self.plan['bindings']:b['receipt_sha256']='d'*64
        self.prepare();self.controller.simulate(self.key)
        summary=read_artifact(self.root/self.key/'runs/task-0-0/attempt_1/run_summary.json')
        binding=summary['batch_context']['binding']
        self.assertEqual(binding['receipt_sha256'],'d'*64)
        self.assertEqual(summary['batch_context']['declared_ea_hashes']['compiled_sha256'],'c'*64)
        self.assertEqual(summary['batch_context']['hash_provenance'],'declared_not_runtime_verified')
        with self.assertRaises(PermissionError):self.controller.execute(self.key)
        for b in self.plan['bindings']:b['candidate_manifest_sha256']='e'*64
        with self.assertRaises(ValueError):validate_experiment(self.plan)


if __name__=='__main__':unittest.main()
