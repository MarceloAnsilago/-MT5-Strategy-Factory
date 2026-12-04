"""Generated inventory for the opt-in recurrent version of the canonical library."""
from copy import deepcopy
from .library_inventory import inventory as previous
from .research import recurrent_indicators as kernels


def inventory():
    base=previous();live=kernels.registry();entries={r['name']:r for r in base['components']}
    for name,desc in sorted(live.items()):
        if name not in entries:
            entries[name]=dict(name=name,formula_identity=kernels.FORMULAS[name],introduced=kernels.VERSION,
                visibility='public' if desc['public'] else 'private',nature='indicator' if desc['public'] else 'auxiliary',
                sources=deepcopy(desc['sources']),input_types=dict(declared=desc['sources']['accepted_types'],authoritative='recurrent_indicators.output_types + expanded DAG'),
                output_types={b:m['typing'] for b,m in desc['buffers'].items()},buffers=deepcopy(desc['buffers']),
                parameters=deepcopy(desc['parameters']),domains=deepcopy(desc['parameters']),
                restrictions=['closed inputs','same context','exact formula identity','no volume-tagged price inputs','strict gap policy'],
                seeds=desc['seed'],minimum_history=dict(rule=desc['history'],resolver='Graph Buffer.minimum/maximum_domain_minimum'),
                dependencies=dict(resolver='recurrent_graph.expand + Buffer.dependencies',planning='sf-buffer-demand-2'),
                methods={'method':['SMA']} if name=='HILO_ACTIVATOR' else {},
                variants=dict(formula_identity=kernels.FORMULAS[name]),availability=desc['gap_policy'],
                origin_reset=dict(rule=desc['origin_policy'],automatic_gap_reset=False),
                estimated_cost=dict(work='recurrent_indicators.cost',scratch='recurrent_indicators.scratch',bytes_per_modeled_entry=512),
                limitations=['offline synthetic only','no platform equivalence','no operational state','Ichimoku raw only' if name=='ICHIMOKU_RAW' else 'origin dependent recurrence' if name in ('PARABOLIC_SAR','SUPERTREND','HILO_ACTIVATOR') else 'private authorized kernel'],
                native_homologation='not_validated',definition_module=kernels.__name__)
        entries[name]['executable_descriptor']=deepcopy(desc)
    if set(entries)!=set(kernels.FORMULAS) or {n for n,r in live.items() if r['public']}!=set(kernels.PUBLIC):raise RuntimeError('recurrent registry inventory mismatch')
    for n,row in entries.items():
        if row['formula_identity']!=live[n]['formula_version']:raise RuntimeError('formula identity mismatch')
    return dict(base,version='sf-library-inventory-2',registry=kernels.VERSION,components=[entries[n] for n in sorted(entries)],
        counts=dict(public=sum(r['public'] for r in live.values()),private=sum(not r['public'] for r in live.values())))
