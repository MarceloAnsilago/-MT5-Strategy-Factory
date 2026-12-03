"""Bounded statistical quantity roles; sf-types-1 is never reinterpreted."""
from dataclasses import dataclass
from . import expression_types as old
from . import expressions as v1,expressions_v2 as v2,expressions_v3 as v3

VERSION='sf-types-2'
EXTENDED={'price_sum':'price', 'price_squared':'price^2','scalar_squared':'scalar^2',
          'percent_squared':'percent^2','points_squared':'points^2','ticks_squared':'ticks^2',
          'price_per_bar':'price/observation','scalar_per_bar':'scalar/observation',
          'percent_per_bar':'percent/observation','points_per_bar':'points/observation','ticks_per_bar':'ticks/observation'}
KINDS=old.KINDS+tuple(EXTENDED)
BASIC_NUMERIC=('price','distance','scalar','integer','percent','points','ticks')
UNITFUL=set(EXTENDED)-{'scalar_squared','scalar_per_bar'}


@dataclass(frozen=True)
class ValueType(old.ValueType):
    @property
    def unit(self):return EXTENDED[self.kind] if self.kind in EXTENDED else super().unit


def literal_type(kind,instrument):
    if type(kind) is not str or kind not in KINDS:raise ValueError('unknown statistical quantity type')
    if kind in UNITFUL or kind in ('price','distance','points','ticks'):v2.instrument(instrument)
    elif instrument is not None:raise ValueError('dimensionless literals require null instrument')
    return ValueType(kind,instrument)


def literal(value,kind):return v3._literal(value,kind)


def compatible(a,b):
    owner=old.owner(a,b)
    if a.kind==b.kind:return ValueType(a.kind,owner)
    if a.kind in old.SCALE and b.kind in old.SCALE:return ValueType('scalar',owner)
    raise ValueError('incompatible statistical roles or units')


def arithmetic(kind,*args):
    instrument=old.owner(*args)
    if all(a.kind not in EXTENDED for a in args):
        t=old.arithmetic(kind,*args);return ValueType(t.kind,t.instrument)
    a=args[0]
    if kind=='abs':return a
    b=args[1]
    if kind in ('add','sub','min','max'):return compatible(a,b)
    if kind=='mul':
        if a.kind in old.SCALE:return ValueType(b.kind,instrument)
        if b.kind in old.SCALE:return ValueType(a.kind,instrument)
    if kind=='div':
        if b.kind in old.SCALE:return ValueType(a.kind,instrument)
        if a.kind==b.kind:return ValueType('scalar',instrument)
    raise ValueError('unsupported statistical quantity arithmetic')


def promoted(kind):return 'scalar' if kind=='integer' else kind

def variance_kind(kind):
    return 'price_squared' if kind in ('price','distance','price_sum') else promoted(kind)+'_squared'

def dispersion_kind(kind):return 'distance' if kind in ('price','distance','price_sum') else promoted(kind)

def slope_kind(kind):return 'price_per_bar' if kind in ('price','distance','price_sum') else promoted(kind)+'_per_bar'
