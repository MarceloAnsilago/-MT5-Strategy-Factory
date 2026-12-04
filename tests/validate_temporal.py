"""One consolidated regression after stabilization; previous evidence stays frozen."""
from pathlib import Path
import hashlib,json,sys,time,unittest,subprocess
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v4 as lib
import test_temporal as tests
BASE='fa739f14e30f34eb913ad73db8aef177026f0854'
FILES=['strategy_factory/indicator_library_v4.py','strategy_factory/temporal_graph.py','strategy_factory/temporal_types.py','strategy_factory/library_plan_v4.py','strategy_factory/library_executor_v4.py',
 'strategy_factory/research/temporal_contract.py','strategy_factory/research/temporal_runtime.py','tests/temporal_fixtures.py','tests/test_temporal.py','tests/measure_temporal.py','tests/validate_temporal.py',
 'docs/SF_O12_6A_TEMPORAL.md','docs/SF_O12_6A_COST.json','docs/SF_O12_6A_EXAMPLES.json']

def baseline_integrity():
    changed=subprocess.check_output(['git','diff',BASE,'--name-only','--diff-filter=MDR'],cwd=ROOT).decode().splitlines()
    if set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md'}:raise RuntimeError('frozen baseline modified: '+str(changed))
    for name in ('.gitignore','docs/SF_SUCCESSOR_PLAN.md'):
        before=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT).replace(b'\r\n',b'\n')
        if not (ROOT/name).read_bytes().replace(b'\r\n',b'\n').startswith(before):raise RuntimeError('non-additive change '+name)
    old=json.loads((ROOT/'docs/SF_O12_5F_3_VALIDATION.json').read_text(encoding='utf8'))
    for name,digest in old['source_sha256_lf'].items():
        if hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=digest:raise RuntimeError('old evidence changed '+name)
    return dict(base=BASE,modified_existing_files=changed,all_other_tracked_files_unchanged=True,roadmap_and_ignore_append_only=True)

def main():
    before=history_integrity();baseline=baseline_integrity();previous=json.loads((ROOT/'docs/SF_O12_5F_3_VALIDATION.json').read_text(encoding='utf8'))
    if previous['distinct_tests']!=509:raise RuntimeError('baseline test count')
    loader=unittest.TestLoader();suite=unittest.TestSuite();counts={};ids=[]
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern,expected in dict(previous['suites'],**{'test_temporal.py':76}).items():
        found=loader.discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=found.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('unexpected count '+pattern)
        collect(found);suite.addTests(found)
    if len(ids)!=len(set(ids)):raise RuntimeError('duplicate test identities')
    began=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);duration=time.perf_counter()-began
    after=history_integrity();baseline_integrity();failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped};acceptance={}
    for case in list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['A'+c for c in 'ABCDEFGHIJKLMNOPQRSTUVW']:
        method=next(n for n in dir(tests.TemporalAcceptance) if n.startswith('test_'+case+'_'));tid=tests.TemporalAcceptance(method).id();passed=tid not in failed|skipped
        diagnostic=case in {'AP','AQ','AS','AT','AU','AV','AW'}
        acceptance[case]=dict(test=tid,assertions_passed=passed,status=('diagnostic_completed' if diagnostic else 'functional_approved') if passed else 'failed',functional_approval=passed and not diagnostic)
    cost=json.loads((ROOT/'docs/SF_O12_6A_COST.json').read_text(encoding='utf8'))
    if any(c['outcome']=='invalid_document_or_fixture' for cases in cost['sizes'].values() for c in cases.values()):raise RuntimeError('invalid measurement fixture/document')
    if any(c['outcome']!='available' for c in cost['sizes']['600'].values()):raise RuntimeError('600 observation scenario failed')
    encoding={}
    for name in FILES:
        raw=(ROOT/name).read_bytes();text=raw.decode('utf8')
        if raw.startswith(b'\xef\xbb\xbf') or '\ufffd' in text:raise RuntimeError('invalid new UTF-8 evidence '+name)
        encoding[name]='utf8_no_bom'
    report=dict(version='sf-o12-6a-offline-validation-1',date='2026-12-04',base=BASE,passed=result.wasSuccessful() and not result.skipped,
        tests_run=result.testsRun,distinct_tests=len(set(ids)),previous_tests=509,new_tests=76,suites=counts,test_ids=sorted(ids),elapsed_seconds=duration,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=len(result.skipped),acceptance_cases=acceptance,
        historical_files_unchanged_before_and_after=[before,after],baseline_integrity=baseline,registry_counts=lib.registry()['counts'],indicator_registry_unchanged='sf-indicators-7',
        contracts_added=['sf-library-4','sf-expression-12','sf-types-5','sf-buffer-demand-4','sf-library-snapshot-4','sf-temporal-1'],profiles=['legacy','composition_offline'],
        work_ceiling=2000000,memory_entry_ceiling=100000,modeled_bytes_per_entry=512,temporal_hash_byte_ceiling=1048576,encoding=encoding,
        measured_scenarios={size:{outcome:sum(c['outcome']==outcome for c in cases.values()) for outcome in ('available','blocked_by_capacity')} for size,cases in cost['sizes'].items()},
        high_priority_scale_blocker='history-wide temporal consumer hits 1 MiB canonicalization at 2000; no limits raised, no state truncation',
        deferred=['signed ROC variant','boolean causal vector contract and SF-O12.6B operators','multitimeframe temporal numeric sources','higher-order endpoint rate dimensions','selective retention/streaming','native homologation','SF-O12.6B-F'],
        native_compilations=0,native_backtests=0,subagents=0,merge=False,cas_changed=False,old_contracts_preserved=True,setup019_formal_block_preserved=True,
        sf_o12_6a_offline_delivery=True,sf_o12_6b_started=False,human_approval_pending=True,
        source_sha256_lf={name:hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in FILES})
    (ROOT/'docs/SF_O12_6A_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','tests_run','distinct_tests','previous_tests','new_tests','historical_files_unchanged_before_and_after','measured_scenarios')}))
    return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
