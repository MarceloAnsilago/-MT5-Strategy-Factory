"""Reproduce bounded synthetic v8 compile/evaluate costs, without native throughput claims."""
import json,sys,statistics,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_volatility_indicators import previous,document,indicator,inp,BOLL,KELT,REG,h,c,api,compile_graph


def scenarios(cal):
    result={'Bollinger_only':document('BOLLINGER',BOLL,cal,'upper')}
    d=document('BOLLINGER',BOLL,cal,'upper');d['nodes']['pb']=indicator('BOLLINGER_PERCENT_B',BOLL,[inp('source')]);d['nodes']['bw']=indicator('BOLLINGER_BANDWIDTH',BOLL,[inp('source')])
    d['expression']=h.op('and',h.op('gt',c.series('value','upper'),h.c(0,'price','PETR4')),h.op('lt',c.series('pb'),h.c(200)),h.op('ge',c.series('bw','width'),h.c(0,'distance','PETR4')))
    result['Bollinger_percentB_bandwidth_shared']=d
    d=document('KELTNER',KELT,cal,'width');d['nodes']['atr']=indicator('ATR',dict(period=10),[inp('ohlc','ohlc')]);d['nodes']['ema']=indicator('EMA',dict(period=20),[inp('source')]);d['expression']=h.op('and',h.op('ge',c.series('value','width'),c.series('atr')),h.op('gt',c.series('ema'),h.c(0,'price','PETR4')))
    result['Keltner_ATR_EMA_shared']=d
    d=document('REGRESSION_CHANNEL',REG,cal,'width');d['nodes']['ols']=indicator('LINEAR_REGRESSION',dict(period=7),[inp('source')]);d['nodes']['slope']=indicator('SLOPE',dict(period=7),[inp('source')]);d['expression']=h.op('and',h.op('ge',c.series('value','width'),h.c(0,'distance','PETR4')),h.op('eq',c.series('ols','slope'),c.series('slope')))
    result['Regression_channel_OLS_SLOPE_shared']=d
    d=document('TRUE_RANGE',{},cal);d['nodes']['adx']=indicator('ADX_GENERIC',previous.ADX,[inp('ohlc','ohlc')]);d['expression']=h.op('and',h.op('ge',c.series('value'),h.c(0,'distance','PETR4')),h.op('ge',c.series('adx'),h.c(0)))
    result['TrueRange_ADX_shared']=d
    return result


def measure():
    ds,at=previous.dataset();results=[]
    for name,d in scenarios(ds.calendar).items():
        elapsed=[];passes=[]
        for _ in range(3):
            start=time.perf_counter();r=api.evaluate(d,ds,at,opt_in=True);elapsed.append(time.perf_counter()-start);assert r.status=='available'
            passes.append({n:sum(count for _,other,count in r.snapshot.kernel_passes if other==n) for _,n,_ in r.snapshot.kernel_passes})
        s=r.snapshot
        results.append(dict(name=name,user_nodes=len(d['nodes']),expanded_nodes=len(compile_graph(d).nodes),unique_evaluated_nodes=len(s.node_evaluations),
            kernel_passes=passes,reused_nodes=s.reused_nodes,vector_cells=s.vector_cells,work=s.work,temporary_peak_entries=s.temporary_peak_entries,
            estimated_temporary_bytes=s.estimated_temporary_bytes,elapsed_seconds_median=statistics.median(elapsed),elapsed_seconds_min=min(elapsed),elapsed_seconds_max=max(elapsed)))
    output=dict(version='sf-o12-5d-cost-1',date='2026-12-03',samples=3,closed_M5_observations=80,synthetic_only=True,scenarios=results,
        interpretation='Small Python compile+evaluate samples, not native performance or SLA. Memory is modeled entries at 512 bytes, not RSS. Forwarding nodes consume cells and work.')
    Path('docs/SF_O12_5D_COST.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf8');return output


if __name__=='__main__':print(json.dumps(measure(),indent=2))
