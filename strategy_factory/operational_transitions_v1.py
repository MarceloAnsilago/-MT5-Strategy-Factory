"""sf-operational-transitions-1: deterministic offline, atomic, opt-in evolution.

No historical runtime is modified. Each candidate uses a private B memory; only
one explicitly resolved transition is published per causal decision. No external writes,
clock, random state, user callbacks, orders, positions or persistent restoration.
"""
from copy import copy
from dataclasses import dataclass,replace
from datetime import timedelta
import json
from . import operational_memory_v1 as memory

events=memory.events
VERSION='sf-operational-transitions-1'
MAX_STATES=8
MAX_RULES=16
MAX_INPUTS=8
MAX_ALIASES=8
MAX_AUDITS=128
MAX_AUDIT_BYTES=32768
MAX_CHAIN=1
ACTIONS=('preserve','capture','replace','invalidate','expire','reset')
RESERVED=memory.RESERVED_PHASES+('position','position_open','execution')


@dataclass(frozen=True)
class Slot:
    alias:str
    name:str


@dataclass(frozen=True)
class Parameter:
    name:str


@dataclass(frozen=True)
class Current:
    name:str


@dataclass(frozen=True)
class Truth:
    value:bool=True


@dataclass(frozen=True)
class BooleanInput:
    name:str


@dataclass(frozen=True)
class Predicate:
    expression:object


@dataclass(frozen=True)
class Logic:
    kind:str
    args:tuple


@dataclass(frozen=True)
class After:
    seconds:int
    alias:str='signal'


def identifier(x):return memory.numbers.identifier(x)


def _guard_schema(node,depth=0,counter=None):
    counter=counter if counter is not None else [0];counter[0]+=1
    if depth>8 or counter[0]>32:raise ValueError('transition condition complexity')
    if type(node) is Truth:
        if type(node.value) is not bool:raise ValueError('boolean declaration required')
    elif type(node) is BooleanInput:identifier(node.name)
    elif type(node) is After:
        identifier(node.alias)
        if type(node.seconds) is not int or not 0<=node.seconds<=31536000:raise ValueError('bounded temporal delay required')
    elif type(node) is Logic:
        if node.kind not in ('and','or','not') or type(node.args) is not tuple or not 1<=len(node.args)<=8:
            raise ValueError('closed logical condition required')
        if node.kind=='not' and len(node.args)!=1:raise ValueError('not arity')
        for child in node.args:_guard_schema(child,depth+1,counter)
    elif type(node) is Predicate:_math_schema(node.expression,depth+1,counter)
    else:raise ValueError('arbitrary transition condition forbidden')


def _math_schema(node,depth,counter):
    counter[0]+=1
    if depth>8 or counter[0]>32:raise ValueError('transition math complexity')
    if type(node) is Slot:identifier(node.alias);identifier(node.name)
    elif type(node) in (Parameter,Current):identifier(node.name)
    elif type(node) is memory.Literal:
        if node.kind not in memory.NUMERIC:raise ValueError('unsupported parameter type')
        memory.types.literal_type(node.kind,node.instrument);memory.types.literal(node.value,node.kind)
    elif type(node) is memory.Op:
        if type(node.args) is not tuple or len(node.args)!=2 or node.kind not in ('add','sub','mul','div','gt','ge','lt','le','eq','ne'):
            raise ValueError('closed binary memory-math operation required')
        for child in node.args:_math_schema(child,depth+1,counter)
    else:raise ValueError('arbitrary mathematical execution forbidden')


def _requires_time(node,alias):
    if type(node) is After:return node.alias==alias
    if type(node) is Logic:
        if node.kind=='and':return any(_requires_time(x,alias) for x in node.args)
        if node.kind=='or':return all(_requires_time(x,alias) for x in node.args)
    return False


@dataclass(frozen=True)
class Rule:
    name:str
    source:str
    target:str
    trigger:str
    action:str='preserve'
    guard:object=Truth()
    alias:str='signal'
    priority:int|None=None
    trigger_kind:str='event'
    persistent_policy:str|None=None
    intent:str='neutral'


@dataclass(frozen=True)
class Definition:
    name:str
    instrument:str
    calendar:str
    states:tuple
    initial:str
    rules:tuple
    parameters:tuple=()
    conflict:str='reject'
    allow_reset:bool=False
    chain_limit:int=1
    version:str=VERSION

    def __post_init__(self):
        identifier(self.name);events.identifier(self.instrument);events.identifier(self.calendar)
        if self.version!=VERSION or type(self.chain_limit) is not int or self.chain_limit!=MAX_CHAIN:raise ValueError('unsupported transition version/chain limit')
        if type(self.states) is not tuple or not 1<=len(self.states)<=MAX_STATES or len(set(self.states))!=len(self.states):raise ValueError('bounded unique states required')
        for phase in self.states:
            identifier(phase)
            if phase.lower() in RESERVED:raise ValueError('financial execution state reserved')
        if self.initial not in self.states:raise ValueError('declared initial state required')
        if type(self.rules) is not tuple or not 1<=len(self.rules)<=MAX_RULES:raise ValueError('bounded declarative rules required')
        if self.conflict not in ('reject','priority') or type(self.allow_reset) is not bool:raise ValueError('explicit conflict/reset policy required')
        if type(self.parameters) is not tuple or len(self.parameters)>16:raise ValueError('bounded parameters required')
        params={}
        for pair in self.parameters:
            if type(pair) is not tuple or len(pair)!=2:raise ValueError('typed parameter pair required')
            name,value=pair;identifier(name)
            if name in params or type(value) is not memory.Literal:raise ValueError('unique typed fixed parameters required')
            _math_schema(value,0,[0]);params[name]=value
        names=set()
        for rule in self.rules:
            if type(rule) is not Rule:raise ValueError('declarative rule required')
            for value in (rule.name,rule.trigger,rule.alias):identifier(value)
            if rule.alias=='trigger':raise ValueError('trigger is a reserved candidate alias')
            if rule.name in names:raise ValueError('duplicate transition rule')
            names.add(rule.name)
            if rule.source not in self.states or rule.target not in self.states or rule.action not in ACTIONS:raise ValueError('invalid state/action edge')
            if rule.trigger_kind not in ('event','condition'):raise ValueError('explicit trigger kind required')
            if rule.intent not in ('neutral','buy','sell'):raise ValueError('intent annotation is not an order')
            if rule.priority is not None and (type(rule.priority) is not int or not 0<=rule.priority<=255):raise ValueError('bounded explicit priority required')
            if self.conflict=='priority' and rule.priority is None:raise ValueError('priority policy requires declared priorities')
            if rule.trigger_kind=='condition':
                if rule.persistent_policy!='once_per_decision' or rule.action in ('capture','replace'):
                    raise ValueError('condition policy required; condition cannot invent a signal event')
            elif rule.persistent_policy is not None:raise ValueError('event is not a persistent condition')
            if rule.action=='reset' and (not self.allow_reset or rule.target!=self.initial):raise ValueError('reset not authorized')
            if rule.action=='expire' and not _requires_time(rule.guard,rule.alias):raise ValueError('expiration requires an unavoidable temporal condition for its signal')
            _guard_schema(rule.guard)
        reachable={self.initial}
        while True:
            expanded=reachable|{r.target for r in self.rules if r.source in reachable}
            if expanded==reachable:break
            reachable=expanded
        if reachable!=set(self.states):raise ValueError('unreachable declared states')
        # Admission also bounds the full definition before canonical hashing.
        events.encoded(events.plain(self),65536)

    @property
    def identity(self):
        # Declaration order is not an implicit priority.
        return events.digest(dict(version=self.version,name=self.name,instrument=self.instrument,calendar=self.calendar,
            states=sorted(self.states),initial=self.initial,rules=events.plain(sorted(self.rules,key=lambda r:r.name)),
            parameters=events.plain(sorted(self.parameters)),conflict=self.conflict,allow_reset=self.allow_reset,chain_limit=self.chain_limit))


@dataclass(frozen=True)
class Input:
    name:str
    capture:memory.Capture
    kind:str='event'


@dataclass(frozen=True)
class Decision:
    at:str
    inputs:tuple


@dataclass(frozen=True)
class State:
    namespace:str
    definition:str
    phase:str
    aliases:tuple=()
    generation:int=0
    decision:str|None=None
    native_watermark:str|None=None
    memory_identity:str=''
    audit_root:str=''
    version:str=VERSION

    @property
    def identity(self):return events.digest(events.plain(self))


@dataclass(frozen=True)
class Change:
    key:memory.MemoryKey
    previous:str
    current:str
    evidence:tuple


@dataclass(frozen=True)
class Receipt:
    identity:str
    previous:str
    current:str
    rule:str
    trigger_kind:str
    native_event:tuple|None
    decision:str
    material:str
    evidence:tuple
    changes:tuple
    future_effects:tuple=()


@dataclass(frozen=True)
class Outcome:
    status:str
    reason:str
    previous:State
    current:State
    receipt:Receipt|None=None
    attempts:tuple=()
    cost:tuple=()


@dataclass(frozen=True)
class _Head:
    state:State
    book:object
    receipts:tuple=()
    seen:tuple=()


@dataclass(frozen=True)
class ReplayResult:
    verified:bool
    state:State
    receipts:tuple
    records:tuple
    outcomes:tuple
    cumulative_work:int
    integrity_status:str
    verification_cost:tuple


def _fork(book):
    result=copy(book);result._ledger=copy(book._ledger)
    result._records=dict(book._records);result._signals=dict(book._signals)
    result._ledger._records=dict(book._ledger._records)
    result._ledger._prefixes=dict(book._ledger._prefixes);result._ledger._watermarks=dict(book._ledger._watermarks)
    result.last_cost={};return result


def _memory_identity(book):
    return events.digest(events.plain(dict(records=book.records,signals=book.signals,consumed=book.events,
        prefixes=sorted(book._ledger._prefixes.items()),watermarks=sorted(book._ledger._watermarks.items()))))


class Engine:
    def __init__(self,definition,consumer,*,opt_in=False,max_records=256,max_work=2000000,max_entries=100000,max_evidence_bytes=1048576):
        if opt_in is not True:raise ValueError('explicit transition opt-in required')
        if type(definition) is not Definition or type(consumer) is not events.Consumer:raise ValueError('typed definition and operational consumer required')
        self._definition=definition;self._consumer=consumer
        self._limits=(max_records,max_work,max_entries,max_evidence_bytes)
        book=memory.Memory(opt_in=True,max_records=max_records,max_work=max_work,max_entries=max_entries,max_evidence_bytes=max_evidence_bytes)
        namespace=events.digest((VERSION,consumer.namespace,definition.identity))
        state=State(namespace,definition.identity,definition.initial,memory_identity=_memory_identity(book),
                    audit_root=events.digest((VERSION,'initial',namespace)))
        self._initial=state;self._head=_Head(state,book);self.last_cost={}

    @property
    def definition(self):return self._definition
    @property
    def consumer(self):return self._consumer

    @property
    def state(self):return self._head.state
    @property
    def receipts(self):return self._head.receipts
    @property
    def records(self):return self._head.book.records
    @property
    def events(self):return self._head.book.events
    @property
    def signals(self):return self._head.book.signals

    def _new_budget(self):
        return events.Budget(0,self._limits[1],self._limits[2],self._limits[3])

    def _budget(self,head,b):
        for value,maximum in zip(self._limits,(256,2000000,100000,1048576)):
            if type(value) is not int or not 1<=value<=maximum:raise ValueError('transition quota cannot be enlarged')
        _,work,entries,bytes_=self._limits
        raw=events.encoded(events.plain((self.definition,head.state,head.receipts,head.seen)))
        b.charge(512+4*len(raw),64*(len(head.receipts)+len(head.state.aliases)+2),len(raw));b.references=len(head.receipts)
        b.charge(entries=64*(len(head.book.records)+len(head.book.events)+len(head.book.signals))+8*len(head.book._ledger._prefixes),
                 bytes_=head.book._stored_bytes)
        b.used_observations=set()
        b.guard_cache={}
        return b

    def _limits_for(self,book,b,head):
        records,work,entries,bytes_=self._limits
        remaining=(records-len(head.receipts)-len(head.state.aliases)-2,work-b.work,entries-b.entries,bytes_-b.bytes)
        if min(remaining)<1:raise events.EvaluationLimitError('combined transition reservation')
        book.max_records,book.max_work,book.max_entries,book.max_evidence_bytes=remaining

    def _add_cost(self,b,book):
        cost=book.last_cost
        if not cost:raise ValueError('missing memory cost')
        b.charge(cost['work'],cost['entries'],cost['evidence_bytes']);b.references+=cost['evidence_references']
        if b.references>4096:raise events.EvaluationLimitError('combined transition references')

    def _guard(self,guard,book,aliases,inputs,trigger,verified,b,head,decision):
        if type(guard) is Truth:return guard.value,()
        if type(guard) is BooleanInput:
            if guard.name!=trigger.name:raise ValueError('boolean input must be the verified trigger')
            value=verified
            if value.type.kind!='boolean' or type(value.value) is not bool:raise ValueError('boolean condition required')
            return value.value,value.evidence
        if type(guard) is Logic:
            values=[self._guard(x,book,aliases,inputs,trigger,verified,b,head,decision) for x in guard.args]
            b.charge(len(values)*16,8*len(values))
            refs=tuple(sorted({r for _,rs in values for r in rs}))
            return (not values[0][0] if guard.kind=='not' else all(v for v,_ in values) if guard.kind=='and' else any(v for v,_ in values)),refs
        if type(guard) is After:
            if guard.alias not in aliases:raise memory.DataUnavailable('temporal signal not initialized')
            ns,event=aliases[guard.alias];record=book._records[memory.MemoryKey(ns,event,'SignalTime')]
            self._limits_for(book,b,head);result=book.read(record.key,record.owner,decision);self._add_cost(b,book)
            if result.status!='available':raise memory.DataUnavailable(result.status)
            at=memory.timestamp(result.value.available_at)+timedelta(seconds=guard.seconds)
            return memory.timestamp(decision)>=at,tuple(sorted(set(result.value.evidence+verified.evidence)))
        owners=set();params=dict(self.definition.parameters)
        def compile_node(node):
            if type(node) is Slot:
                if node.alias not in aliases:raise memory.DataUnavailable('signal alias not initialized')
                ns,event=aliases[node.alias];key=memory.MemoryKey(ns,event,node.name)
                if key in book._records:owners.add(book._records[key].owner)
                else:owners.add(trigger.capture.request.consumer)
                return memory.Ref(key)
            if type(node) is Parameter:
                if node.name not in params:raise ValueError('undeclared transition parameter')
                return params[node.name]
            if type(node) is Current:
                if node.name not in inputs:raise ValueError('missing declared current observation')
                if inputs[node.name].kind!='observation':raise ValueError('use BooleanInput for an already verified trigger')
                b.used_observations.add(node.name)
                req=inputs[node.name].capture.request;owners.add(req.consumer);return memory.Live(req)
            if type(node) is memory.Op:return memory.Op(node.kind,tuple(compile_node(x) for x in node.args))
            return node
        expression=compile_node(guard.expression)
        if len(owners)>1:raise ValueError('single producer scope required per memory-math predicate')
        owner=next(iter(owners),trigger.capture.request.consumer)
        cache_key=events.digest(events.plain((guard,trigger.name,owner,decision)))
        b.charge(16)
        if cache_key in b.guard_cache:return b.guard_cache[cache_key]
        self._limits_for(book,b,head);result=book.evaluate(owner,decision,expression,opt_in=True);self._add_cost(b,book)
        if result.status=='blocked':raise events.EvaluationLimitError(result.reason)
        if result.status=='unavailable':raise memory.DataUnavailable(result.reason)
        if result.status!='available':raise ValueError(result.reason)
        if result.value.type.kind!='boolean' or type(result.value.value) is not bool:raise ValueError('transition condition must be typed boolean')
        value=(result.value.value,result.value.evidence)
        b.charge(entries=16,bytes_=len(events.encoded(events.plain(value))))
        b.guard_cache[cache_key]=value;return value

    def _prepare(self,head,decision):
        b=None;attempts=[]
        try:
            b=self._new_budget();self._budget(head,b)
            if type(decision) is not Decision or type(decision.inputs) is not tuple or not 1<=len(decision.inputs)<=MAX_INPUTS:raise ValueError('bounded explicit causal decision required')
            at=memory.stamp(decision.at)
            if head.state.definition!=self.definition.identity or head.state.namespace!=events.digest((VERSION,self.consumer.namespace,self.definition.identity)):
                raise ValueError('definition/consumer changed without new namespace')
            if head.state.memory_identity!=self._fingerprint(head.book,b):raise ValueError('operational memory integrity mismatch')
            if head.state.decision and at<head.state.decision:raise ValueError('out-of-order decision')
            inputs={};eligible=[];duplicates=[];seen=dict(head.seen);verified_inputs=[];conditions=[]
            for inp in decision.inputs:
                if type(inp) is not Input or type(inp.capture) is not memory.Capture:raise ValueError('typed transition input required')
                identifier(inp.name)
                if inp.name in inputs or inp.kind not in ('event','condition','observation'):raise ValueError('unique typed input names required')
                req=inp.capture.request
                if type(req) is not events.Request or req.consumer.namespace!=self.consumer.namespace:raise ValueError('strategy/instance/revision namespace mismatch')
                if memory.stamp(req.decision)!=at:raise ValueError('input must bind the causal decision')
                if req.dataset.symbol!=self.definition.instrument or req.dataset.calendar.identity!=self.definition.calendar:raise ValueError('instrument/calendar mismatch')
                if inp.kind=='condition' and req.mode!='persistent':raise ValueError('explicit persistent condition required')
                if inp.kind=='event' and req.mode=='persistent':raise ValueError('persistent truth is not an event')
                if inp.kind!='event' and inp.capture.observations:raise ValueError('non-event input cannot silently capture observations')
                inputs[inp.name]=inp
            if not any(i.kind!='observation' for i in inputs.values()):raise ValueError('verified triggering input required')
            # Presentation order is canonical; choice below never uses this order.
            for inp in sorted(inputs.values(),key=lambda x:x.name):
                if inp.kind=='observation':continue
                rules=[r for r in self.definition.rules if r.trigger==inp.name and r.trigger_kind==inp.kind]
                if not rules:raise ValueError('undeclared triggering input')
                branch=_fork(head.book);self._limits_for(branch,b,head)
                result=branch.capture([inp.capture]);self._add_cost(b,branch)
                if len(result)!=1:raise ValueError('ambiguous capture result')
                captured=result[0]
                if captured.status=='blocked':raise events.EvaluationLimitError(captured.reason)
                if captured.status=='unavailable':raise memory.DataUnavailable(captured.reason)
                if captured.status=='rejected':raise ValueError(captured.reason)
                req=inp.capture.request;native=None;signal=None
                scope=(req.consumer.dataset,req.consumer.revision,req.consumer.provenance,req.consumer.calendar_version,
                       req.dataset.calendar.identity,req.dataset.symbol)
                horizon,prefix=branch._ledger._prefixes[scope]
                if horizon!=at:raise ValueError('verified input prefix must bind decision')
                input_reference=memory.reference(req,prefix)
                input_native=(captured.value.event.namespace,captured.value.event.identity) if inp.kind=='event' and captured.status in ('accepted','duplicate') else None
                verified_inputs.append((inp.name,inp.kind,captured.status,req.consumer,input_native,input_reference))
                if inp.kind=='event':
                    if captured.status=='no_event':attempts.append((inp.name,'no_event'));continue
                    if captured.status not in ('accepted','duplicate'):raise ValueError('native event required')
                    signal=captured.value;native=(signal.event.namespace,signal.event.identity)
                    token=events.digest(('event',native))
                    evidence=(signal.origin.evidence,)
                else:
                    if captured.status not in ('persistent','no_event'):raise ValueError('verified boolean condition required')
                    evidence=(input_reference,)
                    token=events.digest(('condition',req.consumer.namespace,req.evaluation.snapshot.expression_identity,at))
                    if captured.status=='no_event':attempts.append((inp.name,'condition_false'));continue
                if token in seen:
                    duplicates.append(seen[token]);attempts.append((inp.name,'duplicate'));continue
                if head.state.decision==at:raise ValueError('same-decision chain/conflicting extension forbidden')
                if native and head.state.native_watermark and signal.event.available_at<head.state.native_watermark:
                    raise ValueError('late native event precedes committed availability')
                verified=memory.Value(req.evaluation.value,memory.types.lift(req.evaluation.type),at,evidence)
                for rule in rules:
                    if rule.source!=head.state.phase:continue
                    aliases=dict(head.state.aliases)
                    if signal:aliases['trigger']=native
                    enabled,refs=self._guard(rule.guard,branch,aliases,inputs,inp,verified,b,head,at)
                    conditions.append((rule.name,enabled,refs))
                    attempts.append((rule.name,'enabled' if enabled else 'false'))
                    if enabled:eligible.append((rule,branch,signal,native,token,tuple(sorted(set(refs+evidence)))))
            if {name for name,i in inputs.items() if i.kind=='observation'}-b.used_observations:raise ValueError('unused/unverified observation input')
            if not eligible:
                status='duplicate' if duplicates else 'no_transition'
                return head,Outcome(status,'no new enabled transition',head.state,head.state,attempts=tuple(sorted(attempts)),cost=self._cost(b))
            if len(eligible)>1:
                if self.definition.conflict!='priority':raise ValueError('enabled transition conflict without explicit policy')
                top=max(x[0].priority for x in eligible);chosen=[x for x in eligible if x[0].priority==top]
                if len(chosen)!=1:raise ValueError('explicit priority tie; no lexical/financial fallback')
                selected=chosen[0]
            else:selected=eligible[0]
            rule,branch,signal,native,token,proofs=selected
            attempts.extend((candidate[0].name,'selected' if candidate is selected else 'suppressed') for candidate in eligible)
            proofs=tuple(sorted({r for *_,r in verified_inputs}|{r for _,_,refs in conditions for r in refs}))
            aliases=dict(head.state.aliases);changes=[]
            def retire(ref,status):
                ns,event=ref
                for key,record in list(branch._records.items()):
                    if (key.namespace,key.event)==ref:
                        changes.append(Change(key,record.status.value,status.value,record.data.evidence))
                        branch._records[key]=replace(record,status=status)
            if rule.action=='capture':
                if rule.alias in aliases:raise ValueError('signal overwrite requires explicit replacement')
                aliases[rule.alias]=native
            elif rule.action=='replace':
                if rule.alias not in aliases:raise ValueError('replacement needs prior signal')
                retire(aliases[rule.alias],memory.Lifecycle.INVALIDATED);aliases[rule.alias]=native
            elif rule.action in ('invalidate','expire'):
                if rule.alias not in aliases:raise ValueError('lifecycle action needs initialized signal')
                retire(aliases[rule.alias],memory.Lifecycle.EXPIRED if rule.action=='expire' else memory.Lifecycle.INVALIDATED)
                del aliases[rule.alias]
            elif rule.action=='reset':
                for ref in set(aliases.values()):retire(ref,memory.Lifecycle.INVALIDATED)
                aliases={}
            if len(aliases)>MAX_ALIASES:raise events.EvaluationLimitError('active signal alias bound')
            if len(head.receipts)>=MAX_AUDITS:raise events.EvaluationLimitError('transition audit bound')
            if len(branch.records)+len(branch.events)+len(head.receipts)+3+len(aliases)>self._limits[0]:raise events.EvaluationLimitError('combined transition/event/memory record limit')
            # B records keep original values/evidence; only lifecycle labels change.
            stored=sum(len(events.encoded(events.plain(r),memory.MAX_RECORD_BYTES)) for r in branch.records)
            stored+=sum(len(events.encoded(events.plain(s),memory.MAX_SIGNAL_BYTES)) for s in branch.signals)
            b.charge(bytes_=max(0,stored-branch._stored_bytes));branch._stored_bytes=stored
            memory_id=self._fingerprint(branch,b)
            next_state=State(head.state.namespace,self.definition.identity,rule.target,tuple(sorted(aliases.items())),
                head.state.generation+1,at,signal.event.available_at if signal else head.state.native_watermark,memory_id)
            material=dict(version=VERSION,definition=self.definition.identity,consumer=self.consumer.namespace,
                previous=head.state.identity,rule=events.plain(rule),trigger=token,native=native,decision=at,
                parameters=events.plain(sorted(self.definition.parameters)),phase=rule.target,aliases=sorted(aliases.items()),
                memory=memory_id,evidence=events.plain(proofs),changes=events.plain(changes),
                inputs=events.plain(sorted(verified_inputs)),conditions=events.plain(sorted(conditions)),
                observations=events.plain(sorted((name,i.capture.request.consumer,i.capture.request.evaluation.snapshot.expression_identity)
                    for name,i in inputs.items() if i.kind=='observation')),
                previous_audit_root=head.state.audit_root,next_state=events.plain(next_state))
            material['future_effects']=()
            raw=events.encoded(material,MAX_AUDIT_BYTES);identity=events.digest(material)
            state=replace(next_state,audit_root=events.digest((head.state.audit_root,identity)))
            receipt=Receipt(identity,head.state.identity,state.identity,rule.name,rule.trigger_kind,native,at,
                            raw.decode('utf8'),proofs,tuple(changes))
            b.charge(256+len(raw)//64,128+16*len(changes),len(raw)+len(events.encoded(events.plain((state,receipt)))))
            b.references+=len(proofs)+len(changes)
            if b.references>4096:raise events.EvaluationLimitError('combined transition references')
            branch.max_records,branch.max_work,branch.max_entries,branch.max_evidence_bytes=self._limits
            branch._ledger.max_records,branch._ledger.max_work,branch._ledger.max_entries,branch._ledger.max_evidence_bytes=self._limits
            new=_Head(state,branch,head.receipts+(receipt,),tuple(sorted(head.seen+((token,identity),))))
            return new,Outcome('applied','state, memory, consumption and audit published together',head.state,state,
                               receipt,tuple(sorted(attempts)),self._cost(b))
        except events.EvaluationLimitError as exc:status='blocked';reason=str(exc)
        except memory.DataUnavailable as exc:status='unavailable';reason=exc.reason
        except (ValueError,TypeError,KeyError,AttributeError,memory.DecimalException) as exc:status='rejected';reason=str(exc)
        return head,Outcome(status,reason,head.state,head.state,attempts=tuple(sorted(attempts)),cost=self._cost(b))

    @staticmethod
    def _fingerprint(book,b):
        raw=events.encoded(events.plain(dict(records=book.records,signals=book.signals,consumed=book.events,
            prefixes=sorted(book._ledger._prefixes.items()),watermarks=sorted(book._ledger._watermarks.items()))))
        b.charge(1+len(raw)//64,(len(raw)+511)//512,len(raw))
        from hashlib import sha256
        return sha256(raw).hexdigest()

    @staticmethod
    def _cost(b):
        return () if b is None else tuple(sorted(dict(work=b.work,entries=b.entries,evidence_bytes=b.bytes,evidence_references=b.references).items()))

    def preview(self,decision):return self._prepare(self._head,decision)[1]

    def step(self,decision):
        new,result=self._prepare(self._head,decision)
        self.last_cost=dict(result.cost)
        if result.status=='applied':self._head=new
        return result

    def read(self,alias,name,decision):
        b=None
        try:
            b=self._new_budget();self._budget(self._head,b);aliases=dict(self.state.aliases)
            if alias not in aliases:result=memory.Result('uninitialized','signal alias not initialized')
            else:
                ns,event=aliases[alias];key=memory.MemoryKey(ns,event,name);book=_fork(self._head.book)
                record=book._records.get(key);owner=record.owner if record else self.consumer
                self._limits_for(book,b,self._head);result=book.read(key,owner,decision);self._add_cost(b,book)
        except events.EvaluationLimitError as exc:result=memory.Result('blocked',str(exc))
        except (ValueError,TypeError,KeyError) as exc:result=memory.Result('rejected',str(exc))
        self.last_cost=dict(self._cost(b));return result

    def archived(self,key,consumer,decision):
        b=self._new_budget()
        try:
            self._budget(self._head,b);book=_fork(self._head.book);self._limits_for(book,b,self._head)
            result=book.read(key,consumer,decision);self._add_cost(b,book)
        except events.EvaluationLimitError as exc:result=memory.Result('blocked',str(exc))
        except (ValueError,TypeError,KeyError) as exc:result=memory.Result('rejected',str(exc))
        self.last_cost=dict(self._cost(b));return result

    def verify_receipts(self):
        b=self._new_budget()
        try:
            self._budget(self._head,b)
            return self._verify_receipts(b)
        finally:self.last_cost=dict(self._cost(b))

    def _verify_receipts(self,b):
        previous=self._initial.identity
        for receipt in self.receipts:
            b.charge(64+len(receipt.material)//64,64,len(receipt.material.encode('utf8')))
            material=json.loads(receipt.material)
            if events.digest(material)!=receipt.identity:raise ValueError('transition audit integrity mismatch')
            if receipt.previous!=previous or material['previous']!=previous:raise ValueError('transition chain mismatch')
            expected=dict(material['next_state'],audit_root=events.digest((material['previous_audit_root'],receipt.identity)))
            if events.digest(expected)!=receipt.current:raise ValueError('transition result identity mismatch')
            if material['rule']['name']!=receipt.rule or material['rule']['trigger_kind']!=receipt.trigger_kind or material['decision']!=receipt.decision:
                raise ValueError('transition rule/decision mismatch')
            if material['evidence']!=events.plain(receipt.evidence) or material['changes']!=events.plain(receipt.changes) or material['native']!=events.plain(receipt.native_event):
                raise ValueError('transition proof/lifecycle mismatch')
            if material['definition']!=self.definition.identity or material['consumer']!=self.consumer.namespace:raise ValueError('transition scope mismatch')
            if receipt.future_effects!=() or material['future_effects']!=[]:raise ValueError('financial/external effects reserved')
            previous=receipt.current
        if previous and previous!=self.state.identity:raise ValueError('transition head mismatch')
        if self.state.memory_identity!=self._fingerprint(self._head.book,b):raise ValueError('transition memory mismatch')
        return True


def replay(definition,consumer,decisions,*,opt_in=False,**limits):
    if type(decisions) not in (tuple,list) or not 1<=len(decisions)<=MAX_AUDITS:raise ValueError('bounded offline replay sequence required')
    engine=Engine(definition,consumer,opt_in=opt_in,**limits)
    original_limits=engine._limits;used=0;outcomes=[]
    for decision in decisions:
        remaining=original_limits[1]-used
        if remaining<1:
            outcomes.append(Outcome('blocked','replay cumulative work limit',engine.state,engine.state));continue
        engine._limits=(original_limits[0],remaining,original_limits[2],original_limits[3])
        result=engine.step(decision);outcomes.append(result);used+=dict(result.cost).get('work',0)
    outcomes=tuple(outcomes)
    integrity_status='available'
    if original_limits[1]-used<1:
        integrity_status='blocked';engine.last_cost={}
    else:
        engine._limits=(original_limits[0],original_limits[1]-used,original_limits[2],original_limits[3])
        try:engine.verify_receipts()
        except events.EvaluationLimitError:integrity_status='blocked'
        except (ValueError,TypeError,KeyError):integrity_status='rejected'
    return ReplayResult(integrity_status=='available' and all(o.status in ('applied','duplicate','no_transition') for o in outcomes),
        engine.state,engine.receipts,engine.records,outcomes,
        sum(dict(o.cost).get('work',0) for o in outcomes)+engine.last_cost.get('work',0),
        integrity_status,tuple(sorted(engine.last_cost.items())))
