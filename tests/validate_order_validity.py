"""E.5 directed evidence and single final consolidation (no benchmark reruns)."""
from pathlib import Path
import hashlib,io,json,re,subprocess,sys,tarfile,time,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE=subprocess.check_output(['git','rev-parse','dbd3adc'],cwd=ROOT,text=True).strip()


def sha(raw):return hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()

def dump(name,data):
    (ROOT/f'docs/SF_O12_8E5_{name}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def integrity():
    frozen={};appends={}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE],cwd=ROOT))) as archive:
        for member in archive:
            if not member.isfile():continue
            old=archive.extractfile(member).read().replace(b'\r\n',b'\n');current=(ROOT/member.name).read_bytes().replace(b'\r\n',b'\n')
            if member.name in ('docs/SF_SUCCESSOR_PLAN.md','docs/research/DEVELOPMENT_TRACKER.md'):
                assert current.startswith(old) and current!=old,member.name
                appends[member.name]=sha(current[len(old):])
            else:
                assert current==old,member.name;frozen[member.name]=sha(current)
    paths=[ROOT/'strategy_factory'/name for name in ('order_validity_v1.py','order_revision_policy_v1.py')]
    paths += [ROOT/'tests'/name for name in ('test_order_validity.py','validate_order_validity.py')]
    paths += list((ROOT/'docs').glob('SF_O12_8E5_*.md'))+[ROOT/'docs/SF_O12_8E4_APPROVAL.md',ROOT/'docs/SF_O12_8E5_CONSULTED.json']
    hashes={}
    for p in paths:
        raw=p.read_bytes();text=raw.decode('utf8',errors='strict')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in text and '\u00c3\u00a7' not in text and '\u00e2\u20ac' not in text,p
        hashes[p.relative_to(ROOT).as_posix()]=sha(raw)
    return dict(frozen_files=len(frozen),frozen_sha256=sha(json.dumps(frozen,sort_keys=True).encode()),append_only=appends,source_sha256_lf=hashes,utf8_strict=True)


def evidence(result,ids,final):
    module=sys.modules['test_order_validity']
    suffix='' if final else 'DIRECTED_'
    dump(suffix+'CAPACITY',module.EVIDENCE)
    dump(suffix+'EQUIVALENCE',module.EQUIVALENCE)
    failed={x.id() for x,_ in result.failures+result.errors};skipped={x.id() for x,_ in result.skipped}
    text=(ROOT/'docs/SF_O12_8E_AUTHORIZATION.md').read_text(encoding='utf8')
    section=text.split('## 18. Casos mínimos de aceitação')[1].split('## 19.')[0]
    original=re.findall(r'^(\d+)\. (.+)$',section,re.M)
    assert len(original)==40
    rows=[]
    for number,label in original:
        test=next(x for x in ids if f'.test_{int(number):02d}_' in x)
        trace=' '.join(reason for item,reason in result.failures+result.errors if item.id()==test)
        capacity=any(token in trace for token in ('combined evidence bytes','combined modeled memory','combined admission work','revision records'))
        status='nao_executado' if test in skipped else 'bloqueado' if test in failed and capacity else 'parcial' if test in failed else 'aprovado'
        rows.append(dict(criterion=int(number),original=label,test=test,status=status,scope='bounded synthetic offline E.5'))
    dump(suffix+'ACCEPTANCE',dict(criteria=rows,counts={status:sum(x['status']==status for x in rows) for status in ('aprovado','parcial','bloqueado','nao_executado')},functional_acceptance_human_required=True))
    if final:
        dump('INTEGRITY',dict(assertions=[x for x in ids if any(token in x for token in ('test_33_','test_34_','test_38_','test_39_','test_calendar_unavailable_revision_tamper'))],all_passed=not any(x in failed for x in ids if any(token in x for token in ('test_33_','test_34_','test_38_','test_39_','test_calendar_unavailable_revision_tamper')))))
        costs=[op['cost'] for row in module.EVIDENCE for op in row['operations'] if op['status'] not in ('blocked','rejected','unavailable')]
        for row in module.EQUIVALENCE:costs.extend(row.get('costs',[row['cost']] if 'cost' in row else []))
        dump('SUMMARY',dict(measured_experiments=len(module.EVIDENCE),reference_scenarios=len(module.EQUIVALENCE),
            max_operation={k:max(c.get(k,0) for c in costs) for k in ('work','entries','evidence_bytes','evidence_references')},
            max_experiment_work=max([row['work'] for row in module.EVIDENCE]+[row['work'] for row in module.EQUIVALENCE]),
            replayed_cases=sum(row['replay'] is not None for row in module.EVIDENCE),
            full_scale_benchmark=False,quotas_enlarged=False))
    negative=[dict(test=row['test'],operation=op) for row in module.EVIDENCE for op in row['operations'] if op['status'] in ('blocked','rejected','unavailable')]
    dump(suffix+'ATOMICITY',dict(cases=negative,all_prior_heads_preserved=all(x['operation']['head_preserved'] and x['operation']['seal']==x['operation']['prior_seal'] for x in negative)))


def main():
    final='--final' in sys.argv
    baseline=json.loads((ROOT/'docs/SF_O12_8E4_VALIDATION.json').read_text(encoding='utf8'))
    audited=integrity() if final else None
    suite=unittest.TestSuite();ids=[];counts={}
    def visit(tests):
        if isinstance(tests,unittest.TestSuite):
            for test in tests:visit(test)
        else:ids.append(tests.id())
    patterns=list(baseline['suites'])+['test_order_validity.py'] if final else ['test_order_validity.py']
    for pattern in patterns:
        found=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern);visit(found)
        counts[pattern]=found.countTestCases();suite.addTests(found)
    assert len(ids)==len(set(ids))==(1884 if final else 48)
    if final:
        assert baseline['passed'] and baseline['distinct_tests']==1836 and set(baseline['test_ids']).issubset(ids)
        assert history_integrity()==201 and lib.registry()['counts']==dict(public=53,private=30)
        marker=ROOT/'artifacts/SF_O12_8E5_CONSOLIDATION_STARTED.json'
        if marker.exists():raise RuntimeError('single final consolidation already started')
        marker.write_text(json.dumps(dict(base=BASE,integrity=audited,tests=len(ids)),indent=2)+'\n',encoding='utf8')
    start=time.perf_counter();log=ROOT/('artifacts/SF_O12_8E5_FINAL_TESTS.log' if final else 'artifacts/SF_O12_8E5_DIRECTED_TESTS.log')
    with log.open('w',encoding='utf8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=1,failfast=not final).run(suite)
    if not final and not result.wasSuccessful():print(log.read_text(encoding='utf8')[-6000:]);return 1
    evidence(result,ids,final)
    report=dict(version='sf-order-validity-validation-1',date='2026-12-08',timezone='America/Sao_Paulo',base=BASE,
        passed=result.wasSuccessful() and not result.skipped,distinct_tests=len(ids),test_ids=sorted(ids),suites=counts,
        failures=[x.id() for x,_ in result.failures],errors=[x.id() for x,_ in result.errors],skips=[x.id() for x,_ in result.skipped],
        consolidated_runs=1 if final else 0,elapsed_seconds=time.perf_counter()-start,log_sha256=sha(log.read_bytes()),
        human_evaluation_required=True,E6_started=False,F_H_O12_9_started=False)
    if final:
        assert integrity()==audited and history_integrity()==201
        report.update(restrictions=dict(subagents=0,historical_runtime_changes=False,historical_test_changes=False,quotas_enlarged=False,CAS_changes=False,MT5_started=False,Rico_started=False,native_compilations=0,native_backtests=0,merge=False),previous_ids_preserved=True,previous_tests=1836,new_tests=48,historical_before_after=[201,201],registry_counts=lib.registry()['counts'],integrity=audited)
    dump('VALIDATION' if final else 'DIRECTED_VALIDATION',report)
    print(json.dumps({k:report[k] for k in ('passed','distinct_tests','failures','errors','skips','elapsed_seconds')}))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
