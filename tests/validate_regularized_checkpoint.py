"""F.2.1 frozen-baseline review and exactly one final consolidation."""
from pathlib import Path
import hashlib,io,json,subprocess,sys,tarfile,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE=subprocess.check_output(['git','rev-parse','37b1e3a'],cwd=ROOT,text=True).strip()

def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()
def dump(name,value):(ROOT/f'docs/SF_O12_8F21_{name}.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def integrity():
    frozen={};appends={}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE],cwd=ROOT,stderr=subprocess.PIPE))) as archive:
        for member in archive:
            if not member.isfile():continue
            old=archive.extractfile(member).read().replace(b'\r\n',b'\n');new=(ROOT/member.name).read_bytes().replace(b'\r\n',b'\n')
            if member.name in ('docs/SF_SUCCESSOR_PLAN.md','docs/research/DEVELOPMENT_TRACKER.md'):
                assert new.startswith(old) and new!=old,member.name;appends[member.name]=sha(new[len(old):])
            else:assert old==new,member.name;frozen[member.name]=sha(new)
    auth=Path(r'C:\Users\User\.codex\attachments\265832e7-d444-430c-9fa3-7520cf9e5f28\Pasted text.txt').read_bytes()
    assert (ROOT/'docs/SF_O12_8F21_AUTHORIZATION.md').read_bytes()==auth
    paths=list((ROOT/'docs').glob('SF_O12_8F21_*.md'))+[ROOT/'docs/SF_O12_8F2_PARTIAL_APPROVAL.md',ROOT/'docs/SF_O12_8F21_GROWTH.json',ROOT/'docs/SF_O12_8F21_CONSULTED.json',ROOT/'strategy_factory/regularized_checkpoint_v1.py',ROOT/'strategy_factory/regularized_resources_v1.py']
    paths += [ROOT/'tests'/n for n in ('test_regularized_checkpoint.py','measure_regularized_checkpoint.py','validate_regularized_checkpoint.py')]
    hashes={}
    for p in paths:
        raw=p.read_bytes();text=raw.decode('utf8',errors='strict')
        assert '\ufffd' not in text and '\u00c3\u00a7' not in text and '\u00e2\u20ac' not in text,p
        if p.name!='SF_O12_8F21_AUTHORIZATION.md':assert not raw.startswith(b'\xef\xbb\xbf'),p
        hashes[p.relative_to(ROOT).as_posix()]=sha(raw)
    return dict(frozen_files=len(frozen),frozen_sha256=sha(json.dumps(frozen,sort_keys=True).encode()),append_only=appends,source_sha256_lf=hashes,authorization_byte_exact=True,utf8_strict=True)

def main():
    marker=ROOT/'artifacts/SF_O12_8F21_CONSOLIDATION_STARTED.json'
    if marker.exists():raise RuntimeError('single final consolidation already started')
    audited=integrity();baseline=json.loads((ROOT/'docs/SF_O12_8F2_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1927
    suite=unittest.TestSuite();ids=[];counts={}
    def visit(tests):
        if isinstance(tests,unittest.TestSuite):
            for test in tests:visit(test)
        else:ids.append(tests.id())
    for pattern in list(baseline['suites'])+['test_regularized_checkpoint.py']:
        tests=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern);visit(tests)
        counts[pattern]=tests.countTestCases();suite.addTests(tests)
    assert len(ids)==len(set(ids))==1955 and set(baseline['test_ids']).issubset(ids)
    assert history_integrity()==201 and lib.registry()['counts']==dict(public=53,private=30)
    growth=json.loads((ROOT/'docs/SF_O12_8F21_GROWTH.json').read_text(encoding='utf8'))
    assert growth['admitted']==74 and growth['first_stop']['operation']==75 and growth['first_stop']['head_preserved']
    assert growth['audit']['target_ordinal']==66 and growth['audit']['verified'] and growth['audit']['pending']==0 and growth['audit']['operational_work_unchanged']
    assert growth['operational_work']==64000040 and growth['audit_work']<520000000 and growth['combined_work']==growth['operational_work']+growth['audit_work']
    directory=ROOT/growth['archive_directory']
    for path,item in growth['files'].items():
        raw=(directory/path).read_bytes();assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
    marker.write_text(json.dumps(dict(base=BASE,tests=len(ids),integrity=audited),indent=2)+'\n',encoding='utf8')
    start=time.perf_counter();log=ROOT/'artifacts/SF_O12_8F21_FINAL_TESTS.log'
    with log.open('w',encoding='utf8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=1).run(suite)
    assert integrity()==audited and history_integrity()==201
    module=sys.modules['test_regularized_checkpoint'];cases=module.EVIDENCE;faults=module.FAULTS;assert len(cases)==10
    failed={test.id() for test,_ in result.failures+result.errors};newids=[x for x in ids if x.startswith('test_regularized_checkpoint.')]
    dump('EQUIVALENCE',dict(cases=cases,comparison='complete results excluding cost, exact states and pools; progressive versus approved full replay',scope='ten bounded scenarios'))
    negatives=[x for x in newids if '.PhysicalFailures.' in x or '.ProgressiveAudit.' in x or '.ResourceAndIndex.' in x]
    dump('INTEGRITY',dict(tests=negatives,all_passed=not any(x in failed for x in negatives),anchored_files=len(growth['files']),external_anchor_required=True))
    atom=[x for x in newids if any(k in x for k in ('atomic','publication','capacity','credit_gate','preflight','duplicate_extension'))]
    dump('ATOMICITY',dict(tests=atom,cases=faults,all_passed=not any(x in failed for x in atom),all_prior_heads_preserved=all(x['head_preserved'] and x['prior']==x['after'] for x in faults),durable=False))
    ro=[x for x in newids if '.SuccessorReadOnly.' in x or 'public_ledger' in x or 'helpers_cannot_transfer' in x]
    dump('READ_ONLY',dict(tests=ro,all_passed=not any(x in failed for x in ro),assertions=['byte-exact filesystem snapshots','no mkdir/open/rename/fsync in mutators','head/index/attempts/orphans unchanged','direct helpers and reinitialization rejected','read queries charged without publication'],historical_F2_unchanged=True))
    budget=[x for x in newids if '.ResourceAndIndex.' in x]
    dump('BUDGETS',dict(tests=budget,all_passed=not any(x in failed for x in budget),resources=growth['resources'],operational_work=growth['operational_work'],audit_work=growth['audit_work'],combined_work=growth['combined_work'],no_transfer=True,no_resets=True,first_excess_recorded=40))
    dump('AUDITABILITY',dict(growth=growth['audit'],checkpoint_66=growth['reference_66'],cases=[dict(name=r['name'],verified=r['progressive_verified'],full_reference=r['full_reference_verified'],work=r['audit_work']) for r in cases],universal_guarantee=False,scope='funding at admission; one successful bounded replay; no irrevocable reservation',largest_prefix_74_audited=False))
    dump('INDEX_RESERVATIONS',dict(tests=[x for x in newids if 'immutable_sharing' in x or 'logical_floor' in x],historical_67=dict(engine=188,index=700,nodes_certificates=138,total=1026),successor_67=next(x['cost'] for x in growth['points'] if x['operation']==67),representation='shared immutable chunks, delta-only candidate, streamed canonical root',historical_runtime_modified=False))
    dump('MEASUREMENTS',dict(growth='SF_O12_8F21_GROWTH.json',archive_bytes=growth['archive_bytes'],resident_python_bytes=growth['resident_python_bytes'],controlled_speed_benchmark=False,total_complexity_O_delta=False))
    report=dict(version='sf-regularized-checkpoint-validation-1',base=BASE,date='2026-12-08',timezone='America/Sao_Paulo',passed=result.wasSuccessful() and not result.skipped,
        distinct_tests=len(ids),previous_tests=1927,new_tests=28,previous_ids_preserved=True,test_ids=sorted(ids),suites=counts,
        failures=[x.id() for x,_ in result.failures],errors=[x.id() for x,_ in result.errors],skips=[x.id() for x,_ in result.skipped],consolidated_runs=1,
        elapsed_seconds=time.perf_counter()-start,historical_before_after=[201,201],registry_counts=lib.registry()['counts'],integrity=audited,
        log_sha256=sha(log.read_bytes()),first_boundary=growth['first_stop'],reference_66_fully_audited=True,human_evaluation_required=True,F3_G_H_O12_9_started=False,
        restrictions=dict(subagents=0,historical_runtime_changes=False,historical_test_changes=False,CAS_changes=False,native_compilations=0,native_backtests=0,MT5_started=False,Rico_started=False,merge=False,
            successor_resource_change_explicit=True,operational_work_cap_unchanged=True))
    dump('VALIDATION',report)
    for p in (ROOT/'docs').glob('SF_O12_8F21_*.json'):json.loads(p.read_bytes().decode('utf8',errors='strict'))
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','failures','errors','skips','elapsed_seconds')}))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
