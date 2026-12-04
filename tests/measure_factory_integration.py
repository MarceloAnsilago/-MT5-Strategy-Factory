"""F: selective reproductions, generated inventories and isolated scale probes."""
from pathlib import Path
from time import perf_counter
from decimal import Decimal,Context,localcontext
from dataclasses import asdict
from copy import deepcopy
import hashlib,json,sys,tracemalloc
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import psutil
import factory_integration_fixtures as f
from factory_integration_fixtures import e,h,c,d,r
import offline_scale_prototypes as proto
from strategy_factory import indicator_library_v8 as lib,library_plan_v8 as plan,library_executor_v8 as executor
from strategy_factory import selection_types as types,expressions_v3 as expressions
from strategy_factory import selection_graph,expressions_v4
from strategy_factory.research import trading_calendar,volume_dataset
from strategy_factory.research import recurrent_indicators as kernels
from strategy_factory.research.selection_runtime import verify_bundle,replay_bundle
from strategy_factory.research.integrated_context import IntegratedContext
from strategy_factory.history_audit import audit_snapshot

def dump(name,data):
    (ROOT/'docs'/name).write_text(json.dumps(data,indent=2,ensure_ascii=False,default=str)+'\n',encoding='utf8')

def inventory():
    reg=lib.registry();catalogues={name:getattr(lib,name+'_registry')() for name in ('temporal','sequence','structural','interaction','selection')}
    paths=['strategy_factory/indicator_library_v8.py','strategy_factory/library_plan_v8.py','strategy_factory/library_executor_v8.py','strategy_factory/selection_graph.py','strategy_factory/selection_types.py','strategy_factory/research/integrated_context.py','strategy_factory/research/trading_calendar.py','strategy_factory/research/recurrent_indicators.py','strategy_factory/research/selection_runtime.py','strategy_factory/research/interaction_runtime.py','strategy_factory/research/structural_runtime.py','strategy_factory/research/sequence_runtime.py','strategy_factory/research/temporal_runtime.py','strategy_factory/admission_budget.py']
    return dict(version='sf-o12-6f-generated-inventory-1',generated_from='executable registries, catalogues and compiled representative graphs',
        library_version=lib.VERSION,planning_policy=lib.POLICY,expression_version=selection_graph.VERSION,types_version=types.VERSION,
        numeric_types=list(types.KINDS),arithmetic=list(expressions.ARITHMETIC),comparisons=list(expressions.COMPARISONS),
        indicators=reg,catalogues=catalogues,
        capabilities={
            'arithmetic_units':dict(contract=types.VERSION,formulas=list(expressions.ARITHMETIC),types=list(types.KINDS),dependencies='typed operands; compatible semantic dimensions',availability='strict all operands',provenance='retained numerical origins; booleans may combine multiple origins'),
            'conditionals':dict(contract=expressions.VERSION,formula='if_then_else',dependencies='guard and both predeclared branches',availability='strict all three branches, no lazy evaluation',typing='compatible branch types; original instruments and volume origins'),
            'indicators_composed':dict(contract=kernels.VERSION,formula_resolver='indicators.components[*].formula_identity',types_resolver='compiled cases dependencies buffers type',dependency_resolver='compiled cases dependencies and executable expansion',availability_resolver='per-buffer minimum, maximum_domain_minimum, seed and warmup',limits='unchanged admission and runtime profiles'),
            'history_periods':dict(contract=expressions_v4.VERSION,formulas=['price_ref','period_ref','highest','lowest'],types='original financial type; price subtraction yields distance',dependencies='expected closed observations and period coverage',availability='strict calendar coverage',provenance='instrument, timeframe, source prefix'),
            'calendar':dict(contract=trading_calendar.VERSION,formulas=['IANA_TZif_fingerprint','scheduled_segments','exceptions','holidays'],dependencies='explicit revision and pinned timezone',types='UTC aware instants, operational session label, civil local time',availability='calendar coverage required',provenance='calendar identity and revision'),
            'multitimeframe':dict(contract=selection_graph.VERSION,formula='whole expression at selected observation close; independent native contexts',dependencies='closed higher-timeframe buffers',availability='last expected fully closed higher slot',types='explicit contexts in buffers',restrictions='no implicit resampling or native event repetition'),
            'volume':dict(contract=volume_dataset.VERSION,dataset_contract=volume_dataset.DATASET_VERSION,formula_resolver='volume components in registry',types='explicit tick_count or traded_quantity and source identity',dependencies='audited OHLC and explicit compatible sidecar',availability='observed states and source coverage; strict origin/window'),
            **{name:dict(contract=cat['version'],formulas=cat['operators'],limits=cat.get('limits'),types_resolver='compiled case result_type and dependency buffers',dependencies='catalogue and full typed expression graph',availability='strict expected closed observations; causal confirmation/prior-open where applicable',provenance='resolvable definitions, observations, sources and calendar',composition_restrictions='authoritative compile_graph; no discrete recursive source series') for name,cat in catalogues.items()},
            'ichimoku_causal':dict(contract=kernels.VERSION,formula=kernels.FORMULAS['ICHIMOKU_RAW'],dependencies='raw buffers plus at_offset from temporal catalogue',types='price; cloud thickness distance',availability='past calculation only; graphical displacement does not advance knowledge',provenance='source calculation close, graphical anchor and availability; case19')},
        homologation='synthetic offline only; no native/platform equivalence',
        source_sha256_lf={p:hashlib.sha256((ROOT/p).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in paths})

def integrated_results(numbers=range(1,29)):
    output={}
    for number in numbers:
        item=f.case(number);envelope=lib.request(item['document'],profile='composition_offline');graph=lib.compile_graph(envelope);started=perf_counter();res=f.evaluate(item);duration=perf_counter()-started
        assert res.status=='available' and res.value==item['expected'],(number,res.status,res.value,item['expected'])
        began=perf_counter();verification=verify_bundle(res.snapshot);verify_time=perf_counter()-began
        began=perf_counter();assert replay_bundle(res.snapshot,item['dataset']);replay_time=perf_counter()-began
        output[str(number)]=dict(title=item['title'],status='functional_approved',actual=str(res.value),expected=str(item['expected']),oracle=item['oracle'],
            decision=item['decision'],native_M1_rows=len(item['dataset']._bars),document=item['document'],
            result_type=asdict(res.type),dependencies={name:dict(specification=node.specification,dependencies=node.dependencies,
                buffers={b:asdict(meta) for b,meta in node.buffers.items()}) for name,node in graph.nodes.items()},
            availability='strict full window; prior-open level and delayed structure confirmation where applicable',
            profiles=['composition_offline'],work=res.snapshot.work,modeled_entries=res.snapshot.temporary_peak_entries,proof_count=len(res.snapshot.temporal_proofs)+len(res.snapshot.selection_proofs)+len(res.snapshot.buffers)+len(res.snapshot.observations),
            canonical_bytes=res.snapshot.selection_metrics.get('temporal_key_hash_bytes',0),evaluation_seconds=duration,verification_seconds=verify_time,replay_seconds=replay_time,
            verification=verification,snapshot_identity=hashlib.sha256(proto.canonical({k:asdict(res.snapshot)[k] for k in ('expression_identity','decision','temporal_proofs','selection_proofs','confirmed_structures','zones','contacts')})).hexdigest())
    return output

def partial(exception):
    """Read numeric diagnostics only; never resume an over-budget evaluation."""
    trace=exception.__traceback__;capacity={}
    cursor=trace
    while cursor:
        if cursor.tb_frame.f_code.co_name=='capacity':capacity={key:cursor.tb_frame.f_locals.get(key) for key in ('entries','scratch')}
        cursor=cursor.tb_next
    while trace:
        local=trace.tb_frame.f_locals
        if trace.tb_frame.f_code.co_name=='_execute':
            engine=local.get('temporal_engine');ctx=local.get('ctx')
            return dict(planned_vector_cells=local.get('cells',0),retained_vector_nodes=len(local.get('vectors',{})),
                source_proofs=len(ctx.proofs) if ctx else 0,buffer_proofs=len(local.get('proofs',{})),memo_entries=len(local.get('memo',{})),
                completed_kernel_passes=len(local.get('passes',[])),modeled_peak_attempted=local.get('temporary_peak'),
                context_components=dict(source_times=len(ctx.source_times),source_hashes=len(ctx.source_hashes),bar_cache=len(ctx.bar_cache),slot_plans=sum(map(len,ctx.slots_cache.values())),slot_ends=sum(map(len,ctx.end_cache.values())),period_samples=sum(map(len,ctx.samples_cache.values()))) if ctx else {},
                ast_fingerprints=len(local.get('fingerprints',{})),capacity=capacity,
                temporal_proofs=len(engine.proofs) if engine else 0,temporal_canonical_bytes=engine.budget.bytes if engine else 0)
        trace=trace.tb_next
    return {}

def measure(doc,ds,at):
    metrics={};ctx=None;result={};process=psutil.Process();rss_before=process.memory_info().rss
    started=perf_counter();phases=[];env=lib.request(doc,profile='composition_offline');variants=lib.alternatives(env,metrics=phases);result['validation_seconds']=perf_counter()-started
    started=perf_counter();graph=plan.demand(variants[0][1]);complexity=plan.enforce(graph,'composition_offline');result['planning_seconds']=perf_counter()-started
    start_context=perf_counter();execution_start=None
    try:
        manifests={n.specification['source']['id']:n.specification['source'] for n in graph.nodes.values() if n.specification['kind']=='volume_source'}
        ctx=IntegratedContext(ds,at,max_work=2000000,manifests=list(manifests.values()),metrics=metrics)
        result['context_seconds']=perf_counter()-start_context;result['rss_after_context']=process.memory_info().rss
        execution_start=perf_counter()
        with localcontext(Context(prec=34)):evaluation=executor._execute(graph,ds,at,opt_in=True,context=ctx,metrics=metrics)
        result['evaluation_including_proofs_seconds']=perf_counter()-execution_start;s=evaluation.snapshot
        result.update(outcome=evaluation.status,value=str(evaluation.value),reasons=sorted({m.reason for m in s.unavailable}),
            work=s.work,modeled_peak_entries=s.temporary_peak_entries,vector_cells=s.vector_cells,requested_buffers=sum(map(len,graph.requested.values())),
            source_proofs=len(s.observations),buffer_proofs=len(s.buffers),temporal_proofs=len(s.temporal_proofs),selection_proofs=len(s.selection_proofs),
            canonical_bytes=metrics.get('temporal_key_hash_bytes',0),serialized_evidence_bytes=len(json.dumps(asdict(s),default=str).encode()),
            recursive_kernel_passes=s.kernel_passes)
        began=perf_counter();verify_bundle(s);result['verification_seconds']=perf_counter()-began
        # Replay was measured on all28 functional cases; avoid benchmarking it again.
    except executor.EvaluationLimitError as exc:
        result.update(outcome='blocked_by_capacity',reason=str(exc),work=ctx.work if ctx else None,partial=partial(exc))
        result['context_seconds']=result.get('context_seconds',perf_counter()-start_context)
        result['partial_execution_seconds']=perf_counter()-execution_start if execution_start is not None else None
    result.update(metrics=metrics,admission_phases=phases,complexity=complexity,rss_before=rss_before,rss_after=process.memory_info().rss,
        memory_semantics='RSS sampled for this Python process before/after; not case peak, not modeled entries. Timings of nested subphases overlap.')
    return result

def performance_docs(ds,meta):
    import integrated_fixtures as old
    cat=old.catalogue(ds.calendar,meta);docs={}
    for label,name in [('simple','SMA'),('recursive','EMA'),('compound','DEMA'),('volume','OBV')]:docs[label]=e.adopt(cat[name])
    doc=e.ichimoku(ds.calendar);doc['expression']=h.op('gt',h.ref(),h.op('max',e.aligned(),e.aligned('span_b')));docs['ichimoku_multiple_buffers']=doc
    docs['sequence']=e.document(ds.calendar,d.seq('count_true',e.gate(ordinals=[1,3,7]),8))
    docs['structure']=e.document(ds.calendar,h.op('gt',d.nth(arg=c.series('price','value'),lookback=4),h.ref()),{'price':c.numeric()})
    docs['interaction']=e.document(ds.calendar,d.atom(price=e.select(h.ref('high'),ordinal=1),reference='prior_open'))
    docs['selection']=e.document(ds.calendar,e.select(h.op('sub',h.ref('high'),h.ref('low')),ordinal=1))
    docs['multitimeframe']=e.document(ds.calendar,e.select(c.series('value'),ordinal=1),e.indicator('EMA',2,tf='H1'))
    nodes={'volume':dict(kind='volume_source',instrument='PETR4',timeframe='M5',source=meta),**e.indicator('EMA',3)}
    docs['complex']=e.document(ds.calendar,h.op('and',e.gate(ordinals=[8,24]),h.op('gt',e.rvol(),h.c(1)),h.op('gt',h.ref(),c.series('value'))),nodes)
    nodes=deepcopy(cat['BOLLINGER']['nodes'])
    docs['multiple_buffers']=e.document(ds.calendar,h.op('sub',c.series('value','upper'),c.series('value','lower')),nodes)
    return docs

def selective_historical():
    import integrated_fixtures as old,measure_integrated as f3,measure_temporal as a,temporal_fixtures as af
    historical={}
    ds,at,meta=old.fixture(5000)
    for name in ('A','Ichimoku'):
        document=old.bind(old.originals()[name],ds,meta);historical['F3_'+name+'_5000']=f3.measure(document,ds,at,samples=1)
    ds,at,meta=af.fixture(2000);historical['A_canonical_2000']=a.measure(a.scenarios(ds,meta)['temporal_vector_consumer'],ds,at)
    frozen=json.loads((ROOT/'docs/SF_O12_5F_3_COST.json').read_text())
    historical['F3_all_ten_frozen_reference']={name:dict(outcome=item['outcome'],reason=item['samples'][-1].get('reason'),source='docs/SF_O12_5F_3_COST.json; not rerun') for name,item in frozen['sizes']['5000']['scenarios'].items()}
    return historical

def prototype_scale():
    results={};period=20
    for count in (600,2000,5000,10000,50000,100000):
        cases={}
        for name,function in [('sma',proto.sma),('ema',proto.ema),('extremes',proto.extremes),('boolean',proto.boolean_counts)]:
            values=(i%3==0 for i in range(count)) if name=='boolean' else (Decimal(1000+(i*7)%29)/10 for i in range(count))
            tracemalloc.start();began=perf_counter();last=None;available=0
            for value in function(values,period):last=value;available+=value is not None
            seconds=perf_counter()-began;_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            cases[name]=dict(measured=True,observations=count,period=period,seconds=seconds,python_traced_peak_bytes=peak,
                last=str(last),available_outputs=available,retention_bound_entries=2*period+4 if name=='extremes' else period+4 if name in ('sma','boolean') else period+6,
                scope='numeric prototype only; excludes canonical data/calendars/audit/proofs and production admission')
        results[str(count)]=cases
    data=[Decimal(1000+(i*7)%29)/10 for i in range(600)];precision={}
    for name,function in [('SMA',proto.sma),('EMA',proto.ema)]:
        full=kernels.calculate(name,data,dict(period=20),('main',))[0]['main'];candidate=list(function(data,20))
        precision[name]=dict(classification='exact' if candidate==full else 'divergent',mismatches=sum(a!=b for a,b in zip(full,candidate)),tested_observations=600)
    cancellation=[Decimal('1e25'),Decimal('1e-20'),Decimal('-1e25'),Decimal(7)]
    full=kernels.calculate('SMA',cancellation,dict(period=3),('main',))[0]['main'];candidate=list(proto.sma(cancellation,3))
    precision['SMA_cancellation']=dict(classification='divergent',input=list(map(str,cancellation)),approved=list(map(str,full)),prototype=list(map(str,candidate)),criterion='exact equality of Decimal outputs; no tolerance')
    floats=[float(x) for x in data];float_seed=Decimal.from_float(sum(floats[:20])/20);decimal_seed=kernels.calculate('SMA',data,dict(period=20),('main',))[0]['main'][19]
    precision['float_seed']=dict(classification='divergent',float_exact_decimal=str(float_seed),approved=str(decimal_seed),absolute_error=str(abs(float_seed-decimal_seed)),criterion='exact Decimal equality; no tolerance justified for substituting frozen formula')
    return dict(measured=results,precision=precision,no_canonical_integration=True)

def sharing(inventory):
    """Static candidate dependency DAGs, not executions or capacity claims."""
    outputs={}
    for count in (1,10,32,100,1000):
        began=perf_counter();payloads=[]
        for i in range(count):
            common=dict(dataset='synthetic_price_revision1',instrument='PETR4',timeframe='M5',calendar='calendar_revision1_TZif_pinned',formula='ema-numeric-1',version='sf-indicators-7',parameters=dict(period=20),provenance='OHLC_audited_source1',availability='strict_closed',origin='dataset_start',warmup=20)
            payloads.extend([dict(common,dependency='OHLC',formula='price-native-closed-1',parameters={},warmup=1),dict(common,dependency='EMA',parameters=dict(period=5+i%4)),dict(common,dependency='EMA',parameters=dict(period=20)),dict(common,dependency='EMA',parameters=dict(period=30+i%5))])
        bundle=proto.intern(payloads);assert proto.verify_intern(bundle)==payloads
        declared=len(payloads);unique=len(bundle['records']);full_bytes=len(proto.canonical(payloads));shared_bytes=len(proto.canonical(bundle))
        outputs[str(count)]=dict(mode='static_projection' if count==1000 else 'measured_structural_experiment',candidates=count,declared_dependencies=declared,unique_dependencies=unique,potential_reuses=declared-unique,sharing_ratio=1-unique/declared,
            full_serialized_bytes=full_bytes,resolvable_shared_bundle_bytes=shared_bytes,serialized_saving_ratio=1-shared_bytes/full_bytes,identification_intern_verify_seconds=perf_counter()-began,
            hypothetical_vector_cells_unshared=declared*600,hypothetical_vector_cells_shared=unique*600,
            caveat='Structural dependency and serialization experiment only. No batch evaluation, native execution, shared operational state, or evidence of1000-strategy capacity.')
    return outputs

def static_scale():
    return {str(n):dict(mode='static_lower_bound',M5_observations=n,M1_source_rows=5*n,source_times_and_hashes_entries=10*n,
        minimum_source_modeled_bytes=10*n*512,exceeds100000_entry_budget_from_sources_alone=10*n>100000,
        note='Canonical M1 fixture: source arrays alone, excludes calendar plans, vectors, AST/proofs. No execution attempted for10000+; at10000 arrays consume all budget before other allocations.') for n in (600,2000,5000,10000,50000,100000)}

def higher_event_diagnostic():
    from strategy_factory.research.temporal_runtime import TemporalProof
    from strategy_factory.research.interaction_runtime import InteractionProof
    rows=[dict(open=10,high=max(10,x)+1,low=min(10,x)-1,close=x) for x in [9]*24+[11]*24]
    ds,at,_,_=e.fixture(48,rows=rows);times=['2026-01-06T10:00:00Z','2026-01-06T10:05:00Z']
    cross=d.temporal('cross_above',c.series('h1','value'),other=h.c(10,'price','PETR4'),tf='H1');nodes={'h1':c.numeric(h.ref(tf='H1'),tf='H1')}
    crosses=[e.run(cross,ds,time,nodes) for time in times];proofs=[next(p for p in result.snapshot.temporal_proofs if isinstance(p,TemporalProof)) for result in crosses]
    assert all(result.value is True for result in crosses) and (proofs[0].query,proofs[0].anchor)==(proofs[1].query,proofs[1].anchor)
    interaction=d.atom(tf='H1');results=[e.run(interaction,ds,time) for time in times];events=[next(p for p in result.snapshot.temporal_proofs if isinstance(p,InteractionProof)) for result in results]
    assert events[0].data['event_identity']==events[1].data['event_identity']
    return dict(measured=True,fixture='selection_fixture48; 24 closes9 then24 closes11; open10, high=max(open,close)+1, low=min(open,close)-1',decisions=times,
        H1_cross_values=[r.value for r in crosses],cross_query_anchor_equal=True,interaction_event_identity_equal=True,
        cross_document=e.document(ds.calendar,cross,nodes),interaction_document=e.document(ds.calendar,interaction),
        cross_observations=[dict(query=p.query,anchor=p.anchor,decision=p.decision) for p in proofs],interaction_event_identities=[p.data['event_identity'] for p in events],
        interpretation='Frozen A/D queries can repeat a known boolean across lower-timeframe decisions: one native identity, not two events. Future operational consumer deduplicates query+anchor or D event_identity; E time_gate emits only at native close. No operational counter implemented.')

def main():
    inv=inventory();dump('SF_O12_6F_INVENTORY.json',inv);cases=integrated_results();dump('SF_O12_6F_CASES.json',cases);print('28 integrated cases and replays complete',flush=True)
    performance={};constructions={}
    for count in (600,2000):
        began=perf_counter();ds,at,meta,_=e.fixture(count,volume=True);construct=perf_counter()-began
        began=perf_counter();audit_snapshot(h.snapshot_of(ds.source),source_id='F_synthetic_fixture',timezone_label='UTC',origin='synthetic_only');audit=perf_counter()-began
        constructions[str(count)]=dict(dataset_construction_including_audit_seconds=construct,isolated_price_audit_seconds=audit,rows=len(ds._bars),note='Audit overlaps construction; do not add.')
        docs=performance_docs(ds,meta);selected=docs if count==600 else {k:docs[k] for k in ('simple','compound','ichimoku_multiple_buffers','complex')}
        performance[str(count)]={name:measure(doc,ds,at) for name,doc in selected.items()};print(count,{k:v['outcome'] for k,v in performance[str(count)].items()},flush=True)
    historical=selective_historical();print('selective historical blockers reproduced',flush=True)
    prototypes=prototype_scale();share=sharing(inv)
    dump('SF_O12_6F_COST.json',dict(version='sf-o12-6f-cost-1',date='2026-12-04',synthetic_offline_only=True,constructions=constructions,performance=performance,historical=historical,
        prototypes=prototypes,sharing=share,static_scale=static_scale(),higher_event_identity_diagnostic=higher_event_diagnostic(),limits=dict(work=2000000,entries=100000,estimated_bytes_per_entry=512,temporal_records=4096,joint_expansion=4096,temporal_canonical_bytes=1048576,canonical_value_bytes=131072),
        measured_vs_projection='Canonical600/2000 selected cases and historical two5000 + A2000 measured;10000+ canonical not attempted. Numeric prototypes measured independently up to100000;1000 candidates static projection only.',
        production_claim=False,runtime_modified=False,operational_memory_implemented=False))
    print('cost and generated inventories saved',flush=True)

if __name__=='__main__':main()
