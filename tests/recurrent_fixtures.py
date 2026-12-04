"""Independent rational references and audited fixtures for SF-O12.5F.2."""
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction as F
from datetime import datetime,timedelta,timezone
import test_volume_indicators as v
from strategy_factory import indicator_library_v2 as lib
from strategy_factory.research import recurrent_indicators as kernels
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.calendar_series import CalendarDataset
from strategy_factory.research.trading_calendar import TradingCalendar

h=v.h;c=v.c
SAR=dict(initial='0.02',step='0.02',maximum='0.2')
SUPER=dict(period=14,multiplier='3')
HILO=dict(period=3,method='SMA',lag=1,initial_up=False)
ICHI=dict(tenkan=9,kijun=26,span_b=52)
CLOSES=[100+j for j in range(25)]+[125-j*2 for j in range(25)]+[77+j*3 for j in range(25)]+[150-j*2 for j in range(25)]+[102+(j%3) for j in range(20)]
ROWS=[dict(open=x,high=x+2,low=x-2,close=x) for x in CLOSES]


def dataset(rows=ROWS,count=None,drop=None):
    rows=rows[:count] if count is not None else rows
    cal=TradingCalendar(h.calendar_doc('recurrent_fixtures','2026-01-05','2026-02-01',
        [dict(id='main',segments=[h.segment('09:00','11:00')])],days=range(7)))
    raw=[]
    for j,row in enumerate(rows):
        start=datetime(2026,1,5+j//24,9,tzinfo=timezone.utc)+timedelta(minutes=5*(j%24))
        for minute in range(5):
            if drop==(j,minute):continue
            raw.append(dict(time=(start+timedelta(minutes=minute)).isoformat(),**row,tick_volume=1,volume=1,spread=0))
    end=start+timedelta(minutes=5)
    source=CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=raw),timezone_label='UTC',availability='synthetic_nominal_close')
    return CalendarDataset(source,cal,coverage_from='2026-01-05T09:00:00Z',coverage_until=end.isoformat()),end.isoformat()


def indicator(name,p,inputs):
    return dict(kind='indicator',instrument='PETR4',timeframe='M5',indicator=name,formula=kernels.FORMULAS[name],parameters=deepcopy(p),inputs=deepcopy(inputs))


def inp(n,b='value'):return dict(node=n,buffer=b)


def document(name,p,cal,buffer='main'):
    if name in ('PARABOLIC_SAR','SUPERTREND'):nodes=dict(source=c.ohlc());inputs=[inp('source','ohlc')]
    else:
        nodes={s:c.numeric(h.ref(s)) for s in ('high','low','close')};inputs=[inp(s) for s in nodes]
    nodes['value']=indicator(name,p,inputs)
    return dict(version='sf-expression-10',registry=kernels.VERSION,types='sf-types-3',evaluation='strict_recurrent_snapshot',
        calendar=dict(version='sf-calendar-1',identity=cal.identity),primary=dict(instrument='PETR4',timeframe='M5'),
        parameters={},constraints=[],nodes=nodes,expression=c.series('value',buffer))


def sar_reference(rows,p=SAR):
    """Rational state transition table, separately expressed from the vector kernel."""
    result=[];state=None
    for t,row in enumerate(rows):
        high,low,close=(F(str(row[k])) for k in ('high','low','close'))
        if t==0:result.append(None);continue
        if t==1:
            up=close>=F(str(rows[0]['close']))
            state=dict(up=up,main=(min(F(str(rows[0]['low'])),low) if up else max(F(str(rows[0]['high'])),high)),
                ep=(max(F(str(rows[0]['high'])),high) if up else min(F(str(rows[0]['low'])),low)),af=F(p['initial']))
        else:
            previous=state;up=previous['up'];projection=previous['main']+previous['af']*(previous['ep']-previous['main'])
            boundaries=[F(str(rows[j]['low' if up else 'high'])) for j in (t-1,t-2)]
            limited=min([projection,*boundaries]) if up else max([projection,*boundaries])
            events=(low<limited if up else high>limited,high>previous['ep'] if up else low<previous['ep'])
            if events[0]:state=dict(up=not up,main=previous['ep'],ep=low if up else high,af=F(p['initial']))
            else:state=dict(up=up,main=limited,ep=(high if up else low) if events[1] else previous['ep'],af=min(previous['af']+F(p['step']),F(p['maximum'])) if events[1] else previous['af'])
        result.append(dict(state))
    return result


def atr_reference(rows,p):
    # Separate float implementation of the approved ATR convention, for the
    # integrated oracle only. Boundary tests use exact rational supplied bands.
    out=[];avg=0.;previous=None
    for t,row in enumerate(rows):
        high,low,close=(float(row[k]) for k in ('high','low','close'))
        tr=max([high-low]+([] if previous is None else [abs(high-previous),abs(low-previous)]))
        divisor=t+1 if t<p else p
        avg=(1-1/divisor)*avg+tr/divisor
        out.append(None if t<p-1 else F(str(avg)));previous=close
    return out


def super_reference(rows,p=SUPER):
    atr=atr_reference(rows,p['period']);out=[];previous=None
    for i,row in enumerate(rows):
        if atr[i] is None:out.append(None);continue
        close=F(str(row['close']));median=(F(str(row['high']))+F(str(row['low'])))/2
        basic=(median+F(p['multiplier'])*atr[i],median-F(p['multiplier'])*atr[i])
        if previous is None:upper,lower=basic;up=False
        else:
            old_close=F(str(rows[i-1]['close']))
            upper=min(previous['upper'],basic[0]) if old_close<=previous['upper'] else basic[0]
            lower=max(previous['lower'],basic[1]) if old_close>=previous['lower'] else basic[1]
            up=(close>=lower) if previous['up'] else (close>upper)
        previous=dict(main=lower if up else upper,upper=upper,lower=lower,basic_upper=basic[0],basic_lower=basic[1],up=up)
        out.append(dict(previous))
    return out


def hilo_reference(rows,p=HILO):
    out=[];previous=None;n=p['period']
    for i,row in enumerate(rows):
        high=sum(F(str(r['high'])) for r in rows[max(0,i-n+1):i+1])/n if i>=n-1 else None
        low=sum(F(str(r['low'])) for r in rows[max(0,i-n+1):i+1])/n if i>=n-1 else None
        state=dict(high_mean=high,low_mean=low,main=None,up=None)
        if i>=n:
            ph=sum(F(str(r['high'])) for r in rows[i-n:i])/n;pl=sum(F(str(r['low'])) for r in rows[i-n:i])/n;close=F(str(row['close']))
            if previous is None:previous=dict(up=p['initial_up'],main=pl if p['initial_up'] else ph)
            if close>ph:previous=dict(up=True,main=pl)
            elif close<pl:previous=dict(up=False,main=ph)
            state.update(previous)
        out.append(state)
    return out


def ichimoku_reference(rows,p=ICHI):
    out=[]
    for i,row in enumerate(rows):
        state={}
        for buffer,period in [('tenkan',p['tenkan']),('kijun',p['kijun']),('span_b',p['span_b'])]:
            window=rows[max(0,i-period+1):i+1]
            state[buffer]=(max(F(str(r['high'])) for r in window)+min(F(str(r['low'])) for r in window))/2 if i>=period-1 else None
        state['span_a']=(state['tenkan']+state['kijun'])/2 if state['tenkan'] is not None and state['kijun'] is not None else None
        state['chikou_close']=F(str(row['close']));out.append(state)
    return out
