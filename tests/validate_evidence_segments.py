"""Single consolidated G.2 run; immutable G.1/F baselines and UTF-8 content checks."""
from pathlib import Path
import hashlib,json,subprocess,sys,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib


def sha(path):return hashlib.sha256((ROOT/path).read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def main():
    before=history_integrity()
    baseline=json.loads((ROOT/'docs/SF_O12_6G1_VALIDATION.json').read_text())
    for name,digest in baseline['source_sha256_lf'].items():assert sha(name)==digest,name
    f=json.loads((ROOT/'docs/SF_O12_6F_VALIDATION.json').read_text())
    for name,digest in f['source_sha256_lf'].items():
        if name not in ('.gitignore','docs/SF_SUCCESSOR_PLAN.md'):assert sha(name)==digest,name
    changed=subprocess.check_output(['git','diff','1cfe86b','--name-only','--diff-filter=MDR'],text=True).splitlines()
    assert not set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md'},changed
    for name in changed:
        previous=subprocess.check_output(['git','show','1cfe86b:'+name]).replace(b'\r\n',b'\n')
        assert (ROOT/name).read_bytes().replace(b'\r\n',b'\n').startswith(previous),name
    suite=unittest.TestSuite();ids=[];counts={}
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern in list(baseline['suites'])+['test_evidence_segments.py']:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern)
        counts[pattern]=found.countTestCases();collect(found);suite.addTests(found)
    assert len(ids)==len(set(ids)) and set(baseline['test_ids']).issubset(ids)
    began=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);elapsed=time.perf_counter()-began
    paths=['strategy_factory/evidence_segments_v1.py','strategy_factory/evidence_v1.py',
        'strategy_factory/evidence_runtime_v1.py','strategy_factory/evidence_executor_v1.py',
        'tests/test_evidence_segments.py','tests/measure_evidence_segments.py','tests/validate_evidence_segments.py',
        'docs/SF_O12_6G2_AUTHORIZATION.md','docs/SF_O12_6G1_ERRATA_UTF8.md',
        'docs/SF_O12_6G2_REPORT.md','docs/SF_O12_6G2_ARCHITECTURE.md','docs/SF_O12_6G2_COST.json']
    encoding={}
    required={'docs/SF_O12_6G2_AUTHORIZATION.md':'AUTORIZAÇÃO','docs/SF_O12_6G1_ERRATA_UTF8.md':'acentuadas',
        'docs/SF_O12_6G2_REPORT.md':'integridade','docs/SF_O12_6G2_ARCHITECTURE.md':'avaliação'}
    for name in paths:
        raw=(ROOT/name).read_bytes();text=raw.decode('utf8')
        assert '\ufffd' not in text and not raw.startswith(b'\xef\xbb\xbf'),name
        if name in required:
            assert required[name] in text and any(ord(c)>127 for c in text),name
            assert '??' not in text,name
        encoding[name]=dict(utf8=True,non_ascii_characters=sum(ord(c)>127 for c in text))
    cost=json.loads((ROOT/'docs/SF_O12_6G2_COST.json').read_text())
    assert len(cost['matrix'])==28 and all(v['status']=='exact_semantic_evidence' for v in cost['matrix'].values())
    assert cost['historical_A_2000']['effective_queries']==1211
    report=dict(version='sf-evidence-segments-validation-1',base='1cfe86b',date='2026-12-05',
        passed=result.wasSuccessful() and not result.skipped,distinct_tests=len(ids),previous_tests=len(baseline['test_ids']),
        new_tests=counts['test_evidence_segments.py'],test_ids=sorted(ids),suites=counts,elapsed_seconds=elapsed,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=[t.id() for t,_ in result.skipped],
        historical_before_after=[before,history_integrity()],registry_counts=lib.registry()['counts'],
        frozen_G1_sources_preserved=True,frozen_F_sources_preserved=True,existing_changes=changed,
        source_sha256_lf={p:sha(p) for p in paths},encoding=encoding,
        preserved_corrupted_originals={p:dict(sha256_lf=sha(p),ascii_question_marks=(ROOT/p).read_text(encoding='utf8').count('?')) for p in ('docs/SF_O12_6G1_REPORT.md','docs/SF_O12_6G1_ARCHITECTURE.md')},
        restrictions=dict(subagents=0,native_runs=0,merges=0,cas_changed=False,g3_started=False,g4_started=False,o12_7_started=False),
        production_homologation=False,human_evaluation_pending=True)
    assert report['registry_counts']==dict(public=53,private=30)
    (ROOT/'docs/SF_O12_6G2_VALIDATION.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','previous_tests','new_tests','historical_before_after','registry_counts')}))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
