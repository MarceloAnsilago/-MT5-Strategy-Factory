"""E capacity gate only; not a validity/cancellation runtime or public API.

Use the approved D.1 candidate path and unchanged B transitions. The diagnostic
deliberately omits the future E policy/revision overhead, so success is not E
admission and failure is already a blocking lower bound for this path.
"""
from pathlib import Path
import sys
import json
from dataclasses import dataclass, replace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from test_pending_incremental import setup, n, p


@dataclass(frozen=True)
class ProbeCommand:
    key: str
    at: str
    kind: str
    targets: tuple


def probe():
    model, admission, tape, source, ins = setup('stop_limit', 2, 'IOC')
    admitted = model.admit(admission, tape)
    assert admitted.status == 'admitted', admitted.reason
    activated, evaluation, tape = p.evaluate(model, ins[0], tape.rows, 1000,
        bid='12.95', ask='13', ask_quantity='20', ask_liquidity='activation')
    assert activated.status == 'activated', activated.reason
    old_head, old_seal = model._head, model._seal
    budget = model._budget()
    command = ProbeCommand('E-capacity-cancel', evaluation.as_of, 'cancel_confirmed',
                           tuple(i.identity for i in ins))
    stage = 'entry'
    candidate = None
    try:
        model._resident(budget, old_head)
        assert model._integrity(budget, old_head) == old_seal
        n.c._charge(budget, command)
        context = model._context(budget)
        execution = n.events.digest(n.events.plain((command, context)))
        books, emitted = [], []
        for ids, prior in old_head.lifecycle_books:
            rows = []
            for identity in ids:
                intent = next(i for i in model._intents if i.identity == identity)
                order = next(o for o in model.orders if o.intent == identity)
                state = prior.state(identity)
                for offset, kind in enumerate(('propose_cancel', 'cancel_started', 'cancel_confirmed'), 1):
                    event = model._event(intent, order, kind, state.last_sequence + offset,
                        command.at, execution,
                        quantity=state.remaining if kind == 'cancel_confirmed' else None,
                        reason='explicit synthetic cancellation')
                    # D only classifies propose/confirmed as cancel. Explicitly
                    # give cancel_started the same identified cancellation pair.
                    if kind == 'propose_cancel':
                        cancel_request, cancel_attempt = event.request, event.attempt
                    event = replace(event, request=cancel_request, attempt=cancel_attempt)
                    rows.append(event)
            stage = 'incremental_B_extension'
            book, new, roots = model._bridge_pending(ids, prior, rows, execution, budget)
            books.append((ids, book)); emitted.extend(new)
        states = tuple(s for _, book in books for s in book.states)
        assert all(s.execution == 'cancelled' and s.executed == 0 and
                   s.cancelled == 10 and s.remaining == 0 for s in states)
        candidate = states
        result = n.d.Result('cancelled', 'capacity probe only', identity=execution,
            causal_context=context, events=tuple(emitted), states=states)
        stage = 'joint_publication'
        model._commit(command, old_head.prefix, old_head.watermark, result,
            old_head.orders, old_head.pools, tuple(books), budget)
        status, reason = 'completed_lower_bound', ''
    except n.events.EvaluationLimitError as exc:
        status, reason = 'blocked', str(exc)
    unchanged = model._head is old_head and model._seal == old_seal
    if status == 'blocked':
        assert unchanged
        assert model.states == activated.states and model.pools == old_head.pools
    return dict(version='sf-order-validity-capacity-probe-1',
        scenario='two_activated_stop_limit_explicit_cancellation', status=status, reason=reason,
        stage=stage, cost=dict(n.c._cost(budget)), creation=dict(model.creation_cost),
        admission=dict(admitted.cost), activation=dict(activated.cost), prior_head_preserved=unchanged,
        prior_states=n.events.plain(activated.states),
        candidate_states=n.events.plain(candidate),
        retained_states=n.events.plain(model.states),
        limits=dict(entries=100000, evidence_bytes=1048576, work=2000000),
        omitted_E_overhead=['validity policies', 'revisions', 'command audit', 'replacement links'],
        public_E_runtime=False)


if __name__ == '__main__':
    result = probe()
    (ROOT / 'docs/SF_O12_8E_CAPACITY.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: result[k] for k in ('status', 'reason', 'stage', 'cost', 'prior_head_preserved')}))
