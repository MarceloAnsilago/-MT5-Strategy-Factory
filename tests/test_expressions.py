import json
import unittest
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
from strategy_factory.expressions import evaluate,validate,fingerprint,requirements
from strategy_factory.generator import render

F=json.loads(Path('config/generator/expressions_v1_examples.json').read_text())
class ExpressionTests(unittest.TestCase):
    def test_six_independently_calculated_examples(self):
        # H-L=110-100=10; 100-100*.01=99; 100-2*10=80;
        # stops=1*10; targets=3*10; |100-102|=2; |105-100|/100*100=5.
        for e in F['examples']:
            with self.subTest(e=e['name']):
                result=evaluate(e['document'],F['context'],opt_in=True)
                self.assertEqual(result.value,Decimal(e['expected']));self.assertEqual(result.unit,e['unit'])
    def test_fail_closed(self):
        d=deepcopy(F['examples'][0]['document']);ctx=deepcopy(F['context'])
        with self.assertRaises(ValueError):evaluate(d,ctx)
        for bad in [dict(kind='bar',field='close',shift=0),dict(kind='bar',field='close',shift=-1),dict(kind='code',source='evil()'),dict(kind='constant',value='NaN',unit='scalar'),dict(kind='constant',value=True,unit='scalar'),dict(kind='constant',value=1,unit='pips'),dict(kind='add',args=[dict(kind='constant',value=1,unit='price'),dict(kind='constant',value=1,unit='points')])]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):validate(dict(d,expression=bad))
        for field,value in [('closed_bars',0),('indicators',{}),('point_size',0)]:
            with self.subTest(field=field),self.assertRaises(ValueError):evaluate(d,dict(ctx,**{field:value}),opt_in=True)
        ctx['indicators']['EMA:20:1']=None
        with self.assertRaises(ValueError):evaluate(d,ctx,opt_in=True)
    def test_arithmetic_limits_and_zero(self):
        d=deepcopy(F['examples'][0]['document']);c=lambda v:dict(kind='constant',value=v,unit='scalar')
        for node in [dict(kind='div',args=[c(1),c(0)]),dict(kind='mul',args=[c('1e30'),c(2)])]:
            with self.assertRaises(ValueError):evaluate(dict(d,expression=node),F['context'],opt_in=True)
        node=c(1)
        for _ in range(17):node=dict(kind='abs',args=[node])
        with self.assertRaises(ValueError):validate(dict(d,expression=node))
        node=c(1)
        for _ in range(7):node=dict(kind='add',args=[node,node])
        with self.assertRaises(ValueError):validate(dict(d,expression=node))
    def test_identity_and_historical_rejection(self):
        d=deepcopy(F['examples'][0]['document']);h=fingerprint(d)
        self.assertEqual(h,fingerprint(dict(reversed(list(d.items())))))
        d['expression']['args'][1]['arg']['value']=100.0
        self.assertEqual(h,fingerprint(d))
        with self.assertRaises(ValueError):render(d)
        self.assertEqual(requirements(d)['closed_bars'],21)
    def test_parameters_constraints_and_ticks(self):
        d=deepcopy(F['examples'][0]['document'])
        d['parameters']={'a':dict(mode='variable',unit='ticks',value=2,domain=[1,2,3]),'b':dict(mode='fixed',unit='ticks',value=3,domain=[])}
        d['constraints']=[dict(left='a',op='lt',right='b')]
        d['expression']=dict(kind='convert',to='price',arg=dict(kind='parameter',name='a'))
        self.assertEqual(evaluate(d,F['context'],opt_in=True).value,Decimal('.50'))
        d['parameters']['a']['value']=3
        with self.assertRaises(ValueError):validate(d)
    def test_nested_min_max_abs_and_body(self):
        d=deepcopy(F['examples'][0]['document'])
        d['expression']=dict(kind='max',args=[dict(kind='bar',field='body',shift=1),dict(kind='min',args=[dict(kind='bar',field='range',shift=1),dict(kind='constant',value=4,unit='price')])])
        self.assertEqual(evaluate(d,F['context'],opt_in=True).value,4)
        ctx=deepcopy(F['context']);ctx['bars']['1']['high']=99
        with self.assertRaises(ValueError):evaluate(d,ctx,opt_in=True)

    def test_cycle_and_missing_bar_and_percent_zero(self):
        d=deepcopy(F['examples'][0]['document'])
        node=dict(kind='abs',args=[]);node['args'].append(node)
        with self.assertRaises(ValueError):validate(dict(d,expression=node))
        d=deepcopy(F['examples'][5]['document'])
        ctx=deepcopy(F['context']);ctx['indicators']['EMA:20:1']=0
        with self.assertRaises(ValueError):evaluate(d,ctx,opt_in=True)
        ctx=deepcopy(F['context']);ctx['bars']={}
        with self.assertRaises(ValueError):evaluate(d,ctx,opt_in=True)
        d['version']='sf-expression-999'
        with self.assertRaises(ValueError):validate(d)

    def test_full_precision_identity(self):
        d=deepcopy(F['examples'][0]['document'])
        d['expression']=dict(kind='constant',unit='scalar',value='1.1234567890123456789012345678901')
        h=fingerprint(d)
        d['expression']['value']='1.1234567890123456789012345678902'
        self.assertNotEqual(h,fingerprint(d))
