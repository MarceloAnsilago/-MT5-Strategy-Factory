"""sf-types-3: bounded volume roles with immutable source provenance; prior types frozen."""
from dataclasses import dataclass
from . import statistical_types as old,expressions as v1,expressions_v2 as v2
from .research.volume_dataset import metadata,identity

VERSION='sf-types-3'
VOLUME_KINDS=('volume','signed_volume','volume_sum','signed_volume_sum','volume_squared','volume_per_bar',
              'price_volume','distance_volume','price_volume_sum','distance_volume_sum')
KINDS=old.KINDS+VOLUME_KINDS
EXTENDED=dict(old.EXTENDED,**{k:k for k in VOLUME_KINDS})
BASIC_NUMERIC=old.BASIC_NUMERIC


@dataclass(frozen=True)
class VolumeUnit:
    nature:str
    unit:str
    provenance:str


def volume_unit(m):
    m=metadata(m);return VolumeUnit(m['nature'],m['unit'],identity(m))


@dataclass(frozen=True)
class ValueType(old.ValueType):
    volume:VolumeUnit|None=None
    @property
    def unit(self):
        if self.kind in VOLUME_KINDS:
            u=self.volume.unit
            return ('price*'+u if self.kind.startswith(('price_volume','distance_volume')) else u+'^2' if self.kind=='volume_squared' else u+'/observation' if self.kind=='volume_per_bar' else u)
        return super().unit


def tag(*args):
    values={getattr(t,'volume',None) for t in args}-{None}
    if len(values)>1:raise ValueError('incompatible volume nature/unit/provenance')
    return next(iter(values),None)


def owner(*args):
    tag(*args);return old.old.owner(*args)


def make(kind,*sources):return ValueType(kind,owner(*sources),tag(*sources))


def literal_type(kind,instrument,volume=None):
    if kind in VOLUME_KINDS:
        v2.instrument(instrument)
        if volume is None:raise ValueError('volume-dimensional literal requires explicit source metadata')
        m=metadata(volume)
        if m['instrument']!=instrument:raise ValueError('literal volume instrument mismatch')
        return ValueType(kind,instrument,volume_unit(m))
    if volume is not None:raise ValueError('volume annotation only on volume-dimensional literals')
    t=old.literal_type(kind,instrument);return ValueType(t.kind,t.instrument)


def literal(value,kind):
    result=old.literal(value,'scalar') if kind in VOLUME_KINDS else old.literal(value,kind)
    if kind in ('volume','volume_sum','volume_squared') and v1.number(result)<0:raise ValueError('unsigned volume literal cannot be negative')
    return result


def compatible(a,b):
    if a.kind==b.kind:return make(a.kind,a,b)
    if a.kind in ('scalar','integer') and b.kind in ('scalar','integer'):return make('scalar',a,b)
    families=[{'volume','signed_volume'},{'volume_sum','signed_volume_sum'}]
    for family in families:
        if a.kind in family and b.kind in family:return make('signed_volume_sum' if 'volume_sum' in family else 'signed_volume',a,b)
    raise ValueError('incompatible dimensional roles')


def arithmetic(op,*args):
    provenance=tag(*args);instrument=owner(*args)
    if not any(t.kind in VOLUME_KINDS for t in args):
        t=old.arithmetic(op,*args);return ValueType(t.kind,instrument,provenance)
    a=args[0]
    if op=='abs':return a
    b=args[1]
    if op in ('min','max'):return compatible(a,b)
    if op in ('add','sub'):
        result=compatible(a,b)
        if op=='sub' and result.kind in ('volume','volume_sum'):return make('signed_volume_sum' if result.kind=='volume_sum' else 'signed_volume',a,b)
        return result
    if op=='mul':
        if a.kind in ('scalar','integer'):return make({'volume':'signed_volume','volume_sum':'signed_volume_sum'}.get(b.kind,b.kind),a,b)
        if b.kind in ('scalar','integer'):return make({'volume':'signed_volume','volume_sum':'signed_volume_sum'}.get(a.kind,a.kind),a,b)
        for price,volume in ((a,b),(b,a)):
            if price.kind in ('price','distance') and volume.kind in ('volume','signed_volume'):
                return make('price_volume' if price.kind=='price' else 'distance_volume',a,b)
    if op=='div':
        if b.kind in ('scalar','integer'):return make({'volume':'signed_volume','volume_sum':'signed_volume_sum'}.get(a.kind,a.kind),a,b)
        if a.kind==b.kind or {a.kind,b.kind} in ({'volume','signed_volume'},{'volume_sum','signed_volume_sum'}):return make('scalar',a,b)
        if a.kind=='price_volume_sum' and b.kind=='volume_sum':return make('price',a,b)
    raise ValueError('unsupported volume quantity arithmetic')


def sum_kind(kind):
    return {'volume':'volume_sum','signed_volume':'signed_volume_sum','price_volume':'price_volume_sum','distance_volume':'distance_volume_sum'}.get(kind,kind)


def promoted(kind):return old.promoted(kind)
def variance_kind(kind):return 'volume_squared' if kind in ('volume','signed_volume','volume_sum','signed_volume_sum') else old.variance_kind(kind)
def dispersion_kind(kind):return 'volume' if kind in ('volume','signed_volume','volume_sum','signed_volume_sum') else old.dispersion_kind(kind)
def slope_kind(kind):return 'volume_per_bar' if kind in ('volume','signed_volume','volume_sum','signed_volume_sum') else old.slope_kind(kind)
