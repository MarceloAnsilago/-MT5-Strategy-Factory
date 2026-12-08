"""E.5 explicit amendment policy on the B applicator; historical B is unchanged.

Synthetic accepted events tagged with this policy confirm identified revisions.
B.Book.apply, event admission/linkage, audit construction, fill evolution and all
quantity invariants remain the authority. No alternative financial state machine.
"""
from copy import copy
from dataclasses import dataclass, replace
from . import operational_evidence_v1 as e
b,events=e.b,e.events
VERSION='sf-B-revision-policy-1'

@dataclass(frozen=True)
class Revision:
    intent: str
    number: int
    request: str
    previous: str
    quantity: object
    prices: tuple
    requested_at: str
    confirmed_at: str
    sequence: int
    event_id: str
    evidence: tuple
    version: str=VERSION

    @property
    def identity(self):return events.digest(events.plain(self))


def evolve(book,state,event,intent):
    revisions=book._revision_log
    revision=next((r for r in revisions if r.event_id==event.event_id),None)
    if revision is None:return b.Book._evolve(book,state,event,intent)
    if (revision.version!=VERSION or event.kind!='accepted' or event.reason!=VERSION+':'+revision.identity
        or event.intent!=revision.intent or event.sequence!=revision.sequence or state.identity!=revision.previous
        or state.execution in b.TERMINAL or state.reconciliation!='clear'):
        raise ValueError('invalid B revision confirmation')
    q=revision.quantity
    normalized=e.d.intents.normalize(q.original,intent.metadata,intent.quantity.unit,q.policy)
    if normalized!=q or q.normalized<state.executed or event.quantity!=q.normalized:
        raise ValueError('revision quantity below executed or metadata mismatch')
    if state.cancelled or state.expired:raise ValueError('cannot revise terminated quantities')
    return replace(state,requested=q.original,authorized=q.normalized,accepted=q.normalized,
                   remaining=q.normalized-state.executed,
                   execution='filled' if q.normalized==state.executed else 'partial' if state.executed else state.execution)


def invariants(book,state,budget):
    original=next(i for i in book._intents if i.identity==state.intent)
    revisions=[r for r in book._revision_log if r.intent==state.intent and r.sequence<=state.last_sequence]
    if revisions:
        effective=replace(original,quantity=revisions[-1].quantity)
        view=copy(book)
        view._intents=tuple(effective if i.identity==state.intent else i for i in book._intents)
        return b.Book._invariants(view,state,budget)
    return b.Book._invariants(book,state,budget)


def integrity(book,head,budget):
    original=e.Bridge._integrity(book,head,budget)
    return e.stream((VERSION,book._revision_log,original),budget)[0]


def resident(book,budget,head):
    e.n.Bridge._resident(book,budget,head)
    count=(len(head.states)+1+len(book._fixtures[0].rows)+2*len(head.audits)
           +sum(len(s.fills) for s in head.states)+len(book.extensions)
           +sum(len(x.fixture.rows) for x in book.extensions)+len(book._revision_log))
    if count>book._limits[0]:raise events.EvaluationLimitError('B revision retained records')
    b._charge(budget,book._revision_log)
    budget.charge(entries=64*len(book._revision_log))
    budget.references+=len(book._revision_log)
    if budget.references>4096:raise events.EvaluationLimitError('B revision references')
