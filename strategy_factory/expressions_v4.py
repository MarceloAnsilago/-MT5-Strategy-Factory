"""sf-expression-4: calendar periods and bounded historical numeric reducers."""
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal, DecimalException
import operator

from . import expressions as v1, expressions_v2 as v2, expressions_v3 as v3
from .expression_types import ValueType, owner
from .research.causal_dataset import MINUTES, timestamp
from .research.trading_calendar import VERSION as CALENDAR_VERSION, DataUnavailable
from .research.calendar_series import CalendarDataset, SeriesContext

VERSION='sf-expression-4'
FRAMES=tuple(MINUTES)+('D1','W1','MN1','SESSION')
MAX_WINDOW, MAX_NESTING, MAX_EXPANSION = 256, 2, 4096
InvalidDocument=v3.InvalidDocument
EvaluationError=v3.EvaluationError
EvaluationLimitError=v3.EvaluationLimitError


def _base(d, expression):
    return dict(version=v3.VERSION,registry=d['registry'],types=d['types'],evaluation='strict_snapshot',
                primary=d['primary'],parameters=d['parameters'],constraints=d['constraints'],expression=expression)


def _placeholder(t):
    def const(kind,value=1,instrument=None): return dict(kind='constant',type=kind,instrument=instrument,value=value)
    if t.kind in ('price','distance','points','ticks'): return const(t.kind,instrument=t.instrument)
    if t.instrument is None: return const(t.kind,True if t.kind=='boolean' else 1)
    p=const('price',instrument=t.instrument)
    cond=dict(kind='gt',args=[p,p])
    if t.kind=='boolean': return cond
    if t.kind=='integer': return dict(kind='if_then_else',condition=cond,then=const('integer'),**{'else':const('integer')})
    scalar=dict(kind='indicator_ref',instrument=t.instrument,timeframe='M5',series='close',mode='closed',shift=1,
                indicator='RSI',buffer='main',parameters=dict(period=2))
    return dict(kind='convert',arg=scalar,to='percent') if t.kind=='percent' else scalar


def _prepare(document):
    v1.exact(document,{'version','registry','types','evaluation','calendar','primary','parameters','constraints','expression'})
    if document['version']!=VERSION or document['evaluation']!='strict_calendar_snapshot':
        raise InvalidDocument('unsupported calendar expression version/policy')
    v1.exact(document['calendar'],{'version','identity'})
    identity=document['calendar']['identity']
    if document['calendar']['version']!=CALENDAR_VERSION or type(identity) is not str or len(identity)!=64 or any(c not in '0123456789abcdef' for c in identity):
        raise InvalidDocument('explicit versioned calendar fingerprint required')
    checked,_=v3.validate(_base(document,dict(kind='constant',type='scalar',instrument=None,value=0)))
    d=dict(document,parameters=checked['parameters'],constraints=checked['constraints'])
    stats=dict(nodes=0,groups=0);refs=set();types={}
    def index(value,low,high):
        if type(value) is int:return v1.integer(value,low,high),value
        v1.exact(value,{'parameter'});name=v1.identifier(value['parameter'])
        if name not in d['parameters'] or d['parameters'][name]['type']!='integer':raise InvalidDocument('integer query parameter required')
        p=d['parameters'][name]
        for v in [p['value'],*p['domain']]:v1.integer(v,low,high)
        return dict(parameter=name),max([p['value'],*p['domain']])
    def frame(value):
        if type(value) is not str or value not in FRAMES:raise InvalidDocument('unsupported calendar timeframe')
    def visit(n,depth,nesting):
        stats['nodes']+=1
        if type(n) is not dict or depth>v3.MAX_DEPTH or stats['nodes']>v3.MAX_NODES:raise InvalidDocument('AST complexity limit')
        k=n.get('kind');expansion=1
        if k in ('highest','lowest'):
            v1.exact(n,{'kind','instrument','timeframe','period','offset','series'})
            v2.instrument(n['instrument']);frame(n['timeframe'])
            if nesting>=MAX_NESTING:raise InvalidDocument('historical query nesting limit')
            period,maximum=index(n['period'],1,MAX_WINDOW);offset,_=index(n['offset'],0,10000)
            series,t,e=visit(n['series'],depth+1,nesting+1)
            if t.kind=='boolean':raise InvalidDocument('historical reducer requires numeric series')
            instrument=owner(t,ValueType('scalar',n['instrument']))
            result=dict(n,period=period,offset=offset,series=series);t=ValueType(t.kind,instrument)
            expansion=1+maximum*e
        elif k in ('price_ref','indicator_ref','period_ref'):
            common={'kind','instrument','timeframe','mode','shift','series'}
            fields=common|({'indicator','buffer','parameters'} if k=='indicator_ref' else {'select','candle_timeframe'} if k=='period_ref' else set())
            v1.exact(n,fields);v2.instrument(n['instrument']);frame(n['timeframe'])
            if n['mode'] not in ('closed','forming'):raise InvalidDocument('explicit closed/forming mode required')
            shift,_=index(n['shift'],0,0) if n['mode']=='forming' else index(n['shift'],1,10000)
            result=dict(n,shift=shift)
            if k=='indicator_ref':
                if n['mode']!='closed':raise InvalidDocument('forming indicators not implemented')
                v1.exact(n['parameters'],{'period'});period,_=index(n['parameters']['period'],2,500)
                result['parameters']=dict(period=period)
                dummy=deepcopy(result);dummy['timeframe']='M5';dummy['shift']=1
                dummy['parameters']['period']=2
                _,t=v3.validate(_base(d,dummy))
            else:
                if k=='period_ref':
                    if n['timeframe'] not in ('D1','W1','MN1','SESSION') or n['select'] not in ('aggregate','first_candle','last_closed_candle'):
                        raise InvalidDocument('invalid period selection')
                    v2.frame(n['candle_timeframe'])
                    if n['series']=='count' and n['select']!='aggregate':raise InvalidDocument('count requires aggregate selection')
                if n['series'] not in v2.FIELDS and not (k=='period_ref' and n['series']=='count'):
                    raise InvalidDocument('unknown period price series')
                semantic='integer' if n['series']=='count' else 'distance' if n['series'] in ('range','body','upper_wick','lower_wick') else 'price'
                t=ValueType(semantic,n['instrument'])
        else:
            children={};child_types={};exps=[]
            if type(k) is not str:raise InvalidDocument('node kind must be a string')
            if 'args' in n:
                if type(n['args']) is not list or len(n['args'])>8:raise InvalidDocument('operator arity')
                triples=[visit(a,depth+1,nesting) for a in n['args']]
                children['args']=[a for a,t,e in triples];child_types['args']=[t for a,t,e in triples];exps.extend(e for a,t,e in triples)
            for key in ('arg','condition','then','else'):
                if key in n:
                    a,t,e=visit(n[key],depth+1,nesting);children[key]=a;child_types[key]=t;exps.append(e)
            dummy=dict(n,**{key:[_placeholder(t) for t in ts] if key=='args' else _placeholder(ts) for key,ts in child_types.items()})
            normalized,t=v3.validate(_base(d,dummy))
            result=dict(normalized['expression'],**children)
            if k in ('and','or','not','if_then_else'):stats['groups']+=1
            expansion=1+sum(exps)
        if k in ('price_ref','indicator_ref','period_ref','highest','lowest'):
            refs.add(v2._hash(result))
            if len(refs)>v3.MAX_REFERENCES:raise InvalidDocument('reference/query limit')
        if stats['groups']>v3.MAX_LOGICAL_GROUPS or expansion>MAX_EXPANSION:
            raise InvalidDocument('logical group or expanded observation limit')
        types[id(result)]=t
        return result,t,expansion
    expr,t,expansion=visit(d['expression'],1,0)
    return dict(d,expression=expr),t,types,dict(stats,expansion=expansion)


def _validated(document):
    try:return _prepare(document)
    except ValueError as exc:
        if isinstance(exc,InvalidDocument):raise
        raise InvalidDocument(str(exc)) from exc


def validate(document):
    d,t,_,_=_validated(document);return d,t


def identities(document):
    d,_=validate(document);structure=deepcopy(d)
    for p in structure['parameters'].values():del p['value']
    return dict(expression=v2._hash(d),structure=v2._hash(structure),assignment=v2._hash({k:p['value'] for k,p in d['parameters'].items()}))


@dataclass(frozen=True)
class Missing:
    reason:str
    context:str=''


@dataclass(frozen=True)
class Snapshot:
    version:str
    expression_identity:str
    calendar_identity:str
    decision:str
    observations:tuple
    unavailable:tuple
    work:int
    cached_values:int


@dataclass(frozen=True)
class Evaluation:
    status:str
    type:ValueType
    value:Decimal|bool|None
    snapshot:Snapshot
    def __bool__(self):raise TypeError('inspect status and value explicitly')


def evaluate(document,dataset,decision,*,opt_in=False,max_work=v3.MAX_EVALUATION_WORK):
    if opt_in is not True:raise ValueError('explicit offline opt-in required')
    d,result_type,types,stats=_validated(document)
    if not isinstance(dataset,CalendarDataset):raise TypeError('CalendarDataset required')
    v1.integer(max_work,1,v3.MAX_EVALUATION_WORK)
    if dataset.calendar is not None and dataset.calendar.identity!=d['calendar']['identity']:
        raise InvalidDocument('calendar identity mismatch')
    context=SeriesContext(dataset,decision,max_work=max_work);memo={};missing={}
    def resolve(v):return d['parameters'][v['parameter']]['value'] if type(v) is dict else v
    def ref(n):
        r=deepcopy(n);r['shift']=resolve(r['shift'])
        if r['kind']=='indicator_ref':r['parameters']['period']=resolve(r['parameters']['period'])
        return r
    def numeric(k,values):
        expr=dict(kind=k,args=[dict(kind='constant',unit='scalar',value=str(v)) for v in values])
        ctx=dict(closed_bars=0,bars={},indicators={},point_size=None,tick_size=None)
        try:return v1.evaluate(v2._v1doc(expr),ctx,opt_in=True).value
        except (ValueError,DecimalException) as exc:raise EvaluationError(str(exc)) from exc
    def ev(n,at):
        context.charge();key=(v2._hash(n),at)
        if key in memo:return memo[key]
        k=n['kind']
        try:
            if k=='constant':value=n['value'] if n['type']=='boolean' else v1.number(n['value'])
            elif k=='parameter':
                p=d['parameters'][n['name']];value=p['value'] if p['type']=='boolean' else v1.number(p['value'])
            elif k in ('price_ref','indicator_ref','period_ref'):value=context.read(ref(n),at)
            elif k in ('highest','lowest'):
                if n['instrument']!=dataset.symbol:raise DataUnavailable('instrument_unavailable')
                window=context.window(n['timeframe'],resolve(n['period']),resolve(n['offset']),at)
                vals=[ev(n['series'],slot.end) for slot in window]
                value=next((v for v in vals if isinstance(v,Missing)),None)
                if value is None:value=max(vals) if k=='highest' else min(vals)
            else:
                if k=='if_then_else':vals=[ev(n[x],at) for x in ('condition','then','else')]
                elif k in ('not','convert'):vals=[ev(n['arg'],at)]
                else:vals=[ev(a,at) for a in n['args']]
                value=next((v for v in vals if isinstance(v,Missing)),None)
                if value is None:
                    if k=='if_then_else':value=vals[1] if vals[0] else vals[2]
                    elif k=='not':value=not vals[0]
                    elif k=='and':value=all(vals)
                    elif k=='or':value=any(vals)
                    elif k in v3.COMPARISONS:value={'gt':operator.gt,'lt':operator.lt,'ge':operator.ge,'le':operator.le,'eq':operator.eq,'ne':operator.ne}[k](*vals)
                    elif k=='convert':value=numeric('div' if n['to']=='scalar' else 'mul',[vals[0],Decimal(100)])
                    else:value=numeric(k,vals)
        except DataUnavailable as exc:
            value=Missing(exc.reason,exc.context);missing[(key,exc.reason)]=value
        memo[key]=value
        return value
    if dataset.calendar is None:
        value=Missing('calendar_unknown');missing['calendar']=value
    elif dataset.calendar.status(decision)=='calendar_unknown':
        value=Missing('calendar_unknown');missing['calendar']=value
    else:value=ev(d['expression'],timestamp(decision))
    snapshot=Snapshot('sf-calendar-snapshot-1',identities(d)['expression'],d['calendar']['identity'],timestamp(decision).isoformat(),
                      tuple(context.proofs.values()),tuple(missing.values()),context.work,len(memo))
    return Evaluation('unavailable' if isinstance(value,Missing) else 'available',result_type,None if isinstance(value,Missing) else value,snapshot)
