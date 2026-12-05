"""One final consolidated G.2.1 run, frozen sources, history and UTF-8 content."""
from pathlib import Path
import hashlib,json,subprocess,sys,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as library


def digest(path):return hashlib.sha256((ROOT/path).read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def main():
    before=history_integrity();baseline=json.loads((ROOT/'docs/SF_O12_6G2_VALIDATION.json').read_text(encoding='utf8'))
    frozen={}
    for stem in ('SF_O12_6F','SF_O12_6G1','SF_O12_6G2'):
        old=json.loads((ROOT/'docs'/f'{stem}_VALIDATION.json').read_text(encoding='utf8'))
        for path,sha in old['source_sha256_lf'].items():
            if path not in ('.gitignore','docs/SF_SUCCESSOR_PLAN.md'):assert digest(path)==sha,path
        frozen[stem]=True
    changed=subprocess.check_output(['git','diff','e6524e4','--name-only','--diff-filter=MDR'],text=True).splitlines()
    assert not set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md'},changed
    for path in changed:
        old=subprocess.check_output(['git','show','e6524e4:'+path]).replace(b'\r\n',b'\n')
        assert (ROOT/path).read_bytes().replace(b'\r\n',b'\n').startswith(old),path
    suite=unittest.TestSuite();ids=[];counts={}
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern in list(baseline['suites'])+['test_evidence_stream.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();collect(found);suite.addTests(found)
    assert len(ids)==len(set(ids)) and set(baseline['test_ids']).issubset(ids)
    began=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);elapsed=time.perf_counter()-began
    paths=['strategy_factory/evidence_stream_store.py','strategy_factory/evidence_stream_executor.py','strategy_factory/evidence_stream.py',
        'tests/test_evidence_stream.py','tests/measure_evidence_stream.py','tests/validate_evidence_stream.py',
        'docs/SF_O12_6G21_AUTHORIZATION.md','docs/SF_O12_6G21_ARCHITECTURE.md','docs/SF_O12_6G21_REPORT.md','docs/SF_O12_6G21_COST.json']
    encoding={}
    words={'docs/SF_O12_6G21_AUTHORIZATION.md':'AUTORIZAÇÃO','docs/SF_O12_6G21_ARCHITECTURE.md':'avaliação','docs/SF_O12_6G21_REPORT.md':'integridade'}
    for path in paths:
        raw=(ROOT/path).read_bytes();text=raw.decode('utf8')
        assert '\ufffd' not in text and not raw.startswith(b'\xef\xbb\xbf'),path
        if path in words:assert words[path] in text and '??' not in text and any(ord(c)>127 for c in text),path
        encoding[path]=dict(utf8=True,non_ascii_characters=sum(ord(c)>127 for c in text))
    cost=json.loads((ROOT/'docs/SF_O12_6G21_COST.json').read_text(encoding='utf8'))
    assert cost['complete'] and len(cost['matrix'])==28
    for case in cost['matrix'].values():assert case['status']=='exact_against_integral_G1_G2'
    for case in ('ichimoku_multiple_buffers','temporal_vector_consumer'):
        sample=cost['sizes']['2000'][case]['g21'];assert sample['status']=='available'
        assert sample['metrics']['combined_modeled_peak']<=100000 and sample['metrics']['storage_bytes']<=1048576
    report=dict(version='sf-evidence-stream-validation-1',base='e6524e4',date='2026-12-05',
        passed=result.wasSuccessful() and not result.skipped,distinct_tests=len(ids),previous_tests=len(baseline['test_ids']),
        new_tests=counts['test_evidence_stream.py'],test_ids=sorted(ids),suites=counts,elapsed_seconds=elapsed,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=[t.id() for t,_ in result.skipped],
        historical_before_after=[before,history_integrity()],registry_counts=library.registry()['counts'],
        frozen_sources_and_evidence=frozen,existing_changes=changed,source_sha256_lf={p:digest(p) for p in paths},encoding=encoding,
        recommendation=dict(option=1,text='Advance to G.3 only after human evaluation and its own authorization; G.4 scale not homologated'),
        restrictions=dict(subagents=0,native_compilations=0,backtests=0,merge=False,cas_changed=False,g3_started=False,g4_started=False,o12_7_started=False),
        human_evaluation_pending=True)
    assert report['registry_counts']==dict(public=53,private=30)
    (ROOT/'docs/SF_O12_6G21_VALIDATION.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','historical_before_after','registry_counts')}))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
