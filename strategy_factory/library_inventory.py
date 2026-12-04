"""Machine inventory derived from the executable closed registry, never re-registered."""
from copy import deepcopy
from .research import (composed_indicators as a,statistical_indicators as b,
    oscillator_indicators as c,volatility_indicators as d,volume_indicators as e)
from . import indicator_library as library

LAYERS=(a,b,c,d,e)


def inventory():
    live=e.registry();introduced={}
    for module in LAYERS:
        for name in module.FORMULAS:introduced.setdefault(name,module.VERSION)
    entries=[]
    for name,desc in sorted(live.items()):
        module=next(m for m in LAYERS if m.VERSION==introduced[name])
        public=desc['public'];params=deepcopy(desc.get('parameters',{}))
        for key,p in params.items():
            if key in library.CATEGORY_DOMAINS:p['closed_domain']=list(library.CATEGORY_DOMAINS[key])
            elif key=='return_method':p['closed_domain']=['simple','log']
            elif key=='volume_policy':p['closed_domain']=list(e.POLICIES)
            elif key=='reference':p['closed_domain']=['including','excluding']
            elif key=='origin':p.update(type='timezone_instant',alignment='expected_slot_opening')
        entries.append(dict(name=name,formula_identity=e.FORMULAS[name],introduced=introduced[name],
            visibility='public' if public else 'private',
            nature='auxiliary' if not public else 'mathematical' if name in b.FORMULAS and name not in a.FORMULAS or name in ('SMA','EMA') else 'indicator',
            sources=deepcopy(desc['sources']),input_types=dict(declared=desc['sources'].get('accepted_types'),
                authoritative='strategy_factory.research.volume_indicators.output_types; expanded sources'),
            output_types=dict(declared=desc.get('output_typing'),authoritative='compiled Graph.nodes[name].buffers[*].type (sf-types-3)'),
            buffers=deepcopy(desc['buffers']),parameters=params,
            domains=dict(declared=params,validation='volume_indicators.normalize_parameters; all numeric domains'),
            restrictions=desc.get('restrictions',[])+['closed registry','explicit formula identity','same context composition','closed inputs only'],
            seeds=desc['seed'],minimum_history=dict(rule=desc.get('history',desc.get('minimum_history')),
                resolver='compiled Buffer.minimum and maximum_domain_minimum; expanded DAG'),
            dependencies=dict(declared=desc.get('dependencies',[]),resolver='volume_graph.expand + Node.dependencies',
                planning='sf-buffer-demand-1: Buffer.dependencies; transparent forwarding'),
            methods={k:v['closed_domain'] for k,v in params.items() if 'closed_domain' in v},
            variants=dict(formula_identity=e.FORMULAS[name],parameters=params),
            availability=desc.get('gap_policy',desc.get('unavailable_policy','strict dependency prefix')),
            origin_reset=dict(explicit_origin='origin' in params,calendar_session=name in ('VWAP','SF_SESSION_SUM'),
                automatic_gap_reset=False,rule='explicit parameters and full dependency history; no invented observations'),
            estimated_cost=dict(work='volume_indicators.cost(name,n,resolved_parameters,requested_buffers)',
                scratch='volume_indicators.scratch(name,n,resolved_parameters,requested_buffers)',bytes_per_modeled_entry=512),
            limitations=['offline synthetic validation','warmup is not convergence','strict gap blocking',
                         'kernel may internally calculate sibling outputs; scratch remains conservative'],
            native_homologation=desc.get('native_status','not_validated'),
            definition_module=module.__name__,executable_descriptor=deepcopy(desc)))
    if set(live)!=set(e.FORMULAS) or set(e.PUBLIC)!={n for n,r in live.items() if r['public']}:
        raise RuntimeError('registry/formula/public inventory mismatch')
    if any(row['formula_identity']!=live[row['name']]['formula_version'] for row in entries):
        raise RuntimeError('formula descriptor mismatch')
    return dict(version='sf-library-inventory-1',registry=e.VERSION,components=entries,
        counts=dict(public=sum(r['public'] for r in live.values()),private=sum(not r['public'] for r in live.values())),
        source_contracts=[dict(name=n,nature='source',counted_as_indicator=False) for n in ('numeric_source','ohlc_source','volume_source')],
        operator_contracts=dict(nature='operator',counted_as_indicator=False,
            authority='volume_graph.expression_type; volume_types.arithmetic/compatible'),
        note='Generated from executable descriptors; resolvers describe context-dependent fields, not executable callbacks in documents.')
