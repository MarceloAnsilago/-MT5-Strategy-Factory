"""One final D.1 consolidation. Never auto-repeat after a started attempt."""
from pathlib import Path
import sys,json,hashlib,io,tarfile,subprocess,time,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE='5f1b3345be06a12debbda5fb02fef82dfbaf5ce2'
AUTH=Path(r'C:\Users\User\.codex\attachments\d6ed0ee4-bf26-4b39-b378-8050c1ad489f\Pasted text.txt')
APPENDS=('docs/SF_SUCCESSOR_PLAN.md','docs/research/DEVELOPMENT_TRACKER.md')


def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()


def integrity():
    frozen,appended={},{}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE],cwd=ROOT))) as tar:
        for member in tar:
            if not member.isfile():continue
            old=tar.extractfile(member).read().replace(b'\r\n',b'\n')
            current=(ROOT/member.name).read_bytes().replace(b'\r\n',b'\n')
            if member.name in APPENDS:
                assert current.startswith(old) and current!=old,member.name
                appended[member.name]=dict(prefix=sha(old),suffix=sha(current[len(old):]))
            else:
                assert old==current,member.name
                frozen[member.name]=sha(current)
    assert AUTH.read_bytes()==(ROOT/'docs/SF_O12_8D1_AUTHORIZATION.md').read_bytes()
    paths=list((ROOT/'docs').glob('SF_O12_8D1*'))+[ROOT/'strategy_factory/pending_orders_incremental_v1.py',
        ROOT/'tests/test_pending_incremental.py',ROOT/'tests/measure_pending_incremental.py',Path(__file__)]
    hashes={}
    for path in paths:
        if path.name=='SF_O12_8D1_VALIDATION.json':continue
        raw=path.read_bytes();s=raw.decode('utf8',errors='strict')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in s,path
        assert '\u00c3\u00a7' not in s and '\u00e2\u20ac' not in s,path
        if path.suffix=='.md':assert '??' not in s,path
        hashes[path.relative_to(ROOT).as_posix()]=sha(raw)
    return dict(frozen_files=len(frozen),frozen_sha256=sha(json.dumps(frozen,sort_keys=True).encode()),
        append_only=appended,source_sha256_lf=hashes,authorization_byte_exact=True,utf8_strict=True)


def main():
    marker=ROOT/'artifacts/SF_O12_8D1_CONSOLIDATION_STARTED.json'
    if marker.exists():raise RuntimeError('D.1 consolidation already started; no automatic repeat')
    audited=integrity()
    baseline=json.loads((ROOT/'docs/SF_O12_8D_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1755
    suite,counts,ids=unittest.TestSuite(),{},[]
    def visit(x):
        if isinstance(x,unittest.TestSuite):
            for v in x:visit(v)
        else:ids.append(x.id())
    for pattern in list(baseline['suites'])+['test_pending_incremental.py']:
        tests=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=tests.countTestCases();visit(tests);suite.addTests(tests)
    assert len(ids)==len(set(ids)) and set(baseline['test_ids']).issubset(ids)
    assert history_integrity()==201 and lib.registry()['counts']==dict(public=53,private=30)
    costs=json.loads((ROOT/'docs/SF_O12_8D1_COST.json').read_text(encoding='utf8'))
    assert len(costs['cases'])==6
    assert all(x['after']['status']=='completed' and x['after']['cumulative_work']==x['after']['replay_work']<=2000000 for x in costs['cases'])
    assert json.loads((ROOT/'docs/SF_O12_8D1_REPLAY.json').read_text(encoding='utf8'))['verified']
    marker.write_text(json.dumps(dict(base=BASE,tests=len(ids),integrity=audited),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    log=ROOT/'artifacts/SF_O12_8D1_FINAL_TESTS.log';start=time.perf_counter()
    with log.open('w',encoding='utf8') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=1).run(suite)
    assert integrity()==audited and history_integrity()==201
    report=dict(version='sf-pending-incremental-validation-1',date='2026-12-07',timezone='America/Sao_Paulo',base=BASE,
        passed=result.wasSuccessful() and not result.skipped,distinct_tests=len(ids),previous_tests=1755,
        new_tests=counts['test_pending_incremental.py'],test_ids=sorted(ids),suites=counts,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],
        skips=[t.id() for t,_ in result.skipped],elapsed_seconds=time.perf_counter()-start,
        consolidated_runs=1,previous_ids_preserved=True,historical_before_after=[201,201],
        registry_counts=lib.registry()['counts'],integrity=audited,log_sha256=sha(log.read_bytes()),
        fundamental_cases_recovered=True,human_approval_of_D=False,human_evaluation_pending=True,
        restrictions=dict(subagents=0,real_orders=0,mt5_started=False,rico_started=False,native_compilations=0,
            native_backtests=0,merge=False,quotas_enlarged=False,historical_runtime_changes=False,
            o12_8e_started=False,o12_9_started=False,definitive_order_persistence=False))
    (ROOT/'docs/SF_O12_8D1_VALIDATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','new_tests','failures','errors','skips','elapsed_seconds')}))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
