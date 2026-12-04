"""One consolidated regression after stabilization; previous evidence stays frozen."""
from pathlib import Path
import hashlib,json,sys,time,unittest,subprocess
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v5 as lib
import test_sequences as tests
BASE='ef7abceb6d69df3b2e22bdeb54eb81b562761dc6'
FILES=['strategy_factory/indicator_library_v5.py', 'strategy_factory/sequence_graph.py', 'strategy_factory/sequence_types.py', 'strategy_factory/library_plan_v5.py', 'strategy_factory/library_executor_v5.py', 'strategy_factory/research/sequence_contract.py', 'strategy_factory/research/sequence_runtime.py', 'tests/sequence_fixtures.py', 'tests/test_sequences.py', 'tests/measure_sequences.py', 'tests/validate_sequences.py', 'docs/SF_O12_6B_SEQUENCES.md', 'docs/SF_O12_6B_COST.json', 'docs/SF_O12_6B_EXAMPLES.json']

def baseline_integrity():
    changed=subprocess.check_output(['git','diff',BASE,'--name-only','--diff-filter=MDR'],cwd=ROOT).decode().splitlines()
    if set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md'}:raise RuntimeError('frozen baseline modified: '+str(changed))
    for name in ('.gitignore','docs/SF_SUCCESSOR_PLAN.md'):
        before=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT).replace(b'\r\n',b'\n')
        if not (ROOT/name).read_bytes().replace(b'\r\n',b'\n').startswith(before):raise RuntimeError('non-additive change '+name)
    old=json.loads((ROOT/'docs/SF_O12_6A_VALIDATION.json').read_text(encoding='utf8'))
    for name,digest in old['source_sha256_lf'].items():
        if hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=digest:raise RuntimeError('old evidence changed '+name)
    return dict(base=BASE,modified_existing_files=changed,all_other_tracked_files_unchanged=True,roadmap_and_ignore_append_only=True)

def main():
    before=history_integrity();baseline=baseline_integrity();previous=json.loads((ROOT/'docs/SF_O12_6A_VALIDATION.json').read_text(encoding='utf8'))
    if previous['distinct_tests']!=585:raise RuntimeError('baseline test count')
    loader=unittest.TestLoader();suite=unittest.TestSuite();counts={};ids=[]
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern,expected in dict(previous['suites'],**{'test_sequences.py':86}).items():
        found=loader.discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=found.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('unexpected count '+pattern)
        collect(found);suite.addTests(found)
    if len(ids)!=len(set(ids)):raise RuntimeError('duplicate test identities')
    began=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);duration=time.perf_counter()-began
    after=history_integrity();baseline_integrity();failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped};acceptance={}
    for case in list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['A'+c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ']+['BA']:
        method=next(n for n in dir(tests.SequenceAcceptance) if n.startswith('test_'+case+'_'));tid=tests.SequenceAcceptance(method).id();passed=tid not in failed|skipped
        diagnostic=case in {'AR','AS','AT','AU','AV','AW','AX','AY','AZ','BA'}
        acceptance[case]=dict(test=tid,assertions_passed=passed,status=('diagnostic_completed' if diagnostic else 'functional_approved') if passed else 'failed',functional_approval=passed and not diagnostic)
    cost=json.loads((ROOT/'docs/SF_O12_6B_COST.json').read_text(encoding='utf8'))
    if any(c['outcome']=='invalid_document_or_fixture' for cases in cost['sizes'].values() for c in cases.values()):raise RuntimeError('invalid measurement fixture/document')
    if any(c['outcome'] not in ('available','unavailable','blocked_by_capacity') for cases in cost['sizes'].values() for c in cases.values()):raise RuntimeError('unclassified measurement')
    for cases in cost['sizes'].values():
        for name,c in cases.items():
            if c['outcome']=='unavailable' and c['reasons']!=['no_occurrence_in_window']:raise RuntimeError('unexpected missing scenario '+name)
    encoding={}
    for name in FILES:
        raw=(ROOT/name).read_bytes();text=raw.decode('utf8')
        if raw.startswith(b'\xef\xbb\xbf') or '\ufffd' in text:raise RuntimeError('invalid new UTF-8 evidence '+name)
        encoding[name]='utf8_no_bom'
    report=dict(version='sf-o12-6b-offline-validation-1',date='2026-12-04',base=BASE,passed=result.wasSuccessful() and not result.skipped,
        tests_run=result.testsRun,distinct_tests=len(set(ids)),previous_tests=585,new_tests=86,suites=counts,test_ids=sorted(ids),elapsed_seconds=duration,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=len(result.skipped),acceptance_cases=acceptance,
        historical_files_unchanged_before_and_after=[before,after],baseline_integrity=baseline,registry_counts=lib.registry()['counts'],indicator_registry_unchanged='sf-indicators-7',
        contracts_added=['sf-library-5','sf-expression-13','sf-types-6','sf-buffer-demand-5','sf-library-snapshot-5','sf-sequence-1','sf-boolean-series-1'],profiles=['legacy','composition_offline'],
        work_ceiling=2000000,memory_entry_ceiling=100000,modeled_bytes_per_entry=512,temporal_hash_byte_ceiling=1048576,encoding=encoding,
        measured_scenarios={size:{outcome:sum(c['outcome']==outcome for c in cases.values()) for outcome in ('available','unavailable','blocked_by_capacity')} for size,cases in cost['sizes'].items()},
        high_priority_scale_blocker='A history-wide temporal consumer still hits 1 MiB at 2000; B shares resolvable observations without a general retention refactor',
        boolean_proof_contract='sf-boolean-series-1: full observations and definitions, verified aggregation references and dataset replay',
        bars_since_availability='strict_full_window',bars_since_no_event='unavailable:no_occurrence_in_window',
        unique_records_ceiling=4096,sequence_window_ceiling=64,bars_since_max_offset=255,combined_depth_ceiling=3,
        deferred=['unrestricted boolean numeric-source vectors','general selective retention/streaming and temporal proof refactor','unbounded event search','operational event memory','native homologation','SF-O12.6C-F'],
        native_compilations=0,native_backtests=0,subagents=0,merge=False,cas_changed=False,old_contracts_preserved=True,setup019_formal_block_preserved=True,
        sf_o12_6b_offline_delivery=True,sf_o12_6c_started=False,human_approval_pending=True,
        source_sha256_lf={name:hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in FILES})
    (ROOT/'docs/SF_O12_6B_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','tests_run','distinct_tests','previous_tests','new_tests','historical_files_unchanged_before_and_after','measured_scenarios')}))
    return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
