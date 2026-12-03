"""Independent Fraction references and causal acceptance A--AF for SF-O12.5C."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal, localcontext, ROUND_UP
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import test_calendar_history as history
import test_indicator_composition as composition
import test_statistical_indicators as statistics
from strategy_factory import expressions_v6 as legacy, expressions_v7 as api
from strategy_factory.oscillator_graph import compile_graph, identities
from strategy_factory.research import oscillator_indicators as kernels
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.calendar_series import CalendarDataset
from strategy_factory.research.trading_calendar import TradingCalendar

ROOT=Path(__file__).resolve().parents[1]
SEQ=[100+(j*7%19)+(j%3) for j in range(80)]
ROWS=[dict(open=c+(j%3-1),high=c+4+j%2,low=c-3-j%2,close=c) for j,c in enumerate(SEQ)]
MACD=dict(fast=3,slow=7,signal=4,fast_method='EMA',slow_method='EMA',signal_method='SMA')
STOCH=dict(period=5,k_smooth=3,d_period=4,k_method='SMA',d_method='SMA')
ADX=dict(directional=9,adx_period=9,directional_method='SMMA',adx_method='SMMA')
OHLC=('STOCHASTIC','CCI','WILLIAMS_R','AWESOME','RVI','AROON','ADX_GENERIC','ADX','DI_PLUS','DI_MINUS','ATR')


def mean(values,p,method='SMA'):
    values=list(map(F,values));out=[];state=None
    for i in range(p-1,len(values)):
        w=values[i-p+1:i+1]
        if method=='SMA':state=sum(w)/p
        elif method=='WMA':state=sum((j+1)*x for j,x in enumerate(w))/F(p*(p+1),2)
        elif state is None:state=sum(w)/p
        else:state+=(values[i]-state)*(F(2,p+1) if method=='EMA' else F(1,p))
        out.append(state)
    return out


def macd_ref(values,p):
    fast=mean(values,p['fast'],p['fast_method']);slow=mean(values,p['slow'],p['slow_method'])
    main=[a-b for a,b in zip(fast[p['slow']-p['fast']:],slow)]
    signal=mean(main,p['signal'],p['signal_method'])
    return main[-1],signal[-1],main[-1]-signal[-1]


def adx_ref(rows,d,a,dm='SMMA',am='SMMA'):
    tr=[];plus=[];minus=[]
    for prev,x in zip(rows,rows[1:]):
        up=x['high']-prev['high'];down=prev['low']-x['low']
        tr.append(max(x['high']-x['low'],abs(x['high']-prev['close']),abs(x['low']-prev['close'])))
        plus.append(max(up,0) if up>down else 0);minus.append(max(down,0) if down>up else 0)
    trs=mean(tr,d,dm);ps=mean(plus,d,dm);ms=mean(minus,d,dm)
    pdi=[100*p/t if t else F(0) for p,t in zip(ps,trs)];mdi=[100*m/t if t else F(0) for m,t in zip(ms,trs)]
    dx=[100*abs(p-m)/(p+m) if p+m else F(0) for p,m in zip(pdi,mdi)]
    return mean(dx,a,am)[-1],pdi[-1],mdi[-1]


def dataset(count=80,drop=None,rows=ROWS):
    cal=TradingCalendar(history.calendar_doc('oscillators','2026-01-05','2026-01-10',
        [dict(id='main',segments=[history.segment('09:00','11:00')])],days=range(7)))
    source=[]
    for j,r in enumerate(rows[:count]):
        start=datetime(2026,1,5+j//24,9,tzinfo=timezone.utc)+timedelta(minutes=5*(j%24))
        for minute in range(5):
            if (j,minute)==drop:continue
            source.append(dict(time=(start+timedelta(minutes=minute)).isoformat(),**r,tick_volume=1,volume=1,spread=0))
    end=datetime(2026,1,5+(count-1)//24,9,tzinfo=timezone.utc)+timedelta(minutes=5*((count-1)%24+1))
    raw=CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=source),timezone_label='UTC',availability='synthetic_nominal_close')
    return CalendarDataset(raw,cal,coverage_from='2026-01-05T09:00:00Z',coverage_until=end.isoformat()),end.isoformat()


def indicator(name,p,source='source',buffer=None):
    return dict(kind='indicator',instrument='PETR4',timeframe='M5',indicator=name,formula=kernels.FORMULAS[name],
                parameters=deepcopy(p),inputs=[dict(node=source,buffer=buffer or ('ohlc' if name in OHLC else 'value'))])


def document(name,p,cal,buffer='main',numeric=None):
    source=composition.ohlc() if name in OHLC else composition.numeric(numeric or history.ref())
    return dict(version=api.VERSION,registry=kernels.VERSION,types='sf-types-2',evaluation='strict_oscillators_snapshot',
                calendar=dict(version='sf-calendar-1',identity=cal.identity),primary=dict(instrument='PETR4',timeframe='M5'),
                parameters={},constraints=[],nodes=dict(source=source,value=indicator(name,p)),expression=composition.series('value',buffer))


class OscillatorAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.ds,cls.at=dataset()
    def near(self,value,expected):
        with localcontext() as ctx:
            ctx.prec=100
            ref=Decimal(expected.numerator)/Decimal(expected.denominator) if isinstance(expected,F) else Decimal(str(expected))
            self.assertLessEqual(abs(value-ref),max(Decimal('1e-27'),abs(ref)*Decimal('1e-30')))
    def run_value(self,name,p,buffer='main',ds=None,at=None,**kw):
        ds=ds or self.ds;d=document(name,p,ds.calendar,buffer,**kw)
        r=api.evaluate(d,ds,at or self.at,opt_in=True)
        self.assertEqual(r.status,'available',r.snapshot.unavailable)
        return r
    def test_A_macd_independent_periods(self):
        self.near(self.run_value('MACD',MACD).value,macd_ref(SEQ,MACD)[0])
    def test_B_macd_buffers(self):
        for b,ref in zip(('main','signal','histogram'),macd_ref(SEQ,MACD)):
            self.near(self.run_value('MACD',MACD,b).value,ref)
    def test_C_macd_reuses_explicit_ema(self):
        d=document('MACD',MACD,self.ds.calendar)
        d['nodes']['ema']=indicator('EMA',dict(period=3))
        d['expression']=history.op('and',history.op('gt',composition.series('ema'),history.c(0,'price','PETR4')),history.op('gt',composition.series('value'),history.c(-1000,'distance','PETR4')))
        r=api.evaluate(d,self.ds,self.at,opt_in=True)
        self.assertEqual(sum(n=='EMA' for _,n,b in r.snapshot.kernel_calls),2)
        self.assertGreaterEqual(r.snapshot.reused_nodes,1)
    def test_D_macd_alternative_methods(self):
        p=dict(MACD,fast_method='WMA',slow_method='SMMA',signal_method='EMA')
        for b,ref in zip(('main','signal','histogram'),macd_ref(SEQ,p)):
            self.near(self.run_value('MACD',p,b).value,ref)
    def test_E_stochastic_independent(self):
        raw=[]
        for i in range(4,len(ROWS)):
            w=ROWS[i-4:i+1];lo=min(r['low'] for r in w);hi=max(r['high'] for r in w)
            raw.append(F(100*(ROWS[i]['close']-lo),hi-lo))
        k=mean(raw,3);d=mean(k,4)
        self.near(self.run_value('STOCHASTIC',STOCH).value,k[-1])
        self.near(self.run_value('STOCHASTIC',STOCH,'signal').value,d[-1])
        fast=dict(STOCH,k_smooth=1,k_method='EMA')
        self.near(self.run_value('STOCHASTIC',fast).value,raw[-1])
    def test_F_stochastic_zero_range(self):
        rows=[dict(open=5,high=5,low=5,close=5)]*20;ds,at=dataset(20,rows=rows)
        r=api.evaluate(document('STOCHASTIC',STOCH,ds.calendar),ds,at,opt_in=True)
        self.assertEqual(r.status,'unavailable');self.assertIn('undefined_statistic',[m.reason for m in r.snapshot.unavailable])
    def test_G_cci_mean_absolute_deviation(self):
        w=[F(r['high']+r['low']+r['close'],3) for r in ROWS[-9:]];m=sum(w)/9;mad=sum(abs(v-m) for v in w)/9
        self.near(self.run_value('CCI',dict(period=9)).value,(w[-1]-m)/(F(15,1000)*mad))
    def test_H_momentum_modes(self):
        for mode,ref in [('difference',F(SEQ[-1]-SEQ[-6])),('ratio',F(SEQ[-1],SEQ[-6])),('index100',F(100*SEQ[-1],SEQ[-6]))]:
            r=self.run_value('MOMENTUM',dict(period=5,mode=mode,sign_policy='positive'))
            self.near(r.value,ref);self.assertEqual(r.type.kind,'distance' if mode=='difference' else 'scalar')
        d=document('MOMENTUM',dict(period=5,mode='difference',sign_policy='signed_algebraic'),self.ds.calendar)
        d['nodes']['wma']=indicator('WMA',dict(period=9));d['nodes']['value']['inputs']=[dict(node='wma',buffer='main')]
        r=api.evaluate(d,self.ds,self.at,opt_in=True);w=mean(SEQ,9,'WMA');self.near(r.value,w[-1]-w[-6])
    def test_I_roc_price(self):
        r=self.run_value('ROC',dict(period=10,sign_policy='positive'))
        self.near(r.value,100*(F(SEQ[-1],SEQ[-11])-1));self.assertEqual(r.type.kind,'percent')
    def test_J_roc_composed_sources(self):
        for name,p in [('EMA',dict(period=20)),('ATR',dict(period=14))]:
            d=document(name,p,self.ds.calendar);d['nodes']['roc']=indicator('ROC',dict(period=5,sign_policy='positive'),'value','main');d['expression']=composition.series('roc')
            r=api.evaluate(d,self.ds,self.at,opt_in=True)
            if name=='EMA':v=mean(SEQ,20,'EMA');ref=100*(v[-1]/v[-6]-1)
            else:
                from strategy_factory.research.indicator_registry import values
                v=values('ATR',ROWS,14);ref=100*(F(v[-1])/F(v[-6])-1)
            self.near(r.value,ref)
    def test_K_zero_denominator(self):
        for name,p in [('ROC',dict(period=1,sign_policy='signed_algebraic')),('MOMENTUM',dict(period=1,mode='ratio',sign_policy='signed_algebraic'))]:
            out,_=kernels.calculate(name,[0,2],p,['main']);self.assertIsInstance(out['main'][-1],kernels.Undefined)
        d=document('ROC',dict(period=1,sign_policy='positive'),self.ds.calendar,numeric=history.c(0))
        self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).status,'unavailable')
    def test_L_williams_extremes(self):
        w=ROWS[-14:];hi=max(r['high'] for r in w);lo=min(r['low'] for r in w)
        self.near(self.run_value('WILLIAMS_R',dict(period=14)).value,F(-100*(hi-w[-1]['close']),hi-lo))
    def test_M_trix_reference(self):
        e=SEQ
        for _ in range(3):e=mean(e,7,'EMA')
        self.near(self.run_value('TRIX',dict(period=7,sign_policy='positive')).value,100*(e[-1]/e[-2]-1))
    def test_N_trix_dema_tema_shared_levels(self):
        d=document('TRIX',dict(period=3,sign_policy='positive'),self.ds.calendar)
        d['nodes'].update(dema=indicator('DEMA',dict(period=3)),tema=indicator('TEMA',dict(period=3)),ema=indicator('EMA',dict(period=3)))
        d['expression']=history.op('and',*[history.op('gt',composition.series(k),history.c(-1000,'percent' if k=='value' else 'price',None if k=='value' else 'PETR4')) for k in ('value','dema','tema','ema')])
        r=api.evaluate(d,self.ds,self.at,opt_in=True)
        self.assertEqual(sum(n=='EMA' for _,n,b in r.snapshot.kernel_calls),3);self.assertGreaterEqual(r.snapshot.reused_nodes,5)
    def test_O_awesome_median_sma(self):
        mid=[F(r['high']+r['low'],2) for r in ROWS]
        self.near(self.run_value('AWESOME',dict(fast=5,slow=34)).value,mean(mid,5)[-1]-mean(mid,34)[-1])
    def test_P_relative_vigor_buffers(self):
        numerator=[];denominator=[]
        for i in range(3,len(ROWS)):
            w=ROWS[i-3:i+1];numerator.append(sum(F(a*(r['close']-r['open']),6) for a,r in zip((1,2,2,1),w)))
            denominator.append(sum(F(a*(r['high']-r['low']),6) for a,r in zip((1,2,2,1),w)))
        main=[a/b for a,b in zip(mean(numerator,10),mean(denominator,10))]
        signal=sum(a*v for a,v in zip((1,2,2,1),main[-4:]))/6
        self.near(self.run_value('RVI',dict(period=10)).value,main[-1]);self.near(self.run_value('RVI',dict(period=10),'signal').value,signal)
    def test_Q_aroon_ties_and_inclusion(self):
        rows=[dict(open=5,high=h,low=l,close=5) for h,l in [(9,1),(8,2),(9,1),(7,3)]]
        out,_=kernels.calculate('AROON',rows,dict(period=3),['up','down'])
        self.near(out['up'][-1],F(200,3));self.near(out['down'][-1],F(200,3))
        rows[-1]=rows[-2];out,_=kernels.calculate('AROON',rows,dict(period=3),['up','down'])
        self.assertEqual(out['up'][-1],100);self.assertEqual(out['down'][-1],100)
    def test_R_adx_9_9(self):
        for b,ref in zip(('main','plus_di','minus_di'),adx_ref(ROWS,9,9)):
            self.near(self.run_value('ADX_GENERIC',ADX,b).value,ref)
    def test_S_adx_independent_periods_and_methods(self):
        for d,a in [(14,14),(14,9),(9,14)]:
            for b,ref in zip(('main','plus_di','minus_di'),adx_ref(ROWS,d,a)):
                self.near(self.run_value('ADX_GENERIC',dict(ADX,directional=d,adx_period=a),b).value,ref)
        p=dict(ADX,directional_method='WMA',adx_method='EMA')
        self.near(self.run_value('ADX_GENERIC',p).value,adx_ref(ROWS,9,9,'WMA','EMA')[0])
    def test_T_legacy_adx_preserved(self):
        for b in ('main','plus_di','minus_di'):
            d=document('ADX',dict(period=14),self.ds.calendar,b)
            previous=dict(d,version=legacy.VERSION,registry='sf-indicators-3',evaluation='strict_statistics_snapshot')
            self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).value,legacy.evaluate(previous,self.ds,self.at,opt_in=True).value)
    def test_U_unknown_methods(self):
        for value in ('ema','CALLBACK','__import__',None,{},True):
            with self.subTest(value=value),self.assertRaises(api.InvalidDocument):compile_graph(document('MACD',dict(MACD,signal_method=value),self.ds.calendar))
    def test_V_invalid_parameter_domains(self):
        for p in (dict(MACD,fast=7),dict(MACD,fast=True),dict(MACD,signal=0),dict(MACD,slow=501),dict(MACD,slow='7')):
            with self.subTest(p=p),self.assertRaises(api.InvalidDocument):compile_graph(document('MACD',p,self.ds.calendar))
        d=document('MACD',dict(MACD,fast={'parameter':'f'},slow={'parameter':'s'}),self.ds.calendar)
        d['parameters']=dict(f=history.integer(3,[3,8]),s=history.integer(7,[7,9]))
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d['parameters']['f']['domain']=[2,3];d['parameters']['s']['domain']=[7,9]
        g=compile_graph(d);self.assertEqual(g.nodes['value'].buffers['main'].maximum_domain_minimum,12)
    def test_W_dimensional_roles(self):
        self.assertEqual(self.run_value('MACD',MACD).type.kind,'distance')
        self.assertEqual(self.run_value('MACD',MACD,numeric=history.c(7)).type.kind,'scalar')
        for name,p in [('STOCHASTIC',STOCH),('CCI',dict(period=9)),('WILLIAMS_R',dict(period=9)),('RVI',dict(period=9))]:
            self.assertEqual(self.run_value(name,p).type.kind,'scalar')
        d=document('MACD',MACD,self.ds.calendar);d['nodes']['source']['instrument']='VALE3'
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=document('MACD',MACD,self.ds.calendar);d['nodes']['source']['expression']=history.c(4,'price_squared','PETR4')
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
    def test_X_composed_history(self):
        d=document('TRIX',dict(period=30,sign_policy='positive'),self.ds.calendar)
        self.assertEqual(compile_graph(d).nodes['value'].buffers['main'].minimum,89)
        self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).status,'unavailable')
    def test_Y_session_continuity(self):
        ds,at=dataset(25)
        self.near(self.run_value('MACD',MACD,ds=ds,at=at).value,macd_ref(SEQ[:25],MACD)[0])
    def test_Z_real_gap_suspends(self):
        ds,at=dataset(drop=(30,2))
        for name,p in [('MACD',MACD),('ADX_GENERIC',ADX),('ROC',dict(period=1,sign_policy='positive'))]:
            r=api.evaluate(document(name,p,ds.calendar),ds,at,opt_in=True)
            self.assertEqual(r.status,'unavailable');self.assertIn('expected_candle_missing',[m.reason for m in r.snapshot.unavailable])
    def test_AA_future_invariance(self):
        ds,at=dataset(50)
        for name,p in [('MACD',MACD),('STOCHASTIC',STOCH),('ADX_GENERIC',ADX),('RVI',dict(period=10))]:
            d=document(name,p,ds.calendar)
            a=api.evaluate(d,ds,at,opt_in=True);b=api.evaluate(d,self.ds,at,opt_in=True)
            self.assertEqual(a,b)
    def test_AB_deterministic_identities(self):
        d=document('MACD',MACD,self.ds.calendar);other=deepcopy(d);other['nodes']=dict(reversed(list(other['nodes'].items())))
        self.assertEqual(identities(d),identities(other));self.assertEqual(compile_graph(d).nodes['value'].identity,compile_graph(other).nodes['value'].identity)
        other['nodes']['value']['parameters']['signal_method']='EMA'
        self.assertNotEqual(identities(d),identities(other))
        d['nodes']['value']['parameters']['fast']={'parameter':'f'};d['parameters']['f']=history.integer(3,[2,3])
        other=deepcopy(d);other['parameters']['f']['value']=2
        self.assertEqual(identities(d)['structure'],identities(other)['structure']);self.assertNotEqual(identities(d)['assignment'],identities(other)['assignment'])
    def test_AC_effective_dependency_sharing(self):
        d=document('STOCHASTIC',STOCH,self.ds.calendar);d['nodes']['wr']=indicator('WILLIAMS_R',dict(period=5))
        d['expression']=history.op('gt',composition.series('value'),composition.series('wr'))
        r=api.evaluate(d,self.ds,self.at,opt_in=True)
        self.assertEqual(sum(n=='SF_POSITION' for _,n,b in r.snapshot.kernel_calls),2) # two requested buffers, one node pass
        g=compile_graph(d);ids={g.nodes[i].identity for i in g.nodes if g.nodes[i].specification.get('indicator')=='SF_POSITION'}
        self.assertEqual(len(ids),1);self.assertGreaterEqual(r.snapshot.reused_nodes,1)
        d=document('ADX_GENERIC',ADX,self.ds.calendar);d['expression']=history.op('and',*[history.op('ge',composition.series('value',b),history.c(0)) for b in ('main','plus_di','minus_di')])
        with patch.object(kernels,'calculate',wraps=kernels.calculate) as calculate:
            api.evaluate(d,self.ds,self.at,opt_in=True)
            self.assertEqual(sum(c.args[0]=='SF_DIRECTION' for c in calculate.call_args_list),1)
            self.assertEqual(sum(c.args[0]=='SF_DI' for c in calculate.call_args_list),1)
    def test_AD_complexity_and_work_limits(self):
        d=document('MACD',MACD,self.ds.calendar)
        for i in range(5):d['nodes'][f'm{i}']=indicator('MACD',dict(MACD,signal=i+2))
        d['expression']=history.op('and',*[history.op('gt',composition.series(k),history.c(-1000,'distance','PETR4')) for k in ['value']+[f'm{i}' for i in range(5)]])
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        with self.assertRaises(api.EvaluationLimitError):api.evaluate(document('ADX_GENERIC',ADX,self.ds.calendar),self.ds,self.at,opt_in=True,max_work=100)
    def test_AE_constant_signed_nonmonotonic_stability(self):
        for name,p in [('ROC',dict(period=1,sign_policy='positive')),('TRIX',dict(period=3,sign_policy='positive')),('MACD',MACD)]:
            self.near(self.run_value(name,p,numeric=history.c(5)).value,0)
        for name in ('CCI','WILLIAMS_R'):
            rows=[dict(open=5,high=5,low=5,close=5)]*20;ds,at=dataset(20,rows=rows)
            self.assertEqual(api.evaluate(document(name,dict(period=5),ds.calendar),ds,at,opt_in=True).status,'unavailable')
        out,_=kernels.calculate('ROC',[-2,1,-4],dict(period=1,sign_policy='signed_algebraic'),['main'])
        self.near(out['main'][1],-150);self.near(out['main'][2],-500)
        out,_=kernels.calculate('ROC',[-2,1],dict(period=1,sign_policy='positive'),['main']);self.assertIsInstance(out['main'][-1],kernels.Undefined)
        with localcontext() as ctx:
            ctx.prec=8;ctx.rounding=ROUND_UP
            r=self.run_value('CCI',dict(period=9))
        self.assertEqual(r.value,self.run_value('CCI',dict(period=9)).value)
    def test_AF_previous_contracts_and_historical_integrity(self):
        fixture=json.loads((ROOT/'config/generator/statistics_v6_examples.json').read_text())
        pins=dict(fixture['historical_pins_lf'],**json.loads((ROOT/'docs/SF_O12_5B_VALIDATION.json').read_text())['source_sha256_lf'])
        for name,digest in pins.items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest,name)
        anchors=json.loads((ROOT/'docs/SF_O11_STORAGE_VALIDATION.json').read_text())['historical_hashes'];self.assertEqual(len(anchors),201)
        for name,digest in anchors.items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
    def test_opt_in_private_names_versions_and_sources(self):
        d=document('CCI',dict(period=9),self.ds.calendar)
        with self.assertRaises(ValueError):api.evaluate(d,self.ds,self.at)
        for field,value in [('version','sf-expression-6'),('registry','sf-indicators-3'),('types','sf-types-3'),('evaluation','strict_statistics_snapshot')]:
            with self.subTest(field=field),self.assertRaises(api.InvalidDocument):compile_graph(dict(d,**{field:value}))
        for name in kernels.PRIVATE:
            d=document('CCI',dict(period=9),self.ds.calendar);d['nodes']['value'].update(indicator=name,formula=kernels.FORMULAS[name],parameters={})
            with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=document('CCI',dict(period=9),self.ds.calendar);d['nodes']['source']=composition.numeric()
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
    def test_all_authorized_smoothing_methods_stochastic(self):
        raw=[]
        for i in range(4,len(ROWS)):
            w=ROWS[i-4:i+1];lo=min(r['low'] for r in w);hi=max(r['high'] for r in w);raw.append(F(100*(ROWS[i]['close']-lo),hi-lo))
        for method in kernels.METHODS:
            p=dict(STOCH,k_method=method,d_method=method);k=mean(raw,3,method);signal=mean(k,4,method)
            self.near(self.run_value('STOCHASTIC',p).value,k[-1]);self.near(self.run_value('STOCHASTIC',p,'signal').value,signal[-1])
    def test_numeric_near_zero_and_large_translation(self):
        with localcontext() as ctx:
            ctx.prec=120
            values=[Decimal('1e20')+Decimal(i)/Decimal('1e10') for i in (1,8,3,5,2,9)]
            out,_=kernels.calculate('MOMENTUM',values,dict(period=2,mode='difference',sign_policy='signed_algebraic'),['main'])
            self.assertEqual(out['main'][-1],Decimal('4e-10'))
            out,_=kernels.calculate('ROC',[Decimal('1e-24'),Decimal('2e-24')],dict(period=1,sign_policy='positive'),['main'])
            self.assertEqual(out['main'][-1],100)
        with self.assertRaises(ValueError):kernels.calculate('ROC',[Decimal('1e-30'),Decimal('1e30')],dict(period=1,sign_policy='positive'),['main'])

    def test_vector_memory_and_composition_limits(self):
        with patch('strategy_factory.expressions_v7.MAX_VECTOR_CELLS',10):
            with self.assertRaises(api.EvaluationLimitError):api.evaluate(document('MACD',MACD,self.ds.calendar),self.ds,self.at,opt_in=True)
        d=document('ROC',dict(period=1,sign_policy='positive'),self.ds.calendar)
        for j in range(9):
            d['nodes'][f'r{j}']=indicator('ROC',dict(period=1,sign_policy='positive'),'value' if j==0 else f'r{j-1}','main')
        d['expression']=composition.series('r8')
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
    def test_registry_is_closed_and_isolated(self):
        reg=kernels.registry();self.assertEqual(sum(r['public'] for r in reg.values()),32)
        reg['MACD']['parameters'].clear();self.assertEqual(len(kernels.registry()['MACD']['parameters']),6)
        d=document('STOCHASTIC',STOCH,self.ds.calendar);d['nodes']['source']['timeframe']='M1'
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=document('MACD',MACD,self.ds.calendar);d['nodes']['value']['parameters']['callback']='print'
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
    def test_new_seed_boundaries(self):
        cases=[('MACD',MACD,10),('STOCHASTIC',STOCH,10),('RVI',dict(period=10),16),
               ('ADX_GENERIC',ADX,18),('TRIX',dict(period=7,sign_policy='positive'),20),('AROON',dict(period=14),15)]
        for name,p,minimum in cases:
            with self.subTest(name=name):
                d=document(name,p,self.ds.calendar,'up' if name=='AROON' else 'main')
                self.assertEqual(next(iter(compile_graph(d).nodes['value'].buffers.values())).minimum,minimum)
                ds,at=dataset(minimum-1);self.assertEqual(api.evaluate(d,ds,at,opt_in=True).status,'unavailable')
                ds,at=dataset(minimum);self.assertEqual(api.evaluate(d,ds,at,opt_in=True).status,'available')
    def test_directional_neutral_zero_and_single_pass(self):
        rows=[dict(open=5,high=5,low=5,close=5)]*30;ds,at=dataset(30,rows=rows)
        for b in ('main','plus_di','minus_di'):self.assertEqual(self.run_value('ADX_GENERIC',ADX,b,ds,at).value,0)
        r=self.run_value('ADX_GENERIC',ADX)
        self.assertEqual(sum(count for _,name,count in r.snapshot.kernel_passes if name=='SF_DIRECTION'),1)
        self.assertEqual(sum(count for _,name,count in r.snapshot.kernel_passes if name=='SF_DI'),1)

    def test_reproducible_json_examples(self):
        fixture=json.loads((ROOT/'config/generator/oscillators_v7_examples.json').read_text())
        self.assertEqual(fixture['source']['ohlc'],ROWS)
        for example in fixture['examples']:
            r=api.evaluate(example['document'],self.ds,fixture['decision'],opt_in=True)
            self.assertEqual(r.status,'available');self.near(r.value,F(*example['fraction']))


if __name__=='__main__':unittest.main()
