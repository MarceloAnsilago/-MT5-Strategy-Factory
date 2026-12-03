"""Opt-in typed logic on causal snapshots. No native generation or execution."""
from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal, DecimalException, localcontext

from . import expressions as v1
from . import expressions_v2 as v2
from .expression_types import VERSION as TYPES_VERSION, KINDS, ValueType, owner, compatible, arithmetic
from .research.causal_dataset import CausalDataset, MINUTES, timestamp
from .research.indicator_registry import VERSION as REGISTRY_VERSION

VERSION = 'sf-expression-3'
MAX_NODES, MAX_DEPTH = v1.MAX_NODES, v1.MAX_DEPTH
MAX_REFERENCES, MAX_LOGICAL_GROUPS, MAX_LOGICAL_ARITY = 16, 32, 8
MAX_EVALUATION_WORK = 2_000_000
COMPARISONS = ('gt', 'lt', 'ge', 'le', 'eq', 'ne')
ARITHMETIC = ('add', 'sub', 'mul', 'div', 'abs', 'min', 'max')


class InvalidDocument(ValueError):
    """Static contract/type/complexity error, before any dataset access."""


class EvaluationError(ValueError):
    """Valid expression but unsafe numeric operation at this decision."""


class EvaluationLimitError(ValueError):
    """Preflight offline work budget exceeded; not a missing market value."""


@dataclass(frozen=True)
class Unavailable:
    reference: str
    reason: str


@dataclass(frozen=True)
class Snapshot:
    version: str
    expression_identity: str
    decision: str
    observations: tuple
    unavailable: tuple
    estimated_work: int


@dataclass(frozen=True)
class Evaluation:
    status: str
    type: ValueType
    value: Decimal | bool | None
    snapshot: Snapshot

    def __bool__(self):
        raise TypeError('inspect status and value explicitly; evaluation has no implicit truth value')


# Explicit compatibility boundary to unchanged sf-expression-2 error messages.
# Only these known data-availability failures suspend. Unknown errors propagate.
_DATA_ERRORS = {
    'primary context is unavailable': 'primary_context_unavailable',
    'instrument dataset unavailable': 'instrument_unavailable',
    'unsupported source/target timeframe': 'source_resolution_unavailable',
    'causal data unavailable or incomplete bucket': 'incomplete_causal_bucket',
    'intrabar boundary cannot be reconstructed': 'intrabar_unavailable',
    'source does not permit causal intrabar reconstruction': 'intrabar_unavailable',
    'indicator history/warmup unavailable after gap or session': 'warmup_unavailable',
    'indicator unavailable': 'indicator_unavailable',
    'shift exceeds supported calendar': 'calendar_range_unavailable',
}


def _literal_type(kind, instrument):
    if type(kind) is not str or kind not in KINDS:
        raise ValueError('unknown semantic type')
    if kind in ('price', 'distance', 'points', 'ticks'):
        v2.instrument(instrument)
    elif instrument is not None:
        raise ValueError('boolean/scalar/integer/percent literals require null instrument')
    return ValueType(kind, instrument)


def _literal(value, kind):
    if kind == 'boolean':
        if type(value) is not bool:
            raise ValueError('boolean literal required')
        return value
    if kind == 'integer':
        return v1.integer(value, -10000, 10000)
    return v2._text(value)


def _ref_document(primary, reference):
    return dict(version=v2.VERSION, registry=REGISTRY_VERSION, evaluation='decision_snapshot',
                primary=primary, parameters={}, constraints=[], expression=reference)


def _resolve(reference, parameters):
    result = deepcopy(reference)
    def value(index):
        return parameters[index['parameter']]['value'] if type(index) is dict else index
    result['shift'] = value(result['shift'])
    if result['kind'] == 'indicator_ref':
        result['parameters']['period'] = value(result['parameters']['period'])
    return result


def _prepare(document):
    v1.exact(document, {'version', 'registry', 'types', 'evaluation', 'primary', 'parameters', 'constraints', 'expression'})
    if (document['version'] != VERSION or document['registry'] != REGISTRY_VERSION
            or document['types'] != TYPES_VERSION or document['evaluation'] != 'strict_snapshot'):
        raise ValueError('unsupported contract version or evaluation policy')
    v1.exact(document['primary'], {'instrument', 'timeframe'})
    v2.instrument(document['primary']['instrument']); v2.frame(document['primary']['timeframe'])
    parameters = document['parameters']
    if type(parameters) is not dict or len(parameters) > 32:
        raise ValueError('parameter limit')
    params = {}
    for name, p in parameters.items():
        v1.identifier(name)
        v1.exact(p, {'type', 'instrument', 'mode', 'value', 'domain'})
        _literal_type(p['type'], p['instrument'])
        if p['mode'] not in ('fixed', 'variable') or type(p['domain']) is not list or len(p['domain']) > 64:
            raise ValueError('bounded fixed/variable parameter domain required')
        value = _literal(p['value'], p['type'])
        domain = sorted(set(_literal(v, p['type']) for v in p['domain']),
                        key=(lambda x: x) if p['type'] in ('boolean', 'integer') else Decimal)
        if p['mode'] == 'fixed' and domain or p['mode'] == 'variable' and value not in domain:
            raise ValueError('parameter outside domain')
        params[name] = dict(type=p['type'], instrument=p['instrument'], mode=p['mode'], value=value, domain=domain)
    constraints = document['constraints']
    if type(constraints) is not list or len(constraints) > 32:
        raise ValueError('constraint limit')
    for c in constraints:
        v1.exact(c, {'left', 'op', 'right'})
        v1.identifier(c['left']); v1.identifier(c['right'])
        if c['left'] not in params or c['right'] not in params or c['op'] not in ('lt', 'le'):
            raise ValueError('unknown parameter constraint')
        a, b = params[c['left']], params[c['right']]
        t = compatible(_literal_type(a['type'], a['instrument']), _literal_type(b['type'], b['instrument']))
        if t.kind == 'boolean':
            raise ValueError('boolean ordering constraint forbidden')
        av, bv = v1.number(a['value']), v1.number(b['value'])
        if not (av < bv if c['op'] == 'lt' else av <= bv):
            raise ValueError('parameter constraint violated')
    def index(value, low, high):
        if type(value) is int:
            return v1.integer(value, low, high)
        v1.exact(value, {'parameter'})
        name = v1.identifier(value['parameter'])
        if name not in params or params[name]['type'] != 'integer':
            raise ValueError('typed integer index required')
        for option in [params[name]['value'], *params[name]['domain']]:
            v1.integer(option, low, high)
        return dict(parameter=name)
    stats = dict(nodes=0, groups=0)
    types, refs = {}, {}
    def visit(node, depth):
        stats['nodes'] += 1
        if depth > MAX_DEPTH or stats['nodes'] > MAX_NODES or type(node) is not dict:
            raise ValueError('AST complexity limit')
        k = node.get('kind')
        if type(k) is not str:
            raise ValueError('node kind must be a string')
        if k == 'constant':
            v1.exact(node, {'kind', 'value', 'type', 'instrument'})
            t = _literal_type(node['type'], node['instrument'])
            result = dict(node, value=_literal(node['value'], node['type']))
        elif k == 'parameter':
            v1.exact(node, {'kind', 'name'})
            name = v1.identifier(node['name'])
            if name not in params:
                raise ValueError('unknown parameter')
            p = params[name]
            t, result = _literal_type(p['type'], p['instrument']), dict(node)
        elif k in ('price_ref', 'indicator_ref'):
            fields = {'kind', 'instrument', 'timeframe', 'series', 'mode', 'shift'}
            if k == 'indicator_ref': fields |= {'indicator', 'buffer', 'parameters'}
            v1.exact(node, fields)
            result = deepcopy(node)
            # A mode other than closed/forming is rejected by the v2 validator below.
            result['shift'] = index(node['shift'], 0, 0) if node['mode'] == 'forming' else index(node['shift'], 1, 10000)
            if k == 'indicator_ref':
                v1.exact(node['parameters'], {'period'})
                result['parameters'] = dict(period=index(node['parameters']['period'], 2, 500))
            resolved = _resolve(result, params)
            _, (unit, instrument) = v2.validate(_ref_document(document['primary'], resolved))
            if k == 'price_ref':
                semantic = 'distance' if node['series'] in ('range', 'body', 'upper_wick', 'lower_wick') else 'price'
            else:
                semantic = 'distance' if node['indicator'] == 'ATR' else unit
            t = ValueType(semantic, instrument)
            # Structural distinctness is counted before assigning parameter values.
            refs[v2._hash(result)] = resolved
            if len(refs) > MAX_REFERENCES:
                raise ValueError('reference limit')
        elif k == 'convert':
            v1.exact(node, {'kind', 'arg', 'to'})
            arg, a = visit(node['arg'], depth+1)
            if (a.kind, node['to']) not in (('percent', 'scalar'), ('scalar', 'percent'), ('integer', 'percent')):
                raise ValueError('unsupported explicit conversion; no approved point/tick metadata')
            result, t = dict(kind=k, arg=arg, to=node['to']), ValueType(node['to'], a.instrument)
        elif k == 'not':
            v1.exact(node, {'kind', 'arg'})
            arg, a = visit(node['arg'], depth+1)
            if a.kind != 'boolean': raise ValueError('NOT requires boolean')
            stats['groups'] += 1
            result, t = dict(kind=k, arg=arg), a
        elif k == 'if_then_else':
            v1.exact(node, {'kind', 'condition', 'then', 'else'})
            condition, c = visit(node['condition'], depth+1)
            yes, a = visit(node['then'], depth+1)
            no, b = visit(node['else'], depth+1)
            if c.kind != 'boolean': raise ValueError('conditional requires boolean condition')
            branch_type = compatible(a, b)
            t = ValueType(branch_type.kind, owner(c, a, b))
            result = dict(kind=k, condition=condition, then=yes, **{'else': no})
            stats['groups'] += 1
        elif k in ARITHMETIC + COMPARISONS + ('and', 'or'):
            v1.exact(node, {'kind', 'args'})
            args = node['args']
            valid_arity = (type(args) is list and
                           (2 <= len(args) <= MAX_LOGICAL_ARITY if k in ('and', 'or') else len(args) == (1 if k == 'abs' else 2)))
            if not valid_arity: raise ValueError('operator arity')
            pairs = [visit(arg, depth+1) for arg in args]
            ts = [p[1] for p in pairs]
            if k in ARITHMETIC:
                t = arithmetic(k, *ts)
            elif k in COMPARISONS:
                common = compatible(*ts)
                if common.kind == 'boolean' and k not in ('eq', 'ne'):
                    raise ValueError('boolean ordering forbidden')
                t = ValueType('boolean', common.instrument)
            else:
                if any(a.kind != 'boolean' for a in ts): raise ValueError('logical operands must be boolean')
                t = ValueType('boolean', owner(*ts))
                stats['groups'] += 1
            result = dict(kind=k, args=[p[0] for p in pairs])
        else:
            raise ValueError('unknown AST node')
        if stats['groups'] > MAX_LOGICAL_GROUPS:
            raise ValueError('logical group limit')
        types[id(result)] = t
        return result, t
    expression, t = visit(document['expression'], 1)
    doc = dict(version=VERSION, registry=REGISTRY_VERSION, types=TYPES_VERSION, evaluation='strict_snapshot',
               primary=deepcopy(document['primary']), parameters=params, constraints=deepcopy(constraints), expression=expression)
    return doc, t, types, stats


def _validated(document):
    try:
        return _prepare(document)
    except ValueError as exc:
        raise InvalidDocument(str(exc)) from exc


def validate(document):
    doc, t, _, _ = _validated(document)
    return doc, t


def identities(document):
    doc, _ = validate(document)
    structure = deepcopy(doc)
    for p in structure['parameters'].values(): del p['value']
    return dict(expression=v2._hash(doc), structure=v2._hash(structure),
                assignment=v2._hash({k: p['value'] for k, p in doc['parameters'].items()}))


def _references(doc):
    refs = {}
    def walk(n):
        if n['kind'] in ('price_ref', 'indicator_ref'):
            resolved = _resolve(n, doc['parameters'])
            refs[v2._hash(resolved)] = resolved
        for arg in n.get('args', []): walk(arg)
        for key in ('arg', 'condition', 'then', 'else'):
            if key in n: walk(n[key])
    walk(doc['expression'])
    return refs


def _snapshot(doc, dataset, decision, node_count):
    if not isinstance(dataset, CausalDataset):
        raise TypeError('audited CausalDataset required')
    stamp = timestamp(decision)  # Invalid invocation is never a missing data result.
    refs = _references(doc)
    # Version-pinned adapter: use only the causal source prefix for the work bound.
    # Appending valid future rows cannot change this preflight decision.
    prefix_size = sum(bar.available <= stamp for bar in dataset._bars)
    work = node_count + prefix_size * sum(
        (r['parameters']['period'] + 8 if r['indicator'] == 'SMA' else 8)
        if r['kind'] == 'indicator_ref' else 1 for r in refs.values())
    if work > MAX_EVALUATION_WORK:
        raise EvaluationLimitError('offline causal-prefix work budget exceeded')
    observations, missing = [], []
    for key, reference in refs.items():
        try:
            snap = v2.build_snapshot(_ref_document(doc['primary'], reference), dataset, decision, opt_in=True)
        except ValueError as exc:
            reason = _DATA_ERRORS.get(str(exc))
            if reason is None: raise
            missing.append(Unavailable(key, reason))
        else:
            observations.extend(snap.observations)
    # Validate the primary source context even for a document without references.
    if not refs and (doc['primary']['instrument'] != dataset.symbol or
                     MINUTES[doc['primary']['timeframe']] < MINUTES[dataset.period]):
        missing.append(Unavailable('primary', 'primary_context_unavailable'))
    return Snapshot('sf-logical-snapshot-1', identities(doc)['expression'], stamp.isoformat(),
                    tuple(observations), tuple(missing), work)


def build_snapshot(document, dataset, decision, *, opt_in=False):
    if opt_in is not True: raise ValueError('explicit offline opt-in required')
    doc, _, _, stats = _validated(document)
    return _snapshot(doc, dataset, decision, stats['nodes'])


def evaluate(document, dataset, decision, *, opt_in=False):
    if opt_in is not True: raise ValueError('explicit offline opt-in required')
    doc, result_type, types, stats = _validated(document)
    snapshot = _snapshot(doc, dataset, decision, stats['nodes'])
    if snapshot.unavailable:
        return Evaluation('unavailable', result_type, None, snapshot)
    lookup = {o.reference: o.value for o in snapshot.observations}
    def ev(n):
        k = n['kind']
        if k == 'constant':
            return n['value'] if n['type'] == 'boolean' else v1.number(n['value'])
        if k == 'parameter':
            p = doc['parameters'][n['name']]
            return p['value'] if p['type'] == 'boolean' else v1.number(p['value'])
        if k in ('price_ref', 'indicator_ref'):
            return lookup[v2._hash(_resolve(n, doc['parameters']))]
        if k == 'convert':
            a = ev(n['arg'])
            value = a / 100 if n['to'] == 'scalar' else a * 100
        elif k == 'not':
            return not ev(n['arg'])
        elif k == 'if_then_else':
            # Strict policy: both branches are evaluated, including numeric errors.
            condition, yes, no = ev(n['condition']), ev(n['then']), ev(n['else'])
            return yes if condition else no
        else:
            args = [ev(a) for a in n['args']]  # No boolean short-circuit.
            a = args[0]
            if k == 'and': return all(args)
            if k == 'or': return any(args)
            if k == 'abs': value = abs(a)
            else:
                b = args[1]
                if k == 'gt': return a > b
                if k == 'lt': return a < b
                if k == 'ge': return a >= b
                if k == 'le': return a <= b
                if k == 'eq': return a == b
                if k == 'ne': return a != b
                if k == 'add': value = a + b
                elif k == 'sub': value = a - b
                elif k == 'mul': value = a * b
                elif k == 'div':
                    if b == 0: raise EvaluationError('division by zero')
                    value = a / b
                elif k == 'min': value = min(a, b)
                elif k == 'max': value = max(a, b)
        value = v1.number(value)
        if types[id(n)].kind == 'integer' and value != value.to_integral_value():
            raise RuntimeError('internal integer type invariant violated')
        return value
    try:
        with localcontext() as ctx:
            ctx.prec = 34
            value = ev(doc['expression'])
    except (DecimalException, ValueError) as exc:
        if isinstance(exc, EvaluationError): raise
        raise EvaluationError(str(exc)) from exc
    return Evaluation('available', result_type, value, snapshot)
