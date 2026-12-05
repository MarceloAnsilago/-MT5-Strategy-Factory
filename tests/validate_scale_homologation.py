"""G.4 final consolidated regression, immutable base and qualification evidence."""
from pathlib import Path
import hashlib,json,subprocess,sys,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
import measure_scale_homologation as m


def digest(path):return hashlib.sha256((ROOT/path).read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def main():
    base='19e7314';baseline=m.read('docs/SF_O12_6G3_VALIDATION.json')
    paths=[str(p.relative_to(ROOT)).replace('\\','/') for p in (ROOT/'docs').glob('SF_O12_6G4*') if p.name!='SF_O12_6G4_VALIDATION.json']
    paths+=['tests/measure_scale_homologation.py','tests/test_scale_homologation.py','tests/validate_scale_homologation.py']
    encoding={}
    for path in paths:
        raw=(ROOT/path).read_bytes();text=raw.decode('utf8')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in text,path
        if path.endswith('.md'):assert '??' not in text,path
        encoding[path]=dict(utf8=True,non_ascii_characters=sum(ord(c)>127 for c in text))
    auth=Path('C:/Users/User/.codex/attachments/084eaa1e-81c5-467c-a121-31e1d2792a7b/Pasted text.txt')
    if auth.exists():assert auth.read_bytes()==(ROOT/'docs/SF_O12_6G4_AUTHORIZATION.md').read_bytes()
    old_paths=subprocess.check_output(['git','ls-tree','-r','--name-only',base],text=True).splitlines()
    frozen=0
    for path in old_paths:
        old=subprocess.check_output(['git','show',base+':'+path]).replace(b'\r\n',b'\n')
        actual=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
        if path in ('.gitignore','docs/SF_SUCCESSOR_PLAN.md'):assert actual.startswith(old),path
        else:assert actual==old,path
        frozen+=1
    cost=m.read('docs/SF_O12_6G4_CAPACITY.json');assert cost['complete']
    eq=m.read('docs/SF_O12_6G4_EQUIVALENCE.json')
    for matrix in eq['historical_integrated_matrices'].values():
        assert len(matrix['cases'])==28 and matrix['source_sha256_lf']==digest(matrix['source'])
    assert len(cost['larger_oracles'])==5
    assert len(cost['repeated'])==24 and len(cost['repeat_summary'])==8
    assert cost['repeat_summary']==m.summarize(cost['repeated'])
    for row in cost['historical_cells']:assert row['source_sha256_lf']==digest(row['source'])
    for n in (600,2000,5000):
        for name in m.NAMES:
            assert any(r['size']==n and r['scenario']==name and r.get('runtime')=='g3' for r in cost['historical_cells']+cost['new_cells']),(n,name)
    for row in cost['new_cells']:
        assert row['status'] in ('available','unavailable','observed_blocked')
        if row['phase']=='complete':
            assert row['verified'] and row['replay']
            assert row['metrics']['combined_modeled_peak']<=100000
            assert row['metrics']['storage_bytes']<=1048576
            assert row['metrics']['total_work']<=2000000 and row['verification_work']<=2000000
            if row['size']<=2000:assert row['equivalence']['status']=='exact'
    assert cost['static']['10000']['status']=='static_blocked'
    before=history_integrity();suite=unittest.TestSuite();ids=[];counts={}
    def collect(s):
        if isinstance(s,unittest.TestSuite):
            for t in s:collect(t)
        else:ids.append(s.id())
    for pattern in list(baseline['suites'])+['test_scale_homologation.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();collect(found);suite.addTests(found)
    assert len(ids)==len(set(ids)) and len(baseline['test_ids'])==1328 and set(baseline['test_ids']).issubset(ids)
    start=time.perf_counter()
    with (ROOT/'artifacts/SF_O12_6G4_FINAL_TESTS.log').open('w',encoding='utf8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=1).run(suite)
    report=dict(version='sf-scale-validation-1',base=base,date='2026-12-05',passed=result.wasSuccessful() and not result.skipped,
        distinct_tests=len(ids),previous_tests=1328,new_tests=counts['test_scale_homologation.py'],test_ids=sorted(ids),suites=counts,
        elapsed_seconds=time.perf_counter()-start,failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=[t.id() for t,_ in result.skipped],
        historical_before_after=[before,history_integrity()],registry_counts=lib.registry()['counts'],frozen_base_files=frozen,
        source_sha256_lf={p:digest(p) for p in paths},encoding=encoding,capacity_complete=True,
        restrictions=dict(runtime_modified=False,quotas_changed=False,cas_changed=False,subagents=0,backtests=0,native_compilations=0,merge=False,o12_7_started=False),
        human_evaluation_pending=True,o12_6_formally_closed=False)
    assert report['historical_before_after']==[201,201] and report['registry_counts']==dict(public=53,private=30)
    (ROOT/'docs/SF_O12_6G4_VALIDATION.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','historical_before_after','registry_counts','frozen_base_files')}))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
