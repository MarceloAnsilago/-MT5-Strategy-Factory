"""Experimental selected incremental kernels with G.2.1 evidence lifecycle."""
from bisect import bisect_right
from dataclasses import dataclass
from decimal import Decimal,DecimalException,Context,localcontext,ROUND_HALF_EVEN,InvalidOperation,DivisionByZero,Overflow
import operator
from time import perf_counter

from . import expressions as v1,expressions_v2 as v2,expressions_v3 as v3,expressions_v4 as v4
from .library_plan_v8 import compile_graph
from .retention_plan import lifecycle
from .indicator_library_v8 import _identities
from .composition_graph import MAX_VECTOR_CELLS,ESTIMATED_CELL_BYTES
from .research import recurrent_indicators as indicators
from .research.calendar_series import CalendarDataset
from .research.volume_dataset import VolumeDataset
from .research.integrated_context import IntegratedContext
from .evidence_runtime_v1 import EvidenceRuntime as TemporalRuntime
from .evidence_stream_store import ProofMap
from .incremental_math import KERNELS
from .incremental_kernel import execute as execute_incremental
from .research import selection_contract as temporal
from .research.trading_calendar import DataUnavailable
from .research.causal_dataset import timestamp

InvalidDocument=v4.InvalidDocument
EvaluationError=v4.EvaluationError
EvaluationLimitError=v4.EvaluationLimitError
Missing=v4.Missing
_NOT_READY=('insufficient_history','dependency_not_ready','output_not_ready','origin_not_reached')


from .library_executor_v8 import BufferProof, Snapshot, Evaluation


def validate(document):
    graph=compile_graph(document);return graph.document,graph.root_type


def _evaluate(document,dataset,decision,*,arena,opt_in=False,max_work=v3.MAX_EVALUATION_WORK):
    if opt_in is not True:raise ValueError('explicit composition opt-in required')
    graph=compile_graph(document)
    return _execute(graph,dataset,decision,opt_in=opt_in,max_work=max_work,expression_identity=_identities(document)["expression"],arena=arena)


def _execute(graph,dataset,decision,*,opt_in=False,max_work=v3.MAX_EVALUATION_WORK,context=None,expression_identity=None,metrics=None,cache_ast_hashes=True,arena=None):
    if opt_in is not True:raise ValueError('explicit composition opt-in required')
    if arena is None:raise ValueError("explicit evidence arena required")
    d=graph.document
    metrics=metrics if metrics is not None else {}
    fingerprints={}
    temporal_engine=None
    if not isinstance(dataset,CalendarDataset):raise TypeError('CalendarDataset required')
    v1.integer(max_work,1,v3.MAX_EVALUATION_WORK)
    if dataset.calendar is not None and dataset.calendar.identity!=d['calendar']['identity']:
        raise InvalidDocument('calendar fingerprint mismatch')
    manifests={v2._hash(n.specification['source']):n.specification['source'] for n in graph.nodes.values() if n.specification['kind']=='volume_source'}
    ctx=context if context is not None else IntegratedContext(dataset,decision,max_work=max_work,manifests=list(manifests.values()),metrics=metrics);memo={};missing={};vectors={};proofs={};plans={}
    ctx.proofs=ProofMap(arena);proofs=ProofMap(arena)
    counts={};calls=[];passes=[];reuses=0;memo_hits=0;cells=0;temporary_peak=0
    def capacity(scratch=0):
        nonlocal temporary_peak
        arena.evaluation_work=ctx.work
        arena.charge(0)
        entries=(temporal_engine.entries+len(temporal_engine.keys) if temporal_engine else 0)+cells+len(memo)+len(proofs)+len(ctx.proofs)+len(fingerprints)+ctx.modeled_entries()+scratch+retention.modeled_entries+len(completed)+len(released)+5*len(events)+arena.modeled_entries+sum(128+2*r["parameters"].get("period",1)+4*len(r["pages"]) for r in metrics.get("incremental_checkpoints",[]))
        arena.base_entries=entries-arena.modeled_entries
        temporary_peak=max(temporary_peak,entries)
        if entries>MAX_VECTOR_CELLS:
            metrics["blocked_required_entries"]=entries
            raise EvaluationLimitError("composition temporary memory estimate exceeded")
    retention=lifecycle(graph)
    completed=set(); released=set(); events=[]; vector_peak=0
    metrics["retention_contract"]="sf-retention-1"
    def retire(position):
        nonlocal cells
        for identity in sorted(tuple(vectors)):
            if retention[identity]["last_consumer"] <= position and identity not in retention.pinned:
                removed=sum(len(v) for v in vectors.pop(identity).values())
                cells-=removed; released.add(identity)
                events.append((position,identity,removed))
        ctx.reserved_entries=cells
    requested={}
    for name,buffers in graph.requested.items():requested.setdefault(graph.nodes[name].identity,set()).update(buffers)
    def resolve(v):return indicators.resolve(v,d['parameters'])
    def reference(n):
        r=dict(n,shift=resolve(n['shift']))
        if n['kind']=='indicator_ref':r['parameters']=dict(period=resolve(n['parameters']['period']))
        return r
    def numeric(k,values):
        expr=dict(kind=k,args=[dict(kind='constant',unit='scalar',value=str(v)) for v in values])
        context=dict(closed_bars=0,bars={},indicators={},point_size=None,tick_size=None)
        try:return v1.evaluate(v2._v1doc(expr),context,opt_in=True).value
        except (ValueError,DecimalException) as exc:raise EvaluationError(str(exc)) from exc
    def read_buffer(n,at):
        node=graph.nodes[n['node']];meta=node.buffers[n['buffer']]
        slot=ctx.select(node.specification['timeframe'],'closed',resolve(n['shift']),at)
        value=vectors[node.identity].get(n['buffer'],{}).get(slot.identity,Missing('insufficient_history',meta.identity))
        if isinstance(value,Missing):
            missing[(meta.identity,slot.identity,at)]=value;return value
        index=bisect_right(ctx.source_times,slot.end)-1
        source_hash=ctx.source_hashes[index] if index>=0 else None
        began=perf_counter()
        digest=v2._hash(dict(source_prefix=source_hash,buffer=meta.identity,slot=slot.identity,value=indicators.proof_number(value)))
        key=(meta.identity,slot.identity,at)
        proofs[key]=BufferProof(node.identity,n['buffer'],meta.identity,slot.identity,at.isoformat(),slot.end.isoformat(),
            indicators.proof_number(value),meta.minimum,meta.warmup,None,tuple(graph.nodes[p].buffers[b].identity for p,b in meta.dependencies),digest)
        metrics['buffer_proof_seconds']=metrics.get('buffer_proof_seconds',0)+(perf_counter()-began)
        return value
    def ev(n,at):
        nonlocal memo_hits
        ctx.charge()
        if n.get('kind') in temporal.OPERATORS:
            temporal_engine.requests+=1
            metrics['temporal_requests']=temporal_engine.requests
        metrics['ast_calls']=metrics.get('ast_calls',0)+1
        if not cache_ast_hashes or id(n) not in fingerprints:
            fingerprint=v2._hash(n);metrics['ast_hash_calls']=metrics.get('ast_hash_calls',0)+1
            fingerprints[id(n)]=fingerprint
        else:fingerprint=fingerprints[id(n)]
        key=(fingerprint,at)
        if key in memo:memo_hits+=1;return memo[key]
        k=n['kind']
        try:
            if k in temporal.OPERATORS:value=temporal_engine.evaluate(n,at)
            elif k=='series_ref':value=read_buffer(n,at)
            elif k=='constant':value=n['value'] if n['type']=='boolean' else v1.number(n['value'])
            elif k=='parameter':
                p=d['parameters'][n['name']];value=p['value'] if p['type']=='boolean' else v1.number(p['value'])
            elif k in ('price_ref','indicator_ref','period_ref'):value=ctx.read(reference(n),at)
            elif k in ('highest','lowest'):
                extrema_began=perf_counter()
                if n['instrument']!=dataset.symbol:raise DataUnavailable('instrument_unavailable')
                window_began=perf_counter()
                window=ctx.window(n['timeframe'],resolve(n['period']),resolve(n['offset']),at)
                metrics['extrema_window_seconds']=metrics.get('extrema_window_seconds',0)+(perf_counter()-window_began)
                vals=[ev(n['series'],slot.end) for slot in window]
                value=next((v for v in vals if isinstance(v,Missing)),None)
                if value is None:value=max(vals) if k=='highest' else min(vals)
                metrics['extrema_inclusive_seconds']=metrics.get('extrema_inclusive_seconds',0)+(perf_counter()-extrema_began)
            else:
                if k=='if_then_else':vals=[ev(n[x],at) for x in ('condition','then','else')]
                elif k in ('not','convert'):vals=[ev(n['arg'],at)]
                else:vals=[ev(a,at) for a in n['args']]
                value=next((v for v in vals if isinstance(v,Missing)),None)
                if value is None:
                    if k=='if_then_else':value=vals[1] if vals[0] else vals[2]
                    elif k=='not':value=not vals[0]
                    elif k=='and':value=all(vals)
                    elif k=='or':value=any(vals)
                    elif k in v3.COMPARISONS:value={'gt':operator.gt,'lt':operator.lt,'ge':operator.ge,'le':operator.le,'eq':operator.eq,'ne':operator.ne}[k](*vals)
                    elif k=='convert':value=numeric('div' if n['to']=='scalar' else 'mul',[vals[0],Decimal(100)])
                    else:value=numeric(k,vals)
        except DataUnavailable as exc:
            value=Missing(exc.reason,exc.context);missing[(key,exc.reason)]=value
        memo[key]=value;capacity();return value
    temporal_engine=TemporalRuntime(ctx,graph,ev,capacity,numeric,metrics,arena=arena)
    valid_calendar=dataset.calendar is not None and dataset.calendar.status(decision)!='calendar_unknown'
    if valid_calendar:
        # Plan slots, but reserve only vectors that are about to be allocated.
        for name in graph.order:
            tf=graph.nodes[name].specification['timeframe']
            if tf not in plans:plans[tf]=tuple(s for s in ctx.slots(tf) if s.end<=ctx.decision and s.start>=dataset.first and s.covered)
        capacity()
        for node in graph.nodes.values():
            spec=node.specification
            if spec['kind']=='indicator' and spec['indicator']=='CUMSUM':
                origin=timestamp(spec['parameters']['origin'])
                if dataset.first<=origin<=ctx.decision:
                    matches=[s for s in ctx.slots(spec['timeframe']) if s.start==origin]
                    if not matches:raise InvalidDocument('prefix origin must match an expected slot opening')
        for position,name in enumerate(graph.order):
            retire(position-1)
            node=graph.nodes[name];spec=node.specification;identity=node.identity;slots=plans[spec['timeframe']]
            if identity in vectors:reuses+=1;continue
            cells+=len(slots)*len(requested[identity]);ctx.reserved_entries=cells
            vector_peak=max(vector_peak,cells);capacity()
            completed.add(identity)
            counts[identity]=1;buffers=requested[identity];kind=spec['kind']
            if spec['instrument']!=dataset.symbol:
                vectors[identity]={b:{s.identity:Missing('instrument_unavailable') for s in slots} for b in buffers};continue
            if kind in ('ohlc_source','numeric_source','derived_source','volume_source'):
                result={};blocked=None
                for slot in slots:
                    ctx.charge()
                    try:
                        bar=ctx.bar(slot,slot.end)
                        value=bar.prices() if kind=='ohlc_source' else dataset.aggregate_volume(spec['source'],slot,slot.end,ctx.charge) if kind=='volume_source' else ev(spec['expression'],slot.end)
                    except DataUnavailable as exc:value=Missing(exc.reason,exc.context)
                    if kind in ('ohlc_source','volume_source') and isinstance(value,Missing):blocked=value
                    if blocked is not None:value=blocked
                    result[slot.identity]=value
                vectors[identity]={next(iter(buffers)):result}
            elif kind=='buffer_alias':
                ctx.charge(len(slots)*len(buffers))
                vectors[identity]={b:dict(vectors[graph.nodes[spec['outputs'][b]['node']].identity][spec['outputs'][b]['buffer']]) for b in buffers}
            else:
                inp=spec['inputs'][0];parent=graph.nodes[inp['node']]
                inputs=[(graph.nodes[i['node']],i['buffer']) for i in spec['inputs']]
                sources=[vectors[p.identity][b] for p,b in inputs]
                parameters={k:resolve(v) for k,v in spec['parameters'].items()};n=spec['indicator']
                if n in KERNELS:
                    vectors[identity]=execute_incremental(node,graph,slots,sources,parameters,buffers,ctx,arena,capacity,metrics,_NOT_READY)
                    calls.extend((identity,n,b) for b in sorted(buffers));passes.append((identity,n,1))
                    sources=None;continue
                metrics.setdefault('integral_fallback_nodes',[]).append((identity,n))
                sequence=[];indices=[];leading={};block=None;started=False
                origin=timestamp(parameters['origin']) if n=='CUMSUM' else None
                for slot in slots:
                    ctx.charge()
                    if origin is not None:
                        if slot.start<origin:leading[slot.identity]=Missing('origin_not_reached',parameters['origin']);continue
                        if origin<dataset.first:block=Missing('insufficient_history','prefix origin outside data coverage')
                    values=[source.get(slot.identity,Missing('insufficient_history',inp['node'])) for source in sources]
                    value=next((v for v in values if isinstance(v,Missing)),values[0] if len(values)==1 else values)
                    if block is not None:leading[slot.identity]=block;continue
                    if isinstance(value,Missing):
                        if origin is None and not started and value.reason in _NOT_READY:
                            leading[slot.identity]=Missing('dependency_not_ready',parent.buffers[inp['buffer']].identity+':'+value.reason)
                        else:block=value;leading[slot.identity]=value
                        continue
                    started=True;sequence.append(value);indices.append(slot.identity)
                ctx.charge(indicators.cost(n,len(sequence),parameters,buffers))
                scratch=indicators.scratch(n,len(sequence),parameters,buffers)
                metrics["scratch_peak_entries"]=max(metrics.get("scratch_peak_entries",0),scratch)
                capacity(scratch)
                kernel_began=perf_counter()
                try:
                    if n=='SF_SESSION_SUM':
                        by_id={s.identity:s for s in slots};groups=[ctx.session_group(by_id[index]) for index in indices]
                        computed,kernel_count=indicators.calculate_sessions(sequence,groups,buffers)
                    else:computed,kernel_count=indicators.calculate(n,sequence,parameters,buffers)
                except (ValueError,DecimalException) as exc:raise EvaluationError(str(exc)) from exc
                metrics['vector_kernel_seconds']=metrics.get('vector_kernel_seconds',0)+(perf_counter()-kernel_began)
                calls.extend((identity,n,b) for b in sorted(buffers))
                passes.append((identity,n,kernel_count))
                vectors[identity]={}
                for b in sorted(buffers):
                    out=dict(leading)
                    for index,value in zip(indices,computed[b]):
                        out[index]=(Missing(value.reason) if isinstance(value,indicators.Unavailable) else Missing('output_not_ready',node.buffers[b].identity) if value is None else
                                    Missing('undefined_statistic',value.reason) if isinstance(value,indicators.Undefined) else value)
                    vectors[identity][b]=out
            # Drop loop-local owners too; deleting the vector registry alone is insufficient.
            result=sources=sequence=indices=leading=computed=out=values=value=None
        retire(len(graph.order)-1)
        metrics.update(retained_buffers=sum(len(v) for v in vectors.values()),
            released_nodes=len(released),released_cells=sum(e[2] for e in events),
            retention_events=tuple(events),retained_vector_cells=cells,peak_vector_cells=vector_peak,
            pinned_nodes=tuple(sorted(retention.pinned)),scratch_policy='unchanged frozen conservative bound')
        capacity()
        # Leading warmup during graph construction is diagnostic, not a root failure.
        missing.clear()
        value=ev(d['expression'],ctx.decision)
        if isinstance(value,Missing) and value not in missing.values():missing['root']=value
    else:
        value=Missing('calendar_unknown');missing['calendar']=value
    snap=Snapshot('sf-library-snapshot-8',expression_identity or v2._hash(dict(policy='sf-buffer-demand-8',document=d)),d['calendar']['identity'],timestamp(decision).isoformat(),
        ctx.proofs.sequence(),proofs.sequence(),tuple(missing.values()),ctx.volume_sources,ctx.work,cells,cells*ESTIMATED_CELL_BYTES,temporary_peak,temporary_peak*ESTIMATED_CELL_BYTES,
        tuple(sorted(counts.items())),tuple(calls),tuple(passes),reuses,memo_hits,temporal_engine.proof_sequence(),temporal_engine.requests,len(temporal_engine.cache),temporal_engine.requests-len(temporal_engine.cache),tuple(temporal_engine.definitions[k] for k in sorted(temporal_engine.definitions)),tuple(temporal_engine.observations[k] for k in sorted(temporal_engine.observations)),d if temporal_engine.definitions else None,tuple(temporal_engine.sources[k] for k in sorted(temporal_engine.sources)),tuple(temporal_engine.numeric_observations[k] for k in sorted(temporal_engine.numeric_observations)),tuple(temporal_engine.points[k] for k in sorted(temporal_engine.points)),d if temporal_engine.sources or temporal_engine.structural_requests else None,tuple(temporal_engine.zone_definitions[k] for k in sorted(temporal_engine.zone_definitions)),tuple(temporal_engine.zones[k] for k in sorted(temporal_engine.zones)),tuple(temporal_engine.candles[k] for k in sorted(temporal_engine.candles)),tuple(temporal_engine.contacts[k] for k in sorted(temporal_engine.contacts)),tuple(temporal_engine.frozen[k] for k in sorted(temporal_engine.frozen)),d if temporal_engine.interaction_requests else None,tuple(temporal_engine.selection_proofs[k] for k in sorted(temporal_engine.selection_proofs)),d,{})
    from dataclasses import replace
    snap=replace(snap,selection_metrics=dict(metrics))
    result=Evaluation('unavailable' if isinstance(value,Missing) else 'available',graph.root_type,None if isinstance(value,Missing) else value,snap)
    # Release callback cycles after their last invocation; snapshot references are immutable IDs.
    temporal_engine.ev=None;temporal_engine.capacity=None
    ev=None  # Also break the recursive AST closure's own self-reference.
    return result


def evaluate(document,dataset,decision,*,arena,opt_in=False,max_work=v3.MAX_EVALUATION_WORK):
    # Pin the API context, including delegated legacy kernels, without mutating it.
    context=Context(prec=34,rounding=ROUND_HALF_EVEN,Emin=-999999,Emax=999999,
                    traps=[InvalidOperation,DivisionByZero,Overflow])
    with localcontext(context):
        return _evaluate(document,dataset,decision,arena=arena,opt_in=opt_in,max_work=max_work)
