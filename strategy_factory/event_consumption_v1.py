"""sf-strategy-events-1: opt-in, bounded, offline admission and in-memory consumption.

The caller supplies the original v8 envelope and resolvable dataset, never a
trusted flag or a callback verifier. Every attempt verifies and re-executes it.
No trading state, persistence, scheduler, or change to mathematical contracts.
"""
from dataclasses import dataclass, fields, is_dataclass
from hashlib import sha256
import json

from . import indicator_library_v8 as library
from .library_executor_v8 import Evaluation, EvaluationLimitError
from .admission_budget import inspect_json
from .research.causal_dataset import timestamp
from .research.selection_runtime import verify_bundle

VERSION = 'sf-strategy-events-1'
MAX_EVENTS = 256
MAX_RECORDS = 256
MAX_ID_BYTES = 256
MAX_EVIDENCE_BYTES = 1048576
MAX_ENTRIES = 100000
MAX_WORK = 2000000


def plain(value):
    if is_dataclass(value):return {f.name:plain(getattr(value,f.name)) for f in fields(value)}
    if isinstance(value,dict):return {k:plain(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return [plain(v) for v in value]
    if value is None or type(value) in (str,int,bool,float):return value
    return str(value)


def encoded(value, limit=MAX_EVIDENCE_BYTES):
    """Bound canonical output before accumulating chunks; no unlimited dumps."""
    chunks=[];size=0
    for chunk in json.JSONEncoder(sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).iterencode(value):
        raw=chunk.encode('utf8');size+=len(raw)
        if size>limit:raise EvaluationLimitError('combined evidence bytes')
        chunks.append(raw)
    return b''.join(chunks)


def digest(value):return sha256(encoded(value)).hexdigest()


def identifier(value):
    if type(value) is not str or not value or len(value.encode('utf8'))>MAX_ID_BYTES:
        raise ValueError('nonempty bounded identity required')
    return value


def event_identity(consumer,expression,kind,instrument,timeframe,native,calendar):
    """Instrument separation is part of the contract even for future adapters.

    This does not grant admission: current frozen dataset auditor supports PETR4.
    """
    for value in (expression,kind,instrument,timeframe,native,calendar):identifier(value)
    c=consumer
    return digest((VERSION,c.strategy,c.strategy_version,c.instance,c.instance_version,c.rule,
                   expression,kind,instrument,timeframe,native,c.dataset,c.revision,c.provenance,
                   c.calendar_version,calendar))


@dataclass(frozen=True)
class Consumer:
    strategy: str
    strategy_version: str
    instance: str
    instance_version: str
    rule: str
    dataset: str
    revision: str
    provenance: str
    calendar_version: str = 'sf-calendar-1'
    # Empty shares consumption across producer rules; explicit nonempty value
    # partitions consumer rules. Producer rule itself always belongs to event ID.
    consumption_partition: str = ''

    def __post_init__(self):
        for f in fields(self):
            if f.name!='consumption_partition' or getattr(self,f.name):identifier(getattr(self,f.name))
        if self.calendar_version!='sf-calendar-1':raise ValueError('unsupported calendar version')

    @property
    def namespace(self):
        return digest((VERSION,self.strategy,self.strategy_version,self.instance,
                       self.instance_version,self.dataset,self.revision,self.provenance,
                       self.calendar_version,self.consumption_partition))


@dataclass(frozen=True)
class Event:
    version: str
    identity: str
    consumer: Consumer
    producer_expression: str
    kind: str
    instrument: str
    native_timeframe: str
    native_identity: str
    query: str
    consumer_query: str
    anchor: str
    origin: str
    confirmation: str
    available_at: str
    decision: str
    calendar: str
    evidence: str

    @property
    def namespace(self):
        return digest((self.consumer.namespace,self.calendar,self.producer_expression))

    @property
    def order(self):
        # Ordering never picks buy/sell priority. Timestamp strings are normalized UTC.
        return (self.available_at,self.confirmation,self.origin,self.instrument,
                self.native_timeframe,self.consumer.rule,self.kind,self.identity,
                self.namespace)


@dataclass(frozen=True)
class Request:
    envelope: dict
    dataset: object
    evaluation: object
    consumer: Consumer
    decision: str
    mode: str = 'native'


@dataclass(frozen=True)
class Attempt:
    status: str
    reason: str
    event: Event | None = None
    ordinal: int | None = None


@dataclass(frozen=True)
class Record:
    event: Event
    namespace: str
    state: str
    ordinal: int
    result: str = 'accepted'


class Budget:
    def __init__(self,entries,work,max_entries=MAX_ENTRIES,max_bytes=MAX_EVIDENCE_BYTES):
        self.entries=entries;self.work=0;self.bytes=0;self.limit=work
        self.max_entries=max_entries;self.max_bytes=max_bytes;self.references=0

    def charge(self,work=0,entries=0,bytes_=0):
        self.work+=work;self.entries+=entries;self.bytes+=bytes_
        if self.work>self.limit:raise EvaluationLimitError('combined admission work')
        if self.entries>self.max_entries:raise EvaluationLimitError('combined modeled memory')
        if self.bytes>self.max_bytes:raise EvaluationLimitError('combined evidence bytes')


def history_digest(dataset,at,budget):
    """Append-only prefix commitment, including volume and source provenance."""
    h=sha256();cut=timestamp(at)
    budget.charge(1)
    h.update(encoded(plain(getattr(dataset.source,'source_manifest',None))))
    for bar in dataset._bars:
        budget.charge(1)
        if bar.available>cut:break
        raw=encoded(plain(bar),4096);budget.charge(1+len(raw)//64);h.update(raw)
    for name,rows in sorted(getattr(dataset,'volume_records',{}).items()):
        metadata=dict(dataset.volume_manifests[name]);metadata.pop('coverage_until')
        h.update(encoded(metadata))
        # Dataset constructors guarantee insertion in chronological order.
        for at_,row in rows.items():
            budget.charge(1)
            if at_>=cut:break
            raw=encoded(plain((at_,row)),4096);budget.charge(1+len(raw)//64);h.update(raw)
    return h.hexdigest()


def semantic(evaluation):
    snap=evaluation.snapshot
    # Timing/counter instrumentation is not causal evidence.
    return dict(status=evaluation.status,type=plain(evaluation.type),value=plain(evaluation.value),
                snapshot={f.name:plain(getattr(snap,f.name)) for f in fields(snap)
                          if f.name!='selection_metrics'})


class Ledger:
    """Single-threaded transactional ledger, lifespan of this object only."""
    def __init__(self,*,opt_in=False,max_records=MAX_RECORDS,max_work=MAX_WORK,
                 max_entries=MAX_ENTRIES,max_evidence_bytes=MAX_EVIDENCE_BYTES):
        if opt_in is not True:raise ValueError('explicit strategy-events opt-in required')
        if type(max_records) is not int or not 1<=max_records<=MAX_RECORDS:raise ValueError('record limit')
        if type(max_work) is not int or not 1<=max_work<=MAX_WORK:raise ValueError('work limit')
        if type(max_entries) is not int or not 1<=max_entries<=MAX_ENTRIES:raise ValueError('memory limit')
        if type(max_evidence_bytes) is not int or not 1<=max_evidence_bytes<=MAX_EVIDENCE_BYTES:raise ValueError('evidence limit')
        self.max_records=max_records;self.max_work=max_work
        self.max_entries=max_entries;self.max_evidence_bytes=max_evidence_bytes
        self._records={};self._prefixes={};self._watermarks={};self.last_cost={}

    @property
    def records(self):return tuple(sorted(self._records.values(),key=lambda r:r.ordinal))

    def _admit(self,req,budget,prefixes):
        if type(req) is not Request or type(req.consumer) is not Consumer:raise ValueError('typed request/consumer required')
        c=req.consumer;ev=req.evaluation;ds=req.dataset
        if type(ev) is not Evaluation:raise ValueError('integral v8 evaluation/evidence required')
        if req.mode not in ('native','persistent','rising_edge'):raise ValueError('unknown event mode')
        inspect_json(req.envelope)
        envelope_bytes=len(encoded(req.envelope))
        budget.charge(65536+8*envelope_bytes,bytes_=4*envelope_bytes)
        if req.envelope.get('categories'):raise ValueError('resolve categorical assignment before admission')
        doc=req.envelope['document'];expr=doc['expression'];kind=expr['kind']
        decision=timestamp(req.decision).isoformat()
        if decision!=ev.snapshot.decision:raise ValueError('consumer decision/evidence mismatch')
        if ds.calendar is None or doc['calendar']['identity']!=ds.calendar.identity:raise ValueError('calendar mismatch')
        if doc['primary']['instrument']!=ds.symbol:raise ValueError('instrument mismatch')
        if ev.snapshot.expression_identity!=library.identities(req.envelope)['expression']:raise ValueError('producer expression mismatch')
        # Charge supplied calculation, live mathematical/proof state and bounded
        # verification model BEFORE invoking verification or a second evaluator.
        raw=encoded(semantic(ev));size=len(raw)
        if type(ev.snapshot.work) is not int or not 0<=ev.snapshot.work<=MAX_WORK:
            raise ValueError('invalid calculation work')
        if type(ev.snapshot.temporary_peak_entries) is not int or not 0<=ev.snapshot.temporary_peak_entries<=MAX_ENTRIES:
            raise ValueError('invalid calculation memory')
        budget.charge(ev.snapshot.work+4*size,
                      ev.snapshot.temporary_peak_entries+(size+511)//512, size)
        verify_bundle(ev.snapshot)
        remaining=budget.limit-budget.work
        if remaining<1:raise EvaluationLimitError('combined replay work')
        actual=library.evaluate(req.envelope,ds,decision,opt_in=True,max_work=remaining)
        other=encoded(semantic(actual))
        budget.charge(actual.snapshot.work,actual.snapshot.temporary_peak_entries+(len(other)+511)//512,len(other))
        # Caller telemetry is deliberately excluded from semantic evidence. Never
        # trust it as a resource credit: charge both equal proofs from the replay.
        budget.charge(bytes_=2*actual.snapshot.selection_metrics.get('temporal_key_hash_bytes',0))
        proof_tables=('observations','buffers','temporal_proofs','boolean_definitions','boolean_observations',
                      'structural_sources','structural_observations','confirmed_structures','zone_definitions',
                      'zones','interaction_candles','contacts','frozen_references','selection_proofs')
        budget.references+=2*sum(len(getattr(ev.snapshot,n)) for n in proof_tables)+1
        if budget.references+len(self._records)>4096:
            raise EvaluationLimitError('combined evidence reference bound')
        if raw!=other:raise ValueError('causal replay mismatch')
        if ev.status=='unavailable':return Attempt('unavailable','producer unavailable')
        if ev.status!='available':raise ValueError('nonavailable producer')
        scope=(c.dataset,c.revision,c.provenance,c.calendar_version,ds.calendar.identity,ds.symbol)
        previous=prefixes.get(scope)
        if previous:
            horizon,old=previous
            if history_digest(ds,horizon,budget)!=old:raise ValueError('incompatible historical revision')
        # Future extension preserves old IDs. Old queries cannot rewind commitment.
        horizon=max(decision,previous[0]) if previous else decision
        if scope not in prefixes and len(prefixes)>=MAX_RECORDS:raise EvaluationLimitError('history commitment bound')
        prefixes[scope]=(horizon,history_digest(ds,horizon,budget))
        if ev.value is False:return Attempt('no_event','verified false condition')
        if req.mode=='persistent':
            if type(ev.value) is not bool:raise ValueError('boolean persistent condition required')
            return Attempt('persistent','true condition; no operational reentry policy')
        proofs=ev.snapshot.temporal_proofs
        # Root query is recomputed by the runtime; never select any unrelated true
        # subexpression. Exact root binding is established through root-only kind
        # plus canonical definition generated by the approved runtime.
        from .research.selection_runtime import SelectionRuntime
        graph=library.compile_graph(req.envelope)
        class DefinitionContext:
            def charge(self,n=1):budget.charge(n)
        engine=SelectionRuntime(DefinitionContext(),graph,None,lambda *a:None,None,{})
        query=engine.definition(graph.document['expression'])[0]
        rows=[p for p in proofs if getattr(p,'query',None)==query]
        data=None
        if kind in ('time_gate','session_gate'):
            rows=[p for p in ev.snapshot.selection_proofs if p.data.get('query')==query]
            if len(rows)==1:data=rows[0].data
        if len(rows)!=1:raise ValueError('missing or ambiguous root event evidence')
        p=rows[0];anchor=data['close'] if data else p.anchor
        native=digest((query,anchor));origin=confirmation=available=anchor
        if kind in ('cross_above','cross_below'):
            if req.mode!='native' or p.value!='true':raise ValueError('unconfirmed crossing')
            available=p.available_at
        elif req.mode=='rising_edge':
            if kind!='changed' or p.operand_values!=(('false','true'),):raise ValueError('explicit false-to-true proof required')
            available=p.available_at;kind='rising_edge'
        elif kind in ('pivot_high','pivot_low','fractal_high','fractal_low','confirmed_pivot','pivot_at_origin'):
            pid=p.data.get('point');points=[x for x in ev.snapshot.confirmed_structures if x.identity==pid]
            if len(points)!=1:raise ValueError('unconfirmed structure')
            point=points[0];native=point.identity;origin=point.origin
            confirmation=point.confirmation;available=point.available_at;anchor=point.origin_slot
        elif kind in ('touch','breakout','rejection','retest'):
            if p.value is not True:raise ValueError('interaction not confirmed')
            native=p.data['event_identity']
        elif kind in ('time_gate','session_gate'):
            if data['value'] is not True or not data['native_boundary']:raise ValueError('not a discrete native boundary')
            origin=data['open']
        else:raise ValueError('persistent/unsupported producer needs explicit policy')
        if not origin or not confirmation or not available:raise ValueError('missing causal times')
        origin,confirmation,available=(timestamp(t).isoformat() for t in (origin,confirmation,available))
        if not origin<=confirmation<=available<=decision:raise ValueError('premature event')
        tf=expr['timeframe'];instrument=expr['instrument']
        if instrument!=ds.symbol:raise ValueError('event instrument mismatch')
        if getattr(p,'sampling_timeframe',tf)!=tf:raise ValueError('native timeframe mismatch')
        expression=ev.snapshot.expression_identity
        identity=event_identity(c,expression,kind,instrument,tf,native,ds.calendar.identity)
        consumer_query=digest((query,decision,c.namespace))
        event=Event(VERSION,identity,c,expression,kind,instrument,tf,native,query,consumer_query,anchor,
                    origin,confirmation,available,decision,ds.calendar.identity,sha256(raw).hexdigest())
        budget.charge(64,64,len(encoded(plain(event))))
        return Attempt('admitted','verified native event',event)

    def consume(self,requests):
        """All-or-nothing batch. Failure returns no accepted/duplicate partials.

        Out-of-order delivery inside a batch is sorted. A new earlier event after
        committed consumption is rejected; duplicates remain idempotent.
        """
        if type(requests) not in (tuple,list) or not 1<=len(requests)<=MAX_EVENTS:
            raise ValueError('bounded nonempty event batch required')
        budget=Budget(64*len(self._records)+8*len(self._prefixes),self.max_work,
                      self.max_entries,self.max_evidence_bytes)
        prefixes=dict(self._prefixes);pending=[];records=dict(self._records);watermarks=dict(self._watermarks)
        try:
            for req in requests:
                attempt=self._admit(req,budget,prefixes)
                pending.append(attempt)
                if attempt.status=='unavailable':
                    self.last_cost=dict(work=budget.work,entries=budget.entries,evidence_bytes=budget.bytes,
                                        evidence_references=budget.references)
                    return (attempt,)
            events=sorted((a.event for a in pending if a.event),key=lambda e:(e.order,e.decision,e.evidence))
            budget.charge(len(events)*(1+len(events).bit_length()),8*len(prefixes))
            outcomes=[a for a in pending if a.event is None]
            for event in events:
                key=(event.namespace,event.identity)
                if key in records:
                    outcomes.append(Attempt('duplicate','already consumed',event,records[key].ordinal));continue
                watermark=watermarks.get(key[0])
                if watermark is not None and event.order<watermark:raise ValueError('late event precedes committed order')
                if len(records)>=self.max_records:raise EvaluationLimitError('consumption record bound')
                ordinal=len(records)+1
                records[key]=Record(event,key[0],'consumed',ordinal)
                watermarks[key[0]]=event.order;outcomes.append(Attempt('accepted','consumed',event,ordinal))
            budget.charge(entries=64*(len(records)-len(self._records)))
        except EvaluationLimitError as exc:
            outcomes=[Attempt('blocked',str(exc))]
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            outcomes=[Attempt('rejected',str(exc))]
        else:
            self._records=records;self._prefixes=prefixes;self._watermarks=watermarks
        self.last_cost=dict(work=budget.work,entries=budget.entries,evidence_bytes=budget.bytes,
                            evidence_references=budget.references)
        return tuple(outcomes)
