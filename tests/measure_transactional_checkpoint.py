"""F.3 fixed small fixture; no growth curve or historical benchmark repetition."""
from pathlib import Path
import hashlib,json,time
from strategy_factory import transactional_checkpoint_v1 as t
from test_transactional_checkpoint import KW,reopen
from measure_operational_evidence import retained_python_bytes
import test_order_validity as e
ROOT=Path(__file__).resolve().parents[1]
def run():
    path=ROOT/'artifacts/sf_o12_8f3_reference'
    if path.exists():raise RuntimeError('reference already measured; do not silently overwrite')
    h=e.setup('limit');h.request(quantity='12');h.confirm()
    started=time.perf_counter();s=t.Session.create(h.src,path,**KW);creation=time.perf_counter()-started
    points=[]
    for n,op in enumerate(h.ops):
        start=time.perf_counter();before=s.cumulative_work
        s.apply(*op,request_id='op'+str(n),expected_checkpoint=s.checkpoint.root)
        points.append(dict(operation=n+1,seconds=time.perf_counter()-start,transaction_work=s.cumulative_work-before,persistence=s.last_persistence_cost))
    anchor=s.anchor;before=s.cumulative_work;s.close();start=time.perf_counter();s=reopen(path,trusted_anchor=anchor)
    resumed=dict(seconds=time.perf_counter()-start,work=s.cumulative_work-before)
    cp=s.checkpoint;c=s.begin_audit(request_id='begin');c=s.advance_audit(c,request_id='advance1')
    cursor=c;anchor=s.anchor;s.close();s=reopen(path,trusted_anchor=anchor);assert s._inner.store.audit_cursor==cursor
    while not c.complete:c=s.advance_audit(c,request_id='advance'+str(len(c.verified)))
    view=s.audit_view(c,request_id='audit-view');assert view['verified'] and s.checkpoint==cp
    a=s.anchor;inventory={}
    for p in path.rglob('*'):
        if p.is_file():raw=p.read_bytes();inventory[p.relative_to(path).as_posix()]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    return dict(directory=path.relative_to(ROOT).as_posix(),creation_seconds=creation,points=points,resume=resumed,
                operational_work=a.operational_work,audit_work=a.audit_work,combined_work=a.combined_work,
                physical_bytes=t.physical(path),resident_python_bytes=retained_python_bytes(s),files=inventory,
                cursor_restart_verified=True,independent_audit_verified=view['verified'],pending=view['pending'],
                synchronous='FULL',journal='DELETE',power_loss_tested=False,
                scope='three operations; full publication duration includes engine, fsync and SQL commits; no controlled speed comparison')
if __name__=='__main__':
    result=run();(ROOT/'docs/SF_O12_8F3_MEASUREMENTS.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:result[k] for k in ('operational_work','audit_work','combined_work','physical_bytes','resident_python_bytes')}))
