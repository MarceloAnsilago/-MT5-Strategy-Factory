"""Bounded session consumers over frozen A-D evaluation and calendar slots."""
from bisect import bisect_right
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from time import perf_counter
from dataclasses import asdict
from .interaction_runtime import InteractionRuntime,verify_bundle as verify_interactions
from .structural_runtime import canonical
from .sequence_runtime import plain
from .trading_calendar import Slot,DataUnavailable,_wall,InvalidCalendar
from . import selection_contract as contract,recurrent_indicators as parameters
from .causal_dataset import MINUTES,timestamp
from .. import expressions_v4 as errors,expressions_v2 as hashes
from .. import selection_types


class SelectionRuntime(InteractionRuntime):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.selection_proofs={};self.session_plans={};self.selection_observations={}

    def quota(self,extra=1):
        super().quota(extra+len(self.selection_proofs))

    def definition(self,n):
        if n['kind'] not in contract.SELECTIONS:return super().definition(n)
        if id(n) not in self.keys:
            deps=set();query=self.bounded_hash(dict(contract=contract.VERSION,calendar=self.graph.document['calendar'],expression=canonical(n,self.graph,deps)))
            self.capacity(1);self.keys[id(n)]=(query,tuple(sorted(deps)))
        return self.keys[id(n)]

    def zone_definition(self,n):
        if not any(contract.contains(a,contract.SELECTIONS) for a in n['args']):return super().zone_definition(n)
        key=(tuple(map(id,n['args'])),n['reference'],n['instrument'],n['timeframe'])
        if key not in self.zone_definition_keys:
            if self.graph_identity is None:self.graph_identity=self.bounded_hash(self.graph.document)
            if self.parameter_identity is None:self.parameter_identity=self.bounded_hash(self.graph.document['parameters'])
            deps=set();args=canonical(n['args'],self.graph,deps)
            row=self.record(self.zone_definitions,dict(graph_identity=self.graph_identity,parameters_identity=self.parameter_identity,
                instrument=n['instrument'],timeframe=n['timeframe'],calendar=self.graph.document['calendar']['identity'],reference=n['reference'],
                args=args,value_types=[plain(asdict(selection_types.infer(a,self.graph))) for a in n['args']],dependencies=tuple(sorted(deps))))
            self.capacity(1);self.entries+=1;self.zone_definition_keys[key]=row.identity
        return self.zone_definitions[self.zone_definition_keys[key]]

    def session(self,at,offset=0):
        cal=self.ctx.calendar;i=bisect_right(cal.session_starts,at)-1-offset
        self.ctx.charge()
        if i<0:raise DataUnavailable('insufficient_session_history')
        self.metrics['sessions_examined']=self.metrics.get('sessions_examined',0)+1
        return cal.sessions[i]

    def plan(self,session,tf):
        key=(session.identity,tf)
        if key not in self.session_plans:
            # The exact native sf-calendar-1 interval partition, scoped to one
            # scheduled session. No data-driven ordinal compression or joining gaps.
            step=timedelta(minutes=MINUTES[tf]);slots=[];segments=[]
            estimate=sum(int((b-a+step-timedelta(microseconds=1))//step) for a,b in session.intervals)
            if estimate>4096:raise errors.EvaluationLimitError('session observation plan limit')
            reserve=3*estimate+4;self.capacity(reserve);self.ctx.charge(reserve)
            for segment,(start,end) in enumerate(session.intervals,1):
                cursor=start
                while cursor<end:
                    stop=min(cursor+step,end)
                    slots.append(Slot(f'{session.identity}:{tf}:{cursor.isoformat()}',tf,session.label,((cursor,stop),)))
                    segments.append(segment);cursor=stop
            self.entries+=reserve;self.session_plans[key]=(tuple(slots),tuple(segments),{s.start:i for i,s in enumerate(slots)})
            self.capacity()
        return self.session_plans[key]

    def choose(self,session,tf,selector,at):
        slots,segments,starts=self.plan(session,tf);by=selector['by']
        if by=='open_time':
            day=datetime.fromisoformat(session.label).date()+timedelta(days=selector['day_offset'])
            try:requested=_wall(day,selector['time'],selector['fold'],self.ctx.calendar.zone)
            except InvalidCalendar as exc:
                raise DataUnavailable('ambiguous_local_time' if 'ambiguous' in str(exc) else 'nonexistent_local_time') from exc
            index=starts.get(requested)
            if index is None:raise DataUnavailable('time_not_scheduled',requested.isoformat())
        elif by=='ordinal':
            self.capacity(len(segments))
            eligible=[i for i,seg in enumerate(segments) if selector['segment']==0 or seg==selector['segment']]
            self.ctx.charge(len(segments))
            if len(eligible)<selector['ordinal']:raise DataUnavailable('ordinal_not_scheduled')
            index=eligible[selector['ordinal']-1]
        elif by=='last_scheduled':index=len(slots)-1
        else:
            self.capacity(len(slots))
            index=bisect_right(tuple(s.end for s in slots),at)-1
            self.ctx.charge(len(slots))
            if index<0:raise DataUnavailable('selected_candle_not_closed')
        slot=slots[index]
        if slot.end>at:raise DataUnavailable('selected_candle_not_closed',slot.identity)
        return slot,index+1,segments[index]

    def observe_selection(self,arg,session,tf,slot,ordinal,segment):
        deps=set();expr=canonical(arg,self.graph,deps)
        identity=self.bounded_hash(expr);key=(identity,slot.identity)
        if key in self.selection_observations:
            self.metrics['selection_observation_reuses']=self.metrics.get('selection_observation_reuses',0)+1
            record=self.selection_proofs[self.selection_observations[key]]
            d=record.data
            return (errors.Missing(d['reason']) if d['status']=='unavailable' else d['value'] if type(d['value']) is bool else Decimal(d['value'])),record
        try:
            self.ctx.bar(slot,slot.end)
            value=self.ev(arg,slot.end)
        except DataUnavailable as exc:value=errors.Missing(exc.reason,exc.context)
        missing=isinstance(value,errors.Missing);i=bisect_right(self.ctx.source_times,slot.end)-1
        data=dict(record_type='observation',expression=expr,expression_identity=identity,dependencies=sorted(deps),
            instrument=self.ctx.data.symbol,timeframe=tf,calendar=self.ctx.calendar.identity,timezone=self.ctx.calendar.document['timezone'],
            session=session.identity,session_date=session.label,session_intervals=[[a.isoformat(),b.isoformat()] for a,b in session.intervals],
            slot=slot.identity,ordinal=ordinal,segment=segment,open=slot.start.isoformat(),close=slot.end.isoformat(),
            local_open=slot.start.astimezone(self.ctx.calendar.zone).isoformat(),available_at=None if missing else slot.end.isoformat(),
            source_prefix=self.ctx.source_hashes[i] if i>=0 else None,status='unavailable' if missing else 'available',
            value=None if missing else value if type(value) is bool else parameters.proof_number(value),reason=value.reason if missing else None)
        record=self.record(self.selection_proofs,data);self.capacity(1);self.entries+=1;self.selection_observations[key]=record.identity
        self.metrics['selected_observations']=len(self.selection_observations)
        return value,record

    def metric(self,name,session,slot,ordinal,at_open=False):
        at=slot.start if at_open else slot.end
        elapsed=max(0,int((at-session.start).total_seconds()));remaining=max(0,int((session.end-at).total_seconds()))
        trading_elapsed=sum(max(0,int((min(at,b)-a).total_seconds())) for a,b in session.intervals if a<at)
        trading_total=sum(int((b-a).total_seconds()) for a,b in session.intervals)
        count=len(self.plan(session,slot.timeframe)[0]);completed=ordinal-1 if at_open else ordinal
        return Decimal(dict(elapsed_seconds=elapsed,remaining_seconds=remaining,trading_elapsed_seconds=trading_elapsed,
            trading_remaining_seconds=trading_total-trading_elapsed,bars_since_open=completed,bars_until_close=count-completed)[name])

    def evaluate(self,n,at):
        if n['kind'] not in contract.SELECTIONS:return super().evaluate(n,at)
        began=perf_counter();query,deps=self.definition(n);key=(query,at.isoformat())
        if key in self.cache:return self.cache[key]
        self.quota();rows=[];data={};slot=None
        if self.graph_identity is None:self.graph_identity=self.bounded_hash(self.graph.document)
        try:
            if n['instrument']!=self.ctx.data.symbol:raise DataUnavailable('instrument_unavailable')
            k=n['kind']
            if k=='select_at':
                session=self.session(at,n['session']);slot,ordinal,segment=self.choose(session,n['timeframe'],n['selector'],at)
                result,row=self.observe_selection(n['arg'],session,n['timeframe'],slot,ordinal,segment);rows.append(row.identity)
            else:
                slot=self.ctx.select(n['timeframe'],'closed',1,at)
                session=self.session(slot.start)
                if slot.end>session.end:raise DataUnavailable('time_not_scheduled')
                slots,segments,starts=self.plan(session,n['timeframe']);ordinal=starts[slot.start]+1;segment=segments[ordinal-1]
                self.ctx.bar(slot,slot.end)
                if k=='same_time_volume':
                    result,row=self.observe_selection(n['arg'],session,n['timeframe'],slot,ordinal,segment);rows.append(row.identity);values=[]
                    local=slot.start.astimezone(self.ctx.calendar.zone)
                    selector=dict(by='ordinal',ordinal=ordinal,segment=0) if n['match']=='ordinal' else dict(by='open_time',time=local.strftime('%H:%M'),day_offset=(local.date()-datetime.fromisoformat(session.label).date()).days,fold=local.fold)
                    base=bisect_right(self.ctx.calendar.session_starts,session.start)-1
                    for offset in range(1,n['sessions']+1):
                        if base-offset<0:raise DataUnavailable('insufficient_session_history')
                        previous=self.ctx.calendar.sessions[base-offset];self.metrics['sessions_examined']=self.metrics.get('sessions_examined',0)+1
                        try:s,o,seg=self.choose(previous,n['timeframe'],selector,at)
                        except DataUnavailable as exc:
                            if exc.reason in ('time_not_scheduled','ordinal_not_scheduled'):raise DataUnavailable('comparable_observation_not_scheduled',previous.identity) from exc
                            raise
                        v,row=self.observe_selection(n['arg'],previous,n['timeframe'],s,o,seg);rows.append(row.identity);values.append(v)
                    missing=next((v for v in [result,*values] if isinstance(v,errors.Missing)),None)
                    if missing is not None:result=missing
                    else:
                        mean=self.numeric('div',[sum(values,Decimal(0)),Decimal(n['sessions'])]);data['denominator']=parameters.proof_number(mean)
                        result=errors.Missing('zero_comparable_volume_denominator') if mean==0 else self.numeric('div',[result,mean])
                elif k=='session_metric':result=self.metric(n['metric'],session,slot,ordinal)
                elif k=='session_gate':result=at==slot.end and n['start']<=self.metric(n['metric'],session,slot,ordinal,True)<n['end']
                else:
                    local=slot.start.astimezone(self.ctx.calendar.zone);clock=local.strftime('%H:%M')
                    window=any(w['start']<=clock<w['end'] if w['start']<w['end'] else clock>=w['start'] or clock<w['end'] for w in n['windows'])
                    member=not(n['times'] or n['ordinals'] or n['windows']) or clock in n['times'] or ordinal in n['ordinals'] or window
                    result=at==slot.end and member and (not n['weekdays'] or local.weekday() in n['weekdays'])
                data.update(native_boundary=at==slot.end,session=session.identity,session_date=session.label,ordinal=ordinal,segment=segment,
                    open=slot.start.isoformat(),close=slot.end.isoformat(),local_open=slot.start.astimezone(self.ctx.calendar.zone).isoformat(),
                    scheduled_intervals=[[a.isoformat(),b.isoformat()] for a,b in session.intervals])
        except DataUnavailable as exc:result=errors.Missing(exc.reason,exc.context);data['context']=exc.context
        missing=isinstance(result,errors.Missing)
        data.update(record_type='query',contract=contract.VERSION,query=query,expression=n,graph_identity=self.graph_identity,
            calendar=self.ctx.calendar.identity,timezone=self.ctx.calendar.document['timezone'],dependencies=deps,decision=at.isoformat(),
            selected=rows,slot=slot.identity if slot else None,status='unavailable' if missing else 'available',
            value=None if missing else result if type(result) is bool else parameters.proof_number(result),reason=result.reason if missing else None)
        row=self.record(self.selection_proofs,data);self.cache[key]=result;self.proofs[key]=row
        self.metrics.update(temporal_effective_queries=len(self.cache),temporal_key_hash_bytes=self.budget.bytes,
            selection_unique_proofs=len(self.selection_proofs),selection_unique_queries=sum(r.data['record_type']=='query' for r in self.selection_proofs.values()))
        self.metrics['selection_inclusive_seconds']=self.metrics.get('selection_inclusive_seconds',0)+perf_counter()-began
        self.capacity();return result


def _verify_bundle(snapshot):
    result=verify_interactions(snapshot);records={r.identity:r.data for r in snapshot.selection_proofs}
    from .temporal_runtime import TemporalProof
    for proof in snapshot.temporal_proofs:
        if isinstance(proof,TemporalProof):
            payload=asdict(proof);digest=payload.pop('causal_sha256')
            if hashes._hash(plain(payload))!=digest:raise ValueError('temporal proof integrity mismatch')
            if proof.calendar_identity!=snapshot.calendar_identity or proof.decision!=snapshot.decision:raise ValueError('temporal binding mismatch')
    if len(records)!=len(snapshot.selection_proofs):raise ValueError('duplicate selection record')
    graph=snapshot.selection_graph
    if graph is None:raise ValueError('unresolved selection graph')
    dependencies={m for r in snapshot.selection_proofs for m in r.data.get('dependencies',())}
    from ..library_plan_v8 import compile_graph
    from ..indicator_library_v8 import request
    compiled=compile_graph(request(graph,profile='composition_offline'))
    if not dependencies.issubset({m.identity for n in compiled.nodes.values() for m in n.buffers.values()}):raise ValueError('unresolved selection buffer dependency')
    for identity,d in records.items():
        if hashes._hash(d)!=identity:raise ValueError('selection integrity mismatch')
        if d['calendar']!=snapshot.calendar_identity or d['status'] not in ('available','unavailable'):raise ValueError('invalid selection binding')
        if d['status']=='unavailable':
            if d['value'] is not None or not d['reason']:raise ValueError('invalid unavailable selection')
        elif d['value'] is None or d['reason'] is not None:raise ValueError('invalid available selection')
        if d['record_type']=='observation':
            if hashes._hash(d['expression'])!=d['expression_identity']:raise ValueError('selection expression mismatch')
            if not d['open']<d['close']<=snapshot.decision:raise ValueError('premature selection observation')
            if d['status']=='available' and d['available_at']!=d['close']:raise ValueError('invalid selection availability')
        elif d['record_type']=='query':
            if hashes._hash(graph)!=d['graph_identity'] or d['decision']>snapshot.decision:raise ValueError('unresolved selection query')
            selected=[records[i] for i in d['selected']]
            if any(x['record_type']!='observation' or x['close']>d['decision'] for x in selected):raise ValueError('invalid selected dependency')
            if d['status']=='available' and d['expression']['kind']=='select_at' and (len(selected)!=1 or d['value']!=selected[0]['value']):raise ValueError('selected value mismatch')
            if d['status']=='available' and d['expression']['kind']=='same_time_volume':
                if len(selected)!=d['expression']['sessions']+1 or any(x['status']!='available' for x in selected):raise ValueError('invalid comparable window')
                current,*previous=selected
                if len({x['session'] for x in selected})!=len(selected) or any(x['open']>=current['open'] for x in previous):raise ValueError('invalid prior session set')
                mean=sum((Decimal(x['value']) for x in previous),Decimal(0))/len(previous)
                if mean==0 or Decimal(d['value'])!=Decimal(current['value'])/mean:raise ValueError('invalid relative volume')
        else:raise ValueError('unknown selection record')
    return dict(result,selection_records=len(records))


def verify_bundle(snapshot):
    from decimal import localcontext,Context
    with localcontext(Context(prec=34)):return _verify_bundle(snapshot)


def replay_bundle(snapshot,dataset):
    # Replay resolves the actual calendar slots, whole expressions and all A-D
    # subproofs. Integrity verification alone does not certify a supplied dataset.
    from .. import indicator_library_v8 as library
    from decimal import localcontext,Context
    with localcontext(Context(prec=34)):verify_bundle(snapshot)
    replay=library.evaluate(library.request(snapshot.selection_graph,profile='composition_offline'),dataset,snapshot.decision,opt_in=True).snapshot
    for name in ('selection_proofs','temporal_proofs','boolean_definitions','boolean_observations','structural_sources',
                 'structural_observations','confirmed_structures','zone_definitions','zones','interaction_candles','contacts','frozen_references','buffers','observations'):
        if getattr(replay,name)!=getattr(snapshot,name):raise ValueError('selection causal replay mismatch: '+name)
    return True
