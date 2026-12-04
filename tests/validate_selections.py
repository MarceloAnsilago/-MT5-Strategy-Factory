"""One stabilized E regression; never rewrite frozen validation evidence."""
from pathlib import Path
import hashlib,json,subprocess,sys,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
import test_selections as tests
BASE='fe26305c5f3e55ab1ff112029816630c318e8ddb'
FILES=['strategy_factory/indicator_library_v8.py','strategy_factory/selection_graph.py','strategy_factory/selection_types.py',
    'strategy_factory/library_plan_v8.py','strategy_factory/library_executor_v8.py','strategy_factory/research/selection_contract.py',
    'strategy_factory/research/selection_runtime.py','tests/selection_fixtures.py','tests/test_selections.py','tests/measure_selections.py',
    'tests/validate_selections.py','docs/SF_O12_6E_AUTHORIZATION.md','docs/SF_O12_6E_SELECTIONS.md','docs/SF_O12_6E_INVENTORY.json',
    'docs/SF_O12_6E_COST.json','docs/SF_O12_6E_EXAMPLES.json']

def baseline_integrity():
    changed=subprocess.check_output(['git','diff',BASE,'--name-only','--diff-filter=MDR'],cwd=ROOT,text=True).splitlines()
    if set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md'}:raise RuntimeError('frozen baseline changed: '+str(changed))
    for name in ('.gitignore','docs/SF_SUCCESSOR_PLAN.md'):
        before=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT).replace(b'\r\n',b'\n')
        if not (ROOT/name).read_bytes().replace(b'\r\n',b'\n').startswith(before):raise RuntimeError('non-additive '+name)
    previous=json.loads((ROOT/'docs/SF_O12_6D_VALIDATION.json').read_text(encoding='utf8'))
    for name,digest in previous['source_sha256_lf'].items():
        if hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=digest:raise RuntimeError('frozen evidence changed: '+name)
    return dict(base=BASE,changed_existing_files=changed,all_other_baseline_files_unchanged=True,roadmap_and_ignore_append_only=True)

def main():
    before=history_integrity();baseline=baseline_integrity();previous=json.loads((ROOT/'docs/SF_O12_6D_VALIDATION.json').read_text(encoding='utf8'))
    suite=unittest.TestSuite();counts={};ids=[]
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern,expected in dict(previous['suites'],**{'test_selections.py':109}).items():
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=found.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('unexpected suite count: '+pattern)
        collect(found);suite.addTests(found)
    if len(ids)!=len(set(ids)) or not set(previous['test_ids']).issubset(ids):raise RuntimeError('duplicate or missing baseline tests')
    started=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);elapsed=time.perf_counter()-started
    after=history_integrity();baseline_integrity();failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    cases={};diagnostics={'CC','CD','CE','CF','CG','CH','CI','CJ'}
    for method in sorted(n for n in dir(tests.SelectionAcceptance) if n.startswith('test_')):
        case=method.split('_')[1];tid=tests.SelectionAcceptance(method).id();passed=tid not in failed|skipped
        cases[case]=dict(test=tid,assertions_passed=passed,status=('diagnostic_completed' if case in diagnostics else 'functional_approved') if passed else 'failed',functional_approval=passed and case not in diagnostics)
    if len(cases)!=88:raise RuntimeError('incomplete A-CJ classification')
    cost=json.loads((ROOT/'docs/SF_O12_6E_COST.json').read_text(encoding='utf8'))
    for size,items in cost['sizes'].items():
        if len(items)!=12:raise RuntimeError('incomplete measurements')
        for name,item in items.items():
            if item['outcome'] not in ('available','unavailable','blocked_by_capacity'):raise RuntimeError('unclassified '+name)
            if item['outcome']=='unavailable' and item['reasons']!=['selected_candle_not_closed']:raise RuntimeError('unexpected measurement absence '+name)
    encoding={};digests={}
    for name in FILES:
        raw=(ROOT/name).read_bytes();text=raw.decode('utf8')
        if raw.startswith(b'\xef\xbb\xbf') or '\ufffd' in text:raise RuntimeError('invalid UTF-8 evidence '+name)
        encoding[name]='utf8_no_bom';digests[name]=hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()
    report=dict(version='sf-o12-6e-offline-validation-1',date='2026-12-04',base=BASE,passed=result.wasSuccessful() and not result.skipped,
        tests_run=result.testsRun,distinct_tests=len(set(ids)),previous_tests=898,new_tests=109,suites=counts,test_ids=sorted(ids),elapsed_seconds=elapsed,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=len(result.skipped),acceptance_cases=cases,
        historical_files_unchanged_before_and_after=[before,after],baseline_integrity=baseline,registry_counts=lib.registry()['counts'],
        contracts_added=['sf-library-8','sf-expression-16','sf-types-9','sf-buffer-demand-8','sf-library-snapshot-8','sf-session-selection-1'],
        old_contracts_preserved=True,profiles=['legacy','composition_offline'],encoding=encoding,source_sha256_lf=digests,
        initial_recovery=dict(branch='sf-o12-offline',head=BASE,tracked_changes=0,untracked_files_reused=5,baseline_898_passed=True,historical_201_preserved=True),
        limits=cost['limits'],measured_scenarios={size:{outcome:sum(c['outcome']==outcome for c in items.values()) for outcome in ('available','unavailable','blocked_by_capacity')} for size,items in cost['sizes'].items()},
        scale_blocker='Ichimoku temporary-memory ceiling at 2000; frozen F.3 5000 and A 1211-proof canonicalization diagnostics remain. No general refactor.',
        deferred=['discontinuous recursive indicator/structural source sampling','historical selected structural-value identity','general retention/streaming','native homologation','SF-O12.6F execution'],
        native_compilations=0,native_backtests=0,subagents=0,merge=False,cas_changed=False,setup019_formal_block_preserved=True,
        sf_o12_6e_offline_delivery=True,sf_o12_6f_started=False,human_approval_pending=True)
    (ROOT/'docs/SF_O12_6E_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ('passed','tests_run','distinct_tests','previous_tests','new_tests','historical_files_unchanged_before_and_after','measured_scenarios')}),flush=True)
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
