"""Two small retained G fixtures; no growth curve, quota change or FULL/OFF claim."""
from pathlib import Path
import hashlib,json,time
from strategy_factory import account_reconciliation_v1 as g,reconciled_session_v1 as r
from test_reconciled_session import KW,market_case,routes_for
from test_account_reconciliation import account
from measure_operational_evidence import retained_python_bytes

ROOT=Path(__file__).resolve().parents[1]
def run(*,final=False):
    base=ROOT/('artifacts/sf_o12_8g_reference_release' if final else 'artifacts/sf_o12_8g_reference')
    if base.exists():raise RuntimeError('reference already exists; never overwrite evidence')
    rows=[]
    for mode in ('netting','hedging'):
        src,cmd,tape,ins,want=market_case();ac=account(mode);path=base/mode
        started=time.perf_counter();s=r.Session.create(src,path,account=ac,market=True,**KW);creation=time.perf_counter()-started
        if mode=='netting':routes=routes_for(ac,want)
        else:
            routes=[]
            for state in want.states:
                i=next(i for i in ins if i.identity==state.intent);pid=g.position_id(ac,i.metadata,i.identity)
                for fill in state.fills:routes.append(g.Route(ac.identity,i.identity,fill.source,fill.identity,'open',pid,'entry'))
            routes=tuple(routes)
        before=s.cumulative_work;started=time.perf_counter();s.apply(cmd,tape,request_id='fill',expected_checkpoint=s.checkpoint.root,routes=routes)
        publication=dict(seconds=time.perf_counter()-started,work=s.cumulative_work-before,G_cost=s.last_G_cost,persistence=s.last_persistence_cost)
        projection=s.projection;anchor=s.anchor;before=s.cumulative_work;s.close();started=time.perf_counter()
        s=r.Session.open(path,account=ac,trusted_anchor=anchor,**KW);resume=dict(seconds=time.perf_counter()-started,work=s.cumulative_work-before,G_load=s.last_G_load_cost,G_verification=s.last_G_verification_cost)
        assert s.projection==projection
        before=s.cumulative_work;started=time.perf_counter();audit=s.audit_reconciliation(request_id='G-audit')
        verification=dict(seconds=time.perf_counter()-started,work=s.cumulative_work-before,verified=audit['verified'])
        assert audit['verified'] and not s.reconcile(g.Report.from_projection(projection),request_id='report')
        cursor=s.begin_audit(request_id='F-begin')
        while not cursor.complete:cursor=s.advance_audit(cursor,request_id='F-advance'+str(len(cursor.verified)))
        assert s.audit_view(cursor,request_id='F-view')['verified']
        exposure=projection.exposure('PETR4');anchor=s.anchor
        inventory={}
        for p in path.rglob('*'):
            if p.is_file():raw=p.read_bytes();inventory[p.relative_to(path).as_posix()]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        rows.append(dict(model=mode,directory=path.relative_to(ROOT).as_posix(),creation_seconds=creation,publication=publication,resume=resume,audit=verification,
                         operational_work=anchor.operational_work,audit_work=anchor.audit_work,combined_work=s.cumulative_work,
                         projection=g.events.plain(projection),exposure=g.events.plain(exposure),physical_bytes=g.t.physical(path),
                         resident_python_bytes=retained_python_bytes(s),files=inventory,
                         source_sha256={name:hashlib.sha256((ROOT/'strategy_factory'/name).read_bytes()).hexdigest() for name in ('account_reconciliation_v1.py','reconciled_session_v1.py')}))
    return dict(version=g.VERSION,fixtures=rows,scope='one financial operation per model, restart, G independent audit and F progressive audit; no extensive curve',synchronous='FULL',journal='DELETE',power_loss_tested=False)

if __name__=='__main__':
    report=run();(ROOT/'docs/SF_O12_8G_MEASUREMENTS.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps([dict(model=row['model'],physical_bytes=row['physical_bytes'],resident_python_bytes=row['resident_python_bytes'],operational_work=row['operational_work'],audit_work=row['audit_work']) for row in report['fixtures']]))
