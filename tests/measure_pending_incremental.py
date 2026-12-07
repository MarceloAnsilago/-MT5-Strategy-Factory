"""Six small authorized comparisons; no historical scale benchmark."""
from pathlib import Path
import sys,json,tracemalloc
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_pending_incremental import scenario,state_values,event_values,n,p,f


def main():
    old=json.loads((ROOT/'docs/SF_O12_8D_COST.json').read_text(encoding='utf8'))
    costs,evidence,equivalence=[],[],[]
    cases=[('stop',1,'FOK',False),('stop_limit',1,'FOK',False),('limit',1,'IOC',False),
           ('market',2,'IOC',False),('limit',2,'IOC',False),('stop',1,'FOK',True)]
    for kind,count,fill,mixed in cases:
        market=kind=='market'
        name='market_two_IOC' if market else 'mixed_market_stop' if mixed else kind+('_two_IOC' if count==2 else '_individual')
        tracemalloc.start()
        if market:
            _,command,tape,src,ins=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
            model=n.MarketModel(src,opt_in=True)
            results=(model.run(command,tape),);ops=((command,tape),)
        else:
            model,src,ins,ops,results=scenario(kind,count,fill,mixed)
        assert all(r.status not in ('rejected','blocked') for r in results),results[-1].reason
        _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        replay=n.replay(src,ops,expected=results,opt_in=True,market=market)
        assert replay['verified'] and replay['states']==model.states and replay['pools']==model.pools
        costs_list=[dict(model.creation_cost)]+[dict(r.cost) for r in results]
        cumulative=sum(x['work'] for x in costs_list)
        assert replay['work']==cumulative<=2000000
        ceilings=dict(entries=100000,work=2000000,evidence_bytes=1048576,evidence_references=4096)
        maxima={k:max(x[k] for x in costs_list) for k in ceilings}
        assert all(maxima[k]<=v for k,v in ceilings.items())
        books=[book for _,book in model._head.lifecycle_books]
        extensions=sum(len(book.extensions) for book in books)
        references=len(books)+sum(len(book._fixtures[0].rows) for book in books)
        before=(dict(status='blocked',attempted_entries=106132) if market else
                dict(status='blocked',attempted_entries=103134) if count==2 else
                dict(status='blocked',attempted_entries=100027) if mixed else
                next(x for x in old['cases'] if x['kind']==kind))
        costs.append(dict(name=name,before=before,after=dict(status='completed',creation=costs_list[0],
            operations=costs_list[1:],cumulative_work=cumulative,replay_work=replay['work'],maxima=maxima,
            margin={k:v-maxima[k] for k,v in ceilings.items()},cumulative_work_margin=2000000-cumulative,
            python_tracemalloc_peak_bytes=peak,rss_equivalence=False,unique_A_sources=1,
            source_borrow_references=len(books),manifest_extensions=extensions,
            event_index_references=references,duplicate_A_books_avoided=len(books),
            prior_events_reapplied=0,states=n.events.plain(model.states),pools=n.events.plain(model.pools))))
        evidence.append(dict(name=name,operations=n.events.plain(ops),results=n.events.plain(results),
            verified=replay['verified'],work=replay['work'],states=n.events.plain(model.states),
            pools=n.events.plain(model.pools),extensions=n.events.plain(tuple(book.extensions for book in books))))
        if count==1 and not mixed:
            historical=p.d.Model(src,opt_in=True);pairs=[];historical_results=[]
            for (command,tape),actual in zip(ops,results):
                prior=historical.admit(command,tape) if type(command) is p.d.Admission else historical.evaluate(command,tape)
                historical_results.append(prior)
                checks=dict(status=prior.status==actual.status,states=state_values(prior.states)==state_values(actual.states),
                    events=event_values(prior)==event_values(actual),prices=prior.prices==actual.prices,
                    quantities_pools=[(x.pool,x.quantity) for x in prior.consumptions]==[(x.pool,x.quantity) for x in actual.consumptions],
                    activations=[(a.intent,a.stop,a.limit,a.occurred_at,a.available_at) for a in prior.activations]==[
                        (a.intent,a.stop,a.limit,a.occurred_at,a.available_at) for a in actual.activations])
                assert all(checks.values())
                pairs.append(dict(checks=checks,legacy_result=prior.identity,incremental_result=actual.identity,
                    event_identity_pairs=[(a.event_id,z.event_id) for a,z in zip(prior.events,actual.events)],
                    state_identity_pairs=[(a.identity,z.identity) for a,z in zip(prior.states,actual.states)],
                    activation_identity_pairs=[(a.identity,z.identity) for a,z in zip(prior.activations,actual.activations)],
                    fill_identity_pairs=[(a.identity,z.identity) for sa,sz in zip(prior.states,actual.states)
                                         for a,z in zip(sa.fills,sz.fills)],
                    legacy_policy=n.events.plain(command.policy) if type(command) is p.d.Admission else None))
            equivalence.append(dict(name=name,exact_semantics=True,operations=pairs))
            historical_replay=p.d.replay(src,ops,expected=tuple(historical_results),opt_in=True)
            assert historical_replay['verified']
            before_same=dict(creation=dict(historical.creation_cost),operations=[dict(r.cost) for r in historical_results],
                cumulative_work=dict(historical.creation_cost)['work']+sum(dict(r.cost)['work'] for r in historical_results),
                replay_work=historical_replay['work'])
            assert before_same['cumulative_work']==before_same['replay_work']
            costs[-1]['before_same_protocol']=before_same
    for suffix,data in [('COST',dict(cases=costs,scale_extrapolation=False,historical_scale_benchmark_repeated=False)),
                        ('REPLAY',dict(verified=True,cases=evidence)),('EQUIVALENCE',dict(cases=equivalence))]:
        (ROOT/f'docs/SF_O12_8D1_{suffix}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps([dict(name=x['name'],entries=x['after']['maxima']['entries'],
        bytes=x['after']['maxima']['evidence_bytes'],work=x['after']['cumulative_work']) for x in costs]))


if __name__=='__main__':main()
