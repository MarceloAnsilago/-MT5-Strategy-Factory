"""Single consolidated SF-O12.5D offline round; excludes all native suites."""
import hashlib,json,sys,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
BASE='46c4d79597b894cb7e44a44fe4e146bcf5f3e3a3'
FILES=['strategy_factory/volatility_graph.py','strategy_factory/expressions_v8.py',
       'strategy_factory/research/volatility_indicators.py','tests/test_volatility_indicators.py',
       'tests/measure_volatility.py','tests/validate_volatility.py',
       'config/generator/volatility_v8_examples.json','docs/SF_O12_5D_COST.json','docs/SF_O12_5D_VOLATILITY.md']


def historical():
    anchors=json.loads((ROOT/'docs/SF_O11_STORAGE_VALIDATION.json').read_text())['historical_hashes']
    bad=[name for name,digest in anchors.items() if not (ROOT/name).is_file() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest]
    if len(anchors)!=201 or bad:raise RuntimeError('Historical integrity mismatch: '+str(bad))
    return len(anchors)


def main():
    before=historical();previous=json.loads((ROOT/'docs/SF_O12_5C_VALIDATION.json').read_text())
    loader=unittest.TestLoader();suite=unittest.TestSuite();counts={}
    for pattern,expected in dict(previous['suites'],**{'test_volatility_indicators.py':46}).items():
        tests=loader.discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=tests.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('Unexpected suite count: '+pattern)
        suite.addTests(tests)
    start=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);elapsed=time.perf_counter()-start
    after=historical()
    from test_volatility_indicators import VolatilityAcceptanceTests
    from strategy_factory.research import volatility_indicators as kernels
    reg=kernels.registry();passed=result.wasSuccessful() and not result.skipped
    failed_ids=[t.id() for t,_ in result.failures+result.errors]
    acceptance={case:dict(test=(test:=next(n for n in dir(VolatilityAcceptanceTests) if n.startswith('test_'+case+'_'))),
                         passed=not any(test in name for name in failed_ids) and not any(test in t.id() for t,_ in result.skipped))
                for case in list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['AA','AB','AC','AD','AE','AF','AG','AH','AI','AJ']}
    report=dict(version='sf-o12-5d-offline-validation-1',date='2026-12-03',base=BASE,passed=passed,
        tests_run=result.testsRun,distinct_tests=sum(counts.values()),suites=counts,previous_tests=240,new_tests=46,
        elapsed_seconds=elapsed,acceptance_cases=acceptance,skipped=len(result.skipped),
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],
        historical_files_unchanged_before_and_after=[before,after],native_compilations=0,real_backtests=0,
        cas_changed=False,native_equivalence_claimed=False,convergence_claimed=False,sf_o12_5e_started=False,
        public_registry_components=sum(r['public'] for r in reg.values()),private_kernel_components=sum(not r['public'] for r in reg.values()),
        deferred=['Supertrend','annualized historical volatility'],
        source_sha256_lf={name:hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in FILES})
    (ROOT/'docs/SF_O12_5D_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','tests_run','distinct_tests','previous_tests','new_tests','historical_files_unchanged_before_and_after')}))
    return 0 if passed else 1


if __name__=='__main__':raise SystemExit(main())
