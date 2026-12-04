"""F-only combinations through v8; expected values come from audited rows/formulas."""
from copy import deepcopy
from decimal import Decimal
import selection_fixtures as e
from selection_fixtures import h,c,d,r
from strategy_factory import indicator_library_v8 as lib

TITLES={1:'low versus moving mean and two previous ranges',2:'structural distance versus prior range',3:'two percent below previous five lows excluding current',4:'75 percent selected range projection',5:'OBV above own EMA and positive slope',6:'daily midpoint touch and two means',7:'three consecutive composite truths',8:'reference half percent above identified high',9:'historical percentage distance',10:'previous session high breakout',11:'confirmed resistance retest',12:'independent frozen support contacts',13:'previously known Bollinger rejection',14:'moving mean cross and ADX',15:'independent ADX periods at nonconsecutive times',16:'time-dependent range threshold',17:'first-three opening range breakout',18:'same-time relative volume and trend',19:'causally aligned H1 Ichimoku in M5',20:'monthly reference in M5',21:'confirmed H1 structure and later M5 interaction',22:'compound-indicator delta',23:'rising/falling mathematical expression',24:'endpoint slope distinct from OLS',25:'bars since opening-range breakout',26:'count of prior-known rejections',27:'boolean multiple provenances',28:'calendar volume structure and time selection'}

def case(number,count=None):
    ds,at,meta,rows=e.fixture(count or 48,volume=True)
    nodes={};params={};expr=None;expected=None;note='audited linear close=101+j, high=103+j, low=98+j; range=5'
    def mean(name,period):
        nodes.setdefault('price',c.numeric());nodes[name]=r.indicator('EMA',dict(period=period),[r.inp('price')]);return c.series(name)
    def volume():
        nodes['volume']=dict(kind='volume_source',instrument='PETR4',timeframe='M5',source=meta);return c.series('volume','value')
    j=len(rows)-1
    if number==1:
        average=mean('ema',3);expr=h.op('lt',h.op('abs',h.op('sub',h.ref('low'),average)),h.op('add',h.ref('range',shift=2),h.ref('range',shift=3)));expected=True
    elif number==2:
        closes=[10,12,9,14,10,16,11,18,12,20,13,22,14];rs=[dict(open=x,high=x+4,low=x-4,close=x) for x in closes];ds,at,meta,rows=e.fixture(13,rows=rs);nodes={'price':c.numeric()};peak=d.nth(arg=c.series('price','value'),lookback=4)
        expr=h.op('eq',h.op('abs',h.op('sub',peak,h.ref())),h.ref('range',shift=2));expected=True;note='strict confirmed close peaks: latest22 versus current14; distance8 equals previous OHLC range8'
    elif number==3:
        previous=h.query('lowest',h.ref('low'),5,offset=1)
        expr=h.op('lt',h.ref(),h.op('mul',previous,h.c('0.98')));expr=e.select(expr,by='last_closed');expected=False
    elif number==4:expr=h.op('mul',e.select(h.ref('range'),ordinal=1),h.c('0.75'));expected=Decimal('3.75')
    elif number==5:
        from datetime import timedelta
        from strategy_factory.research.causal_dataset import timestamp
        volume();nodes['price']=c.numeric();nodes['obv']=r.indicator('OBV',dict(origin=(timestamp(meta['coverage_from'])+timedelta(minutes=5)).isoformat(),volume_policy='real_quantity'),[r.inp('price'),r.inp('volume')]);nodes['obv_ema']=r.indicator('EMA',dict(period=3),[r.inp('obv','main')])
        zero=dict(h.c(0,'volume_per_bar','PETR4'),volume=meta)
        expr=h.op('and',h.op('gt',c.series('obv'),c.series('obv_ema')),h.op('gt',d.temporal('slope_endpoints',c.series('obv'),2),zero))
        expected=True;note='strictly increasing closes add positive volume5*(j+1); OBV is above its lagging EMA and has positive typed slope'
    elif number==6:
        a=mean('fast',3);b=mean('slow',5);lo=h.period('low',tf='D1',shift=1,mode='closed');hi=h.period('high',tf='D1',shift=1,mode='closed');level=h.op('add',lo,h.op('mul',h.op('sub',hi,lo),h.c('0.5')))
        expr=h.op('and',d.atom(price=level,reference='prior_open'),h.op('gt',h.ref(),level),h.op('gt',a,b));expected=False
    elif number==7:
        avg=mean('ema',3);condition=h.op('and',h.op('gt',h.ref(),avg),h.op('gt',h.ref('range'),h.c(0,'distance','PETR4')));expr=d.seq('consecutive_true',condition,3);expected=True
    elif number==8:expr=h.op('mul',e.select(h.ref('high'),ordinal=1),h.c('1.005'));expected=Decimal('127.635')
    elif number==9:
        ref=e.select(h.ref(),ordinal=1);expr=dict(kind='convert',arg=h.op('sub',h.op('div',h.ref(),ref),h.c(1)),to='percent');expected=Decimal('18.4')
    elif number==10:expr=d.atom('breakout',price=h.period('high',tf='SESSION',shift=1,mode='closed'),reference='prior_open');expected=False
    elif number==11:
        closes=[10]*40+[9,12,9,10,9,13,14,12];rs=[dict(open=x,high=x+1,low=x-1,close=x) for x in closes];ds,at,meta,rows=e.fixture(48,rows=rs)
        expr=d.retest(d.atom('breakout',price=d.nth(lookback=4),reference='structural'),n=3,confirmation='contact',invalidation='none');expected=True;note='manual strict highs produce resistance11 confirmed at index44; breakout index45, later contact index47'
    elif number==12:
        ds,at=e.d.cfix.vector([12,10,12,10,12,10,12]);expr=d.episodes(d.atom(price=d.nth('low',lookback=1),reference='structural'),n=3,identity='freeze_window');expected=1;note='frozen low9.5; final contacts false,true,false => one episode'
    elif number==13:
        import test_volatility_indicators as v
        doc=e.adopt(v.document('BOLLINGER',v.BOLL,ds.calendar,'upper'));nodes=doc['nodes'];expr=d.atom('rejection',price=c.series('value','upper'),reference='prior_open');expected=False;note='linear rising closes, upper band is above latest high; no far-edge rejection'
    elif number==14:
        a=mean('fast',3);b=mean('slow',5);nodes['ohlc']=c.ohlc();nodes['adx']=r.indicator('ADX',dict(period=3),[r.inp('ohlc','ohlc')]);expr=h.op('and',d.temporal('cross_above',a,other=b),h.op('gt',c.series('adx'),h.c(20)));expected=False
    elif number==15:
        nodes=e.indicator('ADX',3);nodes['other']=r.indicator('ADX',dict(period=5),[r.inp('source','ohlc')]);expr=h.op('eq',e.select(c.series('value'),clock='10:00'),e.select(c.series('other'),clock='10:30'));expected=True;note='directional linear highs/lows: both fully warmed ADX=100'
    elif number==16:
        threshold=dict(kind='if_then_else',condition=e.gate(times=['10:55']),then=h.c(4,'distance','PETR4'),**{'else':h.c(6,'distance','PETR4')});expr=h.op('ge',h.ref('range'),threshold);expected=True
    elif number==17:
        expr=d.atom('breakout',price=e.opening(),reference='prior_open');at='2026-01-06T09:30:00Z';expected=True;note='first-three high129; previous close129 <=129, analyzed close130 >129'
    elif number==18:
        volume();avg=mean('ema',3);expr=h.op('and',h.op('gt',e.rvol(),h.c('1.5')),h.op('gt',h.ref(),avg));expected=True
    elif number==19:
        ds,at,meta,rows=e.fixture(count or 120);doc=e.ichimoku(ds.calendar,tf='H1');nodes=doc['nodes'];expr=h.op('gt',h.ref(),h.op('max',e.aligned(offset=1,tf='H1'),e.aligned('span_b',offset=1,tf='H1')));expected=True
    elif number==20:
        cal=h.calendar_doc('integration_month','2026-01-01','2026-03-01',[dict(id='main',segments=[h.segment('09:00','11:00')])],days=range(7));ds,at,meta,rows=e.fixture(800,caldoc=cal);expr=e.select(h.op('gt',h.ref(),h.period('high',tf='MN1',shift=1,mode='closed')),by='last_closed');expected=True;note='previous full January high846; analyzed close900'
    elif number==21:
        values=[100,120,105,130,110,125,115,150,120,149];rs=[dict(open=x,high=x+3,low=x-2,close=x+1) for x in values for _ in range(12)];rs[-1]=dict(open=149,high=154,low=148,close=150)
        ds,at,meta,rows=e.fixture(120,rows=rs);expr=d.atom(price=d.nth(tf='H1',lookback=2),reference='structural');expected=True;note='H1 peak153 at hour7 confirmed hour8; last M5 range148..154 touches that prior-known level'
    elif number==22:
        nodes=e.indicator('DEMA',3);expr=d.temporal('delta',c.series('value'),2);expected=2
    elif number==23:
        math=h.op('sub',h.ref('high'),h.ref('open'));expr=e.select(h.op('and',d.temporal('rising',math,2),d.temporal('falling',math,2)),by='last_closed');expected=False;note='constant3, strict rising/falling both false'
    elif number==24:
        rs=[dict(open=x,high=x+3,low=x-2,close=x) for x in [100,104,101,109]];ds,at,meta,rows=e.fixture(4,rows=rs);nodes={'price':c.numeric(),'ols':r.indicator('SLOPE',dict(period=4),[r.inp('price')])};expr=h.op('sub',d.temporal('slope_endpoints',c.series('price','value'),3),c.series('ols'));expected=Decimal('0.6');note='endpoints=(109-100)/3=3; OLS x0..3 slope2.4'
    elif number==25:
        expr=d.seq('bars_since',d.atom('breakout',price=e.opening(),reference='prior_open'),3);at='2026-01-06T09:35:00Z';expected=1
    elif number==26:
        expr=d.seq('count_true',d.atom('rejection',price=e.select(h.ref('high'),ordinal=1),reference='prior_open'),3);expected=0
    elif number==27:
        from strategy_factory.research.volume_dataset import VolumeDataset
        records=[dict(time=t.isoformat(),state=state,value=str(value)) for t,(state,value) in next(iter(ds.volume_records.values())).items()]
        ticks=dict(meta,id='ticks',nature='tick_count',unit='ticks')
        ds=VolumeDataset(ds,dict(version='sf-volume-dataset-1',classification='synthetic_only',sources=[dict(metadata=meta,rows=records),dict(metadata=ticks,rows=records)]))
        volume();nodes['ticks']=dict(nodes['volume'],source=ticks);nodes['price']=c.numeric();tick_ratio=e.rvol();tick_ratio['arg']['node']='ticks'
        expr=h.op('and',h.op('gt',c.series('price','value'),h.c(100,'price','PETR4')),h.op('gt',e.rvol(),h.c(1)),h.op('gt',tick_ratio,h.c(1)));expected=True
        note='two separately typed ratios real_quantity and tick_count each48/24=2; boolean union retains both sources without adding incompatible volumes'
    elif number==28:
        closes=[10]*40+[9,12,9,10,9,13,14,12];rs=[dict(open=x,high=x+1,low=x-1,close=x) for x in closes];ds,at,meta,rows=e.fixture(48,rows=rs,volume=True);volume()
        expr=h.op('and',e.gate(ordinals=[24]),h.op('gt',e.rvol(),h.c(1)),d.atom(price=d.nth(lookback=3),reference='structural'));expected=True;note='last-session ordinal24; rvol48/24=2; confirmed peak15 available at prior open? strict last prior confirmation gives level11, final range11..13 touches11'
    else:raise ValueError('case number1..28')
    doc=e.document(ds.calendar,expr,nodes);doc['parameters']=params
    return dict(id=number,title=TITLES[number],document=doc,dataset=ds,decision=at,expected=expected,oracle=note)

def evaluate(item):return lib.evaluate(lib.request(item['document'],profile='composition_offline'),item['dataset'],item['decision'],opt_in=True)
