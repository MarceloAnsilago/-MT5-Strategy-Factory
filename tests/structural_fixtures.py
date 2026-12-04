"""Structural AST helpers and manually specified audited turning-point patterns."""
from copy import deepcopy
from decimal import Decimal
import sequence_fixtures as b
from strategy_factory import indicator_library_v6 as lib
from strategy_factory.research import structural_contract as contract
h=b.h;c=b.c;r=b.r;a=b.a;fixture=b.fixture;seq=b.seq;temporal=b.temporal

def adopt(doc):
    doc=deepcopy(doc);doc.update(version='sf-expression-14',registry='sf-indicators-7',types='sf-types-7',evaluation='strict_structural_snapshot');return doc

def common(kind,tf='M5'):
    return dict(kind=kind,formula=contract.FORMULAS[kind],instrument='PETR4',timeframe=tf,sampling='closed_expected',availability='strict_full_window')
def pivot(side='high',arg=None,l=2,r=2,tf='M5',fractal=False):
    node=common(('fractal_' if fractal else 'pivot_')+side,tf);node.update(arg=h.ref('high' if side=='high' else 'low',tf=tf) if arg is None else arg,equality='strict')
    if not fractal:node.update(left=l,right=r)
    return node

def nth(side='high',order=1,lookback=10,*,arg=None,l=1,r=1,tf='M5',descriptor=None):
    node=common('confirmed_pivot',tf);node.update(arg=descriptor or pivot(side,arg,l,r,tf),order=order,max_lookback=lookback);return node

def origin(offset=0,descriptor=None,tf='M5'):
    node=common('pivot_at_origin',tf);node.update(arg=descriptor or pivot(tf=tf),origin_offset=offset);return node

def line(x,y,offset=0,output='value',tf='M5'):
    node=common('structural_line',tf);node.update(args=[x,y],axis='observations',target_offset=offset,output=output);return node

def level(x,y,f):return h.op('add',x,h.op('mul',h.op('sub',y,x),f if type(f) is dict else h.c(f)))
def projection(base,distance,multiplier):return h.op('add',base,h.op('mul',distance,multiplier if type(multiplier) is dict else h.c(multiplier)))
def trend(side='high',direction='gt',gap=1,lookback=10):return h.op(direction,nth(side,lookback=lookback),nth(side,order=gap+1,lookback=lookback))
def document(cal,expr,nodes=None):return adopt(a.document(cal,expr,nodes))
def vector(values,drop=None):return a.vector(values,drop=drop)
def run(expr,values=None,*,ds=None,at=None,nodes=None):
    if ds is None:ds,at=vector(values)
    return lib.evaluate(lib.request(document(ds.calendar,expr,nodes),profile='composition_offline'),ds,at,opt_in=True)

UP=[10,12,9,14,10,16,11,18,12,20,13,22,14]
DOWN=[30-x for x in UP]
PEAKS=[1,5,2,6,3,7,4,8,5,9,6,10,7]
# Independent event oracle; no calls to structural operators.
def events(values,l,r,side='high'):
    out=[]
    for confirmation in range(l+r,len(values)):
        center=confirmation-r;v=values[center];others=values[center-l:center]+values[center+1:confirmation+1]
        if all(v>x if side=='high' else v<x for x in others):out.append((confirmation,center,v))
    return out
