"""sf-indicators-5: explicit volatility recipes, no platform equivalence or trading state."""
from copy import deepcopy
from decimal import Decimal,localcontext,ROUND_HALF_EVEN
from . import oscillator_indicators as old
from .. import expressions as v1,expressions_v2 as v2,statistical_types as types

VERSION='sf-indicators-5'
NEW=dict(BOLLINGER='bollinger-mean-arithmetic-dispersion-1',BOLLINGER_PERCENT_B='bollinger-position-100-1',
         BOLLINGER_BANDWIDTH='bollinger-width-positive-center-1',DONCHIAN='donchian-closed-offset-1',
         KELTNER='keltner-legacy-atr-independent-1',ENVELOPES='envelopes-positive-mean-percent-1',
         TRUE_RANGE='true-range-previous-close-required-1',REGRESSION_CHANNEL='ols-residual-channel-1',
         HISTORICAL_VOLATILITY='return-volatility-unannualized-1')
PRIVATE=dict(SF_BANDS='center-plus-minus-spread-1',SF_PERCENT_B='position-within-bands-100-1',
             SF_BANDWIDTH='width-normalizations-positive-center-1',SF_DONCHIAN='extrema-midpoint-width-1',
             SF_ENVELOPES='positive-center-relative-bands-1',SF_OLS='legacy-ols-plus-centered-residual-sse-1',
             SF_RESIDUAL_SD='residual-sse-divisor-1',SF_RETURNS='strict-positive-one-bar-returns-1')
FORMULAS=dict(old.FORMULAS,**NEW,**PRIVATE)
PUBLIC=old.PUBLIC+tuple(NEW)
METHODS=old.METHODS
PERIOD_KEYS=old.PERIOD_KEYS+('mean_period','atr_period','offset','residual_ddof')
Undefined=old.Undefined
resolve=old.resolve
options=old.options
rounded=old.rounded
proof_number=old.proof_number
BOLL_PARAMS=('period','multiplier','mean_method','dispersion')
PARAMETERS={**{n:BOLL_PARAMS for n in ('BOLLINGER','BOLLINGER_PERCENT_B','BOLLINGER_BANDWIDTH')},
    'DONCHIAN':('period','offset'),'KELTNER':('mean_period','atr_period','multiplier','mean_method'),
    'ENVELOPES':('period','mean_method','deviation'),'TRUE_RANGE':(),
    'REGRESSION_CHANNEL':('period','multiplier','residual_ddof'),
    'HISTORICAL_VOLATILITY':('period','return_method','ddof'),
    'SF_BANDS':('multiplier',),'SF_PERCENT_B':(),'SF_BANDWIDTH':(),'SF_DONCHIAN':(),
    'SF_ENVELOPES':('deviation',),'SF_OLS':('period',),'SF_RESIDUAL_SD':('period','residual_ddof'),
    'SF_RETURNS':('return_method',)}


def index_bounds(key):
    return (0,10000) if key=='offset' else (0,2) if key=='residual_ddof' else (1,500)


def scalar_values(value,parameters,low,high,*,percent=False):
    if type(value) is dict:
        v1.exact(value,{'parameter'});name=v1.identifier(value['parameter'])
        if name not in parameters or parameters[name]['type'] not in (('scalar','integer','percent') if percent else ('scalar','integer')):
            raise ValueError('dimensionless coefficient parameter required')
        values=[parameters[name]['value'],*parameters[name]['domain']]
    else:values=[value]
    checked=[v1.number(v) for v in values]
    if any(not Decimal(str(low))<=v<=Decimal(str(high)) for v in checked):raise ValueError('coefficient domain outside explicit bounds')
    return checked


def normalize_parameters(name,p,parameters,*,internal=False):
    if name not in NEW and name not in PRIVATE:return old.normalize_parameters(name,p,parameters,internal=internal)
    if name in PRIVATE and not internal:raise ValueError('private formula')
    v1.exact(p,set(PARAMETERS[name]));p=deepcopy(p)
    for key,value in p.items():
        if key in PERIOD_KEYS or key=='ddof':
            low,high=(0,1) if key=='ddof' else (0,2) if key=='residual_ddof' else (0,10000) if key=='offset' else (1,256) if name=='DONCHIAN' else (1,500) if key=='mean_period' or name=='ENVELOPES' else (2,500)
            vals=options(value,parameters,low,high,internal=internal)
            if key=='residual_ddof' and any(v not in (0,2) for v in vals):raise ValueError('residual ddof must be 0 or 2')
        elif key in ('multiplier','deviation'):
            scalar_values(value,parameters,0,100 if key=='multiplier' else 99,percent=key=='deviation')
            if type(value) is not dict:p[key]=v2._text(value)
        elif key=='mean_method':
            if type(value) is not str or value not in METHODS:raise ValueError('unknown mean method')
        elif key=='dispersion':
            if type(value) is not str or value not in ('population','sample'):raise ValueError('unknown arithmetic-centered dispersion')
        elif key=='return_method':
            if type(value) is not str or value not in ('simple','log'):raise ValueError('unknown return method')
    if 'residual_ddof' in p and min(options(p['period'],parameters,2,500))<=max(options(p['residual_ddof'],parameters,0,2)):
        raise ValueError('every period domain must exceed every residual ddof')
    return p


def input_count(name):
    return {'DONCHIAN':2,'KELTNER':2,'SF_BANDS':2,'SF_PERCENT_B':3,'SF_BANDWIDTH':2,'SF_DONCHIAN':2}.get(name,old.input_count(name))


def output_types(name,sources,instrument,parameters=None):
    if name not in PRIVATE:return old.output_types(name,sources,instrument,parameters)
    if len(sources)!=input_count(name) or any(t is None for t in sources):raise ValueError('typed numeric sources required')
    source=sources[0];kind=types.promoted(source.kind)
    if name in ('SF_OLS','SF_RETURNS','SF_ENVELOPES','SF_DONCHIAN'):
        if name=='SF_OLS':
            result=old.output_types('LINEAR_REGRESSION',sources,instrument)
            if source.kind not in types.BASIC_NUMERIC+('price_sum',):raise ValueError('OLS numeric source')
            return dict(result,sse=types.ValueType(types.variance_kind(source.kind),instrument))
        if any(t.kind!='price' for t in sources):raise ValueError('price level source required')
    if name=='SF_BANDS':
        if source.kind not in types.BASIC_NUMERIC:raise ValueError('basic numeric center required')
        width=types.arithmetic('sub',source,source)
        if types.arithmetic('add',source,sources[1]).kind!=kind or sources[1].kind!=width.kind:raise ValueError('incompatible spread units')
    elif name=='SF_PERCENT_B':
        types.compatible(sources[0],sources[1]);types.compatible(sources[1],sources[2])
        return dict(main=types.ValueType('scalar',instrument))
    elif name=='SF_BANDWIDTH':
        if sources[1].kind!=types.arithmetic('sub',source,source).kind:raise ValueError('width units')
        return {b:types.ValueType(k,instrument) for b,k in dict(width=sources[1].kind,ratio='scalar',normalized='percent').items()}
    elif name=='SF_RESIDUAL_SD':
        mapping={'price_squared':'distance','scalar_squared':'scalar','percent_squared':'percent','points_squared':'points','ticks_squared':'ticks'}
        if source.kind not in mapping:raise ValueError('residual squared source required')
        return dict(main=types.ValueType(mapping[source.kind],instrument))
    elif name=='SF_RETURNS':return dict(main=types.ValueType('scalar',instrument))
    width=types.arithmetic('sub',source,source).kind
    return {b:types.ValueType(width if b=='width' else kind,instrument) for b in ('middle','upper','lower','width')}


def minimum(name,p):
    if name=='SF_OLS':return p['period']
    if name=='SF_RETURNS':return 2
    if name in PRIVATE:return 1
    return old.minimum(name,p)


def registry():
    result=old.registry()
    for desc in result.values():desc['registry']=VERSION
    buffer_names={'BOLLINGER':('middle','upper','lower','width'),'BOLLINGER_BANDWIDTH':('width','ratio','normalized'),
                  'DONCHIAN':('middle','upper','lower','width'),'KELTNER':('middle','upper','lower','width'),
                  'ENVELOPES':('middle','upper','lower','width'),'REGRESSION_CHANNEL':('middle','upper','lower','width','slope','r2'),
                  'SF_OLS':('fitted','slope','intercept','r2','sse'),'SF_BANDWIDTH':('width','ratio','normalized')}
    for name in sorted(NEW.keys()|PRIVATE.keys()):
        buffers=buffer_names.get(name,('middle','upper','lower','width') if name in ('SF_BANDS','SF_DONCHIAN','SF_ENVELOPES') else ('main',))
        result[name]=dict(identity=name,registry=VERSION,formula_version=FORMULAS[name],public=name in NEW,
            parameters={key:dict(type='closed_enum' if key in ('mean_method','dispersion','return_method') else 'scalar' if key in ('multiplier','deviation') else 'integer',contract='normalize_parameters') for key in PARAMETERS[name]},
            sources=dict(count=input_count(name),nature='typed_explicit_dependencies'),
            buffers={b:dict(identity=b,typing='output_types',availability='per-buffer forwarding or explicit kernel dependencies') for b in buffers},
            seed='complete window; inherited MA/ATR seeds; previous close required for returns/TR',
            history='expanded DAG + local minimum',warmup='minimum; not convergence',convergence=None,
            precision=dict(work=128,output=34,rounding='ROUND_HALF_EVEN',legacy='preserved'),
            gap_policy='block on expected candle missing; continuous across valid sessions',
            undefined_policy='per-buffer Undefined; no zero fill or clamp',native_status='not_validated',
            specification='docs/SF_O12_5D_VOLATILITY.md',cost='cost() plus all expanded dependencies')
    return deepcopy(result)


def cost(name,n,p,buffers):
    if name=='SF_OLS':return n*(20*p['period']+48)
    if name in PRIVATE:return n*(64+8*input_count(name)+8*len(buffers))
    return old.cost(name,n,p,buffers)


def scratch(name,n,p,buffers):
    if name=='SF_OLS':return n*14+6*p['period']
    if name in PRIVATE:return n*(2*input_count(name)+len(registry()[name]['buffers'])+6)
    return old.scratch(name,n,p,buffers)


def expand(definitions,recipes):
    counter=len(definitions)
    def add(spec):
        nonlocal counter
        while f'SFINT_{counter}' in definitions:counter+=1
        key=f'SFINT_{counter}';counter+=1;definitions[key]=spec;return key
    def inp(node,buffer='main'):return dict(node=node,buffer=buffer)
    def ind(spec,name,inputs,p=None):
        return dict(kind='indicator',instrument=spec['instrument'],timeframe=spec['timeframe'],indicator=name,
                    formula=FORMULAS[name],parameters=p or {},inputs=inputs)
    def avg(spec,source,period,method):return inp(add(ind(spec,method,[source],dict(period=period))))
    def alias(spec,outputs):return dict(kind='buffer_alias',instrument=spec['instrument'],timeframe=spec['timeframe'],outputs=outputs)
    def band(spec,center,spread,multiplier):return add(ind(spec,'SF_BANDS',[center,spread],dict(multiplier=multiplier)))
    for key,spec in sorted(list(definitions.items())):
        if spec['kind']!='indicator':continue
        name=spec['indicator']
        if name not in NEW and name not in ('LINEAR_REGRESSION','SLOPE'):continue
        recipes[key]=deepcopy(spec);p=spec['parameters'];source=spec['inputs'][0]
        if name in ('BOLLINGER','BOLLINGER_PERCENT_B','BOLLINGER_BANDWIDTH'):
            center=avg(spec,source,p['period'],p['mean_method'])
            sd=inp(add(ind(spec,'STDDEV',[source],dict(period=p['period'],ddof=0 if p['dispersion']=='population' else 1))))
            bands=band(spec,center,sd,p['multiplier'])
            if name=='BOLLINGER':definitions[key]=alias(spec,{b:inp(bands,b) for b in ('middle','upper','lower','width')})
            elif name=='BOLLINGER_PERCENT_B':definitions[key]=ind(spec,'SF_PERCENT_B',[source,inp(bands,'lower'),inp(bands,'upper')])
            else:definitions[key]=ind(spec,'SF_BANDWIDTH',[inp(bands,'middle'),inp(bands,'width')])
        elif name=='DONCHIAN':
            extrema=[]
            for op,source in zip(('highest','lowest'),spec['inputs']):
                expression=dict(kind=op,instrument=spec['instrument'],timeframe=spec['timeframe'],period=p['period'],offset=p['offset'],
                    series=dict(kind='series_ref',node=source['node'],buffer=source['buffer'],shift=1))
                extrema.append(inp(add(dict(kind='numeric_source',instrument=spec['instrument'],timeframe=spec['timeframe'],expression=expression)),'value'))
            definitions[key]=ind(spec,'SF_DONCHIAN',extrema)
        elif name=='KELTNER':
            center=avg(spec,source,p['mean_period'],p['mean_method'])
            atr=inp(add(ind(spec,'ATR',[spec['inputs'][1]],dict(period=p['atr_period']))))
            b=band(spec,center,atr,p['multiplier']);definitions[key]=alias(spec,{k:inp(b,k) for k in ('middle','upper','lower','width')})
        elif name=='ENVELOPES':
            center=avg(spec,source,p['period'],p['mean_method'])
            definitions[key]=ind(spec,'SF_ENVELOPES',[center],dict(deviation=p['deviation']))
        elif name=='TRUE_RANGE':
            raw=add(ind(spec,'SF_DIRECTION',[source]));definitions[key]=alias(spec,dict(main=inp(raw,'tr')))
        elif name in ('LINEAR_REGRESSION','SLOPE','REGRESSION_CHANNEL'):
            ols=add(ind(spec,'SF_OLS',[source],dict(period=p['period'])))
            if name=='LINEAR_REGRESSION':definitions[key]=alias(spec,{b:inp(ols,b) for b in ('fitted','slope','intercept','r2')})
            elif name=='SLOPE':definitions[key]=alias(spec,dict(main=inp(ols,'slope')))
            else:
                sd=inp(add(ind(spec,'SF_RESIDUAL_SD',[inp(ols,'sse')],dict(period=p['period'],residual_ddof=p['residual_ddof']))))
                b=band(spec,inp(ols,'fitted'),sd,p['multiplier'])
                definitions[key]=alias(spec,dict(**{k:inp(b,k) for k in ('middle','upper','lower','width')},slope=inp(ols,'slope'),r2=inp(ols,'r2')))
        else:
            returns=inp(add(ind(spec,'SF_RETURNS',[source],dict(return_method=p['return_method']))))
            sd=add(ind(spec,'STDDEV',[returns],dict(period=p['period'],ddof=p['ddof'])))
            definitions[key]=alias(spec,dict(main=inp(sd)))
    return definitions,recipes


def calculate(name,source,p,buffers):
    if name not in PRIVATE:return old.calculate(name,source,p,buffers)
    p=normalize_parameters(name,p,{},internal=True)
    if not isinstance(source,(list,tuple)) or len(source)>100000:raise ValueError('bounded chronological source required')
    if not buffers or any(b not in registry()[name]['buffers'] for b in buffers):raise ValueError('unknown buffer')
    out={b:[None]*len(source) for b in buffers}
    with localcontext() as ctx:
        ctx.prec=128;ctx.rounding=ROUND_HALF_EVEN
        if name=='SF_OLS':
            # Frozen OLS remains the authority for fitted/slope/intercept/r2. Add only residual work.
            values,_=old.calculate('LINEAR_REGRESSION',source,p,['fitted','slope','intercept','r2'])
            n=p['period'];data=[v1.number(v) for v in source]
            for i in range(n-1,len(data)):
                w=data[i-n+1:i+1];mean=sum(w)/n;xm=Decimal(n-1)/2
                sxx=sum((Decimal(j)-xm)**2 for j in range(n))
                slope=sum((Decimal(j)-xm)*(v-mean) for j,v in enumerate(w))/sxx
                sse=sum(((v-mean)-slope*(Decimal(j)-xm))**2 for j,v in enumerate(w))
                for b in buffers:out[b][i]=rounded(sse) if b=='sse' else values[b][i]
            return out,1
        data=[[v1.number(v) for v in row] for row in source] if input_count(name)>1 else [v1.number(v) for v in source]
        def undef(reason):return Undefined(reason)
        for i in range(minimum(name,p)-1,len(data)):
            x=data[i];vals={}
            if name=='SF_BANDS':
                center,sd=x
                if sd<0:raise ValueError('negative spread')
                spread=sd*v1.number(p['multiplier']);vals=dict(middle=center,upper=center+spread,lower=center-spread,width=2*spread)
            elif name=='SF_PERCENT_B':
                value,lower,upper=x;w=upper-lower
                if w<0:raise ValueError('inverted bands')
                vals['main']=100*(value-lower)/w if w else undef('coincident_bands')
            elif name=='SF_BANDWIDTH':
                center,width=x
                if width<0:raise ValueError('negative width')
                ratio=width/center if center>0 else undef('nonpositive_bandwidth_center')
                vals=dict(width=width,ratio=ratio,normalized=100*ratio if center>0 else ratio)
            elif name=='SF_DONCHIAN':
                upper,lower=x
                if upper<lower:raise ValueError('inverted extrema channel')
                width=upper-lower;vals=dict(middle=lower+width/2,upper=upper,lower=lower,width=width)
            elif name=='SF_ENVELOPES':
                center=x;spread=center*v1.number(p['deviation'])/100
                vals=dict(middle=center,upper=center+spread,lower=center-spread,width=2*spread) if center>0 else dict(middle=center,**{b:undef('nonpositive_envelope_center') for b in ('upper','lower','width')})
            elif name=='SF_RESIDUAL_SD':
                if x<0:raise ValueError('negative residual SSE')
                vals['main']=(x/(p['period']-p['residual_ddof'])).sqrt()
            elif name=='SF_RETURNS':
                prev=data[i-1]
                vals['main']=undef('nonpositive_return_source') if x<=0 or prev<=0 else x/prev-1 if p['return_method']=='simple' else (x/prev).ln()
            for b in buffers:
                v=vals[b];out[b][i]=v if isinstance(v,Undefined) else rounded(v)
    return out,1
