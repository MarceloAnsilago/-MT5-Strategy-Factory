"""Small synthetic comparisons. Separates audit, context, compile and execution."""
from copy import deepcopy
from decimal import Context,localcontext,ROUND_HALF_EVEN,InvalidOperation,DivisionByZero,Overflow
from pathlib import Path
from unittest.mock import patch
import json,sys,time,statistics
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from library_scenarios import dataset,scenarios
from test_indicator_library import upgrade
import test_volume_indicators as v
import test_oscillator_indicators as osc
import test_volatility_indicators as vol
from strategy_factory import indicator_library as lib,expressions_v9 as old,library_executor as new,volume_graph,statistical_graph
from strategy_factory.library_plan import describe
from strategy_factory.research import oscillator_indicators as c,volatility_indicators as d,volume_indicators as e
from strategy_factory.research.volume_dataset import VolumeContext
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.calendar_series import CalendarDataset
from strategy_factory.research.volume_dataset import VolumeDataset
from strategy_factory.history_audit import audit_snapshot

DECIMAL=Context(prec=34,rounding=ROUND_HALF_EVEN,Emin=-999999,Emax=999999,traps=[InvalidOperation,DivisionByZero,Overflow])


def elapsed(call):
    start=time.perf_counter();value=call();return value,time.perf_counter()-start


def expansion_diagnostic(doc):
    # This is read-only accounting, never an admitted/executable enlarged graph.
    normalized=volume_graph.normalize(doc);defs,recipes=statistical_graph.expand(normalized)
    for module in (c,d,e):defs,recipes=module.expand(defs,recipes)
    edges=set();indicators=0
    from strategy_factory.library_plan import references
    for name,s in defs.items():
        if s['kind']=='indicator':
            indicators+=1
            edges.update((name,i['node'],i['buffer']) for i in s['inputs'])
        elif s['kind']=='buffer_alias':edges.update((name,i['node'],i['buffer']) for i in s['outputs'].values())
        elif s['kind'] in ('numeric_source','derived_source'):edges.update((name,n,b) for n,b in references(s['expression']))
    return dict(declared_nodes=len(doc['nodes']),expanded_nodes=len(defs),edges=len(edges),declared_kernel_nodes=indicators,
                note='Expansion accounting only; no enlarged profile or execution.')


def context(graph,ds,at):
    manifests={s['source']['id']:s['source'] for n in graph.nodes.values() if (s:=n.specification)['kind']=='volume_source'}
    return VolumeContext(ds,at,max_work=2_000_000,manifests=list(manifests.values()))


def metric(r):
    s=r.snapshot
    return dict(status=r.status,value=str(r.value),executed_nodes=len(s.node_evaluations),
        effective_kernel_passes=sum(p for _,_,p in s.kernel_passes),
        passes_by_name={name:sum(p for _,n,p in s.kernel_passes if n==name) for _,name,_ in s.kernel_passes},
        requested_output_calls=len(s.kernel_calls),cells=s.vector_cells,work=s.work,
        modeled_peak_entries=s.temporary_peak_entries,modeled_peak_bytes=s.estimated_temporary_bytes,
        reused_nodes=s.reused_nodes)


def compare(doc,ds,at,samples=3):
    envelope=lib.request(doc);diagnostic=expansion_diagnostic(doc);results={}
    for label,compile in [('previous',lambda:volume_graph.compile_graph(doc)),('demand',lambda:lib.compile_graph(envelope))]:
        compiles=[];contexts=[];evaluations=[]
        try:
            for _ in range(samples):
                graph,t=elapsed(compile);compiles.append(t)
                ctx,t=elapsed(lambda:context(graph,ds,at));contexts.append(t)
                with localcontext(DECIMAL):
                    if label=='previous':
                        # Isolate frozen executor timing without editing any old module.
                        with patch.object(old,'compile_graph',return_value=graph),patch.object(old,'VolumeContext',return_value=ctx):
                            r,t=elapsed(lambda:old._evaluate(doc,ds,at,opt_in=True))
                    else:r,t=elapsed(lambda:new._execute(graph,ds,at,opt_in=True,context=ctx))
                evaluations.append(t)
            results[label]=dict(outcome='functional_available' if r.status=='available' else 'functional_unavailable',**metric(r),
                compile_seconds_median=statistics.median(compiles),context_seconds_median=statistics.median(contexts),
                evaluation_seconds_median=statistics.median(evaluations),samples=samples)
            if label=='previous':previous=r
            elif previous.status=='available' and r.status=='available':
                assert (previous.type,previous.value)==(r.type,r.value)
        except (old.InvalidDocument,old.EvaluationLimitError) as exc:
            results[label]=dict(outcome='blocked_by_limit',exception=type(exc).__name__,reason=str(exc),samples_completed=len(evaluations))
    if results['demand']['outcome']!='blocked_by_limit':results['plan']=describe(envelope,600)
    return dict(expansion=diagnostic,**results)


def main():
    (ds,at,meta),build=elapsed(dataset)
    raw=v.h.snapshot_of(ds.source)
    _,audit=elapsed(lambda:audit_snapshot(raw,source_id='library_fixture',timezone_label='UTC',origin='synthetic_only'))
    source,load=elapsed(lambda:CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close'))
    prices,calendar=elapsed(lambda:CalendarDataset(source,ds.calendar,coverage_from=ds.first.isoformat(),coverage_until=ds.until.isoformat()))
    package=dict(version='sf-volume-dataset-1',classification='synthetic_only',sources=[dict(metadata=dict(ds.volume_manifests[key]),rows=[dict(time=t.isoformat(),state=state,value=str(value) if value is not None else None) for t,(state,value) in rows.items()]) for key,rows in ds.volume_records.items()])
    _,sidecar=elapsed(lambda:VolumeDataset(prices,package))
    cases=scenarios(ds.calendar,meta)
    results={k:compare(doc,ds,at) for k,doc in cases.items()}
    micro={}
    for name,doc in [('MACD_main',upgrade(osc.document('MACD',osc.MACD,ds.calendar))),
                     ('STOCHASTIC_K',upgrade(osc.document('STOCHASTIC',osc.STOCH,ds.calendar))),
                     ('ADX_DI',upgrade(osc.document('ADX_GENERIC',osc.ADX,ds.calendar,'plus_di'))),
                     ('BOLLINGER_middle',upgrade(vol.document('BOLLINGER',vol.BOLL,ds.calendar))),
                     ('KELTNER_middle',upgrade(vol.document('KELTNER',vol.KELT,ds.calendar))),
                     ('REGRESSION_r2',upgrade(vol.document('REGRESSION_CHANNEL',vol.REG,ds.calendar,'r2'))),
                     ('FORCE_raw',v.document('FORCE_INDEX',dict(period=13,method='EMA',**v.REAL),ds.calendar,meta,buffer='raw'))]:
        micro[name]=compare(doc,ds,at)
    output=dict(version='sf-o12-5f-1-cost-1',date='2026-12-04',synthetic_only=True,closed_M5_observations=600,
        M1_rows=3000,samples=3,construction_seconds=build,audit_only_seconds=audit,
        causal_source_construction_including_audit_seconds=load,calendar_dataset_construction_seconds=calendar,volume_sidecar_construction_including_audit_seconds=sidecar,
        note='Construction phases overlap and must not be added. Compile/context/evaluation are separate. Execution measures internal compiled executor; public envelope identity hashing excluded. Kernel counters are reported passes, not all internal loops. Not RSS/native throughput/production capacity.',
        scenarios=results,buffer_comparisons=micro,scenario_documents=cases)
    (ROOT/'docs/SF_O12_5F_1_COST.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:{label:r[label].get('outcome') for label in ('previous','demand')} for k,r in results.items()},indent=2))
    return output

if __name__=='__main__':main()
