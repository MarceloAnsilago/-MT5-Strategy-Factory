"""sf-indicators-7: specified causal recurrent variants and unshifted midpoints."""
from copy import deepcopy
from decimal import Decimal,localcontext,ROUND_HALF_EVEN
from . import volume_indicators as old
from .. import expressions as v1,volume_types as types

VERSION='sf-indicators-7'
NEW=dict(PARABOLIC_SAR='factory-sar-two-close-strict-clamp-1',
    SUPERTREND='factory-supertrend-legacy-atr-down-seed-1',
    HILO_ACTIVATOR='factory-hilo-sierra-prior-sma-explicit-seed-1',
    ICHIMOKU_RAW='factory-ichimoku-unshifted-midpoints-1')
PRIVATE=dict(SF_SUPERTREND_BASIC='median-legacy-atr-basic-bands-1',
    SF_SUPERTREND_STATE='supertrend-strict-recurring-bands-down-seed-1',
    SF_HILO_STATE='prior-sma-breakout-line-carry-explicit-seed-1',
    SF_PRICE_MIDPOINT='price-oriented-midpoint-1')
FORMULAS=dict(old.FORMULAS,**NEW,**PRIVATE)
PUBLIC=old.PUBLIC+tuple(NEW)
METHODS=old.METHODS
PERIOD_KEYS=old.PERIOD_KEYS+('tenkan','kijun','span_b')
PARAMETERS=dict(PARABOLIC_SAR=('initial','step','maximum'),SUPERTREND=('period','multiplier'),
    HILO_ACTIVATOR=('period','method','lag','initial_up'),ICHIMOKU_RAW=('tenkan','kijun','span_b'),
    SF_SUPERTREND_BASIC=('multiplier',),SF_SUPERTREND_STATE=(),SF_HILO_STATE=('initial_up',),SF_PRICE_MIDPOINT=())
BUFFERS=dict(PARABOLIC_SAR=dict(main='price',ep='price',af='scalar',up='boolean'),
    SUPERTREND=dict(main='price',upper='price',lower='price',basic_upper='price',basic_lower='price',up='boolean'),
    HILO_ACTIVATOR=dict(main='price',high_mean='price',low_mean='price',up='boolean'),
    ICHIMOKU_RAW={b:'price' for b in ('tenkan','kijun','span_a','span_b','chikou_close')},
    SF_SUPERTREND_BASIC=dict(basic_upper='price',basic_lower='price'),
    SF_SUPERTREND_STATE=dict(main='price',upper='price',lower='price',up='boolean'),
    SF_HILO_STATE=dict(main='price',up='boolean'),SF_PRICE_MIDPOINT=dict(main='price'))
resolve=old.resolve
options=old.options
rounded=old.rounded
Undefined=old.Undefined
Unavailable=old.Unavailable
calculate_sessions=old.calculate_sessions


def proof_number(value):
    return ('true' if value else 'false') if type(value) is bool else old.proof_number(value)


def index_bounds(key):return (1,256) if key in ('tenkan','kijun','span_b') else old.index_bounds(key)


def scalars(value,parameters,*,positive=False,maximum=1):
    if type(value) is dict:
        v1.exact(value,{'parameter'});key=v1.identifier(value['parameter'])
        if key not in parameters or parameters[key]['type']!='scalar' or parameters[key]['instrument'] is not None or 'volume' in parameters[key]:
            raise ValueError('dimensionless unowned scalar parameter required')
        values=[parameters[key]['value'],*parameters[key]['domain']]
    else:values=[value]
    vals=[v1.number(v) for v in values]
    if any((v<=0 if positive else v<0) or v>maximum for v in vals):raise ValueError('scalar factor domain outside bounds')
    return vals


def normalize_parameters(name,p,parameters,*,internal=False):
    if name not in PARAMETERS:return old.normalize_parameters(name,p,parameters,internal=internal)
    if name in PRIVATE and not internal:raise ValueError('private recurrent formula')
    v1.exact(p,set(PARAMETERS[name]));p=deepcopy(p)
    if name=='PARABOLIC_SAR':
        vals={key:scalars(p[key],parameters,positive=True) for key in p}
        if max(vals['initial'])>min(vals['maximum']) or max(vals['step'])>min(vals['maximum']):
            raise ValueError('all initial/step domains must not exceed maximum domain')
    for key in ('period','tenkan','kijun','span_b'):
        if key in p:options(p[key],parameters,2 if key=='period' else 1,500 if key=='period' else 256,internal=internal)
    if 'multiplier' in p:scalars(p['multiplier'],parameters,maximum=100)
    if 'method' in p and (type(p['method']) is not str or p['method']!='SMA'):raise ValueError('HiLo variant permits SMA only')
    if 'lag' in p and (type(p['lag']) is not int or p['lag']!=1):raise ValueError('HiLo variant requires previous averages (lag=1)')
    if 'initial_up' in p and type(p['initial_up']) is not bool:raise ValueError('explicit boolean initial HiLo regime required')
    for key in ('initial','step','maximum','multiplier'):
        if key in p and type(p[key]) is not dict:p[key]=str(v1.number(p[key]))
    return p


def input_count(name):
    return 3 if name in ('HILO_ACTIVATOR','ICHIMOKU_RAW','SF_SUPERTREND_STATE','SF_HILO_STATE') else 2 if name in ('SF_SUPERTREND_BASIC','SF_PRICE_MIDPOINT') else 1 if name in NEW else old.input_count(name)


def output_types(name,sources,instrument,parameters=None):
    if name not in PARAMETERS:return old.output_types(name,sources,instrument,parameters)
    if len(sources)!=input_count(name):raise ValueError('recurrent source arity')
    if name in ('PARABOLIC_SAR','SUPERTREND'):
        if sources!=[None]:raise ValueError('actual closed OHLC required')
    elif name=='SF_SUPERTREND_STATE':
        if sources[0] is not None or any(s is None or s.kind!='price' or s.volume is not None for s in sources[1:]):raise ValueError('OHLC and untagged price bands required')
    else:
        expected=['price','distance'] if name=='SF_SUPERTREND_BASIC' else ['price']*len(sources)
        if any(s is None or s.kind!=kind or s.volume is not None for s,kind in zip(sources,expected)):
            raise ValueError('unweighted instrument price/distance inputs required')
    return {b:types.ValueType(kind,instrument) for b,kind in BUFFERS[name].items()}


def minimum(name,p):
    if name=='PARABOLIC_SAR':return 2
    if name in PRIVATE:return 1
    if name in NEW:raise ValueError('expanded recipe required for history')
    return old.minimum(name,p)


def registry():
    result=old.registry()
    for r in result.values():r['registry']=VERSION
    for name in PARAMETERS:
        parameters={}
        for key in PARAMETERS[name]:
            parameters[key]=(dict(type='scalar',minimum=0,exclusive_minimum=True,maximum=1,domain_validation='all initial/step <= all maximum') if key in ('initial','step','maximum') else
                dict(type='scalar',minimum=0,maximum=100) if key=='multiplier' else
                dict(type='closed_enum',domain=['SMA']) if key=='method' else
                dict(type='integer',domain=[1]) if key=='lag' else dict(type='boolean',explicit=True) if key=='initial_up' else
                dict(type='integer',minimum=2 if key=='period' else 1,maximum=500 if key=='period' else 256))
        result[name]=dict(identity=name,registry=VERSION,formula_version=FORMULAS[name],public=name in NEW,
            parameters=parameters,sources=dict(count=input_count(name),nature='actual_OHLC' if name in ('PARABOLIC_SAR','SUPERTREND') else 'explicit_typed_recipe_inputs',
                accepted_types=['ohlc'] if name in ('PARABOLIC_SAR','SUPERTREND') else ['price','distance'] if name=='SF_SUPERTREND_BASIC' else ['ohlc','price'] if name=='SF_SUPERTREND_STATE' else ['price']),
            buffers={b:dict(identity=b,typing=t,context='same_instrument_timeframe_closed',availability='expanded ancestry; common recurrence or explicit per-buffer forwarding') for b,t in BUFFERS[name].items()},
            seed={'PARABOLIC_SAR':'two closes, equality up; two-bar lows/highs; initial AF',
                'SUPERTREND':'first complete legacy ATR: final=basic, down, main=upper',
                'HILO_ACTIVATOR':'explicit initial_up with previous SMA, breakout overrides; neutral holds prior line',
                'ICHIMOKU_RAW':'first complete independent windows, no display displacement'}.get(name,'specified parent recurrence/complete dependency'),
            history='2' if name=='PARABOLIC_SAR' else 'expanded Graph Buffer.minimum',
            warmup='minimum, not convergence',convergence=None,
            origin_policy='first closed source observation in audited coverage; local mathematical state, not operational state',
            gap_policy='strict source prefix blocking; no reset across gaps; continuous across valid sessions',
            precision=dict(work=128,output=34,rounding='ROUND_HALF_EVEN',magnitude='1e30',legacy_ATR='unchanged float/Wilder'),
            native_status='not_validated',specification='docs/SF_O12_5F_2_RECURRENT.md',
            cost='cost() plus expanded dependencies; all internal state outputs counted')
    return deepcopy(result)


def cost(name,n,p,buffers):
    if name in PARAMETERS:return n*(128 if name in ('PARABOLIC_SAR','SF_SUPERTREND_STATE','SF_HILO_STATE') else 48)
    return old.cost(name,n,p,buffers)


def scratch(name,n,p,buffers):
    if name in PARAMETERS:return n*(2*input_count(name)+len(BUFFERS[name])+8)
    return old.scratch(name,n,p,buffers)


def expand(definitions,recipes):
    counter=len(definitions)
    def add(spec):
        nonlocal counter
        while f'SFINT_{counter}' in definitions:counter+=1
        key=f'SFINT_{counter}';counter+=1;definitions[key]=spec;return key
    def inp(node,buffer='main'):return dict(node=node,buffer=buffer)
    def ref(i,shift=1):return dict(kind='series_ref',**i,shift=shift)
    def ind(s,n,inputs,p=None):return dict(kind='indicator',instrument=s['instrument'],timeframe=s['timeframe'],indicator=n,formula=FORMULAS[n],parameters=p or {},inputs=inputs)
    def numeric(s,expr):return inp(add(dict(kind='numeric_source',instrument=s['instrument'],timeframe=s['timeframe'],expression=expr)),'value')
    def alias(s,outputs):return dict(kind='buffer_alias',instrument=s['instrument'],timeframe=s['timeframe'],outputs=outputs)
    def price(s,series):return dict(kind='price_ref',instrument=s['instrument'],timeframe=s['timeframe'],series=series,shift=1,mode='closed')
    def op(k,*args):return dict(kind=k,args=list(args))
    for key,s in sorted(list(definitions.items())):
        if s['kind']!='indicator' or s['indicator'] not in NEW or s['indicator']=='PARABOLIC_SAR':continue
        name=s['indicator'];p=s['parameters'];inputs=s['inputs'];recipes[key]=deepcopy(s)
        if name=='SUPERTREND':
            atr=inp(add(ind(s,'ATR',inputs,dict(period=p['period']))))
            median=numeric(s,op('add',price(s,'low'),op('div',op('sub',price(s,'high'),price(s,'low')),dict(kind='constant',type='scalar',instrument=None,value=2))))
            basic=add(ind(s,'SF_SUPERTREND_BASIC',[median,atr],dict(multiplier=p['multiplier'])))
            state=add(ind(s,'SF_SUPERTREND_STATE',[inputs[0],inp(basic,'basic_upper'),inp(basic,'basic_lower')]))
            definitions[key]=alias(s,dict(**{b:inp(state,b) for b in ('main','upper','lower','up')},**{b:inp(basic,b) for b in ('basic_upper','basic_lower')}))
        elif name=='HILO_ACTIVATOR':
            means=[inp(add(ind(s,'SMA',[i],dict(period=p['period'])))) for i in inputs[:2]]
            previous=[numeric(s,ref(i,2)) for i in means]
            state=add(ind(s,'SF_HILO_STATE',[inputs[2],*previous],dict(initial_up=p['initial_up'])))
            definitions[key]=alias(s,dict(main=inp(state),up=inp(state,'up'),high_mean=means[0],low_mean=means[1]))
        else:
            mids={}
            for b,param in [('tenkan','tenkan'),('kijun','kijun'),('span_b','span_b')]:
                extrema=[numeric(s,dict(kind=operation,instrument=s['instrument'],timeframe=s['timeframe'],period=p[param],offset=0,series=ref(i))) for operation,i in zip(('highest','lowest'),inputs[:2])]
                mids[b]=inp(add(ind(s,'SF_DONCHIAN',extrema)),'middle')
            span=inp(add(ind(s,'SF_PRICE_MIDPOINT',[mids['tenkan'],mids['kijun']])))
            definitions[key]=alias(s,dict(**mids,span_a=span,chikou_close=inputs[2]))
    return definitions,recipes


def calculate(name,source,p,buffers):
    if name not in PARAMETERS:return old.calculate(name,source,p,buffers)
    if name in NEW and name!='PARABOLIC_SAR':raise ValueError('expanded recurrent recipe required')
    p=normalize_parameters(name,p,{},internal=True)
    if not isinstance(source,(tuple,list)) or len(source)>100000:raise ValueError('bounded chronological input required')
    if not buffers or any(b not in BUFFERS[name] for b in buffers):raise ValueError('unknown recurrent buffer')
    out={b:[None]*len(source) for b in buffers}
    with localcontext() as ctx:
        ctx.prec=128;ctx.rounding=ROUND_HALF_EVEN
        rows=[]
        if name in ('PARABOLIC_SAR','SF_SUPERTREND_STATE'):
            for value in source:
                raw=value if name=='PARABOLIC_SAR' else value[0]
                row={k:v1.number(raw[k]) for k in ('open','high','low','close')}
                if not 0<row['low']<=min(row['open'],row['close'])<=max(row['open'],row['close'])<=row['high']:raise ValueError('invalid recurrent OHLC')
                rows.append(row)
        up=None;sar=ep=af=upper=lower=line=None
        for i,value in enumerate(source):
            if name=='PARABOLIC_SAR':
                if i==0:continue
                row=rows[i]
                if i==1:
                    up=row['close']>=rows[0]['close'];sar=(min if up else max)(r['low' if up else 'high'] for r in rows[:2]);ep=(max if up else min)(r['high' if up else 'low'] for r in rows[:2]);af=v1.number(p['initial'])
                else:
                    candidate=sar+af*(ep-sar)
                    candidate=(min if up else max)(candidate,rows[i-1]['low' if up else 'high'],rows[i-2]['low' if up else 'high'])
                    reverse=row['low']<candidate if up else row['high']>candidate
                    if reverse:
                        up=not up;sar=ep;ep=row['high' if up else 'low'];af=v1.number(p['initial'])
                    else:
                        sar=candidate;extreme=row['high' if up else 'low']
                        if extreme>ep if up else extreme<ep:ep=extreme;af=min(v1.number(p['maximum']),af+v1.number(p['step']))
                vals=dict(main=sar,ep=ep,af=af,up=up)
            elif name=='SF_SUPERTREND_BASIC':
                median,atr=map(v1.number,value)
                if atr<0:raise ValueError('negative ATR')
                spread=v1.number(p['multiplier'])*atr;vals=dict(basic_upper=median+spread,basic_lower=median-spread)
            elif name=='SF_SUPERTREND_STATE':
                row=rows[i];basic_upper,basic_lower=map(v1.number,value[1:])
                if basic_upper<basic_lower:raise ValueError('inverted basic bands')
                if i==0:upper=basic_upper;lower=basic_lower;up=False
                else:
                    prev=rows[i-1]['close']
                    upper=basic_upper if basic_upper<upper or prev>upper else upper
                    lower=basic_lower if basic_lower>lower or prev<lower else lower
                    up=not row['close']<lower if up else row['close']>upper
                vals=dict(main=lower if up else upper,upper=upper,lower=lower,up=up)
            elif name=='SF_HILO_STATE':
                close,high,low=map(v1.number,value)
                if high<low:raise ValueError('inverted HiLo averages')
                if i==0:up=p['initial_up'];line=low if up else high
                if close>high:up=True;line=low
                elif close<low:up=False;line=high
                vals=dict(main=line,up=up)
            else:
                a,b=map(v1.number,value);vals=dict(main=a+(b-a)/2)
            for b in buffers:out[b][i]=vals[b] if type(vals[b]) is bool else rounded(vals[b])
    return out,1
