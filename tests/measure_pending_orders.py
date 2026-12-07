"""Small O12.8D measurements, including explicit inherited capacity barriers."""
from pathlib import Path
import json, sys, tracemalloc
from dataclasses import replace
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from test_pending_orders import fixture, evaluate, source, a, f, d


def scenario(kind='stop', fill='FOK', quantities='20'):
    model, admission, tape, src, ins = fixture(kind, fill=fill)
    admitted = model.admit(admission, tape)
    assert admitted.status == 'admitted', admitted.reason
    operations, results = [(admission, tape)], [admitted]
    if kind in ('stop', 'stop_limit'):
        activation, command, tape = evaluate(model, ins[0], tape.rows, 1000, bid='12.95', ask='13')
        assert activation.status == 'activated', activation.reason
        operations.append((command, tape)); results.append(activation)
        ms = 2000
    else:
        ms = 1000
    ask = '11' if kind == 'stop_limit' else '9' if kind == 'limit' else '14'
    bid = str(d.Decimal(ask)-d.Decimal('.05'))
    executed, command, tape = evaluate(model, ins[0], tape.rows, ms, bid=bid, ask=ask, ask_quantity=quantities)
    assert executed.status == 'evaluated', executed.reason
    operations.append((command, tape)); results.append(executed)
    retry = model.evaluate(command, tape)
    assert retry.status == 'idempotent'
    operations.append((command, tape)); results.append(retry)
    replay = d.replay(src, tuple(operations), expected=tuple(results), opt_in=True)
    assert replay['verified'], replay.get('reason')
    cumulative = dict(model.creation_cost)['work'] + sum(dict(r.cost)['work'] for r in results)
    assert replay['work'] == cumulative <= 2000000
    for result in results:
        cost = dict(result.cost)
        assert cost['work'] <= 2000000 and cost['entries'] <= 100000
        assert cost['evidence_bytes'] <= 1048576 and cost['evidence_references'] <= 4096
    return dict(kind=kind, fill=fill, creation=dict(model.creation_cost),
        operations=[dict(status=r.status, reason=r.reason, cost=dict(r.cost)) for r in results],
        cumulative_work=cumulative, replay_work=replay['work'], states=d.events.plain(model.states),
        pools=d.events.plain(model.pools)), dict(operations=d.events.plain(tuple(operations)),
        results=d.events.plain(tuple(results)), states=d.events.plain(model.states),
        pools=d.events.plain(model.pools), verified=True, work=replay['work'])


def mixed_source():
    book, decision, md = a.fixture()
    specs = (a.spec(md, key='market'), a.spec(md, key='stop', order_type='stop',
             prices=(('activation', a.m.Literal(13, 'price', 'PETR4')),)))
    result = book.publish(decision, specs)
    assert result.status == 'created'
    return d.b.IntentSource(book._engine.definition, book._engine.consumer, (md,), ((decision, specs),)), result.intents


def main():
    tracemalloc.start()
    costs, evidence = [], []
    for kind, fill, quantity in (('stop', 'FOK', '20'), ('stop_limit', 'FOK', '20'),
                                 ('limit', 'IOC', '4')):
        cost, replay = scenario(kind, fill, quantity)
        costs.append(cost); evidence.append(replay)
    model, admission, tape, _, ins = fixture('limit', count=2, fill='IOC')
    admitted = model.admit(admission, tape)
    assert admitted.status == 'admitted', admitted.reason
    head = model._head
    blocked, _, _ = evaluate(model, ins[0], tape.rows, 1000, bid='8.95', ask='9', ask_quantity='15')
    assert blocked.status == 'blocked' and model._head is head and not model.pools
    blocked_case = dict(status=blocked.status, reason=blocked.reason, attempted_cost=dict(blocked.cost),
                        published=False, admission_cost=dict(admitted.cost))
    mixed = mixed_source()
    m, admission, tape, _, ins = fixture(src=mixed)
    admitted = m.admit(admission, tape)
    assert admitted.status == 'admitted', admitted.reason
    first, _, tape1 = evaluate(m, ins[0], tape.rows, 1000, bid='12.95', ask='13', ask_quantity='10', ask_liquidity='shared')
    mixed_case = dict(admission_status=admitted.status, first_status=first.status, first_reason=first.reason,
                      first_cost=dict(first.cost), first_states=d.events.plain(m.states))
    if first.status == 'evaluated':
        previous = m._head
        second, _, _ = evaluate(m, ins[0], tape1.rows, 2000, bid='12.95', ask='13', ask_quantity='10', ask_liquidity='shared')
        mixed_case.update(second_status=second.status, second_reason=second.reason, second_cost=dict(second.cost),
                          states=d.events.plain(m.states), pools=d.events.plain(m.pools))
        assert sum(p.consumed for p in m.pools) == 10
        if second.status == 'blocked': assert m._head is previous
        else:
            assert second.status == 'evaluated'
            assert next(s for s in m.states if s.intent == ins[1].identity).executed == 0
    else:
        assert first.status == 'blocked' and not m.pools
    _, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    out = dict(version='sf-pending-cost-1', small_fixtures_only=True, scale_benchmark=False,
        ceilings=dict(records=256, entries=100000, work=2000000, evidence_bytes=1048576, references=4096),
        cases=costs, blocked_two_IOC=blocked_case, mixed_market_pending=mixed_case,
        inherited_C_bottleneck=dict(attempted_entries=106132, limit=100000,
            cause='duplicated source material in lifecycle books', pending_before_O12_8_consolidation=True),
        tracemalloc_peak_bytes=peak, rss_equivalence=False, historical_benchmarks_repeated=False)
    replay = dict(version='sf-pending-replay-1', verified=True, cases=evidence, real_execution=False,
        persistent_restoration=False, ohlc_model=False, financial_costs=None)
    for suffix, value in (('COST', out), ('REPLAY', replay)):
        (ROOT/f'docs/SF_O12_8D_{suffix}.json').write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps(dict(cases=[dict(kind=x['kind'], work=x['cumulative_work'],
        entries=[r['cost']['entries'] for r in x['operations']]) for x in costs],
        blocked_two_IOC=blocked_case, mixed={k:v for k,v in mixed_case.items() if 'states' not in k and k!='pools'},
        peak=peak)))


if __name__ == '__main__': main()
