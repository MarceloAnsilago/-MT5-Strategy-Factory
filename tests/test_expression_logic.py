"""SF-O12.3 logical grammar, semantic units, strict suspension, compatibility."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from strategy_factory import expressions as v1, expressions_v2 as v2, expressions_v3 as v3
from strategy_factory.expression_types import ValueType
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.local_dataset import ApprovedDataset, approved_dataset

ROOT = Path(__file__).resolve().parents[1]
DECISION = '2026-01-05T04:00:00Z'


def c(value, kind='scalar', instrument=None):
    return dict(kind='constant', value=value, type=kind, instrument=instrument)


def price(value): return c(value, 'price', 'PETR4')

def distance(value): return c(value, 'distance', 'PETR4')

def op(kind, *args): return dict(kind=kind, args=list(args))

def negate(arg): return dict(kind='not', arg=arg)

def choose(condition, yes, no): return dict(kind='if_then_else', condition=condition, then=yes, **{'else': no})

def param(value, domain, kind='scalar', instrument=None):
    return dict(type=kind, instrument=instrument, value=value, domain=domain, mode='variable' if domain else 'fixed')


def ref(series='close', tf='M5', shift=1, mode='closed', instrument='PETR4'):
    return dict(kind='price_ref', instrument=instrument, timeframe=tf, series=series, mode=mode, shift=shift)


def ind(name='EMA', period=2, tf='M5', shift=1):
    return dict(kind='indicator_ref', instrument='PETR4', timeframe=tf,
                series='close' if name in ('EMA', 'SMA', 'RSI') else 'ohlc',
                indicator=name, buffer='main', parameters=dict(period=period), mode='closed', shift=shift)


def doc(expr, parameters=None):
    return dict(version=v3.VERSION, registry='sf-indicators-1', types='sf-types-1', evaluation='strict_snapshot',
                primary=dict(instrument='PETR4', timeframe='M5'), parameters=parameters or {}, constraints=[], expression=expr)


def dataset(rows=300):
    start = datetime(2026, 1, 5, tzinfo=timezone.utc)
    history = [dict(time=(start+timedelta(minutes=i)).isoformat(), open=100+i, high=102+i,
                    low=98+i, close=100+i, tick_volume=1, volume=1, spread=0) for i in range(rows)]
    return CausalDataset(dict(ok=True, symbol='PETR4', period='M1', history=history),
                         timezone_label='UTC', availability='synthetic_nominal_close')


class AcceptanceTests(unittest.TestCase):
    def test_committed_examples_a_through_m(self):
        fixture = json.loads((ROOT/'config/generator/expressions_v3_examples.json').read_text())
        source = fixture['source']; path = ROOT/source['path']
        approval = ApprovedDataset(path, source['sha256'], source['origin'], period='M1', timezone_label='UTC')
        with approved_dataset(approval):
            ds = CausalDataset.from_approved(path, period='M1', timezone_label='UTC', availability='synthetic_nominal_close')
        for case in fixture['examples']:
            with self.subTest(name=case['name']):
                if case.get('error') == 'InvalidDocument':
                    with self.assertRaises(v3.InvalidDocument): v3.evaluate(case['document'], ds, case['decision'], opt_in=True)
                    continue
                result = v3.evaluate(case['document'], ds, case['decision'], opt_in=True)
                self.assertEqual(result.status, case['status'])
                self.assertEqual(result.type.kind, case['type'])
                if result.status == 'unavailable':
                    self.assertIsNone(result.value); self.assertTrue(result.snapshot.unavailable)
                else:
                    expected = case['expected'] if case['type'] == 'boolean' else Decimal(case['expected'])
                    self.assertEqual(result.value, expected)
                if case.get('prefix_rows'):
                    self.assertEqual(result, v3.evaluate(case['document'], dataset(case['prefix_rows']), case['decision'], opt_in=True))

    def test_three_explicit_outcomes_and_no_truth_coercion(self):
        ds = dataset()
        for expression, status, value in [(op('gt', c(2), c(1)), 'available', True),
                                          (op('gt', c(1), c(2)), 'available', False),
                                          (op('gt', ind(period=500), price(1)), 'unavailable', None)]:
            result = v3.evaluate(doc(expression), ds, DECISION, opt_in=True)
            self.assertEqual((result.status, result.value), (status, value))
            with self.assertRaises(TypeError): bool(result)

    def test_all_comparators_and_exact_equality(self):
        ds = dataset()
        for kind, expected in [('gt', True), ('lt', False), ('ge', True), ('le', False), ('eq', False), ('ne', True)]:
            self.assertIs(v3.evaluate(doc(op(kind, c(2), c(1))), ds, DECISION, opt_in=True).value, expected)
        for kind, expected in [('gt', False), ('lt', False), ('ge', True), ('le', True), ('eq', True), ('ne', False)]:
            self.assertIs(v3.evaluate(doc(op(kind, c('0.1'), c('0.10'))), ds, DECISION, opt_in=True).value, expected)
        self.assertFalse(v3.evaluate(doc(op('eq', c('1.000000000000000000000000000001'), c(1))), ds, DECISION, opt_in=True).value)
        self.assertTrue(v3.evaluate(doc(op('eq', c(True, 'boolean'), c(True, 'boolean'))), ds, DECISION, opt_in=True).value)


class StrictAvailabilityTests(unittest.TestCase):
    def test_and_or_not_do_not_short_circuit_unavailable(self):
        unknown = op('gt', ind(period=500), price(1))
        expressions = [op('and', c(False, 'boolean'), unknown), op('or', c(True, 'boolean'), unknown),
                       negate(unknown), choose(c(True, 'boolean'), price(1), ind(period=500)),
                       choose(unknown, price(1), price(2))]
        for expr in expressions:
            with self.subTest(expr=expr):
                result = v3.evaluate(doc(expr), dataset(), DECISION, opt_in=True)
                self.assertEqual(result.status, 'unavailable'); self.assertIsNone(result.value)
                self.assertEqual(result.snapshot.unavailable[0].reason, 'warmup_unavailable')

    def test_nonselected_branch_numeric_errors_are_not_hidden(self):
        bad = op('div', c(1), c(0))
        for expr in [choose(c(True, 'boolean'), c(1), bad),
                     op('or', c(True, 'boolean'), op('gt', bad, c(0))),
                     op('and', c(False, 'boolean'), op('gt', bad, c(0)))]:
            with self.assertRaises(v3.EvaluationError): v3.evaluate(doc(expr), dataset(), DECISION, opt_in=True)

    def test_invalid_document_checked_before_data_in_unselected_branch(self):
        bad = choose(c(True, 'boolean'), price(1), distance(1))
        with patch.object(v2, 'build_snapshot', side_effect=AssertionError('data must not be read')):
            with self.assertRaises(v3.InvalidDocument): v3.evaluate(doc(bad), object(), DECISION, opt_in=True)
        with self.assertRaises(TypeError): v3.evaluate(doc(c(1)), object(), DECISION, opt_in=True)
        with self.assertRaises(ValueError): v3.evaluate(doc(c(1)), dataset(), '2026-01-05T04:00:00', opt_in=True)
        with self.assertRaises(ValueError): v3.evaluate(doc(c(1)), dataset(), DECISION)

    def test_unexpected_provider_or_programming_failure_propagates(self):
        for error in [RuntimeError('program bug'), TypeError('program bug'), ValueError('unknown provider invariant')]:
            with patch.object(v2, 'build_snapshot', side_effect=error):
                with self.assertRaises(type(error)) as caught:
                    v3.evaluate(doc(ref()), dataset(), DECISION, opt_in=True)
                self.assertIs(caught.exception, error)

    def test_missing_bucket_and_intrabar_are_suspensions(self):
        for expression, decision in [(ref(), '2026-01-05T05:05:00Z'),
                                     (ref(mode='forming', shift=0), '2026-01-05T04:02:30Z')]:
            result = v3.evaluate(doc(expression), dataset(), decision, opt_in=True)
            self.assertEqual(result.status, 'unavailable')
        available = v3.evaluate(doc(ref('range', mode='forming', shift=0)), dataset(), '2026-01-05T04:02:00Z', opt_in=True)
        self.assertEqual((available.type.kind, available.value), ('distance', 5))


class SemanticTypeTests(unittest.TestCase):
    def test_permitted_operation_matrix(self):
        cases = [(op('sub', price(10), price(8)), 'distance', 2),
                 (op('add', price(10), distance(2)), 'price', 12),
                 (op('add', distance(2), price(10)), 'price', 12),
                 (op('sub', price(10), distance(2)), 'price', 8),
                 (op('mul', distance(2), c(3)), 'distance', 6),
                 (op('div', price(10), price(2)), 'scalar', 5),
                 (op('div', distance(10), distance(2)), 'scalar', 5),
                 (op('div', c(5, 'integer'), c(2, 'integer')), 'scalar', Decimal('2.5')),
                 (op('add', c(2, 'integer'), c(3, 'integer')), 'integer', 5),
                 (op('add', c(2, 'integer'), c('0.5')), 'scalar', Decimal('2.5')),
                 (op('min', price(10), price(8)), 'price', 8),
                 (op('abs', distance(-2)), 'distance', 2),
                 (dict(kind='convert', arg=c(2, 'percent'), to='scalar'), 'scalar', Decimal('.02')),
                 (choose(c(True, 'boolean'), c(2, 'integer'), c('0.5')), 'scalar', 2)]
        for expression, kind, value in cases:
            with self.subTest(expression=expression):
                result = v3.evaluate(doc(expression), dataset(), DECISION, opt_in=True)
                self.assertEqual((result.type.kind, result.value), (kind, value))
        _, t = v3.validate(doc(op('sub', ref(), ind())))
        self.assertEqual(t, ValueType('distance', 'PETR4')); self.assertEqual(t.unit, 'price')
        self.assertEqual(v3.validate(doc(ind('ATR')))[1].kind, 'distance')
        self.assertEqual(v3.validate(doc(ind('RSI')))[1].kind, 'scalar')
        self.assertEqual(v3.validate(doc(ref('upper_wick')))[1].kind, 'distance')

    def test_forbidden_operation_matrix(self):
        invalid = [op('add', price(1), price(2)), op('sub', distance(1), price(2)),
                   op('lt', price(1), distance(1)), op('add', distance(1), c(1, 'points', 'PETR4')),
                   op('lt', c(1, 'points', 'PETR4'), c(1, 'ticks', 'PETR4')),
                   op('mul', distance(1), distance(2)), op('div', price(2), distance(1)),
                   op('abs', price(1)), op('gt', c(True, 'boolean'), c(False, 'boolean')),
                   op('add', c(True, 'boolean'), c(1)), op('and', c(1), c(True, 'boolean')),
                   negate(c(1)), choose(c(1), price(2), price(3)),
                   choose(c(True, 'boolean'), price(1), distance(1)),
                   dict(kind='convert', arg=c(1, 'points', 'PETR4'), to='price'),
                   op('lt', ind('RSI'), c(70, 'percent')),
                   c(1, 'currency'), c(1, 'volume'), c(1, 'time'), c(1, 'risk_multiple')]
        for expression in invalid:
            with self.subTest(expression=expression), self.assertRaises(v3.InvalidDocument): v3.validate(doc(expression))

    def test_instrument_provenance_is_not_erased_by_ratios_or_logic(self):
        other = c(1, 'price', 'EURUSD')
        invalid = [op('sub', price(1), other), op('eq', price(1), other),
                   op('and', op('gt', ref(), price(1)), op('gt', other, c(2, 'price', 'EURUSD'))),
                   op('mul', op('div', price(2), price(1)), c(1, 'distance', 'EURUSD')),
                   choose(op('gt', ref(), price(1)), other, other)]
        for expression in invalid:
            with self.assertRaises(v3.InvalidDocument): v3.validate(doc(expression))

    def test_boolean_integer_and_index_parameter_types(self):
        parameters = dict(p=param(2, [2,3], 'integer'), s=param(1, [1,2], 'integer'),
                          switch=param(True, [True,False], 'boolean'))
        expr = choose(dict(kind='parameter', name='switch'),
                      ind(period={'parameter':'p'}, shift={'parameter':'s'}), ref())
        self.assertEqual(v3.evaluate(doc(expr, parameters), dataset(), DECISION, opt_in=True).value, Decimal('336.5'))
        for value in [True, 2.0, '2']:
            bad = deepcopy(parameters); bad['p']['value'] = value
            with self.assertRaises(v3.InvalidDocument): v3.validate(doc(expr, bad))
        for invalid in [param(2,[2,501],'integer'),param(2,[2,3],'scalar')]:
            bad=deepcopy(parameters);bad['p']=invalid
            with self.assertRaises(v3.InvalidDocument): v3.validate(doc(expr,bad))
        bad=deepcopy(parameters);bad['s']['domain']=[0,1]
        with self.assertRaises(v3.InvalidDocument): v3.validate(doc(expr,bad))
        bad=deepcopy(parameters);bad['switch']['value']=1
        with self.assertRaises(v3.InvalidDocument): v3.validate(doc(expr,bad))


class IdentityAndCausalityTests(unittest.TestCase):
    def test_structure_assignment_normalization_and_types(self):
        d=doc(op('lt',ref('range'),dict(kind='parameter',name='d')),{'d':param(10,[10,20,10],'distance','PETR4')})
        a=v3.identities(d)
        reordered=dict(reversed(list(d.items())))
        self.assertEqual(a,v3.identities(reordered))
        d['parameters']['d']['domain']=['20.0','10.00'];self.assertEqual(a,v3.identities(d))
        d['parameters']['d']['value']=20;b=v3.identities(d)
        self.assertEqual(a['structure'],b['structure']);self.assertNotEqual(a['assignment'],b['assignment'])
        self.assertNotEqual(a['expression'],b['expression'])
        d['expression']['args'][0]['timeframe']='H1'
        self.assertNotEqual(b['structure'],v3.identities(d)['structure'])
        self.assertNotEqual(v3.identities(doc(c(1,'integer')))['expression'],v3.identities(doc(c(1)))['expression'])
        self.assertNotEqual(v3.identities(doc(c(True,'boolean')))['expression'],v3.identities(doc(c(1,'integer')))['expression'])
        doc2=doc(ind(),{'a':param(1,[]),'b':param(2,[])})
        doc2['constraints']=[dict(left='a',op='lt',right='b')];v3.validate(doc2)
        doc2['parameters']['a']['value']=3
        with self.assertRaises(v3.InvalidDocument):v3.validate(doc2)

    def test_shared_snapshots_and_multitimeframe(self):
        expr=op('and',op('gt',ref(),ind(tf='H1')),op('lt',ind('RSI',tf='M15'),c(101)))
        result=v3.evaluate(doc(expr),dataset(),DECISION,opt_in=True)
        self.assertTrue(result.value);self.assertEqual(len(result.snapshot.observations),3)
        self.assertTrue(all(o.available_at<=result.snapshot.decision for o in result.snapshot.observations))
        with patch.object(v2,'build_snapshot',wraps=v2.build_snapshot) as builder:
            result=v3.evaluate(doc(op('eq',ref(),ref())),dataset(),DECISION,opt_in=True)
            self.assertEqual(builder.call_count,1);self.assertEqual(len(result.snapshot.observations),1)

    def test_prefix_causality_values_snapshots_and_unavailability(self):
        expressions=[op('gt',ref(),ind(tf='H1')),choose(op('gt',ind('RSI'),c(50)),ref(),ind()),
                     op('and',c(False,'boolean'),op('gt',ind(period=500,tf='H1'),price(1))),
                     op('lt',ref('range',shift=0,mode='forming'),distance(10))]
        for minute in [60,61,120,239,240,242]:
            decision=(datetime(2026,1,5,tzinfo=timezone.utc)+timedelta(minutes=minute)).isoformat()
            for expr in expressions:
                d=doc(expr)
                with self.subTest(minute=minute,expr=expr):
                    self.assertEqual(v3.evaluate(d,dataset(minute),decision,opt_in=True),
                                     v3.evaluate(d,dataset(300),decision,opt_in=True))

    def test_legacy_pins_and_no_version_dispatch(self):
        pins=json.loads((ROOT/'config/generator/expressions_v3_examples.json').read_text())['historical_pins_lf']
        for name,digest in pins.items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest)
        old=json.loads((ROOT/'config/generator/expressions_v2_examples.json').read_text())['examples'][0]['document']
        with self.assertRaises(v3.InvalidDocument):v3.validate(old)
        for validator in [v1.validate,v2.validate]:
            with self.assertRaises(ValueError):validator(doc(ref()))


class ComplexityAndRejectionTests(unittest.TestCase):
    def test_depth_nodes_groups_references_and_arity(self):
        deep=c(True,'boolean')
        for _ in range(16):deep=negate(deep)
        with self.assertRaises(v3.InvalidDocument):v3.validate(doc(deep))
        many=c(1)
        for _ in range(7):many=op('add',many,many)
        with self.assertRaises(v3.InvalidDocument):v3.validate(doc(many))
        groups=op('or',*[op('and',*[negate(c(False,'boolean')) for _ in range(4)]) for _ in range(8)])
        with self.assertRaisesRegex(v3.InvalidDocument,'group'):v3.validate(doc(groups))
        def tree(nodes):
            if len(nodes)==1:return nodes[0]
            mid=len(nodes)//2
            return op('min',tree(nodes[:mid]),tree(nodes[mid:]))
        with self.assertRaisesRegex(v3.InvalidDocument,'reference'):v3.validate(doc(tree([ref(shift=i) for i in range(1,18)])))
        v3.validate(doc(tree([ref(shift=i) for i in range(1,17)])))
        for arity in [0,1,9]:
            with self.assertRaises(v3.InvalidDocument):v3.validate(doc(op('and',*[c(True,'boolean')]*arity)))
        cycle=negate(c(True,'boolean'));cycle['arg']=cycle
        with self.assertRaises(v3.InvalidDocument):v3.validate(doc(cycle))

    def test_parameters_domains_constraints_and_bad_fields(self):
        for parameters in [dict((f'p{i}',param(1,[])) for i in range(33)),dict(p=param(1,list(range(65))))]:
            with self.assertRaises(v3.InvalidDocument):v3.validate(doc(c(1),parameters))
        d=doc(c(1));d['constraints']=[dict(left='p',op='lt',right='q')]*33
        with self.assertRaises(v3.InvalidDocument):v3.validate(d)
        for expr in [dict(ref(),extra='ignored'),dict(kind='Lowest',args=[ref()]),dict(ref(),timeframe='D1'),
                     dict(ref(),timeframe='Renko'),dict(ind(),indicator='MACD'),dict(ind(),buffer='unknown'),
                     dict(kind='code',source='evil()'),dict(kind='constant',value=1,type='price',instrument=None),
                     c('NaN'),c('1e-999999999'),c(True),c('1000000000000000000000000000001')]:
            with self.subTest(expr=expr),self.assertRaises(v3.InvalidDocument):v3.validate(doc(expr))
        for key,value in [('version',v2.VERSION),('types','sf-types-999'),('registry','sf-indicators-999'),('evaluation','short_circuit')]:
            d=doc(c(1));d[key]=value
            with self.assertRaises(v3.InvalidDocument):v3.validate(d)

    def test_work_budget_and_unknown_errors_not_missing_data(self):
        d=doc(ind('SMA',period=500))
        # Causal-prefix budget is checked before expensive indicator construction.
        with patch.object(v3,'MAX_EVALUATION_WORK',1000),patch.object(v2,'build_snapshot',side_effect=AssertionError('budget must precede data')):
            with self.assertRaises(v3.EvaluationLimitError):v3.evaluate(d,dataset(),DECISION,opt_in=True)
        with self.assertRaises(v3.EvaluationError):v3.evaluate(doc(op('mul',c('1e30'),c(2))),dataset(),DECISION,opt_in=True)
