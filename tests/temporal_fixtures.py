"""Independent small price vectors and explicit temporal AST fixtures."""
from copy import deepcopy
from decimal import Decimal
import recurrent_fixtures as r
from integrated_fixtures import fixture,catalogue
from strategy_factory import indicator_library_v4 as lib
from strategy_factory.research.temporal_contract import FORMULAS
h=r.h;c=r.c

def adopt(doc):
    doc=deepcopy(doc);doc.update(version='sf-expression-12',registry='sf-indicators-7',types='sf-types-5',evaluation='strict_temporal_snapshot');return doc

def temporal(kind,arg=None,n=1,other=None,tf='M5'):
    node=dict(kind=kind,formula=FORMULAS[kind],instrument='PETR4',timeframe=tf,sampling='closed_expected')
    if kind in ('cross_above','cross_below'):node['args']=[arg or h.ref(),other or h.ref('open')]
    else:
        node['arg']=arg or h.ref();node['offset' if kind=='at_offset' else 'period']=n
    if kind=='roc_temporal':node['domain']='strict_positive_path'
    return node

def document(cal,expr,nodes=None):
    if nodes is None:
        nodes={}
        def bind(x):
            if type(x) is dict:
                if x.get('kind')=='price_ref' and x.get('mode')=='closed' and x.get('shift')==1:
                    name='leaf_'+x['timeframe']+'_'+x['series'];nodes[name]=c.numeric(x,tf=x['timeframe']);return c.series(name,'value')
                return {k:bind(v) for k,v in x.items()}
            if type(x) is list:return [bind(v) for v in x]
            return x
        expr=bind(expr)
    return dict(version='sf-expression-12',registry='sf-indicators-7',types='sf-types-5',evaluation='strict_temporal_snapshot',calendar=dict(version='sf-calendar-1',identity=cal.identity),primary=dict(instrument='PETR4',timeframe='M5'),parameters={},constraints=[],nodes=nodes or {},expression=expr)

def vector(closes,opens=None,drop=None):
    opens=opens or closes
    rows=[dict(open=o,close=x,high=max(o,x)+2,low=max(0.01,min(o,x)-0.5)) for x,o in zip(closes,opens)]
    return r.dataset(rows,drop=drop)

def run(expr,closes=None,opens=None,ds=None,at=None,nodes=None):
    if ds is None:
        if min(closes)<=0:
            def signed(x):
                if type(x) is dict:
                    if x.get('kind')=='price_ref':return h.op('sub',x,h.c(100,'price','PETR4'))
                    return {k:signed(v) for k,v in x.items()}
                if type(x) is list:return [signed(v) for v in x]
                return x
            expr=signed(expr);closes=[x+100 for x in closes];opens=[x+100 for x in opens] if opens else None
        ds,at=vector(closes,opens)
    return lib.evaluate(lib.request(document(ds.calendar,expr,nodes),profile='composition_offline'),ds,at,opt_in=True)
