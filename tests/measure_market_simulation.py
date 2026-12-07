"""Small C sequences and blocked capacity, no historical scale benchmark."""
from pathlib import Path
import sys,json,tracemalloc
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_market_simulation import fixture,quote,request,policy,c


def main():
    tracemalloc.start()
    model,_,tape,source,ins=fixture(count=2,q=lambda i:quote(i,ask_quantity='10'))
    one=request((ins[0],),key='one',sequence=1)
    two=request((ins[1],),key='two',sequence=2)
    results=(model.run(one,tape),model.run(two,tape),model.run(one,tape))
    assert [r.status for r in results]==['simulated','simulated','idempotent']
    assert model.states[0].executed==10 and model.states[1].executed==0
    assert sum(p.consumed for p in model.pools)==10
    pairs=((one,tape),(two,tape),(one,tape))
    replay=c.replay(source,pairs,expected=results,opt_in=True)
    assert replay['verified'],replay['reason']
    cumulative=dict(model.creation_cost)['work']+sum(dict(r.cost)['work'] for r in results)
    assert replay['work']==cumulative<=2000000
    ioc,ri,ti,si,_=fixture(fill='IOC',p=policy(slippage='adverse_ticks',slippage_ticks=1),q=lambda i:quote(i,ask_quantity='4'))
    partial=ioc.run(ri,ti);assert partial.status=='simulated',partial.reason
    assert (partial.states[0].executed,partial.states[0].cancelled)==(4,6)
    assert str(partial.states[0].average_price)=='10.15'
    ir=c.replay(si,((ri,ti),),expected=(partial,),opt_in=True);assert ir['verified'],ir['reason']
    blocked,rb,tb,_,_=fixture(count=2,fill='IOC',q=lambda i:quote(i,ask_quantity='15'))
    previous=blocked._head;failed=blocked.run(rb,tb)
    assert failed.status=='blocked' and blocked._head is previous and not blocked.pools
    _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    rows=[dict(case='first_FOK',cost=dict(results[0].cost)),dict(case='second_FOK_same_pool',cost=dict(results[1].cost)),
          dict(case='idempotent',cost=dict(results[2].cost)),dict(case='IOC_partial_slippage',cost=dict(partial.cost))]
    for row in rows:
        x=row['cost'];assert x['work']<=2000000 and x['entries']<=100000 and x['evidence_bytes']<=1048576 and x['evidence_references']<=4096
    costs=dict(version='sf-market-simulation-cost-1',small_fixtures_only=True,scale_benchmark=False,
        creation=dict(model.creation_cost),operations=rows,cumulative_work=cumulative,replay_work=replay['work'],
        ioc_creation=dict(ioc.creation_cost),ioc_replay_work=ir['work'],
        blocked_two_IOC=dict(status=failed.status,reason=failed.reason,attempted_cost=dict(failed.cost),published=False),
        tracemalloc_peak_bytes=peak,rss_equivalence=False,historical_benchmarks_repeated=False,
        ceilings=dict(work=2000000,entries=100000,evidence_bytes=1048576,references=4096,records=256))
    evidence=dict(version='sf-market-simulation-replay-1',verified=True,diagnostic_only=True,persistent_restoration=False,
        model=c.VERSION,bridge=c.BRIDGE_VERSION,source_intentions=[i.identity for i in model.intentions],
        original_requests_and_tapes=c.events.plain(pairs),results=c.events.plain(results),states=c.events.plain(model.states),
        pools=c.events.plain(model.pools),replay_work=replay['work'],
        partial_case=dict(request=c.events.plain(ri),tape=c.events.plain(ti),result=c.events.plain(partial),replay_verified=ir['verified']),
        real_execution=False,ohlc_model=False,financial_costs=None)
    for suffix,value in [('COST',costs),('REPLAY',evidence)]:
        (ROOT/f'docs/SF_O12_8C_{suffix}.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:costs[k] for k in ('creation','operations','cumulative_work','replay_work','ioc_replay_work','blocked_two_IOC','tracemalloc_peak_bytes')}))


if __name__=='__main__':main()
