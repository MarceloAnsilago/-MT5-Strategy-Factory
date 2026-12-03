"""sf-indicators-6 volume recipes: explicit provenance, origins and tick-proxy policy."""
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal,localcontext,ROUND_HALF_EVEN
from . import volatility_indicators as old
from .. import expressions as v1,volume_types as types
from .causal_dataset import timestamp

VERSION='sf-indicators-6'
NEW=dict(OBV='obv-origin-delta-sign-1',VWAP='candle-vwap-explicit-reset-1',RVOL='window-relative-volume-1',
         MFI='typical-price-classified-flow-1',ACCUMULATION_DISTRIBUTION='ad-origin-range-undefined-1',
         CMF='chaikin-window-flow-ratio-1',FORCE_INDEX='force-distance-volume-smoothed-1',CHAIKIN_OSCILLATOR='chaikin-origin-ema-difference-1')
PRIVATE=dict(SF_SIGNED_VOLUME='close-direction-volume-1',SF_MONEY_FLOW='range-position-signed-volume-1',
             SF_MFI_FLOW='typical-price-directional-products-1',SF_FORCE='close-delta-volume-1',
             SF_VWAP_RATIO='price-quantity-sums-ratio-1',SF_VOLUME_RATIO='compatible-volume-ratio-1',
             SF_MFI_RATIO='classified-flow-normalization-1',SF_SESSION_SUM='calendar-session-prefix-sum-1')
FORMULAS=dict(old.FORMULAS,**NEW,**PRIVATE)
PUBLIC=old.PUBLIC+tuple(NEW)
METHODS=old.METHODS
PERIOD_KEYS=old.PERIOD_KEYS
index_bounds=old.index_bounds
resolve=old.resolve
options=old.options
rounded=old.rounded
proof_number=old.proof_number
Undefined=old.Undefined
POLICIES=('real_quantity','tick_proxy')
PARAMETERS={'OBV':('origin','volume_policy'),'VWAP':('mode','origin','period','volume_policy'),
    'RVOL':('period','method','reference','volume_policy'),'MFI':('period','volume_policy'),
    'ACCUMULATION_DISTRIBUTION':('origin','volume_policy'),'CMF':('period','volume_policy'),
    'FORCE_INDEX':('period','method','volume_policy'),'CHAIKIN_OSCILLATOR':('origin','fast','slow','volume_policy'),
    'SF_SIGNED_VOLUME':('volume_policy',),'SF_MONEY_FLOW':('volume_policy',),'SF_MFI_FLOW':('volume_policy',),
    'SF_FORCE':('volume_policy',),'SF_VWAP_RATIO':('volume_policy',),'SF_VOLUME_RATIO':('volume_policy',),
    'SF_MFI_RATIO':('volume_policy',),'SF_SESSION_SUM':()}


@dataclass(frozen=True)
class Unavailable:
    reason:str


def normalize_parameters(name,p,parameters,*,internal=False):
    if name not in PARAMETERS:return old.normalize_parameters(name,p,parameters,internal=internal)
    if name in PRIVATE and not internal:raise ValueError('private volume kernel')
    v1.exact(p,set(PARAMETERS[name]));p=deepcopy(p)
    if 'volume_policy' in p and (type(p['volume_policy']) is not str or p['volume_policy'] not in POLICIES):raise ValueError('explicit real quantity or tick proxy policy required')
    if 'method' in p and (type(p['method']) is not str or p['method'] not in METHODS):raise ValueError('unknown closed smoothing method')
    if name=='VWAP':
        if type(p['mode']) is not str or p['mode'] not in ('session','origin','rolling'):raise ValueError('VWAP reset mode')
        if p['mode']=='origin':
            p['origin']=timestamp(p['origin']).isoformat()
            if p['period'] is not None:raise ValueError('origin VWAP has no rolling period')
        elif p['mode']=='rolling':
            options(p['period'],parameters,1,500)
            if p['origin'] is not None:raise ValueError('rolling VWAP has no origin')
        elif p['period'] is not None or p['origin'] is not None:raise ValueError('session VWAP has calendar origin only')
    else:
        if 'origin' in p:p['origin']=timestamp(p['origin']).isoformat()
        if 'period' in p:options(p['period'],parameters,1,500)
    if 'reference' in p and (type(p['reference']) is not str or p['reference'] not in ('including','excluding')):raise ValueError('RVOL reference inclusion required')
    if name=='CHAIKIN_OSCILLATOR':
        fast=options(p['fast'],parameters,1,500);slow=options(p['slow'],parameters,2,500)
        if max(fast)>=min(slow):raise ValueError('all fast domains must be below all slow domains')
    return p


def input_count(name):
    return 1 if name in ('RVOL','SF_SESSION_SUM') else 2 if name in NEW or name in PRIVATE else old.input_count(name)


def policy_check(t,p):
    volume=getattr(t,'volume',None)
    if volume is None:raise ValueError('explicit volume provenance required')
    expected='tick_count' if p['volume_policy']=='tick_proxy' else 'traded_quantity'
    if volume.nature!=expected:raise ValueError('volume policy/source mismatch; no automatic substitution')


def output_types(name,sources,instrument,parameters=None):
    numeric=[s for s in sources if s is not None]
    volume=types.tag(*numeric)
    if name in PRIVATE:
        if len(sources)!=input_count(name):raise ValueError('volume kernel source arity')
        if name=='SF_SESSION_SUM':return dict(main=types.ValueType(types.sum_kind(sources[0].kind),instrument,volume))
        policy_check(numeric[-1],parameters)
        if name in ('SF_SIGNED_VOLUME','SF_FORCE'):
            if sources[0] is None or sources[0].kind!='price' or sources[1].kind!='volume':raise ValueError('price and raw volume required')
            kind='signed_volume' if name=='SF_SIGNED_VOLUME' else 'distance_volume'
            return dict(main=types.ValueType(kind,instrument,volume))
        if name in ('SF_MONEY_FLOW','SF_MFI_FLOW'):
            if sources[0] is not None or sources[1].kind!='volume':raise ValueError('actual OHLC and raw volume required')
            return {b:types.ValueType('price_volume' if name=='SF_MFI_FLOW' else 'signed_volume',instrument,volume) for b in (('positive','negative') if name=='SF_MFI_FLOW' else ('main',))}
        if name=='SF_VWAP_RATIO':
            if [s.kind for s in sources]!=['price_volume_sum','volume_sum']:raise ValueError('VWAP requires price-volume and volume sums')
            kind='price'
        elif name=='SF_MFI_RATIO':
            if any(s.kind!='price_volume_sum' for s in sources):raise ValueError('MFI requires compatible classified product sums')
            kind='scalar'
        else:
            if any(s.kind not in ('volume','volume_sum','signed_volume_sum') for s in sources):raise ValueError('compatible volume ratio required')
            kind='scalar'
        return dict(main=types.ValueType(kind,instrument,volume))
    if len(sources)==1 and sources[0] is not None and sources[0].kind in types.VOLUME_KINDS:
        source=sources[0];kind=source.kind
        if name in METHODS:result=kind
        elif name in ('SUM','CUMSUM'):result=types.sum_kind(kind)
        elif name in ('VAR','STDDEV','ZSCORE','SF_OLS','SLOPE'):
            if kind not in ('volume','signed_volume','volume_sum','signed_volume_sum'):raise ValueError('unsupported dispersion/rate of product or squared quantity')
            result='volume_squared' if name=='VAR' else 'volume' if name=='STDDEV' else 'scalar' if name=='ZSCORE' else 'volume_per_bar'
        else:raise ValueError('indicator not admitted for volume quantity role')
        if name=='SF_OLS':
            fit='signed_volume_sum' if kind in ('volume_sum','signed_volume_sum') else 'signed_volume'
            return {b:types.ValueType(k,instrument,volume) for b,k in dict(fitted=fit,slope='volume_per_bar',intercept=fit,r2='scalar',sse='volume_squared').items()}
        return dict(main=types.ValueType(result,instrument,volume))
    result=old.output_types(name,sources,instrument,parameters)
    return {b:types.ValueType(t.kind,t.instrument,volume) for b,t in result.items()}


def minimum(name,p):
    if name in ('SF_SIGNED_VOLUME','SF_MFI_FLOW','SF_FORCE'):return 2
    if name in PRIVATE:return 1
    return old.minimum(name,p)


def registry():
    result=old.registry()
    for desc in result.values():desc['registry']=VERSION
    for name in METHODS+('SUM','CUMSUM','VAR','STDDEV','ZSCORE','SLOPE','LINEAR_REGRESSION'):
        admitted=list(types.VOLUME_KINDS) if name in METHODS+('SUM','CUMSUM') else ['volume','signed_volume','volume_sum','signed_volume_sum']
        result[name]['sources']['accepted_types']=list(dict.fromkeys(result[name]['sources'].get('accepted_types',[])+admitted))
        result[name]['volume_typing']='preserve nature/unit/provenance; sf-types-3 output_types'
    for name in sorted(NEW.keys()|PRIVATE.keys()):
        buffers=('positive','negative') if name=='SF_MFI_FLOW' else ('main','raw') if name=='FORCE_INDEX' else ('main',)
        result[name]=dict(identity=name,registry=VERSION,formula_version=FORMULAS[name],public=name in NEW,
            parameters={key:dict(contract='normalize_parameters',explicit=True) for key in PARAMETERS[name]},
            sources=dict(count=input_count(name),nature='explicit_volume_provenance_and_price_or_OHLC'),
            buffers={b:dict(identity=b,typing='sf-types-3',availability='per-buffer DAG dependency') for b in buffers},
            seed='explicit origin zero-before-origin or explicit calendar session; complete smoothing window',
            history='expanded ancestry + local minimum - 1',warmup='minimum; not convergence',convergence=None,
            gap_policy='block without fill or automatic recovery',native_status='not_validated',
            specification='docs/SF_O12_5E_VOLUME.md',cost='cost() plus each expanded dependency')
    return deepcopy(result)


def cost(name,n,p,buffers):return n*(80+16*len(buffers)) if name in PRIVATE else old.cost(name,n,p,buffers)

def scratch(name,n,p,buffers):return n*(8+len(buffers)*2) if name in PRIVATE else old.scratch(name,n,p,buffers)


def expand(definitions,recipes):
    counter=len(definitions)
    def add(spec):
        nonlocal counter
        while f'SFINT_{counter}' in definitions:counter+=1
        key=f'SFINT_{counter}';counter+=1;definitions[key]=spec;return key
    def inp(node,buffer='main'):return dict(node=node,buffer=buffer)
    def ind(spec,name,inputs,p=None):return dict(kind='indicator',instrument=spec['instrument'],timeframe=spec['timeframe'],indicator=name,formula=FORMULAS[name],parameters=p or {},inputs=inputs)
    def ref(source,shift=1):return dict(kind='series_ref',**source,shift=shift)
    def numeric(spec,expression):return inp(add(dict(kind='numeric_source',instrument=spec['instrument'],timeframe=spec['timeframe'],expression=expression)),'value')
    def alias(spec,outputs):return dict(kind='buffer_alias',instrument=spec['instrument'],timeframe=spec['timeframe'],outputs=outputs)
    def mean(spec,source,period,method):return inp(add(ind(spec,method,[source],dict(period=period))))
    def cumulative(spec,source,origin):return inp(add(ind(spec,'CUMSUM',[source],dict(origin=origin))))
    for key,spec in sorted(list(definitions.items())):
        if spec['kind']!='indicator' or spec['indicator'] not in NEW:continue
        recipes[key]=deepcopy(spec);name=spec['indicator'];p=spec['parameters'];inputs=spec['inputs'];policy=dict(volume_policy=p['volume_policy'])
        if name=='OBV':
            delta=inp(add(ind(spec,'SF_SIGNED_VOLUME',inputs,policy)));result=cumulative(spec,delta,p['origin'])
        elif name in ('ACCUMULATION_DISTRIBUTION','CMF','CHAIKIN_OSCILLATOR'):
            flow=inp(add(ind(spec,'SF_MONEY_FLOW',inputs,policy)))
            if name=='CMF':
                numerator=inp(add(ind(spec,'SUM',[flow],dict(period=p['period']))));denominator=inp(add(ind(spec,'SUM',[inputs[1]],dict(period=p['period']))))
                result=inp(add(ind(spec,'SF_VOLUME_RATIO',[numerator,denominator],policy)))
            else:
                ad=cumulative(spec,flow,p['origin'])
                if name=='ACCUMULATION_DISTRIBUTION':result=ad
                else:
                    fast=mean(spec,ad,p['fast'],'EMA');slow=mean(spec,ad,p['slow'],'EMA')
                    result=numeric(spec,dict(kind='sub',args=[ref(fast),ref(slow)]))
        elif name=='FORCE_INDEX':
            raw=inp(add(ind(spec,'SF_FORCE',inputs,policy)));smooth=mean(spec,raw,p['period'],p['method'])
            definitions[key]=alias(spec,dict(main=smooth,raw=raw));continue
        elif name=='MFI':
            flow=add(ind(spec,'SF_MFI_FLOW',inputs,policy))
            pos=inp(add(ind(spec,'SUM',[inp(flow,'positive')],dict(period=p['period']))));neg=inp(add(ind(spec,'SUM',[inp(flow,'negative')],dict(period=p['period']))))
            result=inp(add(ind(spec,'SF_MFI_RATIO',[pos,neg],policy)))
        elif name=='RVOL':
            average=mean(spec,inputs[0],p['period'],p['method'])
            if p['reference']=='excluding':average=numeric(spec,ref(average,2))
            result=inp(add(ind(spec,'SF_VOLUME_RATIO',[inputs[0],average],policy)))
        else:
            product=numeric(spec,dict(kind='mul',args=[ref(inputs[0]),ref(inputs[1])]))
            if p['mode']=='origin':numerator=cumulative(spec,product,p['origin']);denominator=cumulative(spec,inputs[1],p['origin'])
            elif p['mode']=='session':
                numerator=inp(add(ind(spec,'SF_SESSION_SUM',[product])));denominator=inp(add(ind(spec,'SF_SESSION_SUM',[inputs[1]])))
            else:
                numerator=inp(add(ind(spec,'SUM',[product],dict(period=p['period']))));denominator=inp(add(ind(spec,'SUM',[inputs[1]],dict(period=p['period']))))
            result=inp(add(ind(spec,'SF_VWAP_RATIO',[numerator,denominator],policy)))
        definitions[key]=alias(spec,dict(main=result))
    return definitions,recipes


def calculate_sessions(source,groups,buffers):
    if tuple(buffers)!=('main',):raise ValueError('session sum buffer')
    out=[];last=None;total=Decimal(0)
    with localcontext() as ctx:
        ctx.prec=128;ctx.rounding=ROUND_HALF_EVEN
        for value,(group,complete) in zip(source,groups):
            if group!=last:total=Decimal(0);last=group
            if group is None or not complete:out.append(Unavailable('insufficient_history' if group else 'session_context_unavailable'));continue
            total+=v1.number(value);out.append(rounded(total))
    return dict(main=out),1


def calculate(name,source,p,buffers):
    if name not in PRIVATE:return old.calculate(name,source,p,buffers)
    if name=='SF_SESSION_SUM':raise ValueError('explicit calendar grouping required')
    p=normalize_parameters(name,p,{},internal=True)
    if not isinstance(source,(list,tuple)) or len(source)>100000:raise ValueError('bounded chronological vector required')
    available=registry()[name]['buffers']
    if not buffers or any(b not in available for b in buffers):raise ValueError('unknown volume buffer')
    out={b:[None]*len(source) for b in buffers}
    with localcontext() as ctx:
        ctx.prec=128;ctx.rounding=ROUND_HALF_EVEN
        ohlc=name in ('SF_MONEY_FLOW','SF_MFI_FLOW')
        data=[]
        for pair in source:
            if len(pair)!=2:raise ValueError('volume kernel input arity')
            a,b=pair
            if ohlc:
                a={k:v1.number(a[k]) for k in ('open','high','low','close')}
                if not 0<a['low']<=min(a['open'],a['close'])<=max(a['open'],a['close'])<=a['high']:raise ValueError('invalid OHLC')
            else:a=v1.number(a)
            b=v1.number(b)
            if b<0 and name not in ('SF_VOLUME_RATIO',):raise ValueError('negative raw volume or classified flow')
            data.append((a,b))
        for i in range(minimum(name,p)-1,len(data)):
            a,b=data[i];vals={}
            if name=='SF_SIGNED_VOLUME':
                prev=data[i-1][0];vals['main']=b if a>prev else -b if a<prev else Decimal(0)
            elif name=='SF_FORCE':vals['main']=(a-data[i-1][0])*b
            elif name=='SF_MONEY_FLOW':
                width=a['high']-a['low'];vals['main']=((a['close']-a['low'])-(a['high']-a['close']))/width*b if width else Undefined('zero_money_flow_range')
            elif name=='SF_MFI_FLOW':
                typical=(a['high']+a['low']+a['close'])/3;prev=data[i-1][0];before=(prev['high']+prev['low']+prev['close'])/3
                flow=typical*b;vals=dict(positive=flow if typical>before else Decimal(0),negative=flow if typical<before else Decimal(0))
            elif name in ('SF_VWAP_RATIO','SF_VOLUME_RATIO'):vals['main']=a/b if b else Undefined('zero_volume_denominator')
            elif name=='SF_MFI_RATIO':
                if a<0 or b<0:raise ValueError('negative classified flow')
                vals['main']=100*a/(a+b) if a+b else Undefined('no_classified_money_flow')
            for buf in buffers:
                value=vals[buf];out[buf][i]=value if isinstance(value,Undefined) else rounded(value)
    return out,1
