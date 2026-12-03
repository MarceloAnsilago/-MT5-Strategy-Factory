"""One consolidated offline acceptance/regression round; no native suites or MT5 access."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
BASE='a79c4eb27d454d8a2d71aaebf908c198d90e9b39'
FILES=['strategy_factory/oscillator_graph.py','strategy_factory/expressions_v7.py',
       'strategy_factory/research/oscillator_indicators.py','tests/test_oscillator_indicators.py',
       'tests/measure_oscillators.py','tests/validate_oscillators.py',
       'config/generator/oscillators_v7_examples.json','docs/SF_O12_5C_COST.json',
       'docs/SF_O12_5C_OSCILLATORS.md']


def historical():
    anchors=json.loads((ROOT/'docs/SF_O11_STORAGE_VALIDATION.json').read_text())['historical_hashes']
    bad=[name for name,digest in anchors.items() if not (ROOT/name).is_file() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest]
    if len(anchors)!=201 or bad:raise RuntimeError('Historical integrity mismatch: '+str(bad))
    return len(anchors)


def main():
    before=historical();previous=json.loads((ROOT/'docs/SF_O12_5B_VALIDATION.json').read_text())
    loader=unittest.TestLoader();suite=unittest.TestSuite();counts={}
    for pattern,expected in dict(previous['suites'],**{'test_oscillator_indicators.py':40}).items():
        tests=loader.discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=tests.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('Unexpected suite count: '+pattern)
        suite.addTests(tests)
    result=unittest.TextTestRunner(verbosity=1).run(suite)
    after=historical()
    acceptance={case:dict(passed=result.wasSuccessful(),test=next(n for n in dir(__import__('test_oscillator_indicators').OscillatorAcceptanceTests) if n.startswith('test_'+case+'_')))
                for case in list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['AA','AB','AC','AD','AE','AF']}
    report=dict(version='sf-o12-5c-offline-validation-1',date='2026-12-03',base=BASE,
        passed=result.wasSuccessful(),tests_run=result.testsRun,distinct_tests=sum(counts.values()),suites=counts,
        previous_tests=200,new_tests=40,acceptance_cases=acceptance,skipped=len(result.skipped),
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],
        historical_files_unchanged_before_and_after=[before,after],native_compilations=0,real_backtests=0,
        cas_changed=False,native_equivalence_claimed=False,profit_equivalence_claimed=False,
        sf_o12_5d_started=False,public_registry_components=32,private_kernel_components=10,
        deferred=['Parabolic SAR','HiLo Activator','Supertrend','Ichimoku'],
        source_sha256_lf={name:hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for name in FILES})
    (ROOT/'docs/SF_O12_5C_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','tests_run','distinct_tests','previous_tests','new_tests','historical_files_unchanged_before_and_after')}))
    return 0 if result.wasSuccessful() else 1


if __name__=='__main__':raise SystemExit(main())
