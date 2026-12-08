"""E.6 final frozen-baseline audit and exactly one full consolidation."""
from pathlib import Path
import hashlib,io,json,subprocess,sys,tarfile,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE=subprocess.check_output(['git','rev-parse','aa7b146'],cwd=ROOT,text=True).strip()

def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()
def dump(name,value):(ROOT/f'docs/SF_O12_8E6_{name}.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def integrity():
    frozen={};appends={}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE],cwd=ROOT))) as archive:
        for member in archive:
            if not member.isfile():continue
            old=archive.extractfile(member).read().replace(b'\r\n',b'\n');new=(ROOT/member.name).read_bytes().replace(b'\r\n',b'\n')
            if member.name in ('docs/SF_SUCCESSOR_PLAN.md','docs/research/DEVELOPMENT_TRACKER.md'):
                assert new.startswith(old) and new!=old,member.name;appends[member.name]=sha(new[len(old):])
            else:assert old==new,member.name;frozen[member.name]=sha(new)
    authorization=Path(r'C:\Users\User\.codex\attachments\bc714e9a-1802-41f8-b548-f686abcadf6f\Pasted text.txt').read_bytes()
    assert (ROOT/'docs/SF_O12_8E6_AUTHORIZATION.md').read_bytes()==authorization
    paths=list((ROOT/'docs').glob('SF_O12_8E6_*.md'))+[ROOT/'docs/SF_O12_8E5_APPROVAL.md',ROOT/'docs/SF_O12_8E6_GROWTH.json',ROOT/'docs/SF_O12_8E6_CONSULTED.json']
    paths += [ROOT/'strategy_factory/operational_archive_v1.py']+[ROOT/'tests'/n for n in ('test_operational_archive.py','measure_operational_archive.py','validate_operational_archive.py')]
    hashes={}
    for p in paths:
        raw=p.read_bytes();text=raw.decode('utf8',errors='strict')
        assert '\ufffd' not in text and '\u00c3\u00a7' not in text and '\u00e2\u20ac' not in text,p
        if p.name!='SF_O12_8E6_AUTHORIZATION.md':assert not raw.startswith(b'\xef\xbb\xbf'),p
        hashes[p.relative_to(ROOT).as_posix()]=sha(raw)
    return dict(frozen_files=len(frozen),frozen_sha256=sha(json.dumps(frozen,sort_keys=True).encode()),append_only=appends,source_sha256_lf=hashes,authorization_byte_exact=True,utf8_strict=True)


def main():
    marker=ROOT/'artifacts/SF_O12_8E6_CONSOLIDATION_STARTED.json'
    if marker.exists():raise RuntimeError('single final consolidation already started')
    audited=integrity();baseline=json.loads((ROOT/'docs/SF_O12_8E5_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1884
    suite=unittest.TestSuite();ids=[];counts={}
    def visit(tests):
        if isinstance(tests,unittest.TestSuite):
            for test in tests:visit(test)
        else:ids.append(tests.id())
    for pattern in list(baseline['suites'])+['test_operational_archive.py']:
        tests=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern);visit(tests)
        counts[pattern]=tests.countTestCases();suite.addTests(tests)
    assert len(ids)==len(set(ids))==1897 and set(baseline['test_ids']).issubset(ids)
    assert history_integrity()==201 and lib.registry()['counts']==dict(public=53,private=30)
    growth=json.loads((ROOT/'docs/SF_O12_8E6_GROWTH.json').read_text(encoding='utf8'))
    assert growth['admitted']==34 and growth['first_stop']['operation']==35 and growth['first_stop']['head_preserved']
    assert growth['audit']['verified'] and growth['audit']['cold_session_python_graph']<growth['audit']['hot_engine_python_graph']
    directory=ROOT/growth['archive_directory']
    for path,value in growth['files'].items():
        raw=(directory/path).read_bytes();assert len(raw)==value['bytes'] and hashlib.sha256(raw).hexdigest()==value['sha256']
    marker.write_text(json.dumps(dict(base=BASE,tests=len(ids),integrity=audited),indent=2)+'\n',encoding='utf8')
    start=time.perf_counter();log=ROOT/'artifacts/SF_O12_8E6_FINAL_TESTS.log'
    with log.open('w',encoding='utf8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=1).run(suite)
    assert integrity()==audited and history_integrity()==201
    evidence=sys.modules['test_operational_archive'].EVIDENCE
    equivalent=[r for r in evidence if 'name' in r];faults=[r for r in evidence if 'fault' in r]
    dump('EQUIVALENCE',dict(cases=equivalent,comparison='complete results excluding cost, exact states and pools',human_acceptance_required=True))
    dump('ATOMICITY',dict(cases=faults,all_prior_heads_preserved=all(r['head_preserved'] and r['prior_root']==r['after_root'] for r in faults),capacity_test='ArchiveFaultTests.test_capacity_failure_no_publication'))
    failed={test.id() for test,_ in result.failures+result.errors}
    integrity_tests=[x for x in ids if x.startswith('test_operational_archive.') and any(k in x for k in ('tampered','incomplete','missing','codec','prefix','standalone'))]
    dump('INTEGRITY',dict(tests=integrity_tests,all_passed=not any(x in failed for x in integrity_tests),anchored_growth_files=len(growth['files'])))
    dump('REPLAY',dict(cases=[dict(name=r['name'],verified=r['semantic_replay'],work=r['audit_work'],verification_work=r['verification_work'],categories=r['categories']) for r in equivalent],growth=growth['audit'],operational_restore=False))
    report=dict(version='sf-operational-archive-validation-1',base=BASE,date='2026-12-08',timezone='America/Sao_Paulo',passed=result.wasSuccessful() and not result.skipped,
        distinct_tests=len(ids),previous_tests=1884,new_tests=13,previous_ids_preserved=True,test_ids=sorted(ids),suites=counts,
        failures=[x.id() for x,_ in result.failures],errors=[x.id() for x,_ in result.errors],skips=[x.id() for x,_ in result.skipped],consolidated_runs=1,
        elapsed_seconds=time.perf_counter()-start,historical_before_after=[201,201],registry_counts=lib.registry()['counts'],integrity=audited,
        log_sha256=sha(log.read_bytes()),E6_partial=True,first_boundary=growth['first_stop'],human_evaluation_required=True,F_H_O12_9_started=False,
        restrictions=dict(subagents=0,historical_runtime_changes=False,historical_test_changes=False,quotas_enlarged=False,CAS_changes=False,native_compilations=0,native_backtests=0,MT5_started=False,Rico_started=False,merge=False))
    dump('VALIDATION',report)
    for p in (ROOT/'docs').glob('SF_O12_8E6_*.json'):json.loads(p.read_bytes().decode('utf8',errors='strict'))
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','failures','errors','skips','elapsed_seconds')}))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
