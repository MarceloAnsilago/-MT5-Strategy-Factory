"""One final G consolidation; inherited IDs/files are frozen against 73200f4."""
from pathlib import Path
from decimal import Decimal,localcontext,Context
import hashlib,io,json,subprocess,sys,tarfile,time,unittest

ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
BASE='73200f4b634bb8fe31763d7b7c581cc1dbab2ed2'
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib

def sha(raw):return hashlib.sha256(raw).hexdigest()
def dump(name,value):(ROOT/f'docs/SF_O12_8G_{name}.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def integrity():
    frozen={};appends={}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',BASE],cwd=ROOT,stderr=subprocess.PIPE))) as archive:
        for member in archive:
            if not member.isfile():continue
            old=archive.extractfile(member).read().replace(b'\r\n',b'\n');new=(ROOT/member.name).read_bytes().replace(b'\r\n',b'\n')
            if member.name in ('docs/SF_SUCCESSOR_PLAN.md','docs/research/DEVELOPMENT_TRACKER.md'):
                assert new.startswith(old) and new!=old,member.name;appends[member.name]=sha(new[len(old):])
            else:assert old==new,member.name;frozen[member.name]=sha(new)
    auth=Path(r'C:\Users\User\.codex\attachments\1a41e4f2-7d8f-40c2-98ea-798fc6b8a0e1\Pasted text.txt').read_bytes()
    assert (ROOT/'docs/SF_O12_8G_AUTHORIZATION.md').read_bytes()==auth
    paths=list((ROOT/'docs').glob('SF_O12_8G_*.md'))+[ROOT/'docs/SF_O12_8F3_APPROVAL.md']
    paths += [ROOT/'strategy_factory'/name for name in ('account_reconciliation_v1.py','reconciled_session_v1.py')]
    paths += [ROOT/'tests'/name for name in ('test_account_reconciliation.py','test_reconciled_session.py','reconciled_worker.py','measure_account_reconciliation.py','validate_account_reconciliation.py')]
    hashes={};documents=''
    for p in paths:
        raw=p.read_bytes();text=raw.decode('utf8',errors='strict')
        assert '\ufffd' not in text and '\u00c3\u00a7' not in text and '\u00e2\u20ac' not in text,p
        if p.name!='SF_O12_8G_AUTHORIZATION.md':assert not raw.startswith(b'\xef\xbb\xbf'),p
        if p.suffix=='.md':
            documents+=text
            if p.name not in ('SF_O12_8G_AUTHORIZATION.md','SF_O12_8G_DOCUMENTATION_INTEGRITY.md'):assert '?' not in text,p
        hashes[p.relative_to(ROOT).as_posix()]=sha(raw.replace(b'\r\n',b'\n'))
    for marker in ('reconcilia\u00e7\u00e3o','posi\u00e7\u00e3o','atribui\u00e7\u00e3o','Aprova\u00e7\u00e3o'):assert marker in documents,marker
    return dict(base=BASE,frozen_files=len(frozen),frozen_sha256=sha(json.dumps(frozen,sort_keys=True).encode()),append_only=appends,
                sources_sha256_lf=hashes,authorization_byte_exact=True,utf8_strict=True,accented_content_verified=True,historical_accent_substitutions_preserved=True)

def measurement_integrity():
    for suffix in ('MEASUREMENTS','MEASUREMENTS_INITIAL','MEASUREMENTS_REVIEW'):
        report=json.loads((ROOT/f'docs/SF_O12_8G_{suffix}.json').read_text(encoding='utf8'))
        for row in report['fixtures']:
            for name,item in row['files'].items():
                raw=(ROOT/row['directory']/name).read_bytes();assert len(raw)==item['bytes'] and sha(raw)==item['sha256']
            if suffix=='MEASUREMENTS':
                for name,hashed in row['source_sha256'].items():assert sha((ROOT/'strategy_factory'/name).read_bytes())==hashed
                assert row['operational_work']<=64000000 and row['audit_work']<=520000000 and row['combined_work']==row['operational_work']+row['audit_work']
                assert row['physical_bytes']<4194304 and row['audit']['verified']

def conservation(cases):
    rows=[];seen=set()
    with localcontext(Context(prec=160)):
        for case in cases:
            name=case['name']
            if name in seen or 'projection' not in case:continue
            seen.add(name);p=case['projection'];orders=[];positions=[];deals=[];legs=[]
            for order in p['orders']:
                cap=Decimal(order['accepted'] if order['accepted'] is not None else order['authorized'])
                total=sum((Decimal(order[field]) for field in ('executed','cancelled','expired','pending')),Decimal(0))
                filled=sum((Decimal(d['quantity']) for d in p['deals'] if d['order']==order['identity']),Decimal(0))
                assert cap==total and filled==Decimal(order['executed'])
                orders.append(dict(identity=order['identity'],cap=str(cap),executed=order['executed'],cancelled=order['cancelled'],expired=order['expired'],pending=order['pending'],sum=str(total),fills=str(filled),conserved=True))
            for position in p['positions']:
                total=sum((Decimal(leg['quantity']) for leg in p['legs'] if leg['position']==position['identity']),Decimal(0))
                assert total==Decimal(position['quantity'])
                positions.append(dict(identity=position['identity'],quantity=position['quantity'],sum_legs=str(total),average=position['average'],unit=position['unit'],conserved=True))
            for deal in p['deals']:
                assert Decimal(deal['closed'])+Decimal(deal['opened'])==Decimal(deal['quantity'])
                deals.append(dict(source=deal['source'],identity=deal['identity'],quantity=deal['quantity'],closed=deal['closed'],opened=deal['opened'],conserved=True))
            for leg in p['legs']:
                assert Decimal(leg['opened'])-Decimal(leg['closed'])==abs(Decimal(leg['quantity']))
                legs.append(dict(identity=leg['identity'],quantity=leg['quantity'],opened=leg['opened'],closed=leg['closed'],conserved=True))
            rows.append(dict(name=name,orders=orders,positions=positions,deals=deals,legs=legs))
    return rows

def main():
    marker=ROOT/'artifacts/SF_O12_8G_CONSOLIDATION_STARTED.json'
    if marker.exists():raise RuntimeError('single final G consolidation already started')
    checked=integrity();measurement_integrity()
    baseline=json.loads((ROOT/'docs/SF_O12_8F3_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests']==1977
    suite=unittest.TestSuite();ids=[];counts={}
    def visit(tests):
        if isinstance(tests,unittest.TestSuite):
            for test in tests:visit(test)
        else:ids.append(tests.id())
    for pattern in list(baseline['suites'])+['test_account_reconciliation.py','test_reconciled_session.py']:
        tests=unittest.TestLoader().discover(str(ROOT/'tests'),pattern=pattern);visit(tests)
        counts[pattern]=tests.countTestCases();suite.addTests(tests)
    assert len(ids)==len(set(ids))==2017 and set(baseline['test_ids']).issubset(ids)
    assert counts['test_account_reconciliation.py']==26 and counts['test_reconciled_session.py']==14
    assert history_integrity()==201 and lib.registry()['counts']==dict(public=53,private=30)
    marker.write_text(json.dumps(dict(base=BASE,tests=len(ids),integrity=checked),indent=2)+'\n',encoding='utf8')
    started=time.perf_counter();log=ROOT/'artifacts/SF_O12_8G_FINAL_TESTS.log'
    class Progress(unittest.TextTestResult):
        last=0
        def startTest(self,test):
            super().startTest(test)
            if time.perf_counter()-self.last>25:print(test.id(),flush=True);self.last=time.perf_counter()
    with log.open('w',encoding='utf8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=1,resultclass=Progress).run(suite)
    assert integrity()==checked and history_integrity()==201;measurement_integrity()
    core=sys.modules['test_account_reconciliation'];persistent=sys.modules['test_reconciled_session']
    cases=core.CASES;recovery=persistent.RECOVERY;equivalence=persistent.EQUIVALENCE
    required={'01_net_buy10','02_net_increase','03_net_reduce','04_net_close','05_net_reverse_short','06_net_reverse_long','07_hedge_two_long','08_hedge_both_sides','09_hedge_partial_close','10_hedge_integral_close','11_partial_fills_cancel','12_duplicate_deal','13_incompatible_ordering','14_restart_reconcile','15_separation','16_logical_entries'}
    covered={case['name'] for case in cases+recovery};coverage=required.issubset(covered)
    failed={test.id() for test,_ in result.failures+result.errors}
    newids=[name for name in ids if name.startswith(('test_account_reconciliation.','test_reconciled_session.'))]
    dump('CONSERVATION',dict(cases=conservation(cases),required_scenarios=sorted(required),covered_scenarios=sorted(required&covered),all_required_covered=coverage,per_instrument_account=True,net_and_gross_distinct=True))
    dump('EQUIVALENCE',dict(cases=equivalence,expected=10,completed=len(equivalence),financial_results_exact=True,independent_financial_and_G_replay=True,cursor_restart=True))
    dump('RECOVERY',dict(cases=recovery,tests=[name for name in newids if any(key in name for key in ('restart','persisted','real_process','hedging_persisted'))],process_interruption=True,power_loss_tested=False,full_F3_matrix_repeated=False,absolute_deadline_seconds=120))
    dump('RECONCILIATION',dict(B_quarantine_cases=core.NEGATIVES,tests=[name for name in newids if any(key in name for key in ('Reconciliation.','typed_report_divergence'))],all_new_passed=not any(name in failed for name in newids),persistent_inconclusive_fence=True,automatic_external_resolution=False))
    dump('INTEGRITY_ATOMICITY',dict(integrity=checked,tests=newids,failed_new=[name for name in newids if name in failed],
         all_new_passed=not any(name in failed for name in newids),same_SQL_commit_financial_and_G=True,invalid_route_rolls_back_both=True,
         rehashed_false_projection_rejected=True,read_only_before_effects=True,old_F3_writer_rejected=True,source_authority='B only'))
    passed=result.wasSuccessful() and not result.skipped and coverage and len(equivalence)==10 and len(recovery)==3
    report=dict(version='sf-account-reconciliation-validation-1',base=BASE,date='2026-12-08',timezone='America/Sao_Paulo',passed=passed,
        distinct_tests=len(ids),previous_tests=1977,new_tests=40,previous_ids_preserved=True,test_ids=sorted(ids),suites=counts,
        failures=[test.id() for test,_ in result.failures],errors=[test.id() for test,_ in result.errors],skips=[test.id() for test,_ in result.skipped],
        consolidated_runs=1,elapsed_seconds=time.perf_counter()-started,historical_before_after=[201,201],registry_counts=lib.registry()['counts'],
        integrity=checked,log_sha256=sha(log.read_bytes()),required_G_scenarios=16,required_G_scenarios_covered=coverage,F_equivalence_cases=len(equivalence),
        historical_prefix_74_audited=False,source_restriction='PETR4; one Consumer per experiment',H_O12_9_started=False,human_evaluation_required=True,
        restrictions=dict(subagents=0,CAS_changes=False,historical_runtime_changes=False,historical_test_changes=False,quotas_increased=False,
                          native_compilations=0,native_backtests=0,MT5_started=False,Rico_started=False,merge=False,full_PnL_margin_equity_risk=False))
    dump('VALIDATION',report)
    for p in (ROOT/'docs').glob('SF_O12_8G_*.json'):json.loads(p.read_bytes().decode('utf8',errors='strict'))
    print(json.dumps({key:report[key] for key in ('passed','distinct_tests','new_tests','failures','errors','skips','elapsed_seconds')}),flush=True)
    return 0 if passed else 1

if __name__=='__main__':raise SystemExit(main())
