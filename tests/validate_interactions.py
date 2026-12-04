"""One consolidated regression after stabilization; previous evidence stays frozen."""
from pathlib import Path
import hashlib,json,sys,time,unittest,subprocess
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v7 as lib
import test_interactions as tests
BASE='580aeb7f43d36172dc8fba30122573d8ef25bd7d'
FILES=['strategy_factory/indicator_library_v7.py', 'strategy_factory/interaction_graph.py', 'strategy_factory/interaction_types.py', 'strategy_factory/library_plan_v7.py', 'strategy_factory/library_executor_v7.py', 'strategy_factory/research/interaction_contract.py', 'strategy_factory/research/interaction_runtime.py', 'tests/interaction_fixtures.py', 'tests/test_interactions.py', 'tests/measure_interactions.py', 'tests/validate_interactions.py', 'docs/SF_O12_6D_INTERACTIONS.md', 'docs/SF_O12_6D_COST.json', 'docs/SF_O12_6D_EXAMPLES.json']

def baseline_integrity():
    changed=subprocess.check_output(['git','diff',BASE,'--name-only','--diff-filter=MDR'],cwd=ROOT).decode().splitlines()
    if set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md'}:raise RuntimeError('frozen baseline modified: '+str(changed))
    for name in ('.gitignore','docs/SF_SUCCESSOR_PLAN.md'):
        before=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT).replace(b'\r\n',b'\n')
        if not (ROOT/name).read_bytes().replace(b'\r\n',b'\n').startswith(before):raise RuntimeError('non-additive change '+name)
    old=json.loads((ROOT/'docs/SF_O12_6C_VALIDATION.json').read_text(encoding='utf8'))
    for name,digest in old['source_sha256_lf'].items():
        if hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=digest:raise RuntimeError('old evidence changed '+name)
    return dict(base=BASE,modified_existing_files=changed,all_other_tracked_files_unchanged=True,roadmap_and_ignore_append_only=True)

def main():
    before=history_integrity();baseline=baseline_integrity();previous=json.loads((ROOT/'docs/SF_O12_6C_VALIDATION.json').read_text(encoding='utf8'))
    if previous['distinct_tests']!=777:raise RuntimeError('baseline test count')
    loader=unittest.TestLoader();suite=unittest.TestSuite();counts={};ids=[]
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern,expected in dict(previous['suites'],**{'test_interactions.py':121}).items():
        found=loader.discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=found.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('unexpected count '+pattern)
        collect(found);suite.addTests(found)
    if len(ids)!=len(set(ids)):raise RuntimeError('duplicate test identities')
    began=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);duration=time.perf_counter()-began
    after=history_integrity();baseline_integrity();failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped};acceptance={}
    for case in list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['A'+c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ']+['B'+c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ']+['CA','CB']:
        method=next(n for n in dir(tests.InteractionAcceptance) if n.startswith('test_'+case+'_'));tid=tests.InteractionAcceptance(method).id();passed=tid not in failed|skipped
        diagnostic=case in {'BS','BT','BU','BV','BW','BX','BY','BZ','CA','CB'}
        acceptance[case]=dict(test=tid,assertions_passed=passed,status=('diagnostic_completed' if diagnostic else 'functional_approved') if passed else 'failed',functional_approval=passed and not diagnostic)
    cost=json.loads((ROOT/'docs/SF_O12_6D_COST.json').read_text(encoding='utf8'))
    if any(c['outcome']=='invalid_document_or_fixture' for cases in cost['sizes'].values() for c in cases.values()):raise RuntimeError('invalid measurement fixture/document')
    if any(c['outcome'] not in ('available','unavailable','blocked_by_capacity') for cases in cost['sizes'].values() for c in cases.values()):raise RuntimeError('unclassified measurement')
    for cases in cost['sizes'].values():
        for name,c in cases.items():
            if c['outcome']=='unavailable' and not set(c['reasons']).issubset({'no_prior_breakout_in_window','no_occurrence_in_window','no_confirmed_structure_in_window'}):raise RuntimeError('unexpected missing scenario '+name)
    encoding={}
    for name in FILES:
        raw=(ROOT/name).read_bytes();text=raw.decode('utf8')
        if raw.startswith(b'\xef\xbb\xbf') or '\ufffd' in text:raise RuntimeError('invalid new UTF-8 evidence '+name)
        encoding[name]='utf8_no_bom'
    report=dict(version='sf-o12-6d-offline-validation-1',date='2026-12-04',base=BASE,passed=result.wasSuccessful() and not result.skipped,
        tests_run=result.testsRun,distinct_tests=len(set(ids)),previous_tests=777,new_tests=121,suites=counts,test_ids=sorted(ids),elapsed_seconds=duration,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=len(result.skipped),acceptance_cases=acceptance,
        historical_files_unchanged_before_and_after=[before,after],baseline_integrity=baseline,registry_counts=lib.registry()['counts'],indicator_registry_unchanged='sf-indicators-7',
        contracts_added=['sf-library-7','sf-expression-15','sf-types-8','sf-buffer-demand-7','sf-library-snapshot-7','sf-interaction-1'],profiles=['legacy','composition_offline'],
        work_ceiling=2000000,memory_entry_ceiling=100000,modeled_bytes_per_entry=512,temporal_hash_byte_ceiling=1048576,encoding=encoding,
        measured_scenarios={size:{outcome:sum(c['outcome']==outcome for c in cases.values()) for outcome in ('available','unavailable','blocked_by_capacity')} for size,cases in cost['sizes'].items()},
        high_priority_scale_blocker='A history-wide temporal consumer still hits 1 MiB at 2000; D shares bounded interaction evidence without a general retention refactor; targeted scalability assessment recorded for F',
        interaction_proof_contract='sf-interaction-1: full prior-open zones, OHLC, contacts, frozen references, candidate/episode evidence and dataset replay',
        interaction_availability='strict_full_window',knowledge='at analyzed candle open',retest='latest prior breakout, frozen original zone',no_prior_breakout='unavailable:no_prior_breakout_in_window',
        unique_records_ceiling=4096,retest_search_ceiling=16,episode_window_ceiling=32,frozen_ceiling=64,historical_depth_ceiling=3,interaction_depth_ceiling=2,
        deferred=['advanced multi-bar/distance rearming','historical wrappers of structural level definitions','interaction numeric-source vectors','general selective retention/streaming and proof refactor','native homologation','SF-O12.6E-F'],
        native_compilations=0,native_backtests=0,subagents=0,merge=False,cas_changed=False,old_contracts_preserved=True,setup019_formal_block_preserved=True,
        sf_o12_6d_offline_delivery=True,sf_o12_6e_started=False,human_approval_pending=True,
        source_sha256_lf={name:hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in FILES})
    (ROOT/'docs/SF_O12_6D_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','tests_run','distinct_tests','previous_tests','new_tests','historical_files_unchanged_before_and_after','measured_scenarios')}))
    return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
