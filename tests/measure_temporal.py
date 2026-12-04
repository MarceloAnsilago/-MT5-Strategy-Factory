"""Reproducible temporal costs; one sample per case, no capacity increase."""
from pathlib import Path
import sys,time,json
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from temporal_fixtures import *
from strategy_factory import library_plan_v4 as plan,library_executor_v4 as executor
from strategy_factory.research.integrated_context import IntegratedContext
from strategy_factory import expressions_v4 as errors

def scenarios(ds,meta):
    docs={}
    simple=lambda expr:document(ds.calendar,expr)
    delta=temporal('delta');docs['equivalent_queries']=simple(h.op('eq',delta,deepcopy(delta)))
    docs['simple_cross']=simple(temporal('cross_above',other=h.ref('open')))
    docs['delta_roc_shared']=simple(h.op('and',h.op('gt',temporal('delta'),h.c(0,'distance','PETR4')),h.op('gt',temporal('roc_temporal'),h.c(0,'percent'))))
    for n in (3,20,64):
        docs['rising_falling_'+str(n)]=simple(h.op('or',temporal('rising',n=n),temporal('falling',n=n)))
    docs['nested']=simple(temporal('rising',temporal('delta',n=10),20))
    nodes={'source':c.numeric(),'ema':r.indicator('EMA',dict(period=20),[r.inp('source')]),'dema':r.indicator('DEMA',dict(period=10),[r.inp('source')])}
    docs['compound_cross']=document(ds.calendar,temporal('cross_above',c.series('ema'),other=c.series('dema')),nodes)
    nodes={'h1':c.numeric(h.ref(tf='H1'),tf='H1'),'ema':dict(r.indicator('EMA',dict(period=20),[r.inp('h1')]),timeframe='H1')}
    docs['mtf_cross']=document(ds.calendar,temporal('cross_above',h.ref(),other=c.series('ema')),nodes)
    for name in ('OBV','ADX','PARABOLIC_SAR','SUPERTREND'):
        doc=adopt(catalogue(ds.calendar,meta)[name]);doc['expression']=temporal('delta',doc['expression'],3);docs[name]=doc
    # Deliberately measure history-wide use separately; output feeds a registered SMA.
    nodes={'source':c.numeric(),'delta':c.numeric(temporal('delta',c.series('source','value'))),'sma':r.indicator('SMA',dict(period=3),[r.inp('delta')])}
    docs['temporal_vector_consumer']=document(ds.calendar,c.series('sma'),nodes)
    baseline=deepcopy(nodes);baseline['delta']=c.numeric(c.series('source','value'));docs['vector_consumer_baseline']=document(ds.calendar,c.series('sma'),baseline)
    return docs

def measure(doc,ds,at):
    started=time.perf_counter();metrics={};ctx=None;graph=None;complexity=None
    try:
        env=lib.request(doc,profile='composition_offline');admission=[];variants=lib.alternatives(env,metrics=admission);graph=plan.demand(variants[0][1]);complexity=plan.enforce(graph,env['profile'])
        manifests=[node.specification['source'] for node in graph.nodes.values() if node.specification['kind']=='volume_source']
        ctx=IntegratedContext(ds,at,max_work=2_000_000,manifests=manifests,metrics=metrics)
        from decimal import localcontext,Context,ROUND_HALF_EVEN
        with localcontext(Context(prec=34,rounding=ROUND_HALF_EVEN)):
            result=executor._execute(graph,ds,at,opt_in=True,context=ctx,metrics=metrics)
        snap=result.snapshot
        return dict(outcome=result.status,value=str(result.value),seconds=time.perf_counter()-started,declared_queries=sum(x.get('kind') in lib.temporal_registry()['operators'] for x in walk(doc)),
            requested_queries=snap.temporal_requests,effective_queries=snap.temporal_queries,shared_queries=snap.temporal_shared,complexity=complexity,
            requested_buffers=sum(map(len,graph.requested.values())),kernel_passes=len(snap.kernel_passes),vector_cells=snap.vector_cells,work=snap.work,
            modeled_peak_entries=snap.temporary_peak_entries,modeled_peak_bytes=snap.estimated_temporary_bytes,temporal_proofs=len(snap.temporal_proofs),metrics=metrics)
    except (errors.InvalidDocument,errors.EvaluationLimitError,ValueError) as exc:
        blocked=isinstance(exc,errors.EvaluationLimitError) or any(x in str(exc) for x in ('budget','limit','memory'))
        state={};trace=exc.__traceback__
        while trace:
            if trace.tb_frame.f_code.co_name=='_execute':
                state=trace.tb_frame.f_locals
                break
            trace=trace.tb_next
        return dict(outcome='blocked_by_capacity' if blocked else 'invalid_document_or_fixture',reason=str(exc),seconds=time.perf_counter()-started,partial_work=ctx.work if ctx else None,metrics=metrics,
            declared_queries=sum(x.get('kind') in lib.temporal_registry()['operators'] for x in walk(doc)),requested_queries=metrics.get('temporal_requests',0),effective_queries=metrics.get('temporal_effective_queries',0),
            shared_queries=max(0,metrics.get('temporal_requests',0)-metrics.get('temporal_effective_queries',0)-1),pending_queries=1,complexity=complexity,requested_buffers=sum(map(len,graph.requested.values())) if graph else None,
            completed_kernel_passes=len(state.get('passes',[])),planned_vector_cells=state.get('cells'),modeled_peak_entries=state.get('temporary_peak'),temporal_proofs=metrics.get('temporal_effective_queries',0))

def walk(value):
    if type(value) is dict:
        yield value
        for v in value.values():yield from walk(v)
    elif type(value) is list:
        for v in value:yield from walk(v)

def main():
    report=dict(version='sf-o12-6a-cost-1',samples_per_scenario=1,timing_is_diagnostic=True,memory_is_model_not_rss=True,work_ceiling=2000000,entries_ceiling=100000,bytes_per_entry=512,sizes={})
    for size in (600,2000):
        ds,at,meta=fixture(size);cases={}
        for name,doc in scenarios(ds,meta).items():
            cases[name]=measure(doc,ds,at);print(size,name,cases[name]['outcome'],flush=True)
        report['sizes'][str(size)]=cases
    (ROOT/'docs/SF_O12_6A_COST.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    return int(any(c['outcome']=='invalid_document_or_fixture' for cases in report['sizes'].values() for c in cases.values()))
if __name__=='__main__':raise SystemExit(main())
