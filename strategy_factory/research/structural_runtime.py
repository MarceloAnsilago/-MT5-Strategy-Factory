"""Strict structural queries on the existing causal temporal/boolean evaluator."""
from dataclasses import dataclass,asdict
from bisect import bisect_right
from decimal import Decimal,localcontext,Context
from time import perf_counter
from .sequence_runtime import SequenceRuntime as Base,canonical as base_canonical,plain,verify_bundle as verify_boolean
from . import structural_contract as contract,recurrent_indicators as parameters
from .trading_calendar import DataUnavailable
from .. import structural_types as types,expressions_v4 as errors,expressions_v2 as hashes
from ..admission_budget import inspect_json

def canonical(n,graph,deps):
    def alias(x):
        if type(x) is dict:
            result={k:alias(v) for k,v in x.items()}
            if result.get('kind') in ('fractal_high','fractal_low'):
                result['kind']=result['kind'].replace('fractal','pivot');result.update(left=2,right=2)
            return result
        if type(x) is list:return [alias(v) for v in x]
        return x
    return alias(base_canonical(n,graph,deps))

@dataclass(frozen=True)
class StructuralSource:
    identity:str
    graph_identity:str
    parameters_identity:str
    instrument:str
    sampling_timeframe:str
    calendar_identity:str
    expression:dict
    value_type:dict
    dependencies:tuple

@dataclass(frozen=True)
class NumericObservation:
    identity:str
    source:str
    slot:str
    ordinal:int
    reference:str
    available_at:str|None
    status:str
    value:str|None
    reason:str|None
    source_prefix:str|None

@dataclass(frozen=True)
class ConfirmedStructure:
    identity:str
    source:str
    side:str
    formula:str
    left:int
    right:int
    origin_slot:str
    origin:str
    origin_ordinal:int
    confirmation_slot:str
    confirmation:str
    confirmation_ordinal:int
    available_at:str
    value:str
    observations:tuple

@dataclass(frozen=True)
class StructuralProof:
    identity:str
    query:str
    graph_identity:str
    kind:str
    instrument:str
    sampling_timeframe:str
    calendar_identity:str
    decision:str
    anchor:str|None
    status:str
    value:str|bool|None
    reason:str|None
    data:dict

class StructuralRuntime(Base):
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.sources={};self.source_keys={};self.numeric_observations={};self.numeric_index={};self.points={};self.selected={};self.searches={};self.structural_requests=0

    def quota(self,extra=1):
        if len(self.cache)+len(self.observations)+len(self.windows)+len(self.numeric_observations)+len(self.sources)+len(self.points)+len(self.searches)+extra>contract.MAX_QUERIES:
            raise errors.EvaluationLimitError('combined structural/temporal/boolean record limit')

    def definition(self,n):
        if id(n) not in self.keys:
            deps=set();value=canonical(n,self.graph,deps)
            identity=self.bounded_hash(dict(contract=contract.VERSION,calendar=self.graph.document['calendar'],expression=value))
            self.capacity(1);self.keys[id(n)]=(identity,tuple(sorted(deps)))
        return self.keys[id(n)]

    def source(self,n):
        key=(id(n['arg']),n['instrument'],n['timeframe'])
        if key in self.source_keys:return self.sources[self.source_keys[key]]
        if self.graph_identity is None:self.graph_identity=self.bounded_hash(self.graph.document)
        if self.parameter_identity is None:self.parameter_identity=self.bounded_hash(self.graph.document['parameters'])
        deps=set();expr=canonical(n['arg'],self.graph,deps)
        data=dict(graph_identity=self.graph_identity,parameters_identity=self.parameter_identity,instrument=n['instrument'],sampling_timeframe=n['timeframe'],
            calendar_identity=self.graph.document['calendar']['identity'],expression=expr,value_type=plain(asdict(types.infer(n['arg'],self.graph))),dependencies=tuple(sorted(deps)))
        identity=self.bounded_hash(plain(data))
        if identity not in self.sources:
            self.quota();size=inspect_json(plain(data),max_bytes=131072,max_items=16384)['items'];self.capacity(size);self.entries+=size
            self.sources[identity]=StructuralSource(identity,**data)
        self.capacity(1);self.entries+=1;self.source_keys[key]=identity;return self.sources[identity]

    def observe_numeric(self,source,n,slot,index):
        self.ctx.charge();key=(source.identity,index)
        if key in self.numeric_index:
            self.metrics['structural_observation_reuses']=self.metrics.get('structural_observation_reuses',0)+1
            return self.numeric_observations[self.numeric_index[key]]
        self.quota();self.capacity(16);self.entries+=16
        began=perf_counter()
        try:
            self.ctx.window(n['timeframe'],1,0,slot.end);value=self.ev(n['arg'],slot.end)
        except DataUnavailable as exc:value=errors.Missing(exc.reason,exc.context)
        self.metrics['structural_source_seconds']=self.metrics.get('structural_source_seconds',0)+perf_counter()-began
        missing=isinstance(value,errors.Missing)
        if type(value) is bool:raise errors.EvaluationError('numeric structural source returned boolean')
        i=bisect_right(self.ctx.source_times,slot.end)-1
        data=dict(source=source.identity,slot=slot.identity,ordinal=index,reference=slot.end.isoformat(),available_at=None if missing else slot.end.isoformat(),
            status='unavailable' if missing else 'available',value=None if missing else parameters.proof_number(value),reason=value.reason if missing else None,
            source_prefix=self.ctx.source_hashes[i] if i>=0 else None)
        began=perf_counter();identity=self.bounded_hash(data);self.quota();self.numeric_observations[identity]=NumericObservation(identity,**data);self.numeric_index[key]=identity
        self.metrics['structural_proof_seconds']=self.metrics.get('structural_proof_seconds',0)+perf_counter()-began;self.ctx.charge(16);self.capacity()
        return self.numeric_observations[identity]

    def pivot(self,n,anchor):
        source=self.source(n);left,right=contract.sides(n,self.graph.document['parameters']);length=left+right+1
        slots=self.ctx.slots(n['timeframe']);end=bisect_right(self.ctx.end_cache[n['timeframe']],anchor.end)
        if end<length:raise DataUnavailable('insufficient_history',n['timeframe'])
        self.capacity(length*2);self.ctx.charge(length)
        rows=tuple(self.observe_numeric(source,n,s,i) for i,s in enumerate(slots[end-length:end],end-length));ids=tuple(o.identity for o in rows)
        data=dict(source=source.identity,left=left,right=right,observations=ids,point=None,equality='strict',available_at=anchor.end.isoformat())
        bad=next((o for o in rows if o.status!='available'),None)
        if bad:return errors.Missing(bad.reason),data,None
        values=[Decimal(o.value) for o in rows];side='high' if n['kind'].endswith('high') else 'low';center=values[left]
        result=all(center>x if side=='high' else center<x for i,x in enumerate(values) if i!=left)
        point=None
        if result:
            o=rows[left];c=rows[-1]
            payload=dict(source=source.identity,side=side,formula=contract.FORMULAS[n['kind']],left=left,right=right,origin_slot=o.slot,origin=o.reference,origin_ordinal=o.ordinal,
                confirmation_slot=c.slot,confirmation=c.reference,confirmation_ordinal=c.ordinal,available_at=c.reference,value=o.value,observations=ids)
            identity=self.bounded_hash(plain(payload));point=ConfirmedStructure(identity,**payload)
            if identity not in self.points:self.quota();self.capacity(20+length);self.entries+=20+length;self.points[identity]=point
            data['point']=identity
        return result,data,point

    def query_key(self,n,at):return (self.definition(n)[0],self.ctx.select(n['timeframe'],'closed',1,at).identity)

    def search(self,n,anchor):
        descriptor=n['arg'];maximum=parameters.resolve(n['max_lookback'],self.graph.document['parameters']);pivot_query=self.definition(descriptor)[0];key=(pivot_query,maximum,anchor.identity)
        if key not in self.searches:
            path=self.ctx.window(n['timeframe'],maximum+1,0,anchor.end);keys=[]
            self.capacity(6+2*len(path));self.entries+=6+2*len(path);self.ctx.charge(len(path))
            for slot in path:
                self.ev(descriptor,slot.end);keys.append(self.query_key(descriptor,slot.end))
            self.quota();self.searches[key]=tuple(keys)
        else:self.metrics['structural_search_reuses']=self.metrics.get('structural_search_reuses',0)+1
        keys=self.searches[key];bad=next((self.cache[k] for k in keys if isinstance(self.cache[k],errors.Missing)),None)
        points=[self.selected[k] for k in reversed(keys) if k in self.selected]
        order=parameters.resolve(n['order'],self.graph.document['parameters'])
        data=dict(search_proofs=tuple(self.proofs[k].identity for k in keys),pivot_query=pivot_query,order=order,max_lookback=maximum,point=None,available_at=None)
        if bad:return bad,data,None
        if len(points)<order:return errors.Missing('no_confirmed_structure_in_window',str(order)),data,None
        point=self.points[points[order-1]];data.update(point=point.identity,available_at=point.available_at)
        return Decimal(point.value),data,point

    def origin_reference(self,n,anchor):
        descriptor=n['arg'];offset=parameters.resolve(n['origin_offset'],self.graph.document['parameters']);_,right=contract.sides(descriptor,self.graph.document['parameters'])
        origin=self.ctx.select(n['timeframe'],'closed',offset+1,anchor.end)
        data=dict(origin=origin.end.isoformat(),origin_offset=offset,right=right,point=None,available_at=None)
        if offset<right:return errors.Missing('structure_not_yet_confirmed'),data,None
        confirmation=self.ctx.select(n['timeframe'],'closed',offset-right+1,anchor.end)
        result=self.ev(descriptor,confirmation.end);key=self.query_key(descriptor,confirmation.end);data['confirmation_proof']=self.proofs[key].identity
        if isinstance(result,errors.Missing):return result,data,None
        if not result:return errors.Missing('origin_not_a_confirmed_structure'),data,None
        point=self.points[self.selected[key]];data.update(point=point.identity,available_at=point.available_at)
        return Decimal(point.value),data,point

    def line(self,n,anchor):
        values=[self.ev(a,anchor.end) for a in n['args']];bad=next((v for v in values if isinstance(v,errors.Missing)),None)
        keys=[self.query_key(a,anchor.end) for a in n['args']]
        data=dict(references=tuple(self.proofs[k].identity for k in keys),points=(),axis=n['axis'],output=n['output'],target_offset=parameters.resolve(n['target_offset'],self.graph.document['parameters']),available_at=None)
        if bad:return bad,data,None
        points=sorted((self.points[self.selected[k]] for k in keys),key=lambda p:p.origin_ordinal);a,b=points
        data['points']=tuple(p.identity for p in points)
        if a.origin_ordinal==b.origin_ordinal:return errors.Missing('coincident_structural_points'),data,None
        target=self.ctx.select(n['timeframe'],'closed',data['target_offset']+1,anchor.end)
        index=bisect_right(self.ctx.end_cache[n['timeframe']],target.end)-1
        slope=self.numeric('div',[self.numeric('sub',[Decimal(b.value),Decimal(a.value)]),b.origin_ordinal-a.origin_ordinal])
        value=slope if n['output']=='slope' else self.numeric('add',[Decimal(a.value),self.numeric('mul',[slope,index-a.origin_ordinal])])
        data.update(target_ordinal=index,target_reference=target.end.isoformat(),slope=parameters.proof_number(slope),available_at=anchor.end.isoformat())
        return value,data,None

    def evaluate(self,n,at):
        if n['kind'] not in contract.STRUCTURES:return super().evaluate(n,at)
        self.structural_requests+=1;began=perf_counter();anchor=None;data={};point=None;query=self.definition(n)[0]
        if self.graph_identity is None:self.graph_identity=self.bounded_hash(self.graph.document)
        try:
            if n['instrument']!=self.ctx.data.symbol:raise DataUnavailable('instrument_unavailable')
            anchor=self.ctx.select(n['timeframe'],'closed',1,at);key=(query,anchor.identity)
        except DataUnavailable as exc:key=(query,'unanchored:'+at.isoformat());result=errors.Missing(exc.reason,exc.context)
        else:
            if key in self.cache:return self.cache[key]
            self.quota()
            try:
                if n['kind'] in contract.PIVOTS:result,data,point=self.pivot(n,anchor)
                elif n['kind']=='confirmed_pivot':result,data,point=self.search(n,anchor)
                elif n['kind']=='pivot_at_origin':result,data,point=self.origin_reference(n,anchor)
                else:result,data,point=self.line(n,anchor)
            except DataUnavailable as exc:result=errors.Missing(exc.reason,exc.context)
        if key in self.cache:return self.cache[key]
        self.metrics['structural_evaluation_inclusive_seconds']=self.metrics.get('structural_evaluation_inclusive_seconds',0)+perf_counter()-began
        began=perf_counter();size=16+inspect_json(plain(data),max_bytes=131072,max_items=16384)['items'];self.capacity(size);self.entries+=size;self.ctx.charge(size);self.quota()
        missing=isinstance(result,errors.Missing)
        if missing and 'available_at' in data:data['available_at']=None
        payload=dict(query=query,graph_identity=self.graph_identity,kind=n['kind'].replace('fractal','pivot'),instrument=n['instrument'],sampling_timeframe=n['timeframe'],calendar_identity=self.graph.document['calendar']['identity'],
            decision=self.ctx.decision.isoformat(),anchor=anchor.end.isoformat() if anchor else None,status='unavailable' if missing else 'available',
            value=None if missing else result if type(result) is bool else parameters.proof_number(result),reason=result.reason if missing else None,data=data)
        identity=self.bounded_hash(plain(payload));self.proofs[key]=StructuralProof(identity,**payload);self.cache[key]=result
        if point:self.selected[key]=point.identity
        self.metrics['structural_proof_seconds']=self.metrics.get('structural_proof_seconds',0)+perf_counter()-began
        self.metrics.update(temporal_effective_queries=len(self.cache),temporal_key_hash_bytes=self.budget.bytes,confirmed_structures=len(self.points),structural_observations=len(self.numeric_observations))
        self.capacity();return result

def verify_bundle(snapshot):
    result=verify_boolean(snapshot)
    sources={s.identity:s for s in snapshot.structural_sources};rows={o.identity:o for o in snapshot.structural_observations};points={p.identity:p for p in snapshot.confirmed_structures}
    proofs={p.identity:p for p in snapshot.temporal_proofs if isinstance(p,StructuralProof)}
    for records in (snapshot.structural_sources,snapshot.structural_observations,snapshot.confirmed_structures,tuple(proofs.values())):
        if len({x.identity for x in records})!=len(records):raise ValueError('duplicate structural record')
        for record in records:
            payload=asdict(record);identity=payload.pop('identity')
            if hashes._hash(plain(payload))!=identity:raise ValueError('structural integrity mismatch')
    for s in sources.values():
        if snapshot.structural_graph is None or hashes._hash(snapshot.structural_graph)!=s.graph_identity or hashes._hash(snapshot.structural_graph['parameters'])!=s.parameters_identity:raise ValueError('unresolved structural graph/parameters')
    for o in rows.values():
        if o.source not in sources or o.reference>snapshot.decision:raise ValueError('invalid structural observation context/time')
        if o.status=='available':
            if o.value is None or o.reason is not None or o.available_at!=o.reference or not Decimal(o.value).is_finite():raise ValueError('invalid structural value')
        elif o.status!='unavailable' or o.value is not None or not o.reason or o.available_at is not None:raise ValueError('invalid structural missing')
    def pivot_math(ids,left,right,side):
        r=[rows[i] for i in ids]
        if len(r)!=left+right+1 or len({o.source for o in r})!=1 or [o.ordinal for o in r]!=list(range(r[0].ordinal,r[0].ordinal+len(r))):raise ValueError('invalid pivot window')
        bad=next((o for o in r if o.status!='available'),None)
        if bad:return None,bad.reason,r
        values=[Decimal(o.value) for o in r];v=values[left]
        return all(v>x if side=='high' else v<x for i,x in enumerate(values) if i!=left),None,r
    for p in points.values():
        valid,reason,r=pivot_math(p.observations,p.left,p.right,p.side);a=r[p.left];b=r[-1]
        if valid is not True or reason or p.source!=a.source or p.formula!=contract.FORMULAS['pivot_'+p.side] or (p.origin,p.origin_ordinal,p.origin_slot,p.value)!=(a.reference,a.ordinal,a.slot,a.value) or (p.confirmation,p.confirmation_ordinal,p.confirmation_slot,p.available_at)!=(b.reference,b.ordinal,b.slot,b.reference):raise ValueError('invalid origin/confirmation/value')
    with localcontext(Context(prec=34)):
        for p in proofs.values():
            d=p.data
            if snapshot.structural_graph is None or hashes._hash(snapshot.structural_graph)!=p.graph_identity:raise ValueError('unresolved structural proof graph')
            for reference in tuple(d.get('references',()))+((d['confirmation_proof'],) if 'confirmation_proof' in d else ()):
                if reference not in proofs:raise ValueError('unresolved structural proof reference')
            if d.get('available_at') and (d['available_at']>p.decision or p.status!='available'):raise ValueError('premature structural availability')
            if p.kind in ('pivot_high','pivot_low') and d.get('observations'):
                v,reason,r=pivot_math(d['observations'],d['left'],d['right'],'high' if p.kind.endswith('high') else 'low')
                if (p.value,p.reason)!=(v,reason):raise ValueError('pivot does not match observations')
                if bool(d.get('point'))!=(v is True):raise ValueError('pivot point/event mismatch')
                if d.get('point') and (d['point'] not in points or points[d['point']].observations!=tuple(d['observations']) or points[d['point']].source!=d['source']):raise ValueError('unresolved event structure')
            elif p.kind=='confirmed_pivot' and d.get('search_proofs'):
                events=[proofs[i] for i in d['search_proofs']]
                if len(events)!=d['max_lookback']+1 or any(e.query!=d['pivot_query'] for e in events):raise ValueError('invalid structural search')
                bad=next((e for e in events if e.status!='available'),None);found=[e.data['point'] for e in reversed(events) if e.value is True]
                expected=None if bad or len(found)<d['order'] else found[d['order']-1]
                reason=bad.reason if bad else 'no_confirmed_structure_in_window' if expected is None else None
                if d.get('point')!=expected or p.reason!=reason:raise ValueError('invalid nth selection')
            elif p.kind=='structural_line' and d.get('points') and p.status=='available':
                a,b=[points[i] for i in d['points']];slope=(Decimal(b.value)-Decimal(a.value))/(b.origin_ordinal-a.origin_ordinal)
                value=slope if d['output']=='slope' else Decimal(a.value)+slope*(d['target_ordinal']-a.origin_ordinal)
                if Decimal(d['slope'])!=slope or Decimal(p.value)!=value or max(a.available_at,b.available_at)>p.anchor:raise ValueError('invalid structural line')
            if p.kind in ('confirmed_pivot','pivot_at_origin') and d.get('point'):
                point=points[d['point']]
                if p.value!=point.value or point.available_at>p.anchor:raise ValueError('invalid extracted structural value')
    return dict(**result,structural_sources=len(sources),structural_observations=len(rows),confirmed_structures=len(points),structural_proofs=len(proofs))

def replay_bundle(snapshot,dataset):
    verify_bundle(snapshot)
    document=snapshot.structural_graph or snapshot.boolean_graph
    if document is None:return True
    from .. import indicator_library_v6 as library
    replay=library.evaluate(library.request(document,profile='composition_offline'),dataset,snapshot.decision,opt_in=True).snapshot
    for name in ('boolean_definitions','boolean_observations','structural_sources','structural_observations','confirmed_structures','temporal_proofs'):
        if getattr(replay,name)!=getattr(snapshot,name):raise ValueError('structural causal replay mismatch')
    return True
