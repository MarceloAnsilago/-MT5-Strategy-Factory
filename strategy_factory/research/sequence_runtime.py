"""Bounded boolean observations and aggregations on the temporal-1 runtime/context."""
from dataclasses import dataclass,asdict
from bisect import bisect_right
from time import perf_counter
from decimal import Decimal
import json
from .temporal_runtime import TemporalRuntime as Base
from . import sequence_contract as contract,recurrent_indicators as parameters
from .trading_calendar import DataUnavailable
from .. import expressions_v4 as errors,expressions_v2 as hashes
from ..admission_budget import inspect_json

def plain(value):return json.loads(json.dumps(value))

def canonical(value,graph,dependencies):
    if type(value) is dict:
        if value.get('kind')=='series_ref':
            m=graph.nodes[value['node']].buffers[value['buffer']];dependencies.add(m.identity)
            return dict(kind='causal_buffer',identity=m.identity,shift=parameters.resolve(value['shift'],graph.document['parameters']))
        if set(value)=={'parameter'}:return parameters.resolve(value,graph.document['parameters'])
        if value.get('kind')=='parameter':return dict(kind='assigned_parameter',**graph.document['parameters'][value['name']])
        result={k:canonical(v,graph,dependencies) for k,v in value.items()}
        if result.get('kind')=='consecutive_true':result['kind']='all_true'
        return result
    if type(value) is list:return [canonical(v,graph,dependencies) for v in value]
    return value

@dataclass(frozen=True)
class BooleanDefinition:
    identity:str
    contract:str
    graph_identity:str
    instrument:str
    sampling_timeframe:str
    calendar_identity:str
    parameters_identity:str
    expression:dict
    dependencies:tuple
    provenance:tuple

@dataclass(frozen=True)
class BooleanObservation:
    identity:str
    definition:str
    instrument:str
    sampling_timeframe:str
    calendar_identity:str
    slot:str
    ordinal:int
    reference:str
    available_at:str|None
    expression_identity:str
    parameters_identity:str
    status:str
    value:bool|None
    reason:str|None
    provenance:tuple
    source_prefix:str|None

@dataclass(frozen=True)
class SequenceProof:
    identity:str
    query:str
    kind:str
    formula:str
    definition:str|None
    instrument:str
    sampling_timeframe:str
    calendar_identity:str
    decision:str
    anchor:str|None
    available_at:str|None
    window:int
    availability:str
    observations:tuple
    status:str
    value:int|bool|None
    reason:str|None

class SequenceRuntime(Base):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.definitions={};self.definition_keys={};self.observations={};self.observation_index={};self.windows={};self.rolling={};self.parameter_identity=None;self.graph_identity=None

    def bounded_hash(self,value):
        began=perf_counter()
        try:return super().bounded_hash(value)
        finally:self.metrics['sequence_canonicalization_seconds']=self.metrics.get('sequence_canonicalization_seconds',0)+perf_counter()-began

    def quota(self,extra=1):
        if len(self.cache)+len(self.observations)+len(self.windows)+extra>contract.MAX_QUERIES:
            raise errors.EvaluationLimitError('combined temporal/boolean/window unique record budget exceeded')

    def definition(self,n):
        if id(n) not in self.keys:
            deps=set();expression=canonical(n,self.graph,deps)
            query=self.bounded_hash(dict(contract=contract.VERSION,calendar=self.graph.document['calendar'],expression=expression))
            self.capacity(1);self.keys[id(n)]=(query,tuple(sorted(deps)))
        return self.keys[id(n)]

    def boolean_definition(self,n):
        local=(id(n['arg']),n['instrument'],n['timeframe'])
        if local in self.definition_keys:return self.definitions[self.definition_keys[local]]
        if self.parameter_identity is None:self.parameter_identity=self.bounded_hash(self.graph.document['parameters'])
        if self.graph_identity is None:self.graph_identity=self.bounded_hash(self.graph.document)
        deps=set();expr=canonical(n['arg'],self.graph,deps)
        provenance=set()
        for node in self.graph.nodes.values():
            for meta in node.buffers.values():
                if meta.identity in deps:
                    provenance.update(tuple(asdict(o).values()) for o in meta.type.origins)
                    provenance.update((i,t,'price_or_quantity','typed_buffer',meta.identity) for i,t in meta.type.contexts)
        payload=dict(contract='sf-boolean-series-1',graph_identity=self.graph_identity,instrument=n['instrument'],sampling_timeframe=n['timeframe'],calendar_identity=self.graph.document['calendar']['identity'],
            parameters_identity=self.parameter_identity,expression=expr,dependencies=tuple(sorted(deps)),provenance=tuple(sorted(provenance)))
        # Cache definitions by AST and explicit sampling; aliases resolve to canonical buffer IDs.
        key=self.bounded_hash(plain(payload))
        if key not in self.definitions:
            size=inspect_json(plain(payload),max_bytes=131072,max_items=16384)['items'];self.capacity(size);self.entries+=size
            self.definitions[key]=BooleanDefinition(key,**payload)
        self.capacity(1);self.entries+=1;self.definition_keys[local]=key
        return self.definitions[key]

    def observe(self,definition,n,slot,index):
        self.ctx.charge()
        key=(definition.identity,index)
        if key in self.observation_index:
            self.metrics['boolean_observation_reuses']=self.metrics.get('boolean_observation_reuses',0)+1
            return self.observations[self.observation_index[key]]
        self.quota();reserve=20+len(definition.provenance);self.capacity(reserve);self.entries+=reserve
        began=perf_counter()
        try:
            self.ctx.window(n['timeframe'],1,0,slot.end)
            value=self.ev(n['arg'],slot.end)
        except DataUnavailable as exc:value=errors.Missing(exc.reason,exc.context)
        self.metrics['boolean_evaluation_seconds']=self.metrics.get('boolean_evaluation_seconds',0)+perf_counter()-began
        missing=isinstance(value,errors.Missing)
        if not missing and type(value) is not bool:raise errors.EvaluationError('boolean observation returned a non-boolean')
        i=bisect_right(self.ctx.source_times,slot.end)-1
        payload=dict(definition=definition.identity,instrument=definition.instrument,sampling_timeframe=definition.sampling_timeframe,calendar_identity=definition.calendar_identity,
            slot=slot.identity,ordinal=index,reference=slot.end.isoformat(),available_at=None if missing else slot.end.isoformat(),expression_identity=definition.identity,
            parameters_identity=definition.parameters_identity,status='unavailable' if missing else 'available',value=None if missing else value,
            reason=value.reason if missing else None,provenance=definition.provenance,source_prefix=self.ctx.source_hashes[i] if i>=0 else None)
        began=perf_counter();identity=self.bounded_hash(plain(payload));record=BooleanObservation(identity,**payload)
        self.quota();self.observations[identity]=record;self.observation_index[key]=identity
        self.metrics['boolean_proof_seconds']=self.metrics.get('boolean_proof_seconds',0)+perf_counter()-began
        self.metrics['boolean_unique_observations']=len(self.observations);self.ctx.charge(reserve);self.capacity()
        return record

    def window(self,n,anchor,length):
        self.ctx.charge()
        definition=self.boolean_definition(n);key=(definition.identity,length,anchor.identity)
        if key in self.windows:
            self.metrics['boolean_window_reuses']=self.metrics.get('boolean_window_reuses',0)+1
            return definition,self.windows[key]
        slots=self.ctx.slots(n['timeframe']);end=bisect_right(self.ctx.end_cache[n['timeframe']],anchor.end)
        if end<length:raise DataUnavailable('insufficient_history',n['timeframe'])
        self.capacity(6+length);self.entries+=6+length
        observations=tuple(self.observe(definition,n,slot,i) for i,slot in enumerate(slots[end-length:end],end-length))
        began=perf_counter();rolling_key=(definition.identity,length);previous=self.rolling.get(rolling_key)
        if previous and previous[0]==end-1:
            old=self.observations[self.observation_index[(definition.identity,end-length-1)]];new=observations[-1]
            count=previous[1]-int(old.value is True)+int(new.value is True)
            unavailable=previous[2]-int(old.status!='available')+int(new.status!='available')
            recent=end-1 if new.value is True else previous[3]
            if recent is not None and recent<end-length:recent=None
            self.metrics['incremental_updates']=self.metrics.get('incremental_updates',0)+1;self.ctx.charge(4)
        else:
            count=sum(o.value is True for o in observations);unavailable=sum(o.status!='available' for o in observations)
            recent=next((i for i,o in reversed(list(enumerate(observations,end-length))) if o.value is True),None)
            self.metrics['direct_aggregations']=self.metrics.get('direct_aggregations',0)+1;self.ctx.charge(length)
        self.rolling[rolling_key]=(end,count,unavailable,recent)
        stats=(tuple(o.identity for o in observations),count,unavailable,None if recent is None else end-1-recent)
        self.quota();self.windows[key]=stats
        self.metrics['sequence_aggregation_seconds']=self.metrics.get('sequence_aggregation_seconds',0)+perf_counter()-began
        self.capacity();return definition,stats

    def evaluate(self,n,at):
        if n['kind'] not in contract.SEQUENCES:return super().evaluate(n,at)
        query,_=self.definition(n);anchor=None;ids=();definition=None
        length=parameters.resolve(n['max_lookback' if n['kind']=='bars_since' else 'period'],self.graph.document['parameters'])+(n['kind']=='bars_since')
        try:
            if n['instrument']!=self.ctx.data.symbol:raise DataUnavailable('instrument_unavailable')
            anchor=self.ctx.select(n['timeframe'],'closed',1,at);key=(query,anchor.identity)
        except DataUnavailable as exc:
            key=(query,'unanchored:'+at.isoformat());result=errors.Missing(exc.reason,exc.context)
        else:
            if key in self.cache:return self.cache[key]
            self.quota()
            try:
                definition,stats=self.window(n,anchor,length);ids,count,unavailable,distance=stats
                if unavailable:
                    bad=next(self.observations[i] for i in ids if self.observations[i].status!='available');result=errors.Missing(bad.reason)
                elif n['kind']=='bars_since':result=errors.Missing('no_occurrence_in_window') if distance is None else Decimal(distance)
                elif n['kind']=='count_true':result=Decimal(count)
                elif n['kind']=='any_true':result=count>0
                else:result=count==length
            except DataUnavailable as exc:result=errors.Missing(exc.reason,exc.context)
        if key in self.cache:return self.cache[key]
        self.quota();reserve=16+len(ids);self.capacity(reserve);self.entries+=reserve;self.ctx.charge(reserve)
        began=perf_counter();missing=isinstance(result,errors.Missing)
        payload=dict(query=query,kind='all_true' if n['kind']=='consecutive_true' else n['kind'],formula=n['formula'],definition=definition.identity if definition else None,
            instrument=n['instrument'],sampling_timeframe=n['timeframe'],calendar_identity=self.graph.document['calendar']['identity'],decision=self.ctx.decision.isoformat(),
            anchor=anchor.end.isoformat() if anchor else None,available_at=None if missing else anchor.end.isoformat(),window=length,availability=n['availability'],observations=ids,
            status='unavailable' if missing else 'available',value=None if missing else result if type(result) is bool else int(result),reason=result.reason if missing else None)
        proof=SequenceProof(self.bounded_hash(plain(payload)),**payload);self.cache[key]=result;self.proofs[key]=proof
        self.metrics['sequence_proof_seconds']=self.metrics.get('sequence_proof_seconds',0)+perf_counter()-began
        self.metrics['temporal_effective_queries']=len(self.cache);self.metrics['temporal_key_hash_bytes']=self.budget.bytes;self.capacity();return result

    def finish(self,*args,**kwargs):
        if args[0] not in self.cache:self.quota()
        return super().finish(*args,**kwargs)

def verify_bundle(snapshot):
    """Resolve all aggregate references and verify payload integrity and strict results.

    Source OHLC/kernel correctness can additionally be replayed with boolean_graph,
    the pinned calendar/dataset and frozen formulas. Hashes alone are not the bundle.
    """
    definitions={d.identity:d for d in snapshot.boolean_definitions};observations={o.identity:o for o in snapshot.boolean_observations}
    if len(definitions)!=len(snapshot.boolean_definitions) or len(observations)!=len(snapshot.boolean_observations):raise ValueError('duplicate proof identity')
    for row in (*snapshot.boolean_definitions,*snapshot.boolean_observations):
        data=asdict(row);identity=data.pop('identity')
        if hashes._hash(plain(data))!=identity:raise ValueError('boolean proof integrity mismatch')
        if isinstance(row,BooleanDefinition):
            if snapshot.boolean_graph is None or hashes._hash(snapshot.boolean_graph)!=row.graph_identity or hashes._hash(snapshot.boolean_graph['parameters'])!=row.parameters_identity or snapshot.boolean_graph['calendar']['identity']!=row.calendar_identity:raise ValueError('unresolved graph/parameter/calendar binding')
        if isinstance(row,BooleanObservation):
            d=definitions.get(row.definition)
            if d is None or row.expression_identity!=d.identity or row.parameters_identity!=d.parameters_identity or row.provenance!=d.provenance:raise ValueError('unresolved boolean definition')
            if row.instrument!=d.instrument or row.sampling_timeframe!=d.sampling_timeframe or row.calendar_identity!=d.calendar_identity:raise ValueError('observation context mismatch')
            if row.status not in ('available','unavailable') or row.reference>snapshot.decision:raise ValueError('invalid observation status/time')
            if row.status=='available' and (type(row.value) is not bool or row.reason is not None or row.available_at!=row.reference):raise ValueError('invalid available observation')
            if row.status=='unavailable' and (row.value is not None or not row.reason or row.available_at is not None):raise ValueError('invalid unavailable observation')
    for p in snapshot.temporal_proofs:
        if not isinstance(p,SequenceProof):continue
        data=asdict(p);identity=data.pop('identity')
        if hashes._hash(plain(data))!=identity:raise ValueError('aggregate integrity mismatch')
        rows=[observations[i] for i in p.observations]
        if rows:
            if len(rows)!=p.window or any(o.definition!=p.definition for o in rows) or rows[-1].reference!=p.anchor:raise ValueError('invalid aggregate window')
            if [o.reference for o in rows]!=sorted({o.reference for o in rows}):raise ValueError('unordered/repeated observations')
            if [o.ordinal for o in rows]!=list(range(rows[0].ordinal,rows[0].ordinal+p.window)):raise ValueError('noncontiguous expected observations')
            missing=next((o for o in rows if o.status!='available'),None)
            count=sum(o.value is True for o in rows)
            distance=next((i for i,o in enumerate(reversed(rows)) if o.value is True),None)
            reason=missing.reason if missing else 'no_occurrence_in_window' if p.kind=='bars_since' and distance is None else None
            value=None if reason else distance if p.kind=='bars_since' else count if p.kind=='count_true' else count>0 if p.kind=='any_true' else count==p.window
            if (p.value,p.reason,p.status)!=(value,reason,'unavailable' if reason else 'available'):raise ValueError('aggregate does not match observations')
    return dict(definitions=len(definitions),observations=len(observations),aggregates=sum(isinstance(p,SequenceProof) for p in snapshot.temporal_proofs))

def replay_bundle(snapshot,dataset):
    """Resolve source/buffer formula chains using the supplied pinned dataset."""
    verify_bundle(snapshot)
    if snapshot.boolean_graph is None:return True
    from .. import indicator_library_v5 as library
    replay=library.evaluate(library.request(snapshot.boolean_graph,profile='composition_offline'),dataset,snapshot.decision,opt_in=True).snapshot
    if replay.boolean_definitions!=snapshot.boolean_definitions or replay.boolean_observations!=snapshot.boolean_observations or replay.temporal_proofs!=snapshot.temporal_proofs:
        raise ValueError('causal replay mismatch')
    return True
