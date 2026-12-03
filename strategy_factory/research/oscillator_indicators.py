"""Closed sf-indicators-4 formulas and explicit oscillator recipes (offline only)."""
from copy import deepcopy
from decimal import Decimal, localcontext, ROUND_HALF_EVEN
from . import statistical_indicators as old
from .. import expressions as v1, statistical_types as types

VERSION = 'sf-indicators-4'
METHODS = ('SMA', 'EMA', 'WMA', 'SMMA')
PERIOD_KEYS = ('period', 'fast', 'slow', 'signal', 'k_smooth', 'd_period', 'directional', 'adx_period')
NEW = dict(MACD='macd-independent-means-1', STOCHASTIC='stochastic-position-smoothed-1',
           CCI='cci-typical-sma-mad-1', MOMENTUM='momentum-explicit-mode-1', ROC='roc-explicit-sign-policy-1',
           WILLIAMS_R='williams-negative-position-1', TRIX='trix-triple-ema-roc-1',
           AWESOME='awesome-median-sma-1', RVI='relative-vigor-symmetric4-1',
           AROON='aroon-inclusive-p-plus-one-recent-tie-1', ADX_GENERIC='adx-independent-means-1')
PRIVATE = dict(SF_POSITION='ohlc-position-range-1', SF_MEDIAN='ohlc-median-1',
               SF_VIGOR='vigor-symmetric4-components-1', SF_WEIGHT4='symmetric4-1221-1',
               SF_DIRECTION='directional-deltas-1', SF_DI='directional-ratios-zero-neutral-1',
               SF_RATIO='ratio-undefined-zero-1', SF_MACD='macd-buffer-join-1',
               SF_PAIR='oscillator-pair-join-1', SF_ADX='adx-buffer-join-1')
FORMULAS = dict(old.FORMULAS, **NEW, **PRIVATE)
PUBLIC = tuple(old.FORMULAS) + tuple(NEW)
DERIVED = old.DERIVED + ('MACD','STOCHASTIC','WILLIAMS_R','TRIX','AWESOME','RVI','ADX_GENERIC')
Undefined = old.Undefined
resolve = old.resolve
options = old.options
proof_number = old.proof_number
rounded = old.rounded

PARAMETERS = {
    'MACD': ('fast','slow','signal','fast_method','slow_method','signal_method'),
    'STOCHASTIC': ('period','k_smooth','d_period','k_method','d_method'),
    'CCI': ('period',), 'MOMENTUM': ('period','mode','sign_policy'), 'ROC': ('period','sign_policy'),
    'WILLIAMS_R': ('period',), 'TRIX': ('period','sign_policy'), 'AWESOME': ('fast','slow'),
    'RVI': ('period',), 'AROON': ('period',),
    'ADX_GENERIC': ('directional','adx_period','directional_method','adx_method'),
    'SF_POSITION': ('period',), 'SF_MEDIAN': (), 'SF_VIGOR': (), 'SF_WEIGHT4': (),
    'SF_DIRECTION': (), 'SF_DI': (), 'SF_RATIO': (), 'SF_MACD': (), 'SF_PAIR': (), 'SF_ADX': ()}


def normalize_parameters(name, p, parameters, *, internal=False):
    if name in old.FORMULAS:
        if name in METHODS:
            v1.exact(p, {'period'}); options(p['period'], parameters, 1, 500, internal=internal)
            return deepcopy(p)
        return old.normalize_parameters(name,p,parameters,internal=internal)
    if name not in PARAMETERS or name in PRIVATE and not internal:raise ValueError('private or unknown formula')
    v1.exact(p,set(PARAMETERS[name]));p=deepcopy(p)
    for key,value in p.items():
        if key in PERIOD_KEYS:options(value,parameters,1 if key not in ('directional','adx_period') else 2,500,internal=internal)
        elif key.endswith('_method'):
            if type(value) is not str or value not in METHODS:raise ValueError('unknown smoothing method')
        elif key=='mode':
            if type(value) is not str or value not in ('difference','ratio','index100'):raise ValueError('unknown momentum mode')
        elif key=='sign_policy':
            if type(value) is not str or value not in ('positive','signed_algebraic'):raise ValueError('explicit sign policy required')
    if 'fast' in p and max(options(p['fast'],parameters,1,500))>=min(options(p['slow'],parameters,1,500)):
        raise ValueError('every domain combination must satisfy fast < slow')
    return p


def input_count(name):return {'SF_MACD':2,'SF_PAIR':2,'SF_RATIO':2,'SF_DI':3,'SF_ADX':3}.get(name,1)


def output_types(name, sources, instrument, parameters=None):
    if len(sources)!=input_count(name):raise ValueError('source arity')
    source=sources[0]
    if name in old.FORMULAS:return old.output_types(name,source,instrument)
    ohlc=('CCI','AROON','SF_POSITION','SF_MEDIAN','SF_VIGOR','SF_DIRECTION')
    if name in ohlc:
        if source is not None:raise ValueError('actual OHLC required')
    elif any(t is None or t.kind not in types.BASIC_NUMERIC for t in sources):raise ValueError('basic numeric inputs required')
    if name in ('SF_MACD','SF_PAIR'):
        types.compatible(*sources)
    if name=='SF_DI' and any(t.kind!='distance' for t in sources):raise ValueError('directional distances required')
    if name=='SF_ADX' and any(t.kind!='scalar' for t in sources):raise ValueError('ADX scalar inputs required')
    if name=='SF_RATIO':types.compatible(*sources)
    kinds = ({'k':'scalar','wr':'scalar'} if name=='SF_POSITION' else
             {'main':'price'} if name=='SF_MEDIAN' else
             {'numerator':'distance','denominator':'distance'} if name=='SF_VIGOR' else
             {'tr':'distance','plus':'distance','minus':'distance'} if name=='SF_DIRECTION' else
             {'plus_di':'scalar','minus_di':'scalar','dx':'scalar'} if name=='SF_DI' else
             {'main':source.kind,'signal':source.kind,'histogram':source.kind} if name=='SF_MACD' else
             {'main':'scalar','signal':'scalar'} if name=='SF_PAIR' else
             {'main':'scalar','plus_di':'scalar','minus_di':'scalar'} if name=='SF_ADX' else
             {'up':'scalar','down':'scalar'} if name=='AROON' else
             {'main':'percent'} if name=='ROC' else
             {'main':types.dispersion_kind(source.kind) if parameters['mode']=='difference' else 'scalar','ratio':'scalar','index100':'scalar'} if name=='MOMENTUM' else
             {'main':types.promoted(source.kind)} if name=='SF_WEIGHT4' else {'main':'scalar'})
    return {b:types.ValueType(k,instrument) for b,k in kinds.items()}


def minimum(name,p):
    if name in METHODS:return p['period']
    if name in old.FORMULAS:return old.minimum(name,p)
    if name in ('MOMENTUM','ROC','AROON'):return p['period']+1
    if name=='SF_DIRECTION':return 2
    if name in ('SF_VIGOR','SF_WEIGHT4'):return 4
    return p.get('period',1)


def registry():
    result=old.registry()
    for desc in result.values():desc['registry']=VERSION;desc['public']=True
    for name in METHODS:result[name]['parameters']['period']['minimum']=1
    for name in NEW.keys() | PRIVATE.keys():
        result[name]=dict(identity=name, registry=VERSION, formula_version=FORMULAS[name],
            public=name in NEW, derived=name in DERIVED,
            parameters={k:dict(type='integer',minimum=2 if k in ('directional','adx_period') else 1,maximum=500) if k in PERIOD_KEYS else
                        dict(type='enum',domain=list(METHODS) if k.endswith('_method') else ['difference','ratio','index100'] if k=='mode' else ['positive','signed_algebraic']) for k in PARAMETERS[name]},
            parameter_relations=['max(fast_domain)<min(slow_domain)'] if name in ('MACD','AWESOME') else [],
            sources=dict(count=input_count(name), nature='explicit_recipe_or_typed_kernel'),
            seed='dependency complete windows; SMA seed for EMA/SMMA; no restart',
            history='max(dependency minima)+local minimum-1; expanded DAG is authoritative',
            warmup='minimum; not convergence',convergence=None,
            gap_policy='block on real gap; no zero fill',undefined_policy='Undefined on zero denominator except explicit directional neutral-zero variant',
            precision=dict(work=128,output=34,rounding='ROUND_HALF_EVEN'),
            native_status='not_validated', profit_equivalence=False,
            cost='expanded dependency nodes plus kernel cost()',buffers='typed by output_types; expanded graph authoritative')
    public_buffers={'MACD':['main','signal','histogram'],'STOCHASTIC':['main','signal'],
                    'MOMENTUM':['main','ratio','index100'],'RVI':['main','signal'],
                    'AROON':['up','down'],'ADX_GENERIC':['main','plus_di','minus_di']}
    private_buffers={'SF_POSITION':['k','wr'],'SF_VIGOR':['numerator','denominator'],
                     'SF_DIRECTION':['tr','plus','minus'],'SF_DI':['plus_di','minus_di','dx'],
                     'SF_MACD':['main','signal','histogram'],'SF_PAIR':['main','signal'],
                     'SF_ADX':['main','plus_di','minus_di']}
    for name in NEW.keys() | PRIVATE.keys():
        result[name]['buffers']={b:dict(identity=b,typing='output_types + explicit parameters',
            availability='conservative common dependency minimum',context='same_instrument_timeframe_closed')
            for b in public_buffers.get(name,private_buffers.get(name,['main']))}
        is_ohlc=name in ('STOCHASTIC','CCI','WILLIAMS_R','AWESOME','RVI','AROON','ADX_GENERIC',
                         'SF_POSITION','SF_MEDIAN','SF_VIGOR','SF_DIRECTION')
        result[name]['sources'].update(nature='ohlc' if is_ohlc else 'numeric',
            accepted_types=['ohlc'] if is_ohlc else list(types.BASIC_NUMERIC))
        result[name]['specification']='docs/SF_O12_5C_OSCILLATORS.md'
    return deepcopy(result)


def cost(name,n,p,buffers):
    if name in old.FORMULAS:return old.cost(name,n,p,buffers)
    if name in ('SF_POSITION','AROON'):return n*(6*p['period']+24)
    if name=='CCI':return n*(12*p['period']+24)
    return n*(48+8*input_count(name)+8*len(buffers))


def scratch(name,n,p,buffers):
    # Input staging, kernel input copies and ALL calculated output buffers, not just requested ones.
    count={'SF_POSITION':2,'SF_VIGOR':2,'SF_DIRECTION':3,'SF_DI':3,'SF_MACD':3,'SF_ADX':3,'SF_PAIR':2,'MOMENTUM':3,'AROON':2}.get(name,len(buffers))
    return n*(2*input_count(name)+count+4)+4*p.get('period',1)


def expand(definitions, recipes):
    counter=len(definitions)
    def add(spec):
        nonlocal counter
        while f'SFINT_{counter}' in definitions:counter+=1
        key=f'SFINT_{counter}';counter+=1;definitions[key]=spec;return key
    def inp(node,b='main'):return dict(node=node,buffer=b)
    def ind(spec,name,inputs,p=None):
        return dict(kind='indicator',instrument=spec['instrument'],timeframe=spec['timeframe'],indicator=name,
                    formula=FORMULAS[name],parameters=p or {},inputs=inputs)
    def avg(spec,source,period,method):return inp(add(ind(spec,method,[source],dict(period=period))))
    def ref(i):return dict(kind='series_ref',node=i['node'],buffer=i['buffer'],shift=1)
    def difference(spec,a,b):
        return inp(add(dict(kind='numeric_source',instrument=spec['instrument'],timeframe=spec['timeframe'],
                            expression=dict(kind='sub',args=[ref(a),ref(b)]))),'value')
    for key,spec in list(definitions.items()):
        if spec['kind']!='indicator' or spec['indicator'] not in NEW or spec['indicator'] not in DERIVED:continue
        recipes[key]=deepcopy(spec);name=spec['indicator'];p=spec['parameters'];source=spec['inputs'][0]
        if name=='MACD':
            a=avg(spec,source,p['fast'],p['fast_method']);b=avg(spec,source,p['slow'],p['slow_method'])
            main=difference(spec,a,b);signal=avg(spec,main,p['signal'],p['signal_method'])
            definitions[key]=ind(spec,'SF_MACD',[main,signal])
        elif name in ('STOCHASTIC','WILLIAMS_R'):
            raw=add(ind(spec,'SF_POSITION',[source],dict(period=p['period'])))
            if name=='STOCHASTIC':
                k=avg(spec,inp(raw,'k'),p['k_smooth'],p['k_method']);d=avg(spec,k,p['d_period'],p['d_method'])
                definitions[key]=ind(spec,'SF_PAIR',[k,d])
            else:
                definitions[key]=dict(kind='derived_source',instrument=spec['instrument'],timeframe=spec['timeframe'],expression=ref(inp(raw,'wr')))
        elif name=='TRIX':
            e=source
            for _ in range(3):e=avg(spec,e,p['period'],'EMA')
            definitions[key]=ind(spec,'ROC',[e],dict(period=1,sign_policy=p['sign_policy']))
        elif name=='AWESOME':
            mid=inp(add(ind(spec,'SF_MEDIAN',[source])))
            a=avg(spec,mid,p['fast'],'SMA');b=avg(spec,mid,p['slow'],'SMA')
            definitions[key]=dict(kind='derived_source',instrument=spec['instrument'],timeframe=spec['timeframe'],expression=dict(kind='sub',args=[ref(a),ref(b)]))
        elif name=='RVI':
            raw=add(ind(spec,'SF_VIGOR',[source]))
            num=avg(spec,inp(raw,'numerator'),p['period'],'SMA');den=avg(spec,inp(raw,'denominator'),p['period'],'SMA')
            main=inp(add(ind(spec,'SF_RATIO',[num,den])));signal=inp(add(ind(spec,'SF_WEIGHT4',[main])))
            definitions[key]=ind(spec,'SF_PAIR',[main,signal])
        else:
            raw=add(ind(spec,'SF_DIRECTION',[source]))
            smoothed=[avg(spec,inp(raw,b),p['directional'],p['directional_method']) for b in ('tr','plus','minus')]
            di=add(ind(spec,'SF_DI',smoothed));adx=avg(spec,inp(di,'dx'),p['adx_period'],p['adx_method'])
            definitions[key]=ind(spec,'SF_ADX',[adx,inp(di,'plus_di'),inp(di,'minus_di')])
    return definitions,recipes


def calculate(name,source,p,buffers):
    p=normalize_parameters(name,p,{},internal=True)
    if not isinstance(source,(list,tuple)) or len(source)>100000:raise ValueError('bounded chronological source required')
    if name in DERIVED:raise ValueError('explicit recipe required')
    if name in old.FORMULAS:
        if name in METHODS and p['period']==1:
            if tuple(buffers)!=('main',):raise ValueError('unknown buffer')
            return dict(main=[rounded(v1.number(v)) for v in source]),1
        return old.calculate(name,source,p,buffers)
    available={'SF_POSITION':('k','wr'),'SF_VIGOR':('numerator','denominator'),
               'SF_DIRECTION':('tr','plus','minus'),'SF_DI':('plus_di','minus_di','dx'),
               'SF_MACD':('main','signal','histogram'),'SF_PAIR':('main','signal'),
               'SF_ADX':('main','plus_di','minus_di'),'MOMENTUM':('main','ratio','index100'),
               'AROON':('up','down')}.get(name,('main',))
    if not buffers or any(b not in available for b in buffers):raise ValueError('unknown formula buffer')
    out={b:[None]*len(source) for b in buffers}
    with localcontext() as ctx:
        ctx.prec=128;ctx.rounding=ROUND_HALF_EVEN
        ohlc=name in ('SF_POSITION','SF_MEDIAN','SF_VIGOR','SF_DIRECTION','CCI','AROON')
        if ohlc:
            data=[]
            for row in source:
                r={k:v1.number(row[k]) for k in ('open','high','low','close')}
                if not 0<r['low']<=min(r['open'],r['close'])<=max(r['open'],r['close'])<=r['high']:raise ValueError('invalid OHLC')
                data.append(r)
        elif input_count(name)>1:
            data=[[v1.number(v) for v in row] for row in source]
            if any(len(row)!=input_count(name) for row in data):raise ValueError('input arity')
        else:data=[v1.number(v) for v in source]
        def ratio(a,b,policy='signed_algebraic'):
            if b==0:return Undefined('zero_denominator')
            if policy=='positive' and (a<=0 or b<=0):return Undefined('nonpositive_ratio_source')
            return a/b
        def scale(v,factor,offset=0):return v if isinstance(v,Undefined) else factor*(v-offset)
        for i in range(minimum(name,p)-1,len(data)):
            n=p.get('period',1);x=data[i];vals={}
            if name in ('ROC','MOMENTUM'):
                prev=data[i-n];r=ratio(x,prev,p['sign_policy'])
                if name=='ROC':vals['main']=scale(r,100,1)
                else:
                    vals=dict(main=x-prev,ratio=r,index100=scale(r,100))
                    if p['mode']!='difference':vals['main']=vals[p['mode']]
            elif name=='SF_POSITION':
                w=data[i-n+1:i+1];hi=max(r['high'] for r in w);lo=min(r['low'] for r in w)
                k=scale(ratio(x['close']-lo,hi-lo),100);vals=dict(k=k,wr=k if isinstance(k,Undefined) else k-100)
            elif name=='CCI':
                w=[(r['high']+r['low']+r['close'])/3 for r in data[i-n+1:i+1]];mean=sum(w)/n
                mad=sum(abs(v-mean) for v in w)/n;vals['main']=ratio(w[-1]-mean,Decimal('.015')*mad)
            elif name=='AROON':
                w=data[i-n:i+1];hi=max(r['high'] for r in w);lo=min(r['low'] for r in w)
                up=max(j for j,r in enumerate(w) if r['high']==hi);down=max(j for j,r in enumerate(w) if r['low']==lo)
                vals=dict(up=Decimal(100)*up/n,down=Decimal(100)*down/n)
            elif name=='SF_MEDIAN':vals['main']=(x['high']+x['low'])/2
            elif name=='SF_VIGOR':
                w=data[i-3:i+1];weights=(1,2,2,1)
                vals=dict(numerator=sum(a*(r['close']-r['open']) for a,r in zip(weights,w))/6,
                          denominator=sum(a*(r['high']-r['low']) for a,r in zip(weights,w))/6)
            elif name=='SF_WEIGHT4':vals['main']=sum(a*v for a,v in zip((1,2,2,1),data[i-3:i+1]))/6
            elif name=='SF_DIRECTION':
                prev=data[i-1];up=x['high']-prev['high'];down=prev['low']-x['low']
                vals=dict(tr=max(x['high']-x['low'],abs(x['high']-prev['close']),abs(x['low']-prev['close'])),
                          plus=up if up>down and up>0 else Decimal(0),minus=down if down>up and down>0 else Decimal(0))
            elif name=='SF_DI':
                tr,plus,minus=x
                if min(x)<0:raise ValueError('negative directional components')
                a,b=(100*plus/tr,100*minus/tr) if tr else (Decimal(0),Decimal(0))
                vals=dict(plus_di=a,minus_di=b,dx=100*abs(a-b)/(a+b) if a+b else Decimal(0))
            elif name=='SF_RATIO':vals['main']=ratio(*x)
            elif name=='SF_MACD':vals=dict(main=x[0],signal=x[1],histogram=x[0]-x[1])
            elif name=='SF_PAIR':vals=dict(main=x[0],signal=x[1])
            elif name=='SF_ADX':vals=dict(main=x[0],plus_di=x[1],minus_di=x[2])
            else:raise ValueError('unknown kernel')
            for b in buffers:
                v=vals[b];out[b][i]=v if isinstance(v,Undefined) else rounded(v)
    return out,1
