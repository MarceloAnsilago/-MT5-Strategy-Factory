"""Rational independent references, type checks and causal statistical DAGs."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from decimal import Decimal,localcontext,ROUND_UP
from fractions import Fraction as F
import hashlib,json
from pathlib import Path
import unittest
from unittest.mock import patch
import test_indicator_composition as previous
import test_calendar_history as history
from strategy_factory import expressions_v6 as api
from strategy_factory.statistical_graph import compile_graph
from strategy_factory.research import statistical_indicators as kernels
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.calendar_series import CalendarDataset

ROOT=Path(__file__).resolve().parents[1]
COMPACT_TIME='2026-01-06T09:10:00Z';NON_TIME='2026-01-07T09:10:00Z'
SEQ=[1,4,2,8,5,7]


def oracle_mean(seq,p,kind):
    seq=list(map(F,seq));out=[]
    if kind=='WMA':return [sum(F(j+1)*v for j,v in enumerate(seq[i-p+1:i+1]))/F(p*(p+1),2) for i in range(p-1,len(seq))]
    average=sum(seq[:p])/p;out.append(average)
    for v in seq[p:]:
        average=average+(v-average)*(F(2,p+1) if kind=='EMA' else F(1,p));out.append(average)
    return out


def oracle_derived(seq,p,kind):
    if kind=='HMA':
        from math import isqrt
        half=oracle_mean(seq,max(1,p//2),'WMA');whole=oracle_mean(seq,p,'WMA')
        blend=[2*half[i+(p-max(1,p//2))]-v for i,v in enumerate(whole)]
        return oracle_mean(blend,max(1,isqrt(p)),'WMA')
    first=oracle_mean(seq,p,'EMA');second=oracle_mean(first,p,'EMA')
    if kind=='DEMA':return [2*first[i+p-1]-v for i,v in enumerate(second)]
    third=oracle_mean(second,p,'EMA')
    return [3*first[i+2*(p-1)]-3*second[i+p-1]+v for i,v in enumerate(third)]


def oracle_kama(seq,p,fast,slow):
    values=list(map(F,seq));state=sum(values[:p])/p;out=[]
    for i in range(p,len(values)):
        vol=sum(abs(values[j]-values[j-1]) for j in range(i-p+1,i+1))
        er=abs(values[i]-values[i-p])/vol if vol else F(0)
        sc=(er*(F(2,fast+1)-F(2,slow+1))+F(2,slow+1))**2
        state=state+sc*(values[i]-state);out.append(state)
    return out


def indicator(name,source='source',p=2,buffer='value',**extra):
    params=dict(period=p,**extra) if name!='CUMSUM' else extra
    return dict(kind='indicator',indicator=name,formula=kernels.FORMULAS[name],instrument='PETR4',timeframe='M5',parameters=params,inputs=[dict(node=source,buffer=buffer)])
def doc(nodes,expression,calendar,parameters=None):
    return dict(version=api.VERSION,registry=kernels.VERSION,types='sf-types-2',evaluation='strict_statistics_snapshot',
                calendar=dict(version='sf-calendar-1',identity=calendar.identity),primary=dict(instrument='PETR4',timeframe='M5'),parameters=parameters or {},constraints=[],nodes=nodes,expression=expression)
def graph(name,cal,p=2,field='close',**extra):
    return doc(dict(source=previous.numeric(history.ref(field)),value=indicator(name,p=p,**extra)),previous.series('value'),cal)


def datasets():
    data=history.fixtures()[1];cal=data['compact'].calendar;rows=[]
    for j,c in enumerate(SEQ):
        start=datetime(2026,1,5+j//2,9,(j%2)*5,tzinfo=timezone.utc)
        for i in range(5):rows.append(dict(time=(start+timedelta(minutes=i)).isoformat(),open=c,high=c+1,low=c-1 if c>1 else .5,close=c,tick_volume=1,volume=1,spread=0))
    source=CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=rows),timezone_label='UTC',availability='synthetic_nominal_close')
    data['nonmonotonic']=CalendarDataset(source,cal,coverage_from='2026-01-05T00:00:00Z',coverage_until=NON_TIME)
    return data


class MovingStatisticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=datasets()
    def near(self,actual,expected):
        with localcontext() as ctx:
            ctx.prec=90
            expected=Decimal(expected.numerator)/Decimal(expected.denominator) if isinstance(expected,F) else Decimal(str(expected))
            self.assertLessEqual(abs(actual-expected),max(Decimal('1e-28'),abs(expected)*Decimal('1e-31')))

    def test_all_a_through_af_fixtures(self):
        fixture=json.loads((ROOT/'config/generator/statistics_v6_examples.json').read_text())
        self.assertEqual({c['id'] for c in fixture['cases']},set(list('ABCDEFGHIJKLMNOPQRSTUVWXYZ')+['AA','AB','AC','AD','AE','AF']))
        for case in fixture['cases']:
            for check in case['checks']:
                with self.subTest(case=case['id'],check=check['name']):
                    if check['kind']=='pins':
                        for name,digest in fixture['historical_pins_lf'].items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest)
                        continue
                    if check['kind']=='kernel':
                        values,calls=kernels.calculate(check['indicator'],list(map(Decimal,check['values'])),check['parameters'],[check.get('buffer','main')])
                        value=values[check.get('buffer','main')][-1]
                        if check.get('undefined'):self.assertIsInstance(value,kernels.Undefined)
                        else:self.near(value,F(*check['fraction']) if 'fraction' in check else check['expected'])
                        continue
                    ds=self.data[check.get('dataset','compact')];d=check['document'];at=check.get('decision',COMPACT_TIME)
                    if check.get('error'):
                        with self.assertRaises(getattr(api,check['error'])):api.evaluate(d,ds,at,opt_in=True)
                        continue
                    result=api.evaluate(d,ds,at,opt_in=True)
                    self.assertEqual(result.status,check['status'])
                    if result.status=='unavailable':self.assertIsNone(result.value)
                    elif result.type.kind=='boolean':self.assertIs(result.value,check['expected'])
                    else:self.near(result.value,F(*check['fraction']) if 'fraction' in check else check['expected'])
                    if 'type' in check:self.assertEqual(result.type.kind,check['type'])
                    if 'ema_calls' in check:self.assertEqual(sum(n=='EMA' for id,n,b in result.snapshot.kernel_calls),check['ema_calls'])

    def test_nonmonotonic_derived_formulas_and_history(self):
        ds=self.data['nonmonotonic']
        for name,p,minimum in [('DEMA',2,3),('TEMA',2,4),('HMA',4,5),('HMA',5,6)]:
            d=graph(name,ds.calendar,p);plan=compile_graph(d)
            self.assertEqual(plan.nodes['value'].buffers['main'].minimum,minimum)
            self.near(api.evaluate(d,ds,NON_TIME,opt_in=True).value,oracle_derived(SEQ,p,name)[-1])
        for name,p,minimum in [('DEMA',20,39),('TEMA',20,58),('HMA',21,24)]:
            self.assertEqual(compile_graph(graph(name,ds.calendar,p)).nodes['value'].buffers['main'].minimum,minimum)

    def test_kama_independent_rational_recurrence_and_zero_volatility(self):
        for values,p in [(SEQ,3),([1,2,3,4,5],2),([5]*8,3),([-2,-1,-3,0,-1,2],2)]:
            result=kernels.calculate('KAMA',values,dict(period=p,fast=2,slow=30),['main'])[0]['main']
            for actual,expected in zip(result[p:],oracle_kama(values,p,2,30)):self.near(actual,expected)

    def test_variance_std_zscore_population_sample_and_constants(self):
        x=list(map(Decimal,SEQ));expected=F(14,9)
        for ddof,variance in [(0,expected),(1,F(7,3))]:
            self.near(kernels.calculate('VAR',x,dict(period=3,ddof=ddof),['main'])[0]['main'][-1],variance)
            with localcontext() as ctx:
                ctx.prec=90;expected_sd=(Decimal(variance.numerator)/Decimal(variance.denominator)).sqrt()
            self.near(kernels.calculate('STDDEV',x,dict(period=3,ddof=ddof),['main'])[0]['main'][-1],expected_sd)
        self.assertEqual(kernels.calculate('VAR',[5]*6,dict(period=3,ddof=0),['main'])[0]['main'][-1],0)
        self.assertIsInstance(kernels.calculate('ZSCORE',[5]*6,dict(period=3,ddof=0),['main'])[0]['main'][-1],kernels.Undefined)

    def test_regression_buffers_positive_negative_flat_and_no_projection(self):
        for values,slope in [([3,5,7,9,11],2),([11,9,7,5,3],-2),([5]*5,0),([-4,-2,0,2,4],2)]:
            out=kernels.calculate('LINEAR_REGRESSION',values,dict(period=4),['fitted','slope','intercept','r2'])[0]
            self.assertEqual(out['slope'][-1],slope);self.assertEqual(out['fitted'][-1],values[-1]);self.assertEqual(out['intercept'][-1],values[-4])
            self.assertIsInstance(out['r2'][-1],kernels.Undefined) if slope==0 else self.assertEqual(out['r2'][-1],1)
        ds=self.data['compact'];d=graph('LINEAR_REGRESSION',ds.calendar,p=4);d['expression']['buffer']='projection'
        with self.assertRaises(api.InvalidDocument):compile_graph(d)

    def test_quantile_type7_boundaries_and_interpolation(self):
        for q,expected in [('0',2),('.25',F(17,4)),('.5',6),('.75',F(29,4)),('1',8)]:
            value=kernels.calculate('QUANTILE',SEQ,dict(period=4,q=q),['main'])[0]['main'][-1];self.near(value,expected)

    def test_units_price_sum_squared_dispersion_slope_and_no_public_price_addition(self):
        ds=self.data['compact']
        for name,params,buffer,kind,unit in [('VAR',dict(ddof=0),'main','price_squared','price^2'),('STDDEV',dict(ddof=0),'main','distance','price'),
                                          ('SUM',{},'main','price_sum','price'),('SLOPE',{},'main','price_per_bar','price/observation'),
                                          ('LINEAR_REGRESSION',{},'r2','scalar','scalar')]:
            d=graph(name,ds.calendar,**params);d['expression']['buffer']=buffer;t=compile_graph(d).root_type
            self.assertEqual((t.kind,t.unit),(kind,unit))
        for rhs in [history.c(1),history.c(1,'price','PETR4')]:
            d=graph('VAR',ds.calendar,ddof=0);d['expression']=history.op('gt',previous.series('value'),rhs)
            with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=graph('VAR',ds.calendar,ddof=0);d['expression']=history.op('gt',previous.series('value'),history.c(1,'price_squared','PETR4'))
        self.assertTrue(api.evaluate(d,ds,COMPACT_TIME,opt_in=True).value)
        d=graph('WMA',ds.calendar);d['expression']=history.op('add',history.ref(),history.ref())
        with self.assertRaises(api.InvalidDocument):compile_graph(d)

    def test_explicit_prefix_origin_seed_and_missing_origin_data(self):
        ds=self.data['compact']
        for origin,expected in [('2026-01-05T09:00:00Z',446),('2026-01-05T09:05:00Z',342)]:
            result=api.evaluate(graph('CUMSUM',ds.calendar,origin=origin),ds,COMPACT_TIME,opt_in=True)
            self.assertEqual((result.value,result.type.kind),(expected,'price_sum'))
        with self.assertRaises(api.InvalidDocument):api.evaluate(graph('CUMSUM',ds.calendar,origin='2026-01-05T09:01:00Z'),ds,COMPACT_TIME,opt_in=True)
        self.assertEqual(api.evaluate(graph('CUMSUM',ds.calendar,origin='2026-01-07T09:00:00Z'),ds,COMPACT_TIME,opt_in=True).status,'unavailable')
        early=api.evaluate(graph('CUMSUM',ds.calendar,origin='2026-01-02T09:00:00Z'),ds,COMPACT_TIME,opt_in=True)
        self.assertEqual(early.status,'unavailable')

    def test_derived_internal_dependencies_share_explicit_ema(self):
        ds=self.data['compact'];nodes=dict(source=previous.numeric(),dema=indicator('DEMA'),tema=indicator('TEMA'),ema=indicator('EMA'))
        root=history.op('and',*[history.op('gt',previous.series(n),history.c(110,'price','PETR4')) for n in ('dema','tema','ema')])
        d=doc(nodes,root,ds.calendar);plan=compile_graph(d)
        self.assertGreater(len(plan.nodes),len(d['nodes']))
        with patch.object(kernels.old,'calculate',wraps=kernels.old.calculate) as legacy:
            result=api.evaluate(d,ds,COMPACT_TIME,opt_in=True)
        self.assertTrue(result.value);self.assertEqual(legacy.call_count,3)
        self.assertEqual(sum(n=='EMA' for id,n,b in result.snapshot.kernel_calls),3)
        self.assertEqual((len(result.snapshot.node_evaluations),result.snapshot.vector_cells),(6,24))

    def test_all_requested_example_compositions_on_longer_history(self):
        ds=self.data['main']
        for name,p in [('WMA',20),('HMA',21),('DEMA',20),('TEMA',20),('KAMA',10)]:
            extra=dict(fast=2,slow=30) if name=='KAMA' else {}
            result=api.evaluate(graph(name,ds.calendar,p=p,field='low' if name=='WMA' else 'close',**extra),ds,history.DECISION,opt_in=True)
            self.assertEqual(result.status,'available')
        for inner,outer,p,q,extra in [('ATR','SMMA',14,10,{}),('STDDEV','SMA',20,10,dict(ddof=0)),('RSI','WMA',14,9,{}),('ATR','ZSCORE',14,20,{})]:
            nodes=dict(source=previous.ohlc() if inner=='ATR' else previous.numeric(),inner=indicator(inner,p=p,buffer='ohlc' if inner=='ATR' else 'value',**extra),outer=indicator(outer,'inner',q,'main',**(dict(ddof=0) if outer=='ZSCORE' else {})))
            d=doc(nodes,previous.series('outer'),ds.calendar)
            self.assertEqual(api.evaluate(d,ds,history.DECISION,opt_in=True).status,'available')
        d=graph('HMA',ds.calendar,p=21);d['expression']=history.query('highest',previous.series('value'),10)
        context=history.SeriesContext(ds,history.DECISION);slots=[s for s in context.slots('M5') if s.end<=context.decision]
        self.assertEqual(api.evaluate(d,ds,slots[31].end.isoformat(),opt_in=True).status,'unavailable')
        self.assertEqual(api.evaluate(d,ds,slots[32].end.isoformat(),opt_in=True).status,'available')

    def test_prefix_causality_between_sessions_and_real_gap(self):
        ds=self.data['compact'];d=graph('HMA',ds.calendar,p=3);at='2026-01-06T09:05:00Z';stamp=datetime.fromisoformat(at.replace('Z','+00:00'))
        raw=history.snapshot_of(ds.source);raw['history']=[r for r in raw['history'] if datetime.fromisoformat(r['time'])+timedelta(minutes=1)<=stamp]
        prefix=CalendarDataset(CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close'),ds.calendar,coverage_from=ds.first.isoformat(),coverage_until=at)
        self.assertEqual(api.evaluate(d,ds,at,opt_in=True),api.evaluate(d,prefix,at,opt_in=True))
        self.assertEqual(api.evaluate(graph('SMMA',ds.calendar),ds,at,opt_in=True).value,Decimal('110.25'))
        gap=api.evaluate(graph('SMMA',ds.calendar),self.data['compact_missing'],COMPACT_TIME,opt_in=True)
        self.assertEqual(gap.status,'unavailable');self.assertIn('expected_candle_missing',[m.reason for m in gap.snapshot.unavailable])

    def test_domain_units_cycle_budgets_and_identity_separation(self):
        ds=self.data['compact']
        bad=[('KAMA',dict(period=2,fast=30,slow=2)),('VAR',dict(period=2,ddof=2)),('QUANTILE',dict(period=3,q='1.1')),('WMA',dict(period=0)),('LINEAR_REGRESSION',dict(period=1))]
        for name,p in bad:
            d=graph(name,ds.calendar,**{k:v for k,v in p.items() if k!='period'});d['nodes']['value']['parameters']=p
            with self.subTest(name=name),self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=graph('HMA',ds.calendar,p={'parameter':'p'});d['parameters']={'p':history.integer(2,[2,3])}
        a=api.identities(d);g=compile_graph(d);d['parameters']['p']['value']=3;b=api.identities(d);h=compile_graph(d)
        self.assertEqual(a['structure'],b['structure']);self.assertNotEqual(a['assignment'],b['assignment'])
        self.assertEqual(g.nodes['value'].structural_identity,h.nodes['value'].structural_identity)
        self.assertNotEqual(g.nodes['value'].identity,h.nodes['value'].identity)
        with self.assertRaises(api.EvaluationLimitError):api.evaluate(graph('DEMA',ds.calendar),ds,COMPACT_TIME,opt_in=True,max_work=10)
        with patch('strategy_factory.expressions_v6.MAX_VECTOR_CELLS',7):
            with self.assertRaises(api.EvaluationLimitError):api.evaluate(graph('WMA',ds.calendar),ds,COMPACT_TIME,opt_in=True)
        with self.assertRaises(ValueError):api.evaluate(graph('WMA',ds.calendar),ds,COMPACT_TIME)

    def test_large_level_small_variation_stable_direct_and_dag(self):
        offset=10**20;values=[Decimal(offset+x) for x in SEQ]
        self.near(kernels.calculate('VAR',values,dict(period=3,ddof=0),['main'])[0]['main'][-1],F(14,9))
        cal=self.data['compact'].calendar;rows=[]
        for i,x in enumerate(SEQ):
            c=offset+x;rows.append(dict(time=(datetime(2026,1,5,9,tzinfo=timezone.utc)+timedelta(minutes=i)).isoformat(),open=c,high=c+2,low=c-2,close=c,tick_volume=1,volume=1,spread=0))
        source=CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=rows),timezone_label='UTC',availability='synthetic_nominal_close')
        ds=CalendarDataset(source,cal,coverage_from='2026-01-05T09:00:00Z',coverage_until='2026-01-05T09:06:00Z')
        d=graph('VAR',cal,p=3,ddof=0);d['nodes']['source']['timeframe']='M1';d['nodes']['source']['expression']['timeframe']='M1';d['nodes']['value']['timeframe']='M1'
        self.near(api.evaluate(d,ds,'2026-01-05T09:06:00Z',opt_in=True).value,F(14,9))
        with self.assertRaises(ValueError):kernels.calculate('VAR',[Decimal('-1e25'),Decimal('1e25')],dict(period=2,ddof=0),['main'])

        small=self.data['compact'];expr=history.op('mul',history.op('sub',history.ref(),history.c(100,'price','PETR4')),history.c('1e-24'))
        d=doc(dict(source=previous.numeric(expr),value=indicator('VAR',p=3,ddof=0)),previous.series('value'),small.calendar)
        tiny=api.evaluate(d,small,COMPACT_TIME,opt_in=True)
        self.assertEqual(tiny.status,'available');self.assertGreater(tiny.value,0)
        with localcontext() as ctx:
            ctx.prec=90;scaled=tiny.value/Decimal('1e-48')
        self.near(scaled,F(50,3))
        self.assertTrue(all(len(p.value)<=80 for p in tiny.snapshot.buffers))


    def test_unknown_versions_buffers_and_internal_namespace_rejected(self):
        ds=self.data['compact']
        for key,value in [('version','sf-expression-5'),('types','sf-types-1'),('registry','sf-indicators-2')]:
            d=graph('WMA',ds.calendar);d[key]=value
            with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=graph('WMA',ds.calendar);d['expression']['buffer']='unknown'
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=graph('WMA',ds.calendar);d['nodes']['SFINT_fake']=previous.ohlc()
        with self.assertRaises(api.InvalidDocument):compile_graph(d)


    def test_undefined_buffers_are_explicit_and_do_not_poison_other_outputs(self):
        ds=self.data['compact'];nodes=dict(source=previous.numeric(history.c(5,'price','PETR4')),value=indicator('LINEAR_REGRESSION',p=3))
        d=doc(nodes,previous.series('value','slope'),ds.calendar)
        result=api.evaluate(d,ds,COMPACT_TIME,opt_in=True);self.assertEqual(result.value,0);self.assertEqual(result.type.kind,'price_per_bar')
        d['expression']['buffer']='r2';result=api.evaluate(d,ds,COMPACT_TIME,opt_in=True)
        self.assertEqual(result.status,'unavailable');self.assertIn('undefined_statistic',[m.reason for m in result.snapshot.unavailable])
        nodes['value']=indicator('ZSCORE',p=3,ddof=0);d=doc(nodes,previous.series('value'),ds.calendar)
        self.assertEqual(api.evaluate(d,ds,COMPACT_TIME,opt_in=True).status,'unavailable')

    def test_more_causal_contexts_numeric_edges_and_no_silent_conversion(self):
        ds=self.data['main'];nodes=dict(source=previous.numeric(),value=indicator('WMA'))
        nodes['value']['timeframe']='H1'
        with self.assertRaises(api.InvalidDocument):compile_graph(doc(nodes,previous.series('value'),ds.calendar))
        d=graph('WMA',ds.calendar);d['nodes']['value']['parameters']['period']={'derive':'half_floor','arg':20}
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=graph('WMA',ds.calendar);d['expression']=history.op('add',history.ref(),history.ref())
        with self.assertRaisesRegex(api.InvalidDocument,'absolute price'):compile_graph(d)
        for name in ('WMA','SMMA','SUM','VAR','STDDEV','SLOPE','QUANTILE'):
            p=dict(period=3,**({'ddof':0} if name in ('VAR','STDDEV') else {'q':'.5'} if name=='QUANTILE' else {}))
            self.assertIsNotNone(kernels.calculate(name,[-3,0,-2,1,-1],p,['main'])[0]['main'][-1])
        for value in ('NaN','Infinity'):
            with self.assertRaises(ValueError):kernels.calculate('WMA',[Decimal(value),Decimal(1)],dict(period=2),['main'])

    def test_expanded_cycles_and_over_limits_are_rejected_before_calculation(self):
        ds=self.data['compact'];nodes=dict(a=indicator('DEMA','b',2,'main'),b=indicator('TEMA','a',2,'main'))
        with self.assertRaises(api.InvalidDocument):api.evaluate(doc(nodes,previous.series('a'),ds.calendar),object(),COMPACT_TIME,opt_in=True)
        d=graph('QUANTILE',ds.calendar,p=3,q={'parameter':'q'});d['parameters']={'q':dict(type='percent',instrument=None,mode='fixed',value=50,domain=[])}
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        a=graph('HMA',ds.calendar,p={'parameter':'p'});a['parameters']={'p':history.integer(20,[20,21])}
        self.assertEqual(compile_graph(a).nodes['value'].buffers['main'].minimum,23)
        a['parameters']['p']['value']=21
        self.assertEqual(compile_graph(a).nodes['value'].buffers['main'].minimum,24)


    def test_generated_nodes_cannot_be_referenced_by_user_documents(self):
        ds=self.data['compact'];d=graph('HMA',ds.calendar,p=3)
        d['expression']=history.op('and',history.op('gt',previous.series('value'),history.c(0,'price','PETR4')),
                                   history.op('gt',previous.series('SFINT_0'),history.c(0,'price','PETR4')))
        with self.assertRaises(api.InvalidDocument):compile_graph(d)

        ds=self.data['nonmonotonic'];d=graph('TEMA',ds.calendar,p=2)
        normal=api.evaluate(d,ds,NON_TIME,opt_in=True)
        with localcontext() as ctx:
            ctx.prec=8;ctx.rounding=ROUND_UP
            altered=api.evaluate(d,ds,NON_TIME,opt_in=True)
        self.assertEqual(normal,altered)
