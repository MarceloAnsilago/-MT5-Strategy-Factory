"""Reproducible capacity fixtures, not approved trading strategies."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from decimal import Decimal
import test_volume_indicators as v
from strategy_factory import indicator_library as lib
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.calendar_series import CalendarDataset
from strategy_factory.research.trading_calendar import TradingCalendar
from strategy_factory.research.volume_dataset import VolumeDataset

h=v.h;c=v.c


def dataset(count=600, fault=None, scale=1):
    cal=TradingCalendar(h.calendar_doc('library_capacity','2026-01-05','2026-02-01',[dict(id='main',segments=[h.segment('09:00','17:00')])]))
    slots=cal.slots('M5',horizon=datetime(2026,1,25,17,tzinfo=timezone.utc))[:count]
    rows=[];volumes=[]
    for j,slot in enumerate(slots):
        close=Decimal(100+(j*7%19)+(j%3))*scale
        for k in range(5):
            at=slot.start+timedelta(minutes=k)
            rows.append(dict(time=at.isoformat(),open=float(close),high=float(close+4*scale),low=float(close-3*scale),close=float(close),tick_volume=1,volume=1,spread=0))
            volumes.append(dict(time=at.isoformat(),state='missing' if fault==j*5+k else 'observed',value=None if fault==j*5+k else str((j*11%23+1)*3)))
    end=slots[-1].end.isoformat()
    source=CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=rows),timezone_label='UTC',availability='synthetic_nominal_close')
    prices=CalendarDataset(source,cal,coverage_from=slots[0].start.isoformat(),coverage_until=end)
    meta=v.manifest();meta.update(coverage_from=slots[0].start.isoformat(),coverage_until=end,dataset_id='library-capacity-600')
    package=dict(version='sf-volume-dataset-1',classification='synthetic_only',sources=[dict(metadata=meta,rows=volumes)])
    return VolumeDataset(prices,package),end,meta


def document(nodes,expr,cal):
    return dict(version='sf-expression-9',registry='sf-indicators-6',types='sf-types-3',evaluation='strict_volume_snapshot',
        calendar=dict(version='sf-calendar-1',identity=cal.identity),primary=dict(instrument='PETR4',timeframe='M5'),parameters={},constraints=[],nodes=nodes,expression=expr)


def scenarios(cal,meta):
    out={};origin='2026-01-05T09:00:00+00:00';obv_origin='2026-01-05T09:05:00+00:00'
    def ind(n,p,inputs=None):return v.indicator(n,p,inputs or [v.inp('price')])
    def base():return dict(price=c.numeric(),ohlc=c.ohlc())
    def emit(label,nodes,conditions):
        # Sources absent from a scenario are removed only if never declared by its specification.
        out[label]=document(nodes,h.op('and',*conditions) if len(conditions)>1 else conditions[0],cal)
    def positive(n,b='main',kind='scalar'):return h.op('ge',c.series(n,b),h.c(0,kind,'PETR4' if kind!='scalar' else None))
    boll=dict(period=20,multiplier='2',mean_method='SMA',dispersion='population')
    kelt=dict(mean_period=20,atr_period=14,multiplier='1.5',mean_method='EMA')
    n=base()
    for p in (9,21,200):n['ema'+str(p)]=ind('EMA',dict(period=p))
    n['adx']=ind('ADX',dict(period=14),[v.inp('ohlc','ohlc')]);n['rsi']=ind('RSI',dict(period=14))
    emit('A',n,[positive('ema'+str(p),kind='price') for p in (9,21,200)]+[positive('adx'),positive('rsi')])
    n=base()
    for p in (20,50):n['ema'+str(p)]=ind('EMA',dict(period=p))
    n.update(atr=ind('ATR',dict(period=14),[v.inp('ohlc','ohlc')]),boll=ind('BOLLINGER',boll),
        kelt=ind('KELTNER',kelt,[v.inp('price'),v.inp('ohlc','ohlc')]),rsi=ind('RSI',dict(period=14)))
    emit('B',n,[positive('ema20',kind='price'),positive('ema50',kind='price'),positive('atr',kind='distance'),positive('boll','width','distance'),positive('kelt','width','distance'),positive('rsi')])
    n=base();n['volume']=v.volume_source(meta)
    for p in (20,50):n['ema'+str(p)]=ind('EMA',dict(period=p))
    n.update(adx=ind('ADX',dict(period=14),[v.inp('ohlc','ohlc')]),
        obv=ind('OBV',dict(origin=obv_origin,**v.REAL),[v.inp('price'),v.inp('volume')]),
        obvema=ind('EMA',dict(period=50),[v.inp('obv','main')]),slope=ind('SLOPE',dict(period=10),[v.inp('obv','main')]),
        rvol=ind('RVOL',dict(period=20,method='SMA',reference='excluding',**v.REAL),[v.inp('volume')]))
    emit('C',n,[positive('ema20',kind='price'),positive('ema50',kind='price'),positive('adx'),h.op('gt',c.series('obv'),c.series('obvema')),h.op('ge',c.series('slope'),v.quantity(-100000,'volume_per_bar',meta)),positive('rvol')])
    n=base();n.update(boll=ind('BOLLINGER',boll),bandwidth=ind('BOLLINGER_BANDWIDTH',boll),kelt=ind('KELTNER',kelt,[v.inp('price'),v.inp('ohlc','ohlc')]),atr=ind('ATR',dict(period=14),[v.inp('ohlc','ohlc')]),widthmean=ind('SMA',dict(period=50),[v.inp('bandwidth','width')]))
    emit('D',n,[h.op('lt',c.series('boll','width'),c.series('kelt','width')),h.op('lt',c.series('bandwidth','width'),c.series('widthmean')),positive('atr',kind='distance')])
    n=base();n['volume']=v.volume_source(meta);po=[v.inp('price'),v.inp('volume')];oh=[v.inp('ohlc','ohlc'),v.inp('volume')]
    n.update(vwap=ind('VWAP',dict(mode='origin',origin=origin,period=None,**v.REAL),po),obv=ind('OBV',dict(origin=obv_origin,**v.REAL),po),mfi=ind('MFI',dict(period=14,**v.REAL),oh),ad=ind('ACCUMULATION_DISTRIBUTION',dict(origin=origin,**v.REAL),oh),cmf=ind('CMF',dict(period=20,**v.REAL),oh),chaikin=ind('CHAIKIN_OSCILLATOR',dict(origin=origin,fast=3,slow=10,**v.REAL),oh),force=ind('FORCE_INDEX',dict(period=13,method='EMA',**v.REAL),po))
    # Compare each volume-derived value only with itself at a causal earlier bar;
    # no removal of provenance or cross-source implicit coercion.
    emit('E',n,[h.op('ge',c.series(key),c.series(key,shift=2)) for key in ('vwap','obv','mfi','ad','cmf','chaikin','force')])
    n=dict(price=c.numeric());n.update(rsi=ind('RSI',dict(period=14)),mean=ind('EMA',dict(period=9),[v.inp('rsi','main')]),reg=ind('LINEAR_REGRESSION',dict(period=20)))
    n['extreme']=c.numeric(h.query('highest',c.series('mean'),20));n['distance']=c.numeric(h.op('sub',c.series('price','value'),c.series('reg','fitted')))
    n['ratio']=c.numeric(h.op('div',c.series('distance','value'),h.c(1,'distance','PETR4')))
    emit('F',n,[h.op('and',positive('rsi'),positive('mean')),positive('extreme','value'),h.op('ge',c.series('ratio','value'),h.c(-1000)),positive('reg','r2')])
    n={};conditions=[]
    for tf in ('M5','M15','H1','D1'):
        key='p'+tf;n[key]=c.numeric(h.ref(tf=tf),tf=tf)
        average=ind('EMA',dict(period=2),[v.inp(key)]);average['timeframe']=tf;n['m'+tf]=average
        conditions.append(positive('m'+tf,kind='price'))
    conditions.append(h.op('gt',c.series('mM5'),c.series('mD1')))
    emit('G',n,conditions)
    n=base();n['volume']=v.volume_source(meta)
    for j in range(3):
        n['ema'+str(j)]=ind('EMA',dict(period=20));n['atr'+str(j)]=ind('ATR',dict(period=14),[v.inp('ohlc','ohlc')]);n['boll'+str(j)]=ind('BOLLINGER',boll)
        n['obv'+str(j)]=ind('OBV',dict(origin=obv_origin,**v.REAL),[v.inp('price'),v.inp('volume')]);n['ad'+str(j)]=ind('ACCUMULATION_DISTRIBUTION',dict(origin=origin,**v.REAL),[v.inp('ohlc','ohlc'),v.inp('volume')])
    conditions=[h.op('and',h.op('ge',c.series('ema'+str(j)),c.series('boll'+str(j),'middle')),positive('atr'+str(j),kind='distance'),h.op('ge',c.series('obv'+str(j)),c.series('obv'+str(j),shift=2)),h.op('ge',c.series('ad'+str(j)),c.series('ad'+str(j),shift=2))) for j in range(3)]
    emit('H',n,conditions)
    return out
