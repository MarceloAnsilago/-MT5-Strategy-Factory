"""sf-types-7: event descriptor metadata; extracting a structure keeps its original dimension."""
from dataclasses import dataclass
from . import sequence_types as old
from .expression_types import owner
VERSION='sf-types-7'
EXTENDED=old.EXTENDED
KINDS=old.KINDS
volume_unit=old.volume_unit
tag=old.tag
literal=old.literal

@dataclass(frozen=True)
class ValueType(old.ValueType):
    structural_value:object=None
    structural_context:tuple|None=None

def lift(t,context=None):
    if t is None:return None
    x=old.lift(t,context)
    return ValueType(x.kind,x.instrument,x.volume,x.origins,x.contexts,x.rate_context,x.observation_context,getattr(t,'structural_value',None),getattr(t,'structural_context',None))
def literal_type(*a,**kw):return lift(old.literal_type(*a,**kw))
def boolean(*a):return lift(old.boolean(*a))
def compatible(*a):return lift(old.compatible(*a))
def arithmetic(*a):return lift(old.arithmetic(*a))
def temporal_type(*a):return lift(old.temporal_type(*a))
def sequence_type(*a):return lift(old.sequence_type(*a))

def structural_type(kind,ts,context,calendar,output=None):
    t=ts[0];sampling=(*context,calendar)
    if kind in ('pivot_high','pivot_low','fractal_high','fractal_low'):
        if t.kind=='boolean' or t.observation_context:raise ValueError('pivot requires a numerical magnitude, not boolean/count/offset')
        owner(t,ValueType('scalar',context[0]));b=boolean(t)
        return ValueType(b.kind,b.instrument,b.volume,b.origins,b.contexts,None,None,t,sampling)
    if kind in ('confirmed_pivot','pivot_at_origin'):
        if t.structural_value is None or t.structural_context!=sampling:raise ValueError('confirmed reference context mismatch')
        x=lift(t.structural_value)
        return ValueType(x.kind,x.instrument,x.volume,x.origins,x.contexts,x.rate_context,x.observation_context,None,sampling)
    if any(t.structural_context!=sampling for t in ts):raise ValueError('line point sampling contexts differ')
    value=compatible(*ts)
    return temporal_type('slope_endpoints',[value],context) if output=='slope' else value

def infer(n,graph):
    """Reuse existing type functions for proof metadata, never a second value evaluator."""
    from . import structural_graph as g,expressions_v4 as v4
    from .research import structural_contract as c
    from .composition_graph import children
    k=n['kind'];params=graph.document['parameters']
    if k=='series_ref':return lift(graph.nodes[n['node']].buffers[n['buffer']].type)
    if k=='constant':return literal_type(n['type'],n['instrument'],n.get('volume'))
    if k=='parameter':
        p=params[n['name']];return literal_type(p['type'],p['instrument'],p.get('volume'))
    if k in ('price_ref','period_ref','indicator_ref'):
        _,t=v4.validate(g.base(graph.document,n));return lift(t,(n['instrument'],n['timeframe']))
    ts=[infer(x,graph) for x in children(n)]
    if k in c.STRUCTURES:return structural_type(k,ts,(n['instrument'],n['timeframe']),graph.document['calendar']['identity'],n.get('output'))
    if k in c.SEQUENCES:return sequence_type(k,ts[0],(n['instrument'],n['timeframe']),graph.document['calendar']['identity'])
    if k in c.OPERATORS:return temporal_type(k,ts,(n['instrument'],n['timeframe']))
    return g.expression_type(n,[(None,t) for t in ts])
