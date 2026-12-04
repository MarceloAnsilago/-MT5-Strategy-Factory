"""F.2 A--AR: independent rational oracles, strict boundaries and canonical integration."""
from copy import deepcopy
from decimal import Decimal,localcontext,ROUND_UP
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,subprocess,unittest
from unittest.mock import patch
from recurrent_fixtures import *
from strategy_factory import indicator_library as frozen,expressions_v4 as errors
from strategy_factory.library_plan_v2 import describe
from strategy_factory.composition_graph import MAX_GRAPH_NODES,MAX_INDICATORS,MAX_VECTOR_CELLS
from test_indicator_library import history_integrity

ROOT=Path(__file__).resolve().parents[1]
UPROWS=[dict(open=i,high=i+1,low=i-1,close=i) for i in range(10,40)]
DOWNROWS=list(reversed(UPROWS))


class RecurrentAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.ds,cls.at=dataset()
    def run_indicator(self,name,p,buffer='main',ds=None,at=None):
        ds=ds or self.ds;return lib.evaluate(lib.request(document(name,p,ds.calendar,buffer)),ds,at or self.at,opt_in=True)
    def raw(self,name,rows,p=None,buffers=None):return kernels.calculate(name,rows,p or {},buffers or list(kernels.BUFFERS[name]))[0]
    def near(self,a,b,tol='1e-26'):
        with localcontext() as ctx:
            ctx.prec=120;b=Decimal(b.numerator)/Decimal(b.denominator) if isinstance(b,F) else Decimal(str(b))
            self.assertLessEqual(abs(a-b),max(Decimal(tol),abs(b)*Decimal(tol)))
    def sar(self,rows=UPROWS,p=SAR):return self.raw('PARABOLIC_SAR',rows,p)
    def test_A_sar_deterministic_initialization(self):
        a=self.sar();self.assertEqual((a['main'][0],a['main'][1],a['ep'][1],a['af'][1],a['up'][1]),(None,9,12,Decimal('.02'),True));self.assertEqual(a,self.sar())
    def test_B_sar_uptrend(self):
        a=self.sar();ref=sar_reference(UPROWS)
        for i in range(1,len(UPROWS)):
            self.near(a['main'][i],ref[i]['main']);self.assertTrue(a['up'][i])
    def test_C_sar_downtrend(self):
        a=self.sar(DOWNROWS);ref=sar_reference(DOWNROWS)
        for i in range(1,len(DOWNROWS)):self.near(a['main'][i],ref[i]['main']);self.assertFalse(a['up'][i])
    def test_D_sar_ep_update(self):
        a=self.sar();self.assertEqual(a['ep'][2],13);self.assertEqual(a['ep'][-1],40)
    def test_E_sar_af_increment_and_cap(self):
        a=self.sar();self.assertEqual(a['af'][2],Decimal('.04'));self.assertEqual(a['af'][-1],Decimal('.2'));self.assertTrue(all(x is None or x<=Decimal('.2') for x in a['af']))
    def test_F_sar_prior_extrema_clamp(self):
        a=self.sar();self.assertEqual(a['main'][2],9);self.assertEqual(a['main'][3],Decimal('9.16'))
        b=self.sar(DOWNROWS);self.assertEqual(b['main'][2],40)
    def test_G_sar_up_to_down(self):
        rows=UPROWS[:3]+[dict(open=9,high=12,low=8,close=9)];a=self.sar(rows)
        self.assertFalse(a['up'][-1]);self.assertEqual((a['main'][-1],a['ep'][-1],a['af'][-1]),(13,8,Decimal('.02')))
    def test_H_sar_down_to_up(self):
        rows=[dict(open=10,high=11,low=9,close=10),dict(open=9,high=10,low=8,close=9),dict(open=12,high=13,low=10,close=12)];a=self.sar(rows)
        self.assertTrue(a['up'][-1]);self.assertEqual((a['main'][-1],a['ep'][-1]),(8,13))
    def test_I_sar_equality(self):
        rows=UPROWS[:2]+[dict(open=10,high=12,low=9,close=10)];a=self.sar(rows)
        self.assertTrue(a['up'][-1]);self.assertEqual(a['af'][-1],Decimal('.02'))
        rows=[dict(open=10,high=12,low=9,close=10)]*3;a=self.sar(rows);self.assertTrue(a['up'][1]);self.assertTrue(a['up'][2])
    def test_J_sar_invalid_factors_domains(self):
        for key,val in [('initial','0'),('step','-1'),('maximum','Infinity'),('maximum','0.01'),('step',True)]:
            p=dict(SAR);p[key]=val
            with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(document('PARABOLIC_SAR',p,self.ds.calendar)))
        doc=document('PARABOLIC_SAR',dict(SAR,initial={'parameter':'factor'}),self.ds.calendar)
        doc['parameters']['factor']=dict(type='scalar',instrument=None,mode='variable',value='0.02',domain=['0.02','0.3'])
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc))
    def test_K_super_basic_independent(self):
        doc=document('SUPERTREND',SUPER,self.ds.calendar,'basic_upper');e=lib.request(doc)
        with patch.object(kernels,'calculate',wraps=kernels.calculate) as observed:r=lib.evaluate(e,self.ds,self.at,opt_in=True)
        self.assertEqual(r.status,'available');self.assertFalse(any(call.args[0]=='SF_SUPERTREND_STATE' for call in observed.call_args_list))
        self.near(r.value,super_reference(ROWS)[-1]['basic_upper'],'1e-12')
    def test_L_super_seed(self):
        ds,at=dataset(count=14)
        for b in ('upper','lower','main','up'):
            r=self.run_indicator('SUPERTREND',SUPER,b,ds,at);self.assertEqual(r.status,'available')
            self.near(r.value,super_reference(ROWS[:14])[-1][b]) if b!='up' else self.assertFalse(r.value)
        ds,at=dataset(count=13);self.assertEqual(self.run_indicator('SUPERTREND',SUPER,ds=ds,at=at).status,'unavailable')
    def state_rows(self,closes,bands):return [[dict(open=c,high=c+1,low=c-1,close=c),*band] for c,band in zip(closes,bands)]
    def test_M_super_persistence(self):
        values=self.state_rows([10,11,10],[(12,8)]*3);a=self.raw('SF_SUPERTREND_STATE',values)
        self.assertEqual(a['up'],[False]*3);self.assertEqual(a['main'],[12]*3)
    def test_N_super_reversal_up(self):
        a=self.raw('SF_SUPERTREND_STATE',self.state_rows([10,13],[(12,8)]*2));self.assertEqual(a['up'],[False,True]);self.assertEqual(a['main'][-1],8)
    def test_O_super_reversal_down(self):
        a=self.raw('SF_SUPERTREND_STATE',self.state_rows([10,13,7],[(12,8)]*3));self.assertEqual(a['up'],[False,True,False]);self.assertEqual(a['main'][-1],12)
    def test_P_super_equality(self):
        a=self.raw('SF_SUPERTREND_STATE',self.state_rows([10,12,13,8],[(12,8)]*4));self.assertEqual(a['up'],[False,False,True,True])
        b=self.raw('SF_SUPERTREND_STATE',self.state_rows([10,10],[(10,10)]*2));self.assertEqual(b['up'],[False,False])
    def test_Q_super_periods_multipliers(self):
        for p in [dict(period=2,multiplier='0'),dict(period=7,multiplier='1.5'),dict(period=20,multiplier='2')]:
            r=self.run_indicator('SUPERTREND',p);self.assertEqual(r.status,'available');self.near(r.value,super_reference(ROWS,p)[-1]['main'],'1e-12')
        for p in [dict(period=1,multiplier='2'),dict(period=14,multiplier='-1')]:
            with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(document('SUPERTREND',p,self.ds.calendar)))
    def test_R_atr_shared(self):
        doc=document('SUPERTREND',SUPER,self.ds.calendar);doc['nodes']['atr']=indicator('ATR',dict(period=14),[inp('source','ohlc')]);doc['expression']=h.op('and',h.op('gt',c.series('value'),h.c(0,'price','PETR4')),h.op('ge',c.series('atr'),h.c(0,'distance','PETR4')))
        r=lib.evaluate(lib.request(doc),self.ds,self.at,opt_in=True);self.assertEqual(sum(n=='ATR' for _,n,_ in r.snapshot.kernel_passes),1)
    def test_S_hilo_reference_variant(self):
        refs=json.loads((ROOT/'docs/SF_O12_5F_2_REFERENCES.json').read_text(encoding='utf8'))['references'];ref=next(x for x in refs if x['name']=='hilo');self.assertIn('sierrachart.com',ref['url']);self.assertEqual(len(ref['sha256']),64)
        self.assertIn('sierra-prior-sma',kernels.FORMULAS['HILO_ACTIVATOR'])
    def test_T_hilo_initialization(self):
        for up in (False,True):
            a=self.raw('SF_HILO_STATE',[[10,12,8]],dict(initial_up=up));self.assertEqual(a['up'],[up]);self.assertEqual(a['main'],[8 if up else 12])
    def test_U_hilo_reversals(self):
        a=self.raw('SF_HILO_STATE',[[10,12,8],[13,12,8],[7,12,8]],dict(initial_up=False));self.assertEqual(a['up'],[False,True,False]);self.assertEqual(a['main'],[12,8,12])
    def test_V_hilo_persistence_equality(self):
        a=self.raw('SF_HILO_STATE',[[13,12,8],[12,12,9],[10,15,10]],dict(initial_up=False));self.assertEqual(a['up'],[True]*3);self.assertEqual(a['main'],[8]*3)
    def test_W_hilo_methods_periods_lag(self):
        for p in [HILO,dict(HILO,period=9,initial_up=True)]:
            r=self.run_indicator('HILO_ACTIVATOR',p);self.near(r.value,hilo_reference(ROWS,p)[-1]['main'])
        for key,val in [('method','EMA'),('lag',0),('lag',2),('initial_up',1)]:
            with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(document('HILO_ACTIVATOR',dict(HILO,**{key:val}),self.ds.calendar)))
    def test_X_hilo_means_shared(self):
        doc=document('HILO_ACTIVATOR',HILO,self.ds.calendar);doc['nodes']['high_sma']=indicator('SMA',dict(period=3),[inp('high')]);doc['expression']=h.op('eq',c.series('value','high_mean'),c.series('high_sma'))
        r=lib.evaluate(lib.request(doc),self.ds,self.at,opt_in=True);self.assertTrue(r.value);self.assertEqual(sum(n=='SMA' for _,n,_ in r.snapshot.kernel_passes),1)
    def test_Y_ichimoku_tenkan_kijun(self):
        for b in ('tenkan','kijun'):self.near(self.run_indicator('ICHIMOKU_RAW',ICHI,b).value,ichimoku_reference(ROWS)[-1][b])
    def test_Z_ichimoku_raw_spans(self):
        for b in ('span_a','span_b','chikou_close'):self.near(self.run_indicator('ICHIMOKU_RAW',ICHI,b).value,ichimoku_reference(ROWS)[-1][b])
    def test_AA_independent_history(self):
        for b,p in [('tenkan',9),('kijun',26),('span_a',26),('span_b',52),('chikou_close',1)]:
            doc=document('ICHIMOKU_RAW',ICHI,self.ds.calendar,b);meta=lib.compile_graph(lib.request(doc)).nodes['value'].buffers[b];self.assertEqual(meta.minimum,p)
            ds,at=dataset(count=p);self.assertEqual(self.run_indicator('ICHIMOKU_RAW',ICHI,b,ds,at).status,'available')
        ds,at=dataset(count=3);self.assertEqual(self.run_indicator('HILO_ACTIVATOR',HILO,'high_mean',ds,at).status,'available');self.assertEqual(self.run_indicator('HILO_ACTIVATOR',HILO,ds=ds,at=at).status,'unavailable')
    def test_AB_no_visual_displacement(self):
        doc=document('ICHIMOKU_RAW',ICHI,self.ds.calendar,'span_a');doc['nodes']['value']['parameters']['displacement']=26
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc))
        doc=document('ICHIMOKU_RAW',ICHI,self.ds.calendar,'chikou_close');doc['expression']['shift']=-26
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc))
    def test_AC_means_composition(self):
        for name,p,method in [('PARABOLIC_SAR',SAR,'EMA'),('SUPERTREND',SUPER,'SMA')]:
            doc=document(name,p,self.ds.calendar);doc['nodes']['mean']=indicator(method,dict(period=9),[inp('value','main')]);doc['expression']=c.series('mean');r=lib.evaluate(lib.request(doc),self.ds,self.at,opt_in=True);self.assertEqual(r.status,'available');self.assertEqual(r.type.kind,'price')
    def test_AD_extrema_composition(self):
        for name,p,kind,oracle in [('PARABOLIC_SAR',SAR,'highest',sar_reference),('SUPERTREND',SUPER,'lowest',super_reference)]:
            doc=document(name,p,self.ds.calendar);doc['expression']=h.query(kind,c.series('value'),5);r=lib.evaluate(lib.request(doc),self.ds,self.at,opt_in=True)
            values=[x['main'] for x in oracle(ROWS)[-5:]];self.near(r.value,(max if kind=='highest' else min)(values),'1e-12')
    def test_AE_dimensional_distances(self):
        for name,p in [('PARABOLIC_SAR',SAR),('SUPERTREND',SUPER)]:
            doc=document(name,p,self.ds.calendar);doc['expression']=h.op('abs',h.op('sub',h.ref('low'),c.series('value')));r=lib.evaluate(lib.request(doc),self.ds,self.at,opt_in=True);self.assertEqual(r.type.kind,'distance');self.assertGreaterEqual(r.value,0)
    def test_AF_buffer_planning(self):
        for b,expected in [('basic_upper',False),('main',True),('up',True)]:
            graph=lib.compile_graph(lib.request(document('SUPERTREND',SUPER,self.ds.calendar,b)));self.assertEqual(any(n.specification.get('indicator')=='SF_SUPERTREND_STATE' for n in graph.nodes.values()),expected)
        graph=lib.compile_graph(lib.request(document('PARABOLIC_SAR',SAR,self.ds.calendar,'af')));self.assertTrue(any(n.specification.get('indicator')=='PARABOLIC_SAR' for n in graph.nodes.values()))
    def test_AG_dependency_reuse(self):
        doc=document('SUPERTREND',SUPER,self.ds.calendar)
        price=lambda series:h.ref(series)
        median=h.op('add',price('low'),h.op('div',h.op('sub',price('high'),price('low')),h.c(2)))
        doc['nodes']['median']=c.numeric(median);doc['expression']=h.op('gt',c.series('value'),c.series('median','value'))
        graph=lib.compile_graph(lib.request(doc));r=lib.evaluate(lib.request(doc),self.ds,self.at,opt_in=True);self.assertLess(len(r.snapshot.node_evaluations),len(graph.nodes))
    def test_AH_deterministic_identities(self):
        e=lib.request(document('PARABOLIC_SAR',SAR,self.ds.calendar));other=deepcopy(e);other['document']['nodes']=dict(reversed(list(other['document']['nodes'].items())));self.assertEqual(lib.identities(e),lib.identities(other))
        other['document']['nodes']['value']['parameters']['step']='0.03';self.assertNotEqual(lib.identities(e),lib.identities(other))
    def test_AI_insufficient_history(self):
        ds,at=dataset(count=1);self.assertEqual(self.run_indicator('PARABOLIC_SAR',SAR,ds=ds,at=at).status,'unavailable')
        ds,at=dataset(count=13);self.assertEqual(self.run_indicator('SUPERTREND',SUPER,ds=ds,at=at).status,'unavailable')
    def test_AJ_session_continuity(self):
        ds,at=dataset(count=25);r=self.run_indicator('PARABOLIC_SAR',SAR,ds=ds,at=at);self.near(r.value,sar_reference(ROWS[:25])[-1]['main'])
        self.assertEqual(self.run_indicator('SUPERTREND',SUPER,ds=ds,at=at).status,'available')
    def test_AK_real_gap_suspends(self):
        ds,at=dataset(drop=(20,2))
        for name,p,b in [('PARABOLIC_SAR',SAR,'main'),('SUPERTREND',SUPER,'main'),('HILO_ACTIVATOR',HILO,'main'),('ICHIMOKU_RAW',ICHI,'tenkan')]:
            r=self.run_indicator(name,p,b,ds,at);self.assertEqual(r.status,'unavailable');self.assertIn('expected_candle_missing',[x.reason for x in r.snapshot.unavailable])
    def test_AL_future_invariance(self):
        prefix,at=dataset(count=60);altered=deepcopy(ROWS)
        for i in range(60,len(altered)):altered[i]={k:x+10000 for k,x in altered[i].items()}
        future,_=dataset(altered)
        for name,p,b in [('PARABOLIC_SAR',SAR,'main'),('SUPERTREND',SUPER,'up'),('HILO_ACTIVATOR',HILO,'main'),('ICHIMOKU_RAW',ICHI,'span_a')]:
            self.assertEqual(self.run_indicator(name,p,b,prefix,at),self.run_indicator(name,p,b,future,at))
    def test_AM_numeric_stability(self):
        rows=[{k:Decimal('1e20')+Decimal(x)/100 for k,x in row.items()} for row in UPROWS]
        a=self.sar(rows);ref=sar_reference(rows)
        for i in range(1,len(rows)):self.near(a['main'][i],ref[i]['main'],'1e-30')
        expected=self.run_indicator('PARABOLIC_SAR',SAR).value
        with localcontext() as ctx:
            ctx.prec=8;ctx.rounding=ROUND_UP;self.assertEqual(self.run_indicator('PARABOLIC_SAR',SAR).value,expected)
    def test_AN_limits_unchanged(self):
        self.assertEqual((MAX_GRAPH_NODES,MAX_INDICATORS,MAX_VECTOR_CELLS),(32,16,100000))
        with self.assertRaises(errors.EvaluationLimitError):lib.evaluate(lib.request(document('PARABOLIC_SAR',SAR,self.ds.calendar)),self.ds,self.at,opt_in=True,max_work=10)
        doc=document('PARABOLIC_SAR',SAR,self.ds.calendar);doc['nodes'].update({f'copy{i}':deepcopy(doc['nodes']['source']) for i in range(32)})
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc))
    def test_AO_inventory_consistency(self):
        inv=lib.registry();self.assertEqual(inv['counts'],dict(public=53,private=30));self.assertEqual({r['name'] for r in inv['components']},set(kernels.FORMULAS))
        for row in inv['components']:self.assertEqual(row['executable_descriptor'],kernels.registry()[row['name']])
        exported=json.loads((ROOT/'docs/SF_O12_5F_2_INVENTORY.json').read_text(encoding='utf8'));self.assertEqual(exported,json.loads(json.dumps(inv)))
    def test_AP_frozen_contracts(self):
        old=json.loads((ROOT/'docs/SF_O12_5F_1_VALIDATION.json').read_text(encoding='utf8'))
        for name,digest in old['source_sha256_lf'].items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest,name)
        self.assertEqual(frozen.registry()['counts'],dict(public=49,private=26))
        with self.assertRaises(ValueError):frozen.alternatives(lib.request(document('PARABOLIC_SAR',SAR,self.ds.calendar)))
    def test_AQ_201_historical_files(self):self.assertEqual(history_integrity(),201)
    def test_AR_setup019_preserved(self):
        base=subprocess.check_output(['git','show','177a678:docs/SF_SUCCESSOR_PLAN.md'],cwd=ROOT).decode('utf8');current=(ROOT/'docs/SF_SUCCESSOR_PLAN.md').read_text(encoding='utf8');block=base.split('### Setup 019 — matriz formal de capacidades')[1].split('Parabolic SAR e HiLo')[0];self.assertIn(block,current)
    def test_regimes_are_boolean_and_ordering_refused(self):
        for name,p in [('PARABOLIC_SAR',SAR),('SUPERTREND',SUPER),('HILO_ACTIVATOR',HILO)]:
            r=self.run_indicator(name,p,'up');self.assertIs(type(r.value),bool);self.assertEqual(r.type.kind,'boolean');self.assertIn(r.snapshot.buffers[-1].value,('true','false'))
            doc=document(name,p,self.ds.calendar,'up');doc['expression']=h.op('gt',c.series('value','up'),h.c(False,'boolean'))
            with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc))
    def test_categories_only_sma_for_hilo(self):
        e=lib.request(document('HILO_ACTIVATOR',HILO,self.ds.calendar));e['categories']=dict(method=dict(node='value',parameter='method',value='SMA',domain=['SMA']))
        self.assertEqual(len(lib.alternatives(e)),1);self.assertEqual(lib.identities(e),lib.identities(deepcopy(e)))
        e['categories']['method']['domain'].append('EMA')
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(e)
    def test_new_formula_identities_reject_unknown_private(self):
        for name in ('UNKNOWN','SF_HILO_STATE'):
            doc=document('PARABOLIC_SAR',SAR,self.ds.calendar);doc['nodes']['value']['indicator']=name
            with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc))
    def test_joint_sar_buffers_one_pass(self):
        doc=document('PARABOLIC_SAR',SAR,self.ds.calendar);doc['expression']=h.op('and',h.op('gt',h.ref(),c.series('value')),h.op('gt',c.series('value','ep'),h.c(0,'price','PETR4')),h.op('gt',c.series('value','af'),h.c(0)),h.op('eq',c.series('value','up'),c.series('value','up')))
        r=lib.evaluate(lib.request(doc),self.ds,self.at,opt_in=True);self.assertEqual(sum(n=='PARABOLIC_SAR' for _,n,_ in r.snapshot.kernel_passes),1)
    def test_joint_ichimoku_raw_and_extreme_sharing(self):
        doc=document('ICHIMOKU_RAW',ICHI,self.ds.calendar,'tenkan');doc['nodes']['high9']=c.numeric(h.query('highest',c.series('high','value'),9))
        doc['expression']=h.op('and',h.op('gt',c.series('value','tenkan'),c.series('value','kijun')),h.op('gt',c.series('value','span_a'),c.series('value','span_b')),h.op('gt',c.series('value','chikou_close'),h.c(0,'price','PETR4')),h.op('gt',c.series('high9','value'),h.c(0,'price','PETR4')))
        with self.assertRaisesRegex(errors.InvalidDocument,'joint reference limit'):lib.compile_graph(lib.request(doc))
    def test_joint_ichimoku_raw_within_approved_budget(self):
        doc=document('ICHIMOKU_RAW',ICHI,self.ds.calendar,'tenkan')
        doc['expression']=h.op('and',h.op('gt',c.series('value','tenkan'),c.series('value','kijun')),h.op('gt',c.series('value','span_a'),c.series('value','span_b')),h.op('gt',c.series('value','chikou_close'),h.c(0,'price','PETR4')))
        r=lib.evaluate(lib.request(doc),self.ds,self.at,opt_in=True);self.assertEqual(r.status,'available')
    def test_ichimoku_extreme_dependency_shared(self):
        doc=document('ICHIMOKU_RAW',ICHI,self.ds.calendar,'tenkan');doc['nodes']['high9']=c.numeric(h.query('highest',c.series('high','value'),9))
        doc['expression']=h.op('le',c.series('value','tenkan'),c.series('high9','value'))
        r=lib.evaluate(lib.request(doc),self.ds,self.at,opt_in=True);self.assertTrue(r.value);self.assertGreater(r.snapshot.reused_nodes,0)
    def test_origin_changes_recurrent_state_not_assumed_equal(self):
        a=self.sar(ROWS);b=self.sar(ROWS[20:]);self.assertNotEqual(a['main'][40],b['main'][20])
    def test_full_sar_multiple_reversals_against_fraction(self):
        a=self.sar(ROWS);ref=sar_reference(ROWS);self.assertGreater(sum(a['up'][i]!=a['up'][i-1] for i in range(2,len(ROWS))),2)
        for i in range(1,len(ROWS)):
            for b in ('main','ep','af'):self.near(a[b][i],ref[i][b])
    def test_no_optin_no_execution(self):
        with self.assertRaises(ValueError):lib.evaluate(lib.request(document('PARABOLIC_SAR',SAR,self.ds.calendar)),self.ds,self.at)

    def test_supertrend_full_reference_across_reversals(self):
        for count in (14,25,26,40,50,60,75,100,120):
            ds,at=dataset(count=count);expected=super_reference(ROWS[:count])[-1]
            for b in ('main','upper','lower','up'):
                r=self.run_indicator('SUPERTREND',SUPER,b,ds,at)
                if b=='up':self.assertEqual(r.value,expected[b])
                else:self.near(r.value,expected[b],'1e-12')
    def test_hilo_full_reference_across_reversals(self):
        for count in (4,10,25,26,40,60,100,120):
            ds,at=dataset(count=count);expected=hilo_reference(ROWS[:count])[-1]
            self.near(self.run_indicator('HILO_ACTIVATOR',HILO,ds=ds,at=at).value,expected['main'])
            self.assertEqual(self.run_indicator('HILO_ACTIVATOR',HILO,'up',ds,at).value,expected['up'])
    def test_numeric_domains_history_and_assignment_identity(self):
        doc=document('SUPERTREND',dict(SUPER,period={'parameter':'p'}),self.ds.calendar)
        doc['parameters']['p']=dict(type='integer',instrument=None,mode='variable',value=14,domain=[2,14,20])
        e=lib.request(doc);a=lib.identities(e);self.assertEqual(describe(e,120)['conservative_root_history'],20)
        e['document']['parameters']['p']['value']=2;b=lib.identities(e)
        self.assertEqual(a['structure'],b['structure']);self.assertNotEqual(a['assignment'],b['assignment'])
        e['document']['parameters']['p']['domain'].append(1)
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(e)
    def test_prior_categorical_contract_retained(self):
        import test_oscillator_indicators as o
        doc=o.document('MACD',o.MACD,self.ds.calendar);doc.update(version='sf-expression-10',registry=kernels.VERSION,types='sf-types-3',evaluation='strict_recurrent_snapshot')
        e=lib.request(doc,dict(method=dict(node='value',parameter='signal_method',value='SMA',domain=['SMA','EMA'])))
        self.assertEqual(len(lib.alternatives(e)),2);a=lib.identities(e)
        e['categories']['method']['value']='EMA';e['document']['nodes']['value']['parameters']['signal_method']='EMA';b=lib.identities(e)
        self.assertEqual(a['structure'],b['structure']);self.assertNotEqual(a['assignment'],b['assignment'])
    def test_large_level_tiny_atr_and_nonfinite_rejection(self):
        a=self.raw('SF_SUPERTREND_BASIC',[[Decimal('1e20'),Decimal('0.0001')]],dict(multiplier='2'))
        self.assertEqual(a['basic_upper'][0]-Decimal('1e20'),Decimal('0.0002'))
        for v in ('NaN','Infinity','-Infinity'):
            with self.assertRaises(ValueError):self.raw('SF_SUPERTREND_BASIC',[[v,1]],dict(multiplier='2'))
        with self.assertRaises(ValueError):self.raw('SF_SUPERTREND_BASIC',[[Decimal('1e30'),1]],dict(multiplier='2'))
    def test_regime_comparison_and_dynamic_line_comparison(self):
        doc=document('PARABOLIC_SAR',SAR,self.ds.calendar,'up');doc['nodes']['super']=indicator('SUPERTREND',SUPER,[inp('source','ohlc')])
        doc['expression']=h.op('and',h.op('eq',c.series('value','up'),c.series('super','up')),h.op('gt',h.ref(),c.series('value')),h.op('gt',h.ref(),c.series('super')))
        r=lib.evaluate(lib.request(doc),self.ds,self.at,opt_in=True);self.assertEqual(r.type.kind,'boolean');self.assertEqual(r.status,'available')

if __name__=='__main__':unittest.main()
