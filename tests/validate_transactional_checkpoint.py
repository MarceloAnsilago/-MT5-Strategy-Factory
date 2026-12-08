"""Exactly one final F.3 consolidation, preserving all 1955 inherited IDs."""
from pathlib import Path
import hashlib,io,json,subprocess,sys,tarfile,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
BASE='183d5c068ff377dae1c654bad5d4387acf1f7d7d'
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib

def sha(raw):return hashlib.sha256(raw).hexdigest()
def dump(name,value):(ROOT/f'docs/SF_O12_8F3_{name}.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def integrity():
    frozen={};appends={}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE],cwd=ROOT,stderr=subprocess.PIPE))) as archive:
        for member in archive:
            if not member.isfile():continue
            old=archive.extractfile(member).read().replace(b'\r\n',b'\n');new=(ROOT/member.name).read_bytes().replace(b'\r\n',b'\n')
            if member.name in ('docs/SF_SUCCESSOR_PLAN.md','docs/research/DEVELOPMENT_TRACKER.md'):
                assert new.startswith(old) and new!=old,member.name;appends[member.name]=sha(new[len(old):])
            else:assert old==new,member.name;frozen[member.name]=sha(new)
    auth=Path(r'C:\Users\User\.codex\attachments\3fde1d3e-936c-4eb4-8800-809109552b9f\Pasted text.txt').read_bytes()
    assert (ROOT/'docs/SF_O12_8F3_AUTHORIZATION.md').read_bytes()==auth
    paths=list((ROOT/'docs').glob('SF_O12_8F3_*.md'))+[ROOT/'docs/SF_O12_8F21_APPROVAL.md',ROOT/'strategy_factory/transactional_checkpoint_v1.py']
    paths += [ROOT/'tests'/name for name in ('test_transactional_checkpoint.py','transactional_worker.py','measure_transactional_checkpoint.py','validate_transactional_checkpoint.py')]
    hashes={}
    for p in paths:
        raw=p.read_bytes();s=raw.decode('utf8',errors='strict')
        assert '\ufffd' not in s and '\u00c3\u00a7' not in s and '\u00e2\u20ac' not in s,p
        assert not raw.startswith(b'\xef\xbb\xbf'),p
        hashes[p.relative_to(ROOT).as_posix()]=sha(raw.replace(b'\r\n',b'\n'))
    return dict(base=BASE,frozen_files=len(frozen),frozen_sha256=sha(json.dumps(frozen,sort_keys=True).encode()),append_only=appends,
                sources_sha256_lf=hashes,authorization_byte_exact=True,utf8_strict=True)

def main():
    marker=ROOT/'artifacts/SF_O12_8F3_CONSOLIDATION_STARTED.json'
    if marker.exists():raise RuntimeError('single final consolidation already started')
    checked=integrity()
    baseline=json.loads((ROOT/'docs/SF_O12_8F21_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1955
    suite=unittest.TestSuite();ids=[];counts={}
    def visit(tests):
        if isinstance(tests,unittest.TestSuite):
            for test in tests:visit(test)
        else:ids.append(tests.id())
    for pattern in list(baseline['suites'])+['test_transactional_checkpoint.py']:
        tests=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern);visit(tests)
        counts[pattern]=tests.countTestCases();suite.addTests(tests)
    assert len(ids)==len(set(ids)) and set(baseline['test_ids']).issubset(ids)
    assert counts['test_transactional_checkpoint.py']==22
    assert history_integrity()==201 and lib.registry()['counts']==dict(public=53,private=30)
    measured=json.loads((ROOT/'docs/SF_O12_8F3_MEASUREMENTS.json').read_text(encoding='utf8'))
    for name,item in measured['files'].items():
        raw=(ROOT/measured['directory']/name).read_bytes();assert len(raw)==item['bytes'] and sha(raw)==item['sha256']
    marker.write_text(json.dumps(dict(base=BASE,tests=len(ids),integrity=checked),indent=2)+'\n',encoding='utf8')
    started=time.perf_counter();log=ROOT/'artifacts/SF_O12_8F3_FINAL_TESTS.log'
    class Progress(unittest.TextTestResult):
        last=0
        def startTest(self,test):
            super().startTest(test)
            if time.perf_counter()-self.last>25:
                print(test.id(),flush=True);self.last=time.perf_counter()
    with log.open('w',encoding='utf8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=1,resultclass=Progress).run(suite)
    assert integrity()==checked and history_integrity()==201
    module=sys.modules['test_transactional_checkpoint'];cases=module.EQUIVALENCE;crashes=module.CRASHES;concurrency=module.CONCURRENCY
    failed={test.id() for test,_ in result.failures+result.errors}
    newids=[name for name in ids if name.startswith('test_transactional_checkpoint.')]
    dump('EQUIVALENCE',dict(cases=cases,complete_results_except_cost=True,independent_full_replay=True,cursor_restart=True,
                            cases_expected=10,cases_completed=len(cases),all_passed=len(cases)==10 and not any(name in failed for name in newids if '.Equivalence.' in name)))
    dump('CRASHES',dict(cases=crashes,recovery_interruption_test='test_transactional_checkpoint.Durable.test_interruption_during_recovery',
                       repeated_recovery_test='test_transactional_checkpoint.Durable.test_repeated_recovery_interruptions_remain_charged',
                       process_interruption=True,power_loss_tested=False))
    dump('CONCURRENCY',dict(cases=concurrency,tests=[name for name in newids if any(key in name for key in ('two_process','stale_session','foreign_experiment','namespace'))],
                            writer_lock='Windows msvcrt plus SQLite BEGIN IMMEDIATE; reservation gap covered'))
    dump('INTEGRITY',dict(integrity=checked,tests=newids,failed_new=[name for name in newids if name in failed],
                         historical_ids_preserved=True,historical_runtime_and_test_changes=False,anchor_authentication_external=False))
    report=dict(version='sf-transactional-checkpoint-validation-1',base=BASE,date='2026-12-08',timezone='America/Sao_Paulo',
        passed=result.wasSuccessful() and not result.skipped and len(cases)==10 and len(crashes)==8 and len(concurrency)==1,
        distinct_tests=len(ids),previous_tests=1955,new_tests=counts['test_transactional_checkpoint.py'],previous_ids_preserved=True,
        test_ids=sorted(ids),suites=counts,failures=[test.id() for test,_ in result.failures],errors=[test.id() for test,_ in result.errors],
        skips=[test.id() for test,_ in result.skipped],consolidated_runs=1,elapsed_seconds=time.perf_counter()-started,
        historical_before_after=[201,201],registry_counts=lib.registry()['counts'],integrity=checked,log_sha256=sha(log.read_bytes()),
        physical_reference_verified=True,equivalence_cases=len(cases),process_crash_cases=len(crashes),concurrency_cases=len(concurrency),
        historical_prefix_74_audited=False,human_evaluation_required=True,G_H_O12_9_started=False,
        restrictions=dict(subagents=0,CAS_changes=False,historical_runtime_changes=False,historical_test_changes=False,quotas_increased=False,
                          native_compilations=0,native_backtests=0,MT5_started=False,Rico_started=False,merge=False))
    dump('VALIDATION',report)
    for p in (ROOT/'docs').glob('SF_O12_8F3_*.json'):json.loads(p.read_bytes().decode('utf8',errors='strict'))
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','new_tests','failures','errors','skips','elapsed_seconds')}),flush=True)
    return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
