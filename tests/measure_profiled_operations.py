"""Directed E.4 measurements; one replay of each longest admitted growth prefix."""
from pathlib import Path
from dataclasses import replace
from time import perf_counter
import json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from strategy_factory import profiled_operations_v1 as v
from test_profiled_operations import fundamental
from test_pending_incremental import setup,p,scenario
from test_capacity_lab import experiment as laboratory


def growth(profile):
    _,ad,tape,src,ins=setup()
    m=v.Model(src,profile=profile,opt_in=True);ops=[];rs=[];rows=[]
    for i in range(1,129):
        head,seal=m._owner._head,m._owner._seal
        if i==1:cmd=ad;r=m.admit(cmd,tape)
        else:r,cmd,tape=p.evaluate(m,ins[0],tape.rows,(i-1)*1000)
        if i in (24,32,64,128) or r.status in ('blocked','rejected'):
            rows.append(dict(operation=i,**m.telemetry[-1]))
        if r.status in ('blocked','rejected'):
            assert m._owner._head is head and m._owner._seal==seal
            break
        ops.append((cmd,tape));rs.append(r)
    start=perf_counter();replay=v.replay(src,tuple(ops),expected=tuple(rs),admission=m.admission,opt_in=True)
    assert replay['verified']
    return dict(profile=profile.identity,admitted=len(ops),points=rows,
                cumulative_work=m.cumulative_work,replay=dict(verified=True,work=replay['work'],verification_work=replay['verification_work'],seconds=perf_counter()-start),
                workload='one Stop monitored without activation; not independent orders or fills')


def cases():
    rows=[]
    for profile in (v.profiles.REFERENCE,v.profiles.BALANCED):
        m,src,ops,rs,telemetry=fundamental(profile)
        prefix=len(ops)-(rs[-1].status=='blocked')
        replay=v.replay(src,ops[:prefix],expected=rs[:prefix],admission=m.admission,opt_in=True)
        assert replay['verified']
        segments=m.verify()
        # Resolve every retained operation, without claiming incremental auditing.
        for seg in segments:m.verify(seg)
        if profile==v.profiles.BALANCED:
            old,_,_,expected,_,_=laboratory()
            assert tuple(replace(x,cost=()) for x in rs)==tuple(replace(x,cost=()) for x in expected)
            assert m.states==old.states and m.pools==old.pools
        rows.append(dict(profile=profile.identity,admission=v.events.plain(m.admission),creation=dict(m.creation_cost),
                         status=rs[-1].status,reason=rs[-1].reason,operations=telemetry,cumulative_work=m.cumulative_work,
                         verification_work=m.verification_work,replay=dict(verified=True,work=replay['work'],verification_work=replay['verification_work']),
                         states=v.events.plain(m.states),pools=v.events.plain(m.pools),resolved_segments=len(segments)))
    return rows


def equivalents():
    rows=[]
    for name,kind,count,fill,mixed in (('two_limit_IOC','limit',2,'IOC',False),('market_buy_stop','stop',1,'FOK',True)):
        old,src,ins,ops,expected=scenario(kind,count,fill,mixed)
        m=v.Model(src,profile=v.profiles.BALANCED,opt_in=True)
        rs=tuple(v.apply(m,*op) for op in ops)
        exact=tuple(replace(r,cost=()) for r in rs)==tuple(replace(r,cost=()) for r in expected)
        replay=v.replay(src,ops,expected=rs,admission=m.admission,opt_in=True)
        assert exact and replay['verified'] and m.states==old.states and m.pools==old.pools
        rows.append(dict(name=name,exact_result_identity=True,states=True,pools=True,replay=True,costs=[dict(x.cost) for x in rs]))
    import test_market_simulation as f
    _,cmd,t,src,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
    old=v.e.MarketModel(src,opt_in=True).run(cmd,t)
    m=v.Model(src,profile=v.profiles.BALANCED,opt_in=True,market=True);r=m.run(cmd,t)
    assert replace(r,cost=())==replace(old,cost=())
    assert v.replay(src,((cmd,t),),expected=(r,),admission=m.admission,opt_in=True)['verified']
    rows.append(dict(name='two_market_IOC',exact_result_identity=True,replay=True,cost=dict(r.cost)))
    m,src,ops,rs,_=fundamental(simple=True)
    assert v.replay(src,ops,expected=rs,admission=m.admission,opt_in=True)['verified']
    rows.append(dict(name='E1_joint_cancel',states=v.events.plain(m.states),replay=True,final_cost=dict(rs[-1].cost)))
    return rows


if __name__=='__main__':
    outputs=dict(MEASUREMENTS=cases(),EQUIVALENCE=equivalents(),GROWTH=[growth(x) for x in (v.profiles.REFERENCE,v.profiles.BALANCED)])
    for name,data in outputs.items():
        (ROOT/f'docs/SF_O12_8E4_{name}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(cases=[(x['profile'],x['status'],x['operations'][-1]['operation_cost']) for x in outputs['MEASUREMENTS']],growth=[(x['profile'],x['admitted'],x['replay']) for x in outputs['GROWTH']])))
