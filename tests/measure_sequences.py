"""Single-sample B capacity diagnostics, bounded windows and reproducible phase telemetry."""
from pathlib import Path
import sys,time,json
from decimal import localcontext,Context,ROUND_HALF_EVEN
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from sequence_fixtures import *
from strategy_factory import library_plan_v5 as plan,library_executor_v5 as executor,expressions_v4 as errors
from strategy_factory.research.integrated_context import IntegratedContext
from strategy_factory.research.sequence_runtime import verify_bundle

def dual_fixture(count):
    ds,at,meta=fixture(count)
    from strategy_factory.research.volume_dataset import VolumeDataset
    import test_volume_indicators as v
    sources=[]
    for key,m in ds.volume_manifests.items():
        sources.append(dict(metadata=dict(m),rows=[dict(time=t.isoformat(),state=state,value=str(value) if value is not None else None) for t,(state,value) in ds.volume_records[key].items()]))
    ticks=v.manifest(name='ticks');ticks.update(coverage_from=ds.first.isoformat(),coverage_until=ds.until.isoformat(),dataset_id='sequence_capacity_ticks')
    sources.append(dict(metadata=ticks,rows=[dict(time=b.opened.isoformat(),state='observed',value='1') for b in ds._bars]))
    return VolumeDataset(ds,dict(version='sf-volume-dataset-1',classification='synthetic_only',sources=sources)),at,meta,ticks

def scenarios(ds,meta,ticks):
    docs=required(ds,meta)
    for kind in ('consecutive_true','count_true','bars_since'):docs[kind]=document(ds.calendar,seq(kind,n=20))
    docs['all_any_shared']=document(ds.calendar,h.op('and',seq('all_true',n=20),seq('any_true',n=20)))
    docs['multiple_windows']=document(ds.calendar,h.op('and',*[h.op('ge',seq('count_true',n=n),h.c(0,'integer')) for n in (5,20,64)]))
    docs['nested_incremental']=document(ds.calendar,seq('count_true',h.op('ge',seq('count_true',n=5),h.c(3,'integer')),40))
    nodes={'h1':c.numeric(h.ref(tf='H1'),tf='H1'),'ema':dict(r.indicator('EMA',dict(period=20),[r.inp('h1')]),timeframe='H1')}
    docs['mtf_sequence']=document(ds.calendar,seq('consecutive_true',h.op('gt',h.ref(),c.series('ema')),5),nodes)
    import test_volume_indicators as v
    nodes={'volume':v.volume_source(meta),'ticks':v.volume_source(ticks),'mean':r.indicator('SMA',dict(period=9),[r.inp('volume')]),'rvol':r.indicator('RVOL',dict(period=7,method='SMA',reference='including',volume_policy='tick_proxy'),[r.inp('ticks')])}
    condition=h.op('and',h.op('gt',c.series('volume','value'),c.series('mean')),h.op('ge',c.series('rvol'),h.c(0)))
    docs['multi_provenance']=document(ds.calendar,seq('count_true',condition,20),nodes)
    docs['nested_overlap_stress']=document(ds.calendar,seq('count_true',seq('all_true',n=20),40))
    return docs

def walk(v):
    if type(v) is dict:
        yield v
        for x in v.values():yield from walk(x)
    elif type(v) is list:
        for x in v:yield from walk(x)

def measure(doc,ds,at):
    total=time.perf_counter();phases={};metrics={};ctx=None;graph=None;admission=[]
    try:
        began=time.perf_counter();env=lib.request(doc,profile='composition_offline');variants=lib.alternatives(env,metrics=admission);phases['validation_seconds']=time.perf_counter()-began
        began=time.perf_counter();graph=plan.demand(variants[0][1]);complexity=plan.enforce(graph,env['profile']);phases['planning_seconds']=time.perf_counter()-began
        manifests=[n.specification['source'] for n in graph.nodes.values() if n.specification['kind']=='volume_source']
        began=time.perf_counter();ctx=IntegratedContext(ds,at,max_work=2_000_000,manifests=manifests,metrics=metrics);phases['context_seconds']=time.perf_counter()-began
        began=time.perf_counter()
        with localcontext(Context(prec=34,rounding=ROUND_HALF_EVEN)):
            result=executor._execute(graph,ds,at,opt_in=True,context=ctx,metrics=metrics)
        phases['evaluation_total_seconds']=time.perf_counter()-began;snap=result.snapshot
        phases.update(boolean_evaluation_inclusive_seconds=metrics.get('boolean_evaluation_seconds',0),aggregation_seconds=metrics.get('sequence_aggregation_seconds',0),
            sequence_proof_inclusive_seconds=metrics.get('sequence_proof_seconds',0)+metrics.get('boolean_proof_seconds',0),source_buffer_proofs_seconds=metrics.get('source_proof_seconds',0)+metrics.get('buffer_proof_seconds',0),
            runtime_canonicalization_inclusive_seconds=metrics.get('sequence_canonicalization_seconds',0),admission_canonicalization_seconds=sum(p.get('canonical_seconds',0) for p in admission))
        elapsed=time.perf_counter()-total;verified=verify_bundle(snap)
        return dict(outcome=result.status,value=str(result.value),reasons=[p.reason for p in snap.temporal_proofs if getattr(p,'reason',None)],total_seconds=elapsed,phases=phases,
            declared_sequence_queries=sum(x.get('kind') in contract.SEQUENCES for x in walk(doc)),declared_temporal_queries=sum(x.get('kind') in contract.OPERATORS for x in walk(doc)),
            requested_queries=snap.temporal_requests,effective_queries=snap.temporal_queries,shared_queries=snap.temporal_shared,unique_boolean_observations=len(snap.boolean_observations),unique_boolean_definitions=len(snap.boolean_definitions),
            unique_proofs=len(snap.temporal_proofs)+len(snap.boolean_observations),canonicalized_bytes=metrics.get('temporal_key_hash_bytes',0),modeled_peak_entries=snap.temporary_peak_entries,modeled_peak_bytes=snap.estimated_temporary_bytes,
            vector_cells=snap.vector_cells,work=snap.work,complexity=complexity,kernel_passes=len(snap.kernel_passes),bundle_verified=verified,metrics=metrics)
    except (errors.EvaluationLimitError,errors.InvalidDocument,ValueError) as exc:
        trace=exc.__traceback__;state={}
        while trace:
            if trace.tb_frame.f_code.co_name=='_execute':state=trace.tb_frame.f_locals;break
            trace=trace.tb_next
        engine=state.get('temporal_engine');blocked=isinstance(exc,errors.EvaluationLimitError) or any(w in str(exc) for w in ('limit','budget','memory'))
        return dict(outcome='blocked_by_capacity' if blocked else 'invalid_document_or_fixture',reason=str(exc),total_seconds=time.perf_counter()-total,phases=phases,metrics=metrics,
            partial_work=ctx.work if ctx else None,modeled_peak_entries=state.get('temporary_peak'),canonicalized_bytes=engine.budget.bytes if engine else None,
            unique_boolean_observations=len(engine.observations) if engine else None,effective_queries=len(engine.cache) if engine else None,planned_vector_cells=state.get('cells'))

def main():
    report=dict(version='sf-o12-6b-cost-1',samples=1,timing_is_local_diagnostic=True,phases_with_inclusive_names_overlap_do_not_sum=True,modeled_memory_is_not_rss=True,
        work_ceiling=2000000,entries_ceiling=100000,bytes_per_entry=512,canonicalization_ceiling=1048576,sizes={})
    for size in (600,2000):
        ds,at,meta,ticks=dual_fixture(size);cases={}
        for name,doc in scenarios(ds,meta,ticks).items():
            cases[name]=measure(doc,ds,at);print(size,name,cases[name]['outcome'],flush=True)
        report['sizes'][str(size)]=cases
    # The A bottleneck is measured only for the two authorized comparative sizes.
    import measure_temporal as a
    report['a_history_consumer_diagnostic']={}
    for size in (600,2000):
        ds,at,meta=a.fixture(size);doc=adopt(a.scenarios(ds,meta)['temporal_vector_consumer']);report['a_history_consumer_diagnostic'][str(size)]=measure(doc,ds,at)
    (ROOT/'docs/SF_O12_6B_COST.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    return int(any(c['outcome']=='invalid_document_or_fixture' for cases in report['sizes'].values() for c in cases.values()))
if __name__=='__main__':raise SystemExit(main())
