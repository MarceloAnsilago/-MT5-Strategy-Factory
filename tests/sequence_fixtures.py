"""Audited boolean patterns, canonical documents and required generic compositions."""
from copy import deepcopy
from decimal import Decimal
import temporal_fixtures as a
import integrated_fixtures as integrated
from strategy_factory import indicator_library_v5 as lib
from strategy_factory.research import sequence_contract as contract
h=a.h;c=a.c;r=a.r;temporal=a.temporal;fixture=a.fixture
condition=lambda:h.op('gt',h.ref(),h.c(15,'price','PETR4'))

def adopt(doc):
    doc=deepcopy(doc);doc.update(version='sf-expression-13',registry='sf-indicators-7',types='sf-types-6',evaluation='strict_sequence_snapshot');return doc

def seq(kind,arg=None,n=3,tf='M5'):
    return dict(kind=kind,formula=contract.FORMULAS[kind],instrument='PETR4',timeframe=tf,sampling='closed_expected',availability='strict_full_window',arg=condition() if arg is None else arg,**{'max_lookback' if kind=='bars_since' else 'period':n})

def document(cal,expr,nodes=None):return adopt(a.document(cal,expr,nodes))
def vector(values,drop=None):return a.vector([20 if x else 10 for x in values],drop=drop)
def run(expr,values=None,*,ds=None,at=None,nodes=None):
    if ds is None:ds,at=vector(values)
    return lib.evaluate(lib.request(document(ds.calendar,expr,nodes),profile='composition_offline'),ds,at,opt_in=True)

def required(ds,meta):
    catalogue=integrated.catalogue(ds.calendar,meta);docs={}
    for key,name,expr in [
        ('adx_persistence','ADX',lambda x:seq('consecutive_true',h.op('gt',x,h.c(25)),5)),
        ('rsi_count','RSI',lambda x:h.op('ge',seq('count_true',h.op('lt',x,h.c(30)),10),h.c(3,'integer'))),
        ('supertrend_recent','SUPERTREND',lambda x:seq('bars_since',temporal('cross_below',h.ref(),other=x),20)),
        ('obv_rising','OBV',lambda x:seq('consecutive_true',temporal('rising',x,2),3)),
        ('percent_b_persistence','BOLLINGER_PERCENT_B',lambda x:seq('consecutive_true',h.op('lt',x,h.c(20)),3))]:
        doc=adopt(catalogue[name]);doc['expression']=expr(doc['expression']);docs[key]=doc
    nodes={'source':c.numeric()}
    for period in (20,50,9,21):nodes['ema'+str(period)]=r.indicator('EMA',dict(period=period),[r.inp('source')])
    subset=lambda periods:{k:v for k,v in nodes.items() if k=='source' or k in ['ema'+str(p) for p in periods]}
    docs['compound_persistence']=document(ds.calendar,seq('all_true',h.op('and',*[h.op('gt',h.ref(),c.series('ema'+str(p))) for p in (20,50)]),4),subset((20,50)))
    docs['ema_recent_cross']=document(ds.calendar,seq('any_true',temporal('cross_above',c.series('ema9'),other=c.series('ema21')),5),subset((9,21)))
    return docs
