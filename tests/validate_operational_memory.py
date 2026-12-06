"""One O12.7B final consolidated regression; approved base fully immutable."""
from pathlib import Path
import hashlib,json,subprocess,sys,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE='e20ca2187d63dddc73738426eae1c31f4cc3da79'


def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()


def audit():
    frozen=[]
    for path in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],text=True).splitlines():
        old=subprocess.check_output(['git','show',BASE+':'+path]).replace(b'\r\n',b'\n')
        assert (ROOT/path).read_bytes().replace(b'\r\n',b'\n')==old,path
        frozen.append(path)
    auth=Path('C:/Users/User/.codex/attachments/89f77308-78a2-4a3f-b559-299f6ce31b7d/Pasted text.txt')
    assert auth.read_bytes()==(ROOT/'docs/SF_O12_7B_AUTHORIZATION.md').read_bytes()
    prior=json.loads((ROOT/'docs/SF_O12_7A_BASELINE_DIAGNOSTIC.json').read_text(encoding='utf8'))
    for path,expected in prior['logs'].items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==expected
    paths=list((ROOT/'docs').glob('SF_O12_7B*'))+[ROOT/'docs/SF_O12_7A_APPROVAL.md',
        ROOT/'strategy_factory/operational_memory_v1.py']+list((ROOT/'tests').glob('*operational_memory.py'))
    hashes={}
    for path in paths:
        if path.name=='SF_O12_7B_VALIDATION.json':continue
        raw=path.read_bytes();s=raw.decode('utf8',errors='strict')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in s,path
        hashes[str(path.relative_to(ROOT)).replace('\\','/')]=sha(raw)
    return dict(frozen_base_files=len(frozen),source_sha256_lf=hashes,utf8_strict=True,
                authorization_byte_exact=True,original_failure_logs_preserved=True)


def main():
    initial=audit();baseline=json.loads((ROOT/'docs/SF_O12_7A_TEST_REGULARIZATION_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1374
    ids=[];counts={};suite=unittest.TestSuite()
    def collect(s):
        if isinstance(s,unittest.TestSuite):
            for child in s:collect(child)
        else:ids.append(s.id())
    for pattern in list(baseline['suites'])+['test_operational_memory.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();collect(found);suite.addTests(found)
    assert len(ids)==len(set(ids)) and set(baseline['test_ids']).issubset(ids)
    before=history_integrity();start=time.perf_counter();log_path=ROOT/'artifacts/SF_O12_7B_FINAL_TESTS.log'
    with log_path.open('w',encoding='utf8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=1).run(suite)
    elapsed=time.perf_counter()-start;assert audit()==initial
    after=history_integrity();assert before==after==201
    assert lib.registry()['counts']==dict(public=53,private=30)
    passed=result.wasSuccessful() and not result.skipped
    cost=json.loads((ROOT/'docs/SF_O12_7B_COST.json').read_text(encoding='utf8'))
    for name in ('capture','duplicate','frozen_range_math','evidence_resolution'):
        c=cost['samples'][name]['cost']
        assert c['work']<=2000000 and c['entries']<=100000 and c['evidence_bytes']<=1048576 and c['evidence_references']<=4096
    inventory=json.loads((ROOT/'docs/SF_O12_7B_INVENTORY.json').read_text(encoding='utf8'))
    assert len(inventory['records'])==14 and len(inventory['reserved_variables'])==8
    failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    matrix={i:dict(passed=i not in failed|skipped) for i in sorted(ids) if i.startswith('test_operational_memory.')}
    report_path=ROOT/'docs/SF_O12_7B_REPORT.md';text=report_path.read_text(encoding='utf8')
    summary=f"{len(ids)-len(failed)-len(skipped)}/{len(ids)} aprovados; falhas/erros {len(failed)}, skips {len(skipped)}; sucesso {passed}."
    assert '<!-- VALIDATION -->' in text
    report_path.write_text(text.replace('<!-- VALIDATION -->',summary),encoding='utf8')
    final=audit()
    report=dict(version='sf-operational-memory-validation-1',date='2026-12-06',base=BASE,
        passed=passed,distinct_tests=len(ids),previous_tests=1374,new_tests=counts['test_operational_memory.py'],
        test_ids=sorted(ids),suites=counts,failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],
        skipped=[t.id() for t,_ in result.skipped],elapsed_seconds=elapsed,historical_before_after=[before,after],
        registry_counts=lib.registry()['counts'],integrity=final,acceptance_matrix=matrix,
        final_log_sha256=hashlib.sha256(log_path.read_bytes()).hexdigest(),human_evaluation_pending=True,
        restrictions=dict(prior_files_modified=False,runtimes_modified=False,quotas_enlarged=False,cas_modified=False,
                          subagents=0,native_compilations=0,backtests=0,merge=False,o12_7c_d_started=False))
    out=ROOT/'docs/SF_O12_7B_VALIDATION.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    raw=out.read_bytes();assert '\ufffd' not in raw.decode('utf8') and not raw.startswith(b'\xef\xbb\xbf')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','failures','errors','skipped','historical_before_after','registry_counts')}))
    return 0 if passed else 1


if __name__=='__main__':raise SystemExit(main())
