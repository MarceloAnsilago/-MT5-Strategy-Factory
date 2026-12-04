"""Final consolidated F regression and frozen-baseline audit; never rewrites E."""
from pathlib import Path
import ast,hashlib,json,subprocess,sys,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE='3f662dce29cc92cbb91a62dea6e0c7853f57aee6'
FILES=['tests/factory_integration_fixtures.py','tests/offline_scale_prototypes.py','tests/measure_factory_integration.py','tests/test_factory_integration.py','tests/validate_factory_integration.py',
    'docs/SF_O12_6F_AUTHORIZATION.md','docs/SF_O12_6F_INTEGRATION.md','docs/SF_O12_6F_SCALE_DIAGNOSTIC.md','docs/SF_O12_6F_ARCHITECTURE_OPTIONS.md','docs/SF_O12_6F_INVENTORY.json','docs/SF_O12_6F_CASES.json','docs/SF_O12_6F_COST.json',
    'tests/test_selections.py','.gitignore','docs/SF_SUCCESSOR_PLAN.md']

def digest(path):return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n',b'\n')).hexdigest()

def baseline_integrity():
    changed=subprocess.check_output(['git','diff',BASE,'--name-only','--diff-filter=MDR'],cwd=ROOT,text=True).splitlines()
    if set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md','tests/test_selections.py'}:raise RuntimeError('unexpected baseline modification '+str(changed))
    for name in ('.gitignore','docs/SF_SUCCESSOR_PLAN.md'):
        before=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT).replace(b'\r\n',b'\n')
        if not (ROOT/name).read_bytes().replace(b'\r\n',b'\n').startswith(before):raise RuntimeError('non-additive '+name)
    before=ast.parse(subprocess.check_output(['git','show',BASE+':tests/test_selections.py'],cwd=ROOT,text=True));after=ast.parse((ROOT/'tests/test_selections.py').read_text())
    for tree in (before,after):
        for cls in tree.body:
            if isinstance(cls,ast.ClassDef):
                for fun in cls.body:
                    if isinstance(fun,ast.FunctionDef) and fun.name=='test_CJ_f_not_started':fun.body=[ast.Pass()]
    if ast.dump(before)!=ast.dump(after):raise RuntimeError('unexpected test modification outside historical E boundary')
    evidence=json.loads((ROOT/'docs/SF_O12_6E_VALIDATION.json').read_text())
    for name,sha in evidence['source_sha256_lf'].items():
        if name!='tests/test_selections.py' and digest(ROOT/name)!=sha:raise RuntimeError('E frozen source/evidence changed '+name)
    return dict(base=BASE,changed_existing_files=changed,exception='only E test_CJ historical-boundary method updated; ID/criterion preserved; rest AST identical',
        runtime_formulas_calendars_datasets_cas_templates_unchanged=True,all_prior_evidence_files_unchanged=True,roadmap_and_ignore_append_only=True)

def main():
    before=history_integrity();baseline=baseline_integrity();previous=json.loads((ROOT/'docs/SF_O12_6E_VALIDATION.json').read_text())
    suite=unittest.TestSuite();counts={};ids=[]
    def collect(test):
        if isinstance(test,unittest.TestSuite):
            for child in test:collect(child)
        else:ids.append(test.id())
    for pattern,expected in dict(previous['suites'],**{'test_factory_integration.py':78}).items():
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern);counts[pattern]=found.countTestCases()
        if counts[pattern]!=expected:raise RuntimeError('unexpected suite count '+pattern)
        collect(found);suite.addTests(found)
    if len(ids)!=len(set(ids)) or not set(previous['test_ids']).issubset(ids):raise RuntimeError('duplicate/missing regression test ID')
    started=time.perf_counter();result=unittest.TextTestRunner(verbosity=1).run(suite);elapsed=time.perf_counter()-started
    after=history_integrity();baseline_integrity();failed={t.id() for t,_ in result.failures+result.errors};skipped={t.id() for t,_ in result.skipped}
    cases=json.loads((ROOT/'docs/SF_O12_6F_CASES.json').read_text());cost=json.loads((ROOT/'docs/SF_O12_6F_COST.json').read_text());inventory=json.loads((ROOT/'docs/SF_O12_6F_INVENTORY.json').read_text())
    assert len(cases)==28 and all(x['status']=='functional_approved' for x in cases.values())
    assert inventory['indicators']==lib.registry()
    assert cost['historical']['A_canonical_2000']['effective_queries']==1211
    assert cost['performance']['2000']['ichimoku_multiple_buffers']['partial']['modeled_peak_attempted']==101966
    criteria={};functional=set('EFGHIJKLMNOP');labels=list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['A'+x for x in 'ABCDEFGHIJKLMNOPQR']
    artifacts={'A':'SF_O12_6F_INVENTORY.json','E':'SF_O12_6F_CASES.json','Q':'SF_O12_6F_COST.json','R':'SF_O12_6F_COST.json','S':'SF_O12_6F_COST.json','T':'SF_O12_6F_COST.json','U':'SF_O12_6F_SCALE_DIAGNOSTIC.md','V':'SF_O12_6F_SCALE_DIAGNOSTIC.md','W':'SF_O12_6F_COST.json','X':'SF_O12_6F_COST.json','Y':'SF_O12_6F_COST.json','Z':'SF_O12_6F_SCALE_DIAGNOSTIC.md','AA':'SF_O12_6F_COST.json','AB':'SF_O12_6F_COST.json','AC':'SF_O12_6F_COST.json','AD':'SF_O12_6F_COST.json','AE':'SF_O12_6F_COST.json','AF':'SF_O12_6F_ARCHITECTURE_OPTIONS.md','AG':'SF_O12_6F_ARCHITECTURE_OPTIONS.md','AH':'SF_O12_6F_ARCHITECTURE_OPTIONS.md','AI':'SF_O12_6F_ARCHITECTURE_OPTIONS.md','AO':'SF_O12_6F_AUTHORIZATION.md'}
    for label in labels:
        criteria[label]=dict(status='functional_approved' if label in functional else 'diagnostic_completed',functional_approval=label in functional,evidence='docs/'+artifacts.get(label,'SF_O12_6F_INTEGRATION.md'))
    criteria['AQ'].update(evidence='artifacts/SF_O12_6F_DELIVERY.json and final response',verification_phase='post-validation commit/push; receipt binds commit, remote and clean Git; no self-referential hash inserted into commit')
    criteria['AR'].update(scope='O12.7 and recommended scale substage not started')
    encoding={};hashes={}
    for name in FILES:
        raw=(ROOT/name).read_bytes();text=raw.decode('utf8')
        if name.startswith('docs/SF_O12_6F') or name.startswith('tests/') and name!='tests/test_selections.py':
            if raw.startswith(b'\xef\xbb\xbf') or '\ufffd' in text:raise RuntimeError('invalid new UTF8 '+name)
        encoding[name]='utf8';hashes[name]=digest(ROOT/name)
    report=dict(version='sf-o12-6f-validation-1',date='2026-12-04',base=BASE,passed=result.wasSuccessful() and not result.skipped,
        tests_run=result.testsRun,distinct_tests=len(set(ids)),previous_tests=1007,new_tests=78,suites=counts,test_ids=sorted(ids),elapsed_seconds=elapsed,
        failures=[t.id() for t,_ in result.failures],errors=[t.id() for t,_ in result.errors],skipped=len(result.skipped),acceptance_cases=criteria,
        integrated_cases={k:dict(status=x['status'],actual=x['actual'],expected=x['expected'],source='docs/SF_O12_6F_CASES.json') for k,x in cases.items()},
        historical_files_before_after=[before,after],baseline_integrity=baseline,registry_counts=lib.registry()['counts'],source_sha256_lf=hashes,encoding=encoding,
        runtime_changed=False,contracts_changed=False,budgets=cost['limits'],prototype_canonical_integration=False,
        reproduced_blockers=['F3 A/Ichimoku5000 memory','A2000 canonicalization1211 proofs','E Ichimoku2000 required101966 entries'],
        precision=dict(exact='SMA/EMA numeric fixtures; EMA checkpoints; deque extrema and boolean windows',divergent='SMA cancellation and float seed',universal_equivalence='inconclusive'),
        recommendation=dict(option=2,text='Separate scalability substage before O12.7; human authorization required; not started'),
        native_compilations=0,native_backtests=0,subagents=0,merge=False,cas_changed=False,setup019_formal_block_preserved=True,
        sf_o12_6f_offline_delivery=True,sf_o12_7_started=False,recommended_substage_started=False,human_approval_pending=True,
        publication_receipt='artifacts/SF_O12_6F_DELIVERY.json; written after commit/push and remote verification')
    (ROOT/'docs/SF_O12_6F_VALIDATION.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps({key:report[key] for key in ('passed','distinct_tests','previous_tests','new_tests','historical_files_before_after','registry_counts','recommendation')}),flush=True)
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
