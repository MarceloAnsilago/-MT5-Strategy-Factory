"""sf-operational-memory-1: bounded causal memory, not a trading state machine.

Owns an sf-strategy-events-1 ledger. Capture prepares a private ledger and memory
snapshot, then publishes both together in a single-threaded in-memory operation.
All historical mathematical, event and evidence contracts remain unchanged.
"""
from copy import copy
from dataclasses import dataclass,replace
from decimal import Decimal, Context, localcontext, DecimalException
from enum import Enum
from . import event_consumption_v1 as events, selection_types as types, expressions as numbers
from .research.causal_dataset import timestamp
from .research.integrated_context import IntegratedContext
from .research.trading_calendar import DataUnavailable

VERSION='sf-operational-memory-1'
MATH_VERSION='sf-memory-math-1'
MAX_RECORDS=256
MAX_RECORD_BYTES=8192
MAX_SIGNAL_BYTES=32768
MAX_OBSERVATIONS=8
MAX_QUERY_NODES=32
MAX_QUERY_DEPTH=8
NUMERIC=('price','distance','points','ticks','percent','scalar','integer','boolean')
RESERVED_VARIABLES=('EntryPrice','EntryTime','InitialStop','InitialRisk','PositionProfit',
                    'BarsInPosition','LastExitReason','LastExitTime')
RESERVED_PHASES=('awaiting_execution','active','closed')


class Lifecycle(str,Enum):
    UNINITIALIZED='uninitialized'
    AVAILABLE='available'
    UNAVAILABLE='unavailable'
    EXPIRED='expired'
    INVALIDATED='invalidated'


@dataclass(frozen=True)
class ReferenceType:
    kind:str
    instrument:str


@dataclass(frozen=True,order=True)
class EvidenceReference:
    identity:str
    evaluation:str
    expression:str
    decision:str
    dataset:str
    revision:str
    calendar:str
    provenance:str
    source_prefix:str
    contract:str='sf-library-8'


@dataclass(frozen=True)
class Candle:
    identity:str
    instrument:str
    timeframe:str
    opened:str
    closed:str
    open:Decimal
    high:Decimal
    low:Decimal
    close:Decimal
    range:Decimal
    body:Decimal
    upper_wick:Decimal
    lower_wick:Decimal
    direction:str
    event:str
    rule:str
    namespace:str
    origin:str
    confirmation:str
    available_at:str
    evidence:EvidenceReference


@dataclass(frozen=True)
class MemoryKey:
    namespace:str
    event:str
    name:str

    def __post_init__(self):
        events.identifier(self.namespace);events.identifier(self.event);numbers.identifier(self.name)


@dataclass(frozen=True)
class Value:
    value:object
    type:object
    available_at:str
    evidence:tuple


@dataclass(frozen=True)
class MemoryRecord:
    version:str
    key:MemoryKey
    owner:events.Consumer
    status:Lifecycle
    data:Value


@dataclass(frozen=True)
class Signal:
    event:events.Event
    ordinal:int
    origin:Candle
    confirmation:Candle
    decision:Candle
    plan:tuple
    keys:tuple


@dataclass(frozen=True)
class OperationalState:
    namespace:str
    phase:str='waiting_signal'
    signals:tuple=()
    reason:str=''
    version:str=VERSION

    @property
    def identity(self):return events.digest(events.plain(self))

    def __post_init__(self):
        events.identifier(self.namespace)
        if self.version!=VERSION:raise ValueError('operational state version mismatch')
        if type(self.signals) is not tuple or len(self.signals)>MAX_RECORDS:raise ValueError('bounded state signal references required')
        for ref in self.signals:
            if type(ref) is not tuple or len(ref)!=2:raise ValueError('typed state event reference required')
            for value in ref:events.identifier(value)
        if self.reason:events.identifier(self.reason)
        if self.phase not in ('waiting_signal','signal_recorded','awaiting_decision','blocked'):
            raise ValueError('execution-dependent phase reserved')
        if self.phase=='waiting_signal' and self.signals:raise ValueError('waiting state has signals')
        if self.phase in ('signal_recorded','awaiting_decision') and not self.signals:raise ValueError('signal reference required')
        if self.phase=='blocked' and not self.reason:raise ValueError('blocked state needs reason')


@dataclass(frozen=True)
class Observation:
    name:str
    request:events.Request


@dataclass(frozen=True)
class Capture:
    request:events.Request
    observations:tuple=()


@dataclass(frozen=True)
class Result:
    status:str
    reason:str=''
    value:object=None


@dataclass(frozen=True)
class Literal:
    value:object
    kind:str='scalar'
    instrument:str|None=None


@dataclass(frozen=True)
class Ref:
    key:MemoryKey


@dataclass(frozen=True)
class Live:
    request:events.Request


@dataclass(frozen=True)
class Op:
    kind:str
    args:tuple


@dataclass(frozen=True)
class Elapsed:
    key:MemoryKey
    request:events.Request


def stamp(value):return timestamp(value).isoformat()


def reference(req,source_prefix):
    s=req.evaluation.snapshot;c=req.consumer
    evaluation=events.digest(events.semantic(req.evaluation))
    return EvidenceReference(events.digest((VERSION,evaluation,source_prefix)),evaluation,s.expression_identity,
                             s.decision,c.dataset,c.revision,s.calendar_identity,c.provenance,source_prefix)


class Memory:
    def __init__(self,*,opt_in=False,max_records=MAX_RECORDS,max_work=events.MAX_WORK,
                 max_entries=events.MAX_ENTRIES,max_evidence_bytes=events.MAX_EVIDENCE_BYTES):
        if opt_in is not True:raise ValueError('explicit operational memory opt-in required')
        self._ledger=events.Ledger(opt_in=True,max_records=max_records,max_work=max_work,
                                  max_entries=max_entries,max_evidence_bytes=max_evidence_bytes)
        self.max_records=max_records;self.max_work=max_work;self.max_entries=max_entries
        self.max_evidence_bytes=max_evidence_bytes
        self._records={};self._signals={};self._stored_bytes=0;self.last_cost={}

    @property
    def records(self):return tuple(self._records[k] for k in sorted(self._records,key=lambda k:(k.namespace,k.event,k.name)))

    @property
    def events(self):return self._ledger.records

    @property
    def signals(self):return tuple(sorted(self._signals.values(),key=lambda s:s.ordinal))

    def _budget(self):
        for value,maximum in ((self.max_records,MAX_RECORDS),(self.max_work,events.MAX_WORK),
                              (self.max_entries,events.MAX_ENTRIES),(self.max_evidence_bytes,events.MAX_EVIDENCE_BYTES)):
            if type(value) is not int or not 1<=value<=maximum:raise ValueError('operational quota cannot be enlarged')
        b=events.Budget(64*(len(self._records)+len(self.events)+len(self._signals))+8*len(self._ledger._prefixes),
                        self.max_work,self.max_entries,self.max_evidence_bytes)
        try:b.charge(work=256,bytes_=self._stored_bytes)
        except events.EvaluationLimitError:
            self._finish(b);raise
        b.references=len(self._records)+len(self.events)+3*len(self._signals)
        return b

    def _finish(self,b):
        self.last_cost=dict(work=b.work,entries=b.entries,evidence_bytes=b.bytes,evidence_references=b.references)

    def _charge_reference(self,b,count=1):
        b.references+=count
        if b.references>4096:raise events.EvaluationLimitError('combined memory/evidence reference limit')

    def _dataset(self,ds,decision,b):
        from .research.trading_calendar import TradingCalendar
        from .research.calendar_series import CalendarDataset
        if not isinstance(ds,CalendarDataset) or ds.calendar is None:raise ValueError('audited calendar dataset required')
        raw=events.encoded(ds.calendar.document)
        b.charge(4*len(raw)+32*len(ds.calendar.intervals),4*len(ds.calendar.intervals),len(raw))
        calendar=TradingCalendar(ds.calendar.document)
        for name in ('identity','instrument','first','until','sessions','intervals','interval_starts','session_starts'):
            if getattr(calendar,name)!=getattr(ds.calendar,name):raise ValueError('altered calendar metadata')
        at=timestamp(decision)
        if ds.source._bars!=ds._bars:raise ValueError('source/dataset history mismatch')
        for bar in ds._bars:
            b.charge(1)
            if bar.available>at:break
            if ds._by_time.get(bar.opened)!=bar or ds.source._by_time.get(bar.opened)!=bar:
                raise ValueError('altered source OHLC index')
        result=copy(ds);result.calendar=calendar
        return result

    def _context(self,ds,at,b):
        # Reserve causal source arrays before constructing a second context.
        count=0
        for bar in ds._bars:
            b.charge(1)
            if bar.available>timestamp(at):break
            count+=1
        b.charge(entries=4*count+16)
        if b.limit-b.work<1:raise events.EvaluationLimitError('combined context work')
        return IntegratedContext(ds,at,max_work=b.limit-b.work,manifests=[],metrics={})

    def _context_done(self,ctx,b):
        b.charge(ctx.work,ctx.modeled_entries())

    def _candle(self,ctx,event,role,b,evidence):
        tf=event.native_timeframe
        at=timestamp(event.origin if role=='origin' else event.confirmation if role=='confirmation' else event.decision)
        slots=ctx.slots(tf);b.charge(len(slots),2*len(slots))
        if role=='origin' and event.kind in ('time_gate','session_gate'):
            selected=[s for s in slots if s.start==at]
        elif role in ('origin','confirmation'):
            selected=[s for s in slots if s.end==at]
        else:selected=[ctx.select(tf,'closed',1,at)]
        if len(selected)!=1:raise ValueError('unresolved native candle')
        slot=selected[0]
        if slot.end>ctx.decision:raise DataUnavailable('signal_candle_not_available')
        bar=ctx.bar(slot,ctx.decision)
        if bar.available>ctx.decision:raise DataUnavailable('signal_candle_not_available')
        with localcontext(Context(prec=34)):
            candle=Candle(slot.identity,ctx.data.symbol,tf,slot.start.isoformat(),slot.end.isoformat(),
                bar.open,bar.high,bar.low,bar.close,bar.high-bar.low,abs(bar.close-bar.open),
                bar.high-max(bar.open,bar.close),min(bar.open,bar.close)-bar.low,
                'up' if bar.close>bar.open else 'down' if bar.close<bar.open else 'flat',
                event.identity,event.consumer.rule,event.namespace,event.origin,event.confirmation,
                max(event.available_at,bar.available.isoformat()),evidence)
        self._charge_reference(b);return candle

    def _verify(self,req,consumer,decision,b,ledger,*,historical=False):
        if type(req) is not events.Request or req.consumer!=consumer:raise ValueError('observation namespace mismatch')
        ev=req.evaluation
        if type(ev) is not events.Evaluation:raise ValueError('verified integral observation required')
        if stamp(req.decision)!=ev.snapshot.decision or ev.snapshot.decision>decision:raise ValueError('premature observation')
        events.inspect_json(req.envelope);n=len(events.encoded(req.envelope))
        b.charge(65536+8*n,bytes_=4*n)
        ds=self._dataset(req.dataset,req.decision,b)
        if ds.calendar is None or ds.symbol!=req.envelope['document']['primary']['instrument']:
            raise ValueError('observation instrument mismatch')
        scope=(consumer.dataset,consumer.revision,consumer.provenance,consumer.calendar_version,ds.calendar.identity,ds.symbol)
        previous=ledger._prefixes.get(scope)
        if previous is None:raise ValueError('observation has no admitted causal scope')
        if not historical and events.history_digest(ds,previous[0],b)!=previous[1]:raise ValueError('observation revision mismatch')
        if not 0<=ev.snapshot.work<=events.MAX_WORK or not 0<=ev.snapshot.temporary_peak_entries<=events.MAX_ENTRIES:
            raise ValueError('invalid observation counters')
        raw=events.encoded(events.semantic(ev));b.charge(ev.snapshot.work+4*len(raw),
            ev.snapshot.temporary_peak_entries+(len(raw)+511)//512,len(raw))
        events.verify_bundle(ev.snapshot)
        if b.limit-b.work<1:raise events.EvaluationLimitError('combined observation replay work')
        actual=events.library.evaluate(req.envelope,ds,req.decision,opt_in=True,max_work=b.limit-b.work)
        other=events.encoded(events.semantic(actual));b.charge(actual.snapshot.work,
            actual.snapshot.temporary_peak_entries+(len(other)+511)//512,
            len(other)+2*actual.snapshot.selection_metrics.get('temporal_key_hash_bytes',0))
        self._charge_reference(b,2*sum(len(getattr(actual.snapshot,n)) for n in
            ('observations','buffers','temporal_proofs','boolean_definitions','boolean_observations','structural_sources',
             'structural_observations','confirmed_structures','zone_definitions','zones','interaction_candles',
             'contacts','frozen_references','selection_proofs')))
        if raw!=other:raise ValueError('observation evidence/replay mismatch')
        if actual.status!='available':raise DataUnavailable('observation unavailable')
        if actual.type.kind not in NUMERIC:raise ValueError('unsupported memory value type')
        value=actual.value
        if actual.type.kind=='integer':
            if value!=int(value):raise ValueError('nonintegral integer observation')
            value=int(value)
        return Value(value,types.lift(actual.type),actual.snapshot.decision,
                     (reference(req,events.history_digest(ds,req.decision,b)),))

    def capture(self,captures):
        if type(captures) not in (tuple,list) or not 1<=len(captures)<=events.MAX_EVENTS:
            raise ValueError('bounded nonempty capture batch required')
        budget=None
        try:
            budget=self._budget()
            for item in captures:
                if type(item) is not Capture or type(item.request) is not events.Request:raise ValueError('typed capture required')
                if type(item.observations) is not tuple or len(item.observations)>MAX_OBSERVATIONS:raise ValueError('observation count bound')
                names=[]
                for ob in item.observations:
                    if type(ob) is not Observation:raise ValueError('typed observation required')
                    numbers.identifier(ob.name);names.append(ob.name)
                    if ob.name.startswith('Signal') or ob.name in RESERVED_VARIABLES or ob.name in ('EventIdentity','EvidenceReference','ConfirmationCandle','DecisionCandle'):
                        raise ValueError('reserved memory name')
                if len(set(names))!=len(names):raise ValueError('duplicate observation name')
            # Rebuild calendar plans from their document and verify source indexes
            # before either the event replay or the OHLC capture can use them.
            captures=tuple(Capture(replace(c.request,dataset=self._dataset(c.request.dataset,c.request.decision,budget)),c.observations)
                           for c in captures)
            staged=copy(self._ledger)
            staged.max_work=self.max_work-budget.work
            ledger_entries=64*len(self.events)+8*len(self._ledger._prefixes)
            staged.max_entries=self.max_entries-(budget.entries-ledger_entries)
            staged.max_evidence_bytes=self.max_evidence_bytes-budget.bytes
            if min(staged.max_work,staged.max_entries,staged.max_evidence_bytes)<1:raise events.EvaluationLimitError('combined capture reservation')
            outcomes=staged.consume([c.request for c in captures])
            cost=staged.last_cost
            budget.charge(cost['work'],cost['entries']-ledger_entries,cost['evidence_bytes'])
            self._charge_reference(budget,cost['evidence_references'])
            if any(r.status in ('blocked','rejected','unavailable') for r in outcomes):
                self._finish(budget);return tuple(Result(r.status,r.reason) for r in outcomes)
            records=dict(self._records);signals=dict(self._signals);results=[]
            for attempt in outcomes:
                event=attempt.event
                if event is None:
                    results.append(Result(attempt.status,attempt.reason));continue
                items=[c for c in captures if c.request.consumer==event.consumer and
                       c.request.evaluation.snapshot.expression_identity==event.producer_expression and
                       stamp(c.request.decision)==event.decision]
                if not items:raise ValueError('unresolved capture producer')
                def plan(item):return tuple(sorted((o.name,o.request.evaluation.snapshot.expression_identity,stamp(o.request.decision)) for o in item.observations))
                if any(plan(c)!=plan(items[0]) for c in items):raise ValueError('conflicting duplicate capture plans')
                item=items[0];signal_key=(event.namespace,event.identity)
                verified_observations={o.name:self._verify(o.request,event.consumer,event.decision,budget,staged)
                                       for o in item.observations}
                if attempt.status=='duplicate':
                    if signal_key not in signals:raise ValueError('consumed event without memory')
                    signal=signals[signal_key]
                    if signal.plan!=plan(item):raise ValueError('frozen observation plan cannot be replaced')
                    results.append(Result('duplicate','memory unchanged',signal));continue
                req=item.request;capture_reference=reference(req,events.history_digest(req.dataset,event.decision,budget))
                ctx=self._context(req.dataset,event.decision,budget)
                origin=self._candle(ctx,event,'origin',budget,capture_reference)
                confirmation=self._candle(ctx,event,'confirmation',budget,capture_reference)
                # Consumer candle uses the explicitly declared primary timeframe.
                decision_tf=req.envelope['document']['primary']['timeframe']
                decision=self._candle(ctx,replace(event,native_timeframe=decision_tf),'decision',budget,capture_reference)
                self._context_done(ctx,budget)
                # Source availability and operational publication are different.
                # A late capture cannot make memory readable before consumption.
                ref=(capture_reference,);available=event.decision
                fields={'SignalCandle':Value(origin,ReferenceType('candle_ref',event.instrument),available,ref),
                    'ConfirmationCandle':Value(confirmation,ReferenceType('candle_ref',event.instrument),available,ref),
                    'DecisionCandle':Value(decision,ReferenceType('candle_ref',event.instrument),available,ref),
                    'SignalTime':Value(origin.closed,ReferenceType('instant',event.instrument),available,ref),
                    'EventIdentity':Value(event.identity,ReferenceType('event_id',event.instrument),available,ref),
                    'EvidenceReference':Value(capture_reference,ReferenceType('evidence_ref',event.instrument),available,ref)}
                for name,attr,kind in (('SignalPrice','close','price'),('SignalOpen','open','price'),
                    ('SignalHigh','high','price'),('SignalLow','low','price'),('SignalRange','range','distance'),
                    ('SignalBody','body','distance'),('SignalUpperWick','upper_wick','distance'),('SignalLowerWick','lower_wick','distance')):
                    fields[name]=Value(getattr(origin,attr),types.literal_type(kind,event.instrument),available,ref)
                fields.update({name:replace(value,available_at=max(value.available_at,available))
                               for name,value in verified_observations.items()})
                keys=[]
                for name,value in sorted(fields.items()):
                    key=MemoryKey(event.namespace,event.identity,name)
                    record=MemoryRecord(VERSION,key,event.consumer,Lifecycle.AVAILABLE,value)
                    size=len(events.encoded(events.plain(record),MAX_RECORD_BYTES))
                    if key in records:raise ValueError('frozen memory overwrite')
                    if len(records)+len(staged.records)>=self.max_records:raise events.EvaluationLimitError('combined event/memory record count')
                    budget.charge(64+size//64,64,size);self._charge_reference(budget)
                    records[key]=record;keys.append(key)
                signal=Signal(event,attempt.ordinal,origin,confirmation,decision,plan(item),tuple(keys))
                budget.charge(128,64,len(events.encoded(events.plain(signal),MAX_SIGNAL_BYTES)))
                signals[signal_key]=signal;results.append(Result('accepted','consumption and memory committed together',signal))
            # All prepared changes become visible only after the final capacity check.
            stored_bytes=sum(len(events.encoded(events.plain(r),MAX_RECORD_BYTES)) for r in records.values())
            stored_bytes+=sum(len(events.encoded(events.plain(s),MAX_SIGNAL_BYTES)) for s in signals.values())
            if stored_bytes>self.max_evidence_bytes:raise events.EvaluationLimitError('retained memory bytes')
            staged.max_work=self.max_work;staged.max_entries=self.max_entries;staged.max_evidence_bytes=self.max_evidence_bytes
            self._ledger,self._records,self._signals,self._stored_bytes=staged,records,signals,stored_bytes
        except events.EvaluationLimitError as exc:results=[Result('blocked',str(exc))]
        except DataUnavailable as exc:results=[Result('unavailable',exc.reason)]
        except (ValueError,TypeError,KeyError,AttributeError,DecimalException) as exc:results=[Result('rejected',str(exc))]
        finally:
            if budget is not None:self._finish(budget)
        return tuple(results)

    def _read(self,key,consumer,decision,b):
        if type(key) is not MemoryKey or type(consumer) is not events.Consumer:raise ValueError('typed memory address required')
        b.charge(16)
        record=self._records.get(key)
        if record is None:
            if key.name in RESERVED_VARIABLES:return Result('unavailable','execution/financial contract reserved')
            return Result('uninitialized','memory record not initialized')
        if record.owner!=consumer:raise ValueError('memory belongs to another strategy/instance/rule')
        if record.data.available_at>decision:raise ValueError('memory not yet available')
        return Result(record.status.value,'',record.data)

    def read(self,key,consumer,decision):
        b=None
        try:
            b=self._budget();result=self._read(key,consumer,stamp(decision),b)
        except events.EvaluationLimitError as exc:result=Result('blocked',str(exc))
        except (ValueError,TypeError,KeyError) as exc:result=Result('rejected',str(exc))
        if b is not None:self._finish(b)
        return result

    def state(self,consumer):
        if type(consumer) is not events.Consumer:raise ValueError('operational consumer required; mathematical state is not operational state')
        b=self._budget();b.charge(len(self._signals),2*len(self._signals)+4);self._finish(b)
        refs=tuple((s.event.namespace,s.event.identity) for s in self.signals if s.event.consumer==consumer)
        return OperationalState(consumer.namespace,'signal_recorded' if refs else 'waiting_signal',refs)

    def evaluate(self,consumer,decision,expression,*,opt_in=False,version=MATH_VERSION):
        if opt_in is not True:raise ValueError('explicit memory-math opt-in required')
        if version!=MATH_VERSION:raise ValueError('unsupported memory-math version')
        b=None
        try:
            decision=stamp(decision);b=self._budget();nodes=0
            def ev(node,depth=0):
                nonlocal nodes
                nodes+=1;b.charge(32,64)
                if depth>MAX_QUERY_DEPTH or nodes>MAX_QUERY_NODES:raise events.EvaluationLimitError('memory query complexity')
                if type(node) is Ref:
                    result=self._read(node.key,consumer,decision,b)
                    if result.status!='available':raise DataUnavailable(result.status)
                    return result.value
                if type(node) is Literal:
                    if node.kind not in NUMERIC:raise ValueError('unsupported query literal')
                    t=types.literal_type(node.kind,node.instrument);v=types.literal(node.value,node.kind)
                    value=v if node.kind=='boolean' else numbers.number(v)
                    return Value(value,t,decision,())
                if type(node) is Live:return self._verify(node.request,consumer,decision,b,self._ledger)
                if type(node) is Elapsed:
                    r=self._read(node.key,consumer,decision,b)
                    if r.status!='available':raise DataUnavailable(r.status)
                    if r.value.type.kind!='candle_ref':raise ValueError('elapsed requires candle reference')
                    live_value=self._verify(node.request,consumer,decision,b,self._ledger)
                    if stamp(node.request.decision)!=decision:raise ValueError('elapsed evidence must bind query decision')
                    candle=r.value.value;ctx=self._context(node.request.dataset,decision,b)
                    slots=ctx.slots(candle.timeframe);b.charge(len(slots),2*len(slots))
                    selected=[s for s in slots if candle.available_at<s.end.isoformat()<=decision]
                    for slot in selected:ctx.bar(slot,ctx.decision)
                    self._context_done(ctx,b)
                    count_type=types.ValueType('integer',candle.instrument,contexts=((candle.instrument,candle.timeframe),),
                        observation_context=(candle.instrument,candle.timeframe,candle.evidence.calendar,'count'))
                    return Value(len(selected),count_type,decision,
                                 tuple(sorted(set(r.value.evidence+live_value.evidence))))
                if type(node) is not Op or type(node.args) is not tuple or len(node.args)!=2:raise ValueError('bounded binary memory operation required')
                if node.kind not in ('add','sub','mul','div','gt','ge','lt','le','eq','ne'):raise ValueError('unsupported memory operation')
                a,c=(ev(x,depth+1) for x in node.args)
                if isinstance(a.type,ReferenceType) or isinstance(c.type,ReferenceType):raise ValueError('references/instants are not numeric')
                if node.kind in ('add','sub','mul','div'):
                    t=types.arithmetic(node.kind,a.type,c.type)
                    with localcontext(Context(prec=34)):
                        if node.kind=='add':value=a.value+c.value
                        elif node.kind=='sub':value=a.value-c.value
                        elif node.kind=='mul':value=a.value*c.value
                        else:value=a.value/c.value
                    value=numbers.number(value)
                else:
                    types.compatible(a.type,c.type);t=types.boolean(a.type,c.type)
                    import operator
                    value=getattr(operator,dict(gt='gt',ge='ge',lt='lt',le='le',eq='eq',ne='ne')[node.kind])(a.value,c.value)
                return Value(value,t,max(a.available_at,c.available_at),tuple(sorted(set(a.evidence+c.evidence))))
            value=ev(expression);raw=events.encoded(events.plain(value))
            b.charge(len(raw)//64,bytes_=len(raw));result=Result('available','',value)
        except events.EvaluationLimitError as exc:result=Result('blocked',str(exc))
        except DataUnavailable as exc:result=Result('unavailable',exc.reason)
        except (ValueError,TypeError,KeyError,AttributeError,DecimalException) as exc:result=Result('rejected',str(exc))
        if b is not None:self._finish(b)
        return result

    def resolve(self,key,consumer,request):
        """Verify a caller-retained original evaluation against a frozen reference."""
        b=None
        try:
            b=self._budget();record=self._records.get(key)
            at=record.data.available_at if record is not None else stamp(request.decision)
            r=self._read(key,consumer,at,b)
            if r.status!='available':self._finish(b);return r
            ds=self._dataset(request.dataset,request.decision,b)
            expected=reference(request,events.history_digest(ds,request.decision,b))
            if expected not in r.value.evidence:raise ValueError('unresolved memory evidence identity')
            # Resolve the exact original proof, not a claim that its old prefix
            # includes observations added after capture. Live reads still enforce
            # continuity with the current committed prefix.
            self._verify(request,consumer,stamp(request.decision),b,self._ledger,historical=True)
            result=Result('available','resolvable original evidence',expected)
        except events.EvaluationLimitError as exc:result=Result('blocked',str(exc))
        except DataUnavailable as exc:result=Result('unavailable',exc.reason)
        except (ValueError,TypeError,KeyError,AttributeError) as exc:result=Result('rejected',str(exc))
        if b is not None:self._finish(b)
        return result
