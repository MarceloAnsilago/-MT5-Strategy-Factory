"""F.2 frozen-baseline review and exactly one final consolidation."""
from pathlib import Path
import hashlib,io,json,subprocess,sys,tarfile,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE=subprocess.check_output(['git','rev-parse','22a8003'],cwd=ROOT,text=True).strip()

def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()
def dump(name,value):(ROOT/f'docs/SF_O12_8F2_{name}.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def integrity():
    frozen={};appends={}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE],cwd=ROOT,stderr=subprocess.PIPE))) as archive:
        for member in archive:
            if not member.isfile():continue
            old=archive.extractfile(member).read().replace(b'\r\n',b'\n');new=(ROOT/member.name).read_bytes().replace(b'\r\n',b'\n')
            if member.name in ('docs/SF_SUCCESSOR_PLAN.md','docs/research/DEVELOPMENT_TRACKER.md'):
                assert new.startswith(old) and new!=old,member.name;appends[member.name]=sha(new[len(old):])
            else:assert old==new,member.name;frozen[member.name]=sha(new)
    auth=Path(r'C:\Users\User\.codex\attachments\42cb3704-958e-4af4-b962-ed34f12c92e1\Pasted text.txt').read_bytes()
    assert (ROOT/'docs/SF_O12_8F2_AUTHORIZATION.md').read_bytes()==auth
    paths=list((ROOT/'docs').glob('SF_O12_8F2_*.md'))+[ROOT/'docs/SF_O12_8F1_PARTIAL_APPROVAL.md',ROOT/'docs/SF_O12_8F2_GROWTH.json',ROOT/'docs/SF_O12_8F2_CONSULTED.json',ROOT/'docs/SF_O12_8F2_RECORD_PRESSURE.json',ROOT/'strategy_factory/archived_checkpoint_v1.py']
    paths += [ROOT/'tests'/n for n in ('test_archived_checkpoint.py','measure_archived_checkpoint.py','validate_archived_checkpoint.py')]
    hashes={}
    for p in paths:
        raw=p.read_bytes();text=raw.decode('utf8',errors='strict')
        assert '\ufffd' not in text and '\u00c3\u00a7' not in text and '\u00e2\u20ac' not in text,p
        if p.name!='SF_O12_8F2_AUTHORIZATION.md':assert not raw.startswith(b'\xef\xbb\xbf'),p
        hashes[p.relative_to(ROOT).as_posix()]=sha(raw)
    return dict(frozen_files=len(frozen),frozen_sha256=sha(json.dumps(frozen,sort_keys=True).encode()),append_only=appends,source_sha256_lf=hashes,authorization_byte_exact=True,utf8_strict=True)

def main():
    marker=ROOT/'artifacts/SF_O12_8F2_CONSOLIDATION_STARTED.json'
    if marker.exists():raise RuntimeError('single final consolidation already started')
    audited=integrity();baseline=json.loads((ROOT/'docs/SF_O12_8F1_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1910
    suite=unittest.TestSuite();ids=[];counts={}
    def visit(tests):
        if isinstance(tests,unittest.TestSuite):
            for test in tests:visit(test)
        else:ids.append(tests.id())
    for pattern in list(baseline['suites'])+['test_archived_checkpoint.py']:
        tests=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern);visit(tests)
        counts[pattern]=tests.countTestCases();suite.addTests(tests)
    assert len(ids)==len(set(ids))==1927 and set(baseline['test_ids']).issubset(ids)
    assert history_integrity()==201 and lib.registry()['counts']==dict(public=53,private=30)
    growth=json.loads((ROOT/'docs/SF_O12_8F2_GROWTH.json').read_text(encoding='utf8'))
    assert growth['admitted']==66 and growth['first_stop']['operation']==67 and growth['first_stop']['head_preserved']
    assert not growth['audit']['verified'] and growth['audit']['pending']==12 and growth['audit']['stop']['cursor_preserved']
    directory=ROOT/growth['archive_directory']
    for path,value in growth['files'].items():
        raw=(directory/path).read_bytes();assert len(raw)==value['bytes'] and hashlib.sha256(raw).hexdigest()==value['sha256']
    marker.write_text(json.dumps(dict(base=BASE,tests=len(ids),integrity=audited),indent=2)+'\n',encoding='utf8')
    start=time.perf_counter();log=ROOT/'artifacts/SF_O12_8F2_FINAL_TESTS.log'
    with log.open('w',encoding='utf8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=1).run(suite)
    assert integrity()==audited and history_integrity()==201
    module=sys.modules['test_archived_checkpoint'];cases=module.EVIDENCE;faults=module.FAULTS
    assert len(cases)==10
    failed={test.id() for test,_ in result.failures+result.errors};newids=[x for x in ids if x.startswith('test_archived_checkpoint.')]
    dump('EQUIVALENCE',dict(cases=cases,comparison='complete results excluding cost, states, pools; progressive replay versus approved monolithic replay',scope='ten bounded scenarios'))
    dump('CONTINUITY',dict(cases=[dict(name=r['name'],checkpoints=[x['checkpoint'] for x in r['operations']],cumulative=[x['work'] for x in r['operations']],no_duplicate_effect=r['no_duplicate_effect']) for r in cases],resume_before_every_operation=True,all_ledgers_shared=True))
    atom=[x for x in newids if any(k in x for k in ('atomic','publication','capacity','duplicate_extension'))]
    dump('ATOMICITY',dict(tests=atom,cases=faults,all_passed=not any(x in failed for x in atom),all_prior_heads_preserved=all(x['head_preserved'] and x['prior']==x['after'] for x in faults),durable=False))
    negatives=[x for x in newids if '.PhysicalFailures.' in x or '.ProgressiveAudit.' in x]
    dump('INTEGRITY',dict(tests=negatives,all_passed=not any(x in failed for x in negatives),anchored_files=len(growth['files']),external_trust_required=True,coordinated_tamper_protection=False))
    dump('AUDIT',dict(cases=[dict(name=r['name'],verified=r['progressive_verified'],full_reference=r['full_reference_verified'],advances=r['audit_advances'],work=r['audit_work']) for r in cases],growth=growth['audit'],restored_session=False))
    dump('MEASUREMENTS',dict(growth='SF_O12_8F2_GROWTH.json',record_pressure='SF_O12_8F2_RECORD_PRESSURE.json',mandatory=[dict(name=r['name'],physical_bytes=r['physical_bytes'],resident_python_bytes=r['resident_python_bytes'],audit_work=r['audit_work']) for r in cases],residency_reduction_vs_F1=1-growth['resident_python_bytes']/911509,total_complexity_O_delta=False,controlled_speed_benchmark=False))
    report=dict(version='sf-archived-checkpoint-validation-1',base=BASE,date='2026-12-08',timezone='America/Sao_Paulo',passed=result.wasSuccessful() and not result.skipped,
        distinct_tests=len(ids),previous_tests=1910,new_tests=17,previous_ids_preserved=True,test_ids=sorted(ids),suites=counts,
        failures=[x.id() for x,_ in result.failures],errors=[x.id() for x,_ in result.errors],skips=[x.id() for x,_ in result.skipped],consolidated_runs=1,
        elapsed_seconds=time.perf_counter()-start,historical_before_after=[201,201],registry_counts=lib.registry()['counts'],integrity=audited,
        log_sha256=sha(log.read_bytes()),first_boundary=growth['first_stop'],growth_audit_completed=False,human_evaluation_required=True,F2_partial=True,F3_G_H_O12_9_started=False,
        restrictions=dict(subagents=0,historical_runtime_changes=False,historical_test_changes=False,quotas_enlarged=False,CAS_changes=False,native_compilations=0,native_backtests=0,MT5_started=False,Rico_started=False,merge=False))
    dump('VALIDATION',report)
    for p in (ROOT/'docs').glob('SF_O12_8F2_*.json'):json.loads(p.read_bytes().decode('utf8',errors='strict'))
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','failures','errors','skips','elapsed_seconds')}))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
