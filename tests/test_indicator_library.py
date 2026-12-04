"""SF-O12.5F.1 acceptance: functional assertions and explicitly named diagnostics."""
from copy import deepcopy
from decimal import Decimal,localcontext
from pathlib import Path
import hashlib,json,subprocess,sys,unittest
from unittest.mock import patch
import test_volume_indicators as v
import test_oscillator_indicators as o
import test_volatility_indicators as d
from library_scenarios import dataset,scenarios
from strategy_factory import indicator_library as lib,expressions_v9 as old
from strategy_factory import library_plan as planner
from strategy_factory.research import volume_indicators as kernels

ROOT=Path(__file__).resolve().parents[1]


def upgrade(document):
    result=deepcopy(document);result.update(version='sf-expression-9',registry='sf-indicators-6',types='sf-types-3',evaluation='strict_volume_snapshot')
    return result


def history_integrity():
    anchors=json.loads((ROOT/'docs/SF_O11_STORAGE_VALIDATION.json').read_text(encoding='utf8'))['historical_hashes']
    assert len(anchors)==201
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==sha for p,sha in anchors.items())
    return len(anchors)


class LibraryAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds,cls.at,_=v.datasets();cls.large,cls.end,cls.meta=dataset();cls.scenarios=scenarios(cls.large.calendar,cls.meta)
    def macd(self,buffer='main'):
        return lib.request(upgrade(o.document('MACD',o.MACD,self.ds.calendar,buffer)))
    def run_request(self,e,ds=None,at=None):return lib.evaluate(e,ds or self.ds,at or self.at,opt_in=True)
    def passes(self,r,name):return sum(count for _,n,count in r.snapshot.kernel_passes if n==name)
    def test_A_public_inventory(self):self.assertEqual(lib.registry()['counts']['public'],49)
    def test_B_private_inventory(self):self.assertEqual(lib.registry()['counts']['private'],26)
    def test_C_inventory_registry_consistency(self):
        rows={x['name']:x for x in lib.registry()['components']};self.assertEqual(set(rows),set(kernels.FORMULAS))
        for n,r in kernels.registry().items():self.assertEqual(rows[n]['executable_descriptor'],r)
        a=lib.registry();a['components'].clear();self.assertEqual(len(lib.registry()['components']),75)
        exported=json.loads((ROOT/'docs/SF_O12_5F_1_INVENTORY.json').read_text(encoding='utf8'))
        self.assertEqual(exported,json.loads(json.dumps(lib.registry())))
    def test_D_prior_contracts_preserved(self):
        validation=json.loads((ROOT/'docs/SF_O12_5E_VALIDATION.json').read_text(encoding='utf8'))
        for name,sha in validation['source_sha256_lf'].items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),sha,name)
        e=self.macd();r=old.evaluate(e['document'],self.ds,self.at,opt_in=True)
        self.assertEqual(self.passes(r,'SMA'),1)
        self.assertEqual(r.snapshot.version,'sf-volume-snapshot-1')
    def test_E_unregistered_refused(self):
        for name in ('INVENTED','SF_FORCE'):
            e=self.macd();e['document']['nodes']['value']['indicator']=name
            with self.assertRaises(old.InvalidDocument):lib.compile_graph(e)
    def test_F_deterministic_identities(self):
        e=self.macd();rev=deepcopy(e);rev['document']['nodes']=dict(reversed(list(rev['document']['nodes'].items())))
        self.assertEqual(lib.identities(e),lib.identities(rev));self.assertEqual(lib.compile_graph(e),lib.compile_graph(rev))
    def test_G_individual_buffer_plan(self):
        r=self.run_request(self.macd());self.assertEqual(self.passes(r,'SMA'),0);self.assertEqual(self.passes(r,'EMA'),2)
        self.assertFalse(any(n=='SF_MACD' for _,n,_ in r.snapshot.kernel_passes))
        self.assertEqual(lib.compile_graph(self.macd()).nodes['value'].buffers['main'].minimum,7)
        # New minimum available at seven observations; old common join waits ten.
        ds,at,_=v.datasets(7);self.assertEqual(self.run_request(self.macd(),ds,at).status,'available')
        self.assertEqual(old.evaluate(self.macd()['document'],ds,at,opt_in=True).status,'unavailable')
    def test_H_required_dependencies(self):
        e=self.macd('histogram');r=self.run_request(e)
        self.assertEqual(self.passes(r,'EMA'),2);self.assertEqual(self.passes(r,'SMA'),1)
        self.assertEqual(r.value,old.evaluate(e['document'],self.ds,self.at,opt_in=True).value)
    def test_I_normalization_independence(self):
        e=lib.request(upgrade(d.document('BOLLINGER_BANDWIDTH',dict(d.BOLL),self.ds.calendar,buffer='width',expression=v.h.c(0,'price','PETR4'))))
        r=self.run_request(e);self.assertEqual((r.status,r.value),('available',0));self.assertEqual(self.passes(r,'SF_BANDWIDTH'),0)
        e['document']['expression']=v.c.series('value','normalized');self.assertEqual(self.run_request(e).status,'unavailable')
    def test_J_equivalent_means_share(self):
        e=self.macd();doc=e['document'];doc['nodes']['ema']=v.indicator('EMA',dict(period=3),[v.inp('source')])
        doc['expression']=v.h.op('and',v.h.op('ge',v.c.series('value'),v.h.c(-100,'distance','PETR4')),v.h.op('gt',v.c.series('ema'),v.h.c(0,'price','PETR4')))
        r=self.run_request(e);self.assertEqual(self.passes(r,'EMA'),2);self.assertGreater(r.snapshot.reused_nodes,0)
    def test_K_equivalent_accumulators_share(self):
        from measure_volume import scenarios as volume_cases
        doc=volume_cases(self.ds.calendar)['VWAP_explicit_product_accumulators_shared']
        r=self.run_request(lib.request(doc));self.assertEqual(self.passes(r,'CUMSUM'),2);self.assertGreater(r.snapshot.reused_nodes,0)
    def test_L_equivalent_sources_share(self):
        doc=v.raw_document(self.ds.calendar);doc['nodes']['copy']=deepcopy(doc['nodes']['volume']);doc['expression']=v.h.op('eq',v.c.series('volume','value'),v.c.series('copy','value'))
        r=self.run_request(lib.request(doc));self.assertEqual(len(r.snapshot.node_evaluations),1)
    def test_M_different_formulas_preserved(self):
        doc=v.raw_document(self.ds.calendar);del doc['nodes']['volume'];doc['nodes']['source']=v.c.numeric()
        for n in ('EMA','SMA'):doc['nodes'][n]=v.indicator(n,dict(period=9),[v.inp('source')])
        doc['expression']=v.h.op('gt',v.c.series('EMA'),v.c.series('SMA'))
        r=self.run_request(lib.request(doc));self.assertEqual(self.passes(r,'EMA'),1);self.assertEqual(self.passes(r,'SMA'),1)
    def test_N_provenance_preserved(self):
        e=lib.request(v.document('VWAP',dict(mode='origin',origin=v.ORIGIN,period=None,**v.REAL),self.ds.calendar))
        r=self.run_request(e);self.assertEqual(r.type.volume.unit,'shares');self.assertTrue(r.snapshot.volume_sources)
    def test_O_dimension_mixing_refused(self):
        doc=v.document('VWAP',dict(mode='origin',origin=v.ORIGIN,period=None,**v.REAL),self.ds.calendar)
        doc['expression']=v.h.op('gt',v.c.series('value'),v.c.series('volume','value'))
        with self.assertRaises(old.InvalidDocument):lib.compile_graph(lib.request(doc))
    def category(self):
        e=self.macd();e['categories']=dict(signal=dict(node='value',parameter='signal_method',value='SMA',domain=['SMA','EMA','WMA','SMMA']))
        return e
    def test_P_valid_category(self):self.assertEqual(len(lib.alternatives(self.category())),4)
    def test_Q_invalid_category_refused(self):
        e=self.category();e['categories']['signal']['domain'].append('eval')
        with self.assertRaises(old.InvalidDocument):lib.compile_graph(e)
        e=self.category();e['categories']['signal']['parameter']='volume_policy'
        with self.assertRaises(old.InvalidDocument):lib.compile_graph(e)
    def test_R_categorical_assignment_identity(self):
        e=self.category();a=lib.identities(e);e['categories']['signal']['value']='EMA';e['document']['nodes']['value']['parameters']['signal_method']='EMA';b=lib.identities(e)
        self.assertEqual(a['structure'],b['structure']);self.assertNotEqual(a['assignment'],b['assignment']);self.assertNotEqual(a['expression'],b['expression'])
    def test_S_categorical_history_and_cost(self):
        e=self.category();e['document']['expression']=v.c.series('value','signal');report=planner.describe(e,80)
        self.assertEqual(len(report['variants']),4);self.assertEqual(report['conservative_root_history'],10)
        self.assertEqual(report['conservative_kernel_work'],max(x['kernel_work_bound'] for x in report['variants']))
        for assignment,g in lib.alternatives(e):
            self.assertEqual(g.root_type.kind,'distance')
    def test_T_finite_window_recovery_diagnostic(self):
        ds,at,_=v.datasets(fault=(100,'missing'));doc=v.raw_document(ds.calendar);doc['nodes']['mean']=v.indicator('SMA',dict(period=3),[v.inp('volume')]);doc['expression']=v.c.series('mean')
        # A finite window is mathematically clean at the end, but sources remain
        # blocked by the approved policy. This is a diagnosis, not recovery.
        r=self.run_request(lib.request(doc),ds,at);self.assertEqual(r.status,'unavailable')
        self.assertEqual(r.snapshot.unavailable[0].reason,'volume_missing');self.assertTrue(all(x>=0 for x in v.VOLUMES[-3:]))
    def test_U_recursive_state_gap_preserved(self):
        ds,at,_=v.datasets(fault=(100,'missing'));e=lib.request(v.document('OBV',dict(origin=v.OBV_ORIGIN,**v.REAL),ds.calendar))
        self.assertEqual(self.run_request(e,ds,at).status,'unavailable')
        e['document']['nodes']['ema']=v.indicator('EMA',dict(period=9),[v.inp('value','main')]);e['document']['expression']=v.c.series('ema')
        self.assertEqual(self.run_request(e,ds,at).status,'unavailable')
    def scenario(self,label):
        e=lib.request(self.scenarios[label]);return lib.evaluate(e,self.large,self.end,opt_in=True)
    def test_V_scenario_A(self):self.assertEqual(self.scenario('A').status,'available')
    def test_W_scenario_B(self):self.assertEqual(self.scenario('B').status,'available')
    def test_X_scenario_C(self):self.assertEqual(self.scenario('C').status,'available')
    def test_Y_scenario_D(self):self.assertEqual(self.scenario('D').status,'available')
    def test_Z_scenario_E_limit_diagnostic(self):
        with self.assertRaisesRegex(old.InvalidDocument,'expanded graph node limit'):self.scenario('E')
    def test_AA_scenario_F(self):self.assertEqual(self.scenario('F').status,'available')
    def test_AB_scenario_G(self):self.assertEqual(self.scenario('G').status,'available')
    def test_AC_scenario_H_limit_diagnostic(self):
        with self.assertRaisesRegex(old.InvalidDocument,'expanded graph node limit'):self.scenario('H')
    def test_AD_admission_limits_unchanged(self):
        from strategy_factory.composition_graph import MAX_GRAPH_NODES,MAX_EDGES,MAX_INDICATORS,MAX_VECTOR_CELLS
        self.assertEqual((MAX_GRAPH_NODES,MAX_EDGES,MAX_INDICATORS,MAX_VECTOR_CELLS),(32,64,16,100000))
        with self.assertRaises(old.EvaluationLimitError):lib.evaluate(self.macd(),self.ds,self.at,opt_in=True,max_work=10)
    def test_AE_alias_dependency_accounting(self):
        report=planner.describe(self.macd(),80)['variants'][0]
        self.assertEqual((report['expanded_nodes'],report['planned_nodes'],report['aliases'],report['unique_kernel_nodes']),(6,5,1,2))
    def test_AF_numeric_stability(self):
        e=self.macd('histogram');expected=self.run_request(e).value
        with localcontext() as ctx:
            ctx.prec=9;self.assertEqual(self.run_request(e).value,expected)
        self.assertEqual(expected,old.evaluate(e['document'],self.ds,self.at,opt_in=True).value)
    def test_AG_causal_future_invariance(self):
        ds,at,_=v.datasets(60);e=self.macd()
        self.assertEqual(self.run_request(e,ds,at),self.run_request(e,self.ds,at))
    def test_AH_historical_integrity(self):self.assertEqual(history_integrity(),201)
    def test_AI_setup019_preserved(self):
        baseline=subprocess.check_output(['git','show','e9bedae:docs/SF_SUCCESSOR_PLAN.md'],cwd=ROOT).decode('utf8')
        current=(ROOT/'docs/SF_SUCCESSOR_PLAN.md').read_text(encoding='utf8')
        block=baseline.split('### Setup 019 — matriz formal de capacidades')[1].split('Parabolic SAR e HiLo')[0]
        self.assertIn(block,current)
    def test_AJ_f2_requirements_documented(self):
        text=(ROOT/'docs/SF_O12_5F_1_ARCHITECTURE.md').read_text(encoding='utf8')
        for n in ('Parabolic SAR','HiLo Activator','Supertrend','Ichimoku','SF-O12.6'):self.assertIn(n,text)
    def test_stochastic_k_skips_d(self):
        e=lib.request(upgrade(o.document('STOCHASTIC',o.STOCH,self.ds.calendar)))
        r=self.run_request(e);self.assertEqual(self.passes(r,'SMA'),1)
        self.assertEqual(r.value,old.evaluate(e['document'],self.ds,self.at,opt_in=True).value)
    def test_di_skips_adx_smoothing(self):
        e=lib.request(upgrade(o.document('ADX_GENERIC',o.ADX,self.ds.calendar,'plus_di')))
        r=self.run_request(e);self.assertEqual(self.passes(r,'SMMA'),3);self.assertEqual(self.passes(r,'SF_ADX'),0)
    def test_middle_skips_dispersion_and_atr(self):
        for n,p in [('BOLLINGER',d.BOLL),('KELTNER',d.KELT)]:
            e=lib.request(upgrade(d.document(n,p,self.ds.calendar)))
            r=self.run_request(e);self.assertEqual(self.passes(r,'STDDEV'),0);self.assertEqual(self.passes(r,'ATR'),0)
            self.assertEqual(r.value,old.evaluate(e['document'],self.ds,self.at,opt_in=True).value)
    def test_regression_r2_skips_residual_bands(self):
        e=lib.request(upgrade(d.document('REGRESSION_CHANNEL',d.REG,self.ds.calendar,'r2')))
        r=self.run_request(e);self.assertEqual(self.passes(r,'SF_RESIDUAL_SD'),0);self.assertEqual(self.passes(r,'SF_BANDS'),0)
    def test_force_raw_skips_smoothing(self):
        e=lib.request(v.document('FORCE_INDEX',dict(period=13,method='EMA',**v.REAL),self.ds.calendar,buffer='raw'))
        r=self.run_request(e);self.assertEqual(self.passes(r,'EMA'),0)
        self.assertEqual(r.value,old.evaluate(e['document'],self.ds,self.at,opt_in=True).value)
    def test_transparent_forwarding_shares_downstream_mean(self):
        e=lib.request(upgrade(d.document('BOLLINGER',d.BOLL,self.ds.calendar)))
        doc=e['document'];doc['nodes']['direct']=v.indicator('SMA',dict(period=7),[v.inp('source')]);doc['nodes']['a']=v.indicator('EMA',dict(period=3),[v.inp('direct','main')]);doc['nodes']['b']=v.indicator('EMA',dict(period=3),[v.inp('value','middle')]);doc['expression']=v.h.op('eq',v.c.series('a'),v.c.series('b'))
        r=self.run_request(e);self.assertTrue(r.value);self.assertEqual(self.passes(r,'SMA'),1);self.assertEqual(self.passes(r,'EMA'),1)
    def test_no_optin_no_execution(self):
        with self.assertRaises(ValueError):lib.evaluate(self.macd(),self.ds,self.at)
    def test_all_categories_checked_even_unused_signal(self):
        e=self.category();e['categories']['signal']['domain']=['SMA','simple']
        with self.assertRaises(old.InvalidDocument):lib.compile_graph(e)

    def test_category_budget_and_duplicate_target(self):
        e=self.category();e['categories']['other']=deepcopy(e['categories']['signal'])
        with self.assertRaises(old.InvalidDocument):lib.compile_graph(e)
        e=self.category()
        for key,param,value in [('a','fast_method','EMA'),('b','slow_method','EMA')]:
            e['categories'][key]=dict(node='value',parameter=param,value=value,domain=list(lib.kernels.METHODS))
        with self.assertRaisesRegex(old.InvalidDocument,'Cartesian budget'):lib.compile_graph(e)
    def test_snapshot_contains_categorical_identity(self):
        e=self.category();r=self.run_request(e)
        self.assertEqual(r.snapshot.expression_identity,lib.identities(e)['expression'])
        e['categories']['signal']['domain']=['SMA','EMA'];q=self.run_request(e)
        self.assertEqual(r.value,q.value);self.assertNotEqual(r.snapshot.expression_identity,q.snapshot.expression_identity)
    def test_common_price_vwap_and_cross_source_diagnostic(self):
        doc=v.document('VWAP',dict(mode='origin',origin=v.ORIGIN,period=None,**v.REAL),self.ds.calendar)
        doc['expression']=v.h.op('gt',v.c.series('value'),v.c.series('source','value'))
        r=self.run_request(lib.request(doc));self.assertEqual(r.status,'available');self.assertIsNotNone(r.type.volume)
        other=deepcopy(doc['nodes']['volume']);other['source']=v.manifest(name='ticks');doc['nodes']['ticks']=other
        doc['expression']=v.h.op('gt',v.c.series('volume','value'),v.c.series('ticks','value'))
        with self.assertRaises(old.InvalidDocument):lib.compile_graph(lib.request(doc))
    def test_all_original_multibuffer_outputs_match_when_ready(self):
        cases=[upgrade(o.document('MACD',o.MACD,self.ds.calendar,b)) for b in ('main','signal','histogram')]
        cases += [upgrade(o.document('STOCHASTIC',o.STOCH,self.ds.calendar,b)) for b in ('main','signal')]
        cases += [upgrade(o.document('ADX_GENERIC',o.ADX,self.ds.calendar,b)) for b in ('main','plus_di','minus_di')]
        cases += [upgrade(d.document('BOLLINGER',d.BOLL,self.ds.calendar,b)) for b in ('middle','upper','lower','width')]
        cases += [upgrade(d.document('BOLLINGER_BANDWIDTH',d.BOLL,self.ds.calendar,b)) for b in ('width','ratio','normalized')]
        for doc in cases:
            with self.subTest(formula=doc['nodes']['value']['indicator'],buffer=doc['expression']['buffer']):
                before=old.evaluate(doc,self.ds,self.at,opt_in=True);after=self.run_request(lib.request(doc))
                self.assertEqual((before.status,before.type,before.value),(after.status,after.type,after.value))

    def test_cost_bound_unions_disjoint_buffers_of_equivalent_kernels(self):
        p=dict(directional=2,adx_period=2,directional_method='SMMA',adx_method='SMMA')
        e=lib.request(upgrade(o.document('ADX_GENERIC',p,self.ds.calendar,'plus_di')))
        doc=e['document'];doc['nodes']['other']=deepcopy(doc['nodes']['value'])
        doc['expression']=v.h.op('ge',v.c.series('value','plus_di'),v.c.series('other','minus_di'))
        cost=kernels.cost
        with patch.object(kernels,'cost',wraps=cost) as observed:self.run_request(e)
        full_history_kernel_bound=sum(cost(name,80,params,buffers) for name,_,params,buffers in (call.args for call in observed.call_args_list))
        self.assertEqual(planner.describe(e,80)['conservative_kernel_work'],full_history_kernel_bound)

if __name__=='__main__':unittest.main()
