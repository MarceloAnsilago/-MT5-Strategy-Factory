"""One small declared multi-order sequence; individual/cumulative/replay costs."""
from pathlib import Path
from decimal import Decimal,localcontext
import json,sys,tracemalloc
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_order_lifecycle import source,row,policy,PREFIX,b


def main():
    tracemalloc.start()
    src,ins=source(count=2);one,two=ins
    rows=tuple(row(one,k,n+1) for n,k in enumerate(PREFIX))
    rows+=(row(one,'fill',5,quantity='4',price='10'),row(one,'fill',6,quantity='3',price='12'),
           row(one,'propose_cancel',7),row(one,'cancel_confirmed',8,quantity='3'),
           row(one,'fill',9,quantity='1',price='13'))
    rows+=tuple(row(two,k,n+1) for n,k in enumerate(PREFIX))
    rows+=(row(two,'no_response',5,reason='synthetic-missing-response'),row(two,'fill',6,quantity='10',price='12'))
    fx=b.fixture('multi-order-declarations','offline-synthetic-no-market-model',rows)
    book=b.Book(src,(fx,),policy(),opt_in=True)
    deliveries=tuple(b.Delivery(e,e.available_at) for e in fx.rows)
    results=tuple(book.apply(d.event,at=d.at) for d in deliveries)
    assert all(r.status in ('applied','quarantined') for r in results)
    duplicate=book.apply(fx.rows[4],at=fx.rows[8].available_at);assert duplicate.status=='duplicate'
    assert book.states[0].executed==7 and book.states[0].cancelled==3 and book.states[0].remaining==0
    assert book.states[1].executed==0 and book.states[1].reconciliation=='required'
    with localcontext() as ctx:
        ctx.prec=34
        assert book.states[0].average_price==Decimal(76)/Decimal(7)
    replay=b.replay(src,(fx,),policy(),deliveries,expected=results,opt_in=True)
    assert replay.verified,replay.reason
    assert replay.states==book.states and replay.audit_root==book.audit_root
    _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    rows_cost=[dict(event=d.event.event_id,kind=d.event.kind,status=r.status,cost=dict(r.cost)) for d,r in zip(deliveries,results)]
    cumulative=dict(book.creation_cost)['work']+sum(dict(r.cost)['work'] for r in results)
    assert cumulative==replay.work<=2000000
    cost=dict(version='sf-order-lifecycle-cost-1',small_fixtures_only=True,scale_benchmark=False,
        creation=dict(book.creation_cost),events=rows_cost,duplicate=dict(duplicate.cost),
        individual_max_work=max(dict(r.cost)['work'] for r in results),
        cumulative_event_work=sum(dict(r.cost)['work'] for r in results),
        cumulative_including_source_reconstruction=cumulative,replay_cumulative_work=replay.work,
        tracemalloc_peak_bytes=peak,rss_equivalence=False,prior_measurements_repeated=False,
        retained=dict(intentions=len(book.intentions),states=len(book.states),audits=len(book.audits),
            fills=sum(len(s.fills) for s in book.states),declared_events=len(fx.rows)),
        ceilings=dict(work=2000000,entries=100000,evidence_bytes=1048576,references=4096,combined_records=256))
    for c in [cost['creation'],cost['duplicate']]+[r['cost'] for r in rows_cost]:
        assert c['work']<=2000000 and c['entries']<=100000 and c['evidence_bytes']<=1048576 and c['evidence_references']<=4096
    evidence=dict(version='sf-order-lifecycle-replay-1',verified=replay.verified,diagnostic_only=True,
        persistent_restoration=False,synthetic_declarations_only=True,market_model=False,
        source_intention_identities=[i.identity for i in ins],fixture_identity=fx.identity,
        policy=b.events.plain(policy()),deliveries=b.events.plain(deliveries),
        admission_results=b.events.plain(results),states=b.events.plain(book.states),audit_root=book.audit_root,
        cumulative_work=replay.work,real_financial_execution=False)
    for suffix,value in [('COST',cost),('REPLAY',evidence)]:
        (ROOT/f'docs/SF_O12_8B_{suffix}.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:cost[k] for k in ('creation','individual_max_work','cumulative_event_work',
        'cumulative_including_source_reconstruction','replay_cumulative_work','retained','tracemalloc_peak_bytes')}))


if __name__=='__main__':main()
