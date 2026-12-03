"""Reproduce small synthetic compile+evaluate cost samples; no native throughput claim."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import statistics
import time
from test_oscillator_indicators import dataset,document,indicator,MACD,ADX,composition,history,api,kernels,compile_graph


def measure():
    ds,at=dataset();scenarios={}
    scenarios['TRIX_only']=document('TRIX',dict(period=3,sign_policy='positive'),ds.calendar)
    shared=document('TRIX',dict(period=3,sign_policy='positive'),ds.calendar)
    shared['nodes'].update(dema=indicator('DEMA',dict(period=3)),tema=indicator('TEMA',dict(period=3)),ema=indicator('EMA',dict(period=3)))
    shared['expression']=history.op('and',*[history.op('gt',composition.series(k),history.c(-1000,'percent' if k=='value' else 'price',None if k=='value' else 'PETR4')) for k in ('value','dema','tema','ema')])
    scenarios['TRIX_DEMA_TEMA_EMA_shared']=shared
    macd=document('MACD',MACD,ds.calendar)
    macd['nodes']['ema']=indicator('EMA',dict(period=3))
    macd['expression']=history.op('and',history.op('gt',composition.series('ema'),history.c(0,'price','PETR4')),history.op('gt',composition.series('value'),history.c(-1000,'distance','PETR4')))
    scenarios['MACD_explicit_EMA_shared']=macd
    adx=document('ADX_GENERIC',ADX,ds.calendar)
    adx['expression']=history.op('and',*[history.op('ge',composition.series('value',b),history.c(0)) for b in ('main','plus_di','minus_di')])
    scenarios['ADX_9_9_all_buffers']=adx
    result=[]
    for name,d in scenarios.items():
        times=[];passes=[]
        for _ in range(3):
            started=time.perf_counter();r=api.evaluate(d,ds,at,opt_in=True);times.append(time.perf_counter()-started)
            assert r.status=='available'
            passes.append({n:sum(c for _,other,c in r.snapshot.kernel_passes if other==n) for _,n,_ in r.snapshot.kernel_passes})
        snap=r.snapshot
        result.append(dict(name=name,user_nodes=len(d['nodes']),expanded_nodes=len(compile_graph(d).nodes),
            unique_evaluated_nodes=len(snap.node_evaluations),kernel_passes=passes,reused_nodes=snap.reused_nodes,
            vector_cells=snap.vector_cells,work=snap.work,temporary_peak_entries=snap.temporary_peak_entries,
            estimated_temporary_bytes=snap.estimated_temporary_bytes,elapsed_seconds_median=statistics.median(times),
            elapsed_seconds_min=min(times),elapsed_seconds_max=max(times)))
    output=dict(version='sf-o12-5c-cost-1',date='2026-12-03',samples=3,closed_M5_observations=80,
                synthetic_only=True,scenarios=result,interpretation='Small Python compile+evaluate samples; estimated memory is not RSS; no native or real-time equivalence.')
    Path('docs/SF_O12_5C_COST.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf8')
    return output


if __name__=='__main__':print(json.dumps(measure(),indent=2))
