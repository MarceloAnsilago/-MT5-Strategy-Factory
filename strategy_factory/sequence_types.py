"""sf-types-6 adds observation-count/offset metadata; types-5 remains frozen."""
from dataclasses import dataclass
from . import temporal_types as old
from .expression_types import owner
VERSION='sf-types-6'
EXTENDED=old.EXTENDED
KINDS=old.KINDS
volume_unit=old.volume_unit
tag=old.tag
literal=old.literal

@dataclass(frozen=True)
class ValueType(old.ValueType):
    observation_context:tuple|None=None

def lift(t,context=None):
    if t is None:return None
    x=old.lift(t,context)
    return ValueType(x.kind,x.instrument,x.volume,x.origins,x.contexts,x.rate_context,getattr(t,'observation_context',None))

def literal_type(*a,**kw):return lift(old.literal_type(*a,**kw))
def boolean(*args):return lift(old.boolean(*args))

def observation_compat(*args):
    contexts={getattr(t,'observation_context',None) for t in args}-{None}
    if len(contexts)>1:raise ValueError('incompatible count/offset sampling context or role')
    if contexts and any(t.kind!='integer' for t in args):raise ValueError('observation quantities require compatible integer operands')
    return next(iter(contexts),None)

def compatible(a,b):
    context=observation_compat(a,b);x=lift(old.compatible(a,b))
    return ValueType(x.kind,x.instrument,x.volume,x.origins,x.contexts,x.rate_context,context)

def arithmetic(op,*args):
    context=observation_compat(*args)
    if context and op not in ('add','sub','min','max','abs'):raise ValueError('unsupported observation quantity arithmetic')
    x=lift(old.arithmetic(op,*args));return ValueType(x.kind,x.instrument,x.volume,x.origins,x.contexts,x.rate_context,context)

def temporal_type(kind,ts,context):
    if any(getattr(t,'observation_context',None) for t in ts) and kind not in ('at_offset','changed'):
        raise ValueError('count/offset temporal transformation unsupported')
    return lift(old.temporal_type(kind,ts,context))

def sequence_type(kind,t,context,calendar):
    if t.kind!='boolean':raise ValueError('sequence requires a boolean condition')
    instrument=owner(t,ValueType('scalar',context[0]));b=boolean(t)
    if kind in ('consecutive_true','all_true','any_true'):return b
    # Counts preserve all source identities, but are never financial volume.
    return ValueType('integer',instrument,None,b.origins,b.contexts,None,(context[0],context[1],calendar,'offset' if kind=='bars_since' else 'count'))
