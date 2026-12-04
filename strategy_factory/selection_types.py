"""sf-types-9: explicit seconds, with all sf-types-8 dimensions preserved."""
from . import interaction_types as old
from .interaction_types import (ValueType,lift,boolean,volume_unit,tag,sequence_type,
                               structural_type,interaction_type)
VERSION='sf-types-9'
KINDS=old.KINDS+('duration_seconds',)
EXTENDED=dict(old.EXTENDED,duration_seconds='seconds')

def literal_type(kind,instrument,volume=None):
    if kind=='duration_seconds':
        if volume is not None:raise ValueError('duration has no volume unit')
        if instrument is not None:
            from .expressions_v2 import instrument as validate_instrument
            validate_instrument(instrument)
        return ValueType(kind,instrument)
    return old.literal_type(kind,instrument,volume)

def literal(value,kind):
    return old.literal(value,'scalar' if kind=='duration_seconds' else kind)

def compatible(a,b):
    if 'duration_seconds' in (a.kind,b.kind):
        if a.kind!=b.kind:raise ValueError('seconds require seconds; no implicit bars or financial distance')
    return old.compatible(a,b)

def arithmetic(op,*args):
    if any(t.kind=='duration_seconds' for t in args):
        if op not in ('add','sub','min','max','abs'):raise ValueError('unsupported duration arithmetic')
        if len(args)==2:compatible(*args)
        return args[0]
    return old.arithmetic(op,*args)

def temporal_type(kind,ts,context):
    if any(t.kind=='duration_seconds' for t in ts) and kind not in ('at_offset','changed'):
        raise ValueError('duration temporal transform requires a separate formula')
    return old.temporal_type(kind,ts,context)

def infer(n,graph):
    from . import selection_graph as g,expressions_v4 as v4
    from .research import selection_contract as c
    from .composition_graph import children
    k=n['kind']
    if k=='series_ref':return lift(graph.nodes[n['node']].buffers[n['buffer']].type)
    if k=='constant':return literal_type(n['type'],n['instrument'],n.get('volume'))
    if k=='parameter':
        p=graph.document['parameters'][n['name']];return literal_type(p['type'],p['instrument'],p.get('volume'))
    if k in ('price_ref','period_ref','indicator_ref'):
        _,t=v4.validate(g.base(graph.document,n));return lift(t,(n['instrument'],n['timeframe']))
    ts=[infer(x,graph) for x in children(n)]
    if k in c.SELECTIONS:
        if k=='select_at':return ts[0]
        if k=='same_time_volume':return ValueType('scalar',ts[0].instrument,None,ts[0].origins,ts[0].contexts)
        if k=='session_metric':return ValueType('duration_seconds' if n['metric'].endswith('seconds') else 'integer',n['instrument'])
        return boolean()
    context=(n.get('instrument'),n.get('timeframe'))
    if k in c.INTERACTIONS:return interaction_type(k,ts,context,graph.document['calendar']['identity'])
    if k in c.STRUCTURES:return structural_type(k,ts,context,graph.document['calendar']['identity'],n.get('output'))
    if k in c.SEQUENCES:return sequence_type(k,ts[0],context,graph.document['calendar']['identity'])
    if k in c.OPERATORS:return temporal_type(k,ts,context)
    return g.expression_type(n,[(None,t) for t in ts])
