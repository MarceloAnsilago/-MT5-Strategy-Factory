"""One final D regression, frozen C base, retained IDs and real recovery evidence."""
from pathlib import Path
import hashlib,io,json,subprocess,sys,tarfile,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE='8780b98e7b4f82607449e25aaa0ddf2662a3c342'
GENERATED={'SF_O12_7D_VALIDATION.json','SF_O12_7D_RECOVERY.json'}


def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()


def audit():
    names=subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],cwd=ROOT,text=True).splitlines()
    archive=subprocess.check_output(['git','archive',BASE],cwd=ROOT);seen=set()
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar:
            if not member.isfile():continue
            old=tar.extractfile(member).read();current=(ROOT/member.name).read_bytes()
            assert current.replace(b'\r\n',b'\n')==old.replace(b'\r\n',b'\n'),member.name
            seen.add(member.name)
    assert seen==set(names) and len(names)==638
    auth=Path('C:/Users/User/.codex/attachments/df24e922-5cf0-4eb7-8079-53dfbc3d7e8d/Pasted text.txt')
    assert auth.read_bytes()==(ROOT/'docs/SF_O12_7D_AUTHORIZATION.md').read_bytes()
    old=json.loads((ROOT/'docs/SF_O12_7A_BASELINE_DIAGNOSTIC.json').read_text(encoding='utf8'))
    for name,expected in old['logs'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected
    files=list((ROOT/'docs').glob('SF_O12_7D*'))+[ROOT/'docs/SF_O12_7C_APPROVAL.md',
        ROOT/'docs/SF_O12_8_PREPARATION_FROM_7D.md',ROOT/'strategy_factory/operational_persistence_v1.py']
    files+=list((ROOT/'tests').glob('*operational_persistence*.py'))
    hashes={}
    for path in files:
        if path.name in GENERATED:continue
        raw=path.read_bytes();text=raw.decode('utf8',errors='strict')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in text,path
        hashes[path.relative_to(ROOT).as_posix()]=sha(raw)
    return dict(frozen_base_files=len(names),source_sha256_lf=hashes,utf8_strict=True,
                authorization_byte_exact=True,original_failure_logs_preserved=True)


def check_cost():
    cost=json.loads((ROOT/'docs/SF_O12_7D_COST.json').read_text(encoding='utf8'))
    prior=cost['prior_C'];assert not prior['measurement_repeated']
    assert prior['sha256_lf']==sha((ROOT/prior['path']).read_bytes())
    rows=[cost['creation'],cost['open_and_structural_integrity'],cost['restoration_including_full_replay'],cost['retry']]
    rows += [r['cost'] for r in cost['publication']]
    for c in rows:
        assert c['work']<=2000000 and c['modeled_peak_entries']<=100000 and c['canonical_peak_bytes']<=1048576
        assert c['storage_bytes']<=1048576 and c['reference_peak']<=4096
        assert sum(c['phase_work'].values())==c['work']
    assert cost['publication_work_sum']==sum(r['cost']['work'] for r in cost['publication'])
    assert len(cost['publication'])==4 and cost['restoration_including_full_replay']['phase_work']['semantic_replay']>0
    replay=json.loads((ROOT/'docs/SF_O12_7D_REPLAY.json').read_text(encoding='utf8'))
    assert replay['verified'] and replay['full_source_backed_semantic_replay'] and replay['no_additional_transition']
    assert replay['phases']==['signal','signal','invalid','waiting']
    assert replay['transition_identities']==[r['transition'] for r in cost['publication']]
    assert replay['final_head']==cost['publication'][-1]['head'] and replay['consumptions']==2 and replay['records']==28
    return replay


def main():
    integrity=audit();replay=check_cost()
    baseline=json.loads((ROOT/'docs/SF_O12_7C_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1462
    directed=json.loads((ROOT/'artifacts/SF_O12_7D_TARGETED.json').read_text(encoding='utf8'))
    assert directed['passed'] and directed['tests']==162
    suite=unittest.TestSuite();counts={};ids=[]
    def collect(s):
        if isinstance(s,unittest.TestSuite):
            for child in s:collect(child)
        else:ids.append(s.id())
    for pattern in list(baseline['suites'])+['test_operational_persistence.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();collect(found);suite.addTests(found)
    assert len(ids)==len(set(ids)) and set(baseline['test_ids']).issubset(ids)
    assert len(ids)-len(baseline['test_ids'])==40
    before=history_integrity();started=time.perf_counter();log_path=ROOT/'artifacts/SF_O12_7D_FINAL_TESTS.log'
    with log_path.open('w',encoding='utf8') as log:result=unittest.TextTestRunner(stream=log,verbosity=1).run(suite)
    elapsed=time.perf_counter()-started;assert audit()==integrity
    after=history_integrity();assert before==after==201
    assert lib.registry()['counts']==dict(public=53,private=30)
    from test_operational_persistence import RECOVERY_RESULTS
    expected={'before_begin','prepared','written','before_commit','after_commit','opening','restoring','integrated_after_commit'}
    assert {r['point'] for r in RECOVERY_RESULTS}==expected
    assert all(r['exit_code']==86 for r in RECOVERY_RESULTS)
    recovery=dict(version='sf-operational-persistence-recovery-1',real_local_subprocesses=True,
                  process_interruptions=sorted(RECOVERY_RESULTS,key=lambda r:r['point']),
                  concurrent_incompatible_writer_test='test_X_concurrent_writer',
                  power_failure_simulated=False,financial_exactly_once=False)
    recovery_path=ROOT/'docs/SF_O12_7D_RECOVERY.json';recovery_path.write_text(json.dumps(recovery,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    passed=result.wasSuccessful() and not result.skipped
    failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    matrix={i:dict(passed=i not in failed|skipped) for i in sorted(ids) if i.startswith('test_operational_persistence.')}
    report_path=ROOT/'docs/SF_O12_7D_REPORT.md';text=report_path.read_text(encoding='utf8')
    assert '<!-- VALIDATION -->' in text
    summary=f"{len(ids)-len(failed)-len(skipped)}/{len(ids)} aprovados; falhas/erros {len(failed)}, skips {len(skipped)}; sucesso {passed}."
    report_path.write_text(text.replace('<!-- VALIDATION -->',summary),encoding='utf8')
    report=dict(version='sf-operational-persistence-validation-1',date='2026-12-06',base=BASE,passed=passed,
        distinct_tests=len(ids),previous_tests=1462,new_tests=40,test_ids=sorted(ids),suites=counts,
        previous_ids_preserved=True,failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],
        skipped=[t.id() for t,_ in result.skipped],elapsed_seconds=elapsed,historical_before_after=[before,after],
        registry_counts=lib.registry()['counts'],integrity=audit(),acceptance_matrix=matrix,
        replay_verified=replay['verified'],replay_head=replay['final_head'],targeted=directed,
        recovery_sha256_lf=sha(recovery_path.read_bytes()),
        final_log_sha256=hashlib.sha256(log_path.read_bytes()).hexdigest(),human_evaluation_pending=True,
        restrictions=dict(prior_files_modified=False,quotas_enlarged=False,cas_modified=False,subagents=0,
            backtests=0,native_compilations=0,merge=False,orders=False,positions=False,o12_8_started=False,
            formal_o12_7_closure_declared=False,scale_benchmarks_repeated=False))
    out=ROOT/'docs/SF_O12_7D_VALIDATION.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for path in (out,recovery_path):
        raw=path.read_bytes();assert '\ufffd' not in raw.decode('utf8',errors='strict') and not raw.startswith(b'\xef\xbb\xbf')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','failures','errors','skipped','historical_before_after','registry_counts')}))
    return 0 if passed else 1


if __name__=='__main__':raise SystemExit(main())
