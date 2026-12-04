"""Single-sample B capacity diagnostics, bounded windows and reproducible phase telemetry."""
from pathlib import Path
import sys,time,json
from decimal import localcontext,Context,ROUND_HALF_EVEN
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from structural_fixtures import *
from strategy_factory import library_plan_v6 as plan,library_executor_v6 as executor,expressions_v4 as errors
from strategy_factory.research.integrated_context import IntegratedContext
from strategy_factory.research.structural_runtime import verify_bundle

from measure_sequences import dual_fixture

def scenarios(ds,meta,ticks):
    simple=lambda expr:document(ds.calendar,expr)
    docs={'pivot_isolated':simple(pivot(l=2,r=2)),
        'fractals':simple(h.op('and',pivot(fractal=True),pivot('low',fractal=True))),
        'third_structure':simple(nth(order=3,lookback=20)),
        'higher_high_low':simple(h.op('and',trend(lookback=20),trend('low',lookback=20))),
        'lower_high_low':simple(h.op('and',trend('high','lt',lookback=20),trend('low','lt',lookback=20))),
        'line_projection':simple(h.op('gt',h.ref(),line(nth(order=2,lookback=20),nth(lookback=20)))),
        'line_slope':simple(line(nth('low',order=2,lookback=20),nth('low',lookback=20),output='slope')),
        'retracement':simple(level(nth('low',lookback=20),nth(lookback=20),'0.5')),
        'candle_projection':simple(projection(h.ref(),h.ref('range'),2)),
        'structural_projection':simple(projection(nth(lookback=20),h.op('sub',nth(lookback=20),nth('low',lookback=20)),2)),
        'mtf_h1':simple(h.op('gt',h.ref(),nth(arg=h.ref('high',tf='H1'),tf='H1',lookback=8))),
        'mtf_daily':simple(h.op('lt',h.ref(tf='M15'),nth('low',arg=h.ref('low',tf='D1'),tf='D1',lookback=1))),
        'structural_delta':simple(temporal('delta',nth(lookback=20),1)),
        'structural_persistence':simple(seq('consecutive_true',h.op('and',trend(lookback=20),trend('low',lookback=20)),3))}
    x=nth(lookback=20)
    docs['shared_level']=simple(h.op('and',h.op('gt',h.ref(),x),h.op('lt',h.op('sub',h.ref(),deepcopy(x)),h.c(100,'distance','PETR4')),h.op('lt',h.ref(),projection(deepcopy(x),h.ref('range'),2))))
    descriptor=pivot(l=1,r=1)
    docs['confirmation_sequences']=simple(h.op('and',h.op('ge',seq('count_true',descriptor,20),h.c(0,'integer')),h.op('ge',seq('bars_since',deepcopy(descriptor),20),h.c(0,'integer'))))
    nodes={'source':c.numeric(),'dema':r.indicator('DEMA',dict(period=14),[r.inp('source')])}
    docs['composite_pivot']=document(ds.calendar,nth(arg=c.series('dema'),lookback=20),nodes)
    doc=adopt(b.integrated.catalogue(ds.calendar,meta)['OBV']);doc['expression']=nth(arg=doc['expression'],lookback=20);docs['obv_pivot']=doc
    return docs

def walk(v):
    if type(v) is dict:
        yield v
        for x in v.values():yield from walk(x)
    elif type(v) is list:
        for x in v:yield from walk(x)

def proof_counts(snapshot):
    return dict(source=len(snapshot.observations),buffer=len(snapshot.buffers),temporal=len(snapshot.temporal_proofs),boolean_observations=len(snapshot.boolean_observations),structural_observations=len(snapshot.structural_observations),confirmed_structures=len(snapshot.confirmed_structures))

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
            structural_evaluation_inclusive_seconds=metrics.get('structural_evaluation_inclusive_seconds',0),structural_source_seconds=metrics.get('structural_source_seconds',0),structural_proof_inclusive_seconds=metrics.get('structural_proof_seconds',0),runtime_canonicalization_inclusive_seconds=metrics.get('sequence_canonicalization_seconds',0),admission_canonicalization_seconds=sum(p.get('canonical_seconds',0) for p in admission))
        elapsed=time.perf_counter()-total;verified=verify_bundle(snap)
        return dict(outcome=result.status,value=str(result.value),reasons=[p.reason for p in snap.temporal_proofs if getattr(p,'reason',None)],total_seconds=elapsed,phases=phases,
            declared_structural_queries=sum(x.get('kind') in contract.STRUCTURES for x in walk(doc)),declared_sequence_queries=sum(x.get('kind') in contract.SEQUENCES for x in walk(doc)),declared_temporal_queries=sum(x.get('kind') in contract.OPERATORS for x in walk(doc)),
            requested_queries=snap.temporal_requests,effective_queries=snap.temporal_queries,shared_queries=snap.temporal_shared,unique_boolean_observations=len(snap.boolean_observations),unique_boolean_definitions=len(snap.boolean_definitions),
            unique_proofs=sum(proof_counts(snap).values()),proof_counts=proof_counts(snap),confirmed_structures=len(snap.confirmed_structures),structural_observations=len(snap.structural_observations),canonicalized_bytes=metrics.get('temporal_key_hash_bytes',0),modeled_peak_entries=snap.temporary_peak_entries,modeled_peak_bytes=snap.estimated_temporary_bytes,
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
    report=dict(version='sf-o12-6c-cost-1',samples=1,timing_is_local_diagnostic=True,phases_with_inclusive_names_overlap_do_not_sum=True,modeled_memory_is_not_rss=True,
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
    (ROOT/'docs/SF_O12_6C_COST.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    return int(any(c['outcome']=='invalid_document_or_fixture' for cases in report['sizes'].values() for c in cases.values()))
if __name__=='__main__':raise SystemExit(main())
