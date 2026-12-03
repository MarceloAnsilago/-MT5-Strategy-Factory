"""SF-O12.5E A--AS independent Fraction oracles and synthetic volume provenance acceptance."""
from copy import deepcopy
from decimal import Decimal,localcontext,ROUND_UP
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,unittest
from unittest.mock import patch
import test_oscillator_indicators as prior
import test_volatility_indicators as volatility
from strategy_factory import expressions_v9 as api,volume_types as types
from strategy_factory.volume_graph import compile_graph,identities
from strategy_factory.research import volume_indicators as kernels
from strategy_factory.research.volume_dataset import VolumeDataset,VERSION as SOURCE_VERSION,DATASET_VERSION
from strategy_factory.research.calendar_series import SeriesContext

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/'tests/fixtures/research/volume_v1.json'
FIXTURE_SHA='137d985a29bbbaf900c681afbf7b64f99c9af8fcd99003fed3e4ba8194a06acd'
VOLUMES=[(j*11%23)*3 for j in range(80)]
TICKS=[5*(j%7+1)+2 for j in range(80)]
h=prior.history;c=prior.composition
ORIGIN='2026-01-05T09:00:00+00:00';OBV_ORIGIN='2026-01-05T09:05:00+00:00'
REAL=dict(volume_policy='real_quantity')
OHLC=('MFI','ACCUMULATION_DISTRIBUTION','CMF','CHAIKIN_OSCILLATOR')


def fixture():return json.loads(FIXTURE.read_text(encoding='utf8'))


def datasets(count=80,price_rows=None,fault=None,zero=False,scale='1',drop_price=None):
    prices,at=prior.dataset(count,drop=drop_price,rows=price_rows or prior.ROWS);package=fixture();allowed={b.opened.isoformat() for b in prices._bars}
    with localcontext() as ctx:
        ctx.prec=120
        for stream in package['sources']:
            stream['rows']=[r for r in stream['rows'] if r['time'] in allowed]
            if stream['metadata']['id']=='real':
                for row in stream['rows']:row['value']='0' if zero else str(Decimal(row['value'])*Decimal(scale))
                if fault:
                    index,state=fault
                    time=fixture()['sources'][0]['rows'][index]['time']
                    for row in stream['rows']:
                        if row['time']==time:row.update(state=state,value=None)
    return VolumeDataset(prices,package),at,package


def manifest(package=None,name='real'):return deepcopy(next(s['metadata'] for s in (package or fixture())['sources'] if s['metadata']['id']==name))


def volume_source(meta,tf='M5'):return dict(kind='volume_source',instrument='PETR4',timeframe=tf,source=deepcopy(meta))
def inp(node,buffer='value'):return dict(node=node,buffer=buffer)
def indicator(name,p,inputs):return dict(kind='indicator',indicator=name,formula=kernels.FORMULAS[name],parameters=deepcopy(p),inputs=deepcopy(inputs),instrument='PETR4',timeframe='M5')


def document(name,p,cal,meta=None,buffer='main',price_expression=None):
    meta=meta or manifest();nodes=dict(volume=volume_source(meta))
    if name=='RVOL':inputs=[inp('volume')]
    else:
        nodes['source']=c.ohlc() if name in OHLC else c.numeric(price_expression or h.ref())
        inputs=[inp('source','ohlc' if name in OHLC else 'value'),inp('volume')]
    nodes['value']=indicator(name,p,inputs)
    return dict(version=api.VERSION,registry=kernels.VERSION,types=types.VERSION,evaluation='strict_volume_snapshot',calendar=dict(version='sf-calendar-1',identity=cal.identity),
                primary=dict(instrument='PETR4',timeframe='M5'),parameters={},constraints=[],nodes=nodes,expression=c.series('value',buffer))


def raw_document(cal,meta=None,tf='M5'):
    d=document('RVOL',dict(period=2,method='SMA',reference='including',**REAL),cal,meta)
    del d['nodes']['value'];d['nodes']['volume']['timeframe']=tf;d['expression']=c.series('volume','value');return d


def quantity(value,kind,meta=None):return dict(kind='constant',type=kind,instrument='PETR4',volume=meta or manifest(),value=str(value))


def obv_ref(closes=prior.SEQ,volumes=VOLUMES,start=1):
    total=F(0);out=[]
    for j in range(start,len(closes)):
        total+=volumes[j] if closes[j]>closes[j-1] else -volumes[j] if closes[j]<closes[j-1] else 0
        out.append(total)
    return out


def money_flow_ref(rows=prior.ROWS,volumes=VOLUMES):
    return [F((r['close']-r['low'])-(r['high']-r['close']),r['high']-r['low'])*v for r,v in zip(rows,volumes)]


def cumulative(values):
    result=[];state=F(0)
    for x in values:state+=F(x);result.append(state)
    return result


def mfi_ref(rows,volumes,p):
    typical=[F(r['high']+r['low']+r['close'],3) for r in rows];pos=neg=F(0)
    for j in range(len(rows)-p,len(rows)):
        flow=typical[j]*volumes[j]
        if typical[j]>typical[j-1]:pos+=flow
        elif typical[j]<typical[j-1]:neg+=flow
    return 100*pos/(pos+neg) if pos+neg else None


class VolumeAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.ds,cls.at,cls.package=datasets()
    def near(self,value,expected,tol='1e-27'):
        with localcontext() as ctx:
            ctx.prec=120;expected=Decimal(expected.numerator)/Decimal(expected.denominator) if isinstance(expected,F) else Decimal(str(expected))
            self.assertLessEqual(abs(value-expected),max(Decimal(tol),abs(expected)*Decimal(tol)))
    def evaluate(self,name,p,buffer='main',ds=None,at=None,meta=None,price_expression=None):
        ds=ds or self.ds
        return api.evaluate(document(name,p,ds.calendar,meta,buffer,price_expression),ds,at or self.at,opt_in=True)
    def value(self,*args,**kw):
        r=self.evaluate(*args,**kw);self.assertEqual(r.status,'available',r.snapshot.unavailable);return r.value
    def raw(self,ds=None,at=None,meta=None,tf='M5'):
        ds=ds or self.ds;return api.evaluate(raw_document(ds.calendar,meta,tf),ds,at or self.at,opt_in=True)
    def test_A_explicit_tick_source(self):
        r=self.raw(meta=manifest(name='ticks'));self.assertEqual(r.value,TICKS[-1]);self.assertEqual(r.type.volume.nature,'tick_count');self.assertEqual(r.type.unit,'ticks')
        self.assertEqual(r.snapshot.volume_sources[0]['nature'],'tick_count')
    def test_B_explicit_real_quantity_source(self):
        r=self.raw();self.assertEqual(r.value,VOLUMES[-1]);self.assertEqual(r.type.volume.nature,'traded_quantity');self.assertEqual(r.type.unit,'shares')
    def test_C_no_automatic_source_substitution(self):
        package=fixture();package['sources']=package['sources'][1:];prices,_=prior.dataset();ds=VolumeDataset(prices,package)
        r=self.raw(ds=ds);self.assertEqual(r.status,'unavailable');self.assertEqual(r.snapshot.unavailable[0].reason,'volume_source_mismatch')
        with self.assertRaises(api.InvalidDocument):compile_graph(document('OBV',dict(origin=OBV_ORIGIN,**REAL),self.ds.calendar,manifest(name='ticks')))
    def test_D_observed_zero_missing_and_pending(self):
        ds,at,_=datasets(1);r=self.raw(ds,at);self.assertEqual((r.status,r.value),('available',0))
        for state,reason in [('missing','volume_missing'),('pending','volume_not_yet_available'),('invalid','volume_invalid')]:
            ds,at,_=datasets(fault=(399,state));r=self.raw(ds,at);self.assertEqual(r.status,'unavailable');self.assertEqual(r.snapshot.unavailable[0].reason,reason)
    def test_E_negative_raw_volume_rejected(self):
        p=fixture();p['sources'][0]['rows'][0]['value']='-0.01';prices,_=prior.dataset()
        with self.assertRaises(ValueError):VolumeDataset(prices,p)
        d=raw_document(self.ds.calendar);d['nodes']['volume']=c.numeric(quantity(-1,'volume'))
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
    def test_F_temporal_sum_aggregation(self):
        self.assertEqual(self.raw().value,sum(F(r['value']) for r in fixture()['sources'][0]['rows'][-5:]))
        self.assertEqual(self.raw(tf='M15',at='2026-01-08T09:30:00Z').value,sum(VOLUMES[75:78]))
    def test_G_incomplete_aggregation_suspends(self):
        ds,at,_=datasets(fault=(398,'missing'));self.assertEqual(self.raw(ds,at).status,'unavailable')
        ds,at,_=datasets(drop_price=(79,3));r=self.raw(ds,at);self.assertEqual(r.status,'unavailable');self.assertEqual(r.snapshot.unavailable[0].reason,'expected_candle_missing')
    def test_H_units_provenance_and_dataset_identity(self):
        r=self.raw();self.assertEqual(r.type.instrument,'PETR4');self.assertEqual(r.type.volume.unit,'shares')
        for field,value in [('unit','contracts'),('provider','other-synthetic-provider'),('dataset_id','other-dataset'),('origin','other-fixture')]:
            m=manifest();m[field]=value;other=compile_graph(raw_document(self.ds.calendar,m)).nodes['volume'].identity
            self.assertNotEqual(other,compile_graph(raw_document(self.ds.calendar)).nodes['volume'].identity)
    def test_I_sma_volume(self):
        d=raw_document(self.ds.calendar);d['nodes']['mean']=indicator('SMA',dict(period=9),[inp('volume')]);d['expression']=c.series('mean')
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.near(r.value,F(sum(VOLUMES[-9:]),9));self.assertEqual(r.type.kind,'volume');self.assertEqual(r.type.volume.unit,'shares')
    def test_J_ema_volume(self):
        d=raw_document(self.ds.calendar);d['nodes']['mean']=indicator('EMA',dict(period=9),[inp('volume')]);d['expression']=c.series('mean')
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.near(r.value,prior.mean(VOLUMES,9,'EMA')[-1]);self.assertEqual(r.type.volume.nature,'traded_quantity')
    def test_K_volume_statistics_and_wma_smma(self):
        n=9;w=list(map(F,VOLUMES[-n:]));mean=sum(w)/n;var=sum((v-mean)**2 for v in w)/n
        with localcontext() as ctx:ctx.prec=110;sd=(Decimal(var.numerator)/Decimal(var.denominator)).sqrt();z=(Decimal(VOLUMES[-1])-Decimal(mean.numerator)/Decimal(mean.denominator))/sd
        for name,p,expected,kind in [('WMA',dict(period=n),prior.mean(VOLUMES,n,'WMA')[-1],'volume'),('SMMA',dict(period=n),prior.mean(VOLUMES,n,'SMMA')[-1],'volume'),('SUM',dict(period=n),sum(w),'volume_sum'),('VAR',dict(period=n,ddof=0),var,'volume_squared'),('STDDEV',dict(period=n,ddof=0),sd,'volume'),('ZSCORE',dict(period=n,ddof=0),z,'scalar')]:
            d=raw_document(self.ds.calendar);d['nodes']['stat']=indicator(name,p,[inp('volume')]);d['expression']=c.series('stat');r=api.evaluate(d,self.ds,self.at,opt_in=True)
            self.near(r.value,expected);self.assertEqual(r.type.kind,kind);self.assertIsNotNone(r.type.volume)
    def test_L_obv_nonmonotonic(self):self.near(self.value('OBV',dict(origin=OBV_ORIGIN,**REAL)),obv_ref()[-1])
    def test_M_obv_unchanged_close(self):
        rows=deepcopy(prior.ROWS);rows[-1]=deepcopy(rows[-2]);ds,at,_=datasets(price_rows=rows)
        seq=[r['close'] for r in rows];self.near(self.value('OBV',dict(origin=OBV_ORIGIN,**REAL),ds=ds,at=at),obv_ref(seq)[-1])
        self.assertEqual(obv_ref(seq)[-1],obv_ref(seq)[-2])
    def test_N_obv_explicit_origin_and_first_output(self):
        origin='2026-01-05T10:40:00Z';self.near(self.value('OBV',dict(origin=origin,**REAL)),obv_ref(start=20)[-1])
        ds,at,_=datasets(2);self.near(self.value('OBV',dict(origin=OBV_ORIGIN,**REAL),ds=ds,at=at),VOLUMES[1])
        ds,at,_=datasets(1);self.assertEqual(self.evaluate('OBV',dict(origin=OBV_ORIGIN,**REAL),ds=ds,at=at).status,'unavailable')
        self.assertEqual(self.evaluate('OBV',dict(origin=ORIGIN,**REAL)).status,'unavailable') # previous close at origin unavailable
    def test_O_obv_above_ema50(self):
        d=document('OBV',dict(origin=OBV_ORIGIN,**REAL),self.ds.calendar);d['nodes']['ema']=indicator('EMA',dict(period=50),[inp('value','main')]);d['expression']=h.op('gt',c.series('value'),c.series('ema'))
        values=obv_ref();r=api.evaluate(d,self.ds,self.at,opt_in=True);self.assertEqual(r.value,values[-1]>prior.mean(values,50,'EMA')[-1])
    def test_P_slope_obv_dimension(self):
        d=document('OBV',dict(origin=OBV_ORIGIN,**REAL),self.ds.calendar);d['nodes']['slope']=indicator('SLOPE',dict(period=10),[inp('value','main')]);d['expression']=c.series('slope')
        r=api.evaluate(d,self.ds,self.at,opt_in=True);_,slope,_=volatility.residual_ref(obv_ref(),10,0);self.near(r.value,slope);self.assertEqual(r.type.kind,'volume_per_bar')
        d['expression']=h.op('gt',c.series('slope'),quantity(0,'volume_per_bar'));self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).value,slope>0)
    def test_Q_historical_obv_extremes_and_delta(self):
        d=document('OBV',dict(origin=OBV_ORIGIN,**REAL),self.ds.calendar);d['expression']=h.query('highest',c.series('value'),10)
        self.near(api.evaluate(d,self.ds,self.at,opt_in=True).value,max(obv_ref()[-10:]))
        d['expression']=h.op('sub',c.series('value'),c.series('value',shift=2));self.near(api.evaluate(d,self.ds,self.at,opt_in=True).value,obv_ref()[-1]-obv_ref()[-2])
    def test_R_session_vwap(self):
        p=dict(mode='session',origin=None,period=None,**REAL);start=72
        ref=F(sum(a*b for a,b in zip(prior.SEQ[start:],VOLUMES[start:])),sum(VOLUMES[start:]))
        self.near(self.value('VWAP',p),ref)
    def test_S_vwap_new_session_reset(self):
        ds,at,_=datasets(25);p=dict(mode='session',origin=None,period=None,**REAL)
        self.near(self.value('VWAP',p,ds=ds,at=at),prior.SEQ[24])
    def test_T_vwap_explicit_origin(self):
        origin='2026-01-06T09:00:00Z';p=dict(mode='origin',origin=origin,period=None,**REAL)
        self.near(self.value('VWAP',p),F(sum(a*b for a,b in zip(prior.SEQ[24:],VOLUMES[24:])),sum(VOLUMES[24:])))
    def test_U_vwap_zero_denominator(self):
        ds,at,_=datasets(zero=True);r=self.evaluate('VWAP',dict(mode='session',origin=None,period=None,**REAL),ds=ds,at=at)
        self.assertEqual(r.status,'unavailable');self.assertEqual(r.snapshot.unavailable[0].reason,'undefined_statistic');self.assertEqual(self.raw(ds,at).value,0)
    def test_V_real_vwap_vs_tick_proxy_identity(self):
        a=document('VWAP',dict(mode='rolling',origin=None,period=7,**REAL),self.ds.calendar)
        b=document('VWAP',dict(mode='rolling',origin=None,period=7,volume_policy='tick_proxy'),self.ds.calendar,manifest(name='ticks'))
        self.assertNotEqual(identities(a),identities(b));r=api.evaluate(b,self.ds,self.at,opt_in=True)
        self.near(r.value,F(sum(a*b for a,b in zip(prior.SEQ[-7:],TICKS[-7:])),sum(TICKS[-7:])));self.assertEqual(r.type.kind,'price');self.assertEqual(r.type.volume.nature,'tick_count')
    def test_W_rvol_historical_reference(self):
        for reference,values in [('including',VOLUMES[-9:]),('excluding',VOLUMES[-10:-1])]:
            p=dict(period=9,method='SMA',reference=reference,**REAL);self.near(self.value('RVOL',p),F(VOLUMES[-1]*9,sum(values)))
    def test_X_rvol_zero_denominator(self):
        ds,at,_=datasets(zero=True);self.assertEqual(self.evaluate('RVOL',dict(period=9,method='EMA',reference='excluding',**REAL),ds=ds,at=at).status,'unavailable')
    def test_Y_mfi_independent(self):self.near(self.value('MFI',dict(period=14,**REAL)),mfi_ref(prior.ROWS,VOLUMES,14))
    def test_Z_mfi_zero_flow_cases(self):
        for seq,expected in [([100+i for i in range(80)],100),([200-i for i in range(80)],0),([100]*80,None)]:
            ds,at,_=datasets(price_rows=volatility.rows_for(seq));r=self.evaluate('MFI',dict(period=14,**REAL),ds=ds,at=at)
            if expected is None:self.assertEqual(r.status,'unavailable')
            else:self.assertEqual(r.value,expected)
        ds,at,_=datasets(zero=True);self.assertEqual(self.evaluate('MFI',dict(period=7,**REAL),ds=ds,at=at).status,'unavailable')
    def test_AA_ad_nonmonotonic(self):self.near(self.value('ACCUMULATION_DISTRIBUTION',dict(origin=ORIGIN,**REAL)),sum(money_flow_ref()))
    def test_AB_ad_zero_range(self):
        rows=[dict(open=100,high=100,low=100,close=100)]*80;ds,at,_=datasets(price_rows=rows)
        r=self.evaluate('ACCUMULATION_DISTRIBUTION',dict(origin=ORIGIN,**REAL),ds=ds,at=at);self.assertEqual(r.status,'unavailable')
        self.assertEqual(self.raw(ds,at).status,'available')
    def test_AC_cmf_independent(self):self.near(self.value('CMF',dict(period=20,**REAL)),sum(money_flow_ref()[-20:])/sum(VOLUMES[-20:]))
    def test_AD_raw_force_index(self):self.near(self.value('FORCE_INDEX',dict(period=9,method='EMA',**REAL),'raw'),(prior.SEQ[-1]-prior.SEQ[-2])*VOLUMES[-1])
    def test_AE_smoothed_force_index(self):
        values=[(a-b)*v for a,b,v in zip(prior.SEQ[1:],prior.SEQ[:-1],VOLUMES[1:])]
        for method in kernels.METHODS:self.near(self.value('FORCE_INDEX',dict(period=9,method=method,**REAL)),prior.mean(values,9,method)[-1])
    def test_AF_chaikin_independent_periods(self):
        ad=cumulative(money_flow_ref())
        for fast,slow in [(3,10),(5,14),(9,20)]:self.near(self.value('CHAIKIN_OSCILLATOR',dict(origin=ORIGIN,fast=fast,slow=slow,**REAL)),prior.mean(ad,fast,'EMA')[-1]-prior.mean(ad,slow,'EMA')[-1])
    def test_AG_ad_cmf_chaikin_share(self):
        d=document('ACCUMULATION_DISTRIBUTION',dict(origin=ORIGIN,**REAL),self.ds.calendar);inputs=[inp('source','ohlc'),inp('volume')]
        d['nodes']['cmf']=indicator('CMF',dict(period=20,**REAL),inputs);d['nodes']['chaikin']=indicator('CHAIKIN_OSCILLATOR',dict(origin=ORIGIN,fast=3,slow=10,**REAL),inputs)
        d['expression']=h.op('and',h.op('gt',c.series('value'),quantity(-10000,'signed_volume_sum')),h.op('ge',c.series('cmf'),h.c(-1)),h.op('gt',c.series('chaikin'),quantity(-10000,'signed_volume_sum')))
        r=api.evaluate(d,self.ds,self.at,opt_in=True)
        for name in ('SF_MONEY_FLOW','CUMSUM'):self.assertEqual(sum(n==name for _,n,_ in r.snapshot.kernel_passes),1)
        self.assertGreaterEqual(r.snapshot.reused_nodes,3)
    def test_AH_derived_dimensions_and_signed_values(self):
        cases=[('OBV',dict(origin=OBV_ORIGIN,**REAL),'signed_volume_sum'),('FORCE_INDEX',dict(period=1,method='EMA',**REAL),'distance_volume'),('ACCUMULATION_DISTRIBUTION',dict(origin=ORIGIN,**REAL),'signed_volume_sum'),('VWAP',dict(mode='origin',origin=ORIGIN,period=None,**REAL),'price'),('CMF',dict(period=9,**REAL),'scalar')]
        for name,p,kind in cases:
            r=self.evaluate(name,p);self.assertEqual(r.type.kind,kind);self.assertEqual(r.type.volume.unit,'shares')
        self.assertLess(self.value('FORCE_INDEX',dict(period=1,method='EMA',**REAL)),0)
    def test_AI_incompatible_volume_natures_rejected(self):
        d=raw_document(self.ds.calendar);d['nodes']['ticks']=volume_source(manifest(name='ticks'))
        for op in ('add','gt','div'):
            d['expression']=h.op(op,c.series('volume','value'),c.series('ticks','value'))
            with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d['nodes']['ticks']=volume_source(dict(manifest(),unit='lots',id='other'))
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
    def test_AJ_composed_history_insufficient(self):
        d=document('OBV',dict(origin=OBV_ORIGIN,**REAL),self.ds.calendar);d['nodes']['ema']=indicator('EMA',dict(period=100),[inp('value','main')]);d['expression']=c.series('ema')
        self.assertEqual(compile_graph(d).nodes['ema'].buffers['main'].minimum,101);self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).status,'unavailable')
    def test_AK_obv_session_continuity(self):
        ds,at,_=datasets(25);self.near(self.value('OBV',dict(origin=OBV_ORIGIN,**REAL),ds=ds,at=at),obv_ref(prior.SEQ[:25],VOLUMES[:25])[-1])
    def test_AL_overnight_session_vwap(self):
        prices=h.fixtures()[1]['overnight'];m=manifest();m.update(coverage_from=prices.first.isoformat(),coverage_until=prices.until.isoformat(),dataset_id='synthetic-overnight',revision='r1')
        package=dict(version=DATASET_VERSION,classification='synthetic_only',sources=[dict(metadata=m,rows=[dict(time=b.opened.isoformat(),state='observed',value='1') for b in prices._bars])]);ds=VolumeDataset(prices,package)
        self.near(self.value('VWAP',dict(mode='session',origin=None,period=None,**REAL),ds=ds,at='2026-01-06T00:05:00Z',meta=m),164)
        self.near(self.value('VWAP',dict(mode='session',origin=None,period=None,**REAL),ds=ds,at=prices.until.isoformat(),meta=m),F(104+339,2))
    def test_AM_real_gap_suspends_recursive_chains(self):
        ds,at,_=datasets(fault=(155,'missing'))
        for name,p in [('OBV',dict(origin=OBV_ORIGIN,**REAL)),('VWAP',dict(mode='origin',origin=ORIGIN,period=None,**REAL)),('CHAIKIN_OSCILLATOR',dict(origin=ORIGIN,fast=3,slow=10,**REAL))]:
            r=self.evaluate(name,p,ds=ds,at=at);self.assertEqual(r.status,'unavailable');self.assertIn('volume_missing',[m.reason for m in r.snapshot.unavailable])
    def test_AN_future_invariance(self):
        ds,at,_=datasets(50)
        for name,p in [('OBV',dict(origin=OBV_ORIGIN,**REAL)),('VWAP',dict(mode='session',origin=None,period=None,**REAL)),('MFI',dict(period=7,**REAL))]:
            d=document(name,p,ds.calendar);self.assertEqual(api.evaluate(d,ds,at,opt_in=True),api.evaluate(d,self.ds,at,opt_in=True))
    def test_AO_deterministic_identity_and_assignments(self):
        d=document('RVOL',dict(period={'parameter':'n'},method='EMA',reference='excluding',**REAL),self.ds.calendar);d['parameters']['n']=h.integer(9,[7,9,20]);other=deepcopy(d);other['nodes']=dict(reversed(list(other['nodes'].items())))
        self.assertEqual(identities(d),identities(other));other['parameters']['n']['value']=20
        self.assertEqual(identities(d)['structure'],identities(other)['structure']);self.assertNotEqual(identities(d)['assignment'],identities(other)['assignment'])
    def test_AP_rvol_obv_mean_dependencies_share(self):
        d=document('RVOL',dict(period=20,method='SMA',reference='including',**REAL),self.ds.calendar);d['nodes']['mean']=indicator('SMA',dict(period=20),[inp('volume')]);d['expression']=h.op('and',h.op('ge',c.series('value'),h.c(0)),h.op('ge',c.series('mean'),quantity(0,'volume')))
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.assertEqual(sum(n=='SMA' for _,n,_ in r.snapshot.kernel_passes),1);self.assertGreaterEqual(r.snapshot.reused_nodes,1)
    def test_AQ_complexity_work_memory_limits(self):
        d=document('CMF',dict(period=9,**REAL),self.ds.calendar)
        for j in range(8):d['nodes'][f'c{j}']=indicator('CMF',dict(period=j+1,**REAL),[inp('source','ohlc'),inp('volume')])
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        d=document('MFI',dict(period=9,**REAL),self.ds.calendar)
        with self.assertRaises(api.EvaluationLimitError):api.evaluate(d,self.ds,self.at,opt_in=True,max_work=100)
        with patch('strategy_factory.expressions_v9.MAX_VECTOR_CELLS',20):
            with self.assertRaises(api.EvaluationLimitError):api.evaluate(d,self.ds,self.at,opt_in=True)
    def test_AR_large_small_volume_stability(self):
        for scale in ('1e20','1e-20'):
            ds,at,_=datasets(scale=scale)
            self.near(self.value('VWAP',dict(mode='rolling',origin=None,period=7,**REAL),ds=ds,at=at),F(sum(a*b for a,b in zip(prior.SEQ[-7:],VOLUMES[-7:])),sum(VOLUMES[-7:])))
            with localcontext() as ctx:ctx.prec=120;ref=Decimal(obv_ref()[-1].numerator)/Decimal(obv_ref()[-1].denominator)*Decimal(scale)
            self.near(self.value('OBV',dict(origin=OBV_ORIGIN,**REAL),ds=ds,at=at),ref,tol='1e-35')
        with localcontext() as ctx:
            ctx.prec=8;ctx.rounding=ROUND_UP;r=self.evaluate('CMF',dict(period=9,**REAL))
        self.assertEqual(r.value,self.value('CMF',dict(period=9,**REAL)))
    def test_AS_immutable_contracts_and_historical_files(self):
        anchors=json.loads((ROOT/'docs/SF_O11_STORAGE_VALIDATION.json').read_text(encoding='utf8'))['historical_hashes'];self.assertEqual(len(anchors),201)
        for name,digest in anchors.items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        for letter in ('B','C','D'):
            report=json.loads((ROOT/'docs'/f'SF_O12_5{letter}_VALIDATION.json').read_text(encoding='utf8'))
            for name,digest in report['source_sha256_lf'].items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest,name)
    def test_fixture_hash_opt_in_and_metadata_validation(self):
        prices,_=prior.dataset();ds=VolumeDataset.from_fixture(prices,FIXTURE,FIXTURE_SHA);self.assertEqual(ds.volume_audit['classification'],'synthetic_only')
        with self.assertRaises(ValueError):VolumeDataset.from_fixture(prices,FIXTURE,'0'*64)
        d=raw_document(self.ds.calendar)
        with self.assertRaises(ValueError):api.evaluate(d,self.ds,self.at)
        with self.assertRaises(TypeError):api.evaluate(d,prices,self.at,opt_in=True)
        for updates in [dict(unit='contracts'),dict(instrument='VALE3'),dict(aggregation='last'),dict(availability='guess'),dict(nature={})]:
            package=fixture();package['sources'][1]['metadata'].update(updates)
            with self.assertRaises(ValueError):VolumeDataset(prices,package)
    def test_unsupported_source_is_distinct_from_zero(self):
        p=fixture();m=p['sources'][0]['metadata'];m.update(nature='financial_value',unit='currency_units',support='unsupported');p['sources'][0]['rows']=[];prices,_=prior.dataset();ds=VolumeDataset(prices,p)
        r=self.raw(ds=ds,meta=m);self.assertEqual(r.status,'unavailable');self.assertEqual(r.snapshot.unavailable[0].reason,'volume_not_supported')
    def test_duplicates_invalid_counts_and_nonfinite_rejected(self):
        prices,_=prior.dataset()
        for value in ('-1','NaN','Infinity',True):
            package=fixture();package['sources'][0]['rows'][0]['value']=value
            with self.assertRaises(ValueError):VolumeDataset(prices,package)
        package=fixture();package['sources'][1]['rows'][0]['value']='0.5'
        with self.assertRaises(ValueError):VolumeDataset(prices,package)
        package=fixture();package['sources'][0]['rows'].insert(1,package['sources'][0]['rows'][0])
        with self.assertRaises(ValueError):VolumeDataset(prices,package)
    def test_obv_sma20_ema9_and_mean_comparison(self):
        d=document('OBV',dict(origin=OBV_ORIGIN,**REAL),self.ds.calendar)
        for name,p in [('sma',20),('ema',9)]:d['nodes'][name]=indicator(name.upper(),dict(period=p),[inp('value','main')])
        d['expression']=h.op('and',h.op('gt',c.series('value'),c.series('sma')),h.op('gt',c.series('ema'),c.series('sma')))
        values=obv_ref();self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).value,values[-1]>prior.mean(values,20)[-1] and prior.mean(values,9,'EMA')[-1]>prior.mean(values,20)[-1])
    def test_force_raw_buffer_before_smoothing_ready(self):
        ds,at,_=datasets(2);p=dict(period=50,method='EMA',**REAL)
        self.assertEqual(self.evaluate('FORCE_INDEX',p,ds=ds,at=at).status,'unavailable');self.near(self.value('FORCE_INDEX',p,'raw',ds,at),(prior.SEQ[1]-prior.SEQ[0])*VOLUMES[1])
    def test_vwap_rolling_and_price_source(self):
        p=dict(mode='rolling',origin=None,period=9,**REAL);values=[F(r['high']+r['low']+r['close'],3) for r in prior.ROWS]
        self.near(self.value('VWAP',p,price_expression=h.ref('typical')),sum(a*b for a,b in zip(values[-9:],VOLUMES[-9:]))/sum(VOLUMES[-9:]))
    def test_session_requires_full_prefix_and_origin_alignment(self):
        prices,at=prior.dataset();from strategy_factory.research.causal_dataset import CausalDataset
        snapshot=h.snapshot_of(prices.source);snapshot['history']=snapshot['history'][5:];raw=CausalDataset(snapshot,timezone_label='UTC',availability='synthetic_nominal_close');partial=prior.CalendarDataset(raw,prices.calendar,coverage_from='2026-01-05T09:05:00Z',coverage_until=prices.until.isoformat())
        package=fixture();allowed={b.opened.isoformat() for b in partial._bars}
        for stream in package['sources']:stream['rows']=[r for r in stream['rows'] if r['time'] in allowed]
        ds=VolumeDataset(partial,package);self.assertEqual(self.evaluate('VWAP',dict(mode='session',origin=None,period=None,**REAL),ds=ds,at='2026-01-05T09:10:00Z').status,'unavailable')
        self.assertEqual(self.evaluate('VWAP',dict(mode='session',origin=None,period=None,**REAL),ds=ds,at='2026-01-06T09:05:00Z').status,'available')
        with self.assertRaises(api.InvalidDocument):self.evaluate('OBV',dict(origin='2026-01-05T09:03:00Z',**REAL))
    def test_parameter_full_domains_and_closed_methods(self):
        for p in [dict(period=0,method='EMA',reference='including',**REAL),dict(period=True,method='EMA',reference='including',**REAL),dict(period=9,method='callback',reference='including',**REAL),dict(period=9,method='EMA',reference='same_clock',**REAL)]:
            with self.assertRaises(api.InvalidDocument):compile_graph(document('RVOL',p,self.ds.calendar))
        d=document('CHAIKIN_OSCILLATOR',dict(origin=ORIGIN,fast={'parameter':'f'},slow=10,**REAL),self.ds.calendar);d['parameters']['f']=h.integer(3,[3,10])
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        for p in [dict(mode='session',origin=ORIGIN,period=None,**REAL),dict(mode='rolling',origin=None,period=None,**REAL)]:
            with self.assertRaises(api.InvalidDocument):compile_graph(document('VWAP',p,self.ds.calendar))
    def test_missing_normalization_preserves_volume_proof(self):
        ds,at,_=datasets(zero=True);d=document('RVOL',dict(period=9,method='SMA',reference='including',**REAL),ds.calendar)
        d['expression']=h.op('and',h.op('eq',c.series('volume','value'),quantity(0,'volume')),h.op('ge',c.series('value'),h.c(0)))
        r=api.evaluate(d,ds,at,opt_in=True);self.assertEqual(r.status,'unavailable');identity=compile_graph(d).nodes['volume'].buffers['value'].identity
        self.assertTrue(any(p.identity==identity and Decimal(p.value)==0 for p in r.snapshot.buffers))
    def test_public_registry_isolated_and_private_nodes_rejected(self):
        reg=kernels.registry();self.assertEqual(sum(r['public'] for r in reg.values()),49);reg['OBV']['parameters'].clear();self.assertEqual(len(kernels.registry()['OBV']['parameters']),2)
        d=raw_document(self.ds.calendar);d['nodes']['x']=dict(kind='buffer_alias',instrument='PETR4',timeframe='M5',outputs=dict(main=inp('volume')));d['expression']=c.series('x')
        with self.assertRaises(api.InvalidDocument):compile_graph(d)
        for name in kernels.PRIVATE:
            d=document('OBV',dict(origin=OBV_ORIGIN,**REAL),self.ds.calendar);d['nodes']['value'].update(indicator=name,formula=kernels.FORMULAS[name],parameters={})
            with self.assertRaises(api.InvalidDocument):compile_graph(d)
    def test_evaluation_proofs_bind_volume_history(self):
        d=raw_document(self.ds.calendar);a=api.evaluate(d,self.ds,self.at,opt_in=True);package=fixture();package['sources'][0]['rows'][2]['value']='1';prices,_=prior.dataset();ds=VolumeDataset(prices,package);b=api.evaluate(d,ds,self.at,opt_in=True)
        self.assertEqual(a.value,b.value);self.assertNotEqual(a.snapshot.buffers[-1].causal_sha256,b.snapshot.buffers[-1].causal_sha256)
    def test_zero_volume_and_force_no_previous_close(self):
        ds,at,_=datasets(zero=True);self.assertEqual(self.value('FORCE_INDEX',dict(period=1,method='WMA',**REAL),ds=ds,at=at),0)
        ds,at,_=datasets(1);self.assertEqual(self.evaluate('FORCE_INDEX',dict(period=1,method='EMA',**REAL),'raw',ds,at).status,'unavailable')
    def test_volume_statistical_zero_and_cross_timeframe_comparison(self):
        ds,at,_=datasets(zero=True);d=raw_document(ds.calendar);d['nodes']['z']=indicator('ZSCORE',dict(period=9,ddof=0),[inp('volume')]);d['expression']=c.series('z');self.assertEqual(api.evaluate(d,ds,at,opt_in=True).status,'unavailable')
        d=raw_document(self.ds.calendar);d['nodes']['other']=volume_source(manifest(),'M15');d['expression']=h.op('ge',c.series('other','value'),c.series('volume','value'))
        self.assertEqual(api.evaluate(d,self.ds,self.at,opt_in=True).type.kind,'boolean')

    def test_planned_break_preserves_session_vwap(self):
        from strategy_factory.research.trading_calendar import TradingCalendar
        from strategy_factory.research.causal_dataset import CausalDataset
        from datetime import datetime,timedelta,timezone
        cal=TradingCalendar(h.calendar_doc('volume_pause','2026-01-05','2026-01-06',[dict(id='main',segments=[h.segment('09:00','09:10'),h.segment('09:20','09:30')])]))
        rows=[]
        for j in range(20):
            opened=datetime(2026,1,5,9,tzinfo=timezone.utc)+timedelta(minutes=j+(10 if j>=10 else 0));v=100+j
            rows.append(dict(time=opened.isoformat(),open=v,high=v+1,low=v-1,close=v,tick_volume=1,volume=1,spread=0))
        source=CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=rows),timezone_label='UTC',availability='synthetic_nominal_close')
        prices=prior.CalendarDataset(source,cal,coverage_from='2026-01-05T09:00:00Z',coverage_until='2026-01-05T09:30:00Z')
        m=manifest();m.update(coverage_from=prices.first.isoformat(),coverage_until=prices.until.isoformat(),dataset_id='synthetic-pause')
        package=dict(version=DATASET_VERSION,classification='synthetic_only',sources=[dict(metadata=m,rows=[dict(time=b.opened.isoformat(),state='observed',value=1) for b in prices._bars])]);ds=VolumeDataset(prices,package)
        self.near(self.value('VWAP',dict(mode='session',origin=None,period=None,**REAL),ds=ds,at=prices.until.isoformat(),meta=m),F(104+109+114+119,4))
    def test_versioned_volume_literals_and_signed_scaling(self):
        d=raw_document(self.ds.calendar);d['expression']=h.op('div',c.series('volume','value'),h.c(-1))
        r=api.evaluate(d,self.ds,self.at,opt_in=True);self.assertEqual((r.type.kind,r.value),('signed_volume',-VOLUMES[-1]))
        d['expression']=h.op('ge',c.series('volume','value'),dict(kind='parameter',name='zero'))
        d['parameters']['zero']=dict(type='volume',instrument='PETR4',volume=manifest(),mode='fixed',domain=[],value='0')
        self.assertTrue(api.evaluate(d,self.ds,self.at,opt_in=True).value)
        for key,value in [('version','sf-expression-8'),('registry','sf-indicators-5'),('types','sf-types-2')]:
            with self.assertRaises(api.InvalidDocument):compile_graph(dict(d,**{key:value}))
    def test_orphan_volume_rows_and_provider_relabel_rejected(self):
        prices,_=prior.dataset();package=fixture();package['sources'][0]['rows'][0]['time']='2026-01-05T08:59:00Z'
        with self.assertRaises(ValueError):VolumeDataset(prices,package)
        m=manifest();m['provider']='unmatched-provider';r=self.raw(meta=m);self.assertEqual(r.status,'unavailable');self.assertEqual(r.snapshot.unavailable[0].reason,'volume_source_mismatch')

    def test_reproducible_json_examples(self):
        fixture=json.loads((ROOT/'config/generator/volume_v9_examples.json').read_text(encoding='utf8'))
        self.assertEqual(fixture['volume_fixture_sha256'],FIXTURE_SHA)
        for example in fixture['examples']:
            r=api.evaluate(example['document'],self.ds,fixture['decision'],opt_in=True);self.assertEqual(r.status,'available');self.near(r.value,F(*example['fraction']))


if __name__=='__main__':unittest.main()
