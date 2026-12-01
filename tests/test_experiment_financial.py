"""SF-O10 financial and native call contracts: synthetic evidence only."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import create_autospec
from strategy_factory.analysis import read_artifact, summarize_run
from strategy_factory.batch_manifest import fingerprint
from strategy_factory.research.experiment_batch import ExperimentBatchController, scenario_id
from strategy_factory.research.experiment_financial import (task_identity, consolidate_financial_fixtures, native_request_preview, native_call_contract)
from strategy_factory.dedicated_sfo09 import RestrictedSFO09Executor, validate_launch_gate
from test_experiment_batch import example
from test_native_history_financial import history, report as html_report

ROOT=Path(__file__).resolve().parents[1]


def fixtures():
    plan=example()
    base=read_artifact(ROOT/'tests/fixtures/research/summaries_synthetic.json')[0]
    for run,binding in zip(plan['manifest']['runs'],plan['bindings']):
        run['parameters']=deepcopy(base['parameters'])
        binding.update(scenario_id=scenario_id(run['parameters']),scenario_sha256=fingerprint(run['parameters']))
    # One task per candidate/scenario/inputs; retain two distinct input sets.
    plan['manifest']['runs']=plan['manifest']['runs'][::2]
    plan['bindings']=plan['bindings'][::2]
    return plan


def capture(plan,index=0,changes=None,status='completed'):
    run=plan['manifest']['runs'][index]; key=run['run_id']; identity=task_identity(plan,key)
    report=read_artifact(ROOT/'tests/fixtures/financial_synthetic.json'); report['run_id']=key
    report['statistics'].update(changes or {})
    reference=deepcopy(report)
    params=dict(identity['parameters'],expert=identity['strategy']['ea']['path'])
    summary=summarize_run(report,parameters=params,run_id=key,inputs=identity['inputs'],
        execution={'status':status},synthetic=True,native_reference=reference,reference_run_id=key)
    base=read_artifact(ROOT/'tests/fixtures/research/summaries_synthetic.json')[0]
    summary['traceability']=deepcopy(base['traceability']); summary['data_context']=deepcopy(base['data_context'])
    for k,cell in summary['traceability']['parameters'].items():
        cell['confirmed']=summary['strategy']['expert'] if k=='expert' else params[k]; cell['requested']=cell['confirmed']
    summary['traceability']['inputs']={k:dict(confirmed=v,requested=v,status='confirmed',evidence=[],matches_requested=True) for k,v in identity['inputs'].items()}
    result=dict(identity=identity,summary=summary,report=report,reference=reference)
    result['capture_sha256']=fingerprint(result)
    return result


def seal(record):
    record['capture_sha256']=fingerprint({k:v for k,v in record.items() if k!='capture_sha256'})


class FinancialBatchTests(unittest.TestCase):
    def setUp(self): self.plan=fixtures()

    def test_profitable_and_losing_are_attributed_not_ranked_or_promoted(self):
        a=capture(self.plan); b=capture(self.plan,1,dict(net_profit=-150,gross_profit=100,gross_loss=-250,
            profit_factor=.4,final_balance=9850,expected_payoff=-37.5))
        result=consolidate_financial_fixtures(self.plan,[a,b])
        self.assertEqual(result['counts']['completed'],2)
        self.assertEqual(result['counts']['fixture_eligible'],2)
        self.assertEqual(result['counts']['financially_comparable'],0)
        self.assertEqual(result['comparison']['pairs'][0]['classification'],'comparable')
        self.assertEqual(result['tasks'][b['summary']['run_id']]['return_percent']['value'],-1.5)
        self.assertIsNone(result['ranking'])
        self.assertFalse(any(r['financially_validated'] for r in result['tasks'].values()))

    def test_missing_stays_none_and_reconciliation_is_partial(self):
        a=capture(self.plan,changes={'net_profit':None,'final_balance':None})
        row=consolidate_financial_fixtures(self.plan,[a])['tasks'][a['summary']['run_id']]
        self.assertIsNone(row['metrics']['net_profit']['value'])
        self.assertIsNone(row['return_percent']['value'])
        self.assertIsNone(row['costs']); self.assertIsNone(row['other_costs'])
        self.assertFalse(row['fixture_eligible'])

    def test_zero_trades_undefined_factor_is_not_zero_filled(self):
        a=capture(self.plan,changes=dict(net_profit=0,gross_profit=0,gross_loss=0,trades=0,
            winning_trades=0,losing_trades=0,win_rate=None,expected_payoff=None,profit_factor=None,final_balance=10000))
        row=consolidate_financial_fixtures(self.plan,[a])['tasks'][a['summary']['run_id']]
        self.assertEqual(row['metrics']['trades']['value'],0)
        self.assertIsNone(row['metrics']['profit_factor']['value'])
        self.assertEqual(row['return_percent']['value'],0)

    def test_simulated_failed_inconclusive_and_cancelled_counts(self):
        for status in ('simulated','failed','unknown'):
            with self.subTest(status=status):
                a=capture(self.plan,status=status)
                if status=='simulated': a['summary']['evidence_kind']='simulation'; seal(a)
                result=consolidate_financial_fixtures(self.plan,[a],terminal_states={'task-1-0':'cancelled'})
                self.assertEqual(result['counts']['cancelled'],1)
                self.assertFalse(result['tasks']['task-0-0']['fixture_eligible'])
                self.assertEqual(result['counts']['financially_comparable'],0)

    def test_identity_source_summary_and_capture_tampering_rejected(self):
        variants=[]
        a=capture(self.plan);a['identity']['binding']['candidate_id']='candidate-b';variants.append(a)
        a=capture(self.plan);a['identity']['strategy']['ea']['source_sha256']='f'*64;variants.append(a)
        a=capture(self.plan);a['summary']['parameters']['deposit']=9999;seal(a);variants.append(a)
        a=capture(self.plan);a['summary']['metrics']['net_profit']['value']=999;seal(a);variants.append(a)
        a=capture(self.plan);a['report']['run_id']='wrong';seal(a);variants.append(a)
        a=capture(self.plan);a['summary']['evidence_kind']='observed';seal(a);variants.append(a)
        for a in variants:
            with self.assertRaises(ValueError):consolidate_financial_fixtures(self.plan,[a])
        a=capture(self.plan)
        with self.assertRaises(ValueError):consolidate_financial_fixtures(self.plan,[a,a])

    def test_different_scenario_or_costs_has_no_direct_delta(self):
        for change in ('scenario','cost'):
            plan=deepcopy(self.plan)
            if change=='scenario':
                p=plan['manifest']['runs'][1]['parameters'];p['deposit']=20000
                plan['bindings'][1].update(scenario_id=scenario_id(p),scenario_sha256=fingerprint(p))
            a=capture(plan);b=capture(plan,1)
            if change=='cost':
                b['summary']['data_context']['costs_fingerprint']='f'*64;seal(b)
            result=consolidate_financial_fixtures(plan,[a,b]);pair=result['comparison']['pairs'][0]
            self.assertNotEqual(pair['classification'],'comparable')
            self.assertTrue(all(v is None for v in pair['delta_right_minus_left'].values()))

    def test_raw_reference_divergence_cannot_be_hidden(self):
        a=capture(self.plan);a['reference']['statistics']['net_profit']=999;seal(a)
        with self.assertRaises(ValueError):consolidate_financial_fixtures(self.plan,[a])

    def test_explicit_native_costs_drawdown_and_margin_keep_their_semantics(self):
        for costs in (False, True):
            a=capture(self.plan); rows=history()
            if costs:
                header=next(i for i,r in enumerate(rows) if len(r)==13)
                rows[header+3][8:12]=['-0.4','-0.2','3','10002.4']
                rows[header+4][11]='10002.4';rows[header+5][11]='10001.4'
                rows[-2]=['','-0.4','-0.2','2','10001.4','']
            text=html_report(rows)
            key=a['summary']['run_id'];identity=a['identity']
            a['report']={'run_id':key,'content':text};a['reference']=deepcopy(a['report'])
            normalized=summarize_run(text,parameters=dict(identity['parameters'],expert=identity['strategy']['ea']['path']),
                run_id=key,inputs=identity['inputs'],execution={'status':'completed'},synthetic=True,
                native_reference=text,reference_run_id=key)
            normalized['traceability']=a['summary']['traceability'];normalized['data_context']=a['summary']['data_context']
            a['summary']=normalized;seal(a)
            row=consolidate_financial_fixtures(self.plan,[a])['tasks'][key]
            self.assertEqual(row['costs'],{'commission':-.4 if costs else 0,'swap':-.2 if costs else 0})
            self.assertEqual(row['additional_metrics']['balance_drawdown_maximal']['value'],1)
            self.assertEqual(row['additional_metrics']['margin_level']['value'],945.38)
            self.assertIsNone(row['other_costs'])
            self.assertFalse(row['fixture_eligible'])

    def test_terminal_state_requires_known_task_and_no_capture_conflict(self):
        for states in ({'unknown':'cancelled'},{'task-0-0':'completed'}):
            with self.assertRaises(ValueError):consolidate_financial_fixtures(self.plan,[],terminal_states=states)
        with self.assertRaises(ValueError):consolidate_financial_fixtures(self.plan,[capture(self.plan)],terminal_states={'task-0-0':'cancelled'})

    def test_native_preview_is_sequential_isolated_and_cannot_authorize(self):
        requests=native_request_preview(self.plan)
        self.assertEqual([r['identity']['binding']['run_id'] for r in requests],['task-0-0','task-1-0'])
        self.assertEqual(len({r['artifact_namespace'] for r in requests}),2)
        backend=create_autospec(['inspect','launch','collect'],instance=True)
        executor=RestrictedSFO09Executor(backend)
        for r in requests:
            self.assertFalse(r['execution_enabled'])
            self.assertIn('individual_reservation',r['required_controls'])
            with self.assertRaises(PermissionError):
                executor.run_restricted({},package=None,receipt=None,scenario=r['identity']['parameters'],
                    run_id=r['native_run_id'],state_root='unused-offline-root',timeout=r['timeout_seconds'])
        self.assertEqual(backend.mock_calls,[])
        self.assertEqual(len({r['native_run_id'] for r in requests}),len(requests))

    def test_bound_handoff_calls_existing_executor_signature_and_stops_failure(self):
        plan=deepcopy(self.plan)
        third=deepcopy(plan['manifest']['strategies'][-1]);third['strategy_id']='candidate-c';third['ea']['source_sha256']='c'*64
        run=deepcopy(plan['manifest']['runs'][-1]);run.update(run_id='task-2-0',strategy_id='candidate-c')
        binding=deepcopy(plan['bindings'][-1]);binding.update(run_id='task-2-0',candidate_id='candidate-c',candidate_manifest_sha256='3'*64)
        plan['manifest']['strategies'].append(third);plan['manifest']['runs'].append(run);plan['bindings'].append(binding)
        plan['manifest']['budget']['max_strategies']=3
        for s,b in zip(plan['manifest']['strategies'],plan['bindings']):
            s['ea']['compiled_sha256']='e'*64;b['receipt_sha256']=s['ea']['source_sha256']
        calls=[]
        executor=create_autospec(RestrictedSFO09Executor,instance=True)
        executor.run_restricted.side_effect=[Path('synthetic-capture'),PermissionError('preflight blocked')]
        with tempfile.TemporaryDirectory() as root:
            for run in plan['manifest']['runs']:
                identity=task_identity(plan,run['run_id']); b=identity['binding'];ea=identity['strategy']['ea']
                profile=dict(candidate={'candidate_id':b['candidate_id'],'manifest_inputs':identity['inputs']},source_sha256=ea['source_sha256'],
                    package_manifest_sha256=b['candidate_manifest_sha256'],receipt_sha256=b['receipt_sha256'],
                    ex5={'sha256':ea['compiled_sha256']},scenario=identity['parameters'])
                args=native_call_contract(plan,run['run_id'],profile=profile,package='synthetic-package',
                    receipt='synthetic-receipt',state_root=root)
                calls.append(args)
                self.assertIsNone(args['authorization'])
                # The actual gate blocks before touching package paths or native state.
                with self.assertRaises(PermissionError):
                    RestrictedSFO09Executor(create_autospec(object)).run_restricted(**args)
                try: executor.run_restricted(**args)
                except PermissionError: break
            self.assertEqual(executor.run_restricted.call_count,2)
            self.assertEqual(len({c['run_id'] for c in calls}),2)
            self.assertEqual(list(Path(root).iterdir()),[])
            bad=deepcopy(profile);bad['source_sha256']='f'*64
            with self.assertRaises(ValueError):native_call_contract(plan,run['run_id'],profile=bad,package='x',receipt='y',state_root=root)

    def test_existing_queue_reserves_once_isolates_capture_and_stops_ambiguity(self):
        with tempfile.TemporaryDirectory() as root:
            c=ExperimentBatchController(Path(root)/'offline');c.plan(self.plan)
            state=c.simulate(self.plan['manifest']['batch_id'],outcomes={'task-0-0':{'status':'ambiguous'}})
            self.assertEqual(len(state['runs']['task-0-0']['attempts']),1)
            self.assertEqual(len(state['runs']['task-1-0']['attempts']),0)
            self.assertTrue(state['runs']['task-0-0']['requires_reconciliation'])


if __name__=='__main__':unittest.main()
