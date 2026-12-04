"""Single final F.3 offline regression round; preserves all prior evidence."""
from pathlib import Path
import hashlib,json,sys,time,unittest,subprocess
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
import test_integrated_library as tests
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v3 as library
BASE='e1f9274f70d8eb0ec3533ad699d1759eca118147'
FILES=['strategy_factory/admission_budget.py','strategy_factory/integrated_types.py','strategy_factory/integrated_graph.py',
    'strategy_factory/indicator_library_v3.py','strategy_factory/library_plan_v3.py','strategy_factory/library_executor_v3.py','strategy_factory/research/integrated_context.py',
    'tests/integrated_fixtures.py','tests/test_integrated_library.py','tests/measure_integrated.py','tests/validate_integrated.py',
    'docs/SF_O12_5F_3_CLOSURE.md','docs/SF_O12_5F_3_ENCODING.json','docs/SF_O12_5F_3_ENCODING_ERRATA.md',
    'docs/SF_O12_5F_3_COST.json','docs/SF_O12_5F_3_INVENTORY.json','docs/SF_O12_5F_3_COVERAGE.json']


def baseline_integrity():
    changed=subprocess.check_output(['git','diff',BASE,'--name-only','--diff-filter=MDR'],cwd=ROOT).decode().splitlines()
    unexpected=set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md'}
    if unexpected:raise RuntimeError('Approved baseline modified: '+str(sorted(unexpected)))
    return dict(base=BASE,allowed_additive_files=sorted(changed))


def main():
    before=history_integrity();baseline=baseline_integrity()
    previous=json.loads((ROOT/'docs/SF_O12_5F_2_VALIDATION.json').read_text(encoding='utf8'))
    if previous['distinct_tests']!=457:raise RuntimeError('baseline test count')
    inventory=library.registry();(ROOT/'docs/SF_O12_5F_3_INVENTORY.json').write_text(json.dumps(inventory,indent=2)+'\n',encoding='utf8')
    loader=unittest.TestLoader();suite=unittest.TestSuite();counts={};ids=[]
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern,expected in dict(previous['suites'],**{'test_integrated_library.py':52}).items():
        found=loader.discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=found.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('Unexpected count: '+pattern)
        collect(found);suite.addTests(found)
    if len(set(ids))!=len(ids):raise RuntimeError('duplicate tests')
    began=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);duration=time.perf_counter()-began
    after=history_integrity();baseline_integrity();failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    coverage=tests.CATALOGUE_EVIDENCE;coverage_complete=set(coverage)==set(library.kernels.PUBLIC)
    coverage_report=dict(version='sf-integrated-functional-coverage-1',registry='sf-indicators-7',public_components=53,
        complete=coverage_complete,subtests_are_not_counted_as_distinct_tests=True,
        components={name:dict(evidence,assertions_passed=evidence['test'] not in failed|skipped) for name,evidence in sorted(coverage.items())})
    (ROOT/'docs/SF_O12_5F_3_COVERAGE.json').write_text(json.dumps(coverage_report,indent=2)+'\n',encoding='utf8')
    cases=list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['A'+c for c in 'ABCDEFGHIJKLMNOP'];acceptance={}
    diagnostics={'AB','AH','AJ','AK','AN','AO','AP'}
    for case in cases:
        method=next(n for n in dir(tests.IntegratedAcceptance) if n.startswith('test_'+case+'_'));tid=tests.IntegratedAcceptance(method).id();passed=tid not in failed|skipped
        status='deferred' if case=='Z' else 'diagnostic_completed' if case in diagnostics else 'functional_approved'
        acceptance[case]=dict(test=tid,assertions_passed=passed,status=status if passed else 'failed',functional_approval=passed and status=='functional_approved')
    cost=json.loads((ROOT/'docs/SF_O12_5F_3_COST.json').read_text(encoding='utf8'))
    for name,case in cost['sizes']['600']['scenarios'].items():
        if case['outcome']!='functional_available':raise RuntimeError('600-observation scenario failed '+name)
    if any(case['outcome']=='invalid_document_or_fixture' for size in cost['sizes'].values() for case in size['scenarios'].values()):raise RuntimeError('invalid capacity fixture/document')
    report=dict(version='sf-o12-5f-3-offline-validation-1',date='2026-12-04',base=BASE,passed=result.wasSuccessful() and not result.skipped and coverage_complete,
        tests_run=result.testsRun,distinct_tests=len(set(ids)),previous_tests=457,new_tests=52,suites=counts,test_ids=sorted(ids),
        elapsed_seconds=duration,failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=len(result.skipped),
        acceptance_cases=acceptance,registry_counts=inventory['counts'],functional_public_coverage=coverage_complete,
        historical_files_unchanged_before_and_after=[before,after],baseline_integrity=baseline,
        contracts_added=['sf-library-3','sf-expression-11','sf-types-4','sf-buffer-demand-3','sf-library-snapshot-3'],indicator_registry_unchanged='sf-indicators-7',
        profiles=['legacy','composition_offline'],production_profile_homologated=False,work_ceiling=2000000,memory_entry_ceiling=100000,modeled_bytes_per_entry=512,
        deferred=['finite-window recovery through blocked sources/vector kernels','production capacity profiles','monotonic deque','general architectural refactor','native homologation','SF-O12.6'],
        native_compilations=0,native_backtests=0,subagents=0,cas_changed=False,old_contracts_preserved=True,sf_o12_6_started=False,
        offline_closure_proposed=True,human_approval_pending=True,
        source_sha256_lf={name:hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in FILES})
    (ROOT/'docs/SF_O12_5F_3_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','tests_run','distinct_tests','previous_tests','new_tests','historical_files_unchanged_before_and_after','functional_public_coverage')}))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
