"""Closed opt-in surface for the integrated bounded admission surface. No migration or plugin code."""
from copy import deepcopy
from itertools import product
from . import selection_graph as legacy, expressions_v2 as hashes
from .research import recurrent_indicators as kernels
from .admission_budget import inspect_json,HashBudget
PROFILES=("legacy","composition_offline")

VERSION = 'sf-library-8'
POLICY = 'sf-buffer-demand-8'
MAX_CATEGORY_ASSIGNMENTS = 16
# Only smoothing and arithmetic-dispersion choices retain units/provenance.
CATEGORY_DOMAINS = {'method': kernels.METHODS, 'fast_method': kernels.METHODS,
    'slow_method': kernels.METHODS, 'signal_method': kernels.METHODS,
    'k_method': kernels.METHODS, 'd_method': kernels.METHODS,
    'directional_method': kernels.METHODS, 'adx_method': kernels.METHODS,
    'mean_method': kernels.METHODS, 'dispersion': ('population', 'sample')}


def request(document, categories=None,*,profile):
    """Explicit adoption; a profile is mandatory and never production homologation."""
    envelope=dict(version=VERSION,planning=POLICY,profile=profile,document=document,categories=categories or {})
    inspect_json(envelope)
    if profile not in PROFILES:raise ValueError('unknown capacity profile')
    return deepcopy(envelope)


def alternatives(envelope,*,metrics=None):
    from .expressions import exact, identifier
    inspect_json(envelope)
    exact(envelope, {'version','planning','profile','document','categories'})
    if envelope['profile'] not in PROFILES:raise ValueError('unknown capacity profile')
    if envelope['version'] != VERSION or envelope['planning'] != POLICY:
        raise ValueError('unsupported library/planning contract')
    cats=envelope['categories']
    if type(cats) is not dict or len(cats)>4:raise ValueError('categorical parameter limit')
    doc=deepcopy(envelope['document']); keys=sorted(cats); domains=[]; targets=set()
    size=1
    for key in keys:
        identifier(key); c=cats[key];exact(c, {'node','parameter','value','domain'})
        identifier(c['node']);identifier(c['parameter'])
        target=(c['node'],c['parameter'])
        if target in targets:raise ValueError('duplicate categorical target')
        targets.add(target)
        node=doc['nodes'].get(c['node'])
        if not node or node['kind']!='indicator' or c['parameter'] not in node['parameters']:
            raise ValueError('categorical target must be a registered indicator parameter')
        allowed=CATEGORY_DOMAINS.get(c['parameter'])
        domain=c['domain']
        if not allowed or type(domain) is not list or not domain or len(domain)>4:
            raise ValueError('unsupported categorical domain')
        if any(type(v) is not str or v not in allowed for v in domain) or len(set(domain))!=len(domain):
            raise ValueError('invalid categorical alternative')
        if c['value'] not in domain or node['parameters'][c['parameter']] != c['value']:
            raise ValueError('categorical current value/target mismatch')
        domains.append(sorted(domain));size*=len(domain)
        if size>MAX_CATEGORY_ASSIGNMENTS:raise ValueError('categorical Cartesian budget exceeded')
    result=[];signature=None;budget=HashBudget()
    for values in product(*domains):
        variant=deepcopy(doc)
        for key,value in zip(keys,values):
            c=cats[key];variant['nodes'][c['node']]['parameters'][c['parameter']]=value
        observed={};graph=legacy.compile_graph(variant,budget=budget,metrics=observed)
        if envelope['profile']=='legacy' and (observed['expanded_nodes']>32 or observed['declared_kernels']>16 or observed['structural_references']>16):
            raise ValueError('legacy structural admission limit')
        if metrics is not None:metrics.append(observed)
        types={name:{b:m.type for b,m in graph.nodes[name].buffers.items()} for name in doc['nodes']}
        if signature is None:signature=(graph.root_type,types)
        elif signature != (graph.root_type,types):raise ValueError('category changes output units/provenance')
        result.append((dict(zip(keys,values)),graph))
    return result


def identities(envelope):
    alternatives(envelope)
    return _identities(envelope)


def _identities(envelope):
    structure=deepcopy(envelope)
    for p in structure['document']['parameters'].values():p.pop('value')
    for c in structure['categories'].values():
        structure['document']['nodes'][c['node']]['parameters'][c['parameter']]={'category_domain':sorted(c['domain'])}
        c.pop('value');c['domain']=sorted(c['domain'])
    normalized=deepcopy(envelope)
    for c in normalized['categories'].values():c['domain']=sorted(c['domain'])
    return dict(structure=hashes._hash(structure),expression=hashes._hash(normalized),
        assignment=hashes._hash(dict(numeric={k:p['value'] for k,p in envelope['document']['parameters'].items()},
                                    categorical={k:c['value'] for k,c in envelope['categories'].items()})))


def compile_graph(envelope):
    from .library_plan_v8 import compile_graph as compile_plan
    return compile_plan(envelope)


def evaluate(envelope,dataset,decision,*,opt_in=False,max_work=2_000_000):
    from .library_executor_v8 import evaluate as run
    return run(envelope,dataset,decision,opt_in=opt_in,max_work=max_work)


def registry():
    from .library_inventory_v2 import inventory
    return inventory()


def temporal_registry():
    from .research.temporal_contract import catalogue
    return catalogue()


def sequence_registry():
    from .research.sequence_contract import catalogue
    return catalogue()


def structural_registry():
    from .research.structural_contract import catalogue
    return catalogue()


def interaction_registry():
    from .research.interaction_contract import catalogue
    return catalogue()


def selection_registry():
    from .research.selection_contract import catalogue
    return catalogue()


def ichimoku_alignment_report(snapshot):
    """Resolve existing raw/AtOffset proofs; this is metadata, never future prices."""
    graph=compile_graph(request(snapshot.selection_graph,profile='composition_offline'))
    buffers={}
    for name,spec in graph.document['nodes'].items():
        if spec.get('indicator')=='ICHIMOKU_RAW' and name in graph.nodes:
            for buffer,meta in graph.nodes[name].buffers.items():buffers[meta.identity]=(name,buffer)
    result=[]
    for proof in snapshot.temporal_proofs:
        if getattr(proof,'kind',None)!='at_offset' or proof.status!='available':continue
        for identity in proof.dependencies:
            if identity not in buffers:continue
            node,buffer=buffers[identity]
            result.append(dict(node=node,buffer=buffer,mode='past_calculation_aligned_to_anchor',
                calculation_close=proof.references[0],origin_close=proof.references[0],graphical_anchor=proof.anchor,
                displacement=len(proof.expected_observations)-1,available_at=proof.available_at,decision=snapshot.decision,
                query=proof.query,buffer_identity=identity,causal_sha256=proof.causal_sha256))
    return dict(formula='factory-ichimoku-unshifted-midpoints-1',aligned=result,
        projection='A raw value calculated at t may be displayed at expected ordinal t+D; availability stays at t. No price of t+D is supplied.',
        chikou='Current close may be drawn at ordinal t-D; its availability stays at t. Compare current close to AtOffset(price,D).')
