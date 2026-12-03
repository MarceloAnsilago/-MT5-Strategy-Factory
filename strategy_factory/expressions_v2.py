"""Opt-in sf-expression-2 contexts; sf-expression-1 remains byte-for-byte intact."""
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal, DecimalException, localcontext
import hashlib
import json
import re
from . import expressions as v1
from .research.indicator_registry import VERSION as REGISTRY_VERSION, registry, history_requirements, values
from .research.causal_dataset import MINUTES, CausalDataset, timestamp
from datetime import timedelta

VERSION = 'sf-expression-2'
FIELDS = ('open','high','low','close','range','body','upper_wick','lower_wick','median','typical','weighted')


def instrument(value):
    if type(value) is not str or not re.fullmatch('[A-Z][A-Z0-9_]{0,31}', value):
        raise ValueError('invalid instrument identifier')
    return value


def frame(value):
    if type(value) is not str or value not in MINUTES:
        raise ValueError('unsupported timeframe')
    return value


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',',':'), allow_nan=False).encode()).hexdigest()


def _v1doc(expression, parameters=None, constraints=None):
    return dict(version=v1.VERSION, evaluation='new_bar_closed', parameters=parameters or {},
                constraints=constraints or [], expression=expression)


def _text(value):
    # Bound canonical expansion before entering the preserved v1 normalizer.
    try:
        d=v1.number(value)
    except DecimalException as exc:
        raise ValueError('invalid decimal range') from exc
    if d.copy_abs()>Decimal('1e30'):
        raise ValueError('numeric range exceeded')
    if abs(d.as_tuple().exponent)>80:
        raise ValueError('decimal scale exceeds v2 transport limit')
    text=v1.validate(_v1doc(dict(kind='constant', value=value, unit='scalar')))[0]['expression']['value']
    if len(text)>80:
        raise ValueError('canonical decimal too long')
    return text


def _dimension(unit, owner):
    if type(unit) is not str or unit not in v1.UNITS:
        raise ValueError('unknown unit')
    if unit in ('price','points','ticks'):
        instrument(owner)
    elif owner is not None:
        raise ValueError('scalar/percent literals cannot declare an instrument')
    return unit, frozenset([owner]) if owner else frozenset()


def validate(document):
    v1.exact(document, {'version','registry','evaluation','primary','parameters','constraints','expression'})
    if document['version'] != VERSION or document['registry'] != REGISTRY_VERSION or document['evaluation'] != 'decision_snapshot':
        raise ValueError('unsupported version, registry or evaluation')
    v1.exact(document['primary'], {'instrument','timeframe'})
    instrument(document['primary']['instrument']);frame(document['primary']['timeframe'])
    params = document['parameters']
    if type(params) is not dict or len(params)>32:
        raise ValueError('parameter limit')
    normalized, old_params = {}, {}
    for name,p in params.items():
        v1.identifier(name)
        v1.exact(p, {'type','mode','unit','instrument','value','domain'})
        _dimension(p['unit'],p['instrument'])
        if p['type'] not in ('integer','number'):
            raise ValueError('unknown parameter type')
        if type(p['domain']) is not list or len(p['domain'])>64:
            raise ValueError('bounded parameter domain required')
        if p['type']=='integer':
            if p['unit']!='scalar' or p['instrument'] is not None:
                raise ValueError('integer parameter must be scalar')
            for value in [p['value'],*p['domain']]:
                v1.integer(value,0,10000)
        old_params[name] = dict(mode=p['mode'],unit=p['unit'],value=_text(p['value']),
                                domain=[_text(v) for v in p['domain']])
    # Reuse existing domain normalization/assignment and constraint validation.
    checked,_=v1.validate(_v1doc(dict(kind='constant',value=0,unit='scalar'),old_params,document['constraints']))
    for name,p in params.items():
        normalized[name]=dict(checked['parameters'][name],type=p['type'],instrument=p['instrument'])
        if p['type']=='integer':
            normalized[name]['value']=int(normalized[name]['value'])
            normalized[name]['domain']=[int(v) for v in normalized[name]['domain']]
    for c in checked['constraints']:
        if params[c['left']]['instrument'] != params[c['right']]['instrument']:
            raise ValueError('cross-instrument constraint')
    def index(value,low,high):
        if type(value) is int:
            return v1.integer(value,low,high)
        v1.exact(value,{'parameter'})
        name=value['parameter'];v1.identifier(name)
        if name not in normalized or normalized[name]['type']!='integer':
            raise ValueError('typed integer parameter required')
        p=normalized[name]
        for option in [p['value'],*p['domain']]:
            v1.integer(option,low,high)
        return dict(parameter=name)
    count=0
    def visit(node,depth):
        nonlocal count
        count+=1
        if type(node) is not dict or depth>v1.MAX_DEPTH or count>v1.MAX_NODES:
            raise ValueError('AST complexity limit')
        k=node.get('kind')
        if k=='constant':
            v1.exact(node,{'kind','value','unit','instrument'})
            dim=_dimension(node['unit'],node['instrument'])
            return dict(node,value=_text(node['value'])),dim
        if k=='parameter':
            v1.exact(node,{'kind','name'});v1.identifier(node['name'])
            if node['name'] not in normalized:raise ValueError('unknown parameter')
            p=normalized[node['name']]
            return dict(node),_dimension(p['unit'],p['instrument'])
        if k in ('price_ref','indicator_ref'):
            common={'kind','instrument','timeframe','series','mode','shift'}
            v1.exact(node, common if k=='price_ref' else common|{'indicator','buffer','parameters'})
            instrument(node['instrument']);frame(node['timeframe'])
            if node['mode'] not in ('closed','forming'):
                raise ValueError('explicit candle mode required')
            shift=index(node['shift'],1,10000) if node['mode']=='closed' else index(node['shift'],0,0)
            result=dict(node,shift=shift)
            unit='price'
            if k=='price_ref':
                if node['series'] not in FIELDS:raise ValueError('unknown price series')
            else:
                if node['mode']!='closed':raise ValueError('forming indicators not implemented')
                name=node['indicator']
                if type(name) is not str or name not in registry():raise ValueError('unknown indicator')
                desc=registry()[name]
                if node['series'] not in desc['series'] or node['buffer'] not in desc['buffers']:
                    raise ValueError('unsupported series or buffer')
                v1.exact(node['parameters'],{'period'})
                result['parameters']=dict(period=index(node['parameters']['period'],2,500))
                unit=desc['unit']
            return result,(unit,frozenset([node['instrument']]))
        if k=='convert':
            v1.exact(node,{'kind','arg','to'})
            arg,(unit,owners)=visit(node['arg'],depth+1)
            if (unit,node['to']) not in (('points','price'),('ticks','price'),('percent','scalar'),('scalar','percent')):
                raise ValueError('unsupported explicit conversion')
            # Point/tick conversion needs instrument metadata: deliberately not enabled.
            if node['to']=='price':raise ValueError('point/tick conversion requires future instrument metadata binding')
            return dict(node,arg=arg),(node['to'],owners)
        if k in ('abs','add','sub','mul','div','min','max'):
            v1.exact(node,{'kind','args'})
            if type(node['args']) is not list or len(node['args'])!=(1 if k=='abs' else 2):raise ValueError('arity')
            pairs=[visit(n,depth+1) for n in node['args']]
            units=[p[1][0] for p in pairs]
            owners=frozenset().union(*(p[1][1] for p in pairs))
            if len(owners)>1:raise ValueError('cross-instrument arithmetic is forbidden')
            # Use v1's dimensional algebra after adding instrument ownership above.
            dummy=dict(kind=k,args=[dict(kind='constant',value=1,unit=u) for u in units])
            _,unit=v1.validate(_v1doc(dummy))
            return dict(kind=k,args=[p[0] for p in pairs]),(unit,owners)
        raise ValueError('unknown AST node')
    expr,(unit,owners)=visit(document['expression'],1)
    result=dict(version=VERSION,registry=REGISTRY_VERSION,evaluation='decision_snapshot',
                primary=deepcopy(document['primary']),parameters=normalized,
                constraints=deepcopy(checked['constraints']),expression=expr)
    return result,(unit,next(iter(owners),None))


def identities(document):
    doc,_=validate(document)
    structure=deepcopy(doc)
    for p in structure['parameters'].values():del p['value']
    return dict(expression=_hash(doc),structure=_hash(structure),
                assignment=_hash({k:p['value'] for k,p in doc['parameters'].items()}))


def _resolved(node,parameters):
    if type(node) is dict and set(node)=={'parameter'}:
        return parameters[node['parameter']]['value']
    return node


def references(document):
    doc,_=validate(document);found={}
    def walk(n):
        if n['kind'] in ('price_ref','indicator_ref'):
            r=deepcopy(n);r['shift']=_resolved(r['shift'],doc['parameters'])
            if r['kind']=='indicator_ref':r['parameters']['period']=_resolved(r['parameters']['period'],doc['parameters'])
            found[_hash(r)]=r
        for a in n.get('args',[]):walk(a)
        if 'arg' in n:walk(n['arg'])
    walk(doc['expression'])
    return found


@dataclass(frozen=True)
class Observation:
    reference: str
    value: Decimal
    unit: str
    instrument: str
    timeframe: str
    opened: str
    available_at: str
    mode: str
    shift: int
    observed_until: str
    nominal_close: str
    history_sha256: str
    minimum_bars: int
    warmup_bars: int
    used_bars: int
    convergence_bars: None = None


@dataclass(frozen=True)
class Snapshot:
    version: str
    expression_identity: str
    decision: str
    observations: tuple


@dataclass(frozen=True)
class Quantity:
    value: Decimal
    unit: str
    instrument: str | None


def _price(bar,series):
    o,h,l,c=bar.open,bar.high,bar.low,bar.close
    with localcontext() as ctx:
        ctx.prec=34
        return number({'open':o,'high':h,'low':l,'close':c,'range':h-l,'body':abs(c-o),
                       'upper_wick':h-max(o,c),'lower_wick':min(o,c)-l,
                       'median':(h+l)/2,'typical':(h+l+c)/3,'weighted':(h+l+2*c)/4}[series])


# Bound to the v1 number checker to keep range/finite rules consistent.
number=v1.number


def build_snapshot(document,dataset,decision,*,opt_in=False):
    if opt_in is not True:raise ValueError('explicit offline opt-in required')
    doc,_=validate(document)
    if not isinstance(dataset,CausalDataset):raise ValueError('audited causal dataset required')
    if doc['primary']['instrument']!=dataset.symbol or MINUTES[doc['primary']['timeframe']]<MINUTES[dataset.period]:
        raise ValueError('primary context is unavailable')
    stamp=timestamp(decision)
    observations=[]
    for key,r in references(doc).items():
        bar=dataset.select(r['instrument'],r['timeframe'],r['mode'],r['shift'],decision)
        minimum=warmup=used=1
        unit='price'
        rows=(bar,)
        if r['kind']=='price_ref':
            value=_price(bar,r['series'])
        else:
            rows=dataset.history(r['instrument'],r['timeframe'],r['shift'],decision)
            req=history_requirements(r['indicator'],r['parameters']['period'])
            minimum,warmup=req['minimum_bars'],req['warmup_bars']
            used=len(rows)
            if used<warmup:raise ValueError('indicator history/warmup unavailable after gap or session')
            value=values(r['indicator'],[b.prices() for b in rows],r['parameters']['period'],r['buffer'])[-1]
            if value is None:raise ValueError('indicator unavailable')
            unit=registry()[r['indicator']]['unit']
        if bar.available>stamp:raise ValueError('future data is forbidden')
        history_hash=_hash([dict(opened=b.opened.isoformat(),closed=b.closed.isoformat(),
                                 prices={k:str(v) for k,v in b.prices().items()}) for b in rows])
        nominal_close=bar.opened+timedelta(minutes=MINUTES[r['timeframe']])
        observations.append(Observation(key,number(value),unit,r['instrument'],r['timeframe'],
                                        bar.opened.isoformat(),bar.available.isoformat(),r['mode'],r['shift'],
                                        bar.closed.isoformat(),nominal_close.isoformat(),history_hash,minimum,warmup,used))
    return Snapshot('sf-causal-snapshot-1',identities(doc)['expression'],stamp.isoformat(),tuple(observations))


def evaluate(document,dataset,decision,*,opt_in=False):
    snapshot=build_snapshot(document,dataset,decision,opt_in=opt_in)
    doc,(unit,owner)=validate(document)
    lookup={o.reference:o for o in snapshot.observations}
    def lower(n):
        k=n['kind']
        if k in ('price_ref','indicator_ref'):
            r=deepcopy(n);r['shift']=_resolved(r['shift'],doc['parameters'])
            if k=='indicator_ref':r['parameters']['period']=_resolved(r['parameters']['period'],doc['parameters'])
            observation=lookup[_hash(r)]
            return dict(kind='constant',value=str(observation.value),unit=observation.unit)
        if k=='parameter':
            p=doc['parameters'][n['name']]
            return dict(kind='constant',value=str(p['value']),unit=p['unit'])
        if k=='constant':return {key:n[key] for key in ('kind','value','unit')}
        if k=='convert':return dict(kind=k,to=n['to'],arg=lower(n['arg']))
        return dict(kind=k,args=[lower(a) for a in n['args']])
    context=dict(closed_bars=0,bars={},indicators={},point_size=None,tick_size=None)
    result=v1.evaluate(_v1doc(lower(doc['expression'])),context,opt_in=True)
    return Quantity(result.value,unit,owner)
