"""Versioned integrated admission; complete validation precedes demand/dedup."""
from copy import deepcopy
from dataclasses import dataclass
from . import expressions as v1,expressions_v2 as v2,expressions_v3 as v3,expressions_v4 as v4
from . import selection_types as types
from .research import selection_contract as temporal
from .admission_budget import (Definitions,HashBudget,inspect_json,MAX_EXPANDED,MAX_DECLARED,MAX_STRUCTURAL_REFERENCES,MAX_STRUCTURAL_KERNELS)
from .composition_graph import (Buffer,Node,Graph,children,parameter_names,MAX_GRAPH_NODES,MAX_EDGES,
                                MAX_INDICATORS,MAX_COMPOSITION_DEPTH,MAX_VECTOR_CELLS,ESTIMATED_CELL_BYTES)
from .expression_types import owner
from .research.volume_dataset import metadata as volume_metadata
from .research import recurrent_indicators as indicators
from .research.indicator_registry import history_requirements

VERSION='sf-expression-16'


def legacy_parameters(parameters):
    return {k:{key:value for key,value in (dict(p,type='scalar',instrument=None) if p['type'] in types.EXTENDED else p).items() if key!='volume'} for k,p in parameters.items()}


def base(d,expression):
    return dict(version=v4.VERSION,registry='sf-indicators-1',types='sf-types-1',calendar=d['calendar'],primary=d['primary'],
                parameters=legacy_parameters(d['parameters']),constraints=[],evaluation='strict_calendar_snapshot',expression=expression)


def normalize(d):
    v1.exact(d,{'version','registry','types','calendar','evaluation','primary','parameters','constraints','nodes','expression'})
    if d['version']!=VERSION or d['registry']!=indicators.VERSION or d['types']!=types.VERSION or d['evaluation']!='strict_selection_snapshot':
        raise ValueError('unsupported statistical contract version/policy')
    if type(d['parameters']) is not dict or len(d['parameters'])>32:raise ValueError('parameter limit')
    params={}
    for name,p in d['parameters'].items():
        v1.identifier(name);v1.exact(p,{'type','instrument','mode','value','domain'}|({'volume'} if 'volume' in p else set()))
        types.literal_type(p['type'],p['instrument'],p.get('volume'))
        if p['mode'] not in ('fixed','variable') or type(p['domain']) is not list or len(p['domain'])>64:raise ValueError('parameter domain limit')
        value=types.literal(p['value'],p['type']);domain=sorted(set(types.literal(v,p['type']) for v in p['domain']),key=lambda x:x if p['type'] in ('integer','boolean') else v1.number(x))
        if p['mode']=='fixed' and domain or p['mode']=='variable' and value not in domain:raise ValueError('parameter outside domain')
        params[name]=dict(p,value=value,domain=domain)
        if 'volume' in p:params[name]['volume']=volume_metadata(p['volume'])
    d=dict(d,parameters=params)
    v4.validate(base(d,dict(kind='constant',type='scalar',instrument=None,value=0)))
    if type(d['constraints']) is not list or len(d['constraints'])>32:raise ValueError('constraint limit')
    for c in d['constraints']:
        v1.exact(c,{'left','op','right'});v1.identifier(c['left']);v1.identifier(c['right'])
        if c['left'] not in params or c['right'] not in params or c['op'] not in ('lt','le'):raise ValueError('unknown constraint')
        a,b=params[c['left']],params[c['right']]
        t=types.compatible(types.literal_type(a['type'],a['instrument'],a.get('volume')),types.literal_type(b['type'],b['instrument'],b.get('volume')))
        if t.kind=='boolean':raise ValueError('boolean ordering forbidden')
        av,bv=v1.number(a['value']),v1.number(b['value'])
        if not (av<bv if c['op']=='lt' else av<=bv):raise ValueError('constraint violated')
    definitions=d['nodes']
    if type(definitions) is not dict or not 0<=len(definitions)<=MAX_DECLARED:raise ValueError('graph node limit')
    normalized={}
    for name,spec in definitions.items():
        v1.identifier(name)
        if name.startswith('SFINT_'):raise ValueError('reserved internal node namespace')
        if type(spec) is not dict:raise ValueError('node object required')
        kind=spec.get('kind')
        if kind=='volume_source':
            v1.exact(spec,{'kind','instrument','timeframe','source'});spec=dict(spec,source=volume_metadata(spec['source']))
            if spec['source']['instrument']!=spec['instrument']:raise ValueError('volume source instrument mismatch')
        elif kind=='ohlc_source':v1.exact(spec,{'kind','instrument','timeframe'})
        elif kind=='numeric_source':v1.exact(spec,{'kind','instrument','timeframe','expression'})
        elif kind=='indicator':
            v1.exact(spec,{'kind','instrument','timeframe','indicator','formula','parameters','inputs'})
            name_formula=spec['indicator']
            if type(name_formula) is not str or name_formula not in indicators.FORMULAS or spec['formula']!=indicators.FORMULAS[name_formula]:raise ValueError('unknown formula')
            if type(spec['inputs']) is not list or len(spec['inputs'])!=indicators.input_count(name_formula):raise ValueError('public input arity')
            if name_formula not in indicators.PUBLIC:raise ValueError('private formula')
            for inp in spec['inputs']:v1.exact(inp,{'node','buffer'});v1.identifier(inp['node']);v1.identifier(inp['buffer'])
            spec=dict(spec,parameters=indicators.normalize_parameters(name_formula,spec['parameters'],params))
        else:raise ValueError('unsupported user node kind')
        v2.instrument(spec['instrument'])
        if type(spec['timeframe']) is not str or spec['timeframe'] not in v4.FRAMES:raise ValueError('unsupported timeframe')
        normalized[name]=spec
    count=0
    def public_refs(n,depth=1):
        nonlocal count
        count+=1
        if type(n) is not dict or depth>v3.MAX_DEPTH or count>v3.MAX_NODES:raise ValueError('public AST complexity/cycle limit')
        if n.get('kind')=='indicator_ref':raise ValueError('integrated indicators require explicit registered DAG nodes')
        if n.get('kind')=='series_ref':
            v1.exact(n,{'kind','node','buffer','shift'});peer=v1.identifier(n['node'])
            if peer.startswith('SFINT_') or peer not in normalized:raise ValueError('private or unknown public dependency')
        for child in children(n):public_refs(child,depth+1)
    for spec in normalized.values():
        if spec['kind']=='numeric_source':public_refs(spec['expression'])
        if spec['kind']=='indicator':
            if any(i['node'] not in normalized for i in spec['inputs']):raise ValueError('private or unknown indicator input')
    public_refs(d['expression'])
    if not normalized and not temporal.contains(d['expression'],temporal.INTERACTIONS+temporal.SELECTIONS):raise ValueError('graph requires nodes or an implicit-candle interaction')
    return dict(d,nodes=normalized)


def expand(d):
    from .research import statistical_indicators as statistical,oscillator_indicators as oscillators,volatility_indicators as volatility,volume_indicators as volume
    definitions=Definitions(deepcopy(d['nodes']));recipes={};counter=0
    def generated(spec):
        nonlocal counter
        name=f'SFINT_{counter}';counter+=1;definitions[name]=spec;return name
    def indicator(spec,name,source,period):
        return dict(kind='indicator',instrument=spec['instrument'],timeframe=spec['timeframe'],indicator=name,
                    formula=statistical.FORMULAS[name],parameters=dict(period=period),inputs=[source])
    def ref(name):return dict(kind='series_ref',node=name,buffer='main',shift=1)
    def op(kind,*args):return dict(kind=kind,args=list(args))
    for name in sorted(d['nodes']):
        spec=d['nodes'][name]
        if spec['kind']!='indicator' or spec['indicator'] not in statistical.DERIVED:continue
        recipes[name]=spec;source=spec['inputs'][0];period=spec['parameters']['period'];kind=spec['indicator']
        if kind in ('DEMA','TEMA'):
            first=generated(indicator(spec,'EMA',source,period))
            second=generated(indicator(spec,'EMA',dict(node=first,buffer='main'),period))
            expression=op('add',ref(first),op('sub',ref(first),ref(second)))
            if kind=='TEMA':
                third=generated(indicator(spec,'EMA',dict(node=second,buffer='main'),period))
                two=dict(kind='constant',type='scalar',instrument=None,value=2)
                expression=op('add',op('add',ref(first),op('mul',two,op('sub',ref(first),ref(second)))),op('sub',ref(third),ref(second)))
            definitions[name]=dict(kind='derived_source',instrument=spec['instrument'],timeframe=spec['timeframe'],expression=expression)
        else:
            half=generated(indicator(spec,'WMA',source,dict(derive='half_floor',arg=period)))
            whole=generated(indicator(spec,'WMA',source,period))
            blend=generated(dict(kind='numeric_source',instrument=spec['instrument'],timeframe=spec['timeframe'],
                                 expression=op('add',ref(half),op('sub',ref(half),ref(whole)))))
            definitions[name]=indicator(spec,'WMA',dict(node=blend,buffer='value'),dict(derive='isqrt_floor',arg=period))
    for layer in (oscillators,volatility,volume,indicators):definitions,recipes=layer.expand(definitions,recipes)
    return definitions,recipes


def expression_type(n,triples):
    k=n['kind'];ts=[r[1] for r in triples]
    if k in ('highest','lowest'):
        v1.exact(n,{'kind','instrument','timeframe','period','offset','series'})
        if ts[0].kind=='boolean' or getattr(ts[0],'observation_context',None):raise ValueError('unsupported historical quantity')
        v2.instrument(n['instrument'])
        if n['timeframe'] not in v4.FRAMES:raise ValueError('historical timeframe')
        return types.ValueType(ts[0].kind,owner(ts[0],types.ValueType('scalar',n['instrument'])),getattr(ts[0],'volume',None),getattr(ts[0],'origins',()),getattr(ts[0],'contexts',()),getattr(ts[0],'rate_context',None))
    if k in ('not','convert'):
        v1.exact(n,{'kind','arg'} if k=='not' else {'kind','arg','to'})
        if k=='not':
            if ts[0].kind!='boolean':raise ValueError('NOT requires boolean')
            return types.boolean(ts[0])
        if getattr(ts[0],'observation_context',None):raise ValueError('no implicit observation quantity conversion')
        if (ts[0].kind,n['to']) not in (('percent','scalar'),('scalar','percent'),('integer','percent')):raise ValueError('unsupported quantity conversion')
        return types.ValueType(n['to'],ts[0].instrument,getattr(ts[0],'volume',None),getattr(ts[0],'origins',()),getattr(ts[0],'contexts',()),getattr(ts[0],'rate_context',None))
    if k=='if_then_else':
        v1.exact(n,{'kind','condition','then','else'})
        if ts[0].kind!='boolean':raise ValueError('conditional guard must be boolean')
        t=types.compatible(ts[1],ts[2])
        if t.kind=='boolean':return types.boolean(*ts)
        if len(getattr(ts[0],'origins',()))>1:raise ValueError('multi-source boolean guard cannot coerce numerical provenance')
        return types.lift(types.ValueType(t.kind,owner(*ts),types.tag(*ts),tuple(sorted({o for a in ts for o in getattr(a,'origins',())})),tuple(sorted({c for a in ts for c in getattr(a,'contexts',())})),getattr(t,'rate_context',None),getattr(t,'observation_context',None)))
    v1.exact(n,{'kind','args'})
    if k not in v3.ARITHMETIC+v3.COMPARISONS+('and','or'):raise ValueError('unknown AST operator')
    if not (2<=len(ts)<=8 if k in ('and','or') else len(ts)==(1 if k=='abs' else 2)):raise ValueError('operator arity')
    if k in v3.ARITHMETIC:return types.arithmetic(k,*ts)
    if k in v3.COMPARISONS:
        t=types.compatible(*ts)
        if t.kind=='boolean' and k not in ('eq','ne'):raise ValueError('boolean ordering')
        return types.boolean(*ts)
    if any(t.kind!='boolean' for t in ts):raise ValueError('logical boolean operands required')
    return types.boolean(*ts)


def compile_graph(document,*,budget=None,metrics=None):
    try:
        inspect_json(document)
        return _compile(document,budget=budget,metrics=metrics)
    except ValueError as exc:
        if isinstance(exc,v4.InvalidDocument):raise
        raise v4.InvalidDocument(str(exc)) from exc


def _compile(d,*,budget=None,metrics=None):
    from time import perf_counter
    metrics=metrics if metrics is not None else {}
    budget=budget or HashBudget()
    began=perf_counter();d=normalize(d);temporal.audit(d);metrics['validation_seconds']=perf_counter()-began
    began=perf_counter();definitions,recipes=expand(d);metrics['expansion_seconds']=perf_counter()-began
    canonical_seconds=0.0
    def hashed(value):
        nonlocal canonical_seconds
        began=perf_counter();result=budget.hash(value);canonical_seconds+=perf_counter()-began;return result
    began=perf_counter()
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
        if kind=='volume_source':v1.exact(n,{'kind','instrument','timeframe','source'});edges=[]
        elif kind=='ohlc_source':v1.exact(n,{'kind','instrument','timeframe'});edges=[]
        elif kind in ('numeric_source','derived_source'):
            v1.exact(n,{'kind','instrument','timeframe','expression'});edges=scan(n['expression'])
        elif kind=='buffer_alias':
            v1.exact(n,{'kind','instrument','timeframe','outputs'})
            edges=[]
            for key,inp in n['outputs'].items():
                v1.identifier(key);v1.exact(inp,{'node','buffer'});v1.identifier(inp['node']);v1.identifier(inp['buffer']);edges.append((inp['node'],inp['buffer']))
        elif kind=='indicator':
            v1.exact(n,{'kind','instrument','timeframe','indicator','formula','parameters','inputs'})
            if type(n['indicator']) is not str or n['indicator'] not in indicators.FORMULAS or n['formula']!=indicators.FORMULAS[n['indicator']]:
                raise v4.InvalidDocument('unknown indicator/formula version')
            n['parameters']=indicators.normalize_parameters(n['indicator'],n['parameters'],d['parameters'],internal=True)
            if type(n['inputs']) is not list or len(n['inputs'])!=indicators.input_count(n['indicator']):raise v4.InvalidDocument('indicator input arity')
            for inp in n['inputs']:v1.exact(inp,{'node','buffer'});v1.identifier(inp['node']);v1.identifier(inp['buffer'])
            edges=[(v['node'],v['buffer']) for v in n['inputs']];stats['indicators']+=1
        else:raise v4.InvalidDocument('unknown source node kind')
        v2.instrument(n['instrument'])
        if type(n['timeframe']) is not str or n['timeframe'] not in v4.FRAMES:raise v4.InvalidDocument('source timeframe unsupported')
        if any(peer not in definitions for peer,b in edges):raise v4.InvalidDocument('unknown dependency node')
        raw_edges[name]=tuple(sorted(set(edges)));stats['edges']+=len(raw_edges[name])
        if stats['edges']>MAX_EDGES:raise v4.InvalidDocument('incremental edge limit')
    if stats['edges']>MAX_EDGES or stats['indicators']>MAX_STRUCTURAL_KERNELS:raise v4.InvalidDocument('dependency/indicator limit')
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
        vals=indicators.options(value,d['parameters'],low,high,internal=True)
        return deepcopy(value),indicators.resolve(value,d['parameters']),max(vals)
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
        if k=='constant':
            v1.exact(n,{'kind','value','type','instrument'}|({'volume'} if 'volume' in n else set()));t=types.literal_type(n['type'],n['instrument'],n.get('volume'));result=dict(n,value=types.literal(n['value'],n['type']))
            if 'volume' in result:result['volume']=volume_metadata(result['volume'])
        elif k=='parameter':
            v1.exact(n,{'kind','name'});key=v1.identifier(n['name'])
            if key not in d['parameters']:raise ValueError('unknown parameter')
            p=d['parameters'][key];t=types.literal_type(p['type'],p['instrument'],p.get('volume'));result=dict(n)
        elif k=='series_ref':
            v1.exact(n,{'kind','node','buffer','shift'});v1.identifier(n['node']);v1.identifier(n['buffer'])
            shift,current,largest=index(n['shift'],1,10000);meta=buffer(n['node'],n['buffer'],context)
            if meta.type is None:raise v4.InvalidDocument('OHLC is not a numeric buffer')
            result=dict(n,shift=shift);t=meta.type
            req=meta.minimum+current-1;maximum=meta.maximum_domain_minimum+largest-1
            effective=1+nodes[n['node']].effective_depth
        elif k in temporal.SELECTIONS:
            temporal.normalize(n,d['parameters']);v2.instrument(n['instrument'])
            if n['timeframe'] not in temporal.FRAMES:raise ValueError('selection requires intraday timeframe')
            if context is not None:raise ValueError('session selectors are root consumers, not indicator input vectors')
            child=expression(n['arg'],None,depth+1,nesting) if 'arg' in n else None
            if child:owner(child[1],types.ValueType('scalar',n['instrument']))
            if child and getattr(child[1],'structural_context',None):raise ValueError('historical structural selection is deferred')
            if k=='select_at':t=child[1]
            elif k=='same_time_volume':
                if child[1].kind!='volume' or not getattr(child[1],'volume',None):raise ValueError('explicit typed volume required')
                if nodes[n['arg']['node']].specification['kind']!='volume_source' or n['arg']['buffer']!='value' or n['arg']['shift']!=1:raise ValueError('comparable volume requires direct current source buffer')
                t=types.ValueType('scalar',child[1].instrument,None,child[1].origins,child[1].contexts)
            elif k=='session_metric':
                t=types.ValueType('duration_seconds',n['instrument']) if n['metric'].endswith('seconds') else types.ValueType('integer',n['instrument'],observation_context=(n['instrument'],n['timeframe'],d['calendar']['identity'],n['metric']))
            else:t=types.boolean()
            result=dict(n,**({'arg':child[0]} if child else {}))
            req=child[2] if child else 1;maximum=child[3] if child else 1
            effective=1+(child[4] if child else 0);expansion=1+(child[5] if child else 0)*(n.get('sessions',0)+1)
        elif k in temporal.INTERACTIONS:
            temporal.normalize(n,d['parameters']);v2.instrument(n['instrument'])
            if n['timeframe'] not in v4.FRAMES:raise ValueError('unknown interaction timeframe')
            if context is not None:raise ValueError('interactions cannot feed numeric sources')
            inputs=n['args'] if k in temporal.ATOMS else [n['arg']]
            triples=[expression(a,None,depth+1,nesting) for a in inputs]
            t=types.interaction_type(k,[a[1] for a in triples],(n['instrument'],n['timeframe']),d['calendar']['identity'])
            result=dict(n,**({'args':[a[0] for a in triples]} if k in temporal.ATOMS else {'arg':triples[0][0]}))
            req=max(a[2] for a in triples);maximum=max(a[3] for a in triples);effective=1+max(a[4] for a in triples);expansion=1+sum(a[5] for a in triples)
            if k in temporal.ATOMS:
                lag=n['reference']!='fixed';minimum=2 if k=='breakout' or k=='touch' and n['direction_basis']=='previous_close' else 1
                req=max(minimum,req+lag);maximum=max(minimum,maximum+lag)
            else:
                field='max_lookback' if k=='retest' else 'period';_,current,largest=index(n[field],1,temporal.MAX_RETEST if k=='retest' else temporal.MAX_CONTACT_WINDOW)
                extra=current if k=='retest' else current-1+(n['boundary']=='started');maxextra=largest if k=='retest' else largest-1+(n['boundary']=='started')
                req+=extra;maximum+=maxextra;expansion=1+(maxextra+1)*triples[0][5]
        elif k in temporal.STRUCTURES:
            temporal.normalize(n,d['parameters']);v2.instrument(n['instrument'])
            if n['timeframe'] not in v4.FRAMES:raise ValueError('unknown structural timeframe')
            if context is not None:raise ValueError('structures cannot feed numeric sources')
            inputs=n['args'] if k=='structural_line' else [n['arg']]
            triples=[expression(a,None,depth+1,nesting) for a in inputs]
            t=types.structural_type(k,[a[1] for a in triples],(n['instrument'],n['timeframe']),d['calendar']['identity'],n.get('output'))
            result=dict(n,**({'args':[a[0] for a in triples]} if k=='structural_line' else {'arg':triples[0][0]}))
            req=max(a[2] for a in triples);maximum=max(a[3] for a in triples);effective=1+max(a[4] for a in triples);expansion=1+sum(a[5] for a in triples)
            if k in temporal.PIVOTS:
                l,r=temporal.sides(n,d['parameters']);lm,rm=temporal.sides(n,d['parameters'],True)
                req+=l+r;maximum+=lm+rm;expansion=1+(lm+rm+1)*triples[0][5]
            elif k=='confirmed_pivot':
                _,v,m=index(n['max_lookback'],0,temporal.MAX_SEARCH);req+=v;maximum+=m;expansion=1+(m+1)*triples[0][5]
            elif k=='pivot_at_origin':
                _,v,m=index(n['origin_offset'],0,temporal.MAX_SEARCH);req+=v;maximum+=m;expansion=1+(m+1)*triples[0][5]
            else:
                _,v,m=index(n['target_offset'],0,temporal.MAX_OFFSET);req=max(req,v+1);maximum=max(maximum,m+1)
        elif k in temporal.SEQUENCES:
            temporal.normalize(n,d['parameters']);v2.instrument(n['instrument'])
            if n['timeframe'] not in v4.FRAMES:raise ValueError('unknown sequence sampling timeframe')
            if context is not None:raise ValueError('sequence results cannot feed numeric sources')
            sampling=(n['instrument'],n['timeframe']);child=expression(n['arg'],None,depth+1,nesting)
            t=types.sequence_type(k,child[1],sampling,d['calendar']['identity'])
            key='max_lookback' if k=='bars_since' else 'period'
            _,current,largest=index(n[key],1,temporal.MAX_OFFSET if k=='bars_since' else temporal.MAX_WINDOW)
            extra=current if k=='bars_since' else current-1;maxextra=largest if k=='bars_since' else largest-1
            result=dict(n,arg=child[0]);req=child[2]+extra;maximum=child[3]+maxextra
            effective=1+child[4];expansion=1+(maxextra+1)*child[5]
        elif k in temporal.OPERATORS:
            temporal.normalize(n,d['parameters']);v2.instrument(n['instrument'])
            if n['timeframe'] not in v4.FRAMES:raise ValueError('unknown temporal sampling timeframe')
            sampling=(n['instrument'],n['timeframe'])
            if context is not None and sampling!=context:raise ValueError('numeric source sampling context mismatch')
            inputs=n['args'] if k in temporal.CROSS else [n['arg']]
            triples=[expression(child,None,depth+1,nesting) for child in inputs]
            if context is not None and any(c!=context for child in triples for c in getattr(child[1],'contexts',())):
                raise ValueError('multitimeframe temporal compositions are root-only; per-context chains remain explicit')
            t=types.temporal_type(k,[child[1] for child in triples],sampling)
            result=dict(n,**({'args':[child[0] for child in triples]} if k in temporal.CROSS else {'arg':triples[0][0]}))
            current=largest=1
            if k not in temporal.CROSS:
                key='offset' if k=='at_offset' else 'period'
                _,current,largest=index(n[key],0 if k=='at_offset' else 1,temporal.MAX_TRANSITIONS if k in temporal.SEQUENCE else temporal.MAX_OFFSET)
            req=max(child[2] for child in triples)+current
            maximum=max(child[3] for child in triples)+largest
            effective=1+max(child[4] for child in triples)
            expansion=1+(largest+1)*sum(child[5] for child in triples)
        elif k in ('price_ref','indicator_ref','period_ref'):
            if context is not None and ((n.get('instrument'),n.get('timeframe'))!=context or n.get('mode')!='closed'):
                raise v4.InvalidDocument('source requires closed observations in its own context')
            normalized_doc,legacy_type=v4.validate(base(d,n));result=normalized_doc['expression'];t=types.lift(types.ValueType(legacy_type.kind,legacy_type.instrument),(n['instrument'],n['timeframe']))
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
                child=expression(n['series'],context,depth+1,nesting+1);triples.append(child);actual['series']=child[0]
            elif 'args' in n:
                if type(n['args']) is not list or len(n['args'])>8:raise v4.InvalidDocument('operator arity')
                triples=[expression(a,context,depth+1,nesting) for a in n['args']]
                actual['args']=[r[0] for r in triples]
            for key in ('arg','condition','then','else'):
                if key in n:
                    child=expression(n[key],context,depth+1,nesting);triples.append(child);actual[key]=child[0]
            t=expression_type(n,triples);result=dict(n,**actual)
            if triples:
                req=max(r[2] for r in triples);maximum=max(r[3] for r in triples);effective=1+max(r[4] for r in triples);expansion=1+sum(r[5] for r in triples)
            if k in ('highest','lowest'):
                _,p,pmax=index(result['period'],1,v4.MAX_WINDOW);_,offset,omax=index(result['offset'],0,10000)
                result['period']=deepcopy(n['period']);result['offset']=deepcopy(n['offset'])
                req+=p+offset-1;maximum+=pmax+omax-1;expansion=1+pmax*triples[0][5]
            if k in ('and','or','not','if_then_else'):stats['groups']+=1
        if k in ('series_ref','price_ref','indicator_ref','period_ref','highest','lowest')+temporal.OPERATORS:
            references.add(hashed(result))
            if len(references)>MAX_STRUCTURAL_REFERENCES:raise v4.InvalidDocument('joint reference limit')
        if effective>v3.MAX_DEPTH or expansion>v4.MAX_EXPANSION or stats['groups']>v3.MAX_LOGICAL_GROUPS:
            raise v4.InvalidDocument('effective depth/expansion/logical limit')
        return result,t,req,maximum,effective,expansion
    def canonical(name,spec,instance):
        def replace(v):
            if type(v) is dict:
                if v.get('kind')=='series_ref':
                    return dict(v,node=nodes[v['node']].identity if instance else nodes[v['node']].structural_identity)
                if set(v)=={'node','buffer'}:
                    return dict(v,node=nodes[v['node']].identity if instance else nodes[v['node']].structural_identity)
                if instance and v.get('kind')=='parameter':return dict(kind='assigned_parameter',value=d['parameters'][v['name']]['value'])
                if instance and set(v)=={'parameter'}:return d['parameters'][v['parameter']]['value']
                if instance and set(v)=={'derive','arg'}:return indicators.resolve(v,d['parameters'])
                return {k:replace(x) for k,x in v.items()}
            if type(v) is list:return [replace(x) for x in v]
            return v
        spec=dict(executable=spec,recipe=recipes.get(name))
        used=parameter_names(spec)
        schemas={name:{k:v for k,v in d['parameters'][name].items() if instance or k!='value'} for name in sorted(used)}
        return hashed(dict(language=VERSION,types=d['types'],registry=indicators.VERSION,calendar=d['calendar'],policy=d['evaluation'],node=replace(spec),parameters=schemas))
    for name in order:
        spec=deepcopy(definitions[name]);context=(spec['instrument'],spec['timeframe']);kind=spec['kind']
        deps=raw_edges[name]
        for peer,b in deps:buffer(peer,b,context)
        indicator_depth=max((nodes[p].indicator_depth for p,b in deps),default=0)
        if kind=='volume_source':
            t=types.ValueType('volume',context[0],types.volume_unit(spec['source']));req=maximum=effective=1;seed='explicit_observed_volume';buffer_types={'value':t}
        elif kind=='ohlc_source':t=None;req=maximum=effective=1;seed='actual_calendar_OHLC';buffer_types={'ohlc':None}
        elif kind in ('numeric_source','derived_source'):
            expr,t,req,maximum,effective,expansion=expression(spec['expression'],context)
            if t.kind=='boolean':raise v4.InvalidDocument('boolean numeric source rejected')
            if t.instrument is not None and t.instrument!=context[0]:raise v4.InvalidDocument('numeric source instrument mismatch')
            t=types.lift(t,context);spec['expression']=expr;effective+=1;seed='typed_expression';buffer_types={'main' if kind=='derived_source' else 'value':t};stats['expansion']+=expansion
        elif kind=='buffer_alias':
            forwarded={b:buffer(i['node'],i['buffer'],context) for b,i in spec['outputs'].items()}
            buffer_types={b:m.type for b,m in forwarded.items()}
            req=max(m.minimum for m in forwarded.values());maximum=max(m.maximum_domain_minimum for m in forwarded.values())
            effective=1+max(nodes[p].effective_depth for p,b in deps);seed='independent_buffer_forwarding'
        else:
            sources=[buffer(i['node'],i['buffer'],context) for i in spec['inputs']]
            buffer_types=indicators.output_types(spec['indicator'],[s.type for s in sources],context[0],spec['parameters'])
            current={k:indicators.resolve(v,d['parameters']) for k,v in spec['parameters'].items()}
            largest=dict(current)
            for key,value in spec['parameters'].items():
                if key in indicators.PERIOD_KEYS:largest[key]=index(value,*indicators.index_bounds(key))[2]
            req=max(s.minimum for s in sources)+indicators.minimum(spec['indicator'],current)-1
            maximum=max(s.maximum_domain_minimum for s in sources)+indicators.minimum(spec['indicator'],largest)-1
            effective=1+max(nodes[peer].effective_depth for peer,b in deps);indicator_depth+=1
            seed=indicators.registry()[recipes.get(name,spec)['indicator']]['seed']
        if effective>v3.MAX_DEPTH or indicator_depth>MAX_COMPOSITION_DEPTH:raise v4.InvalidDocument('composition depth limit')
        buffer_types={b:types.lift(t,context) for b,t in buffer_types.items()}
        sid=canonical(name,spec,False);iid=canonical(name,spec,True)
        metas={b:Buffer(b,bt,req,maximum,hashed(dict(node=sid,buffer=b)),hashed(dict(node=iid,buffer=b)),context,deps,req,seed) for b,bt in buffer_types.items()}
        if kind=='buffer_alias':
            metas={b:Buffer(b,m.type,m.minimum,m.maximum_domain_minimum,hashed(dict(node=sid,buffer=b)),hashed(dict(node=iid,buffer=b)),context,
                       ((spec['outputs'][b]['node'],spec['outputs'][b]['buffer']),),m.warmup,m.seed) for b,m in forwarded.items()}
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
    user_nodes={name:dict(spec,expression=normalized[name]['expression']) if spec['kind']=='numeric_source' else spec for name,spec in d['nodes'].items()}
    normalized_doc=dict(d,nodes=user_nodes,expression=root)
    if len({(nodes[name].identity,b) for name,bs in requested.items() for b in bs})>64:raise ValueError('joint buffer budget exceeded')
    metrics.update(structural_references=len(references),expanded_nodes=len(nodes),edges=stats['edges'],declared_kernels=stats['indicators'],joint_nodes=stats['nodes'],canonical_seconds=canonical_seconds,graph_seconds=perf_counter()-began,hash_bytes=budget.bytes,hash_calls=budget.calls)
    contexts={(node.specification['instrument'],node.specification['timeframe']) for node in nodes.values()}
    def history_context(expr):
        if 'instrument' in expr and 'timeframe' in expr:contexts.add((expr['instrument'],expr['timeframe']))
        for child in children(expr):history_context(child)
    history_context(root)
    for node in nodes.values():
        if node.specification['kind'] in ('numeric_source','derived_source'):history_context(node.specification['expression'])
    uniform=len(contexts)==1
    metrics.update(root_history_context=next(iter(contexts)) if uniform else None,root_minimum_history=req if uniform else None,root_maximum_history=maximum if uniform else None)
    return Graph(normalized_doc,tuple(order),nodes,t,{k:tuple(sorted(v)) for k,v in requested.items()})

def identities(document):
    graph=compile_graph(document);d=graph.document;structure=deepcopy(d)
    for p in structure['parameters'].values():del p['value']
    return dict(expression=v2._hash(d),structure=v2._hash(structure),assignment=v2._hash({k:p['value'] for k,p in d['parameters'].items()}))
