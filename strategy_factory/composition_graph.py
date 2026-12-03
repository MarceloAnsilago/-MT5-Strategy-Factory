"""Compile explicit numeric/OHLC DAGs without changing earlier AST contracts."""
from copy import deepcopy
from dataclasses import dataclass
from . import expressions as v1,expressions_v2 as v2,expressions_v3 as v3,expressions_v4 as v4
from .expression_types import ValueType
from .research import composed_indicators as indicators
from .research.indicator_registry import history_requirements

VERSION='sf-expression-5'
MAX_GRAPH_NODES,MAX_EDGES,MAX_INDICATORS,MAX_COMPOSITION_DEPTH=32,64,16,8
MAX_VECTOR_CELLS,ESTIMATED_CELL_BYTES=100000,512


def base(d,expression):
    return dict(
        version=v4.VERSION,registry='sf-indicators-1',types=d['types'],calendar=d['calendar'],primary=d['primary'],
        parameters=d['parameters'],constraints=d['constraints'],evaluation='strict_calendar_snapshot',expression=expression)


def children(n):
    result=[]
    if 'args' in n:
        if type(n['args']) is not list or len(n['args'])>8:raise v4.InvalidDocument('operator arity')
        result.extend(n['args'])
    for key in ('arg','condition','then','else'):
        if key in n:result.append(n[key])
    if n.get('kind') in ('highest','lowest'):
        v1.exact(n,{'kind','instrument','timeframe','period','offset','series'});result.append(n['series'])
    return result


def parameter_names(value):
    if type(value) is not dict:return set()
    if value.get('kind')=='parameter':return {value['name']}
    if set(value)=={'parameter'}:return {value['parameter']}
    result=set()
    for v in value.values():
        if type(v) is dict:result|=parameter_names(v)
        elif type(v) is list:
            for a in v:result|=parameter_names(a)
    return result


@dataclass(frozen=True)
class Buffer:
    name:str
    type:ValueType|None
    minimum:int
    maximum_domain_minimum:int
    structural_identity:str
    identity:str
    context:tuple
    dependencies:tuple
    warmup:int
    seed:str
    convergence:None=None

    @property
    def nature(self):return 'ohlc' if self.type is None else 'numeric'
    @property
    def unit(self):return 'OHLC<price>' if self.type is None else self.type.unit
    @property
    def availability(self):return 'closed_expected_candle_and_dependencies_ready'


@dataclass(frozen=True)
class Node:
    specification:dict
    dependencies:tuple
    buffers:dict
    structural_identity:str
    identity:str
    effective_depth:int
    indicator_depth:int


@dataclass(frozen=True)
class Graph:
    document:dict
    order:tuple
    nodes:dict
    root_type:ValueType
    requested:dict


def compile_graph(document):
    try:return _compile(document)
    except ValueError as exc:
        if isinstance(exc,v4.InvalidDocument):raise
        raise v4.InvalidDocument(str(exc)) from exc


def _compile(d):
    v1.exact(d,{'version','registry','types','calendar','evaluation','primary','parameters','constraints','nodes','expression'})
    if d['version']!=VERSION or d['registry']!=indicators.VERSION or d['evaluation']!='strict_composed_snapshot':
        raise v4.InvalidDocument('unsupported composition version/registry/policy')
    checked,_=v4.validate(base(d,dict(kind='constant',type='scalar',instrument=None,value=0)))
    d=dict(d,parameters=checked['parameters'],constraints=checked['constraints'])
    definitions=d['nodes']
    if type(definitions) is not dict or not 1<=len(definitions)<=MAX_GRAPH_NODES:raise v4.InvalidDocument('graph node limit')
    raw_edges={};stats=dict(nodes=len(definitions),groups=0,expansion=0,edges=0,indicators=0);references=set()
    scan_count=0
    def scan(n,depth=1):
        nonlocal scan_count
        scan_count+=1
        if scan_count>v3.MAX_NODES:raise v4.InvalidDocument('dependency AST scan limit')
        if type(n) is not dict or depth>v3.MAX_DEPTH:raise v4.InvalidDocument('source AST depth/cycle')
        if n.get('kind')=='series_ref':
            v1.exact(n,{'kind','node','buffer','shift'});v1.identifier(n['node']);v1.identifier(n['buffer'])
            return [(n['node'],n['buffer'])]
        result=[]
        for child in children(n):result.extend(scan(child,depth+1))
        return result
    for name,n in definitions.items():
        v1.identifier(name)
        if type(n) is not dict:raise v4.InvalidDocument('graph node must be object')
        kind=n.get('kind')
        if kind=='ohlc_source':v1.exact(n,{'kind','instrument','timeframe'});edges=[]
        elif kind=='numeric_source':v1.exact(n,{'kind','instrument','timeframe','expression'});edges=scan(n['expression'])
        elif kind=='indicator':
            v1.exact(n,{'kind','instrument','timeframe','indicator','formula','parameters','inputs'})
            if type(n['indicator']) is not str or n['indicator'] not in indicators.FORMULAS or n['formula']!=indicators.FORMULAS[n['indicator']]:
                raise v4.InvalidDocument('unknown indicator/formula version')
            v1.exact(n['parameters'],{'period'})
            if type(n['inputs']) is not list or len(n['inputs'])!=1:raise v4.InvalidDocument('indicator requires one explicit input')
            for inp in n['inputs']:v1.exact(inp,{'node','buffer'});v1.identifier(inp['node']);v1.identifier(inp['buffer'])
            edges=[(v['node'],v['buffer']) for v in n['inputs']];stats['indicators']+=1
        else:raise v4.InvalidDocument('unknown source node kind')
        v2.instrument(n['instrument'])
        if type(n['timeframe']) is not str or n['timeframe'] not in v4.FRAMES:raise v4.InvalidDocument('source timeframe unsupported')
        if any(peer not in definitions for peer,b in edges):raise v4.InvalidDocument('unknown dependency node')
        raw_edges[name]=tuple(sorted(set(edges)));stats['edges']+=len(raw_edges[name])
    if stats['edges']>MAX_EDGES or stats['indicators']>MAX_INDICATORS:raise v4.InvalidDocument('dependency/indicator limit')
    states={};order=[]
    def visit(name,depth=1):
        if depth>v3.MAX_DEPTH:raise v4.InvalidDocument('dependency depth limit')
        if states.get(name)==1:raise v4.InvalidDocument('dependency cycle')
        if states.get(name)==2:return
        states[name]=1
        for peer,b in raw_edges[name]:visit(peer,depth+1)
        states[name]=2;order.append(name)
    for name in sorted(definitions):visit(name)
    nodes={};requested={};normalized={}
    def index(value,low,high):
        if type(value) is int:return v1.integer(value,low,high),value,value
        v1.exact(value,{'parameter'});name=v1.identifier(value['parameter'])
        if name not in d['parameters'] or d['parameters'][name]['type']!='integer':raise v4.InvalidDocument('integer index parameter required')
        p=d['parameters'][name]
        for option in [p['value'],*p['domain']]:v1.integer(option,low,high)
        return dict(parameter=name),p['value'],max([p['value'],*p['domain']])
    def buffer(peer,buf,context=None):
        if peer not in nodes or buf not in nodes[peer].buffers:raise v4.InvalidDocument('unknown dependency buffer')
        meta=nodes[peer].buffers[buf]
        if context is not None and meta.context!=context:raise v4.InvalidDocument('composition requires same instrument and timeframe')
        requested.setdefault(peer,set()).add(buf)
        return meta
    def expression(n,context=None,depth=1,nesting=0):
        stats['nodes']+=1
        if type(n) is not dict or depth>v3.MAX_DEPTH or stats['nodes']>v3.MAX_NODES:raise v4.InvalidDocument('joint graph/AST complexity limit')
        k=n.get('kind');req=maximum=1;effective=1;expansion=1
        if k=='series_ref':
            v1.exact(n,{'kind','node','buffer','shift'});v1.identifier(n['node']);v1.identifier(n['buffer'])
            shift,current,largest=index(n['shift'],1,10000);meta=buffer(n['node'],n['buffer'],context)
            if meta.type is None:raise v4.InvalidDocument('OHLC is not a numeric buffer')
            result=dict(n,shift=shift);t=meta.type
            req=meta.minimum+current-1;maximum=meta.maximum_domain_minimum+largest-1
            effective=1+nodes[n['node']].effective_depth
        elif k in ('price_ref','indicator_ref','period_ref'):
            if context is not None and ((n.get('instrument'),n.get('timeframe'))!=context or n.get('mode')!='closed'):
                raise v4.InvalidDocument('source requires closed observations in its own context')
            normalized_doc,t=v4.validate(base(d,n));result=normalized_doc['expression']
            _,shift,shiftmax=index(result['shift'],0,10000)
            req=max(1,shift);maximum=max(1,shiftmax)
            if k=='indicator_ref':
                _,p,pmax=index(result['parameters']['period'],2,500)
                req=history_requirements(result['indicator'],p)['minimum_bars']+shift-1
                maximum=history_requirements(result['indicator'],pmax)['minimum_bars']+shiftmax-1
        else:
            actual={};dummy=dict(n);triples=[]
            if type(k) is not str:raise v4.InvalidDocument('unknown AST kind')
            if k in ('highest','lowest'):
                v1.exact(n,{'kind','instrument','timeframe','period','offset','series'})
                if nesting>=v4.MAX_NESTING:raise v4.InvalidDocument('historical nesting limit')
                if context is not None and (n.get('instrument'),n.get('timeframe'))!=context:raise v4.InvalidDocument('historical source context mismatch')
                child=expression(n['series'],context,depth+1,nesting+1);triples.append(child);actual['series']=child[0];dummy['series']=v4._placeholder(child[1])
            elif 'args' in n:
                if type(n['args']) is not list or len(n['args'])>8:raise v4.InvalidDocument('operator arity')
                triples=[expression(a,context,depth+1,nesting) for a in n['args']]
                actual['args']=[r[0] for r in triples];dummy['args']=[v4._placeholder(r[1]) for r in triples]
            for key in ('arg','condition','then','else'):
                if key in n:
                    child=expression(n[key],context,depth+1,nesting);triples.append(child);actual[key]=child[0];dummy[key]=v4._placeholder(child[1])
            normalized_doc,t=v4.validate(base(d,dummy));result=dict(normalized_doc['expression'],**actual)
            if triples:
                req=max(r[2] for r in triples);maximum=max(r[3] for r in triples);effective=1+max(r[4] for r in triples);expansion=1+sum(r[5] for r in triples)
            if k in ('highest','lowest'):
                _,p,pmax=index(result['period'],1,v4.MAX_WINDOW);_,offset,omax=index(result['offset'],0,10000)
                req+=p+offset-1;maximum+=pmax+omax-1;expansion=1+pmax*triples[0][5]
            if k in ('and','or','not','if_then_else'):stats['groups']+=1
        if k in ('series_ref','price_ref','indicator_ref','period_ref','highest','lowest'):
            references.add(v2._hash(result))
            if len(references)>v3.MAX_REFERENCES:raise v4.InvalidDocument('joint reference limit')
        if effective>v3.MAX_DEPTH or expansion>v4.MAX_EXPANSION or stats['groups']>v3.MAX_LOGICAL_GROUPS:
            raise v4.InvalidDocument('effective depth/expansion/logical limit')
        return result,t,req,maximum,effective,expansion
    def canonical(spec,instance):
        def replace(v):
            if type(v) is dict:
                if v.get('kind')=='series_ref':
                    return dict(v,node=nodes[v['node']].identity if instance else nodes[v['node']].structural_identity)
                if set(v)=={'node','buffer'}:
                    return dict(v,node=nodes[v['node']].identity if instance else nodes[v['node']].structural_identity)
                if instance and v.get('kind')=='parameter':return dict(kind='assigned_parameter',value=d['parameters'][v['name']]['value'])
                if instance and set(v)=={'parameter'}:return d['parameters'][v['parameter']]['value']
                return {k:replace(x) for k,x in v.items()}
            if type(v) is list:return [replace(x) for x in v]
            return v
        used=parameter_names(spec)
        schemas={name:{k:v for k,v in d['parameters'][name].items() if instance or k!='value'} for name in sorted(used)}
        return v2._hash(dict(language=VERSION,types=d['types'],registry=indicators.VERSION,calendar=d['calendar'],policy=d['evaluation'],node=replace(spec),parameters=schemas))
    for name in order:
        spec=deepcopy(definitions[name]);context=(spec['instrument'],spec['timeframe']);kind=spec['kind']
        deps=raw_edges[name]
        for peer,b in deps:buffer(peer,b,context)
        indicator_depth=max((nodes[p].indicator_depth for p,b in deps),default=0)
        if kind=='ohlc_source':t=None;req=maximum=effective=1;seed='actual_calendar_OHLC';buffers=['ohlc']
        elif kind=='numeric_source':
            expr,t,req,maximum,effective,expansion=expression(spec['expression'],context)
            if t.kind=='boolean':raise v4.InvalidDocument('boolean numeric source rejected')
            if t.instrument is not None and t.instrument!=context[0]:raise v4.InvalidDocument('numeric source instrument mismatch')
            t=ValueType(t.kind,context[0]);spec['expression']=expr;effective+=1;seed='typed_expression';buffers=['value'];stats['expansion']+=expansion
        else:
            p,current,largest=index(spec['parameters']['period'],2,500);spec['parameters']=dict(period=p)
            source=buffer(*deps[0],context)
            t=indicators.output_type(spec['indicator'],source.type,context[0])
            req=source.minimum+indicators.minimum(spec['indicator'],current)-1
            maximum=source.maximum_domain_minimum+indicators.minimum(spec['indicator'],largest)-1
            effective=1+nodes[deps[0][0]].effective_depth;indicator_depth+=1
            seed=indicators.registry()[spec['indicator']]['seed'];buffers=indicators.registry()[spec['indicator']]['buffers']
        if effective>v3.MAX_DEPTH or indicator_depth>MAX_COMPOSITION_DEPTH:raise v4.InvalidDocument('composition depth limit')
        sid=canonical(spec,False);iid=canonical(spec,True)
        metas={b:Buffer(b,t,req,maximum,v2._hash(dict(node=sid,buffer=b)),v2._hash(dict(node=iid,buffer=b)),context,deps,req,seed) for b in buffers}
        nodes[name]=Node(spec,deps,metas,sid,iid,effective,indicator_depth);normalized[name]=spec
    root,t,req,maximum,effective,expansion=expression(d['expression']);stats['expansion']+=expansion
    if stats['expansion']>v4.MAX_EXPANSION:raise v4.InvalidDocument('joint historical expansion limit')
    roots=scan(root);reachable=set()
    def mark(name):
        if name in reachable:return
        if name not in nodes:raise v4.InvalidDocument('unknown root source')
        reachable.add(name)
        for peer,b in raw_edges[name]:mark(peer)
    for name,b in roots:mark(name)
    if reachable!=set(nodes):raise v4.InvalidDocument('unreferenced graph definitions are not permitted')
    normalized_doc=dict(d,nodes=normalized,expression=root)
    return Graph(normalized_doc,tuple(order),nodes,t,{k:tuple(sorted(v)) for k,v in requested.items()})


def identities(document):
    graph=compile_graph(document);d=graph.document;structure=deepcopy(d)
    for p in structure['parameters'].values():del p['value']
    return dict(expression=v2._hash(d),structure=v2._hash(structure),assignment=v2._hash({k:p['value'] for k,p in d['parameters'].items()}))
