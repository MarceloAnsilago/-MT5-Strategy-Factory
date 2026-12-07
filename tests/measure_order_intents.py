"""Small representative cost/replay evidence, never a scale benchmark."""
from pathlib import Path
import json, sys, tracemalloc
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_order_intents import fixture,spec,o,t,m
import test_event_consumption as f
import test_operational_transitions as c


def main():
    rows=[]
    tracemalloc.start()
    b,d,md=fixture();result=b.publish(d,(spec(md),));assert result.status=='created'
    rows.append(dict(case='market',status=result.status,cost=dict(result.cost)))
    duplicate=b.publish(d,(spec(md),));assert duplicate.status=='idempotent'
    rows.append(dict(case='idempotent',status=duplicate.status,cost=dict(duplicate.cost)))
    req=f.cross();definition=c.lifecycle(req)
    def build():
        book,decision,meta=fixture(req=req,definition=definition)
        early=c.decision(c.at(req,'2026-01-05T09:10:00Z'))
        specifications=(spec(meta,key='independent-a',order_type='stop',prices=(('activation',t.Slot('signal','SignalHigh')),)),
                        spec(meta,key='independent-b',order_type='stop',prices=(('activation',t.Slot('signal','SignalHigh')),)))
        first=book.publish(early,specifications);assert first.status=='created',first
        second=book.publish(decision,(spec(meta,key='replacement-context',side='sell',order_type='limit',
                                          prices=(('limit',t.Slot('signal','SignalLow')),)),))
        assert second.status=='created',second
        return book,(first,second)
    one,results=build();two,replayed=build()
    assert one.intents==two.intents and one.state==two.state and one.receipts==two.receipts and one.records==two.records
    for n,result in enumerate(results):rows.append(dict(case='sequence-'+str(n+1),status=result.status,cost=dict(result.cost)))
    _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    for row in rows:
        cost=row['cost'];assert cost['work']<=2000000 and cost['entries']<=100000 and cost['evidence_bytes']<=1048576
    total=sum(dict(r.cost)['work'] for r in replayed)
    assert total<=2000000
    cost=dict(version='sf-order-intents-cost-1',small_fixtures_only=True,scale_benchmark=False,
              rows=rows,sequence_cumulative_work=sum(dict(r.cost)['work'] for r in results),
              replay_cumulative_work=total,tracemalloc_peak_bytes=peak,rss_equivalence=False,
              prior_measurements_repeated=False,retained=dict(intents=len(one.intents),events=len(one.events),
                  records=len(one.records),transitions=len(one.receipts)),
              ceilings=dict(work=2000000,entries=100000,evidence_bytes=1048576,references=4096,combined_records=256))
    replay=dict(version='sf-order-intents-replay-1',verified=True,diagnostic_only=True,persistent_restoration=False,
                full_causal_reconstruction=True,state_identity=one.state.identity,
                transition_identities=[r.identity for r in one.receipts],intents=o.events.plain(one.intents),
                financial_effects=[],replay_work=total)
    for name,value in [('COST',cost),('REPLAY',replay)]:
        (ROOT/f'docs/SF_O12_8A_{name}.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(cost))


if __name__=='__main__':main()
