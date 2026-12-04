"""Original approved scenarios, explicit fixture bindings, and catalogue cases."""
from copy import deepcopy
from pathlib import Path
from datetime import datetime,timedelta,timezone
import json
import test_volume_indicators as v
import test_oscillator_indicators as o
import test_volatility_indicators as d
import recurrent_fixtures as r
from library_scenarios import dataset as original_dataset
from strategy_factory import indicator_library_v3 as lib
from strategy_factory.research import recurrent_indicators as kernels
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.calendar_series import CalendarDataset
from strategy_factory.research.volume_dataset import VolumeDataset
from strategy_factory.research.trading_calendar import TradingCalendar
ROOT=Path(__file__).resolve().parents[1]
h=v.h;c=v.c


def adopt(doc):
    doc=deepcopy(doc);doc.update(version='sf-expression-11',registry='sf-indicators-7',types='sf-types-4',evaluation='strict_integrated_snapshot');return doc


def originals():
    f1=json.loads((ROOT/'docs/SF_O12_5F_1_COST.json').read_text(encoding='utf8'))
    f2=json.loads((ROOT/'docs/SF_O12_5F_2_COST.json').read_text(encoding='utf8'))
    return {**f1['scenario_documents'],'Ichimoku':f2['scenario_documents']['Ichimoku_joint_plus_extreme_limit'],
        'Recurring':f2['scenario_documents']['Means_dynamic_distances']}


def fixture(count=600):
    if count==600:return original_dataset(600)
    cal=TradingCalendar(h.calendar_doc('integrated_capacity','2026-01-05','2026-04-01',[dict(id='main',segments=[h.segment('09:00','17:00')])]))
    slots=cal.slots('M5',horizon=datetime(2026,4,1,tzinfo=timezone.utc))[:count]
    if len(slots)!=count:raise RuntimeError('fixture does not provide requested observation count')
    rows=[];records=[]
    for j,slot in enumerate(slots):
        close=100+(j*7%19)+(j%3)
        for k in range(5):
            at=(slot.start+timedelta(minutes=k)).isoformat()
            rows.append(dict(time=at,open=close,high=close+4,low=close-3,close=close,tick_volume=1,volume=1,spread=0))
            records.append(dict(time=at,state='observed',value=str((j*11%23+1)*3)))
    end=slots[-1].end.isoformat();meta=v.manifest();meta.update(coverage_from=slots[0].start.isoformat(),coverage_until=end,dataset_id='integrated_capacity')
    source=CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=rows),timezone_label='UTC',availability='synthetic_nominal_close')
    prices=CalendarDataset(source,cal,coverage_from=slots[0].start.isoformat(),coverage_until=end)
    return VolumeDataset(prices,dict(version='sf-volume-dataset-1',classification='synthetic_only',sources=[dict(metadata=meta,rows=records)])),end,meta


def bind(doc,ds,meta):
    doc=adopt(doc);doc['calendar']['identity']=ds.calendar.identity
    def rebind(value):
        if type(value) is dict:
            if value.get('version')=='sf-volume-source-1':
                if any(value[k]!=meta[k] for k in ('id','nature','unit','instrument','provider')):raise ValueError('fixture rebind cannot change source kind/unit/provider')
                return deepcopy(meta)
            return {k:rebind(v) for k,v in value.items()}
        if type(value) is list:return [rebind(v) for v in value]
        return value
    return rebind(doc)


def catalogue(cal,meta):
    result={};price=dict(kind='numeric_source',instrument='PETR4',timeframe='M5',expression=h.ref())
    base=lambda nodes,expr:dict(version='sf-expression-11',registry=kernels.VERSION,types='sf-types-4',evaluation='strict_integrated_snapshot',calendar=dict(version='sf-calendar-1',identity=cal.identity),primary=dict(instrument='PETR4',timeframe='M5'),parameters={},constraints=[],nodes=nodes,expression=expr)
    for name in ('SMA','EMA','WMA','SMMA','HMA','DEMA','TEMA','KAMA','SUM','CUMSUM','VAR','STDDEV','LINEAR_REGRESSION','SLOPE','ZSCORE','QUANTILE','RSI','ATR','ADX','DI_PLUS','DI_MINUS'):
        p=dict(period=7)
        if name=='KAMA':p.update(fast=2,slow=10)
        if name=='CUMSUM':p=dict(origin=v.ORIGIN)
        if name in ('VAR','STDDEV','ZSCORE'):p['ddof']=0
        if name=='QUANTILE':p['q']='0.5'
        ohlc=name in ('ATR','ADX','DI_PLUS','DI_MINUS');nodes=dict(source=c.ohlc() if ohlc else deepcopy(price));nodes['value']=r.indicator(name,p,[r.inp('source','ohlc' if ohlc else 'value')]);result[name]=base(nodes,c.series('value','fitted' if name=='LINEAR_REGRESSION' else 'main'))
    params={'MACD':o.MACD,'STOCHASTIC':o.STOCH,'CCI':dict(period=7),'MOMENTUM':dict(period=7,mode='difference',sign_policy='signed_algebraic'),'ROC':dict(period=7,sign_policy='positive'),'WILLIAMS_R':dict(period=7),'TRIX':dict(period=7,sign_policy='positive'),'AWESOME':dict(fast=5,slow=34),'RVI':dict(period=10),'AROON':dict(period=7),'ADX_GENERIC':o.ADX}
    for name,p in params.items():result[name]=adopt(o.document(name,p,cal,'up' if name=='AROON' else 'main'))
    params={'BOLLINGER':d.BOLL,'BOLLINGER_PERCENT_B':d.BOLL,'BOLLINGER_BANDWIDTH':d.BOLL,'DONCHIAN':dict(period=7,offset=1),'KELTNER':d.KELT,'ENVELOPES':dict(period=7,mean_method='SMA',deviation='2'),'TRUE_RANGE':{},'REGRESSION_CHANNEL':d.REG,'HISTORICAL_VOLATILITY':dict(period=7,return_method='simple',ddof=0)}
    for name,p in params.items():result[name]=adopt(d.document(name,p,cal))
    params={'OBV':dict(origin=v.OBV_ORIGIN,**v.REAL),'VWAP':dict(mode='origin',origin=v.ORIGIN,period=None,**v.REAL),'RVOL':dict(period=20,method='SMA',reference='excluding',**v.REAL),'MFI':dict(period=14,**v.REAL),'ACCUMULATION_DISTRIBUTION':dict(origin=v.ORIGIN,**v.REAL),'CMF':dict(period=20,**v.REAL),'FORCE_INDEX':dict(period=13,method='EMA',**v.REAL),'CHAIKIN_OSCILLATOR':dict(origin=v.ORIGIN,fast=3,slow=10,**v.REAL)}
    for name,p in params.items():result[name]=adopt(v.document(name,p,cal,meta))
    for name,p in [('PARABOLIC_SAR',r.SAR),('SUPERTREND',r.SUPER),('HILO_ACTIVATOR',r.HILO),('ICHIMOKU_RAW',r.ICHI)]:result[name]=adopt(r.document(name,p,cal,'tenkan' if name=='ICHIMOKU_RAW' else 'main'))
    return result


def multisource(cal):
    doc=adopt(v.raw_document(cal));doc['nodes']['ticks']=v.volume_source(v.manifest(name='ticks'))
    doc['nodes']['mean']=r.indicator('SMA',dict(period=9),[r.inp('volume')])
    doc['nodes']['rvol']=r.indicator('RVOL',dict(period=7,method='SMA',reference='including',volume_policy='tick_proxy'),[r.inp('ticks')])
    doc['expression']=h.op('and',h.op('gt',c.series('volume','value'),c.series('mean')),h.op('ge',c.series('rvol'),h.c(0)))
    return doc
