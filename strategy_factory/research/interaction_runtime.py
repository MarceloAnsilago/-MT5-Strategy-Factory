"""Prior-open level snapshots and bounded interaction queries on the approved runtime."""
from dataclasses import dataclass,asdict
from decimal import Decimal,localcontext,Context
from time import perf_counter
from .structural_runtime import StructuralRuntime as Base,canonical,verify_bundle as verify_structural
from .sequence_runtime import plain
from . import interaction_contract as contract,recurrent_indicators as parameters
from .trading_calendar import DataUnavailable
from .. import interaction_types as types,expressions_v4 as errors,expressions_v2 as hashes
from ..composition_graph import children
from ..admission_budget import inspect_json

@dataclass(frozen=True)
class Record:
    identity:str
    data:dict

@dataclass(frozen=True)
class InteractionProof:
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
    value:bool|int|str|None
    reason:str|None
    data:dict

def geometry(c,z,direction,basis):
    hit=Decimal(c['high'])>=Decimal(z['lower']) and Decimal(c['low'])<=Decimal(z['upper'])
    return hit and (direction=='any' or direction=='from_above' and Decimal(basis)>Decimal(z['upper']) or direction=='from_below' and Decimal(basis)<Decimal(z['lower']))

class InteractionRuntime(Base):
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.zone_definitions={};self.zones={};self.candles={};self.contacts={};self.frozen={}
        self.zone_definition_keys={};self.zone_keys={};self.candle_keys={};self.contact_keys={};self.frozen_keys={};self.interaction_requests=0

    def quota(self,extra=1):
        count=len(self.cache)+len(self.observations)+len(self.windows)+len(self.numeric_observations)+len(self.sources)+len(self.points)+len(self.searches)
        count+=sum(map(len,(self.zone_definitions,self.zones,self.candles,self.contacts,self.frozen)))
        if count+extra>contract.MAX_QUERIES:raise errors.EvaluationLimitError('combined interaction/temporal record budget')

    def definition(self,n):
        if id(n) not in self.keys:
            deps=set();identity=self.bounded_hash(dict(contract=contract.VERSION,calendar=self.graph.document['calendar'],expression=canonical(n,self.graph,deps)))
            self.capacity(1);self.keys[id(n)]=(identity,tuple(sorted(deps)))
        return self.keys[id(n)]

    def record(self,table,data):
        size=8+inspect_json(plain(data),max_bytes=131072,max_items=16384)['items'];self.capacity(size);self.ctx.charge(size)
        began=perf_counter();identity=self.bounded_hash(plain(data))
        if identity not in table:self.quota();self.entries+=size;table[identity]=Record(identity,plain(data))
        self.metrics['interaction_proof_seconds']=self.metrics.get('interaction_proof_seconds',0)+perf_counter()-began
        self.capacity();return table[identity]

    def zone_definition(self,n):
        key=(tuple(map(id,n['args'])),n['reference'],n['instrument'],n['timeframe'])
        if key not in self.zone_definition_keys:
            if self.graph_identity is None:self.graph_identity=self.bounded_hash(self.graph.document)
            if self.parameter_identity is None:self.parameter_identity=self.bounded_hash(self.graph.document['parameters'])
            deps=set();args=canonical(n['args'],self.graph,deps)
            row=self.record(self.zone_definitions,dict(graph_identity=self.graph_identity,parameters_identity=self.parameter_identity,instrument=n['instrument'],timeframe=n['timeframe'],
                calendar=self.graph.document['calendar']['identity'],reference=n['reference'],args=args,value_types=[plain(asdict(types.infer(a,self.graph))) for a in n['args']],dependencies=tuple(sorted(deps))))
            self.capacity(1);self.entries+=1;self.zone_definition_keys[key]=row.identity
        return self.zone_definitions[self.zone_definition_keys[key]]

    def point_dependencies(self,n,at):
        if n['kind'] in ('confirmed_pivot','pivot_at_origin','structural_line'):
            key=self.query_key(n,at)
            if key not in self.proofs:raise DataUnavailable('level_identity_unresolved')
            if n['kind']=='structural_line':return set(self.proofs[key].data.get('points',()))
            return {self.selected[key]} if key in self.selected else set()
        return {p for a in children(n) for p in self.point_dependencies(a,at)}

    def zone(self,n,slot):
        definition=self.zone_definition(n);key=(definition.identity,slot.start)
        if key not in self.zone_keys:
            began=perf_counter();values=[self.ev(a,slot.start) for a in n['args']]
            self.metrics['level_evaluation_seconds']=self.metrics.get('level_evaluation_seconds',0)+perf_counter()-began
            missing=next((v for v in values if isinstance(v,errors.Missing)),None)
            reason=missing.reason if missing else 'negative_zone_tolerance' if any(v<0 for v in values[1:]) else None
            points=tuple(sorted({p for a in n['args'] for p in self.point_dependencies(a,slot.start)})) if not reason else ()
            data=dict(definition=definition.identity,known_at=slot.start.isoformat(),read_at=slot.start.isoformat(),status='unavailable' if reason else 'available',reason=reason,
                values=[None if isinstance(v,errors.Missing) else parameters.proof_number(v) for v in values],structural_points=points,level_identity=None,level=None,lower=None,upper=None)
            if not reason:
                level,lo,hi=values;data.update(level=parameters.proof_number(level),lower=parameters.proof_number(self.numeric('sub',[level,lo])),upper=parameters.proof_number(self.numeric('add',[level,hi])))
                data['level_identity']=self.bounded_hash(dict(definition=definition.identity,points=list(points),values=data['values'],epoch=data['known_at'] if n['reference']=='prior_open' else None))
            row=self.record(self.zones,data);self.zone_keys[key]=row.identity
        else:self.metrics['zone_reuses']=self.metrics.get('zone_reuses',0)+1
        return self.zones[self.zone_keys[key]]

    def candle(self,tf,slot):
        key=(tf,slot.identity)
        if key not in self.candle_keys:
            self.ctx.window(tf,1,0,slot.end);bar=self.ctx.bar(slot,slot.end)
            from bisect import bisect_right
            i=bisect_right(self.ctx.source_times,slot.end)-1
            row=self.record(self.candles,dict(instrument=self.ctx.data.symbol,timeframe=tf,calendar=self.graph.document['calendar']['identity'],slot=slot.identity,
                ordinal=bisect_right(self.ctx.end_cache[tf],slot.end)-1,start=slot.start.isoformat(),end=slot.end.isoformat(),available_at=slot.end.isoformat(),open=parameters.proof_number(bar.open),high=parameters.proof_number(bar.high),
                low=parameters.proof_number(bar.low),close=parameters.proof_number(bar.close),source_prefix=self.ctx.source_hashes[i] if i>=0 else None))
            self.candle_keys[key]=row.identity
        return self.candles[self.candle_keys[key]]

    def previous(self,tf,slot):return self.candle(tf,self.ctx.select(tf,'closed',2,slot.end))

    def contact(self,n,slot,zone,direction=None,basis=None):
        direction=n['direction'] if direction is None else direction;basis=n['direction_basis'] if basis is None else basis
        c=self.candle(n['timeframe'],slot);previous=self.previous(n['timeframe'],slot) if basis=='previous_close' else None
        key=(c.identity,zone.identity,direction,basis)
        if key not in self.contact_keys:
            if zone.data['known_at']>c.data['start']:raise DataUnavailable('level_not_known_at_open')
            value=c.data['open'] if basis=='open' else previous.data['close']
            row=self.record(self.contacts,dict(candle=c.identity,zone=zone.identity,previous=previous.identity if previous else None,direction=direction,basis=basis,basis_value=value,
                result=geometry(c.data,zone.data,direction,value),semantics='closed_OHLC_geometry_only'))
            self.contact_keys[key]=row.identity
        return self.contacts[self.contact_keys[key]]

    def atom(self,n,slot):
        c=self.candle(n['timeframe'],slot);z=self.zone(n,slot);data=dict(candle=c.identity,zone=z.identity)
        p=self.previous(n['timeframe'],slot) if n['kind']=='breakout' else None
        if p:data['previous']=p.identity
        if z.data['status']!='available':return errors.Missing(z.data['reason']),data
        if n['kind']=='zone_value':return Decimal(z.data[n['component']]),dict(data,component=n['component'])
        if n['kind']=='touch':
            contact=self.contact(n,slot,z);return contact.data['result'],dict(data,contact=contact.identity)
        lo,hi=Decimal(z.data['lower']),Decimal(z.data['upper']);close=Decimal(c.data['close']);up=n['direction']=='up'
        if n['kind']=='breakout':result=Decimal(p.data['close'])<=hi and close>hi if up else Decimal(p.data['close'])>=lo and close<lo
        else:result=Decimal(c.data['high'])>=hi and close<lo if up else Decimal(c.data['low'])<=lo and close>hi
        return result,dict(data,direction=n['direction'])

    def freeze(self,zone,scope,at,trigger=None):
        key=(zone.identity,scope,at,trigger)
        if key not in self.frozen_keys:
            if len(self.frozen)>=contract.MAX_FROZEN:raise errors.EvaluationLimitError('frozen reference limit within combined record budget')
            row=self.record(self.frozen,dict(zone=zone.identity,scope=scope,freeze_at=at,trigger=trigger,level_identity=zone.data['level_identity'],original_known_at=zone.data['known_at']))
            self.frozen_keys[key]=row.identity
        return self.frozen[self.frozen_keys[key]]

    def retest(self,n,slot):
        maximum=parameters.resolve(n['max_lookback'],self.graph.document['parameters']);path=self.ctx.window(n['timeframe'],maximum+1,0,slot.end)
        c=self.candle(n['timeframe'],slot);descriptor=n['arg'];candidates=[]
        for s in path[:-1]:
            self.ev(descriptor,s.end);candidates.append(self.query_key(descriptor,s.end))
        data=dict(candle=c.identity,candidates=tuple(self.proofs[k].identity for k in candidates),max_lookback=maximum,selected=None,frozen=None,contact=None,confirmation=n['confirmation'],invalidation=n['invalidation'],direction=descriptor['direction'],outcome=None)
        self.metrics['breakout_candidates_evaluated']=self.metrics.get('breakout_candidates_evaluated',0)+len(candidates)
        bad=next((self.cache[k] for k in candidates if isinstance(self.cache[k],errors.Missing)),None)
        if bad:return bad,data
        selected=next((k for k in reversed(candidates) if self.cache[k] is True),None)
        if selected is None:return errors.Missing('no_prior_breakout_in_window'),data
        event=self.proofs[selected];z=self.zones[event.data['zone']];event_candle=self.candles[event.data['candle']]
        frozen=self.freeze(z,'breakout',event_candle.data['end'],event.identity);data.update(selected=event.identity,frozen=frozen.identity)
        later=[self.candle(n['timeframe'],s) for s in path if s.end.isoformat()>event_candle.data['end']]
        data['later_candles']=tuple(x.identity for x in later)
        up=descriptor['direction']=='up';invalid=n['invalidation']=='opposite_close' and any(Decimal(x.data['close'])<Decimal(z.data['lower']) if up else Decimal(x.data['close'])>Decimal(z.data['upper']) for x in later)
        touch=self.contact(dict(timeframe=n['timeframe']),slot,z,'any','open');data['contact']=touch.identity
        if invalid:data['outcome']='invalidated';return False,data
        confirmed=n['confirmation']=='contact' or (Decimal(c.data['close'])>Decimal(z.data['upper']) if up else Decimal(c.data['close'])<Decimal(z.data['lower']))
        data['outcome']='return_confirmed' if touch.data['result'] and confirmed else 'no_confirmed_return'
        return touch.data['result'] and confirmed,data

    def episodes(self,n,slot):
        count=parameters.resolve(n['period'],self.graph.document['parameters']);extra=n['boundary']=='started';path=self.ctx.window(n['timeframe'],count+extra,0,slot.end)
        descriptor=n['arg'];frozen=None;z=None
        if n['identity_policy']=='freeze_window':
            z=self.zone(descriptor,path[0])
            if z.data['status']!='available':return errors.Missing(z.data['reason']),dict(contacts=(),boundary=n['boundary'],identity_policy=n['identity_policy'])
            frozen=self.freeze(z,'window',path[0].start.isoformat())
        contacts=[];identities=[];missing=[]
        for s in path:
            zone=z if z else self.zone(descriptor,s)
            if zone.data['status']!='available':missing.append(zone.data['reason']);continue
            identities.append(zone.data['level_identity']);contacts.append(self.contact(descriptor,s,zone))
        data=dict(contacts=tuple(x.identity for x in contacts),boundary=n['boundary'],identity_policy=n['identity_policy'],frozen=frozen.identity if frozen else None,period=count)
        if missing:return errors.Missing(missing[0]),data
        if len(set(identities))>1:return errors.Missing('level_identity_changed'),data
        values=[x.data['result'] for x in contacts]
        result=sum(b and not a for a,b in zip(values,values[1:]))+(int(values[0]) if not extra else 0)
        return Decimal(result),data

    def evaluate(self,n,at):
        if n['kind'] not in contract.INTERACTIONS:return super().evaluate(n,at)
        self.interaction_requests+=1;began=perf_counter();slot=None;data={};query=self.definition(n)[0]
        if self.graph_identity is None:self.graph_identity=self.bounded_hash(self.graph.document)
        try:
            if n['instrument']!=self.ctx.data.symbol:raise DataUnavailable('instrument_unavailable')
            slot=self.ctx.select(n['timeframe'],'closed',1,at);key=(query,slot.identity)
        except DataUnavailable as exc:key=(query,'unanchored:'+at.isoformat());result=errors.Missing(exc.reason,exc.context)
        else:
            if key in self.cache:return self.cache[key]
            self.quota()
            try:
                if n['kind'] in contract.ATOMS:result,data=self.atom(n,slot)
                elif n['kind']=='retest':result,data=self.retest(n,slot)
                else:result,data=self.episodes(n,slot)
            except DataUnavailable as exc:result=errors.Missing(exc.reason,exc.context)
        if key in self.cache:return self.cache[key]
        self.metrics['interaction_evaluation_inclusive_seconds']=self.metrics.get('interaction_evaluation_inclusive_seconds',0)+perf_counter()-began
        missing=isinstance(result,errors.Missing);data.update(formula=n['formula'],availability=n['availability'])
        if not missing and n['kind'] in ('touch','breakout','rejection','retest'):
            frozen=self.frozen[data['frozen']].data if data.get('frozen') else None
            binding=dict(zone=frozen['zone'],freeze_at=frozen['freeze_at']) if frozen else None
            data['event_identity']=self.bounded_hash(dict(query=query,candle=data['candle'],zone=data.get('zone'),frozen=binding,result=result))
        payload=dict(query=query,graph_identity=self.graph_identity,kind=n['kind'],instrument=n['instrument'],sampling_timeframe=n['timeframe'],calendar_identity=self.graph.document['calendar']['identity'],
            decision=self.ctx.decision.isoformat(),anchor=slot.end.isoformat() if slot else None,status='unavailable' if missing else 'available',value=None if missing else result if type(result) is bool else int(result) if n['kind']=='touch_episodes' else parameters.proof_number(result),reason=result.reason if missing else None,data=data)
        size=16+inspect_json(plain(data),max_bytes=131072,max_items=16384)['items'];self.capacity(size);self.entries+=size;self.ctx.charge(size);self.quota()
        began=perf_counter();identity=self.bounded_hash(plain(payload));self.cache[key]=result;self.proofs[key]=InteractionProof(identity,**payload)
        self.metrics['interaction_proof_seconds']=self.metrics.get('interaction_proof_seconds',0)+perf_counter()-began
        self.metrics.update(temporal_effective_queries=len(self.cache),temporal_key_hash_bytes=self.budget.bytes,frozen_references=len(self.frozen),interaction_requests=self.interaction_requests)
        self.capacity();return result

def _verify_bundle(snapshot):
    result=verify_structural(snapshot)
    tables=[snapshot.zone_definitions,snapshot.zones,snapshot.interaction_candles,snapshot.contacts,snapshot.frozen_references]
    for records in tables:
        if len({r.identity for r in records})!=len(records):raise ValueError('duplicate interaction record')
        for r in records:
            if hashes._hash(r.data)!=r.identity:raise ValueError('interaction record integrity mismatch')
    definitions={r.identity:r.data for r in snapshot.zone_definitions};zones={r.identity:r.data for r in snapshot.zones};candles={r.identity:r.data for r in snapshot.interaction_candles};contacts={r.identity:r.data for r in snapshot.contacts};frozen={r.identity:r.data for r in snapshot.frozen_references}
    points={p.identity:p for p in snapshot.confirmed_structures};proofs={p.identity:p for p in snapshot.temporal_proofs if isinstance(p,InteractionProof)}
    for d in definitions.values():
        if snapshot.interaction_graph is None or hashes._hash(snapshot.interaction_graph)!=d['graph_identity'] or hashes._hash(snapshot.interaction_graph['parameters'])!=d['parameters_identity']:raise ValueError('unresolved zone definition graph')
    for z in zones.values():
        d=definitions[z['definition']]
        if z['known_at']!=z['read_at']:raise ValueError('invalid zone knowledge epoch')
        for pid in z['structural_points']:
            if pid not in points or points[pid].available_at>z['known_at']:raise ValueError('premature structural level')
        if z['status']=='available':
            v,lo,hi=map(Decimal,z['values'])
            if min(lo,hi)<0 or Decimal(z['level'])!=v or Decimal(z['lower'])!=v-lo or Decimal(z['upper'])!=v+hi:raise ValueError('invalid zone arithmetic')
            identity=hashes._hash(dict(definition=z['definition'],points=z['structural_points'],values=z['values'],epoch=z['known_at'] if d['reference']=='prior_open' else None))
            if identity!=z['level_identity']:raise ValueError('invalid level identity')
        elif z['status']!='unavailable' or not z['reason']:raise ValueError('invalid unavailable zone')
    for c in candles.values():
        if c['end']!=c['available_at'] or c['end']>snapshot.decision:raise ValueError('invalid candle availability')
        if Decimal(c['low'])>min(Decimal(c['open']),Decimal(c['close'])) or Decimal(c['high'])<max(Decimal(c['open']),Decimal(c['close'])):raise ValueError('invalid OHLC')
    for x in contacts.values():
        c=candles[x['candle']];z=zones[x['zone']]
        basis=c['open'] if x['basis']=='open' else candles[x['previous']]['close']
        if x['basis']=='previous_close' and candles[x['previous']]['ordinal']+1!=c['ordinal']:raise ValueError('invalid direction predecessor')
        if z['known_at']>c['start'] or x['basis_value']!=basis or geometry(c,z,x['direction'],basis)!=x['result']:raise ValueError('invalid prior-known contact')
    for f in frozen.values():
        z=zones[f['zone']]
        if f['level_identity']!=z['level_identity'] or f['original_known_at']!=z['known_at'] or z['known_at']>f['freeze_at']:raise ValueError('invalid frozen reference')
        if f['trigger']:
            event=proofs[f['trigger']]
            if event.kind!='breakout' or event.value is not True or event.data['zone']!=f['zone'] or candles[event.data['candle']]['end']!=f['freeze_at']:raise ValueError('invalid freeze trigger')
    for p in proofs.values():
        payload=asdict(p);identity=payload.pop('identity')
        if hashes._hash(plain(payload))!=identity or snapshot.interaction_graph is None or hashes._hash(snapshot.interaction_graph)!=p.graph_identity:raise ValueError('interaction proof integrity mismatch')
        d=p.data
        if d.get('event_identity'):
            f=frozen[d['frozen']] if d.get('frozen') else None
            binding=dict(zone=f['zone'],freeze_at=f['freeze_at']) if f else None
            if hashes._hash(dict(query=p.query,candle=d['candle'],zone=d.get('zone'),frozen=binding,result=p.value))!=d['event_identity']:raise ValueError('invalid native event identity')
        if d.get('candle'):
            c=candles[d['candle']]
            if c['end']!=p.anchor:raise ValueError('interaction candle mismatch')
        if d.get('zone'):
            z=zones[d['zone']]
            if z['known_at']>c['start']:raise ValueError('level known too late')
            if p.status=='available':
                lo,hi,close=Decimal(z['lower']),Decimal(z['upper']),Decimal(c['close'])
                if p.kind=='zone_value':expected=z[d['component']]
                elif p.kind=='touch':expected=contacts[d['contact']]['result']
                elif p.kind=='breakout':
                    prior=Decimal(candles[d['previous']]['close']);expected=prior<=hi and close>hi if d['direction']=='up' else prior>=lo and close<lo
                else:expected=Decimal(c['high'])>=hi and close<lo if d['direction']=='up' else Decimal(c['low'])<=lo and close>hi
                if expected!=p.value:raise ValueError('invalid interaction formula result')
        if p.kind=='touch_episodes' and p.status=='available':
            xs=[contacts[i] for i in d['contacts']];values=[x['result'] for x in xs]
            if len(xs)!=d['period']+(d['boundary']=='started'):raise ValueError('invalid episode window')
            ordinals=[candles[x['candle']]['ordinal'] for x in xs]
            if ordinals!=list(range(ordinals[0],ordinals[0]+len(ordinals))):raise ValueError('noncontiguous episode window')
            if len({zones[x['zone']]['level_identity'] for x in xs})!=1:raise ValueError('episodes mix level identities')
            expected=sum(b and not a for a,b in zip(values,values[1:]))+(int(values[0]) if d['boundary']=='intersecting' else 0)
            if expected!=p.value:raise ValueError('invalid episode count')
        if p.kind=='retest':
            candidates=[proofs[i] for i in d.get('candidates',())]
            if candidates and all('candle' in x.data for x in candidates) and [candles[x.data['candle']]['ordinal'] for x in candidates]!=list(range(c['ordinal']-d['max_lookback'],c['ordinal'])):raise ValueError('noncontiguous prior breakout window')
            if p.status=='available':
                if any(x.status!='available' for x in candidates):raise ValueError('hidden unavailable candidate')
                latest=next((x for x in reversed(candidates) if x.value is True),None)
                if latest is None or latest.identity!=d['selected']:raise ValueError('invalid retest selection')
                f=frozen[d['frozen']];z=zones[f['zone']]
                if f['freeze_at']>c['start'] or latest.anchor>=p.anchor:raise ValueError('same-candle or future retest')
                up=d['direction']=='up';invalid=d['invalidation']=='opposite_close' and any(Decimal(candles[i]['close'])<Decimal(z['lower']) if up else Decimal(candles[i]['close'])>Decimal(z['upper']) for i in d['later_candles'])
                confirmed=d['confirmation']=='contact' or (Decimal(c['close'])>Decimal(z['upper']) if up else Decimal(c['close'])<Decimal(z['lower']))
                expected=not invalid and contacts[d['contact']]['result'] and confirmed
                if expected!=p.value:raise ValueError('invalid retest result')
    return dict(**result,zone_definitions=len(definitions),zones=len(zones),interaction_candles=len(candles),contacts=len(contacts),frozen_references=len(frozen),interaction_proofs=len(proofs))

def verify_bundle(snapshot):
    with localcontext(Context(prec=34)):return _verify_bundle(snapshot)

def replay_bundle(snapshot,dataset):
    verify_bundle(snapshot);document=snapshot.interaction_graph or snapshot.structural_graph or snapshot.boolean_graph
    if document is None:return True
    from .. import indicator_library_v7 as library
    replay=library.evaluate(library.request(document,profile='composition_offline'),dataset,snapshot.decision,opt_in=True).snapshot
    for name in ('boolean_definitions','boolean_observations','structural_sources','structural_observations','confirmed_structures','zone_definitions','zones','interaction_candles','contacts','frozen_references','temporal_proofs'):
        if getattr(replay,name)!=getattr(snapshot,name):raise ValueError('interaction causal replay mismatch')
    return True
