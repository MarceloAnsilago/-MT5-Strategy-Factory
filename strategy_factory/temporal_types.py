"""sf-types-5: sampling context for rates; numerical/boolean sf-types-4 rules retained."""
from dataclasses import dataclass
from . import integrated_types as old
from .expression_types import owner
VERSION='sf-types-5'
EXTENDED=old.EXTENDED
KINDS=old.KINDS
volume_unit=old.volume_unit
tag=old.tag
RATES=('price_per_bar','scalar_per_bar','percent_per_bar','points_per_bar','ticks_per_bar','volume_per_bar')
SLOPES={'price':'price_per_bar','distance':'price_per_bar','price_sum':'price_per_bar','scalar':'scalar_per_bar',
    'integer':'scalar_per_bar','percent':'percent_per_bar','points':'points_per_bar','ticks':'ticks_per_bar',
    'volume':'volume_per_bar','signed_volume':'volume_per_bar','volume_sum':'volume_per_bar','signed_volume_sum':'volume_per_bar'}
ROC_KINDS=('price','distance','scalar','integer','percent','points','ticks','price_sum','volume','volume_sum',
           'price_squared','scalar_squared','percent_squared','points_squared','ticks_squared','volume_squared')


@dataclass(frozen=True)
class ValueType(old.ValueType):
    rate_context:tuple|None=None


def lift(t,context=None):
    if t is None:return None
    x=old.lift(t,context);rate=getattr(t,'rate_context',None)
    if x.kind in RATES and rate is None and context is not None:rate=context
    return ValueType(x.kind,x.instrument,x.volume,x.origins,x.contexts,rate)


def rate_compat(*args):
    rates={getattr(t,'rate_context',None) for t in args if t.kind in RATES}-{None}
    if len(rates)>1:raise ValueError('incompatible rate sampling contexts')
    return next(iter(rates),None)


def arithmetic(op,*args):
    rate=rate_compat(*args);t=lift(old.arithmetic(op,*args))
    return ValueType(t.kind,t.instrument,t.volume,t.origins,t.contexts,rate if t.kind in RATES else None)


def compatible(a,b):
    rate=rate_compat(a,b);t=lift(old.compatible(a,b))
    return ValueType(t.kind,t.instrument,t.volume,t.origins,t.contexts,rate if t.kind in RATES else None)


def boolean(*args):return lift(old.boolean(*args))
def literal_type(*args,**kwargs):return lift(old.literal_type(*args,**kwargs))
def literal(*args):return old.literal(*args)


def temporal_type(kind,ts,context):
    instrument=owner(*ts,ValueType('scalar',context[0]))
    if kind in ('cross_above','cross_below'):
        pair=compatible(*ts)
        if pair.kind=='boolean':raise ValueError('cross requires ordered numerical operands')
        return boolean(*ts)
    t=ts[0]
    if kind=='at_offset':return t
    if kind=='changed':return boolean(t)
    if t.kind=='boolean':raise ValueError('numerical temporal operand required')
    if kind in ('rising','falling'):return boolean(t)
    delta=arithmetic('sub',t,t)
    if kind=='delta':return delta
    if kind=='roc_temporal':
        if t.kind not in ROC_KINDS:raise ValueError('signed/rate/product ROC domain unsupported; no implicit signed variant')
        return ValueType('percent',instrument,t.volume,t.origins,t.contexts)
    if t.kind not in SLOPES:raise ValueError('unsupported endpoint rate dimension')
    return ValueType(SLOPES[t.kind],instrument,t.volume,t.origins,t.contexts,context)
