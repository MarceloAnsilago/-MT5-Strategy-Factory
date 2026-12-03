"""SF-O12.1 opt-in typed numeric AST. Offline only; no code generation."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
import hashlib
import json
import re

VERSION = 'sf-expression-1'
UNITS = {'price', 'points', 'ticks', 'percent', 'scalar'}
MAX_DEPTH, MAX_NODES = 16, 128


def exact(obj, keys):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ValueError('unexpected contract fields')


def number(value):
    if type(value) not in (int, float, str, Decimal):
        raise ValueError('finite decimal required')
    if len(str(value)) > 80:
        raise ValueError('numeric literal too long')
    try:
        result = Decimal(str(value))
        if not result.is_finite() or abs(result) > Decimal('1e30'):
            raise ValueError('numeric range exceeded')
        return result
    except InvalidOperation as exc:
        raise ValueError('invalid decimal') from exc


def identifier(value):
    if type(value) is not str or not re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,63}', value):
        raise ValueError('invalid identifier')
    return value


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('integer outside limits')
    return value


@dataclass(frozen=True)
class Quantity:
    value: Decimal
    unit: str


def validate(document):
    exact(document, {'version', 'evaluation', 'parameters', 'constraints', 'expression'})
    if document['version'] != VERSION or document['evaluation'] != 'new_bar_closed':
        raise ValueError('unsupported version or evaluation policy')
    params = document['parameters']
    if type(params) is not dict or len(params) > 32:
        raise ValueError('parameter limit')
    normalized = {}
    def decimal_text(v):
        d = number(v)
        with localcontext() as ctx:
            ctx.prec = 80
            return '0' if d == 0 else format(d.normalize(), 'f')
    for name, p in params.items():
        identifier(name);exact(p, {'mode', 'unit', 'value', 'domain'})
        if type(p['unit']) is not str or p['unit'] not in UNITS or p['mode'] not in ('fixed', 'variable'):
            raise ValueError('invalid parameter type')
        domain = p['domain']
        if type(domain) is not list or len(domain) > 64:
            raise ValueError('bounded discrete domain required')
        domain = sorted(set(decimal_text(v) for v in domain), key=Decimal)
        value = decimal_text(p['value'])
        if (p['mode'] == 'fixed' and domain) or (p['mode'] == 'variable' and value not in domain):
            raise ValueError('parameter outside domain')
        normalized[name] = dict(mode=p['mode'], unit=p['unit'], value=value, domain=domain)
    constraints = document['constraints']
    if type(constraints) is not list or len(constraints) > 32:
        raise ValueError('constraint limit')
    for c in constraints:
        exact(c, {'left', 'op', 'right'})
        if type(c['left']) is not str or type(c['right']) is not str or c['left'] not in params or c['right'] not in params or c['op'] not in ('lt', 'le'):
            raise ValueError('unsupported parameter constraint')
        a,b = normalized[c['left']],normalized[c['right']]
        if a['unit'] != b['unit'] or not (Decimal(a['value']) < Decimal(b['value']) if c['op']=='lt' else Decimal(a['value']) <= Decimal(b['value'])):
            raise ValueError('parameter constraint violated')
    count = 0
    def visit(n, depth):
        nonlocal count
        count += 1
        if depth > MAX_DEPTH or count > MAX_NODES or type(n) is not dict:
            raise ValueError('AST complexity limit')
        kind = n.get('kind')
        if kind == 'constant':
            exact(n, {'kind','value','unit'})
            if type(n['unit']) is not str or n['unit'] not in UNITS: raise ValueError('unknown unit')
            return dict(n,value=decimal_text(n['value'])), n['unit']
        if kind == 'parameter':
            exact(n, {'kind','name'});identifier(n['name'])
            if n['name'] not in normalized: raise ValueError('unknown parameter')
            return dict(n), normalized[n['name']]['unit']
        if kind in ('bar','indicator'):
            keys = {'kind','shift','field'} if kind=='bar' else {'kind','shift','name','period'}
            exact(n,keys);integer(n['shift'],1,10000)
            if kind=='bar':
                if n['field'] not in ('open','high','low','close','range','body'): raise ValueError('unknown bar field')
                unit='price'
            else:
                if n['name'] not in ('EMA','SMA','RSI','ADX'): raise ValueError('unknown indicator')
                integer(n['period'],2,500)
                unit='price' if n['name'] in ('EMA','SMA') else 'scalar'
            return dict(n),unit
        if kind == 'convert':
            exact(n,{'kind','to','arg'});arg,unit=visit(n['arg'],depth+1)
            if (unit,n['to']) not in (('points','price'),('ticks','price'),('percent','scalar'),('scalar','percent')):
                raise ValueError('unsupported explicit conversion')
            return dict(n,arg=arg),n['to']
        if kind in ('abs','add','sub','mul','div','min','max'):
            exact(n,{'kind','args'})
            if type(n['args']) is not list or len(n['args']) != (1 if kind=='abs' else 2): raise ValueError('arity')
            pairs=[visit(a,depth+1) for a in n['args']];units=[p[1] for p in pairs]
            unit=units[0]
            if kind in ('add','sub','min','max') and units[0]!=units[1]: raise ValueError('incompatible dimensions')
            if kind=='mul':
                if 'scalar' not in units: raise ValueError('multiplication needs scalar')
                unit=units[1] if units[0]=='scalar' else units[0]
            if kind=='div':
                if units[1]=='scalar': unit=units[0]
                elif units[0]==units[1]: unit='scalar'
                else: raise ValueError('incompatible division')
            return dict(kind=kind,args=[p[0] for p in pairs]),unit
        raise ValueError('unknown AST node')
    ast,unit=visit(document['expression'],1)
    return dict(version=VERSION,evaluation='new_bar_closed',parameters=normalized,
                constraints=constraints,expression=ast),unit


def fingerprint(document):
    doc,_=validate(document)
    return hashlib.sha256(json.dumps(doc,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def requirements(document):
    doc,_=validate(document);bars=0;indicators=set()
    def walk(n):
        nonlocal bars
        if n['kind']=='bar': bars=max(bars,n['shift'])
        if n['kind']=='indicator':
            # Conservative reference warmup, not a native equivalence claim.
            bars=max(bars,n['shift']+n['period']*(2 if n['name']=='ADX' else 1))
            indicators.add((n['name'],n['period'],n['shift']))
        for a in n.get('args',[]):walk(a)
        if 'arg' in n:walk(n['arg'])
    walk(doc['expression'])
    return dict(closed_bars=bars,indicators=sorted(indicators))


def evaluate(document, context, *, opt_in=False):
    if opt_in is not True: raise ValueError('explicit offline opt-in required')
    doc,unit=validate(document)
    exact(context,{'closed_bars','bars','indicators','point_size','tick_size'})
    integer(context['closed_bars'],0,10000000)
    if context['closed_bars'] < requirements(doc)['closed_bars']: raise ValueError('warmup unavailable')
    def ev(n):
        k=n['kind']
        if k=='constant':return number(n['value'])
        if k=='parameter':return number(doc['parameters'][n['name']]['value'])
        if k=='bar':
            try:b=context['bars'][str(n['shift'])]
            except (KeyError,TypeError):raise ValueError('closed bar unavailable') from None
            exact(b,{'open','high','low','close'})
            o,h,l,c=[number(b[f]) for f in ('open','high','low','close')]
            if l<=0 or not l<=min(o,c)<=max(o,c)<=h: raise ValueError('invalid OHLC')
            return {'open':o,'high':h,'low':l,'close':c,'range':h-l,'body':abs(c-o)}[n['field']]
        if k=='indicator':
            key=f"{n['name']}:{n['period']}:{n['shift']}"
            try:return number(context['indicators'][key])
            except (KeyError,TypeError):raise ValueError('indicator unavailable') from None
        if k=='convert':
            v=ev(n['arg']);target=n['to']
            if target=='price':
                scale=number(context['point_size' if validate(dict(doc,expression=n['arg']))[1]=='points' else 'tick_size'])
                if scale<=0:raise ValueError('invalid instrument scale')
                return number(v*scale)
            return number(v/100 if target=='scalar' else v*100)
        a=[ev(x) for x in n['args']]
        if k=='div' and a[1]==0:raise ValueError('division by zero')
        if k=='abs':v=abs(a[0])
        elif k=='add':v=a[0]+a[1]
        elif k=='sub':v=a[0]-a[1]
        elif k=='mul':v=a[0]*a[1]
        elif k=='div':v=a[0]/a[1]
        elif k=='min':v=min(a)
        else:v=max(a)
        return number(v)
    with localcontext() as ctx:
        ctx.prec=34
        return Quantity(ev(doc['expression']),unit)
