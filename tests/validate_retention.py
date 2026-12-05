"""One final consolidated run of all frozen F IDs plus G.1 tests."""
from pathlib import Path
import sys,json,hashlib,subprocess,time,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib


def main():
    before=history_integrity()
    frozen=json.loads((ROOT/'docs/SF_O12_6F_VALIDATION.json').read_text())
    for path,sha in frozen['source_sha256_lf'].items():
        if path not in ('.gitignore','docs/SF_SUCCESSOR_PLAN.md'):
            assert hashlib.sha256((ROOT/path).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==sha,path
    changed=subprocess.check_output(['git','diff','7a54245','--name-only','--diff-filter=MDR'],text=True).splitlines()
    assert not set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md'},changed
    for path in changed:
        old=subprocess.check_output(['git','show','7a54245:'+path]).replace(b'\r\n',b'\n')
        assert (ROOT/path).read_bytes().replace(b'\r\n',b'\n').startswith(old),path
    suite=unittest.TestSuite();ids=[];counts={}
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern in list(frozen['suites'])+['test_retention.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();collect(found);suite.addTests(found)
    assert len(ids)==len(set(ids))
    assert set(frozen['test_ids']).issubset(ids)
    began=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite)
    elapsed=time.perf_counter()-began
    paths=['strategy_factory/retention_executor_v1.py','strategy_factory/retention_plan.py',
        'tests/test_retention.py','tests/measure_retention.py','tests/validate_retention.py',
        'docs/SF_O12_6G1_AUTHORIZATION.md','docs/SF_O12_6G1_ARCHITECTURE.md',
        'docs/SF_O12_6G1_COST.json','docs/SF_O12_6G1_REPORT.md']
    report=dict(version='sf-retention-validation-1',base='7a54245',passed=result.wasSuccessful() and not result.skipped,
        distinct_tests=len(ids),previous_tests=len(frozen['test_ids']),new_tests=counts['test_retention.py'],
        test_ids=sorted(ids),suites=counts,elapsed_seconds=elapsed,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],
        skipped=[t.id() for t,_ in result.skipped],historical_before_after=[before,history_integrity()],
        registry_counts=lib.registry()['counts'],existing_changes=changed,
        source_sha256_lf={p:hashlib.sha256((ROOT/p).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in paths},
        restrictions=dict(subagents=0,native_runs=0,merges=0,g2_started=False,g3_started=False,g4_started=False,o12_7_started=False))
    assert report['registry_counts']==dict(public=53,private=30)
    (ROOT/'docs/SF_O12_6G1_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','historical_before_after','registry_counts')}))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
