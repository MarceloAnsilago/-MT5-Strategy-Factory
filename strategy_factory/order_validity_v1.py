"""Bounded E.5 functional layer on the approved E.4 facade, E.1/D.1 and B.

No default/global quota changes. Temporal policies and revision manifests are
retained in the operational head, never a second financial book.
"""
from dataclasses import dataclass, replace
from types import MethodType
from decimal import Decimal
from . import profiled_operations_v1 as v
from . import order_revision_policy_v1 as revisions
from .research.trading_calendar import TradingCalendar
from .research.calendar_series import SeriesContext

b,c,d,e,n,events=v.b,v.c,v.d,v.e,v.n,v.events
VERSION='sf-order-validity-1'

@dataclass(frozen=True)
class Validity:
    intent: str
    kind: str
    starts: str
    available_at: str
    calendar: str
    reference: str=''
    until: str|None=None
    session: str|None=None
    timeframe: str|None=None
    candles: int|None=None
    origin: str='pinned-synthetic-calendar-and-source'
    version: str=VERSION
    @property
    def identity(self):return events.digest(events.plain(self))

@dataclass(frozen=True)
class Admission:
    request: object
    policies: tuple
    version: str=VERSION
    @property
    def key(self):return self.request.key
    @property
    def sequence(self):return self.request.sequence
    @property
    def sequence_domain(self):return self.request.sequence_domain

@dataclass(frozen=True)
class Command:
    key: str
    intent: str
    kind: str
    occurred_at: str
    available_at: str
    sequence: int
    sequence_domain: str
    expected_state: str
    revision: int
    evidence: tuple
    proposal: str=''
    price_role: str=''
    expression: object=None
    quantity: object=None
    normalization: str='reject'
    priority: int|None=None
    trigger: str=''
    version: str=VERSION

@dataclass(frozen=True)
class Replacement:
    key: str
    old_intent: str
    expected_state: str
    request: object
    evidence: tuple
    policies: tuple=()
    trigger: str=''
    version: str=VERSION
    @property
    def sequence(self):return self.request.sequence
    @property
    def sequence_domain(self):return self.request.sequence_domain

@dataclass(frozen=True)
class Proposal:
    command: Command
    quantity: object
    prices: tuple
    proof: tuple
    @property
    def identity(self):return events.digest(events.plain(self))

@dataclass(frozen=True)
class Head(d._Head):
    policies: tuple=()
    proposals: tuple=()
    revisions: tuple=()
    replacements: tuple=()


def dataset(source):
    # Original source already admitted/reconstructed by A/E.4; never a new source.
    return source.batches[0][0].inputs[0].capture.request.dataset


def validity(intent,source,*,available_at=None,reference=''):
    raw=intent.validity
    return Validity(intent.identity,raw.kind,intent.issued_at,available_at or intent.issued_at,
                    source.definition.calendar,reference,raw.until,raw.session,raw.timeframe,raw.candles)


@dataclass(frozen=True)
class Projection:
    """Explicit E.5 view: original intention identity plus separate revision hash."""
    original: object
    revision: str
    quantity: object
    prices: tuple
    validity: object
    version: str=VERSION
    def __getattr__(self,name):return getattr(object.__getattribute__(self,'original'),name)
    @property
    def identity(self):return self.original.identity
    @property
    def projection_hash(self):return events.digest(events.plain(self))


class Owner(v._Owner):
    def _extras(self):
        return getattr(self,'_pending',None) or tuple(getattr(self._head,k,()) for k in ('policies','proposals','revisions','replacements'))

    @property
    def intentions(self):
        policies,_,log,_=self._extras()
        result=[]
        for i in self._intents:
            history=[r for r in log if r.intent==i.identity]
            bound=any(p.intent==i.identity for p in policies)
            if history or (bound and i.validity.kind!='gtc'):
                last=history[-1] if history else None
                i=Projection(i,last.identity if last else '',last.quantity if last else i.quantity,
                    last.prices if last else i.prices,d.intents.Validity('gtc') if bound else i.validity)
            result.append(i)
        return tuple(result)

    def _material(self,head):
        base=super()._material(head)
        extra=tuple(getattr(head,k,()) for k in ('policies','proposals','revisions','replacements'))
        return (VERSION,base,extra) if any(extra) else base

    def _record_count(self,head):
        return (super()._record_count(head)+sum(len(getattr(head,k,())) for k in ('policies','proposals','revisions','replacements'))
                +sum(len(getattr(book,'_revision_log',())) for _,book in head.lifecycle_books))

    def _extend(self,prior,extension,budget):
        book=super()._extend(prior,extension,budget)
        log=tuple(r for r in self._extras()[2] if any(r.intent==x.intent for x in book.states))
        if log:
            required=self._record_count(self._head)+v._bridge_records(book._head,book._fixtures[0],book.extensions)+len(log)
            budget.required_records=max(getattr(budget,'required_records',0),required)
            if required>self._limits[0]:raise events.EvaluationLimitError('combined E.5 revision records')
            book._revision_log=log
            book._resident=MethodType(revisions.resident,book)
            book._evolve=MethodType(revisions.evolve,book)
            book._invariants=MethodType(revisions.invariants,book)
            book._integrity=MethodType(revisions.integrity,book)
            book._seal=book._integrity(book._head,budget)
        return book

    def _commit(self,command,prefix,at,result,orders,pools,books,budget):
        extras=self._extras()
        if not any(extras):return super()._commit(command,prefix,at,result,orders,pools,books,budget)
        original=getattr(self,'_command',command)
        head=Head(self._head.records+(d._Record(original,prefix,result),),pools,books,at,prefix,orders,*extras)
        self._resident(budget,head)
        seal=self._integrity(budget,head)
        self._head,self._seal=head,seal
        return replace(result,cost=c._cost(budget))

    def _calendar(self,policy,budget):
        ds=dataset(self._source)
        calendar=TradingCalendar(ds.calendar.document)
        budget.charge(1+len(calendar.intervals),64*len(calendar.intervals))
        c._charge(budget,(calendar.document,calendar.intervals))
        if policy.calendar!=calendar.identity or policy.calendar!=self._source.definition.calendar:
            raise ValueError('incompatible validity calendar')
        return ds,calendar

    @staticmethod
    def _slots(calendar,timeframe,budget):
        slots=calendar.slots(timeframe)
        c._charge(budget,slots)
        budget.charge(len(slots),64*len(slots))
        return slots

    def _policy(self,policy,budget):
        if type(policy) is not Validity or policy.version!=VERSION or policy.origin!='pinned-synthetic-calendar-and-source':
            raise ValueError('versioned validity required')
        intent=next(i for i in self._intents if i.identity==policy.intent)
        expected=validity(intent,self._source,available_at=policy.available_at,reference=policy.reference)
        if policy!=expected or d.memory.stamp(policy.available_at)>d.memory.stamp(policy.starts):
            raise ValueError('validity differs from declared A policy or calendar unavailable')
        intent.validity.validate(d.memory.stamp(intent.issued_at),policy.calendar)
        ds,cal=self._calendar(policy,budget)
        at=d.memory.timestamp(policy.starts)
        if policy.kind=='session':
            session=next((s for s in cal.sessions if s.identity==policy.session),None)
            if session is None or not session.start<=at<session.end:raise ValueError('session must contain issuance')
        if policy.kind=='candles':
            slots=self._slots(cal,policy.timeframe,budget)
            ref=next((x for x in slots if x.identity==policy.reference),None)
            if ref is None or ref.end!=at:raise ValueError('reference must be the just-closed signal candle')
        c._charge(budget,policy)

    def _due(self,policy,at,budget):
        self._policy(policy,budget)
        now=d.memory.timestamp(at)
        if policy.kind=='gtc':return False
        if policy.kind=='until':return now>=d.memory.timestamp(policy.until)
        ds,cal=self._calendar(policy,budget)
        if policy.kind=='session':return now>=next(s.end for s in cal.sessions if s.identity==policy.session)
        slots=self._slots(cal,policy.timeframe,budget);ref=next(s for s in slots if s.identity==policy.reference)
        eligible=[s for s in slots if s.start>=ref.end][:policy.candles]
        budget.charge(len(slots))
        if len(eligible)!=policy.candles:raise d.memory.DataUnavailable('calendar coverage insufficient')
        if now<eligible[-1].end:return False
        context=SeriesContext(ds,at,max_work=budget.limit-budget.work)
        try:
            proof=tuple((s.identity,context.bar(s,now)) for s in eligible)
            c._charge(budget,(policy,proof))
        finally:budget.charge(context.work)
        return True

    def _math(self,expression,at,budget):
        # A/memory sources retain historical admission ceilings even under E.4.
        if min(budget.limit-budget.work,budget.max_entries-budget.entries,budget.max_bytes-budget.bytes)<1:
            raise events.EvaluationLimitError('E.5 mathematical reservation')
        math=events.Budget(0,min(2000000,budget.limit-budget.work),
            min(100000,budget.max_entries-budget.entries),min(1048576,budget.max_bytes-budget.bytes))
        try:return self._a._evaluate(expression,self._a._head.causal,at,self._a._engine,math)
        finally:
            budget.charge(math.work,math.entries,math.bytes)
            budget.references+=math.references
            if budget.references>4096:raise events.EvaluationLimitError('E.5 mathematical references')

    def _guard_due(self,at,budget,targets=None):
        for policy in self._extras()[0]:
            state=next((s for s in self.states if s.intent==policy.intent),None)
            if state and state.execution not in b.TERMINAL and (targets is None or state.intent in targets) and self._due(policy,at,budget):
                raise c._Outcome('blocked','causal expiry must precede activation/fill/revision')

    def control(self,command,tape):
        try:return super().control(command,tape)
        except d.memory.DataUnavailable as exc:
            return d.Result('unavailable',exc.reason,cost=c._cost(self._budgets[-1]),producer=VERSION)

    def _run(self,command,tape,*,admission):
        try:return super()._run(command,tape,admission=admission)
        except d.memory.DataUnavailable as exc:
            return d.Result('unavailable',exc.reason,cost=c._cost(self._budgets[-1]),producer=VERSION)

    def _causal_control(self,command,rows,at,tape):
        self._guard_due(at,self._budgets[-1],command.targets)
        return self._ordered(command,at,tape,rows)

    def _evaluate(self,command,rows,prefix,at,context,execution,budget):
        self._guard_due(at,budget)
        if self._head.records and at==self._head.watermark:
            prior=self._head.records[-1].command
            if type(prior) in (Command,Admission,Replacement):
                quote=next((q for q in rows if q.observation_id==command.observation_id),None)
                if quote is None or quote.sequence is None or quote.sequence_domain!=prior.sequence_domain or quote.sequence<=prior.sequence:
                    raise c._Outcome('blocked','simultaneous E.5 quote lacks causal order')
        return super()._evaluate(command,rows,prefix,at,context,execution,budget)

    def _ordered(self,command,at,tape,rows):
        if self._head.watermark:
            if at<self._head.watermark:raise ValueError('E.5 delivery moved backwards')
            if events.digest(events.plain(tape.prefix(self._head.watermark)))!=self._head.prefix:raise ValueError('historical quote prefix changed')
            if at==self._head.watermark:
                previous=self._head.records[-1]
                prior=previous.command
                sequence=getattr(prior,'sequence',None);domain=getattr(prior,'sequence_domain',None)
                if sequence is None and previous.result.observation:
                    sequence,domain=previous.result.observation.sequence,previous.result.observation.sequence_domain
                if sequence is None or domain!=command.sequence_domain or command.sequence is None or command.sequence<=sequence:
                    raise c._Outcome('blocked','simultaneous E.5 command lacks causal order')
        if rows and d.memory.stamp(rows[-1].available_at)==at:
            q=rows[-1]
            if q.sequence is None or q.sequence_domain!=command.sequence_domain or command.sequence is None or command.sequence<=q.sequence:
                raise c._Outcome('blocked','E.5 command must follow same-time quote')

    def _publish(self,command,at,prefix,budget,*,rows=(),orders=None,pools=None,reason=None,consumptions=()):
        books=[];emitted=[];roots=[]
        for ids,prior in self._head.lifecycle_books:
            delta=tuple(x for x in rows if x.intent in ids)
            if delta:
                book,new,root=self._bridge_pending(ids,prior,delta,command.key,budget)
                books.append((ids,book));emitted.extend(new);roots.append(root)
            else:books.append((ids,prior))
        states=tuple(next(book.state(i.identity) for ids,book in books if i.identity in ids) for i in self._intents if any(i.identity in ids for ids,_ in books))
        orders=self.orders if orders is None else orders
        terminal={s.intent for s in states if s.execution in b.TERMINAL}
        orders=tuple(replace(o,attempted=True) if o.intent in terminal else o for o in orders)
        result=d.Result('controlled',reason or getattr(command,'kind','replacement'),events.digest(events.plain(command)),
                        self._context(budget),events=tuple(emitted),states=states,bridge_roots=tuple(roots),consumptions=consumptions,producer=VERSION)
        return self._commit(command,prefix,at,result,orders,self.pools if pools is None else pools,tuple(books),budget)

    def functional(self,command,tape):
        budget=None
        self._pending=None;self._command=command
        try:
            budget=self._budget();self._resident(budget,self._head)
            if self._integrity(budget,self._head)!=self._seal:raise ValueError('E.5 retained integrity mismatch')
            if type(command) not in (Admission,Command,Replacement) or command.version!=VERSION:raise ValueError('versioned E.5 command required')
            events.identifier(command.key)
            events.identifier(command.sequence_domain)
            if type(command) is Admission:
                request=command.request
                if type(request) is not d.Admission or type(command.policies) is not tuple:raise ValueError('typed bounded admission required')
                at=d.memory.stamp(request.at)
            elif type(command) is Replacement:at=d.memory.stamp(command.request.at)
            else:at=d.memory.stamp(command.available_at)
            rows,prefix=self._check_tape(tape,at,budget)
            old=next((r for r in self._head.records if r.command.key==command.key),None)
            if old:
                if old.command!=command or old.prefix!=prefix:raise ValueError('E.5 identity content diverges')
                return replace(old.result,status='idempotent',cost=c._cost(budget))
            self._ordered(command,at,tape,rows)
            c._charge(budget,(command,tape.prefix(at)))
            policies,proposals,log,links=self._extras()
            if type(command) is Admission:
                if tuple(p.intent for p in command.policies)!=tuple(t.intent for t in request.tickets):raise ValueError('one explicit validity per ticket required')
                for policy in command.policies:self._policy(policy,budget)
                if any(p.intent in {q.intent for q in policies} for p in command.policies):raise ValueError('validity already bound')
                self._pending=(policies+command.policies,proposals,log,links)
                for policy in command.policies:
                    if self._due(policy,at,budget):raise ValueError('cannot admit expired validity')
                return self._admit(request,rows,prefix,at,self._context(budget),events.digest(events.plain(command)),budget)
            if type(command) is Replacement:
                if type(command.request) is not d.Admission or type(command.evidence) is not tuple or not 1<=len(command.evidence)<=16:raise ValueError('replacement admission and bounded evidence required')
                for item in command.evidence:events.identifier(item)
                oldstate=next(s for s in self.states if s.intent==command.old_intent)
                if oldstate.identity!=command.expected_state or oldstate.execution!='cancelled' or oldstate.cancellation!='confirmed':raise ValueError('replacement requires confirmed cancellation')
                if len(command.request.tickets)!=1 or command.request.tickets[0].intent==command.old_intent:raise ValueError('distinct replacement intention required')
                if command.trigger:
                    receipt=next(r for r in self._a._head.causal.receipts if r.identity==command.trigger)
                    new_intent=next(i for i in self._intents if i.identity==command.request.tickets[0].intent)
                    if receipt.decision>at or new_intent.transition!=receipt.identity or not receipt.changes:raise ValueError('replacement condition unavailable or unrelated')
                if type(command.policies) is not tuple:raise ValueError('typed replacement validity policies required')
                for policy in command.policies:
                    self._policy(policy,budget)
                    if policy.intent!=command.request.tickets[0].intent or any(p.intent==policy.intent for p in policies) or self._due(policy,at,budget):raise ValueError('invalid replacement validity')
                self._pending=(policies+command.policies,proposals,log,links+((command.old_intent,command.request.tickets[0].intent,command.key,command.evidence),))
                return self._admit(command.request,rows,prefix,at,self._context(budget),events.digest(events.plain(command)),budget)
            if (type(command.sequence) is not int or not 0<=command.sequence<=100000 or type(command.revision) is not int
                or type(command.evidence) is not tuple or not 1<=len(command.evidence)<=16):raise ValueError('bounded sequence/revision/evidence required')
            for item in command.evidence:events.identifier(item)
            occurred=d.memory.stamp(command.occurred_at)
            if occurred>at:raise ValueError('command occurrence not available')
            state=next(s for s in self.states if s.intent==command.intent)
            if state.identity!=command.expected_state:raise ValueError('stale E.5 state')
            history=[r for r in log if r.intent==command.intent]
            if command.revision!=len(history):raise ValueError('stale E.5 revision')
            if state.execution in b.TERMINAL or state.reconciliation!='clear':raise ValueError('terminal or unresolved order requires B reconciliation')
            intent=next(i for i in self.intentions if i.identity==command.intent)
            order=next(o for o in self.orders if o.intent==command.intent)
            if command.kind=='expire':
                policy=next(p for p in policies if p.intent==command.intent)
                if not self._due(policy,at,budget):raise c._Outcome('waiting','validity has not expired')
                if not self._due(policy,occurred,budget):raise ValueError('expiry occurrence precedes boundary')
                event=self._event(intent,order,'expired',state.last_sequence+1,at,command.key,quantity=state.remaining,reason='expiry:'+policy.identity)
                return self._publish(command,at,prefix,budget,rows=(replace(event,occurred_at=occurred),))
            self._guard_due(at,budget,(command.intent,))
            if command.kind=='invalidate':
                receipt=next(r for r in self._a._head.causal.receipts if r.identity==command.trigger)
                rule=next(r for r in self._source.definition.rules if r.name==receipt.rule)
                if (rule.action!='invalidate' or receipt.decision>occurred or not receipt.changes or
                    not any((change.key.namespace,change.key.event)==intent.native_event for change in receipt.changes)):
                    raise ValueError('unresolved causal signal invalidation')
                event=self._event(intent,order,'propose_cancel',state.last_sequence+1,at,command.key,reason='invalidation:'+receipt.identity)
                event=replace(event,request='local:'+events.digest((VERSION,command.key,'invalidate-request')),
                              attempt='local:'+events.digest((VERSION,command.key,'invalidate-attempt')),occurred_at=occurred)
                return self._publish(command,at,prefix,budget,rows=(event,),reason='signal invalidation requested cancellation')
            if command.kind in ('revise_request','revise_confirm','reported_fill') and occurred!=at:
                raise ValueError('late amendment/fill requires separate B reconciliation, no retroactive producer')
            if command.kind=='revise_request':
                quantity=intent.quantity if command.quantity is None else d.intents.normalize(command.quantity,intent.metadata,intent.quantity.unit,command.normalization)
                if quantity.normalized<state.executed:raise ValueError('quantity below executed')
                prices=dict(intent.prices);proof=[]
                if command.expression is not None:
                    if command.price_role not in ('activation','limit') or command.price_role not in prices:raise ValueError('unsupported revision price role')
                    if not rows or d.memory.stamp(rows[-1].available_at)!=at:raise c._Outcome('unavailable','price revision requires a current available quote')
                    if order.activation and command.price_role=='activation':raise ValueError('cannot change historical activation')
                    value=self._math(command.expression,at,budget)
                    prices[command.price_role]=d.intents.normalize(value.value,intent.metadata,'price',command.normalization)
                    proof=list(value.evidence)
                elif command.quantity is None:raise ValueError('revision must change price or quantity')
                if intent.order_type=='stop_limit' and ((intent.side=='buy' and prices['limit'].normalized>prices['activation'].normalized) or (intent.side=='sell' and prices['limit'].normalized<prices['activation'].normalized)):
                    raise ValueError('revision violates pullback policy')
                if (not order.activation and command.expression is not None and rows and self._condition(replace(intent,prices=tuple(sorted(prices.items()))),self._price_quote(rows[-1],intent),command.price_role)):
                    raise ValueError('revision already marketable under admission policy')
                proposal=Proposal(command,quantity,tuple(sorted(prices.items())),tuple(proof))
                self._pending=(policies,proposals+(proposal,),log,links)
                return self._publish(command,at,prefix,budget)
            if command.kind=='revise_confirm':
                if command.priority is not None and (type(command.priority) is not int or not 0<=command.priority<=255):raise ValueError('bounded explicit new priority required')
                proposal=next(p for p in proposals if p.identity==command.proposal)
                if d.memory.stamp(proposal.command.available_at)>occurred:raise ValueError('confirmation precedes request')
                if proposal.command.intent!=command.intent or proposal.command.revision!=command.revision:raise ValueError('foreign or obsolete proposal')
                if any(r.request==proposal.identity for r in log):raise ValueError('revision request already confirmed')
                if proposal.quantity.normalized<state.executed:raise ValueError('confirmed quantity below executed')
                role=proposal.command.price_role
                if role and (not rows or d.memory.stamp(rows[-1].available_at)!=at):raise c._Outcome('unavailable','price confirmation requires a current available quote')
                if order.activation and role=='activation':raise ValueError('activation raced with revision')
                if role and rows and not order.activation and self._condition(replace(intent,prices=proposal.prices),self._price_quote(rows[-1],intent),role):raise ValueError('revision confirmation now marketable')
                event=self._event(intent,order,'accepted',state.last_sequence+1,at,command.key,quantity=proposal.quantity.normalized)
                revision=revisions.Revision(command.intent,len(history)+1,proposal.identity,state.identity,proposal.quantity,proposal.prices,
                    proposal.command.available_at,at,event.sequence,event.event_id,command.evidence+proposal.proof)
                self._pending=(policies,proposals,log+(revision,),links)
                orders=tuple(replace(o,ticket=replace(o.ticket,priority=command.priority)) if o.intent==command.intent else o for o in self.orders)
                return self._publish(command,at,prefix,budget,rows=(replace(event,reason=revisions.VERSION+':'+revision.identity,occurred_at=occurred),),orders=orders)
            if command.kind=='reported_fill':
                if command.quantity is None or not rows:raise ValueError('explicit reported quantity and quote required')
                q=d.intents.normalize(command.quantity,intent.metadata,intent.quantity.unit,'reject').normalized
                quote=rows[-1]
                if d.memory.stamp(quote.available_at)!=at:raise ValueError('reported fill needs current available quote')
                if intent.order_type in ('stop','stop_limit') and (order.activation is None or quote.identity==order.activation.observation):raise ValueError('fill needs earlier activation observation')
                base,capacity,pool,content=c.Model._quote(self,quote,intent)
                prior=next((p for p in self.pools if p.identity==pool),None)
                if prior and prior.content!=content:raise ValueError('divergent liquidity evidence')
                used=prior.consumed if prior else Decimal(0)
                if q>state.remaining or q>capacity-used:raise ValueError('reported fill exceeds remaining/liquidity')
                if intent.order_type in ('limit','stop_limit') and not self._condition(intent,base,'limit'):raise ValueError('reported fill violates limit')
                event=self._event(intent,order,'fill',state.last_sequence+1,at,command.key,quantity=q,price=base)
                pools=tuple(p for p in self.pools if p.identity!=pool)+(c.Pool(pool,content,capacity,used+q),)
                orders=tuple(replace(o,last_observation=quote) if o.intent==command.intent else o for o in self.orders)
                consumption=c.Consumption(events.digest((VERSION,command.key,pool,order.identity)),pool,intent.identity,quote.identity,q,quote.unit)
                return self._publish(command,at,prefix,budget,rows=(replace(event,occurred_at=occurred),),pools=pools,orders=orders,consumptions=(consumption,))
            raise ValueError('unsupported E.5 command')
        except c._Outcome as exc:return d.Result(exc.status,exc.reason,cost=c._cost(budget),producer=VERSION)
        except events.EvaluationLimitError as exc:return d.Result('blocked',str(exc),cost=c._cost(budget),producer=VERSION)
        except d.memory.DataUnavailable as exc:return d.Result('unavailable',exc.reason,cost=c._cost(budget),producer=VERSION)
        except (ValueError,TypeError,KeyError,AttributeError,StopIteration,d.memory.DecimalException) as exc:return d.Result('rejected',str(exc),cost=c._cost(budget),producer=VERSION)
        finally:
            self._pending=None
            self.__dict__.pop('_command',None)


class MarketOwner(Owner):
    run=c.Model.run
    _bridge=n.MarketModel._bridge


class Model(v.Model):
    def __init__(self,source,*,profile,opt_in=False,market=False):
        if profile!=v.profiles.BALANCED:raise ValueError('E.5 requires explicit approved balanced profile')
        super().__init__(source,profile=profile,opt_in=opt_in,market=market)
        # Promote only this new, private owner. Approved classes/instances untouched.
        self._owner.__class__=MarketOwner if market else Owner

    def operate(self,command,tape):return self._execute(command,tape,'functional')
    def admit(self,command,tape):
        return self.operate(command,tape) if type(command) is Admission else super().admit(command,tape)
    def control(self,command,tape):
        if type(command) is Command:return self.operate(command,tape)
        if getattr(command,'kind',None)=='expired':raise ValueError('E.5 expiry requires verified validity')
        return super().control(command,tape)
    @property
    def proposals(self):return getattr(self._owner._head,'proposals',())
    @property
    def revisions(self):return getattr(self._owner._head,'revisions',())


def apply(model,command,tape):
    return model.operate(command,tape) if type(command) in (Admission,Command,Replacement) else v.apply(model,command,tape)


def replay(source,operations,*,expected,admission,opt_in=False):
    if opt_in is not True or type(operations) is not tuple or len(operations)>128:raise ValueError('bounded E.5 replay opt-in required')
    model=Model(source,profile=v.profiles.BALANCED,opt_in=True,market=admission.market)
    if model.admission!=admission:raise ValueError('E.5 replay admission mismatch')
    results=[]
    for command,tape in operations:
        result=apply(model,command,tape);results.append(result)
        if result.status in ('blocked','rejected'):return dict(verified=False,work=model.cumulative_work,reason=result.reason)
    segments=model.verify()
    return dict(verified=tuple(replace(x,cost=()) for x in results)==tuple(replace(x,cost=()) for x in expected),
                states=model.states,pools=model.pools,revisions=model.revisions,segments=segments,
                work=model.cumulative_work,verification_work=model.verification_work)
