"""Per-buffer dependency closure after full legacy validation and admission limits."""
from copy import deepcopy
from dataclasses import replace
from .composition_graph import Graph, children
from . import expressions_v2 as hashes, expressions_v4 as errors
from . import indicator_library_v8 as library
from .research import recurrent_indicators as kernels
from .admission_budget import HashBudget
from .research import selection_contract as temporal


def references(expr):
    if type(expr) is dict and expr.get('kind')=='series_ref':yield expr['node'],expr['buffer']
    for child in children(expr):yield from references(child)


def forwarding(node, buffer):
    s=node.specification
    if s['kind']=='buffer_alias':return s['outputs'][buffer]
    if s['kind']!='indicator':return None
    n=s['indicator'];i=s['inputs']
    index=({'main':0,'signal':1} if n in ('SF_PAIR','SF_MACD') else
           {'main':0,'plus_di':1,'minus_di':2} if n=='SF_ADX' else
           {'middle':0} if n=='SF_BANDS' else {'width':1} if n=='SF_BANDWIDTH' else {}).get(buffer)
    return i[index] if index is not None else None


def demand(graph,*,budget=None):
    budget=budget or HashBudget()
    wanted={}
    def need(name,b):
        bs=wanted.setdefault(name,set())
        if b in bs:return
        bs.add(b);node=graph.nodes[name];target=forwarding(node,b)
        deps=((target['node'],target['buffer']),) if target else node.buffers[b].dependencies
        for peer,buf in deps:need(peer,buf)
    for name,b in references(graph.document['expression']):need(name,b)
    nodes={}
    # Canonical hashes use buffer identities, so transparent forwarding shares
    # downstream kernels without asserting arbitrary algebraic equivalence.
    def canon(value,structural=False):
        if type(value) is dict:
            if 'node' in value and 'buffer' in value:
                m=nodes[value['node']].buffers[value['buffer']]
                return {**{k:canon(v,structural) for k,v in value.items() if k not in ('node','buffer')},
                        'buffer_identity':m.structural_identity if structural else m.identity}
            return {k:canon(v,structural) for k,v in value.items()}
        if type(value) is list:return [canon(v,structural) for v in value]
        return value
    for name in graph.order:
        if name not in wanted:continue
        old=graph.nodes[name];s=deepcopy(old.specification);bs=wanted[name]
        targets={b:forwarding(old,b) for b in bs}
        if all(targets.values()):
            s=dict(kind='buffer_alias',instrument=s['instrument'],timeframe=s['timeframe'],outputs=targets)
            deps=tuple(sorted({(t['node'],t['buffer']) for t in targets.values()}))
        else:
            deps=old.dependencies
        # Dependencies of a common kernel remain together even when it computes
        # extra internal outputs. Its conservative scratch/work is not discounted.
        sid=budget.hash(dict(calendar=graph.document['calendar'],types=graph.document['types'],policy=library.POLICY,spec=canon(s,True),
            parameters={k:{a:b for a,b in v.items() if a!='value'} for k,v in graph.document['parameters'].items()}))
        iid=budget.hash(dict(calendar=graph.document['calendar'],types=graph.document['types'],policy=library.POLICY,spec=canon(s),parameters=graph.document['parameters']))
        metas={}
        for b in sorted(bs):
            m=old.buffers[b]
            if s['kind']=='buffer_alias':
                target=s['outputs'][b];parent=nodes[target['node']].buffers[target['buffer']]
                m=replace(m,minimum=parent.minimum,maximum_domain_minimum=parent.maximum_domain_minimum,
                    warmup=parent.warmup,seed=parent.seed,dependencies=((target['node'],target['buffer']),),
                    identity=parent.identity,structural_identity=parent.structural_identity)
            else:
                if deps:
                    current={k:kernels.resolve(v,graph.document['parameters']) for k,v in s.get('parameters',{}).items()}
                    local=kernels.minimum(s['indicator'],current) if s['kind']=='indicator' else None
                    if local is not None:
                        req=max(nodes[p].buffers[q].minimum for p,q in deps)+local-1
                        # Keep the approved maximum-domain bound, including domains
                        # of upstream periods. Never understate categorical cost.
                        m=replace(m,minimum=req,warmup=req)
                m=replace(m,identity=budget.hash(dict(node=iid,buffer=b)),
                          structural_identity=budget.hash(dict(node=sid,buffer=b)))
            metas[b]=m
        nodes[name]=replace(old,specification=s,dependencies=deps,buffers=metas,identity=iid,structural_identity=sid)
    return Graph(graph.document,tuple(n for n in graph.order if n in nodes),nodes,graph.root_type,
                 {n:tuple(sorted(bs)) for n,bs in wanted.items()})


def compile_graph(envelope):
    try:
        variants=library.alternatives(envelope)
        selected={k:c['value'] for k,c in envelope['categories'].items()}
        graph=next(g for assignment,g in variants if assignment==selected)
        planned=None;budget=HashBudget()
        for assignment,variant in variants:
            candidate=demand(variant,budget=budget);enforce(candidate,envelope['profile'],budget=budget)
            if assignment==selected:planned=candidate
        return planned
    except (ValueError,KeyError,TypeError) as exc:
        if isinstance(exc,errors.InvalidDocument):raise
        raise errors.InvalidDocument(str(exc)) from exc


def describe(envelope, observations=1):
    if type(observations) is not int or not 1<=observations<=100000:raise ValueError('bounded observation count')
    variants=library.alternatives(envelope);reports=[]
    for assignment,old in variants:
        graph=demand(old);indicators=[n for n in graph.nodes.values() if n.specification['kind']=='indicator']
        seen=set();work=0;scratch=0;union={}
        for n in indicators:union.setdefault(n.identity,set()).update(n.buffers)
        for n in indicators:
            if n.identity in seen:continue
            seen.add(n.identity);s=n.specification;buffers=union[n.identity]
            p={k:kernels.resolve(v,graph.document['parameters']) for k,v in s['parameters'].items()}
            for k,v in s['parameters'].items():
                if k in kernels.PERIOD_KEYS:p[k]=max(kernels.options(v,graph.document['parameters'],*kernels.index_bounds(k),internal=True))
            work+=kernels.cost(s['indicator'],observations,p,buffers)
            scratch=max(scratch,kernels.scratch(s['indicator'],observations,p,buffers))
        cells=observations*len({(n.identity,b) for n in graph.nodes.values() for b in n.buffers})
        reports.append(dict(assignment=assignment,declared_nodes=len(old.document['nodes']),expanded_nodes=len(old.nodes),
            planned_nodes=len(graph.nodes),unique_planned_nodes=len({n.identity for n in graph.nodes.values()}),
            aliases=sum(n.specification['kind']=='buffer_alias' for n in graph.nodes.values()),
            requested_buffers=sum(map(len,graph.requested.values())),unique_kernel_nodes=len(seen),
            root_buffers=[dict(node=n,buffer=b,minimum=graph.nodes[n].buffers[b].minimum,
                               maximum_domain_minimum=graph.nodes[n].buffers[b].maximum_domain_minimum)
                          for n,b in references(graph.document['expression'])],
            kernel_work_bound=work,vector_cells_bound=cells,kernel_scratch_entries_bound=scratch,
            note='Bounds assume observations per context; kernel-only work excludes audit/context/AST/proofs. Runtime budgets remain authoritative.'))
    return dict(policy=library.POLICY,variants=reports,
        conservative_kernel_work=max(r['kernel_work_bound'] for r in reports),
        conservative_vector_cells=max(r['vector_cells_bound'] for r in reports),
        conservative_root_history=max((b['maximum_domain_minimum'] for r in reports for b in r['root_buffers']),default=1))


def complexity(graph,*,budget=None):
    budget=budget or HashBudget()
    nodes={n.identity:n for n in graph.nodes.values()}
    kernels=sum(n.specification['kind']=='indicator' for n in nodes.values())
    edges={(n.identity,graph.nodes[p].buffers[b].identity) for n in nodes.values() for p,b in n.dependencies}
    # Count canonical AST queries. A closed shift-one read of a numerical source
    # transparently represents its expression, already queried by its consumers.
    refs=set()
    query_items=0
    def query(expr,context=None):
        nonlocal query_items
        query_items+=1
        if query_items>4096:raise errors.InvalidDocument('absolute canonical query item limit')
        if type(expr) is dict and expr.get('kind')=='series_ref':
            node=graph.nodes[expr['node']];target=forwarding(node,expr['buffer'])
            if target:return query(dict(expr,**target),context)
            spec=node.specification
            if expr['shift']==1 and spec['kind'] in ('numeric_source','derived_source'):
                return query(spec['expression'],(spec['instrument'],spec['timeframe']))
            return dict(kind='buffer_query',identity=node.buffers[expr['buffer']].identity,shift=expr['shift'])
        if type(expr) is dict:return {k:query(v,context) if type(v) in (dict,list) else v for k,v in expr.items()}
        if type(expr) is list:return [query(v,context) for v in expr]
        return expr
    def scan(expr):
        if expr.get('kind') in ('series_ref','price_ref','indicator_ref','period_ref','highest','lowest')+temporal.OPERATORS:refs.add(budget.hash(query(expr)))
        for child in children(expr):scan(child)
    for node in nodes.values():
        spec=node.specification
        if spec['kind'] in ('numeric_source','derived_source'):scan(spec['expression'])
    scan(graph.document['expression'])
    return dict(effective_nodes=len(nodes),effective_kernels=kernels,effective_edges=len(edges),effective_references=len(refs))


def enforce(graph,profile,*,budget=None):
    try:r=complexity(graph,budget=budget)
    except ValueError as exc:
        if isinstance(exc,errors.InvalidDocument):raise
        raise errors.InvalidDocument(str(exc)) from exc
    if r['effective_nodes']>32:raise errors.InvalidDocument('effective node limit (32)')
    if r['effective_kernels']>(16 if profile=='legacy' else 18):raise errors.InvalidDocument('effective unique kernel limit')
    if r['effective_edges']>64:raise errors.InvalidDocument('effective edge limit')
    if r['effective_references']>(16 if profile=='legacy' else 18):raise errors.InvalidDocument('effective canonical reference limit')
    if len({(n.identity,b) for n in graph.nodes.values() for b in n.buffers})>64:raise errors.InvalidDocument('effective requested buffer limit')
    return r


def temporal_requirements(envelope):
    """History remains a per-context vector; never add M5 counts to H1 counts."""
    phases=[];variants=library.alternatives(envelope,metrics=phases);result=[]
    def scan(expr,operators):
        if expr.get('kind') in temporal.SELECTIONS:
            operators.append(dict(kind=expr['kind'],instrument=expr['instrument'],sampling_timeframe=expr['timeframe'],previous_sessions=expr.get('sessions',expr.get('session',0)),history='calendar session-indexed; no scalar lookback guarantee'))
        elif expr.get('kind') in temporal.INTERACTIONS:
            k=expr['kind'];count=1
            if k in ('retest','touch_episodes'):
                field='max_lookback' if k=='retest' else 'period';count=max(temporal.parameters.options(expr[field],params,1,temporal.MAX_RETEST if k=='retest' else temporal.MAX_CONTACT_WINDOW))+1
            operators.append(dict(kind=k,instrument=expr['instrument'],sampling_timeframe=expr['timeframe'],maximum_path_observations=count,knowledge='at analyzed candle opening'))
        elif expr.get('kind') in temporal.STRUCTURES:
            k=expr['kind']
            if k in temporal.PIVOTS:
                l,r=temporal.sides(expr,params,True);count=l+r+1
            else:
                key='max_lookback' if k=='confirmed_pivot' else 'origin_offset' if k=='pivot_at_origin' else 'target_offset'
                count=max(temporal.parameters.options(expr[key],params,0,temporal.MAX_OFFSET if k=='structural_line' else temporal.MAX_SEARCH))+1
            operators.append(dict(kind=k,instrument=expr['instrument'],sampling_timeframe=expr['timeframe'],maximum_path_observations=count))
        elif expr.get('kind') in temporal.OPERATORS:
            k=expr['kind'];key='max_lookback' if k=='bars_since' else 'offset' if k=='at_offset' else 'period'
            n=1 if k in temporal.CROSS else max(temporal.parameters.options(expr[key],params,0 if k=='at_offset' else 1,temporal.MAX_WINDOW if k in temporal.SEQUENCES and k!='bars_since' else temporal.MAX_TRANSITIONS if k in temporal.SEQUENCE else temporal.MAX_OFFSET))
            operators.append(dict(kind=k,instrument=expr['instrument'],sampling_timeframe=expr['timeframe'],maximum_path_observations=n if k in temporal.SEQUENCES and k!='bars_since' else n+1))
        for child in children(expr):scan(child,operators)
    for index,(assignment,graph) in enumerate(variants):
        params=graph.document['parameters'];operators=[]
        for node in graph.nodes.values():
            if node.specification['kind'] in ('numeric_source','derived_source'):scan(node.specification['expression'],operators)
        scan(graph.document['expression'],operators)
        result.append(dict(assignment=assignment,operators=operators,root_history_context=phases[index]['root_history_context'],minimum_same_context_root_observations=phases[index]['root_minimum_history'],maximum_same_context_root_observations=phases[index]['root_maximum_history'],source_buffers=[dict(node=n,buffer=b,instrument=m.context[0],timeframe=m.context[1],minimum=m.minimum,maximum_domain_minimum=m.maximum_domain_minimum) for n,node in graph.nodes.items() for b,m in node.buffers.items()]))
    return dict(version=temporal.VERSION,history_units='per explicit context; no cross-timeframe scalar total',variants=result)
