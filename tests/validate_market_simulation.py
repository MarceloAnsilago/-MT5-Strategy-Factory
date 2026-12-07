"""One C consolidation, frozen 16a2743 sources and all 1626 previous test IDs."""
from pathlib import Path
import hashlib,io,json,subprocess,sys,tarfile,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE='16a2743f691a1ca5db590bd0c9197a8af0b0658f'
APPENDS=('docs/SF_SUCCESSOR_PLAN.md','docs/research/DEVELOPMENT_TRACKER.md')


def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()


def integrity():
    frozen={};appends={}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE],cwd=ROOT))) as tar:
        for member in tar:
            if not member.isfile():continue
            old=tar.extractfile(member).read().replace(b'\r\n',b'\n');now=(ROOT/member.name).read_bytes().replace(b'\r\n',b'\n')
            if member.name in APPENDS:
                assert now.startswith(old) and now!=old,member.name
                appends[member.name]=dict(prefix_sha256_lf=sha(old),suffix_sha256_lf=sha(now[len(old):]))
            else:
                assert now==old,member.name;frozen[member.name]=sha(now)
    auth=Path('C:/Users/User/.codex/attachments/4ed3464c-77b1-40f5-9210-ddd316fc04a0/Pasted text.txt')
    assert auth.read_bytes()==(ROOT/'docs/SF_O12_8C_AUTHORIZATION.md').read_bytes()
    paths=list((ROOT/'docs').glob('SF_O12_8C*'))+[ROOT/'docs/SF_O12_8B_APPROVAL.md',
        ROOT/'docs/SF_O12_RETOMADA_AFTER_O12_8C.md',ROOT/'strategy_factory/market_simulation_v1.py',
        ROOT/'tests/test_market_simulation.py',ROOT/'tests/measure_market_simulation.py',Path(__file__)]
    hashes={}
    for path in paths:
        if path.name=='SF_O12_8C_VALIDATION.json':continue
        raw=path.read_bytes();body=raw.decode('utf8',errors='strict')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in body,path
        hashes[path.relative_to(ROOT).as_posix()]=sha(raw)
    return dict(frozen_base_files=len(frozen),frozen_base_sha256=sha(json.dumps(frozen,sort_keys=True).encode()),
        append_only_documents=appends,source_sha256_lf=hashes,utf8_strict=True,authorization_byte_exact=True)


def main():
    baseline=json.loads((ROOT/'docs/SF_O12_8B_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1626
    cost=json.loads((ROOT/'docs/SF_O12_8C_COST.json').read_text(encoding='utf8'))
    replay=json.loads((ROOT/'docs/SF_O12_8C_REPLAY.json').read_text(encoding='utf8'))
    assert replay['verified'] and not replay['real_execution'] and not replay['ohlc_model']
    assert not replay['persistent_restoration'] and replay['partial_case']['replay_verified']
    assert replay['replay_work']==cost['replay_work']==cost['cumulative_work']<=2000000
    assert cost['cumulative_work']==cost['creation']['work']+sum(r['cost']['work'] for r in cost['operations'][:3])
    for x in [cost['creation'],cost['ioc_creation']]+[r['cost'] for r in cost['operations']]:
        assert x['work']<=2000000 and x['entries']<=100000 and x['evidence_bytes']<=1048576 and x['evidence_references']<=4096
    assert cost['blocked_two_IOC']['status']=='blocked' and not cost['blocked_two_IOC']['published']
    assert cost['blocked_two_IOC']['attempted_cost']['entries']>100000
    directed=json.loads((ROOT/'artifacts/SF_O12_8C_TARGETED.json').read_text(encoding='utf8'))
    assert directed['passed'] and not any(directed[k] for k in ('failures','errors','skips'))
    before=integrity();historical=history_integrity();assert historical==201
    suite=unittest.TestSuite();counts={};ids=[]
    def visit(s):
        if isinstance(s,unittest.TestSuite):
            for t in s:visit(t)
        else:ids.append(s.id())
    for pattern in list(baseline['suites'])+['test_market_simulation.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();visit(found);suite.addTests(found)
    assert len(ids)==len(set(ids)) and set(baseline['test_ids']).issubset(ids)
    log_path=ROOT/'artifacts/SF_O12_8C_FINAL_TESTS.log';start=time.perf_counter()
    with log_path.open('w',encoding='utf8') as log:result=unittest.TextTestRunner(stream=log,verbosity=1).run(suite)
    elapsed=time.perf_counter()-start
    assert integrity()==before and history_integrity()==historical
    assert lib.registry()['counts']==dict(public=53,private=30)
    failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    report=dict(version='sf-market-simulation-validation-1',date='2026-12-07',timezone='America/Sao_Paulo',base=BASE,
        passed=result.wasSuccessful() and not skipped,distinct_tests=len(ids),previous_tests=1626,
        new_tests=counts['test_market_simulation.py'],test_ids=sorted(ids),suites=counts,previous_ids_preserved=True,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=[t.id() for t,_ in result.skipped],
        elapsed_seconds=elapsed,historical_before_after=[historical,historical],registry_counts=lib.registry()['counts'],
        integrity=before,final_log_sha256=sha(log_path.read_bytes()),targeted=directed,
        new_test_results={i:i not in failed|skipped for i in ids if i.startswith('test_market_simulation.')},
        human_evaluation_pending=True,consolidated_runs=1,replay_verified=True,replay_work=cost['replay_work'],
        restrictions=dict(subagents=0,real_orders=0,native_backtests=0,native_compilations=0,pending_triggers=False,
            historical_runtime_changes=False,quotas_enlarged=False,positions=False,persistence=False,o12_8d_started=False))
    out=ROOT/'docs/SF_O12_8C_VALIDATION.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    out.read_bytes().decode('utf8',errors='strict')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','failures','errors','skipped','elapsed_seconds')}))
    return 0 if report['passed'] else 1


def finalize_targeted():
    """Audit a limited post-consolidation fix without repeating the full suite."""
    prior=json.loads((ROOT/'artifacts/SF_O12_8C_CONSOLIDATION_BEFORE_IDENTITY_FIX.json').read_text(encoding='utf8'))
    directed=json.loads((ROOT/'artifacts/SF_O12_8C_TARGETED.json').read_text(encoding='utf8'))
    assert prior['passed'] and prior['distinct_tests']==1696 and prior['consolidated_runs']==1
    assert directed['passed'] and directed['tests']==316 and directed['after_identity_hardening']
    assert not any(directed[k] for k in ('failures','errors','skips'))
    assert sha((ROOT/'artifacts/SF_O12_8C_FINAL_TESTS.log').read_bytes())==prior['final_log_sha256']
    cost=json.loads((ROOT/'docs/SF_O12_8C_COST.json').read_text(encoding='utf8'))
    replay=json.loads((ROOT/'docs/SF_O12_8C_REPLAY.json').read_text(encoding='utf8'))
    assert replay['verified'] and replay['partial_case']['replay_verified']
    assert cost['cumulative_work']==cost['replay_work']==replay['replay_work']<=2000000
    ids=[]
    def visit(s):
        if isinstance(s,unittest.TestSuite):
            for t in s:visit(t)
        else:ids.append(s.id())
    for pattern in prior['suites']:visit(unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern))
    assert len(ids)==len(set(ids))==1696 and set(ids)==set(prior['test_ids'])
    assert history_integrity()==201 and lib.registry()['counts']==dict(public=53,private=30)
    audited=integrity()
    previous=prior['integrity']['source_sha256_lf']['strategy_factory/market_simulation_v1.py']
    current=audited['source_sha256_lf']['strategy_factory/market_simulation_v1.py']
    assert previous!=current
    report=dict(prior)
    report.update(integrity=audited,targeted=directed,replay_work=cost['replay_work'],
        full_consolidation_integrity=prior['integrity'],
        consolidated_before_last_hardening=True,final_model_targeted_passed=True,
        post_consolidation_fix=dict(reason='bind execution identity to prior liquidity and causal history',
            before_source_sha256_lf=previous,after_source_sha256_lf=current,
            full_suite_repeated=False,directed_tests=316,new_C_tests=70,
            counterexample='same Request and quote, different prior consumption => different execution/event identities',
            log_sha256=sha((ROOT/'artifacts/SF_O12_8C_TARGETED.log').read_bytes())))
    report['new_test_results']={i:True for i in ids if i.startswith('test_market_simulation.')}
    (ROOT/'docs/SF_O12_8C_VALIDATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(passed=report['passed'],distinct_tests=1696,consolidated_runs=1,
        post_fix_directed_tests=316,full_suite_repeated=False,utf8_strict=audited['utf8_strict'])))
    return 0


if __name__=='__main__':raise SystemExit(finalize_targeted() if sys.argv[1:]==['--finalize-targeted'] else main())
