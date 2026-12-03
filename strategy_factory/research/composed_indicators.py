"""Closed, versioned composition adapters; sf-indicators-1 is unchanged."""
from copy import deepcopy
from decimal import Decimal,localcontext
from . import indicator_registry as legacy
from ..expressions import number,integer
from ..expression_types import ValueType

VERSION='sf-indicators-2'
FORMULAS={'SMA':'sma-numeric-1','EMA':'ema-numeric-1','RSI':'rsi-price-close-1',
          'ATR':'atr-ohlc-1','ADX':'adx-ohlc-1','DI_PLUS':'di-plus-ohlc-1','DI_MINUS':'di-minus-ohlc-1'}
NUMERIC=('price','distance','scalar','integer','percent','points','ticks')


def registry():
    old=legacy.registry();result={}
    for name,formula in FORMULAS.items():
        generic=name in ('SMA','EMA');rsi=name=='RSI'
        result[name]=dict(identity=name,registry=VERSION,formula_version=formula,
            parameters={'period':dict(type='integer',minimum=2,maximum=500)},
            sources=dict(count=1,nature='numeric' if generic or rsi else 'ohlc',
                         accepted_types=list(NUMERIC) if generic else ['price'] if rsi else ['ohlc']),
            output_typing='preserve_numeric_promote_integer' if generic else 'scalar' if name not in ('ATR',) else 'distance',
            buffers={b:dict(identity=b,typing='source_numeric' if generic else 'distance' if name=='ATR' else 'scalar',
                            unit='source_unit' if generic else 'price' if name=='ATR' else 'scalar',
                            context='same_instrument_timeframe_closed',availability='dependency_prefix_ready') for b in old[name]['buffers']},
            minimum_history='p' if generic or name=='ATR' else '2*p' if name=='ADX' else 'p+1',
            warmup='minimum_history',convergence=None,
            seed=old[name]['seed'],dependencies=[] if generic else ['sf-indicators-1:'+name],
            unavailable_policy='leading_warmup_then_block_on_gap_no_reset',
            cost='n*(p+8)' if name=='SMA' else 'n*8*requested_buffers',
            restrictions=['same_context','closed_only']+(['positive_price_samples'] if rsi else []),
            offline_status='synthetic_reference_adapters',native_status='not_validated')
    return deepcopy(result)


def output_type(name,source_type,instrument):
    desc=registry()[name]
    if desc['sources']['nature']=='ohlc':
        if source_type is not None:raise ValueError('indicator requires actual OHLC source')
        return ValueType('distance' if name=='ATR' else 'scalar',instrument)
    if source_type is None or source_type.kind not in desc['sources']['accepted_types']:
        raise ValueError('indicator numeric source type not accepted')
    kind='scalar' if name=='RSI' or source_type.kind=='integer' else source_type.kind
    return ValueType(kind,instrument)


def minimum(name,period):
    integer(period,2,500)
    return legacy.history_requirements(name,period)['minimum_bars']


def calculate(name,source,period,buffers):
    """One vector per requested buffer; no arbitrary callable registration."""
    integer(period,2,500);desc=registry()[name]
    if not buffers or any(b not in desc['buffers'] for b in buffers):raise ValueError('unknown requested buffer')
    if name in ('SMA','EMA'):
        data=[number(v) for v in source];out=[None]*len(data)
        with localcontext() as ctx:
            ctx.prec=34;average=None
            for i in range(period-1,len(data)):
                if name=='SMA' or average is None:average=sum(data[i-period+1:i+1])/period
                else:average+=Decimal(2)/(period+1)*(data[i]-average)
                out[i]=number(average)
        return {'main':out},1
    if name=='RSI':
        # The historical RSI formula reads close only. Price-point rows satisfy
        # its unchanged validator; these are never used for OHLC-required kernels.
        data=[number(v) for v in source]
        if any(v<=0 for v in data):raise ValueError('RSI adapter requires positive price samples')
        source=[dict(open=v,high=v,low=v,close=v) for v in data]
    return {b:legacy.values(name,source,period,b) for b in sorted(buffers)},len(buffers)
