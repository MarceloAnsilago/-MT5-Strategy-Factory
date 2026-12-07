"""Causal synthetic quote model, not a broker or a general trading simulator.

Only FOK/IOC Market requests are supported. Results carry producer evidence;
the frozen B fixture interface is an explicit, checked projection, not the
origin of the model's facts. Every transition is applied by B.Book.
"""
from dataclasses import dataclass,replace
from decimal import Decimal,Context,localcontext
from datetime import timedelta
from . import order_lifecycle_v1 as lifecycle

intents=lifecycle.intents
events=lifecycle.events
memory=lifecycle.memory
VERSION='sf-market-simulation-1'
OBS_VERSION='sf-market-observations-1'
BRIDGE_VERSION='sf-market-lifecycle-projection-1'


@dataclass(frozen=True)
class Observation:
    observation_id:str
    instrument:str
    provider:str
    dataset:str
    revision:str
    observed_at:str
    available_at:str
    sequence:int|None
    sequence_domain:str
    bid:Decimal|None
    ask:Decimal|None
    last:Decimal|None
    bid_quantity:Decimal|None
    ask_quantity:Decimal|None
    bid_liquidity:str|None
    ask_liquidity:str|None
    unit:str
    metadata:str
    market_open:bool|None
    continuous:bool|None
    origin:str
    provenance:str
    source_reference:str
    evidence:str=''
    kind:str='quote'
    version:str=OBS_VERSION

    @property
    def identity(self):return events.digest(events.plain(self))


def _observation_schema(o):
    if type(o) is not Observation:raise ValueError('typed observation required')
    for name in ('observation_id','instrument','provider','dataset','revision','observed_at','available_at',
                 'sequence_domain','unit','metadata','provenance','source_reference'):
        events.identifier(getattr(o,name))
    if o.version!=OBS_VERSION or o.kind!='quote' or o.origin not in ('synthetic','observed','authenticated'):
        raise ValueError('unsupported observation version/kind/origin')
    if o.sequence is not None and (type(o.sequence) is not int or not 0<=o.sequence<=100000):raise ValueError('bounded observation sequence')
    if any(type(v) not in (bool,type(None)) for v in (o.market_open,o.continuous)):raise ValueError('explicit market/data status')
    if memory.stamp(o.observed_at)>memory.stamp(o.available_at):raise ValueError('observation available before occurrence')
    for name in ('bid','ask','last','bid_quantity','ask_quantity'):
        v=getattr(o,name)
        if v is not None:
            if type(v) is not Decimal:raise ValueError('Decimal observation value required')
            intents.decimal(v)
    for v in (o.bid_liquidity,o.ask_liquidity):
        if v is not None:events.identifier(v)


def observation(o):
    """Seal an explicitly supplied quote; never derive Bid/Ask from Last/OHLC."""
    _observation_schema(o)
    return replace(o,evidence=events.digest((OBS_VERSION,events.plain(replace(o,evidence='')))))


@dataclass(frozen=True)
class Tape:
    provider:str
    dataset:str
    revision:str
    coverage_from:str
    coverage_until:str
    rows:tuple
    version:str=OBS_VERSION

    def __post_init__(self):
        for v in (self.provider,self.dataset,self.revision,self.coverage_from,self.coverage_until):events.identifier(v)
        if self.version!=OBS_VERSION or type(self.rows) is not tuple or len(self.rows)>128:raise ValueError('bounded quote tape required')
        if memory.stamp(self.coverage_from)>memory.stamp(self.coverage_until):raise ValueError('coverage bounds')
        ids=set()
        for o in self.rows:
            _observation_schema(o)
            if (o.provider,o.dataset,o.revision)!=(self.provider,self.dataset,self.revision):raise ValueError('tape source mismatch')
            if o.observation_id in ids:raise ValueError('observation ID collision')
            ids.add(o.observation_id)
            if o!=observation(o):raise ValueError('missing/altered observation evidence')
            if not memory.stamp(self.coverage_from)<=memory.stamp(o.available_at)<=memory.stamp(self.coverage_until):
                raise ValueError('observation outside declared coverage')

    def prefix(self,at):
        at=memory.stamp(at)
        return (self.version,self.provider,self.dataset,self.revision,memory.stamp(self.coverage_from),
                min(memory.stamp(self.coverage_until),at),tuple(o for o in self.rows if memory.stamp(o.available_at)<=at))


@dataclass(frozen=True)
class Policy:
    latency_ms:int
    max_age_ms:int
    selection:str
    same_timestamp:str
    competition:str
    slippage:str
    slippage_ticks:int
    price_normalization:str
    costs:str
    version:str=VERSION

    def __post_init__(self):
        if self.version!=VERSION or self.selection!='first_eligible_at_delivery' or self.same_timestamp!='sequence_or_block':
            raise ValueError('explicit causal selection policy required')
        if self.competition not in ('unique_priority','reject_conflict'):raise ValueError('explicit competition policy required')
        for v,maximum in ((self.latency_ms,60000),(self.max_age_ms,60000),(self.slippage_ticks,1000)):
            if type(v) is not int or not 0<=v<=maximum:raise ValueError('bounded latency/age/slippage required')
        if self.slippage not in ('synthetic_zero','adverse_ticks') or self.slippage=='synthetic_zero' and self.slippage_ticks!=0:
            raise ValueError('explicit slippage policy required')
        if self.price_normalization!='reject' or self.costs!='unavailable':raise ValueError('no implicit price normalization or financial costs')


@dataclass(frozen=True)
class Ticket:
    intent:str
    fill_policy:str
    priority:int|None


@dataclass(frozen=True)
class Request:
    key:str
    submitted_at:str
    as_of:str
    sequence:int|None
    sequence_domain:str
    tickets:tuple
    policy:Policy


@dataclass(frozen=True)
class Price:
    reference:object
    bid:Decimal|None
    ask:Decimal|None
    spread:Decimal|None
    spread_points:Decimal|None
    spread_ticks:Decimal|None
    base:Decimal
    slippage:Decimal
    simulated:Decimal
    observation:str
    financial_costs:None=None


@dataclass(frozen=True)
class Consumption:
    identity:str
    pool:str
    intent:str
    observation:str
    quantity:Decimal
    unit:str


@dataclass(frozen=True)
class Pool:
    identity:str
    content:str
    capacity:Decimal
    consumed:Decimal


@dataclass(frozen=True)
class Produced:
    event:lifecycle.Event
    execution:str
    observation:str
    consumption:str|None
    origin:str='market_model_simulation'
    producer:str=VERSION
    bridge:str=BRIDGE_VERSION


@dataclass(frozen=True)
class Result:
    status:str
    reason:str
    execution:str=''
    observation:Observation|None=None
    events:tuple=()
    states:tuple=()
    prices:tuple=()
    consumptions:tuple=()
    cost:tuple=()
    origin:str='market_model_simulation'
    causal_context:str=''


@dataclass(frozen=True)
class _Record:
    request:Request
    prefix:str
    result:Result


@dataclass(frozen=True)
class _Head:
    records:tuple=()
    pools:tuple=()
    lifecycle_books:tuple=()  # (intent IDs owned by this execution, frozen B.Book)
    watermark:str|None=None
    prefix:str|None=None


def _cost(b):return lifecycle._cost(b)
def _charge(b,v):return lifecycle._charge(b,v)


class _Outcome(Exception):
    def __init__(self,status,reason):self.status,self.reason=status,reason


class Model:
    def __init__(self,source,*,opt_in=False,max_records=256,max_work=2000000,max_entries=100000,max_evidence_bytes=1048576):
        if opt_in is not True:raise ValueError('explicit market simulation opt-in required')
        self._limits=(max_records,max_work,max_entries,max_evidence_bytes)
        self._source=source;self._head=_Head();self.last_cost={}
        b=self._budget()
        try:
            if type(source) is not lifecycle.IntentSource or type(source.batches) is not tuple or not 1<=len(source.batches)<=8:
                raise ValueError('original reconstructible A/B source required')
            self._a=intents.Book(source.definition,source.consumer,source.metadata,opt_in=True,
                max_records=max_records,max_work=max_work,max_entries=max_entries,max_evidence_bytes=max_evidence_bytes)
            for pair in source.batches:
                if type(pair) is not tuple or len(pair)!=2:raise ValueError('original decision/spec pair required')
                self._a._engine._limits=(max_records,b.limit-b.work,b.max_entries-b.entries,b.max_bytes-b.bytes)
                r=self._a.publish(*pair);self._add(b,r.cost)
                if r.status=='blocked':raise events.EvaluationLimitError(r.reason)
                if r.status not in ('created','idempotent'):raise ValueError(r.reason)
            self._intents=self._a.intents
            if not self._intents:raise ValueError('admitted intentions required')
            self._initial=tuple(lifecycle.State(i.identity,lifecycle.order_identity(i),requested=i.quantity.original,
                authorized=i.quantity.normalized,remaining=i.quantity.normalized) for i in self._intents)
            self._resident(b,self._head);self._seal=self._integrity(b,self._head)
            self.creation_cost=_cost(b);self.last_cost=dict(self.creation_cost)
        except events.EvaluationLimitError as exc:raise lifecycle.LifecycleError('blocked',str(exc),_cost(b)) from exc
        except (ValueError,TypeError,KeyError,AttributeError,memory.DecimalException) as exc:
            raise lifecycle.LifecycleError('rejected',str(exc),_cost(b)) from exc

    def _budget(self):
        for v,m in zip(self._limits,(256,2000000,100000,1048576)):
            if type(v) is not int or not 1<=v<=m:raise ValueError('simulation quota cannot be enlarged')
        return events.Budget(0,self._limits[1],self._limits[2],self._limits[3])

    def _add(self,b,cost):
        c=dict(cost);b.charge(c.get('work',0),c.get('entries',0))
        # Sequential B scratch buffers do not coexist. Charge their maximum,
        # retaining all C materials separately; traffic is not peak storage.
        peak=getattr(b,'bridge_peak',0);new=max(peak,c.get('evidence_bytes',0))
        b.charge(bytes_=new-peak);b.bridge_peak=new
        refs=max(getattr(b,'bridge_refs',0),c.get('evidence_references',0))
        b.references+=refs-getattr(b,'bridge_refs',0);b.bridge_refs=refs
        if b.references>4096:raise events.EvaluationLimitError('combined simulation references')

    def _a_material(self):
        h=self._a._head;c=h.causal;book=c.book
        return (self._source.definition,self._source.consumer,self._source.metadata,h.intents,h.batches,c.state,
                c.receipts,c.seen,book.records,book.signals,book.events,
                sorted(book._ledger._prefixes.items()),sorted(book._ledger._watermarks.items()))

    def _material(self,h):
        bridges=tuple((ids,book._source_material(),book._fixtures,book._policy,book._head) for ids,book in h.lifecycle_books)
        return (self._a_material(),self._initial,h.records,h.pools,h.watermark,h.prefix,bridges)

    def _record_count(self,h):
        c=self._a._head.causal
        n=len(c.book.records)+len(c.book.events)+len(c.receipts)+len(c.state.aliases)+2
        n+=len(self._intents)+len(self._source.metadata)+len(self._initial)+len(h.records)+len(h.pools)+2
        for _,book in h.lifecycle_books:
            bc=book._intent_book._head.causal
            n+=(len(bc.book.records)+len(bc.book.events)+len(bc.receipts)+len(bc.state.aliases)+2+
                len(book.intentions)+len(self._source.metadata)+len(book.states)+len(book._fixtures)+
                sum(len(f.rows) for f in book._fixtures)+2*len(book.audits)+sum(len(s.fills) for s in book.states)+2)
        n+=sum(len(r.result.events)+len(r.result.consumptions)+(1 if r.result.observation else 0) for r in h.records)
        return n

    def _resident(self,b,h):
        count=self._record_count(h)
        if count>self._limits[0]:raise events.EvaluationLimitError('combined simulation records')
        _charge(b,self._material(h));b.charge(entries=64*count)
        b.references+=count+self._source_references(self._a)
        for _,book in h.lifecycle_books:b.references+=self._source_references(book._intent_book)
        if b.references>4096:raise events.EvaluationLimitError('combined simulation references')

    @staticmethod
    def _source_references(book):
        h=book._head;c=h.causal
        return (sum(len(r.data.evidence) for r in c.book.records)+sum(len(r.evidence) for r in c.receipts)+
                len(c.book.events)+len(c.book.signals)+sum(len(i.evidence)+1 for i in h.intents))

    def _integrity(self,b,h):
        material=self._material(h);_charge(b,material)
        return events.digest(events.plain(material))

    @property
    def intentions(self):return self._intents
    @property
    def results(self):return tuple(r.result for r in self._head.records)
    @property
    def pools(self):return self._head.pools
    @property
    def states(self):
        out=[]
        for initial in self._initial:
            owner=next((book for ids,book in self._head.lifecycle_books if initial.intent in ids),None)
            out.append(owner.state(initial.intent) if owner else initial)
        return tuple(out)

    def _request(self,r):
        if type(r) is not Request or type(r.policy) is not Policy:raise ValueError('explicit request and execution policy required')
        r.policy.__post_init__();events.identifier(r.key);events.identifier(r.sequence_domain)
        events.identifier(r.submitted_at);events.identifier(r.as_of)
        if r.sequence is not None and (type(r.sequence) is not int or not 0<=r.sequence<=100000):raise ValueError('request sequence')
        if type(r.tickets) is not tuple or not 1<=len(r.tickets)<=4:raise ValueError('bounded market request tickets')
        if any(type(t) is not Ticket for t in r.tickets) or len({t.intent for t in r.tickets})!=len(r.tickets):raise ValueError('unique intention tickets required')
        submitted=memory.stamp(r.submitted_at);at=memory.stamp(r.as_of)
        eligible=(memory.timestamp(submitted)+timedelta(milliseconds=r.policy.latency_ms)).isoformat()
        if eligible>at:raise _Outcome('unavailable','request not yet eligible')
        selected=[]
        for t in r.tickets:
            events.identifier(t.intent)
            if t.fill_policy not in ('FOK','IOC'):raise ValueError('unsupported fill policy; RETURN reserved')
            if t.priority is not None and (type(t.priority) is not int or not 0<=t.priority<=255):raise ValueError('bounded explicit priority')
            i=next((i for i in self._intents if i.identity==t.intent),None)
            if i is None:raise ValueError('unlinked intention')
            if i.order_type!='market':raise ValueError('pending orders not admitted in C')
            if submitted<i.issued_at:raise ValueError('request precedes intention emission')
            if any(i.identity in ids for ids,_ in self._head.lifecycle_books):raise ValueError('intention already resolved by another simulation request')
            selected.append((t,i))
        return at,eligible,selected

    def _select(self,r,tape,at,eligible,b):
        if type(tape) is not Tape:raise ValueError('typed observation tape required')
        # Public run has already admitted the entire bounded input tape.
        _charge(b,tape.prefix(at))
        if (tape.dataset,tape.revision)!=(self._source.consumer.dataset,self._source.consumer.revision):raise ValueError('dataset revision mismatch')
        if not memory.stamp(tape.coverage_from)<=eligible<=at<=memory.stamp(tape.coverage_until):
            raise _Outcome('unavailable','insufficient declared coverage')
        rows=tape.prefix(at)[-1]
        b.references+=len(rows)
        if b.references>4096:raise events.EvaluationLimitError('combined quote references')
        if len(rows)+self._record_count(self._head)>self._limits[0]:raise events.EvaluationLimitError('combined observation records')
        for left,right in zip(rows,rows[1:]):
            if memory.stamp(right.available_at)<memory.stamp(left.available_at) or memory.stamp(right.observed_at)<memory.stamp(left.observed_at):
                raise _Outcome('blocked','late/out-of-order observations require another contract')
        candidates=[o for o in rows if memory.stamp(o.observed_at)>=eligible]
        if not candidates:raise _Outcome('unavailable','no causal eligible quote; Last/OHLC not substituted')
        first=memory.stamp(candidates[0].observed_at)
        tied=[o for o in candidates if memory.stamp(o.observed_at)==first]
        if len(tied)>1:
            if any(o.sequence is None or o.sequence_domain!=r.sequence_domain for o in tied) or len({o.sequence for o in tied})!=len(tied):
                raise _Outcome('blocked','simultaneous observations without causal order')
            chosen=min(tied,key=lambda o:o.sequence)
        else:chosen=tied[0]
        if memory.stamp(chosen.observed_at)==eligible:
            if r.sequence is None or chosen.sequence is None or chosen.sequence_domain!=r.sequence_domain or chosen.sequence<=r.sequence:
                raise _Outcome('blocked','same timestamp requires verified declared sequence order')
        if memory.stamp(chosen.available_at)!=at:
            raise _Outcome('unavailable','missed first eligible delivery; no retroactive execution or later-price selection')
        age=(memory.timestamp(at)-memory.timestamp(chosen.observed_at)).total_seconds()*1000
        if age>r.policy.max_age_ms:raise _Outcome('unavailable','stale quote')
        if chosen.origin!='synthetic':raise ValueError('only synthetic verifiable quotes admitted; authentication not implemented')
        if chosen.market_open is not True:raise _Outcome('unavailable','market closed or status unavailable')
        if chosen.continuous is not True:raise _Outcome('unavailable','data continuity unavailable')
        return chosen

    def _quote(self,o,i):
        if (o.instrument,o.metadata,o.unit,o.provider)!=(i.instrument,i.metadata.identity,i.quantity.unit,i.metadata.provider):
            raise ValueError('instrument/unit/provider/metadata mismatch')
        if i.metadata.available_at>memory.stamp(o.available_at):raise ValueError('metadata not available')
        for p in (o.bid,o.ask,o.last):
            if p is not None:intents.normalize(p,i.metadata,'price','reject')
        if o.bid is not None and o.ask is not None and o.bid>o.ask:raise ValueError('crossed quote')
        for q in (o.bid_quantity,o.ask_quantity):
            if q is not None:
                with localcontext(Context(prec=160)):
                    if q<0 or q % i.metadata.step:raise ValueError('invalid declared liquidity quantity')
        base=o.ask if i.side=='buy' else o.bid
        quantity=o.ask_quantity if i.side=='buy' else o.bid_quantity
        key=o.ask_liquidity if i.side=='buy' else o.bid_liquidity
        if base is None:raise _Outcome('unavailable','required Ask/Bid unavailable; Last not substituted')
        if quantity is None or key is None:raise _Outcome('unavailable','declared side liquidity unavailable')
        pool=events.digest((VERSION,o.provider,o.dataset,o.revision,o.instrument,o.metadata,i.side,key))
        content=events.digest(events.plain((quantity,base,o.unit,o.metadata)))
        return base,quantity,pool,content

    def _produce(self,r,o,selected,pools,execution):
        plans=[];consumptions=[]
        groups={}
        for t,i in selected:
            base,capacity,pool,content=self._quote(o,i)
            groups.setdefault(pool,[]).append((t,i,base,capacity,content))
        ordered=[]
        for pool,items in sorted(groups.items()):
            if len(items)>1:
                if r.policy.competition!='unique_priority' or any(t.priority is None for t,*_ in items) or len({t.priority for t,*_ in items})!=len(items):
                    raise _Outcome('blocked','competing orders require unique explicit priorities')
                items.sort(key=lambda x:-x[0].priority)
            for item in items:ordered.append((pool,item))
        for pool,(t,i,base,capacity,content) in ordered:
            prior=next((p for p in pools if p.identity==pool),None)
            if prior and prior.content!=content:raise ValueError('same liquidity identity with divergent capacity/price/unit')
            for record in self._head.records:
                if memory.stamp(record.request.as_of)==memory.stamp(r.as_of) and any(c.pool==pool for c in record.result.consumptions):
                    if (r.sequence is None or record.request.sequence is None or r.sequence_domain!=record.request.sequence_domain or
                            r.sequence<=record.request.sequence):
                        raise _Outcome('blocked','same-time requests sharing liquidity require explicit causal sequence')
            used=prior.consumed if prior else Decimal(0)
            with localcontext(Context(prec=160)):
                available=capacity-used
                quantity=min(i.quantity.normalized,available)
                delta=Decimal(r.policy.slippage_ticks)*i.metadata.tick_size
                slip=delta if i.side=='buy' else -delta
                simulated=base+slip
                spread=o.ask-o.bid if o.ask is not None and o.bid is not None else None
                points=spread/i.metadata.point_size if spread is not None else None
                ticks=spread/i.metadata.tick_size if spread is not None else None
            intents.normalize(simulated,i.metadata,'price','reject')
            price=Price(dict(i.prices).get('reference'),o.bid,o.ask,spread,points,ticks,base,slip,simulated,o.identity)
            rejected=t.fill_policy=='FOK' and quantity<i.quantity.normalized
            consume=None
            if quantity>0 and not rejected:
                consume=Consumption(events.digest((execution,pool,i.identity)),pool,i.identity,o.identity,quantity,o.unit)
                consumptions.append(consume)
                with localcontext(Context(prec=160)):total=used+quantity
                pools=tuple(p for p in pools if p.identity!=pool)+(Pool(pool,content,capacity,total),)
            elif prior is None:pools=pools+(Pool(pool,content,capacity,used),)
            plans.append((t,i,price,Decimal(0) if rejected else quantity,rejected,consume))
        return plans,tuple(sorted(pools,key=lambda p:p.identity)),tuple(consumptions)

    def _bridge(self,r,o,plans,execution,b):
        rows=[];links={};at=memory.stamp(r.as_of)
        source='model:'+execution
        for t,i,price,quantity,rejected,consume in plans:
            kinds=['propose_send','request_started','ack','request_rejected'] if rejected else ['propose_send','request_started','ack','accepted']
            if not rejected:
                if quantity>0:kinds.append('fill')
                if quantity<i.quantity.normalized:kinds+=['propose_cancel','cancel_confirmed']
            for n,kind in enumerate(kinds,1):
                eid=events.digest((VERSION,execution,i.identity,kind,n))
                cancel=kind in ('propose_cancel','cancel_confirmed')
                request='local:'+events.digest((execution,i.identity,'cancel' if cancel else 'request'))
                attempt='local:'+events.digest((execution,i.identity,'cancel-attempt' if cancel else 'attempt'))
                venue='synthetic:'+events.digest((execution,i.identity,'venue')) if kind not in ('propose_send','request_started','ack','request_rejected') else None
                with localcontext(Context(prec=160)):
                    amount=quantity if kind=='fill' else i.quantity.normalized-quantity if kind=='cancel_confirmed' else None
                occurred=memory.stamp(r.submitted_at) if kind in ('propose_send','request_started','ack') else at
                e=lifecycle.Event(eid,i.identity,lifecycle.order_identity(i),i.consumer.strategy,i.consumer.instance,
                    i.instrument,i.metadata.identity,kind,occurred,at,n,request=request,attempt=attempt,venue_order=venue,
                    fill_id='synthetic:'+events.digest((execution,i.identity,'fill')) if kind=='fill' else None,
                    quantity=amount,unit=i.quantity.unit if amount is not None else None,
                    price=price.simulated if kind=='fill' else None,reason='model FOK insufficient declared liquidity' if rejected and kind=='request_rejected' else None)
                rows.append(e);links[eid]=consume.identity if kind=='fill' and consume else None
        fx=lifecycle.fixture(source,VERSION+':'+execution,tuple(rows))
        # Reserve all retained C material and prospective B records before B creation.
        remaining_records=self._limits[0]-self._record_count(self._head)-len(plans)-len(rows)-len(plans)
        if remaining_records<1:raise events.EvaluationLimitError('combined bridge records')
        limits=dict(max_records=remaining_records,max_work=b.limit-b.work,max_entries=b.max_entries-b.entries,
                    max_evidence_bytes=b.max_bytes-b.bytes)
        if min(limits.values())<1:raise events.EvaluationLimitError('combined bridge reservation')
        book=lifecycle.Book(self._source,(fx,),lifecycle.Policy('contiguous_sequence','quarantine','quarantine','block','half_even'),opt_in=True,**limits)
        self._add(b,book.creation_cost)
        for e in fx.rows:
            book._limits=(remaining_records,b.limit-b.work,b.max_entries-b.entries,b.max_bytes-b.bytes+getattr(b,'bridge_peak',0))
            if min(book._limits)<1:raise events.EvaluationLimitError('combined bridge transition reservation')
            outcome=book.apply(e,at=at);self._add(b,outcome.cost)
            if outcome.status=='blocked':raise events.EvaluationLimitError(outcome.reason)
            if outcome.status!='applied':raise ValueError('model lifecycle projection: '+outcome.reason)
        return book,tuple(Produced(e,execution,o.identity,links[e.event_id]) for e in fx.rows)

    def run(self,request,tape):
        b=None
        try:
            b=self._budget();self._resident(b,self._head)
            if self._integrity(b,self._head)!=self._seal:raise ValueError('simulation retained integrity mismatch')
            if type(request) is not Request or type(tape) is not Tape:raise ValueError('typed request/tape required')
            # Bound schemas before canonical hashing. Existing requests may be retried
            # after their intention became terminal, so binding precedes _request.
            events.identifier(request.key)
            events.identifier(request.as_of)
            if type(request.tickets) is not tuple or len(request.tickets)>4 or type(request.policy) is not Policy:raise ValueError('bounded typed request')
            if type(tape.rows) is not tuple or len(tape.rows)>128:raise ValueError('bounded quote input required')
            b.charge(1024*len(tape.rows),64*len(tape.rows));b.references+=len(tape.rows)
            if b.references>4096:raise events.EvaluationLimitError('combined input observation references')
            tape.__post_init__();_charge(b,tape)
            at=memory.stamp(request.as_of)
            prefix=events.digest(events.plain(tape.prefix(at)))
            prior=next((x for x in self._head.records if x.request.key==request.key),None)
            if prior:
                if prior.request!=request or prior.prefix!=prefix:raise ValueError('request identity reused with divergent content/source prefix')
                return replace(prior.result,status='idempotent',cost=_cost(b))
            at,eligible,selected=self._request(request)
            if self._head.watermark:
                if at<self._head.watermark:raise ValueError('out-of-order simulation request')
                if memory.stamp(tape.coverage_until)<self._head.watermark or events.digest(events.plain(tape.prefix(self._head.watermark)))!=self._head.prefix:
                    raise ValueError('previous quote prefix changed or missing')
            _charge(b,(request,tape.prefix(at)))
            o=self._select(request,tape,at,eligible,b)
            context_material=(self._head.records,self._head.pools,self._head.watermark,self._head.prefix,
                              tuple((ids,book.audit_root) for ids,book in self._head.lifecycle_books))
            _charge(b,context_material)
            context=events.digest(events.plain(context_material))
            execution=events.digest((VERSION,events.plain(request),prefix,context))
            plans,pools,consumptions=self._produce(request,o,selected,self.pools,execution)
            book,produced=self._bridge(request,o,plans,execution,b)
            owners=tuple(i.identity for _,i in selected)
            result=Result('simulated','quote model applied through frozen lifecycle B',execution,o,produced,
                tuple(book.state(i) for i in owners),tuple((i.identity,p) for _,i,p,*_ in plans),consumptions,causal_context=context)
            head=_Head(self._head.records+(_Record(request,prefix,result),),pools,
                self._head.lifecycle_books+((owners,book),),at,prefix)
            self._resident(b,head);seal=self._integrity(b,head)
            self._head=head;self._seal=seal
            return replace(result,cost=_cost(b))
        except _Outcome as exc:return Result(exc.status,exc.reason,cost=_cost(b))
        except lifecycle.LifecycleError as exc:
            if b is not None:
                try:self._add(b,exc.cost)
                except events.EvaluationLimitError:return Result('blocked','combined failed bridge reservation',cost=_cost(b))
            return Result(exc.status,exc.reason,cost=_cost(b))
        except events.EvaluationLimitError as exc:return Result('blocked',str(exc),cost=_cost(b))
        except (ValueError,TypeError,KeyError,AttributeError,memory.DecimalException) as exc:return Result('rejected',str(exc),cost=_cost(b))
        finally:self.last_cost=dict(_cost(b))


def replay(source,requests_and_tapes,*,expected,opt_in=False,**limits):
    if opt_in is not True:raise ValueError('explicit simulation replay opt-in required')
    if type(requests_and_tapes) is not tuple or len(requests_and_tapes)>8 or type(expected) is not tuple:
        raise ValueError('bounded original replay requests/results required')
    maximum=limits.get('max_work',2000000);model=None;results=[];used=0
    try:
        model=Model(source,opt_in=True,**limits);used=dict(model.creation_cost)['work']
        for request,tape in requests_and_tapes:
            if maximum-used<1:raise events.EvaluationLimitError('cumulative simulation replay work')
            model._limits=(model._limits[0],maximum-used,model._limits[2],model._limits[3])
            result=model.run(request,tape);results.append(result);used+=dict(result.cost).get('work',0)
            if result.status=='blocked' or used>maximum:raise events.EvaluationLimitError('cumulative simulation replay capacity')
        if tuple(replace(r,cost=()) for r in results)!=tuple(replace(r,cost=()) for r in expected):raise ValueError('simulation replay mismatch')
        return dict(verified=True,states=model.states,pools=model.pools,results=tuple(results),work=used,reason='full A/B/model replay')
    except (ValueError,TypeError,lifecycle.LifecycleError,events.EvaluationLimitError) as exc:
        return dict(verified=False,states=model.states if model else (),pools=model.pools if model else (),results=tuple(results),work=used,reason=str(exc))
