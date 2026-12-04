"""Audited OHLC examples and interaction AST helpers; no interaction oracle calls."""
from copy import deepcopy
from decimal import Decimal
import structural_fixtures as cfix
from strategy_factory import indicator_library_v7 as lib
from strategy_factory.research import interaction_contract as contract
h=cfix.h;c=cfix.c;r=cfix.r;seq=cfix.seq;temporal=cfix.temporal;nth=cfix.nth;pivot=cfix.pivot;line=cfix.line;level=cfix.level;projection=cfix.projection;trend=cfix.trend;fixture=cfix.fixture

def adopt(doc):
    doc=deepcopy(doc);doc.update(version='sf-expression-15',registry='sf-indicators-7',types='sf-types-8',evaluation='strict_interaction_snapshot');return doc

def bar(o=10,h=11,l=9,c=10):return dict(open=o,high=h,low=l,close=c)
def dataset(rows,drop=None):return r.dataset(rows,drop=drop)
def common(kind,tf):return dict(kind=kind,formula=contract.FORMULAS[kind],instrument='PETR4',timeframe=tf,sampling='closed_expected',availability='strict_full_window')
def atom(kind='touch',price=None,lo=0,hi=None,reference='fixed',direction=None,basis='open',component='level',tf='M5'):
    node=common(kind,tf);node.update(args=[h.c(10,'price','PETR4') if price is None else price,lo if type(lo) is dict else h.c(lo,'distance','PETR4'),(lo if type(lo) is dict else h.c(lo,'distance','PETR4')) if hi is None else hi if type(hi) is dict else h.c(hi,'distance','PETR4')],reference=reference)
    if kind=='touch':node.update(direction=direction or 'any',direction_basis=basis)
    elif kind in ('breakout','rejection'):node['direction']=direction or 'up'
    else:node['component']=component
    return node

def retest(descriptor=None,n=2,confirmation='close_beyond',invalidation='opposite_close',tf='M5'):
    node=common('retest',tf);node.update(arg=descriptor or atom('breakout',tf=tf),max_lookback=n,confirmation=confirmation,invalidation=invalidation);return node

def episodes(descriptor=None,n=8,boundary='intersecting',identity='stable_identity',tf='M5'):
    node=common('touch_episodes',tf);node.update(arg=descriptor or atom(tf=tf),period=n,boundary=boundary,identity_policy=identity);return node

def document(cal,expr,nodes=None):return adopt(cfix.document(cal,expr,nodes))
def run(expr,rows=None,*,ds=None,at=None,nodes=None):
    if ds is None:ds,at=dataset(rows)
    return lib.evaluate(lib.request(document(ds.calendar,expr,nodes),profile='composition_offline'),ds,at,opt_in=True)

def contacts(values):return [bar(10,11,9,10) if v else bar(6,7,5,6) for v in values]
UP_RETEST=[bar(9,9.5,8,9),bar(9,12,9,11),bar(11,13,11,12),bar(12,12,10,11)]
DOWN_RETEST=[bar(11,12,10.5,11),bar(11,11,8,9),bar(9,9,7,8),bar(8,10,8,9)]
MOVING=[bar(10,10,8,9),bar(10,12,9,11),bar(30,31,29,30),bar(12,13,10,11)]


def examples(ds,meta):
    docs={};catalogue=cfix.b.integrated.catalogue(ds.calendar,meta)
    for name,indicator,kind,buffer in [('touch_ema','EMA','touch','main'),('rejection_bollinger','BOLLINGER','rejection','upper')]:
        doc=adopt(catalogue[indicator]);doc['expression']=atom(kind,price=c.series('value',buffer),reference='prior_open');docs[name]=doc
    docs['touch_pivot']=document(ds.calendar,atom(price=nth('low',lookback=8),reference='structural'))
    low=h.period('low',tf='D1',shift=1,mode='closed');high=h.period('high',tf='D1',shift=1,mode='closed')
    docs['touch_daily_retracement']=document(ds.calendar,atom(price=level(low,high,'0.5'),reference='prior_open'))
    docs['breakout_previous_session']=document(ds.calendar,atom('breakout',price=h.period('high',tf='SESSION',shift=1,mode='closed'),reference='prior_open'))
    docs['retest_structural']=document(ds.calendar,retest(atom('breakout',price=nth(lookback=8),reference='structural'),n=3))
    docs['frozen_support_episodes']=document(ds.calendar,h.op('ge',episodes(atom(price=nth('low',lookback=8),reference='structural'),n=5,identity='freeze_window'),h.c(3,'integer')))
    doc=adopt(catalogue['ADX']);doc['expression']=h.op('and',atom(price=h.ref(),reference='prior_open'),temporal('rising',doc['expression'],3));docs['touch_adx_rising']=doc
    doc=adopt(catalogue['RSI']);doc['expression']=h.op('and',atom('rejection',price=nth(lookback=8),reference='structural'),h.op('gt',doc['expression'],h.c(70)));docs['rejection_rsi']=doc
    import test_volume_indicators as v
    nodes={'volume':v.volume_source(meta),'mean':r.indicator('SMA',dict(period=9),[r.inp('volume')])}
    docs['breakout_volume']=document(ds.calendar,h.op('and',atom('breakout',price=h.ref(),reference='prior_open'),h.op('gt',c.series('volume','value'),c.series('mean'))),nodes)
    docs['retest_trend']=document(ds.calendar,h.op('and',retest(n=3),trend(lookback=8),trend('low',lookback=8)))
    docs['bars_since_breakout']=document(ds.calendar,seq('bars_since',atom('breakout'),5))
    docs['count_rejections']=document(ds.calendar,seq('count_true',atom('rejection'),5))
    return docs
