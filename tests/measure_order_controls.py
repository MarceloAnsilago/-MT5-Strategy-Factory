"""E.2 bounded functional gate. No optimization or historical benchmark."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_order_controls import blocked_scenario,fixture,command,v,n


def main():
    model,source,ops,results,failure=blocked_scenario()
    book=model._head.lifecycle_books[0][1]
    # Exact next private extension before any new B.apply: 24 declared rows,
    # 22 retained audits, 8 extension envelopes, 24 referenced delta rows.
    candidate_count=(len(book.states)+len(book._fixtures)+(len(book._fixtures[0].rows)+2)
        +2*len(book.audits)+sum(len(s.fills) for s in book.states)+(len(book.extensions)+1)
        +sum(len(x.fixture.rows) for x in book.extensions)+2)
    assert candidate_count==103 and failure['candidate_record_reserve']==96
    replay=v.replay(source,ops[:-1],expected=results[:-1],opt_in=True)
    assert replay['verified'] and replay['states']==model.states
    other,_,ops2,results2,failure2=blocked_scenario()
    assert ops2==ops and results2==results and other._seal==model._seal
    segments=model.segments(model._budget())
    assert all(model.resolve(segment,model._budget())==model._head.records[segment.ordinal] for segment in segments)
    positive,tape,src,ins,positive_ops,positive_results=fixture(2)
    for sequence,kind in enumerate(('propose_cancel','cancel_started','cancel_confirmed'),3):
        cmd=command(positive,tape,kind,'simple-'+kind,sequence)
        result=positive.control(cmd,tape)
        assert result.status=='controlled'
        positive_ops.append((cmd,tape));positive_results.append(result)
    positive_replay=v.replay(src,tuple(positive_ops),expected=tuple(positive_results),opt_in=True)
    assert positive_replay['verified']
    cost=dict(version=v.VERSION,status='partial_capacity_blocked',
        scenario='two_activated_stop_limit_cancel_rejected_retry_confirmation',
        limits=dict(records=256,entries=100000,bytes=1048576,work=2000000),
        creation=dict(model.creation_cost),operations=[dict(kind=getattr(cmd,'kind',type(cmd).__name__),status=result.status,
            reason=result.reason,cost=dict(result.cost)) for (cmd,_),result in zip(ops,results)],
        cumulative_attempted_work=dict(model.creation_cost)['work']+sum(dict(r.cost)['work'] for r in results),
        failure=n.events.plain(failure),candidate_bridge_records=candidate_count,
        combined_record_reservation=failure['global_records']+candidate_count,
        confirmations_applied=False,unchanged_head=True,unchanged_seal=True,
        final_states=n.events.plain(model.states),final_pools=n.events.plain(model.pools),
        E1_architecture_used=True,quotas_changed=False)
    replay_doc=dict(verified_admitted_prefix=True,work=replay['work'],
        deterministic_block_reconstruction=True,complete_result_comparison=True,
        operations=n.events.plain(ops),results=n.events.plain(results),
        segments=n.events.plain(segments),published_root=model._seal,
        positive_two_order_cancellation=dict(verified=True,work=positive_replay['work'],
            operations=n.events.plain(positive_ops),results=n.events.plain(positive_results),
            states=n.events.plain(positive.states),pools=n.events.plain(positive.pools)))
    for suffix,data in [('COST',cost),('REPLAY',replay_doc)]:
        (ROOT/f'docs/SF_O12_8E2_{suffix}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(candidate_bridge_records=candidate_count,available=failure['candidate_record_reserve'],
        cumulative_work=cost['cumulative_attempted_work'],positive_replay_work=positive_replay['work'],prefix_replay_work=replay['work'])))


if __name__=='__main__':main()
