"""Reproduce bounded synthetic volume compile+evaluate costs, never native throughput."""
import json,sys,statistics,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_volume_indicators import datasets,document,indicator,inp,REAL,ORIGIN,OBV_ORIGIN,h,c,quantity,api,compile_graph


def scenarios(cal):
    result={'OBV_only':document('OBV',dict(origin=OBV_ORIGIN,**REAL),cal)}
    d=document('OBV',dict(origin=OBV_ORIGIN,**REAL),cal)
    for name,period in [('ema9',9),('ema50',50),('sma20',20)]:d['nodes'][name]=indicator('SMA' if name=='sma20' else 'EMA',dict(period=period),[inp('value','main')])
    d['expression']=h.op('and',h.op('gt',c.series('value'),c.series('ema50')),h.op('gt',c.series('ema9'),c.series('sma20')))
    result['OBV_three_means']=d
    d=document('ACCUMULATION_DISTRIBUTION',dict(origin=ORIGIN,**REAL),cal);inputs=[inp('source','ohlc'),inp('volume')]
    d['nodes']['cmf']=indicator('CMF',dict(period=20,**REAL),inputs);d['nodes']['chaikin']=indicator('CHAIKIN_OSCILLATOR',dict(origin=ORIGIN,fast=3,slow=10,**REAL),inputs)
    d['expression']=h.op('and',h.op('gt',c.series('value'),quantity(-10000,'signed_volume_sum')),h.op('ge',c.series('cmf'),h.c(-1)),h.op('gt',c.series('chaikin'),quantity(-10000,'signed_volume_sum')))
    result['AD_CMF_Chaikin_shared']=d
    d=document('VWAP',dict(mode='origin',origin=ORIGIN,period=None,**REAL),cal)
    d['nodes']['product']=c.numeric(h.op('mul',c.series('source','value'),c.series('volume','value')))
    d['nodes']['volume_sum']=indicator('CUMSUM',dict(origin=ORIGIN),[inp('volume')]);d['nodes']['product_sum']=indicator('CUMSUM',dict(origin=ORIGIN),[inp('product')])
    d['expression']=h.op('and',h.op('gt',c.series('value'),h.c(0,'price','PETR4')),h.op('gt',c.series('volume_sum'),quantity(0,'volume_sum')),h.op('gt',c.series('product_sum'),quantity(0,'price_volume_sum')))
    result['VWAP_explicit_product_accumulators_shared']=d
    d=document('RVOL',dict(period=20,method='SMA',reference='including',**REAL),cal)
    d['nodes']['mean']=indicator('SMA',dict(period=20),[inp('volume')]);d['expression']=h.op('and',h.op('ge',c.series('value'),h.c(0)),h.op('ge',c.series('mean'),quantity(0,'volume')))
    result['RVOL_explicit_mean_shared']=d
    return result


def measure():
    ds,at,_=datasets();results=[]
    for name,d in scenarios(ds.calendar).items():
        elapsed=[];passes=[]
        for _ in range(3):
            start=time.perf_counter();r=api.evaluate(d,ds,at,opt_in=True);elapsed.append(time.perf_counter()-start);assert r.status=='available'
            passes.append({n:sum(count for _,other,count in r.snapshot.kernel_passes if other==n) for _,n,_ in r.snapshot.kernel_passes})
        s=r.snapshot;results.append(dict(name=name,user_nodes=len(d['nodes']),expanded_nodes=len(compile_graph(d).nodes),unique_evaluated_nodes=len(s.node_evaluations),
            kernel_passes=passes,reused_nodes=s.reused_nodes,vector_cells=s.vector_cells,work=s.work,temporary_peak_entries=s.temporary_peak_entries,
            estimated_temporary_bytes=s.estimated_temporary_bytes,elapsed_seconds_median=statistics.median(elapsed),elapsed_seconds_min=min(elapsed),elapsed_seconds_max=max(elapsed)))
    output=dict(version='sf-o12-5e-cost-1',date='2026-12-03',samples=3,closed_M5_observations=80,volume_M1_rows_per_source=400,synthetic_only=True,scenarios=results,
        interpretation='Python compile+evaluate small synthetic samples. Dataset construction and fixture audit excluded. Modeled memory at 512 bytes/entry, not RSS; no native or real-time claim.')
    Path('docs/SF_O12_5E_COST.json').write_bytes((json.dumps(output,indent=2)+'\n').encode('utf8'));return output


if __name__=='__main__':print(json.dumps(measure(),indent=2))
