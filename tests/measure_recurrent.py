"""Small reproducible F.2 measurements; no native execution or profile expansion."""
from copy import deepcopy
from pathlib import Path
from decimal import localcontext
import json,sys,statistics,time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from recurrent_fixtures import *
from library_scenarios import dataset as large_dataset
from measure_library import elapsed,context,metric,DECIMAL
from strategy_factory import library_executor_v2 as executor,recurrent_graph,expressions_v4 as errors,expressions_v2 as hashes
from strategy_factory.library_plan_v2 import describe


def scenarios(cal):
    out={}
    def add(key,doc):out[key]=doc
    add('SAR_main',document('PARABOLIC_SAR',SAR,cal))
    doc=document('PARABOLIC_SAR',SAR,cal)
    doc['expression']=h.op('and',h.op('gt',c.series('value'),h.c(0,'price','PETR4')),h.op('gt',c.series('value','ep'),h.c(0,'price','PETR4')),h.op('gt',c.series('value','af'),h.c(0)),h.op('eq',c.series('value','up'),c.series('value','up')))
    add('SAR_joint',doc)
    add('Supertrend_main',document('SUPERTREND',SUPER,cal))
    add('Supertrend_basic_only',document('SUPERTREND',SUPER,cal,'basic_upper'))
    doc=document('SUPERTREND',SUPER,cal)
    doc['expression']=h.op('and',*[h.op('gt',c.series('value',b),h.c(-10000,'price','PETR4')) for b in ('main','upper','lower','basic_upper','basic_lower')],h.op('eq',c.series('value','up'),c.series('value','up')))
    add('Supertrend_joint',doc)
    doc=document('SUPERTREND',SUPER,cal);doc['nodes']['atr']=indicator('ATR',dict(period=14),[inp('source','ohlc')])
    median=h.op('add',h.ref('low'),h.op('div',h.op('sub',h.ref('high'),h.ref('low')),h.c(2)))
    doc['nodes']['median']=c.numeric(median);doc['expression']=h.op('and',h.op('gt',c.series('value'),c.series('median','value')),h.op('ge',c.series('atr'),h.c(0,'distance','PETR4')))
    add('Supertrend_ATR_median_shared',doc)
    add('HiLo_main',document('HILO_ACTIVATOR',HILO,cal))
    doc=document('HILO_ACTIVATOR',HILO,cal)
    for name in ('high','low'):doc['nodes'][name+'_sma']=indicator('SMA',dict(period=3),[inp(name)])
    doc['expression']=h.op('and',h.op('gt',c.series('value'),h.c(0,'price','PETR4')),h.op('eq',c.series('value','high_mean'),c.series('high_sma')),h.op('eq',c.series('value','low_mean'),c.series('low_sma')),h.op('eq',c.series('value','up'),c.series('value','up')))
    add('HiLo_means_joint_shared',doc)
    add('Ichimoku_tenkan',document('ICHIMOKU_RAW',ICHI,cal,'tenkan'))
    doc=document('ICHIMOKU_RAW',ICHI,cal,'tenkan');doc['expression']=h.op('and',h.op('gt',c.series('value','tenkan'),c.series('value','kijun')),h.op('gt',c.series('value','span_a'),c.series('value','span_b')),h.op('gt',c.series('value','chikou_close'),h.c(0,'price','PETR4')))
    add('Ichimoku_joint',doc)
    doc=document('ICHIMOKU_RAW',ICHI,cal,'tenkan')
    for key,kind,source in [('high9','highest','high'),('low9','lowest','low')]:doc['nodes'][key]=c.numeric(h.query(kind,c.series(source,'value'),9))
    doc['expression']=h.op('and',h.op('le',c.series('value','tenkan'),c.series('high9','value')),h.op('ge',c.series('value','tenkan'),c.series('low9','value')))
    add('Ichimoku_extrema_shared',doc)
    doc=deepcopy(out['Ichimoku_joint']);doc['nodes']['high9']=c.numeric(h.query('highest',c.series('high','value'),9));doc['expression']['args'].append(h.op('gt',c.series('high9','value'),h.c(0,'price','PETR4')))
    add('Ichimoku_joint_plus_extreme_limit',doc)
    doc=document('PARABOLIC_SAR',SAR,cal);doc['nodes']['super']=indicator('SUPERTREND',SUPER,[inp('source','ohlc')]);doc['nodes']['ema_sar']=indicator('EMA',dict(period=9),[inp('value','main')]);doc['nodes']['sma_super']=indicator('SMA',dict(period=9),[inp('super','main')]);doc['expression']=h.op('and',h.op('gt',c.series('value'),c.series('ema_sar')),h.op('gt',c.series('super'),c.series('sma_super')),h.op('ge',h.op('abs',h.op('sub',h.ref(),c.series('super'))),h.c(0,'distance','PETR4')))
    add('Means_dynamic_distances',doc)
    return out


def accounting(doc):
    # Read-only expansion telemetry. Never admits/executes an oversized plan.
    definitions,_=recurrent_graph.expand(recurrent_graph.normalize(doc));refs=set()
    from strategy_factory.composition_graph import children
    def scan(expr):
        if expr['kind'] in ('series_ref','price_ref','indicator_ref','period_ref','highest','lowest'):refs.add(hashes._hash(expr))
        for child in children(expr):scan(child)
    for spec in definitions.values():
        if spec['kind'] in ('numeric_source','derived_source'):scan(spec['expression'])
    scan(doc['expression'])
    return dict(declared_nodes=len(doc['nodes']),expanded_nodes=len(definitions),joint_AST_references=len(refs),reference_limit=16)


def measure(doc,ds,at,samples=3):
    compile_times=[];context_times=[];evaluation_times=[]
    admission=None
    try:
        admitted=recurrent_graph.compile_graph(doc)
        admission=dict(declared_nodes=len(doc['nodes']),expanded_nodes=len(admitted.nodes),
            expanded_edges=sum(len(n.dependencies) for n in admitted.nodes.values()),
            declared_kernel_nodes=sum(n.specification['kind']=='indicator' for n in admitted.nodes.values()))
        e=lib.request(doc)
        for _ in range(samples):
            graph,t=elapsed(lambda:lib.compile_graph(e));compile_times.append(t)
            ctx,t=elapsed(lambda:context(graph,ds,at));context_times.append(t)
            with localcontext(DECIMAL):r,t=elapsed(lambda:executor._execute(graph,ds,at,opt_in=True,context=ctx))
            evaluation_times.append(t)
        snap=r.snapshot
        return dict(outcome='functional_available' if r.status=='available' else 'functional_unavailable',admission=admission,
            plan=describe(e,600),**metric(r),proofs=dict(observations=len(snap.observations),buffers=len(snap.buffers)),
            recurrences=sum(n in ('PARABOLIC_SAR','SF_SUPERTREND_STATE','SF_HILO_STATE') for _,n,_ in snap.kernel_passes),
            compile_seconds_median=statistics.median(compile_times),context_seconds_median=statistics.median(context_times),
            evaluation_seconds_median=statistics.median(evaluation_times),samples=samples)
    except (errors.InvalidDocument,errors.EvaluationLimitError) as exc:
        return dict(outcome='blocked_by_limit',exception=type(exc).__name__,reason=str(exc),admission=admission,expansion_diagnostic=accounting(doc),
            samples_completed=len(evaluation_times),measured_compile_seconds=compile_times,measured_context_seconds=context_times)


def main():
    (ds,at,_),build=elapsed(large_dataset);docs=scenarios(ds.calendar)
    result={name:measure(doc,ds,at) for name,doc in docs.items()}
    output=dict(version='sf-o12-5f-2-cost-1',date='2026-12-04',synthetic_only=True,closed_M5_observations=600,M1_rows=3000,
        dataset_construction_including_audit_seconds=build,samples=3,scenarios=result,scenario_documents=docs,
        note='Compile, causal context and internal compiled evaluation measured separately. Public envelope identity hashing excluded. Work includes execution/context charges. 512 bytes per modeled entry, not RSS. Kernel pass count is reported passes, not each loop. No production/native claim.')
    (ROOT/'docs/SF_O12_5F_2_COST.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf8')
    print(json.dumps({name:{key:r.get(key) for key in ('outcome','effective_kernel_passes','cells','work','recurrences','reason')} for name,r in result.items()},indent=2))
    return output

if __name__=='__main__':main()
