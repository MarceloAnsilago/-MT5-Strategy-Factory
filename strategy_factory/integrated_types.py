"""sf-types-4: numerical rules frozen; explicit source/context sets for booleans."""
from dataclasses import dataclass
from . import volume_types as old
from .expression_types import owner
VERSION='sf-types-4'
EXTENDED=old.EXTENDED
KINDS=old.KINDS


@dataclass(frozen=True,order=True)
class BooleanOrigin:
    instrument:str
    timeframe:str
    nature:str
    unit:str
    provenance:str


@dataclass(frozen=True)
class ValueType(old.ValueType):
    origins:tuple=()
    contexts:tuple=()


def lift(t,context=None):
    if t is None:return None
    contexts=tuple(sorted(set(getattr(t,'contexts',()))|({context} if context else set())))
    volume=getattr(t,'volume',None);origins=getattr(t,'origins',())
    if volume and context and not origins:origins=(BooleanOrigin(context[0],context[1],volume.nature,volume.unit,volume.provenance),)
    return ValueType(t.kind,t.instrument,volume,origins,contexts)


def boolean(*sources):
    instrument=owner(*sources);origins=set()
    for t in sources:
        origins.update(getattr(t,'origins',()))
        volume=getattr(t,'volume',None)
        if volume and not getattr(t,'origins',()):
            for inst,tf in getattr(t,'contexts',()) or ((t.instrument,''),):
                origins.add(BooleanOrigin(inst,tf,volume.nature,volume.unit,volume.provenance))
    # Literal annotations without a context do not add a second phantom source.
    origins={o for o in origins if o.timeframe or not any(p.provenance==o.provenance and p.timeframe for p in origins)}
    volume=next((t.volume for t in sources if getattr(t,'volume',None)),None)
    if len({o.provenance for o in origins})>1:volume=None
    return ValueType('boolean',instrument,volume,tuple(sorted(origins)),tuple(sorted({c for t in sources for c in getattr(t,'contexts',())})))


def literal_type(*args,**kwargs):return lift(old.literal_type(*args,**kwargs))
def literal(*args):return old.literal(*args)
def tag(*args):return old.tag(*args)
def arithmetic(op,*args):
    t=lift(old.arithmetic(op,*args))
    return ValueType(t.kind,t.instrument,t.volume,tuple(sorted({o for a in args for o in getattr(a,'origins',())})),tuple(sorted({c for a in args for c in getattr(a,'contexts',())})))
def compatible(a,b):
    if a.kind==b.kind=='boolean':return boolean(a,b)
    t=lift(old.compatible(a,b))
    return ValueType(t.kind,t.instrument,t.volume,tuple(sorted(set(getattr(a,'origins',()))|set(getattr(b,'origins',())))),tuple(sorted(set(getattr(a,'contexts',()))|set(getattr(b,'contexts',())))))
volume_unit=old.volume_unit
