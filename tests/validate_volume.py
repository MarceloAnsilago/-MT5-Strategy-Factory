"""One consolidated SF-O12.5E offline acceptance/regression round; no native suites."""
import hashlib,json,sys,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
BASE='9203f7ec1c0e4310469121bf0111c02e981c789a'
FILES=['strategy_factory/volume_graph.py','strategy_factory/volume_types.py','strategy_factory/expressions_v9.py',
       'strategy_factory/research/volume_dataset.py','strategy_factory/research/volume_indicators.py',
       'tests/test_volume_indicators.py','tests/measure_volume.py','tests/validate_volume.py',
       'tests/fixtures/research/volume_v1.json','config/generator/volume_v9_examples.json',
       'docs/SF_O12_5E_COST.json','docs/SF_O12_5E_VOLUME.md']


def historical():
    anchors=json.loads((ROOT/'docs/SF_O11_STORAGE_VALIDATION.json').read_text(encoding='utf8'))['historical_hashes']
    bad=[name for name,digest in anchors.items() if not (ROOT/name).is_file() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest]
    if len(anchors)!=201 or bad:raise RuntimeError('Historical integrity mismatch: '+str(bad))
    return len(anchors)


def main():
    before=historical();previous=json.loads((ROOT/'docs/SF_O12_5D_VALIDATION.json').read_text(encoding='utf8'))
    loader=unittest.TestLoader();suite=unittest.TestSuite();counts={}
    for pattern,expected in dict(previous['suites'],**{'test_volume_indicators.py':62}).items():
        tests=loader.discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=tests.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('Unexpected suite count: '+pattern)
        suite.addTests(tests)
    start=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);elapsed=time.perf_counter()-start;after=historical()
    from test_volume_indicators import VolumeAcceptanceTests,FIXTURE_SHA
    from strategy_factory.research import volume_indicators as kernels
    reg=kernels.registry();passed=result.wasSuccessful() and not result.skipped;failed_ids=[t.id() for t,_ in result.failures+result.errors]
    cases=list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['A'+letter for letter in 'ABCDEFGHIJKLMNOPQRS']
    acceptance={case:dict(test=(test:=next(n for n in dir(VolumeAcceptanceTests) if n.startswith('test_'+case+'_'))),
                         passed=not any(test in name for name in failed_ids) and not any(test in t.id() for t,_ in result.skipped)) for case in cases}
    report=dict(version='sf-o12-5e-offline-validation-1',date='2026-12-03',base=BASE,passed=passed,tests_run=result.testsRun,distinct_tests=sum(counts.values()),
        suites=counts,previous_tests=286,new_tests=62,elapsed_seconds=elapsed,acceptance_cases=acceptance,skipped=len(result.skipped),
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],historical_files_unchanged_before_and_after=[before,after],
        native_compilations=0,real_backtests=0,cas_changed=False,native_equivalence_claimed=False,real_market_volume_availability_claimed=False,
        sf_o12_5f_started=False,contracts=['sf-volume-source-1','sf-volume-dataset-1','sf-types-3','sf-expression-9','sf-indicators-6'],
        public_registry_components=sum(r['public'] for r in reg.values()),private_kernel_components=sum(not r['public'] for r in reg.values()),
        volume_fixture_sha256=FIXTURE_SHA,deferred=['same-clock RVOL','forming volume','real-source/native homologation','MQL5 equivalence','aggression sources','late-publication/backfill'],
        source_sha256_lf={name:hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in FILES})
    (ROOT/'docs/SF_O12_5E_VALIDATION.json').write_bytes((json.dumps(report,indent=2)+'\n').encode('utf8'))
    print(json.dumps({key:report[key] for key in ('passed','tests_run','distinct_tests','previous_tests','new_tests','historical_files_unchanged_before_and_after')}))
    return 0 if passed else 1


if __name__=='__main__':raise SystemExit(main())
