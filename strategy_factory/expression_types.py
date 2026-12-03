"""Semantic types for sf-expression-3 only; historical price units are untouched."""
from dataclasses import dataclass

VERSION = 'sf-types-1'
KINDS = ('price', 'distance', 'scalar', 'percent', 'points', 'ticks', 'boolean', 'integer')
SCALE = ('scalar', 'integer')


@dataclass(frozen=True)
class ValueType:
    kind: str
    instrument: str | None = None

    @property
    def unit(self):
        return {'distance': 'price', 'integer': 'scalar'}.get(self.kind, self.kind)


def owner(*types):
    owners = {t.instrument for t in types if t.instrument is not None}
    if len(owners) > 1:
        raise ValueError('cross-instrument operation')
    return next(iter(owners), None)


def compatible(a, b):
    instrument = owner(a, b)
    if a.kind == b.kind:
        return ValueType(a.kind, instrument)
    if a.kind in SCALE and b.kind in SCALE:
        return ValueType('scalar', instrument)
    raise ValueError('incompatible semantic types')


def arithmetic(kind, *args):
    instrument = owner(*args)
    a = args[0]
    if kind == 'abs':
        if a.kind in ('boolean', 'price'):
            raise ValueError('abs requires a numeric distance or magnitude')
        return a
    b = args[1]
    if 'boolean' in (a.kind, b.kind):
        raise ValueError('boolean is not numeric')
    if kind in ('min', 'max'):
        return compatible(a, b)
    if kind in ('add', 'sub'):
        pair = (a.kind, b.kind)
        if kind == 'sub' and pair == ('price', 'price'):
            return ValueType('distance', instrument)
        if pair == ('price', 'distance') or kind == 'add' and pair == ('distance', 'price'):
            return ValueType('price', instrument)
        if 'price' in pair:
            raise ValueError('invalid absolute price arithmetic')
        return compatible(a, b)
    if kind == 'mul':
        if a.kind in SCALE and b.kind in SCALE:
            return compatible(a, b)
        if a.kind in SCALE:
            return ValueType(b.kind, instrument)
        if b.kind in SCALE:
            return ValueType(a.kind, instrument)
        raise ValueError('multiplication requires scalar or integer')
    if kind == 'div':
        if b.kind in SCALE:
            return ValueType('scalar' if a.kind in SCALE else a.kind, instrument)
        if a.kind == b.kind:
            return ValueType('scalar', instrument)
        raise ValueError('incompatible division')
    raise ValueError('unknown arithmetic operator')
