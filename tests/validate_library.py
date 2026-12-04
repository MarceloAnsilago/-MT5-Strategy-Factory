"""Consolidated F.1 offline round; never runs native suites or rewrites old evidence."""
import hashlib,json,sys,time,unittest,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from test_indicator_library import history_integrity,LibraryAcceptance
from strategy_factory import indicator_library as lib

BASE='e9bedae'
NEW_FILES=['strategy_factory/indicator_library.py','strategy_factory/library_inventory.py',
    'strategy_factory/library_plan.py','strategy_factory/library_executor.py',
    'tests/test_indicator_library.py','tests/library_scenarios.py','tests/measure_library.py',
    'tests/validate_library.py','docs/SF_O12_5F_1_ARCHITECTURE.md',
    'docs/SF_O12_5F_1_INVENTORY.json','docs/SF_O12_5F_1_COST.json']


def baseline_integrity():
    # Every tracked pre-F.1 file is immutable except the two explicitly additive files.
    changed=subprocess.check_output(['git','diff',BASE,'--name-only','--diff-filter=MDR'],cwd=ROOT).decode().splitlines()
    unexpected=set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md'}
    if unexpected:raise RuntimeError('Approved baseline changed: '+str(sorted(unexpected)))
    return dict(protected_baseline=BASE,allowed_additive_files=sorted(changed))


def main():
    before=history_integrity();pins=baseline_integrity()
    previous=json.loads((ROOT/'docs/SF_O12_5E_VALIDATION.json').read_text(encoding='utf8'))
    if previous['distinct_tests']!=348:raise RuntimeError('baseline distinct test count')
    loader=unittest.TestLoader();suite=unittest.TestSuite();counts={};ids=[]
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern,expected in dict(previous['suites'],**{'test_indicator_library.py':49}).items():
        tests=loader.discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=tests.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('Unexpected count: '+pattern)
        collect(tests);suite.addTests(tests)
    if len(set(ids))!=len(ids):raise RuntimeError('duplicate tests')
    start=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);duration=time.perf_counter()-start
    after=history_integrity();baseline_integrity();failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    cases=list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['A'+c for c in 'ABCDEFGHIJ'];acceptance={}
    diagnostics={'T','AD','AE'};blocked={'Z','AC'}
    for case in cases:
        test=next(n for n in dir(LibraryAcceptance) if n.startswith('test_'+case+'_'))
        tid=LibraryAcceptance(test).id();passed=tid not in failed|skipped
        status='blocked_by_limit' if case in blocked else 'diagnostic_completed' if case in diagnostics else 'documented_preparation' if case=='AJ' else 'functional_passed'
        acceptance[case]=dict(test=tid,assertions_passed=passed,status=status if passed else 'failed',
            functional_approval=passed and status=='functional_passed')
    cost=json.loads((ROOT/'docs/SF_O12_5F_1_COST.json').read_text(encoding='utf8'))
    inventory=json.loads((ROOT/'docs/SF_O12_5F_1_INVENTORY.json').read_text(encoding='utf8'))
    if inventory!=json.loads(json.dumps(lib.registry())):raise RuntimeError('stale generated inventory')
    for key in 'ABCDEFGH':
        r=cost['scenarios'][key]['demand'];expected='blocked_by_limit' if key in 'EH' else 'functional_available'
        if r['outcome']!=expected:raise RuntimeError('scenario evidence mismatch '+key)
    report=dict(version='sf-o12-5f-1-offline-validation-1',date='2026-12-04',base=BASE,
        passed=result.wasSuccessful() and not result.skipped,tests_run=result.testsRun,distinct_tests=len(set(ids)),
        previous_tests=348,new_tests=49,suites=counts,elapsed_seconds=duration,skipped=len(result.skipped),
        failures=sorted(failed),errors=[t.id() for t,_ in result.errors],test_ids=sorted(ids),
        acceptance_cases=acceptance,historical_files_unchanged_before_and_after=[before,after],baseline_integrity=pins,
        registry_counts=inventory['counts'],contracts_added=['sf-library-1','sf-buffer-demand-1','sf-library-snapshot-1','sf-library-inventory-1'],
        preserved_contracts=['sf-expression-1..9','sf-indicators-1..6','sf-types-1..3','sf-calendar-1','sf-volume-source-1','sf-volume-dataset-1','g1'],
        deferred=['finite-window recovery','cross-provenance comparison contract','expanded complexity profiles',
                  'SAR','HiLo','Supertrend','Ichimoku','SF-O12.6 operators','creative engine'],
        native_compilations=0,native_backtests=0,subagents=0,cas_changed=False,production_limits_changed=False,
        sf_o12_5f_2_started=False,sf_o12_5f_3_started=False,
        source_sha256_lf={name:hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in NEW_FILES})
    (ROOT/'docs/SF_O12_5F_1_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','tests_run','distinct_tests','previous_tests','new_tests','historical_files_unchanged_before_and_after')}))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
