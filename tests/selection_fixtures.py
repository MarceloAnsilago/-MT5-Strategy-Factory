"""Audited synthetic sessions; expected values use row indices, never selectors."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from decimal import Decimal
import interaction_fixtures as d
import test_volume_indicators as v
from strategy_factory import indicator_library_v8 as lib
from strategy_factory.research import selection_contract as contract
from strategy_factory.research.trading_calendar import TradingCalendar
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.calendar_series import CalendarDataset
from strategy_factory.research.volume_dataset import VolumeDataset
h=d.h;c=d.c;r=d.r

def adopt(doc):
    doc=deepcopy(doc);doc.update(version='sf-expression-16',types='sf-types-9',evaluation='strict_selection_snapshot');return doc

def document(cal,expr,nodes=None):return adopt(d.document(cal,expr,{} if nodes is None else nodes))
def common(kind,tf='M5'):return dict(kind=kind,formula=contract.FORMULAS[kind],instrument='PETR4',timeframe=tf,sampling='closed_expected',availability='strict_full_window')
def select(arg=None,clock='09:00',session=0,ordinal=None,segment=0,by=None,tf='M5',day=0,fold=None):
    selector=dict(by=by) if by else dict(by='ordinal',ordinal=ordinal,segment=segment) if ordinal is not None else dict(by='open_time',time=clock,day_offset=day,fold=fold)
    return dict(common('select_at',tf),arg=h.ref(tf=tf) if arg is None else arg,session=session,selector=selector)
def gate(times=None,ordinals=None,windows=None,weekdays=None,tf='M5'):
    return dict(common('time_gate',tf),basis='native_closed_bar_open',times=times or [],ordinals=ordinals or [],windows=windows or [],weekdays=weekdays or [])
def metric(name='elapsed_seconds',tf='M5'):return dict(common('session_metric',tf),metric=name)
def relative(name='elapsed_seconds',start=0,end=900,tf='M5'):return dict(common('session_gate',tf),metric=name,start=start,end=end)
def rvol(sessions=1,match='open_time'):return dict(common('same_time_volume'),arg=c.series('volume','value'),sessions=sessions,match=match,eligible='all_previous_scheduled_sessions_strict')
def run(expr,ds=None,at=None,nodes=None,params=None,max_work=2000000):
    if ds is None:
        ds,end,_,_=fixture();at=at or end
    at=at or ds.until.isoformat();doc=document(ds.calendar,expr,nodes);doc['parameters']=params or {}
    return lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True,max_work=max_work)

def fixture(count=48,*,specs=None,caldoc=None,drop=None,zero_volume=False,volume=False,ticks=False,rows=None):
    specs=specs or [dict(id='main',segments=[h.segment('09:00','11:00')])]
    cal=TradingCalendar(caldoc or h.calendar_doc('selection_fixture','2026-01-05','2026-05-01',specs,days=range(7)))
    slots=cal.slots('M5')[:count]
    assert len(slots)==count
    raw=[];records=[];audited=[]
    for j,slot in enumerate(slots):
        row=(rows[j] if rows else dict(open=100+j,high=103+j,low=98+j,close=101+j));audited.append(row)
        for m in range(5):
            t=slot.start+timedelta(minutes=m)
            if t>=slot.end:break
            if drop!=(j,m):raw.append(dict(time=t.isoformat(),**row,tick_volume=1,volume=1,spread=0))
            if drop!=(j,m):records.append(dict(time=t.isoformat(),state='observed',value='0' if zero_volume else str(j+1)))
    start,end=slots[0].start.isoformat(),slots[-1].end.isoformat()
    source=CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=raw),timezone_label='UTC',availability='synthetic_nominal_close')
    ds=CalendarDataset(source,cal,coverage_from=start,coverage_until=end)
    meta=v.manifest();meta.update(coverage_from=start,coverage_until=end,dataset_id='selection_fixture')
    if ticks:meta.update(id='ticks',nature='tick_count',unit='ticks')
    if volume:ds=VolumeDataset(ds,dict(version='sf-volume-dataset-1',classification='synthetic_only',sources=[dict(metadata=meta,rows=records)]))
    return ds,end,meta,audited

def indicator(name='EMA',period=3,tf='M5'):
    source=c.ohlc(tf=tf) if name=='ADX' else c.numeric(h.ref(tf=tf),tf=tf)
    node=r.indicator(name,dict(period=period),[r.inp('source','ohlc' if name=='ADX' else 'value')]);node['timeframe']=tf
    return dict(source=source,value=node)

def ichimoku(cal,buffer='span_a',tf='M5'):
    doc=r.document('ICHIMOKU_RAW',dict(tenkan=2,kijun=3,span_b=4),cal,buffer)
    for spec in doc['nodes'].values():
        spec['timeframe']=tf
        if spec['kind']=='numeric_source':spec['expression']['timeframe']=tf
    return adopt(doc)

def aligned(buffer='span_a',offset=2,tf='M5'):return d.temporal('at_offset',c.series('value',buffer),offset,tf=tf)
def opening(n=3,series='high'):
    return select(h.query('highest' if series=='high' else 'lowest',h.ref(series),n),ordinal=n)
