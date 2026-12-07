"""Opt-in synthetic order lifecycle. No transport, market model or fill generation.

Intent admission reconstructs the frozen A source. Event admission resolves an
exact row in a pinned, explicitly synthetic fixture. All publication is volatile.
"""
from dataclasses import dataclass, replace
from decimal import Decimal, Context, localcontext, ROUND_HALF_EVEN, ROUND_HALF_UP
from . import order_intents_v1 as intents

events = intents.events
memory = intents.memory
VERSION = 'sf-order-lifecycle-1'
FIXTURE_VERSION = 'sf-order-event-fixture-1'
KINDS = ('propose_send', 'request_started', 'ack', 'accepted', 'pending', 'activated',
         'fill', 'intent_rejected', 'request_rejected', 'order_rejected',
         'propose_cancel', 'cancel_started', 'cancel_confirmed', 'cancel_rejected',
         'expired', 'communication_failure', 'no_response', 'unknown', 'correction')
TERMINAL = ('filled', 'locally_rejected', 'rejected', 'cancelled', 'expired')


@dataclass(frozen=True)
class Policy:
    ordering: str
    late: str
    terminal: str
    corrections: str
    average_rounding: str
    version: str = VERSION

    def __post_init__(self):
        if (self.version, self.ordering, self.late, self.terminal, self.corrections) != (
                VERSION, 'contiguous_sequence', 'quarantine', 'quarantine', 'block'):
            raise ValueError('explicit supported causal policies required')
        if self.average_rounding not in ('half_even', 'half_up'):
            raise ValueError('explicit weighted-average rounding required')


@dataclass(frozen=True)
class IntentSource:
    definition: object
    consumer: object
    metadata: tuple
    batches: tuple  # (original C Decision, original tuple of A Spec)


@dataclass(frozen=True)
class Event:
    event_id: str
    intent: str
    local_order: str
    strategy: str
    instance: str
    instrument: str
    metadata: str
    kind: str
    occurred_at: str
    available_at: str
    sequence: int | None
    request: str | None = None
    attempt: str | None = None
    venue_order: str | None = None
    fill_id: str | None = None
    quantity: Decimal | None = None
    unit: str | None = None
    price: Decimal | None = None
    reason: str | None = None
    correction_of: str | None = None
    source: str = ''
    provenance: str = ''
    origin: str = 'synthetic_fixture'
    evidence: str = ''
    version: str = VERSION


def _schema(event):
    if type(event) is not Event: raise ValueError('typed synthetic event required')
    for name in ('event_id','intent','local_order','strategy','instance','instrument','metadata',
                 'kind','occurred_at','available_at','source','provenance'):
        events.identifier(getattr(event,name))
    for name in ('request','attempt','venue_order','fill_id','unit','reason','correction_of'):
        value = getattr(event,name)
        if value is not None: events.identifier(value)
    if event.version != VERSION or event.origin != 'synthetic_fixture' or event.kind not in KINDS:
        raise ValueError('unsupported event version/origin/type')
    if event.sequence is not None and (type(event.sequence) is not int or not 1 <= event.sequence <= 100000):
        raise ValueError('bounded positive sequence required')
    for name in ('quantity','price'):
        value = getattr(event,name)
        if value is not None and type(value) is not Decimal: raise ValueError('explicit Decimal event number required')
        if value is not None: intents.decimal(value)


def _event_proof(event):
    return events.digest((FIXTURE_VERSION, events.plain(replace(event,evidence=''))))


@dataclass(frozen=True)
class Fixture:
    name: str
    provenance: str
    rows: tuple
    version: str = FIXTURE_VERSION

    def __post_init__(self):
        events.identifier(self.name); events.identifier(self.provenance)
        if self.version != FIXTURE_VERSION or type(self.rows) is not tuple or not 1 <= len(self.rows) <= 128:
            raise ValueError('bounded explicit fixture required')
        ids=set()
        for row in self.rows:
            _schema(row)
            if row.source != self.name or row.provenance != self.provenance or row.evidence != _event_proof(row):
                raise ValueError('fixture row evidence mismatch')
            if row.event_id in ids: raise ValueError('fixture event identity collision')
            ids.add(row.event_id)

    @property
    def identity(self): return events.digest(events.plain(self))


def fixture(name, provenance, rows):
    """Seal declarations only. This does not create fills or assert market truth."""
    if type(rows) is not tuple or not 1 <= len(rows) <= 128: raise ValueError('bounded declared rows required')
    sealed=[]
    for row in rows:
        if type(row) is not Event: raise ValueError('typed event row required')
        row=replace(row,source=name,provenance=provenance,evidence='')
        _schema(row)
        sealed.append(replace(row,evidence=_event_proof(row)))
    return Fixture(name,provenance,tuple(sealed))


def order_identity(intent): return events.digest((VERSION,'local-order',intent.identity))


@dataclass(frozen=True)
class Fill:
    identity: str
    event_id: str
    quantity: Decimal
    unit: str
    price: Decimal
    occurred_at: str
    venue_order: str
    source: str
    evidence: str


@dataclass(frozen=True)
class State:
    intent: str
    local_order: str
    execution: str = 'registered'
    submission: str = 'idle'
    cancellation: str = 'none'
    reconciliation: str = 'clear'
    requested: Decimal = Decimal(0)
    authorized: Decimal = Decimal(0)
    accepted: Decimal | None = None
    executed: Decimal = Decimal(0)
    cancelled: Decimal = Decimal(0)
    expired: Decimal = Decimal(0)
    remaining: Decimal = Decimal(0)
    average_price: Decimal | None = None
    fills: tuple = ()
    request: str | None = None
    attempt: str | None = None
    cancel_request: str | None = None
    cancel_attempt: str | None = None
    venue_order: str | None = None
    venue_source: str | None = None
    last_sequence: int = 0
    last_occurrence: str | None = None
    last_availability: str | None = None
    last_delivery: str | None = None
    reason: str | None = None
    version: str = VERSION

    @property
    def identity(self): return events.digest(events.plain(self))


@dataclass(frozen=True)
class Audit:
    event: Event
    delivered_at: str
    disposition: str
    reason: str
    previous: str
    current: str
    fixture: str
    previous_root: str

    @property
    def identity(self): return events.digest(events.plain(self))


@dataclass(frozen=True)
class Result:
    status: str
    reason: str
    state: State | None = None
    audit: Audit | None = None
    cost: tuple = ()


@dataclass(frozen=True)
class Delivery:
    event: Event
    at: str


@dataclass(frozen=True)
class Replay:
    verified: bool
    states: tuple
    results: tuple
    audit_root: str
    work: int
    reason: str


@dataclass(frozen=True)
class _Head:
    states: tuple
    audits: tuple = ()
    root: str = ''


class LifecycleError(ValueError):
    def __init__(self, status, reason, cost=()):
        self.status,self.reason,self.cost=status,reason,cost
        super().__init__(reason)


class _Quarantine(Exception):
    pass


def _cost(b):
    return () if b is None else tuple(sorted(dict(work=b.work,entries=b.entries,
        evidence_bytes=b.bytes,evidence_references=b.references).items()))


def _charge(b, value):
    raw=events.encoded(events.plain(value))
    b.charge(256+(len(raw)+15)//16,64+(len(raw)+511)//512,len(raw))


class Book:
    def __init__(self, source, fixtures, policy, *, opt_in=False, max_records=256,
                 max_work=2000000,max_entries=100000,max_evidence_bytes=1048576):
        if opt_in is not True: raise ValueError('explicit lifecycle opt-in required')
        self._limits=(max_records,max_work,max_entries,max_evidence_bytes)
        self._validate_limits()
        b=self._budget()
        try:
            if type(policy) is not Policy: raise ValueError('explicit typed policy required')
            policy.__post_init__()
            if type(source) is not IntentSource or type(source.batches) is not tuple or not 1 <= len(source.batches) <= 8:
                raise ValueError('bounded reconstructible A source required')
            if type(fixtures) is not tuple or not 1 <= len(fixtures) <= 8 or any(type(x) is not Fixture for x in fixtures):
                raise ValueError('pinned synthetic fixtures required')
            if sum(len(f.rows) for f in fixtures)>128 or len({f.name for f in fixtures})!=len(fixtures):
                raise ValueError('bounded unique fixture sources required')
            for f in fixtures:f.__post_init__()
            self._fixtures=fixtures;self._fixture_ids=tuple(f.identity for f in fixtures)
            self._policy=policy;self._source=source
            _charge(b,(fixtures,policy))
            state_reserve=0
            for pair in source.batches:
                if type(pair) is not tuple or len(pair)!=2 or type(pair[1]) is not tuple or not 1<=len(pair[1])<=8:
                    raise ValueError('bounded original decision/spec pair required')
                state_reserve+=len(pair[1])
            source_records=max_records-len(fixtures)-sum(len(f.rows) for f in fixtures)-state_reserve-2
            if source_records<1: raise events.EvaluationLimitError('combined source/fixture/state records')
            self._intent_book=intents.Book(source.definition,source.consumer,source.metadata,opt_in=True,
                max_records=source_records,max_work=max_work,max_entries=max_entries,max_evidence_bytes=max_evidence_bytes)
            for pair in source.batches:
                if type(pair) is not tuple or len(pair)!=2: raise ValueError('original decision/spec pair required')
                self._intent_book._engine._limits=(source_records,b.limit-b.work,b.max_entries-b.entries,b.max_bytes-b.bytes)
                if min(self._intent_book._engine._limits)<1: raise events.EvaluationLimitError('combined source reservation')
                result=self._intent_book.publish(*pair)
                self._add(b,result.cost)
                if result.status=='blocked': raise events.EvaluationLimitError(result.reason)
                if result.status not in ('created','idempotent'): raise ValueError('A reconstruction: '+result.reason)
            self._intent_book._engine._limits=self._limits
            self._intents=self._intent_book.intents
            if not self._intents: raise ValueError('verified intentions required')
            self._intent_ids=tuple(i.identity for i in self._intents)
            states=tuple(State(i.identity,order_identity(i),requested=i.quantity.original,
                               authorized=i.quantity.normalized,remaining=i.quantity.normalized) for i in self._intents)
            self._head=_Head(states,root=events.digest((VERSION,self._intent_ids,self._fixture_ids,events.plain(policy))))
            self._resident(b,self._head)
            self._seal=self._integrity(self._head,b)
            self.creation_cost=_cost(b);self.last_cost=dict(self.creation_cost)
        except events.EvaluationLimitError as exc: raise LifecycleError('blocked',str(exc),_cost(b)) from exc
        except (ValueError,TypeError,KeyError,AttributeError,memory.DecimalException) as exc:
            raise LifecycleError('rejected',str(exc),_cost(b)) from exc

    def _validate_limits(self):
        for v,maximum in zip(self._limits,(256,2000000,100000,1048576)):
            if type(v) is not int or not 1<=v<=maximum: raise ValueError('lifecycle quota cannot be enlarged')

    def _budget(self):
        self._validate_limits()
        return events.Budget(0,self._limits[1],self._limits[2],self._limits[3])

    @staticmethod
    def _add(b,cost):
        c=dict(cost)
        b.charge(c.get('work',0),c.get('entries',0),c.get('evidence_bytes',0))
        b.references+=c.get('evidence_references',0)
        if b.references>4096: raise events.EvaluationLimitError('combined lifecycle references')

    def _source_material(self):
        head=self._intent_book._head;causal=head.causal;book=causal.book
        return (self._source.definition,self._source.consumer,self._source.metadata,head.intents,head.batches,
                causal.state,causal.receipts,causal.seen,book.records,book.signals,book.events,
                sorted(book._ledger._prefixes.items()),sorted(book._ledger._watermarks.items()))

    def _resident(self,b,head):
        self._validate_limits()
        _charge(b,(self._source_material(),self._fixtures,self._policy,head))
        causal=self._intent_book._head.causal
        # Declared event evidence and admitted audits are both retained/accounted.
        count=(len(causal.book.records)+len(causal.book.events)+len(causal.receipts)+len(causal.state.aliases)+2+
               len(self._intents)+len(self._source.metadata)+len(head.states)+len(self._fixtures)+
               sum(len(f.rows) for f in self._fixtures)+2*len(head.audits)+sum(len(s.fills) for s in head.states)+2)
        if count>self._limits[0]: raise events.EvaluationLimitError('combined retained lifecycle records')
        b.references+=(sum(len(i.evidence)+1 for i in self._intents)+
                       sum(len(r.data.evidence) for r in causal.book.records)+
                       sum(len(r.evidence) for r in causal.receipts)+len(causal.book.events)+len(causal.book.signals)+
                       sum(len(f.rows) for f in self._fixtures)+len(head.audits)+sum(len(s.fills) for s in head.states))
        if b.references>4096: raise events.EvaluationLimitError('combined lifecycle references')
        b.charge(entries=64*count)
        for s in head.states:
            self._invariants(s,b)

    def _invariants(self,s,b):
        intent=next((i for i in self._intents if i.identity==s.intent),None)
        if intent is None or s.local_order!=order_identity(intent): raise ValueError('state intention linkage')
        if (s.requested,s.authorized)!=(intent.quantity.original,intent.quantity.normalized):
            raise ValueError('requested/normalized authorization changed')
        if s.execution not in ('registered','accepted','pending','activated','partial')+TERMINAL:
            raise ValueError('unknown execution state')
        if s.submission not in ('idle','proposed','processing','acknowledged','accepted','rejected','unknown'):
            raise ValueError('unknown submission state')
        if s.cancellation not in ('none','proposed','processing','confirmed','rejected','unknown') or s.reconciliation not in ('clear','required','blocked'):
            raise ValueError('unknown cancellation/reconciliation state')
        with localcontext(Context(prec=160)):
            cap=s.authorized if s.accepted is None else s.accepted
            if not 0<cap<=s.authorized or any(q<0 for q in (s.executed,s.cancelled,s.expired,s.remaining)):
                raise ValueError('invalid lifecycle quantities')
            if s.executed+s.cancelled+s.expired+s.remaining!=cap:
                raise ValueError('lifecycle quantity conservation')
            if sum((f.quantity for f in s.fills),Decimal(0))!=s.executed:
                raise ValueError('fill ledger quantity mismatch')
        if bool(s.fills)!=(s.average_price is not None): raise ValueError('average lacks fill evidence')
        if s.execution=='filled' and (s.remaining or s.executed!=cap): raise ValueError('filled state invariant')
        if s.execution=='partial' and not (0<s.executed<cap and s.remaining>0): raise ValueError('partial state invariant')
        if s.execution in ('cancelled','expired') and s.remaining: raise ValueError('terminal remainder invariant')
        b.charge(32+16*len(s.fills),8+8*len(s.fills))

    def _integrity(self,head,b):
        material=(self._source_material(),self._fixtures,self._policy,head)
        _charge(b,material)
        return events.digest(events.plain(material))

    @property
    def states(self): return self._head.states
    @property
    def intentions(self): return self._intents
    @property
    def audits(self): return self._head.audits
    @property
    def audit_root(self): return self._head.root

    def state(self,intent):
        return next((s for s in self.states if s.intent==intent),None)

    def _admit(self,event,at,b):
        _schema(event)
        events.identifier(event.evidence)
        at=memory.stamp(at)
        source=next((f for f in self._fixtures if f.name==event.source),None)
        if source is None: raise ValueError('unresolved fixture source')
        row=next((r for r in source.rows if r.event_id==event.event_id),None)
        if row is None or row!=event or event.evidence!=_event_proof(event):
            raise ValueError('event identity/content/evidence diverges from pinned fixture')
        intent=next((i for i in self._intents if i.identity==event.intent),None)
        if intent is None: raise ValueError('unlinked intention')
        if (event.local_order,event.strategy,event.instance,event.instrument,event.metadata) != (
                order_identity(intent),intent.consumer.strategy,intent.consumer.instance,intent.instrument,intent.metadata.identity):
            raise ValueError('order/strategy/instance/instrument/metadata mismatch')
        occurrence=memory.stamp(event.occurred_at);availability=memory.stamp(event.available_at)
        if not intent.issued_at<=occurrence<=availability<=at:
            raise ValueError('event occurrence/availability/delivery is not causal')
        for value in (event.request,event.attempt):
            if value is not None and not value.startswith('local:'): raise ValueError('local request/attempt namespace required')
        for value in (event.venue_order,event.fill_id):
            if value is not None and not value.startswith('synthetic:'): raise ValueError('synthetic external identity namespace required')
        if event.unit is not None and event.unit!=intent.quantity.unit: raise ValueError('incompatible event unit')
        if event.quantity is not None:
            if event.quantity<=0 or event.unit is None: raise ValueError('positive quantity with explicit unit required')
            with localcontext(Context(prec=160)):
                if event.kind=='fill' and event.quantity % intent.metadata.step: raise ValueError('off-grid fill quantity')
        if event.price is not None:
            intents.normalize(event.price,intent.metadata,'price','reject')
        _charge(b,event)
        return intent,at,source.identity,occurrence,availability

    def _links(self,s,e):
        if e.venue_order is not None and s.venue_order is not None and (e.venue_order,e.source)!=(s.venue_order,s.venue_source):
            raise ValueError('reported venue order/source diverges from bound identity')
        cancel=(e.kind in ('cancel_started','cancel_confirmed','cancel_rejected') or
                e.kind in ('communication_failure','no_response','unknown') and
                s.cancel_request is not None and (e.request,e.attempt)==(s.cancel_request,s.cancel_attempt))
        expected=(s.cancel_request,s.cancel_attempt) if cancel else (s.request,s.attempt)
        if e.kind not in ('propose_send','propose_cancel','intent_rejected'):
            if expected==(None,None) or (e.request,e.attempt)!=expected: raise ValueError('request/attempt linkage mismatch')
        if e.kind in ('propose_send','propose_cancel'):
            if not e.request or not e.attempt or e.request==e.attempt: raise ValueError('separate explicit local request and attempt required')
            used={v for state in self.states for v in (state.request,state.attempt,state.cancel_request,state.cancel_attempt) if v}
            used.update(v for audit in self.audits for v in (audit.event.request,audit.event.attempt) if v)
            if e.request in used or e.attempt in used: raise ValueError('request/attempt identity already bound')
        if e.kind not in ('propose_send','request_started','ack','accepted','intent_rejected','request_rejected','communication_failure','no_response','unknown'):
            if s.venue_order is None or (e.venue_order,e.source)!=(s.venue_order,s.venue_source):
                raise ValueError('synthetic venue order/source linkage mismatch')
        if e.kind=='accepted':
            if not e.venue_order: raise ValueError('accepted event needs explicit synthetic order ID')
            if any(x.intent!=s.intent and (x.venue_order,x.venue_source)==(e.venue_order,e.source) for x in self.states):
                raise ValueError('synthetic venue order already bound to another intention')

    @staticmethod
    def _fields(e):
        quantity=e.kind in ('accepted','fill','cancel_confirmed','expired')
        if not quantity and (e.quantity is not None or e.unit is not None): raise ValueError('event cannot carry quantity')
        if e.kind!='fill' and (e.price is not None or e.fill_id is not None): raise ValueError('only explicit fill carries execution price/ID')
        if e.kind=='fill' and any(v is None for v in (e.quantity,e.unit,e.price,e.fill_id)):
            raise ValueError('fill needs quantity/unit/price/identity')
        if e.kind in ('cancel_confirmed','expired') and e.quantity is None: raise ValueError('proven terminal quantity required')
        if e.kind in ('intent_rejected','request_rejected','order_rejected','cancel_rejected','communication_failure','no_response','unknown','correction') and not e.reason:
            raise ValueError('explicit rejection/uncertainty/correction reason required')
        if (e.correction_of is not None)!=(e.kind=='correction'): raise ValueError('explicit correction target required')
        if e.kind in ('propose_send','request_started','ack','intent_rejected','request_rejected') and e.venue_order is not None:
            raise ValueError('event does not establish a venue order')
        if e.kind=='intent_rejected' and (e.request is not None or e.attempt is not None):
            raise ValueError('local intention rejection precedes requests')

    def _evolve(self,s,e,intent):
        k=e.kind
        if k=='correction':
            if not any(a.event.event_id==e.correction_of and a.event.intent==e.intent for a in self.audits):
                raise ValueError('unresolved correction target')
            raise _Quarantine('explicit correction requires a future contract')
        if s.reconciliation!='clear': raise _Quarantine('reconciliation remains unresolved; no financial retry')
        if s.execution in TERMINAL: raise _Quarantine('new fact after apparently terminal state')
        if k=='propose_send':
            if (s.execution,s.submission)!=('registered','idle'): raise ValueError('submission proposal forbidden')
            return replace(s,submission='proposed',request=e.request,attempt=e.attempt)
        if k=='intent_rejected':
            if s.submission!='idle' or s.execution!='registered': raise ValueError('local rejection after submission forbidden')
            return replace(s,execution='locally_rejected',reason=e.reason)
        if k=='request_started':
            if s.submission!='proposed': raise ValueError('request start without proposal')
            return replace(s,submission='processing')
        if k=='ack':
            if s.submission!='processing': raise ValueError('ack without processing request')
            return replace(s,submission='acknowledged')
        if k in ('communication_failure','no_response','unknown'):
            if s.cancel_request is not None and (e.request,e.attempt)==(s.cancel_request,s.cancel_attempt):
                if s.cancellation not in ('proposed','processing'): raise ValueError('unknown cancellation without pending request')
                return replace(s,cancellation='unknown',reconciliation='required',reason=e.reason)
            if s.submission not in ('proposed','processing','acknowledged','accepted'):
                raise ValueError('unknown result without a request')
            return replace(s,submission='unknown',reconciliation='required',reason=e.reason)
        if k=='request_rejected':
            if s.submission not in ('proposed','processing','acknowledged') or s.execution!='registered':
                raise ValueError('submission rejection cannot erase acceptance/fills')
            return replace(s,submission='rejected',reason=e.reason)
        if k=='accepted':
            if s.submission not in ('processing','acknowledged') or s.execution!='registered': raise ValueError('acceptance requires processing request')
            q=e.quantity
            if q is not None:
                if q>s.authorized: raise ValueError('accepted quantity exceeds local authorization')
                intents.normalize(q,intent.metadata,intent.quantity.unit,'reject')
            if q is None and e.unit is not None: raise ValueError('unit without accepted quantity')
            return replace(s,execution='accepted',submission='accepted',accepted=q,
                           remaining=q if q is not None else s.authorized,venue_order=e.venue_order,venue_source=e.source)
        if k=='pending':
            if intent.order_type=='market' or s.execution!='accepted': raise ValueError('pending requires a pending-order type and acceptance')
            return replace(s,execution='pending')
        if k=='activated':
            if intent.order_type not in ('stop','stop_limit') or s.execution!='pending': raise ValueError('activation requires pending Stop/Stop Limit')
            return replace(s,execution='activated')
        if k=='order_rejected':
            if s.executed or s.execution not in ('accepted','pending','activated'): raise ValueError('order rejection cannot erase fills')
            return replace(s,execution='rejected',reason=e.reason)
        if k=='propose_cancel':
            if s.execution not in ('accepted','pending','activated','partial') or s.cancellation not in ('none','rejected'):
                raise ValueError('cancellation proposal forbidden')
            return replace(s,cancellation='proposed',cancel_request=e.request,cancel_attempt=e.attempt)
        if k=='cancel_started':
            if s.cancellation!='proposed': raise ValueError('cancellation start without proposal')
            return replace(s,cancellation='processing')
        if k=='cancel_rejected':
            if s.cancellation not in ('proposed','processing'): raise ValueError('cancellation rejection without request')
            return replace(s,cancellation='rejected',reason=e.reason)
        if k=='cancel_confirmed':
            if s.cancellation not in ('proposed','processing'): raise ValueError('cancellation confirmation without request')
            if e.quantity!=s.remaining: raise ValueError('cancellation quantity does not prove remaining amount')
            return replace(s,execution='cancelled',cancellation='confirmed',cancelled=e.quantity,remaining=Decimal(0))
        if k=='expired':
            if s.execution not in ('accepted','pending','activated','partial'): raise ValueError('expiry requires accepted order')
            if e.quantity!=s.remaining: raise ValueError('expiry quantity does not prove remaining amount')
            return replace(s,execution='expired',expired=e.quantity,remaining=Decimal(0))
        if k=='fill':
            if s.execution not in ('accepted','pending','activated','partial'): raise ValueError('fill before acceptance forbidden')
            if intent.order_type in ('stop','stop_limit') and s.execution not in ('activated','partial'):
                raise ValueError('Stop fill requires explicit prior activation')
            with localcontext(Context(prec=160)):
                executed=s.executed+e.quantity
                cap=s.accepted if s.accepted is not None else s.authorized
                if executed+s.cancelled+s.expired>cap: raise ValueError('cumulative fill exceeds authorized/accepted quantity')
                fill=Fill(e.fill_id,e.event_id,e.quantity,e.unit,e.price,memory.stamp(e.occurred_at),e.venue_order,e.source,e.evidence)
                fills=s.fills+(fill,)
                notional=sum((f.quantity*f.price for f in fills),Decimal(0))
                remaining=cap-executed-s.cancelled-s.expired
            rounding={'half_even':ROUND_HALF_EVEN,'half_up':ROUND_HALF_UP}[self._policy.average_rounding]
            with localcontext(Context(prec=34,rounding=rounding)): average=notional/executed
            return replace(s,execution='filled' if remaining==0 else 'partial',executed=executed,
                           remaining=remaining,fills=fills,average_price=average)
        raise ValueError('unsupported lifecycle transition')

    def apply(self,event,*,at):
        b=None
        try:
            b=self._budget();self._resident(b,self._head)
            if self._integrity(self._head,b)!=self._seal: raise ValueError('retained lifecycle/source integrity mismatch')
            intent,at,fixture_id,occurred,available=self._admit(event,at,b)
            s=self.state(intent.identity)
            self._fields(event)
            prior=next((a for a in self.audits if (a.event.source,a.event.event_id)==(event.source,event.event_id)),None)
            if prior is not None:
                if prior.event!=event: raise ValueError('same event identity with divergent content')
                return Result('duplicate','identical event already admitted',s,prior,_cost(b))
            self._links(s,event)
            if event.kind=='fill':
                fill=next((f for state in self.states for f in state.fills if (f.source,f.identity)==(event.source,event.fill_id)),None)
                if fill is not None:
                    if (fill.quantity,fill.unit,fill.price,fill.occurred_at,fill.venue_order)!=(
                            event.quantity,event.unit,event.price,occurred,event.venue_order) or not any(f is fill for f in s.fills):
                        raise ValueError('same fill identity with divergent content/order')
                    return Result('duplicate_fill','fill already accounted; no quantity added',s,cost=_cost(b))
            disposition='applied';reason='synthetic fixture event applied'
            try:
                if event.sequence is None or event.sequence!=s.last_sequence+1:
                    raise _Quarantine('missing, repeated, gapped or out-of-order causal sequence')
                if s.last_occurrence and occurred<s.last_occurrence: raise _Quarantine('late occurrence without sufficient causal order')
                if s.last_availability and available<s.last_availability: raise _Quarantine('out-of-order source availability')
                if s.last_delivery and at<s.last_delivery: raise _Quarantine('out-of-order delivery')
                new=self._evolve(s,event,intent)
                new=replace(new,last_sequence=event.sequence,last_occurrence=occurred,last_availability=available,last_delivery=at)
            except _Quarantine as exc:
                disposition='quarantined';reason=str(exc)
                new=replace(s,reconciliation='blocked' if event.kind=='correction' else 'required',reason=reason)
            audit=Audit(event,at,disposition,reason,s.identity,new.identity,fixture_id,self.audit_root)
            states=tuple(new if old.intent==new.intent else old for old in self.states)
            head=_Head(states,self.audits+(audit,),events.digest((self.audit_root,audit.identity)))
            # Full old/new/temporary reservation before the only publication.
            self._resident(b,head);seal=self._integrity(head,b)
            _charge(b,(audit.identity,head.root,new.identity))
            self._head=head;self._seal=seal
            return Result(disposition,reason,new,audit,_cost(b))
        except events.EvaluationLimitError as exc: return Result('blocked',str(exc),cost=_cost(b))
        except (ValueError,TypeError,KeyError,AttributeError,memory.DecimalException) as exc:
            return Result('rejected',str(exc),cost=_cost(b))
        finally:self.last_cost=dict(_cost(b))


def replay(source,fixtures,policy,deliveries,*,expected=None,opt_in=False,**limits):
    """Rebuild from original A decisions and original delivery order, no sorting."""
    if opt_in is not True: raise ValueError('explicit replay opt-in required')
    if type(deliveries) is not tuple or len(deliveries)>128 or any(type(x) is not Delivery for x in deliveries):
        raise ValueError('bounded original deliveries required')
    maximum=limits.get('max_work',2000000)
    book=None;results=[];used=0
    try:
        book=Book(source,fixtures,policy,opt_in=True,**limits)
        used=dict(book.creation_cost)['work']
        for delivery in deliveries:
            if maximum-used<1: raise events.EvaluationLimitError('cumulative lifecycle replay work')
            book._limits=(book._limits[0],maximum-used,book._limits[2],book._limits[3])
            result=book.apply(delivery.event,at=delivery.at);results.append(result)
            used+=dict(result.cost).get('work',0)
            if result.status=='blocked' or used>maximum: raise events.EvaluationLimitError('cumulative lifecycle replay capacity')
        # Costs change under the shrinking ceiling; semantic results must match.
        semantic=tuple(replace(r,cost=()) for r in results)
        if expected is None: raise ValueError('original admission results required for verified replay')
        if type(expected) is not tuple or any(type(r) is not Result for r in expected) or semantic!=tuple(replace(r,cost=()) for r in expected):
            raise ValueError('replay admission/state/audit mismatch')
        return Replay(True,book.states,tuple(results),book.audit_root,used,'full source-backed deterministic reconstruction')
    except (LifecycleError,events.EvaluationLimitError,ValueError,TypeError) as exc:
        if isinstance(exc,LifecycleError):used+=dict(exc.cost).get('work',0)
        return Replay(False,book.states if book else (),tuple(results),book.audit_root if book else '',used,str(exc))
