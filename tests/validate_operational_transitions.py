"""One C consolidated regression, immutable 43b1b34 base and causal replay evidence."""
from pathlib import Path
import hashlib,json,subprocess,sys,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib,event_consumption_v1 as events
BASE='43b1b3458d09ba62b4e87e2ddaeb7a3dde48bea7'


def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()


def audit():
    paths=subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines()
    for path in paths:
        old=subprocess.check_output(['git','show',BASE+':'+path]).replace(b'\r\n',b'\n')
        assert (ROOT/path).read_bytes().replace(b'\r\n',b'\n')==old,path
    auth=Path('C:/Users/User/.codex/attachments/4663d6c6-df77-4a23-bcca-b48f1ba05276/Pasted text.txt')
    assert auth.read_bytes()==(ROOT/'docs/SF_O12_7C_AUTHORIZATION.md').read_bytes()
    old=json.loads((ROOT/'docs/SF_O12_7A_BASELINE_DIAGNOSTIC.json').read_text(encoding='utf8'))
    for name,expected in old['logs'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected
    files=list((ROOT/'docs').glob('SF_O12_7C*'))+[ROOT/'docs/SF_O12_7B_APPROVAL.md',
        ROOT/'strategy_factory/operational_transitions_v1.py']+list((ROOT/'tests').glob('*operational_transitions.py'))
    hashes={}
    for path in files:
        if path.name=='SF_O12_7C_VALIDATION.json':continue
        raw=path.read_bytes();text=raw.decode('utf8',errors='strict')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in text,path
        hashes[str(path.relative_to(ROOT)).replace('\\','/')]=sha(raw)
    return dict(frozen_base_files=len(paths),source_sha256_lf=hashes,utf8_strict=True,
                authorization_byte_exact=True,original_failure_logs_preserved=True)


def main():
    integrity=audit();baseline=json.loads((ROOT/'docs/SF_O12_7B_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1414
    suite=unittest.TestSuite();counts={};ids=[]
    def collect(s):
        if isinstance(s,unittest.TestSuite):
            for child in s:collect(child)
        else:ids.append(s.id())
    for pattern in list(baseline['suites'])+['test_operational_transitions.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();collect(found);suite.addTests(found)
    assert len(ids)==len(set(ids)) and set(baseline['test_ids']).issubset(ids)
    before=history_integrity();started=time.perf_counter();log_path=ROOT/'artifacts/SF_O12_7C_FINAL_TESTS.log'
    with log_path.open('w',encoding='utf8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=1).run(suite)
    elapsed=time.perf_counter()-started;assert audit()==integrity
    after=history_integrity();assert before==after==201
    assert lib.registry()['counts']==dict(public=53,private=30)
    cost=json.loads((ROOT/'docs/SF_O12_7C_COST.json').read_text(encoding='utf8'))
    assert cost['prior_B']['work']==102656 and not cost['prior_B']['measurement_repeated']
    assert cost['prior_B']['sha256_lf']==sha((ROOT/cost['prior_B']['path']).read_bytes())
    assert cost['replay']['verified'] and cost['replay']['cumulative_work']<=2000000
    assert len(cost['sequence']['per_decision'])==4
    assert cost['sequence']['cumulative_decision_work']==sum(r['cost']['work'] for r in cost['sequence']['per_decision'])
    for row in [cost['single_capture'],cost['duplicate'],cost['simultaneous_priority']]+cost['sequence']['per_decision']:
        c=row['cost'];assert c['work']<=2000000 and c['entries']<=100000 and c['evidence_bytes']<=1048576 and c['evidence_references']<=4096
    replay=json.loads((ROOT/'docs/SF_O12_7C_REPLAY.json').read_text(encoding='utf8'))
    assert replay['verified'] and replay['diagnostic_only'] and not replay['persistent_restoration_contract']
    assert events.digest(replay['final_state'])==cost['sequence']['state_identity']
    assert [r['identity'] for r in replay['receipts']]==cost['sequence']['transition_identities']
    for row in replay['receipts']:assert events.digest(json.loads(row['material']))==row['identity']
    passed=result.wasSuccessful() and not result.skipped
    failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    matrix={i:dict(passed=i not in failed|skipped) for i in sorted(ids) if i.startswith('test_operational_transitions.')}
    report_path=ROOT/'docs/SF_O12_7C_REPORT.md';text=report_path.read_text(encoding='utf8')
    assert '<!-- VALIDATION -->' in text
    summary=f"{len(ids)-len(failed)-len(skipped)}/{len(ids)} aprovados; falhas/erros {len(failed)}, skips {len(skipped)}; sucesso {passed}."
    report_path.write_text(text.replace('<!-- VALIDATION -->',summary),encoding='utf8')
    report=dict(version='sf-operational-transitions-validation-1',date='2026-12-06',base=BASE,
        passed=passed,distinct_tests=len(ids),previous_tests=1414,new_tests=counts['test_operational_transitions.py'],
        test_ids=sorted(ids),suites=counts,failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],
        skipped=[t.id() for t,_ in result.skipped],elapsed_seconds=elapsed,historical_before_after=[before,after],
        registry_counts=lib.registry()['counts'],integrity=audit(),acceptance_matrix=matrix,
        replay_verified=replay['verified'],replay_state_identity=cost['sequence']['state_identity'],
        final_log_sha256=hashlib.sha256(log_path.read_bytes()).hexdigest(),human_evaluation_pending=True,
        restrictions=dict(prior_files_modified=False,quotas_enlarged=False,cas_modified=False,subagents=0,
            backtests=0,native_compilations=0,merge=False,persistent_restore=False,orders=False,positions=False,o12_7d_started=False))
    out=ROOT/'docs/SF_O12_7C_VALIDATION.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    raw=out.read_bytes();assert '\ufffd' not in raw.decode('utf8') and not raw.startswith(b'\xef\xbb\xbf')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','failures','errors','skipped','historical_before_after','registry_counts')}))
    return 0 if passed else 1


if __name__=='__main__':raise SystemExit(main())
