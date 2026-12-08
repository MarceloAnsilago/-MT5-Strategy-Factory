"""E.4 single final consolidation, frozen baseline and UTF-8 audit."""
from pathlib import Path
import hashlib,io,json,subprocess,sys,tarfile,time,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE=subprocess.check_output(['git','rev-parse','b945586'],cwd=ROOT,text=True).strip()
OUTPUT=ROOT/'docs/SF_O12_8E4_VALIDATION.json'


def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()


def integrity():
    frozen={};appends={}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE],cwd=ROOT))) as archive:
        for member in archive:
            if not member.isfile():continue
            old=archive.extractfile(member).read().replace(b'\r\n',b'\n')
            current=(ROOT/member.name).read_bytes().replace(b'\r\n',b'\n')
            if member.name in ('docs/SF_SUCCESSOR_PLAN.md','docs/research/DEVELOPMENT_TRACKER.md'):
                assert current.startswith(old) and current!=old,member.name
                appends[member.name]=sha(current[len(old):])
            else:
                assert current==old,member.name
                frozen[member.name]=sha(current)
    original=Path(r'C:\Users\User\.codex\attachments\5d386548-fc80-4aee-b052-eea031e62967\Pasted text.txt').read_bytes()
    assert original==(ROOT/'docs/SF_O12_8E4_AUTHORIZATION.md').read_bytes()
    paths=list((ROOT/'docs').glob('SF_O12_8E4_*'))+[ROOT/'docs/SF_O12_8E3_APPROVAL.md']
    paths+=list((ROOT/'strategy_factory').glob('resource_*_v1.py'))+[ROOT/'strategy_factory/profiled_operations_v1.py']
    paths += [ROOT/'tests'/name for name in ('test_profiled_operations.py','measure_profiled_operations.py','validate_profiled_operations.py')]
    hashes={}
    for path in paths:
        if path==OUTPUT or path.name=='SF_O12_8E4_ATOMICITY.json':continue
        raw=path.read_bytes();text=raw.decode('utf8',errors='strict')
        assert '\ufffd' not in text and '\u00c3\u00a7' not in text and '\u00e2\u20ac' not in text,path
        assert not raw.startswith(b'\xef\xbb\xbf'),path
        hashes[path.relative_to(ROOT).as_posix()]=sha(raw)
    return dict(frozen_files=len(frozen),frozen_sha256=sha(json.dumps(frozen,sort_keys=True).encode()),
                append_only=appends,source_sha256_lf=hashes,utf8_strict=True,authorization_byte_exact=True)


def main():
    marker=ROOT/'artifacts/SF_O12_8E4_CONSOLIDATION_STARTED.json'
    if marker.exists():raise RuntimeError('Final consolidation already started; no automatic repetition')
    audited=integrity()
    baseline=json.loads((ROOT/'docs/SF_O12_8E3_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1825
    suite=unittest.TestSuite();ids=[];counts={}
    def visit(tests):
        if isinstance(tests,unittest.TestSuite):
            for test in tests:visit(test)
        else:ids.append(tests.id())
    for pattern in list(baseline['suites'])+['test_profiled_operations.py']:
        tests=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        visit(tests);counts[pattern]=tests.countTestCases();suite.addTests(tests)
    assert len(ids)==len(set(ids))==1836 and set(baseline['test_ids']).issubset(ids)
    assert history_integrity()==201 and lib.registry()['counts']==dict(public=53,private=30)
    measures=json.loads((ROOT/'docs/SF_O12_8E4_MEASUREMENTS.json').read_text(encoding='utf8'))
    assert measures[0]['reason']=='incremental bridge records' and measures[1]['status']=='controlled'
    assert all(x['replay']['verified'] for x in measures)
    growth=json.loads((ROOT/'docs/SF_O12_8E4_GROWTH.json').read_text(encoding='utf8'))
    assert [x['admitted'] for x in growth]==[23,128] and all(x['replay']['verified'] for x in growth)
    marker.parent.mkdir(exist_ok=True)
    marker.write_text(json.dumps(dict(base=BASE,tests=len(ids),integrity=audited),indent=2)+'\n',encoding='utf8')
    start=time.perf_counter();log=ROOT/'artifacts/SF_O12_8E4_FINAL_TESTS.log'
    with log.open('w',encoding='utf8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=1).run(suite)
    assert integrity()==audited and history_integrity()==201
    atomicity=sys.modules['test_profiled_operations'].ATOMICITY
    (ROOT/'docs/SF_O12_8E4_ATOMICITY.json').write_text(json.dumps(dict(source='single final consolidation',cases=atomicity),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    report=dict(version='sf-profiled-operations-validation-1',base=BASE,date='2026-12-08',timezone='America/Sao_Paulo',
        passed=result.wasSuccessful() and not result.skipped,distinct_tests=len(ids),previous_tests=1825,new_tests=11,
        previous_ids_preserved=True,test_ids=sorted(ids),suites=counts,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skips=[t.id() for t,_ in result.skipped],
        consolidated_runs=1,elapsed_seconds=time.perf_counter()-start,historical_before_after=[201,201],registry_counts=lib.registry()['counts'],
        integrity=audited,log_sha256=sha(log.read_bytes()),atomicity_sha256=sha((ROOT/'docs/SF_O12_8E4_ATOMICITY.json').read_bytes()),
        E_functional_acceptance=False,E5_started=False,F_H_O12_9_started=False,human_evaluation_required=True,
        restrictions=dict(subagents=0,historical_runtime_changes=False,historical_test_changes=False,global_limits_changed=False,
            mt5_started=False,rico_started=False,native_compilations=0,native_backtests=0,merge=False,CAS_changes=False))
    OUTPUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for path in (OUTPUT,ROOT/'docs/SF_O12_8E4_ATOMICITY.json'):
        raw=path.read_bytes();assert '\ufffd' not in raw.decode('utf8',errors='strict')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','failures','errors','skips','elapsed_seconds')}))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
