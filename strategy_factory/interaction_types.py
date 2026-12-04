"""sf-types-8: prior-known price interactions; numerical types-7 remain unchanged."""
from . import structural_types as old
from .expression_types import owner
VERSION='sf-types-8'
EXTENDED=old.EXTENDED
KINDS=old.KINDS
ValueType=old.ValueType
volume_unit=old.volume_unit
tag=old.tag
literal=old.literal
lift=old.lift
literal_type=old.literal_type
boolean=old.boolean
compatible=old.compatible
arithmetic=old.arithmetic
temporal_type=old.temporal_type
sequence_type=old.sequence_type
structural_type=old.structural_type
infer=old.infer

def interaction_type(kind,ts,context,calendar):
    if kind in ('retest','touch_episodes'):
        if ts[0].kind!='boolean':raise ValueError('interaction descriptor must be boolean')
        owner(ts[0],ValueType('scalar',context[0]))
        if kind=='touch_episodes':return sequence_type('count_true',ts[0],context,calendar)
        return boolean(*ts)
    if ts[0].kind!='price' or any(t.kind!='distance' or t.observation_context for t in ts[1:]):raise ValueError('price level and price-distance tolerances required')
    owner(*ts,ValueType('scalar',context[0]))
    combined=arithmetic('add',ts[0],arithmetic('add',ts[1],ts[2]))
    return combined if kind=='zone_value' else boolean(*ts)
