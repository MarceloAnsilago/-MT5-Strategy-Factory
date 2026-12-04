"""One consolidated F.2 offline round; keeps all previous evidence immutable."""
import hashlib,json,sys,time,unittest,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from test_indicator_library import history_integrity
from test_recurrent_indicators import RecurrentAcceptance
from strategy_factory import indicator_library_v2 as lib
BASE='177a678d4aec576b33f17edaae2eae948d75d232'
FILES=['strategy_factory/indicator_library_v2.py','strategy_factory/library_inventory_v2.py',
    'strategy_factory/library_plan_v2.py','strategy_factory/library_executor_v2.py',
    'strategy_factory/recurrent_graph.py','strategy_factory/research/recurrent_indicators.py',
    'tests/recurrent_fixtures.py','tests/test_recurrent_indicators.py','tests/measure_recurrent.py','tests/validate_recurrent.py',
    'docs/SF_O12_5F_2_RECURRENT.md','docs/SF_O12_5F_2_REFERENCES.json',
    'docs/SF_O12_5F_2_INVENTORY.json','docs/SF_O12_5F_2_COST.json']


def baseline_integrity():
    names=subprocess.check_output(['git','diff',BASE,'--name-only','--diff-filter=MDR'],cwd=ROOT).decode().splitlines()
    unexpected=set(names)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md'}
    if unexpected:raise RuntimeError('Approved baseline changed: '+str(sorted(unexpected)))
    return dict(base=BASE,allowed_additive_files=sorted(names))


def main():
    before=history_integrity();base=baseline_integrity()
    previous=json.loads((ROOT/'docs/SF_O12_5F_1_VALIDATION.json').read_text(encoding='utf8'))
    if previous['distinct_tests']!=397:raise RuntimeError('baseline count mismatch')
    counts={};ids=[];loader=unittest.TestLoader();suite=unittest.TestSuite()
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern,expected in dict(previous['suites'],**{'test_recurrent_indicators.py':60}).items():
        tests=loader.discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=tests.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('Unexpected suite count: '+pattern)
        collect(tests);suite.addTests(tests)
    if len(set(ids))!=len(ids):raise RuntimeError('duplicate test IDs')
    start=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);duration=time.perf_counter()-start
    after=history_integrity();baseline_integrity()
    failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    cases=list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['A'+x for x in 'ABCDEFGHIJKLMNOPQR'];acceptance={}
    for case in cases:
        method=next(m for m in dir(RecurrentAcceptance) if m.startswith('test_'+case+'_'));tid=RecurrentAcceptance(method).id();passed=tid not in failed|skipped
        status='diagnostic_completed' if case=='AN' else 'functional_passed'
        acceptance[case]=dict(test=tid,assertions_passed=passed,status=status if passed else 'failed',functional_approval=passed and status=='functional_passed')
    inv=json.loads((ROOT/'docs/SF_O12_5F_2_INVENTORY.json').read_text(encoding='utf8'))
    if inv!=json.loads(json.dumps(lib.registry())):raise RuntimeError('stale recurrent inventory')
    cost=json.loads((ROOT/'docs/SF_O12_5F_2_COST.json').read_text(encoding='utf8'))
    for name,case in cost['scenarios'].items():
        if case['outcome']!=('blocked_by_limit' if name=='Ichimoku_joint_plus_extreme_limit' else 'functional_available'):raise RuntimeError('unexpected measured outcome '+name)
    report=dict(version='sf-o12-5f-2-offline-validation-1',date='2026-12-04',base=BASE,
        passed=result.wasSuccessful() and not result.skipped,tests_run=result.testsRun,distinct_tests=len(set(ids)),previous_tests=397,new_tests=60,
        suites=counts,test_ids=sorted(ids),elapsed_seconds=duration,skipped=len(result.skipped),failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],
        acceptance_cases=acceptance,additional_limit_diagnostic=dict(scenario='Ichimoku_joint_plus_extreme_limit',status='blocked_by_limit',references=17,limit=16,functional_approval=False),
        implemented=['PARABOLIC_SAR','SUPERTREND','HILO_ACTIVATOR','ICHIMOKU_RAW'],
        deferred=['Ichimoku temporal/display displacement and complete conventional indicator','SF-O12.6 temporal operators','SF-O12.9 operational stops','F.3 admission/execution/limits/provenance/recovery/optimization'],
        registry_counts=inv['counts'],historical_files_unchanged_before_and_after=[before,after],baseline_integrity=base,
        contracts_added=['sf-expression-10','sf-indicators-7','sf-library-2','sf-buffer-demand-2','sf-library-snapshot-2','sf-library-inventory-2'],
        type_contract='sf-types-3 unchanged; boolean regime',previous_contracts_preserved=True,
        native_compilations=0,native_backtests=0,subagents=0,cas_changed=False,production_limits_changed=False,sf_o12_5f_3_started=False,
        source_sha256_lf={name:hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in FILES})
    (ROOT/'docs/SF_O12_5F_2_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','tests_run','distinct_tests','previous_tests','new_tests','historical_files_unchanged_before_and_after')}))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
