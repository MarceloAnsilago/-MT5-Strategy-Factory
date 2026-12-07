"""One B consolidated execution; preserve all 1556 approved IDs and frozen sources."""
from pathlib import Path
import hashlib, io, json, subprocess, sys, tarfile, time, unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE='37d4cc8cc95864284496a06af7c0ae53b89383f0'
APPEND_ONLY=('docs/SF_SUCCESSOR_PLAN.md','docs/research/DEVELOPMENT_TRACKER.md')


def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()


def integrity():
    frozen={};appends={}
    archive=subprocess.check_output(['git','archive',BASE],cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar:
            if not member.isfile():continue
            old=tar.extractfile(member).read().replace(b'\r\n',b'\n')
            current=(ROOT/member.name).read_bytes().replace(b'\r\n',b'\n')
            if member.name in APPEND_ONLY:
                assert current.startswith(old) and current!=old,member.name
                appends[member.name]=dict(prefix_sha256_lf=sha(old),suffix_sha256_lf=sha(current[len(old):]))
            else:
                assert old==current,member.name
                frozen[member.name]=sha(current)
    source=Path('C:/Users/User/.codex/attachments/6d40fdad-4eb8-4ed5-9f98-19c7b93fcd6b/Pasted text.txt')
    assert source.read_bytes()==(ROOT/'docs/SF_O12_8B_AUTHORIZATION.md').read_bytes()
    paths=list((ROOT/'docs').glob('SF_O12_8B*'))+[ROOT/'docs/SF_O12_8A_APPROVAL.md']+[ROOT/'docs/SF_O12_RETOMADA_AFTER_O12_8B.md',
        ROOT/'strategy_factory/order_lifecycle_v1.py',ROOT/'tests/test_order_lifecycle.py',
        ROOT/'tests/measure_order_lifecycle.py',Path(__file__)]
    hashes={}
    for path in paths:
        if path.name=='SF_O12_8B_VALIDATION.json':continue
        raw=path.read_bytes();body=raw.decode('utf8',errors='strict')
        assert '\ufffd' not in body and not raw.startswith(b'\xef\xbb\xbf'),path
        hashes[path.relative_to(ROOT).as_posix()]=sha(raw)
    return dict(frozen_base_files=len(frozen),frozen_base_sha256=sha(json.dumps(frozen,sort_keys=True).encode()),
                append_only_documents=appends,source_sha256_lf=hashes,utf8_strict=True,authorization_byte_exact=True)


def main():
    baseline=json.loads((ROOT/'docs/SF_O12_8A_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1556
    cost=json.loads((ROOT/'docs/SF_O12_8B_COST.json').read_text(encoding='utf8'))
    replay=json.loads((ROOT/'docs/SF_O12_8B_REPLAY.json').read_text(encoding='utf8'))
    assert replay['verified'] and replay['synthetic_declarations_only'] and not replay['market_model']
    assert not replay['persistent_restoration'] and not replay['real_financial_execution']
    assert len(replay['deliveries'])==len(replay['admission_results'])==15
    assert cost['cumulative_event_work']==sum(r['cost']['work'] for r in cost['events'])
    assert cost['cumulative_including_source_reconstruction']==cost['creation']['work']+cost['cumulative_event_work']
    assert replay['cumulative_work']==cost['replay_cumulative_work']==cost['cumulative_including_source_reconstruction']<=2000000
    for c in [cost['creation'],cost['duplicate']]+[r['cost'] for r in cost['events']]:
        assert c['work']<=2000000 and c['entries']<=100000 and c['evidence_bytes']<=1048576 and c['evidence_references']<=4096
    targeted=json.loads((ROOT/'artifacts/SF_O12_8B_TARGETED.json').read_text(encoding='utf8'))
    assert targeted['passed'] and not any(targeted[k] for k in ('failures','errors','skips'))
    before=integrity();historical=history_integrity();assert historical==201
    suite=unittest.TestSuite();counts={};ids=[]
    def visit(s):
        if isinstance(s,unittest.TestSuite):
            for child in s:visit(child)
        else:ids.append(s.id())
    for pattern in list(baseline['suites'])+['test_order_lifecycle.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();visit(found);suite.addTests(found)
    assert len(ids)==len(set(ids)) and set(baseline['test_ids']).issubset(ids)
    log_path=ROOT/'artifacts/SF_O12_8B_FINAL_TESTS.log';start=time.perf_counter()
    with log_path.open('w',encoding='utf8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=1).run(suite)
    elapsed=time.perf_counter()-start
    assert integrity()==before and history_integrity()==historical
    assert lib.registry()['counts']==dict(public=53,private=30)
    failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    report=dict(version='sf-order-lifecycle-validation-1',date='2026-12-07',timezone='America/Sao_Paulo',base=BASE,
        passed=result.wasSuccessful() and not skipped,distinct_tests=len(ids),previous_tests=1556,
        new_tests=counts['test_order_lifecycle.py'],test_ids=sorted(ids),suites=counts,previous_ids_preserved=True,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],
        skipped=[t.id() for t,_ in result.skipped],elapsed_seconds=elapsed,historical_before_after=[historical,historical],
        registry_counts=lib.registry()['counts'],integrity=before,final_log_sha256=sha(log_path.read_bytes()),
        new_test_results={i:i not in failed|skipped for i in ids if i.startswith('test_order_lifecycle.')},
        human_evaluation_pending=True,consolidated_runs=1,
        targeted=targeted,replay_verified=replay['verified'],replay_work=replay['cumulative_work'],
        restrictions=dict(subagents=0,orders_sent=0,fills_generated=0,backtests=0,native_compilations=0,
                          quotas_enlarged=False,historical_runtime_changes=False,o12_8c_started=False))
    out=ROOT/'docs/SF_O12_8B_VALIDATION.json'
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    out.read_bytes().decode('utf8',errors='strict')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','failures','errors','skipped','elapsed_seconds')}))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
