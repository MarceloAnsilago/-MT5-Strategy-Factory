"""Independent synthetic references for the SF-O12.5A composition contract."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from fractions import Fraction
import hashlib,json,statistics,time
from pathlib import Path
import unittest
from unittest.mock import patch

import test_calendar_history as history
from strategy_factory import expressions_v4 as v4,expressions_v5 as v5
from strategy_factory.composition_graph import compile_graph
from strategy_factory.research import composed_indicators as registry
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.calendar_series import CalendarDataset

ROOT=Path(__file__).resolve().parents[1]
DECISION='2026-01-06T09:10:00Z'


def numeric(expression=None,tf='M5',instrument='PETR4'):
    return dict(kind='numeric_source',instrument=instrument,timeframe=tf,expression=history.ref() if expression is None else expression)
def ohlc(tf='M5',instrument='PETR4'):return dict(kind='ohlc_source',instrument=instrument,timeframe=tf)
def indicator(name,source,period=2,buffer=None,tf='M5',instrument='PETR4'):
    return dict(kind='indicator',indicator=name,formula=registry.FORMULAS.get(name,'not_registered'),instrument=instrument,timeframe=tf,
                parameters=dict(period=period),inputs=[dict(node=source,buffer=buffer or ('ohlc' if name in ('ATR','ADX','DI_PLUS','DI_MINUS') else 'value'))])
def series(name,buffer='main',shift=1):return dict(kind='series_ref',node=name,buffer=buffer,shift=shift)
def doc(nodes,expression,cal,parameters=None):
    return dict(version=v5.VERSION,registry=registry.VERSION,types='sf-types-1',evaluation='strict_composed_snapshot',calendar=dict(version='sf-calendar-1',identity=cal.identity),
                primary=dict(instrument='PETR4',timeframe='M5'),parameters=parameters or {},constraints=[],nodes=nodes,expression=expression)
def simple(field='close',name='EMA',p=2):return dict(source=numeric(history.ref(field)),average=indicator(name,'source',p))


class CompositionAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=history.fixtures()[1]

    def test_all_cases_a_through_x(self):
        fixture=json.loads((ROOT/'config/generator/composition_v5_examples.json').read_text())
        self.assertEqual({c['id'] for c in fixture['cases']},set('ABCDEFGHIJKLMNOPQRSTUVWX'))
        for case in fixture['cases']:
            for check in case['checks']:
                with self.subTest(case=case['id'],check=check['name']):
                    if check.get('kind')=='pins':
                        for name,digest in fixture['historical_pins_lf'].items():
                            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest)
                        continue
                    ds=self.data[check.get('dataset','compact')];d=check['document'];at=check.get('decision',DECISION)
                    if 'error' in check:
                        with self.assertRaises(getattr(v5,check['error'])):v5.evaluate(d,ds,at,opt_in=True)
                        continue
                    result=v5.evaluate(d,ds,at,opt_in=True)
                    self.assertEqual(result.status,check['status'])
                    if result.status=='available':
                        expected=check['expected'] if check['type']=='boolean' else Decimal(check['expected'])
                        self.assertEqual((result.type.kind,result.value),(check['type'],expected))
                    else:
                        self.assertIsNone(result.value);self.assertIn(check['reason'],[v.reason for v in result.snapshot.unavailable])
                    if check.get('kernel_calls') is not None:self.assertEqual(len(result.snapshot.kernel_calls),check['kernel_calls'])
                    if check.get('reused_nodes') is not None:self.assertEqual(result.snapshot.reused_nodes,check['reused_nodes'])
                    if check.get('prefix'):
                        stamp=datetime.fromisoformat(at.replace('Z','+00:00'));raw=history.snapshot_of(ds.source)
                        raw['history']=[r for r in raw['history'] if datetime.fromisoformat(r['time'])+timedelta(minutes=1)<=stamp]
                        prefix=CalendarDataset(CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close'),ds.calendar,coverage_from=ds.first.isoformat(),coverage_until=stamp.isoformat())
                        self.assertEqual(result,v5.evaluate(d,prefix,at,opt_in=True))

    def test_sma_close_equals_existing_formula_and_low_high_range_oracles(self):
        ds=self.data['compact']
        for field,name,p,expected,kind in [('close','SMA',2,'116.5','price'),('low','EMA',2,'110.5','price'),
                                          ('high','SMA',3,'116','price'),('range','SMA',2,'8','distance')]:
            result=v5.evaluate(doc(simple(field,name,p),series('average'),ds.calendar),ds,DECISION,opt_in=True)
            self.assertEqual((result.value,result.type.kind),(Decimal(expected),kind))
        old=v4.evaluate(history.doc(history.ind('SMA',2),ds.calendar),ds,DECISION,opt_in=True)
        self.assertEqual(old.value,v5.evaluate(doc(simple('close','SMA'),series('average'),ds.calendar),ds,DECISION,opt_in=True).value)

    def test_ema_ema_independent_fraction_reference_and_chain_requirements(self):
        ds=self.data['main'];nodes=dict(source=numeric(),inner=indicator('EMA','source',9),outer=indicator('EMA','inner',21,'main'))
        d=doc(nodes,series('outer'),ds.calendar);g=compile_graph(d)
        meta=g.nodes['outer'].buffers['main']
        self.assertEqual((meta.minimum,meta.warmup,meta.convergence),(29,29,None))
        # Independent rational EMA recurrence over fixture M5 closes, no registry calls.
        ctx=history.SeriesContext(ds,history.DECISION)
        closes=[Fraction(ctx.bar(s,s.end).close) for s in ctx.slots('M5') if s.end<=ctx.decision]
        def oracle(values,p):
            output=[];average=sum(values[:p])/p;output.append(average)
            for x in values[p:]:average=average+Fraction(2,p+1)*(x-average);output.append(average)
            return output
        expected=oracle(oracle(closes,9),21)[-1]
        actual=v5.evaluate(d,ds,history.DECISION,opt_in=True).value
        self.assertLess(abs(actual-Decimal(expected.numerator)/Decimal(expected.denominator)),Decimal('1e-23'))

    def test_rsi_and_atr_chain_types_warmup_and_readiness(self):
        ds=self.data['compact']
        for node_spec in [dict(source=numeric(),rsi=indicator('RSI','source',2),smooth=indicator('EMA','rsi',2,'main')),
                          dict(source=ohlc(),atr=indicator('ATR','source',2),smooth=indicator('SMA','atr',2,'main'))]:
            d=doc(node_spec,series('smooth'),ds.calendar);g=compile_graph(d);meta=g.nodes['smooth'].buffers['main']
            self.assertEqual(meta.minimum,4 if 'rsi' in node_spec else 3)
            result=v5.evaluate(d,ds,DECISION,opt_in=True)
            self.assertEqual(result.type.kind,'scalar' if 'rsi' in node_spec else 'distance')
            for proof in result.snapshot.buffers:
                self.assertLessEqual(datetime.fromisoformat(proof.available_at),datetime.fromisoformat(proof.decision))
                self.assertEqual(len(proof.causal_sha256),64)

    def test_adx_di_buffers_have_explicit_metadata_and_no_per_condition_recalculation(self):
        ds=self.data['compact'];nodes=dict(prices=ohlc(),adx=indicator('ADX','prices'))
        expression=history.op('and',history.op('eq',series('adx'),history.c(100)),
                     history.op('eq',series('adx','plus_di'),history.c('62.5')),history.op('eq',series('adx','minus_di'),history.c(0)))
        d=doc(nodes,expression,ds.calendar);g=compile_graph(d)
        self.assertEqual(set(g.nodes['adx'].buffers),{'main','plus_di','minus_di'})
        self.assertTrue(all(b.minimum==4 and b.type.kind=='scalar' for b in g.nodes['adx'].buffers.values()))
        result=v5.evaluate(d,ds,DECISION,opt_in=True)
        self.assertTrue(result.value);self.assertEqual(len(result.snapshot.kernel_calls),3)
        self.assertEqual(len(result.snapshot.node_evaluations),2)

    def test_generic_negative_zero_integer_and_percent_sources(self):
        ds=self.data['compact']
        for expression,expected,kind in [(history.op('sub',history.ref('low'),history.ref('high')),'-8','distance'),
                                         (history.c(0),'0','scalar'),(history.c(3,'integer'),'3','scalar'),(history.c(2,'percent'),'2','percent')]:
            nodes=dict(source=numeric(expression),average=indicator('EMA','source'))
            result=v5.evaluate(doc(nodes,series('average'),ds.calendar),ds,DECISION,opt_in=True)
            self.assertEqual((result.value,result.type.kind),(Decimal(expected),kind))

    def test_arithmetic_history_and_old_buffer_sources(self):
        ds=self.data['compact']
        sources=[history.query('highest',history.ref('range'),2),history.ind('ATR'),history.ref('median'),history.ref('typical'),history.ref('weighted'),history.ref('upper_wick'),history.ref('lower_wick'),history.ref('body')]
        for expression in sources:
            nodes=dict(source=numeric(expression),average=indicator('SMA','source'))
            with self.subTest(expression=expression):
                result=v5.evaluate(doc(nodes,series('average'),ds.calendar),ds,DECISION,opt_in=True)
                self.assertEqual(result.status,'available');self.assertFalse(result.snapshot.unavailable)


class GraphSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=history.fixtures()[1]

    def test_dependencies_deterministic_alias_dedup_and_single_run(self):
        ds=self.data['compact'];nodes=simple();nodes['alias']=deepcopy(nodes['average'])
        expression=history.op('and',history.op('gt',series('average'),history.c(100,'price','PETR4')),
                                   history.op('lt',series('alias'),history.c(130,'price','PETR4')))
        d=doc(nodes,expression,ds.calendar);g=compile_graph(d)
        self.assertEqual(g.nodes['average'].identity,g.nodes['alias'].identity)
        self.assertEqual(g.nodes['average'].structural_identity,g.nodes['alias'].structural_identity)
        with patch.object(registry,'calculate',wraps=registry.calculate) as calculate:
            result=v5.evaluate(d,ds,DECISION,opt_in=True)
        self.assertTrue(result.value);self.assertEqual(calculate.call_count,1)
        self.assertEqual((result.snapshot.vector_cells,result.snapshot.reused_nodes),(8,1))
        reverse=deepcopy(d);reverse['nodes']=dict(reversed(list(d['nodes'].items())))
        self.assertEqual(v5.identities(d),v5.identities(reverse));self.assertEqual(g.order,compile_graph(reverse).order)

    def test_buffer_invalid_type_cycles_and_unreachable_nodes_fail_before_data(self):
        ds=self.data['compact'];bad=[]
        bad.append(doc(simple(),series('average','missing'),ds.calendar))
        bad.append(doc(dict(source=numeric(history.c(True,'boolean')),average=indicator('SMA','source')),series('average'),ds.calendar))
        bad.append(doc(dict(source=numeric(),atr=indicator('ATR','source',buffer='value')),series('atr'),ds.calendar))
        bad.append(doc(dict(source=ohlc(),average=indicator('EMA','source',buffer='ohlc')),series('average'),ds.calendar))
        bad.append(doc(dict(a=indicator('EMA','b',buffer='main'),b=indicator('EMA','a',buffer='main')),series('a'),ds.calendar))
        bad.append(doc(dict(a=numeric(series('a','value'))),series('a','value'),ds.calendar))
        nodes=simple();nodes['unused']=ohlc();bad.append(doc(nodes,series('average'),ds.calendar))
        for d in bad:
            with self.subTest(d=d),self.assertRaises(v5.InvalidDocument):v5.evaluate(d,object(),DECISION,opt_in=True)

    def test_composition_context_restrictions_and_old_multitimeframe_comparison(self):
        ds=self.data['main']
        nodes=dict(source=numeric(),average=indicator('EMA','source',tf='H1'))
        with self.assertRaises(v5.InvalidDocument):compile_graph(doc(nodes,series('average'),ds.calendar))
        nodes=dict(source=numeric(),average=indicator('EMA','source',instrument='EURUSD'))
        with self.assertRaises(v5.InvalidDocument):compile_graph(doc(nodes,series('average'),ds.calendar))
        nodes=simple();nodes.update(hour_source=numeric(history.ref(tf='H1'),tf='H1'),hour_average=indicator('EMA','hour_source',tf='H1'))
        d=doc(nodes,history.op('gt',series('average'),series('hour_average')),ds.calendar)
        result=v5.evaluate(d,ds,history.DECISION,opt_in=True)
        old=v4.evaluate(history.doc(history.op('gt',history.ind('EMA'),history.ind('EMA',tf='H1')),ds.calendar),ds,history.DECISION,opt_in=True)
        self.assertEqual(result.value,old.value)

    def test_depth_graph_memory_work_and_joint_ast_limits(self):
        ds=self.data['compact'];nodes=dict(source=numeric());previous='source';buffer='value'
        for i in range(9):name=f'ema{i}';nodes[name]=indicator('EMA',previous,buffer=buffer);previous=name;buffer='main'
        with self.assertRaises(v5.InvalidDocument):compile_graph(doc(nodes,series(previous),ds.calendar))
        with self.assertRaises(v5.InvalidDocument):compile_graph(doc({f's{i}':ohlc() for i in range(33)},history.c(1),ds.calendar))
        d=doc(simple(),series('average'),ds.calendar)
        with patch('strategy_factory.expressions_v5.MAX_VECTOR_CELLS',7),patch.object(registry,'calculate',side_effect=AssertionError('preflight memory')):
            with self.assertRaises(v5.EvaluationLimitError):v5.evaluate(d,ds,DECISION,opt_in=True)
        with self.assertRaises(v5.EvaluationLimitError):v5.evaluate(d,ds,DECISION,opt_in=True,max_work=10)
        with self.assertRaises(ValueError):v5.evaluate(d,ds,DECISION,opt_in=True,max_work=2000001)
        deep=history.ref()
        for _ in range(16):deep=history.op('abs',deep)
        with self.assertRaises(v5.InvalidDocument):compile_graph(doc(dict(s=numeric(deep)),series('s','value'),ds.calendar))

    def test_parameters_formula_versions_and_immutability_of_registry(self):
        ds=self.data['compact'];nodes=simple(p={'parameter':'p'})
        d=doc(nodes,series('average'),ds.calendar,{'p':history.integer(2,[2,3])});g=compile_graph(d);a=v5.identities(d)
        self.assertEqual(g.nodes['average'].buffers['main'].maximum_domain_minimum,3)
        d['parameters']['p']['value']=3;h=compile_graph(d);b=v5.identities(d)
        self.assertEqual(a['structure'],b['structure']);self.assertNotEqual(a['assignment'],b['assignment'])
        self.assertEqual(g.nodes['average'].structural_identity,h.nodes['average'].structural_identity)
        self.assertNotEqual(g.nodes['average'].identity,h.nodes['average'].identity)
        self.assertEqual(v5.evaluate(d,ds,DECISION,opt_in=True).value,114)
        bad=deepcopy(d);bad['parameters']['p']['domain']=[1,2,3]
        with self.assertRaises(v5.InvalidDocument):compile_graph(bad)
        bad=deepcopy(d);bad['nodes']['average']['formula']='external_code()'
        with self.assertRaises(v5.InvalidDocument):compile_graph(bad)
        r=registry.registry();r['EMA']['buffers']['evil']={}
        self.assertNotIn('evil',registry.registry()['EMA']['buffers'])
        self.assertEqual(set(registry.registry()),{'SMA','EMA','RSI','ATR','ADX','DI_PLUS','DI_MINUS'})

    def test_no_forming_indicators_or_implicit_point_tick_conversion(self):
        ds=self.data['compact']
        for expression in [history.ref(mode='forming',shift=0),dict(kind='convert',arg=history.c(1,'points','PETR4'),to='price')]:
            with self.assertRaises(v5.InvalidDocument):compile_graph(doc(dict(source=numeric(expression),average=indicator('EMA','source')),series('average'),ds.calendar))
        with self.assertRaises(ValueError):v5.evaluate(doc(simple(),series('average'),ds.calendar),ds,DECISION)


class CausalityAndReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=history.fixtures()[1]

    def test_warmup_before_ready_and_real_gap_without_restart(self):
        ds=self.data['compact'];nodes=dict(source=numeric(),rsi=indicator('RSI','source'),smooth=indicator('EMA','rsi',buffer='main'))
        d=doc(nodes,series('smooth'),ds.calendar)
        g=compile_graph(d);self.assertEqual(g.nodes['smooth'].buffers['main'].minimum,4)
        unavailable=v5.evaluate(d,ds,'2026-01-06T09:05:00Z',opt_in=True)
        self.assertEqual(unavailable.status,'unavailable');self.assertIn('output_not_ready',[m.reason for m in unavailable.snapshot.unavailable])
        inner=v5.evaluate(d,ds,'2026-01-05T09:10:00Z',opt_in=True)
        self.assertIn('dependency_not_ready',[m.reason for m in inner.snapshot.unavailable])
        ready=v5.evaluate(d,ds,DECISION,opt_in=True);self.assertEqual(ready.value,100)
        gap=v5.evaluate(doc(simple(),series('average'),ds.calendar),self.data['compact_missing'],DECISION,opt_in=True)
        self.assertEqual(gap.status,'unavailable');self.assertIn('expected_candle_missing',[m.reason for m in gap.snapshot.unavailable])

    def test_past_buffer_hashes_do_not_depend_on_later_values(self):
        ds=self.data['compact'];raw=history.snapshot_of(ds.source)
        for row in raw['history']:
            if row['time']>='2026-01-06T09:05:00+00:00':
                for k in ('open','high','low','close'):row[k]+=1000
        changed=CalendarDataset(CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close'),ds.calendar,coverage_from=ds.first.isoformat(),coverage_until=ds.until.isoformat())
        d=doc(simple(),series('average',shift=2),ds.calendar)
        a=v5.evaluate(d,ds,DECISION,opt_in=True);b=v5.evaluate(d,changed,DECISION,opt_in=True)
        self.assertEqual(a.value,b.value);self.assertEqual(a.snapshot.buffers,b.snapshot.buffers)

    def test_registry_metadata_and_buffers_expose_requirements_context_and_provenance(self):
        for name,metadata in registry.registry().items():
            self.assertIn('formula_version',metadata);self.assertIn('sources',metadata);self.assertIsNone(metadata['convergence'])
            self.assertEqual(metadata['native_status'],'not_validated')
        ds=self.data['compact'];g=compile_graph(doc(dict(source=ohlc(),atr=indicator('ATR','source'),smooth=indicator('SMA','atr',buffer='main')),series('smooth'),ds.calendar))
        meta=g.nodes['smooth'].buffers['main']
        self.assertEqual((meta.type.kind,meta.type.unit,meta.context,meta.minimum),('distance','price',('PETR4','M5'),3))
        self.assertEqual(meta.dependencies,(('atr','main'),))
        self.assertEqual((meta.nature,meta.unit),('numeric','price'))
        self.assertEqual((g.nodes['source'].buffers['ohlc'].nature,g.nodes['source'].buffers['ohlc'].unit),('ohlc','OHLC<price>'))

    def test_generic_sources_and_compositions_work_in_daily_calendar_context(self):
        ds=self.data['main'];nodes=dict(source=numeric(history.ref('low',tf='D1'),tf='D1'),average=indicator('EMA','source',tf='D1'))
        d=doc(nodes,series('average'),ds.calendar)
        result=v5.evaluate(d,ds,history.DECISION,opt_in=True)
        self.assertEqual(result.status,'available');self.assertEqual(result.type.kind,'price')
        self.assertTrue(all(datetime.fromisoformat(p.available_at)<=datetime.fromisoformat(p.decision) for p in result.snapshot.buffers))


    def test_malformed_queries_are_structural_errors_not_programming_errors(self):
        ds=self.data['compact'];bad=history.query('highest',history.ref(),2);del bad['series']
        for nodes,root in [(dict(source=numeric(bad)),series('source','value')),
                           (simple(),dict(kind='series_ref',node=True,buffer='main',shift=1))]:
            with self.assertRaises(v5.InvalidDocument):v5.evaluate(doc(nodes,root,ds.calendar),object(),DECISION,opt_in=True)
        d=doc(simple(),series('average'),ds.calendar);original=deepcopy(d)
        result=v5.evaluate(d,ds,DECISION,opt_in=True)
        self.assertEqual(d,original);self.assertEqual(result.snapshot.expression_identity,v5.identities(d)['expression'])
