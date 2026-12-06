"""One consolidated authorized regression; preserve every approved test ID/file."""
from pathlib import Path
import hashlib,json,subprocess,sys,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE='e026a1e'


def audit():
    frozen=[]
    for path in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines():
        old=subprocess.check_output(['git','show',BASE+':'+path]).replace(b'\r\n',b'\n')
        assert (ROOT/path).read_bytes().replace(b'\r\n',b'\n')==old,path
        frozen.append(path)
    auth=Path('C:/Users/User/.codex/attachments/5a60076d-e4cd-46c2-bdef-3a9b5e227094/Pasted text.txt')
    assert auth.read_bytes()==(ROOT/'docs/SF_O12_7A_AUTHORIZATION.md').read_bytes()
    paths=list((ROOT/'docs').glob('SF_O12_7A*'))+[ROOT/'strategy_factory/event_consumption_v1.py']+list((ROOT/'tests').glob('*event_consumption.py'))
    encoding={}
    for path in paths:
        if path.name=='SF_O12_7A_VALIDATION.json':continue
        raw=path.read_bytes();text=raw.decode('utf8',errors='strict')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in text,path
        encoding[str(path.relative_to(ROOT))]=hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()
    return dict(frozen_base_files=len(frozen),source_sha256_lf=encoding,utf8_strict=True,authorization_byte_exact=True)


def main():
    integrity=audit();baseline=json.loads((ROOT/'docs/SF_O12_6G4_VALIDATION.json').read_text(encoding='utf8'))
    suite=unittest.TestSuite();ids=[];counts={}
    def collect(s):
        if isinstance(s,unittest.TestSuite):
            for child in s:collect(child)
        else:ids.append(s.id())
    for pattern in list(baseline['suites'])+['test_event_consumption.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();collect(found);suite.addTests(found)
    assert len(ids)==len(set(ids)) and len(baseline['test_ids'])==1335
    assert set(baseline['test_ids']).issubset(ids)
    before=history_integrity();start=time.perf_counter()
    with (ROOT/'artifacts/SF_O12_7A_FINAL_TESTS.log').open('w',encoding='utf8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=1).run(suite)
    after=history_integrity();assert before==after==201
    assert lib.registry()['counts']==dict(public=53,private=30)
    assert audit()==integrity
    cost=json.loads((ROOT/'docs/SF_O12_7A_COST.json').read_text(encoding='utf8'))
    assert [r['status'] for r in cost['H1_M5_diagnostic']]==['accepted','duplicate']
    matrix={}
    newids=sorted(i for i in ids if i.startswith('test_event_consumption.'))
    failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    for test in newids:matrix[test]=dict(passed=test not in failed|skipped)
    report=dict(version='sf-strategy-events-validation-1',date='2026-12-06',base=BASE,
        passed=result.wasSuccessful() and not result.skipped,distinct_tests=len(ids),previous_tests=1335,
        new_tests=counts['test_event_consumption.py'],test_ids=sorted(ids),suites=counts,
        failures=sorted(failed),skipped=sorted(skipped),elapsed_seconds=time.perf_counter()-start,
        historical_before_after=[before,after],registry_counts=lib.registry()['counts'],integrity=integrity,
        acceptance_matrix=matrix,human_evaluation_pending=True,
        limitations=['Instrument separation tested at identity-contract level; frozen dataset auditor is PETR4-only.',
                     'No persistence or exactly-once guarantee across restarts; no B/C/D implementation.'])
    (ROOT/'docs/SF_O12_7A_VALIDATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','historical_before_after','registry_counts','failures','elapsed_seconds')}))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
