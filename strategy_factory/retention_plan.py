"""Deterministic conservative lifetimes for sf-retention-1 (no cold storage)."""
from .library_plan_v8 import references


class Lifetimes(dict):
    """Keys are canonical node identities; aliases remain distinct owners."""
    pinned: frozenset


def lifecycle(graph):
    result = Lifetimes()
    positions = {name: i for i, name in enumerate(graph.order)}
    for name in graph.order:
        node = graph.nodes[name]
        result.setdefault(node.identity, dict(last_consumer=positions[name], consumers=[]))
        result[node.identity]['last_consumer'] = max(result[node.identity]['last_consumer'], positions[name])
    pins = set()
    expressions = [graph.document['expression']]
    expressions.extend(n.specification['expression'] for n in graph.nodes.values()
                       if 'expression' in n.specification)
    for expression in expressions:
        for name, buffer in references(expression):
            if name not in graph.nodes or buffer not in graph.nodes[name].buffers:
                raise ValueError('unresolved historical retention dependency')
            pins.add(graph.nodes[name].identity)
    for name in graph.order:
        node = graph.nodes[name]
        for parent, buffer in node.dependencies:
            if parent not in positions or positions[parent] >= positions[name]:
                raise ValueError('missing or noncausal retention dependency')
            if buffer not in graph.nodes[parent].buffers:
                raise ValueError('missing retention buffer')
            owner = result[graph.nodes[parent].identity]
            owner['last_consumer'] = max(owner['last_consumer'], positions[name])
            owner['consumers'].append((name, buffer))
    result.modeled_entries = 8*len(result)+2*sum(len(v["consumers"]) for v in result.values())+len(pins)
    result.pinned = frozenset(pins)
    return result
