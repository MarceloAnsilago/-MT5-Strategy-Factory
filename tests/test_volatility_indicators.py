"""SF-O12.5D A--AJ: independent math, dimensions, sharing, and causal offline acceptance."""
from copy import deepcopy
from decimal import Decimal,localcontext,ROUND_UP
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,math,unittest
from unittest.mock import patch
import test_oscillator_indicators as previous
from strategy_factory import expressions_v7 as legacy,expressions_v8 as api
from strategy_factory.volatility_graph import compile_graph,identities
from strategy_factory.research import volatility_indicators as kernels

ROOT=Path(__file__).resolve().parents[1]
h=previous.history
c=previous.composition
BOLL=dict(period=7,multiplier='1',mean_method='SMA',dispersion='population')
KELT=dict(mean_period=20,atr_period=10,multiplier='1.5',mean_method='EMA')
REG=dict(period=7,multiplier='2',residual_ddof=2)


def indicator(name,p,inputs):
    return dict(kind='indicator',indicator=name,formula=kernels.FORMULAS[name],parameters=deepcopy(p),inputs=deepcopy(inputs),instrument='PETR4',timeframe='M5')


def inp(name,buffer='value'):return dict(node=name,buffer=buffer)


def document(name,p,cal,buffer=None,expression=None):
    nodes=dict(source=c.numeric(expression or h.ref()))
    inputs=[inp('source')]
    if name=='DONCHIAN':
        nodes=dict(high=c.numeric(h.ref('high')),low=c.numeric(h.ref('low')));inputs=[inp('high'),inp('low')]
    elif name in ('KELTNER','TRUE_RANGE'):
        nodes['ohlc']=c.ohlc()
        if name=='TRUE_RANGE':del nodes['source'];inputs=[inp('ohlc','ohlc')]
        else:inputs.append(inp('ohlc','ohlc'))
    nodes['value']=indicator(name,p,inputs)
    return dict(version=api.VERSION,registry=kernels.VERSION,types='sf-types-2',evaluation='strict_volatility_snapshot',
        calendar=dict(version='sf-calendar-1',identity=cal.identity),primary=dict(instrument='PETR4',timeframe='M5'),parameters={},constraints=[],nodes=nodes,
        expression=c.series('value',buffer or ('middle' if name in ('BOLLINGER','DONCHIAN','KELTNER','ENVELOPES','REGRESSION_CHANNEL') else 'width' if name=='BOLLINGER_BANDWIDTH' else 'main')))


def fraction_decimal(x):return Decimal(x.numerator)/Decimal(x.denominator)


def boll_ref(values,p):
    n=p['period'];w=list(map(F,values[-n:]));m=previous.mean(values,n,p['mean_method'])[-1];average=sum(w)/n
    var=sum((v-average)**2 for v in w)/(n-(p['dispersion']=='sample'))
    with localcontext() as ctx:
        ctx.prec=100;center=fraction_decimal(m);sd=fraction_decimal(var).sqrt();spread=Decimal(str(p['multiplier']))*sd
        return dict(middle=center,upper=center+spread,lower=center-spread,width=2*spread)


def rows_for(closes):return [dict(open=v,high=v+2,low=v-2,close=v) for v in closes]


def atr_ref(rows,p):
    # Independent recurrence, including the approved ATR's first-bar range seed.
    ranges=[F(rows[0]['high']-rows[0]['low'])]
    ranges += [F(max(x['high']-x['low'],abs(x['high']-prev['close']),abs(x['low']-prev['close']))) for prev,x in zip(rows,rows[1:])]
    return previous.mean(ranges,p,'SMMA')


def residual_ref(values,p,ddof):
    w=list(map(F,values[-p:]));xm=F(p-1,2);mean=sum(w)/p
    sxx=sum((F(j)-xm)**2 for j in range(p));sxy=sum((F(j)-xm)*(v-mean) for j,v in enumerate(w))
    slope=sxy/sxx;sse=sum(((v-mean)-slope*(F(j)-xm))**2 for j,v in enumerate(w))
    return mean+slope*xm,slope,sse/(p-ddof)


class VolatilityAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.ds,cls.at=previous.dataset()
    def near(self,value,expected,tol='1e-27'):
        with localcontext() as ctx:
            ctx.prec=100;ref=fraction_decimal(expected) if isinstance(expected,F) else Decimal(str(expected))
            self.assertLessEqual(abs(value-ref),max(Decimal(tol),abs(ref)*Decimal(tol)),(value,ref))
    def evaluate(self,name,p,buffer=None,ds=None,at=None,expression=None):
        ds=ds or self.ds
        return api.evaluate(document(name,p,ds.calendar,buffer,expression),ds,at or self.at,opt_in=True)
    def value(self,*a,**kw):
        r=self.evaluate(*a,**kw);self.assertEqual(r.status,'available',r.snapshot.unavailable);return r.value
    def test_A_bollinger_conventional(self):
        p=dict(BOLL,period=20,multiplier='2')
        for b,ref in boll_ref(previous.SEQ,p).items():self.near(self.value('BOLLINGER',p,b),ref)
    def test_B_bollinger_5_1(self):
        p=dict(BOLL,period=5)
        for b,ref in boll_ref(previous.SEQ,p).items():self.near(self.value('BOLLINGER',p,b),ref)
    def test_C_decimal_multipliers(self):
        for v in ('0','0.5','1','1.5','2','2.5','3.125'):
            p=dict(BOLL,multiplier=v);self.near(self.value('BOLLINGER',p,'upper'),boll_ref(previous.SEQ,p)['upper'])
    def test_D_alternative_compatible_source(self):
        p=dict(BOLL);values=[r['low'] for r in previous.ROWS]
        self.near(self.value('BOLLINGER',p,'lower',expression=h.ref('low')),boll_ref(values,p)['lower'])
        expression=h.c(4)
        r=self.evaluate('BOLLINGER',p,'upper',expression=expression);self.assertEqual((r.status,r.type.kind,r.value),('available','scalar',4))
    def test_E_alternative_mean_arithmetic_dispersion(self):
        for method in kernels.METHODS:
            for dispersion in ('population','sample'):
                p=dict(BOLL,mean_method=method,dispersion=dispersion)
                self.near(self.value('BOLLINGER',p,'upper'),boll_ref(previous.SEQ,p)['upper'])
    def test_F_percent_b_lower_boundary(self):
        rows=rows_for([100]*78+[12,8]);ds,at=previous.dataset(rows=rows)
        self.near(self.value('BOLLINGER_PERCENT_B',dict(BOLL,period=2),ds=ds,at=at),0)
    def test_G_percent_b_upper_boundary(self):
        rows=rows_for([100]*78+[8,12]);ds,at=previous.dataset(rows=rows)
        self.near(self.value('BOLLINGER_PERCENT_B',dict(BOLL,period=2),ds=ds,at=at),100)
    def test_H_percent_b_unclamped_7_1(self):
        for tail,compare in [(110,self.assertGreater),(90,self.assertLess)]:
            seq=[100]*79+[tail];ds,at=previous.dataset(rows=rows_for(seq));r=self.value('BOLLINGER_PERCENT_B',BOLL,ds=ds,at=at)
            ref=boll_ref(seq,BOLL)
            with localcontext() as ctx:
                ctx.prec=90;expected=100*(Decimal(tail)-ref['lower'])/(ref['upper']-ref['lower'])
            self.near(r,expected);compare(r,100 if tail==110 else 0)
    def test_I_coincident_bands_remain_valid(self):
        expression=h.c(100,'price','PETR4')
        for b,ref in [('middle',100),('upper',100),('lower',100),('width',0)]:self.assertEqual(self.value('BOLLINGER',BOLL,b,expression=expression),ref)
        r=self.evaluate('BOLLINGER_PERCENT_B',BOLL,expression=expression)
        self.assertEqual(r.status,'unavailable');self.assertEqual(r.snapshot.unavailable[0].reason,'undefined_statistic')
        self.assertEqual(self.value('BOLLINGER_BANDWIDTH',BOLL,'normalized',expression=expression),0)
    def test_J_bandwidth_absolute_ratio_normalized(self):
        ref=boll_ref(previous.SEQ,BOLL)
        with localcontext() as ctx:
            ctx.prec=100;expected=dict(width=ref['width'],ratio=ref['width']/ref['middle'],normalized=100*ref['width']/ref['middle'])
        for b,v in expected.items():self.near(self.value('BOLLINGER_BANDWIDTH',BOLL,b),v)
    def test_K_bandwidth_nonpositive_center(self):
        for value in (0,-5):
            expression=h.c(value,'price','PETR4')
            self.assertEqual(self.value('BOLLINGER_BANDWIDTH',BOLL,'width',expression=expression),0)
            for b in ('ratio','normalized'):self.assertEqual(self.evaluate('BOLLINGER_BANDWIDTH',BOLL,b,expression=expression).status,'unavailable')
            self.assertEqual(self.value('BOLLINGER',BOLL,'middle',expression=expression),value)
    def test_L_bollinger_family_sharing(self):
        d=document('BOLLINGER',BOLL,self.ds.calendar,'upper')
        d['nodes']['pb']=indicator('BOLLINGER_PERCENT_B',BOLL,[inp('source')]);d['nodes']['bw']=indicator('BOLLINGER_BANDWIDTH',BOLL,[inp('source')])
        d['expression']=h.op('and',h.op('gt',c.series('value','upper'),h.c(0,'price','PETR4')),h.op('lt',c.series('pb'),h.c(200)),h.op('ge',c.series('bw','width'),h.c(0,'distance','PETR4')))
        r=api.evaluate(d,self.ds,self.at,opt_in=True)
        for name in ('SMA','STDDEV','SF_BANDS'):self.assertEqual(sum(n==name for _,n,_ in r.snapshot.kernel_passes),1)
        self.assertGreaterEqual(r.snapshot.reused_nodes,6)
    def test_M_donchian_includes_reference(self):
        p=dict(period=20,offset=0);rows=previous.ROWS[-20:]
        for b,v in [('upper',max(r['high'] for r in rows)),('lower',min(r['low'] for r in rows))]:self.assertEqual(self.value('DONCHIAN',p,b),v)
    def test_N_donchian_excludes_reference(self):
        rows=deepcopy(previous.ROWS);rows[-1]=dict(open=200,high=250,low=190,close=200);ds,at=previous.dataset(rows=rows)
        self.assertEqual(self.value('DONCHIAN',dict(period=20,offset=0),'upper',ds,at),250)
        self.assertEqual(self.value('DONCHIAN',dict(period=20,offset=1),'upper',ds,at),max(r['high'] for r in rows[-21:-1]))
    def test_O_parametric_offset_and_domains(self):
        d=document('DONCHIAN',dict(period=7,offset={'parameter':'o'}),self.ds.calendar,'upper');d['parameters']['o']=h.integer(2,[0,1,2,4])
        g=compile_graph(d);self.assertEqual(g.nodes['value'].buffers['upper'].minimum,9);self.assertEqual(g.nodes['value'].buffers['upper'].maximum_domain_minimum,11)
        self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).value,max(r['high'] for r in previous.ROWS[-9:-2]))
    def test_P_keltner_independent_periods(self):
        p=dict(KELT,mean_period=17,atr_period=9);middle=previous.mean(previous.SEQ,17,'EMA')[-1];atr=atr_ref(previous.ROWS,9)[-1]
        with localcontext() as ctx:
            ctx.prec=90;expected=fraction_decimal(middle)+Decimal('1.5')*fraction_decimal(atr)
        self.near(self.value('KELTNER',p,'upper'),expected,tol='1e-14') # legacy ATR float preserved
        self.assertEqual(compile_graph(document('KELTNER',p,self.ds.calendar)).nodes['value'].buffers['middle'].minimum,17)
    def test_Q_keltner_decimal_multiplier(self):
        p=dict(KELT,multiplier='2.5');expected=F(5)*atr_ref(previous.ROWS,10)[-1]
        self.near(self.value('KELTNER',p,'width'),expected,tol='1e-14')
    def test_R_percent_envelopes(self):
        p=dict(period=9,mean_method='WMA',deviation='2.5');m=previous.mean(previous.SEQ,9,'WMA')[-1]
        for b,v in [('middle',m),('upper',m*F(41,40)),('lower',m*F(39,40)),('width',m/20)]:self.near(self.value('ENVELOPES',p,b),v)
        for bad in ('-1','100','100.1'):
            with self.assertRaises(api.InvalidDocument):compile_graph(document('ENVELOPES',dict(p,deviation=bad),self.ds.calendar))
    def test_S_true_range_consecutive(self):
        x=previous.ROWS[-1];prev=previous.ROWS[-2]
        self.assertEqual(self.value('TRUE_RANGE',{}),max(x['high']-x['low'],abs(x['high']-prev['close']),abs(x['low']-prev['close'])))
        ds,at=previous.dataset(1);self.assertEqual(self.evaluate('TRUE_RANGE',{},ds=ds,at=at).status,'unavailable')
    def test_T_true_range_valid_session_gap(self):
        rows=deepcopy(previous.ROWS);rows[23]=dict(open=100,high=103,low=98,close=100);rows[24]=dict(open=130,high=135,low=128,close=132)
        ds,at=previous.dataset(25,rows=rows);self.assertEqual(self.value('TRUE_RANGE',{},ds=ds,at=at),35)
    def test_U_regression_known_residuals(self):
        middle,slope,var=residual_ref(previous.SEQ,7,2)
        with localcontext() as ctx:
            ctx.prec=100;upper=fraction_decimal(middle)+2*fraction_decimal(var).sqrt();width=4*fraction_decimal(var).sqrt()
        for b,v in [('middle',middle),('slope',slope),('upper',upper),('width',width)]:self.near(self.value('REGRESSION_CHANNEL',REG,b),v)
        pop=dict(REG,residual_ddof=0);_,_,var=residual_ref(previous.SEQ,7,0)
        with localcontext() as ctx:ctx.prec=100;expected=4*fraction_decimal(var).sqrt()
        self.near(self.value('REGRESSION_CHANNEL',pop,'width'),expected)
    def test_V_perfectly_linear_and_constant_regression(self):
        for seq in ([100+2*j for j in range(80)],[100]*80):
            ds,at=previous.dataset(rows=rows_for(seq))
            self.assertEqual(self.value('REGRESSION_CHANNEL',REG,'width',ds,at),0)
            self.assertEqual(self.value('REGRESSION_CHANNEL',REG,'middle',ds,at),seq[-1])
            r=self.evaluate('REGRESSION_CHANNEL',REG,'r2',ds,at)
            if seq[0]==seq[-1]:self.assertEqual(r.status,'unavailable')
            else:self.assertEqual(r.value,1)
    def test_W_historical_volatility_independent(self):
        for method in ('simple','log'):
            for ddof in (0,1):
                p=dict(period=9,return_method=method,ddof=ddof)
                if method=='simple':
                    returns=[F(a,b)-1 for a,b in zip(previous.SEQ[-9:],previous.SEQ[-10:-1])];m=sum(returns)/9;v=sum((r-m)**2 for r in returns)/(9-ddof)
                    with localcontext() as ctx:ctx.prec=100;ref=fraction_decimal(v).sqrt()
                    self.near(self.value('HISTORICAL_VOLATILITY',p),ref)
                else:
                    returns=[math.log(a/b) for a,b in zip(previous.SEQ[-9:],previous.SEQ[-10:-1])];m=sum(returns)/9;ref=math.sqrt(sum((r-m)**2 for r in returns)/(9-ddof))
                    self.near(self.value('HISTORICAL_VOLATILITY',p),ref,tol='1e-14')
    def test_X_invalid_return_sources(self):
        p=dict(period=7,return_method='log',ddof=0)
        for value in (0,-1):self.assertEqual(self.evaluate('HISTORICAL_VOLATILITY',p,expression=h.c(value,'price','PETR4')).status,'unavailable')
        for kind in ('scalar','distance','price_squared','price_per_bar'):
            with self.assertRaises(api.InvalidDocument):compile_graph(document('HISTORICAL_VOLATILITY',p,self.ds.calendar,expression=h.c(1,kind,'PETR4' if kind!='scalar' else None)))
    def test_Y_composition_on_band_buffers(self):
        d=document('BOLLINGER_PERCENT_B',BOLL,self.ds.calendar)
        d['nodes']['smooth']=indicator('EMA',dict(period=9),[inp('value','main')]);d['expression']=c.series('smooth')
        ref=[]
        for i in range(6,len(previous.SEQ)):
            b=boll_ref(previous.SEQ[:i+1],BOLL)
            with localcontext() as ctx:ctx.prec=100;ref.append(100*(Decimal(previous.SEQ[i])-b['lower'])/(b['upper']-b['lower']))
        self.near(api.evaluate(d,self.ds,self.at,opt_in=True).value,previous.mean(ref,9,'EMA')[-1])
        d=document('BOLLINGER',BOLL,self.ds.calendar,'width');d['nodes']['smooth']=indicator('SMA',dict(period=20),[inp('value','width')]);d['expression']=c.series('smooth')
        expected=[boll_ref(previous.SEQ[:i+1],BOLL)['width'] for i in range(6,80)]
        self.near(api.evaluate(d,self.ds,self.at,opt_in=True).value,previous.mean(expected,20)[-1])
    def test_Z_historical_channel_query(self):
        d=document('BOLLINGER',BOLL,self.ds.calendar,'upper');d['expression']=h.query('highest',c.series('value','upper'),10)
        expected=max(boll_ref(previous.SEQ[:i+1],BOLL)['upper'] for i in range(70,80))
        self.near(api.evaluate(d,self.ds,self.at,opt_in=True).value,expected)
    def test_AA_dimensions_and_instruments(self):
        for name,p,buffer,kind in [('BOLLINGER',BOLL,'upper','price'),('BOLLINGER',BOLL,'width','distance'),('BOLLINGER_PERCENT_B',BOLL,'main','scalar'),('BOLLINGER_BANDWIDTH',BOLL,'normalized','percent'),('REGRESSION_CHANNEL',REG,'slope','price_per_bar'),('HISTORICAL_VOLATILITY',dict(period=7,return_method='simple',ddof=0),'main','scalar'),('TRUE_RANGE',{},'main','distance')]:
            r=self.evaluate(name,p,buffer);self.assertEqual((r.type.kind,r.type.instrument),(kind,'PETR4'))
        d=document('BOLLINGER',BOLL,self.ds.calendar,'width');d['expression']=h.op('gt',c.series('value','width'),h.c(1,'price','PETR4'))
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=document('DONCHIAN',dict(period=7,offset=0),self.ds.calendar);d['nodes']['low']['instrument']='VALE3'
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
    def test_AB_history_chain_and_domain(self):
        d=document('BOLLINGER_PERCENT_B',dict(BOLL,period=70),self.ds.calendar);d['nodes']['ema']=indicator('EMA',dict(period=20),[inp('value','main')]);d['expression']=c.series('ema')
        self.assertEqual(compile_graph(d).nodes['ema'].buffers['main'].minimum,89)
        self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).status,'unavailable')
    def test_AC_valid_session_continuity(self):
        ds,at=previous.dataset(25);self.near(self.value('BOLLINGER',BOLL,'upper',ds,at),boll_ref(previous.SEQ[:25],BOLL)['upper'])
    def test_AD_missing_expected_candle_suspends(self):
        ds,at=previous.dataset(drop=(30,2))
        for name,p in [('BOLLINGER',BOLL),('TRUE_RANGE',{}),('DONCHIAN',dict(period=7,offset=0)),('HISTORICAL_VOLATILITY',dict(period=7,return_method='simple',ddof=0))]:
            r=self.evaluate(name,p,ds=ds,at=at);self.assertEqual(r.status,'unavailable');self.assertIn('expected_candle_missing',[m.reason for m in r.snapshot.unavailable])
    def test_AE_future_invariance(self):
        ds,at=previous.dataset(50)
        for name,p,buffer in [('BOLLINGER',BOLL,'upper'),('REGRESSION_CHANNEL',REG,'width'),('DONCHIAN',dict(period=7,offset=1),'upper'),('HISTORICAL_VOLATILITY',dict(period=7,return_method='log',ddof=1),'main')]:
            d=document(name,p,ds.calendar,buffer);self.assertEqual(api.evaluate(d,ds,at,opt_in=True),api.evaluate(d,self.ds,at,opt_in=True))
    def test_AF_deterministic_identity(self):
        d=document('BOLLINGER',dict(BOLL,multiplier={'parameter':'k'}),self.ds.calendar);d['parameters']['k']=dict(type='scalar',instrument=None,mode='variable',value='1',domain=['0.5','1','2.5'])
        other=deepcopy(d);other['nodes']=dict(reversed(list(other['nodes'].items())));self.assertEqual(identities(d),identities(other))
        other['parameters']['k']['value']='2.5';self.assertEqual(identities(d)['structure'],identities(other)['structure']);self.assertNotEqual(identities(d)['assignment'],identities(other)['assignment'])
        r=api.evaluate(other,self.ds,self.at,opt_in=True);self.near(r.value,boll_ref(previous.SEQ,dict(BOLL,multiplier='2.5'))['middle'])
    def test_AG_reuse_ols_atr_extrema_and_direction(self):
        d=document('REGRESSION_CHANNEL',REG,self.ds.calendar,'width');d['nodes']['ols']=indicator('LINEAR_REGRESSION',dict(period=7),[inp('source')]);d['nodes']['slope']=indicator('SLOPE',dict(period=7),[inp('source')])
        d['expression']=h.op('and',h.op('ge',c.series('value','width'),h.c(0,'distance','PETR4')),h.op('eq',c.series('ols','slope'),c.series('slope')))
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.assertEqual(sum(n=='SF_OLS' for _,n,_ in r.snapshot.kernel_passes),1)
        d=document('KELTNER',KELT,self.ds.calendar,'width');d['nodes']['atr']=indicator('ATR',dict(period=10),[inp('ohlc','ohlc')]);d['nodes']['ema']=indicator('EMA',dict(period=20),[inp('source')]);d['expression']=h.op('and',h.op('ge',c.series('value','width'),c.series('atr')),h.op('gt',c.series('ema'),h.c(0,'price','PETR4')))
        r=api.evaluate(d,self.ds,self.at,opt_in=True)
        for name in ('ATR','EMA'):self.assertEqual(sum(n==name for _,n,_ in r.snapshot.kernel_passes),1)
        d=document('TRUE_RANGE',{},self.ds.calendar);d['nodes']['adx']=indicator('ADX_GENERIC',previous.ADX,[inp('ohlc','ohlc')]);d['expression']=h.op('and',h.op('ge',c.series('value'),h.c(0,'distance','PETR4')),h.op('ge',c.series('adx'),h.c(0)))
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.assertEqual(sum(n=='SF_DIRECTION' for _,n,_ in r.snapshot.kernel_passes),1)
        d=document('DONCHIAN',dict(period=7,offset=1),self.ds.calendar,'upper');d['nodes']['extreme']=c.numeric(h.query('highest',c.series('high','value'),7,1));d['expression']=h.op('eq',c.series('value','upper'),c.series('extreme','value'))
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.assertTrue(r.value);self.assertGreaterEqual(r.snapshot.reused_nodes,1)
    def test_AH_complexity_work_and_memory(self):
        d=document('BOLLINGER',BOLL,self.ds.calendar,'upper')
        for j in range(8):d['nodes'][f'b{j}']=indicator('BOLLINGER',dict(BOLL,period=j+2),[inp('source')])
        d['expression']=h.op('gt',c.series('value','upper'),h.c(0,'price','PETR4'))
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=document('BOLLINGER',BOLL,self.ds.calendar,'upper')
        with self.assertRaises(api.EvaluationLimitError):api.evaluate(d,self.ds,self.at,opt_in=True,max_work=100)
        with patch('strategy_factory.expressions_v8.MAX_VECTOR_CELLS',10):
            with self.assertRaises(api.EvaluationLimitError):api.evaluate(d,self.ds,self.at,opt_in=True)
    def test_AI_numerical_stability(self):
        expression=h.c(100,'price','PETR4')
        self.assertEqual(self.value('REGRESSION_CHANNEL',REG,'width',expression=expression),0)
        p=dict(period=7,return_method='log',ddof=1);self.assertEqual(self.value('HISTORICAL_VOLATILITY',p,expression=expression),0)
        with localcontext() as ctx:
            ctx.prec=8;ctx.rounding=ROUND_UP;r=self.evaluate('BOLLINGER',BOLL,'upper')
        self.assertEqual(r.value,self.value('BOLLINGER',BOLL,'upper'))
        with localcontext() as ctx:
            ctx.prec=120;values=[Decimal('1e20')+Decimal(x)/Decimal('1e8') for x in previous.SEQ[-7:]]
            out,_=kernels.calculate('SF_OLS',values,dict(period=7),['sse']);base,_,var=residual_ref(previous.SEQ,7,0)
            self.near(out['sse'][-1],fraction_decimal(var)*7/Decimal('1e16'),tol='1e-40')
    def test_AJ_immutable_prior_contracts_and_201_files(self):
        anchors=json.loads((ROOT/'docs/SF_O11_STORAGE_VALIDATION.json').read_text())['historical_hashes'];self.assertEqual(len(anchors),201)
        for name,digest in anchors.items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        for report in ('SF_O12_5B_VALIDATION.json','SF_O12_5C_VALIDATION.json'):
            pins=json.loads((ROOT/'docs'/report).read_text())['source_sha256_lf']
            for name,digest in pins.items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest,name)
    def test_closed_methods_full_domains_and_invalid_parameters(self):
        for updates in [dict(period=True),dict(period=1),dict(multiplier='-1'),dict(multiplier='101'),dict(multiplier=float('inf')),dict(mean_method='callback'),dict(dispersion='EMA'),dict(extra=1)]:
            with self.subTest(updates=updates),self.assertRaises(api.InvalidDocument):compile_graph(document('BOLLINGER',dict(BOLL,**updates),self.ds.calendar))
        d=document('BOLLINGER',dict(BOLL,multiplier={'parameter':'k'}),self.ds.calendar);d['parameters']['k']=dict(type='scalar',instrument=None,mode='variable',value='1',domain=['-0.5','1'])
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=document('REGRESSION_CHANNEL',dict(REG,period=2,residual_ddof=2),self.ds.calendar)
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        for value in (-1,10001,True,1.5):
            with self.assertRaises(api.InvalidDocument):compile_graph(document('DONCHIAN',dict(period=7,offset=value),self.ds.calendar))
    def test_opt_in_versions_private_formulas_and_source_arity(self):
        d=document('BOLLINGER',BOLL,self.ds.calendar)
        with self.assertRaises(ValueError):api.evaluate(d,self.ds,self.at)
        for key,value in [('version',legacy.VERSION),('registry','sf-indicators-4'),('types','sf-types-3')]:
            with self.assertRaises(api.InvalidDocument):compile_graph(dict(d,**{key:value}))
        for name in kernels.PRIVATE:
            bad=deepcopy(d);bad['nodes']['value'].update(indicator=name,formula=kernels.FORMULAS[name],parameters={})
            with self.assertRaises(api.InvalidDocument):compile_graph(bad)
        bad=document('KELTNER',KELT,self.ds.calendar);bad['nodes']['value']['inputs'].pop()
        with self.assertRaises(api.InvalidDocument):compile_graph(bad)
    def test_forwarded_buffers_have_individual_dependencies(self):
        d=document('REGRESSION_CHANNEL',REG,self.ds.calendar,'r2');g=compile_graph(d)
        for buffer in g.nodes['value'].buffers.values():self.assertEqual(len(buffer.dependencies),1)
        d['expression']=c.series('value','upper');r=api.evaluate(d,self.ds,self.at,opt_in=True)
        root=next(proof for proof in r.snapshot.buffers if proof.identity==g.nodes['value'].buffers['upper'].identity)
        self.assertEqual(len(root.dependencies),1)
    def test_missing_normalization_preserves_band_proof(self):
        d=document('BOLLINGER',BOLL,self.ds.calendar,'upper',h.c(0,'price','PETR4'))
        d['nodes']['pb']=indicator('BOLLINGER_PERCENT_B',BOLL,[inp('source')])
        d['expression']=h.op('and',h.op('ge',c.series('value','upper'),h.c(0,'price','PETR4')),h.op('ge',c.series('pb'),h.c(0)))
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.assertEqual(r.status,'unavailable')
        identity=compile_graph(d).nodes['value'].buffers['upper'].identity
        proof=next(proof for proof in r.snapshot.buffers if proof.identity==identity)
        self.assertEqual(Decimal(proof.value),0)
    def test_ols_public_values_equal_v7(self):
        for b in ('fitted','intercept','slope','r2'):
            d=previous.document('LINEAR_REGRESSION',dict(period=7),self.ds.calendar,b)
            old=legacy.evaluate(d,self.ds,self.at,opt_in=True)
            d.update(version=api.VERSION,registry=kernels.VERSION,evaluation='strict_volatility_snapshot')
            self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).value,old.value)
    def test_seeds_at_minimum_and_previous_observation(self):
        cases=[('BOLLINGER',BOLL,'upper',7),('DONCHIAN',dict(period=7,offset=1),'upper',8),('KELTNER',KELT,'upper',20),('TRUE_RANGE',{},'main',2),('REGRESSION_CHANNEL',REG,'width',7),('HISTORICAL_VOLATILITY',dict(period=7,return_method='simple',ddof=0),'main',8)]
        for name,p,b,minimum in cases:
            with self.subTest(name=name):
                d=document(name,p,self.ds.calendar,b);self.assertEqual(compile_graph(d).nodes['value'].buffers[b].minimum,minimum)
                ds,at=previous.dataset(minimum-1);self.assertEqual(api.evaluate(d,ds,at,opt_in=True).status,'unavailable')
                ds,at=previous.dataset(minimum);self.assertEqual(api.evaluate(d,ds,at,opt_in=True).status,'available')
    def test_additional_generic_channel_expressions(self):
        d=document('BOLLINGER',BOLL,self.ds.calendar,'lower')
        d['expression']=h.op('sub',h.ref('low'),c.series('value','lower'))
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.assertEqual(r.type.kind,'distance');self.near(r.value,Decimal(previous.ROWS[-1]['low'])-boll_ref(previous.SEQ,BOLL)['lower'])
        d=document('DONCHIAN',dict(period=20,offset=1),self.ds.calendar,'upper');d['expression']=h.op('sub',h.ref(),c.series('value','upper'))
        self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).type.kind,'distance')
        d=document('BOLLINGER',BOLL,self.ds.calendar,'width');d['nodes']['ohlc']=c.ohlc();d['nodes']['kel']=indicator('KELTNER',KELT,[inp('source'),inp('ohlc','ohlc')]);d['expression']=h.op('gt',c.series('value','width'),c.series('kel','width'))
        self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).type.kind,'boolean')
    def test_envelopes_nonpositive_mean_and_registry_isolation(self):
        p=dict(period=1,mean_method='EMA',deviation='1')
        self.assertEqual(self.value('ENVELOPES',p,'middle',expression=h.c(-1,'price','PETR4')),-1)
        self.assertEqual(self.evaluate('ENVELOPES',p,'upper',expression=h.c(-1,'price','PETR4')).status,'unavailable')
        reg=kernels.registry();self.assertEqual(sum(r['public'] for r in reg.values()),41);reg['BOLLINGER']['buffers'].clear();self.assertEqual(len(kernels.registry()['BOLLINGER']['buffers']),4)

    def test_reproducible_json_examples(self):
        fixture=json.loads((ROOT/'config/generator/volatility_v8_examples.json').read_text())
        for example in fixture['examples']:
            r=api.evaluate(example['document'],self.ds,fixture['decision'],opt_in=True)
            self.assertEqual(r.status,'available');self.near(r.value,example['expected'],example['relative_and_absolute_tolerance'])

    def test_generic_atr_ratio_channel_position_and_historical_width(self):
        d=document('TRUE_RANGE',{},self.ds.calendar);del d['nodes']['value']
        d['nodes']['atr']=indicator('ATR',dict(period=14),[inp('ohlc','ohlc')])
        d['nodes']['mean']=indicator('SMA',dict(period=20),[inp('atr','main')])
        d['expression']=h.op('div',c.series('atr'),c.series('mean'))
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.assertEqual((r.status,r.type.kind),('available','scalar'))
        atr=atr_ref(previous.ROWS,14);self.near(r.value,atr[-1]/(sum(atr[-20:])/20),tol='1e-14')
        d=document('DONCHIAN',dict(period=20,offset=0),self.ds.calendar,'upper')
        d['expression']=h.op('div',h.op('sub',h.ref(),c.series('value','lower')),h.op('sub',c.series('value','upper'),c.series('value','lower')))
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.assertEqual(r.type.kind,'scalar')
        lo=min(x['low'] for x in previous.ROWS[-20:]);hi=max(x['high'] for x in previous.ROWS[-20:])
        self.near(r.value,F(previous.SEQ[-1]-lo,hi-lo))
        d=document('BOLLINGER',BOLL,self.ds.calendar,'width');d['expression']=h.op('gt',c.series('value','width'),c.series('value','width',shift=2))
        self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).type.kind,'boolean')


if __name__=='__main__':unittest.main()
