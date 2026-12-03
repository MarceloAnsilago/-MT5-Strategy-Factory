"""Explicit numerical variants for sf-indicators-3; no future samples."""
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal,localcontext,ROUND_HALF_EVEN
from math import ceil,log2
from . import composed_indicators as old
from .. import expressions as v1,expressions_v2 as v2
from .. import statistical_types as types
from .causal_dataset import timestamp

VERSION='sf-indicators-3'
WORK_PREC=128
FORMULAS=dict(old.FORMULAS,WMA='wma-linear-1',SMMA='smma-sma-seed-1',HMA='hma-floor-periods-1',
              DEMA='dema-distance-factored-1',TEMA='tema-distance-factored-1',KAMA='kama-er-sma-1',
              SUM='rolling-sum-1',CUMSUM='origin-prefix-sum-1',VAR='centered-variance-1',STDDEV='centered-stddev-1',
              LINEAR_REGRESSION='ols-window-x0-1',SLOPE='ols-slope-per-bar-1',ZSCORE='centered-zscore-1',QUANTILE='linear-type7-1')
DERIVED=('DEMA','TEMA','HMA')
MEANS=('SMA','EMA','WMA','SMMA','DEMA','TEMA','HMA','KAMA')
STATS=('SUM','CUMSUM','VAR','STDDEV','LINEAR_REGRESSION','SLOPE','ZSCORE','QUANTILE')


@dataclass(frozen=True)
class Undefined:
    reason:str


def resolve(value,parameters):
    if type(value) is dict:
        if set(value)=={'parameter'}:return parameters[value['parameter']]['value']
        if set(value)=={'derive','arg'}:
            from math import isqrt
            p=resolve(value['arg'],parameters)
            return max(1,p//2) if value['derive']=='half_floor' else max(1,isqrt(p))
    return value


def options(value,parameters,low,high,*,internal=False):
    if type(value) is int:vals=[v1.integer(value,low,high)]
    elif type(value) is dict and set(value)=={'parameter'}:
        name=v1.identifier(value['parameter'])
        if name not in parameters or parameters[name]['type']!='integer':raise ValueError('integer formula parameter required')
        p=parameters[name];vals=[p['value'],*p['domain']]
        for v in vals:v1.integer(v,low,high)
    elif internal and type(value) is dict and set(value)=={'derive','arg'} and value['derive'] in ('half_floor','isqrt_floor'):
        source=options(value['arg'],parameters,2,500)
        from math import isqrt
        vals=[max(1,v//2) if value['derive']=='half_floor' else max(1,isqrt(v)) for v in source]
        for v in vals:v1.integer(v,low,high)
    else:raise ValueError('invalid formula index')
    return vals


def normalize_parameters(name,p,parameters,*,internal=False):
    keys={'origin'} if name=='CUMSUM' else {'period','fast','slow'} if name=='KAMA' else {'period','ddof'} if name in ('VAR','STDDEV','ZSCORE') else {'period','q'} if name=='QUANTILE' else {'period'}
    v1.exact(p,keys);p=deepcopy(p)
    if name=='CUMSUM':p['origin']=timestamp(p['origin']).isoformat();return p
    options(p['period'],parameters,1 if name in ('WMA','SUM','QUANTILE') else 2,500,internal=internal)
    if name=='KAMA':
        f=options(p['fast'],parameters,1,500);s=options(p['slow'],parameters,2,500)
        if max(f)>=min(s):raise ValueError('every fast/slow domain combination must satisfy fast < slow')
    if 'ddof' in p:options(p['ddof'],parameters,0,1)
    if 'q' in p:
        q=p['q']
        if type(q) is dict:
            v1.exact(q,{'parameter'});key=v1.identifier(q['parameter'])
            if key not in parameters or parameters[key]['type'] not in ('scalar','integer'):raise ValueError('quantile q must be dimensionless')
            vals=[parameters[key]['value'],*parameters[key]['domain']]
        else:vals=[q];p['q']=v2._text(q)
        if any(not Decimal(0)<=v1.number(v)<=Decimal(1) for v in vals):raise ValueError('quantile q outside [0,1]')
    return p


def output_types(name,source_type,instrument):
    if name in ('ATR','ADX','DI_PLUS','DI_MINUS','RSI'):
        t=old.output_type(name,source_type,instrument)
        return {b:types.ValueType(t.kind,instrument) for b in old.registry()[name]['buffers']}
    if source_type is None or source_type.kind=='boolean':raise ValueError('numeric source required')
    kind=source_type.kind
    if name in MEANS or name=='QUANTILE':t=types.ValueType(types.promoted(kind),instrument)
    else:
        if kind not in types.BASIC_NUMERIC+('price_sum',):raise ValueError('statistic does not accept squared or rate roles')
        result=(('price_sum' if kind in ('price','price_sum') else kind) if name in ('SUM','CUMSUM') else
                types.variance_kind(kind) if name=='VAR' else types.dispersion_kind(kind) if name=='STDDEV' else
                'scalar' if name=='ZSCORE' else types.slope_kind(kind) if name=='SLOPE' else types.promoted(kind))
        t=types.ValueType(result,instrument)
    if name=='LINEAR_REGRESSION':
        return dict(fitted=t,slope=types.ValueType(types.slope_kind(kind),instrument),intercept=t,r2=types.ValueType('scalar',instrument))
    return dict(main=t)


def minimum(name,p):
    if name=='CUMSUM':return 1
    n=p['period']
    if name in old.FORMULAS:return old.minimum(name,n)
    if name=='DEMA':return 2*n-1
    if name=='TEMA':return 3*n-2
    if name=='HMA':
        from math import isqrt
        return n+max(1,isqrt(n))-1
    return n+1 if name=='KAMA' else n


def parameter_schema(name):
    if name=='CUMSUM':return dict(origin=dict(type='UTC_instant',alignment='expected_slot_opening'))
    result=dict(period=dict(type='integer',minimum=1 if name in ('WMA','SUM','QUANTILE') else 2,maximum=500))
    if name=='KAMA':result.update(fast=dict(type='integer',minimum=1,maximum=500),slow=dict(type='integer',minimum=2,maximum=500))
    if name in ('VAR','STDDEV','ZSCORE'):result['ddof']=dict(type='integer',domain=[0,1])
    if name=='QUANTILE':result['q']=dict(type='scalar',minimum=0,maximum=1,method='linear_type7_not_percent_rank')
    return result


def registry():
    result=old.registry()
    for name in result:result[name]['registry']=VERSION
    for name in FORMULAS:
        if name in old.FORMULAS:continue
        result[name]=dict(identity=name,registry=VERSION,formula_version=FORMULAS[name],
            parameters=parameter_schema(name),parameter_relations=['max(fast_domain)<min(slow_domain)'] if name=='KAMA' else [],
            sources=dict(count=1,nature='numeric',accepted_types=[k for k in types.KINDS if k!='boolean'] if name in MEANS+('QUANTILE',) else list(types.BASIC_NUMERIC)+['price_sum']),
            buffers={b:dict(identity=b,typing='formula_and_source_role',context='same_context_closed',undefined_when='zero_response_variance' if b=='r2' else 'zero_standard_deviation' if name=='ZSCORE' else None) for b in (['fitted','slope','intercept','r2'] if name=='LINEAR_REGRESSION' else ['main'])},
            seed={'SMMA':'SMA(p)','KAMA':'SMA(first p), first update at observation p+1','CUMSUM':'zero immediately before explicit origin'}.get(name,'first complete window'),
            history={'DEMA':'2*p-1','TEMA':'3*p-2','HMA':'p+isqrt(p)-1','KAMA':'p+1','CUMSUM':'explicit_origin_to_decision'}.get(name,'p'),warmup='dependency minimum + local minimum - 1; not convergence',convergence=None,
            precision=dict(work='explicit_DAG_components' if name in DERIVED else WORK_PREC,output=34,rounding='ROUND_HALF_EVEN'),
            gap_policy='no fill and no automatic recursive restart',
            undefined_policy='typed undefined_statistic for zero standard deviation / constant R2',
            native_status='not_validated',offline_status='synthetic_references',derived=name in DERIVED)
    for name in ('SMA','EMA'):result[name]['sources']['accepted_types']=[k for k in types.KINDS if k!='boolean']
    return deepcopy(result)


def cost(name,n,p,buffers):
    if name in old.FORMULAS:return n*(p['period']+8 if name=='SMA' else 8*len(buffers))
    if name=='QUANTILE':return n*(p['period']*(ceil(log2(max(2,p['period'])))+2)+8)
    if name in ('VAR','STDDEV','ZSCORE','LINEAR_REGRESSION','SLOPE'):return n*(8*p['period']+16)
    return n*24


def rounded(value):
    if not value.is_finite() or value.copy_abs()>Decimal('1e30'):raise ValueError('statistical result outside finite magnitude limit')
    with localcontext() as ctx:
        ctx.prec=34;ctx.rounding=ROUND_HALF_EVEN;value=+value
        return v1.number(value)


def proof_number(value):
    value=rounded(value)
    with localcontext() as ctx:
        ctx.prec=WORK_PREC;ctx.rounding=ROUND_HALF_EVEN
        text='0' if value==0 else str(value.normalize())
    if len(text)>80:raise ValueError('statistical proof numeric representation exceeds 80 characters')
    return text


def calculate(name,source,p,buffers):
    if type(name) is not str or name not in FORMULAS:raise ValueError('unknown statistical formula')
    p=normalize_parameters(name,p,{})
    available=('fitted','slope','intercept','r2') if name=='LINEAR_REGRESSION' else tuple(old.registry()[name]['buffers']) if name in old.FORMULAS else ('main',)
    if not buffers or any(b not in available for b in buffers):raise ValueError('unknown formula buffer')
    if name in old.FORMULAS:return old.calculate(name,source,p['period'],buffers)
    if name in DERIVED:raise ValueError('derived indicator must use its explicit graph')
    data=[v1.number(v) for v in source]
    if any(v.copy_abs()>Decimal('1e30') for v in data):raise ValueError('statistical input magnitude exceeded')
    period=p.get('period',1);out={b:[None]*len(data) for b in buffers}
    with localcontext() as ctx:
        ctx.prec=WORK_PREC;ctx.rounding=ROUND_HALF_EVEN
        if name=='CUMSUM':
            total=Decimal(0)
            for i,x in enumerate(data):total+=x;out['main'][i]=rounded(total)
            return out,1
        if name=='WMA':
            plain=weighted=Decimal(0);den=Decimal(period*(period+1))/2
            for i,x in enumerate(data):
                if i<period:plain+=x;weighted+=(i+1)*x
                else:
                    weighted=weighted-plain+period*x;plain=plain-data[i-period]+x
                if i>=period-1:out['main'][i]=rounded(weighted/den)
            return out,1
        if name=='SUM':
            total=Decimal(0)
            for i,x in enumerate(data):
                total+=x
                if i>=period:total-=data[i-period]
                if i>=period-1:out['main'][i]=rounded(total)
            return out,1
        if name=='SMMA':
            average=None
            for i in range(period-1,len(data)):
                average=sum(data[:period])/period if average is None else ((period-1)*average+data[i])/period
                out['main'][i]=rounded(average)
            return out,1
        if name=='KAMA':
            if len(data)<=period:return out,1
            average=sum(data[:period])/period
            vol=sum(abs(data[i]-data[i-1]) for i in range(1,period+1))
            fast=Decimal(2)/(p['fast']+1);slow=Decimal(2)/(p['slow']+1)
            for i in range(period,len(data)):
                if i>period:vol+=abs(data[i]-data[i-1])-abs(data[i-period]-data[i-period-1])
                if vol<0:raise ValueError('negative accumulated volatility')
                er=abs(data[i]-data[i-period])/vol if vol else Decimal(0)
                if not 0<=er<=1:raise ValueError('efficiency ratio outside [0,1]')
                sc=(er*(fast-slow)+slow)**2;average+=sc*(data[i]-average);out['main'][i]=rounded(average)
            return out,1
        for i in range(period-1,len(data)):
            window=data[i-period+1:i+1];mean=sum(window)/period
            if name=='QUANTILE':
                ordered=sorted(window);h=Decimal(period-1)*v1.number(p['q']);low=int(h);weight=h-low
                out['main'][i]=rounded(ordered[low]+weight*(ordered[min(low+1,period-1)]-ordered[low]));continue
            centered=[x-mean for x in window];ss=sum(x*x for x in centered)
            if name in ('VAR','STDDEV','ZSCORE'):
                variance=ss/(period-p['ddof'])
                if variance<0:raise ValueError('negative variance')
                if name=='VAR':value=variance
                else:
                    sd=variance.sqrt()
                    value=sd if name=='STDDEV' else ((window[-1]-mean)/sd if sd else Undefined('zero_standard_deviation'))
                out['main'][i]=value if isinstance(value,Undefined) else rounded(value);continue
            xmean=Decimal(period-1)/2
            sxx=sum((Decimal(j)-xmean)**2 for j in range(period))
            sxy=sum((Decimal(j)-xmean)*y for j,y in enumerate(centered))
            slope=sxy/sxx
            vals=dict(fitted=mean+slope*xmean,intercept=mean-slope*xmean,slope=slope,
                      r2=sxy*sxy/(sxx*ss) if ss else Undefined('zero_response_variance'))
            if name=='SLOPE':out['main'][i]=rounded(slope)
            else:
                for b in buffers:
                    value=vals[b];out[b][i]=value if isinstance(value,Undefined) else rounded(value)
                    if b=='r2' and not isinstance(value,Undefined) and not 0<=out[b][i]<=1:raise ValueError('R2 outside [0,1]')
    return out,1
