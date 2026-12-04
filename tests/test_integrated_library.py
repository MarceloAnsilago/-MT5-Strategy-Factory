"""F.3 integrated acceptance A--AP, budgets and adversarial composition."""
from copy import deepcopy
from pathlib import Path
from decimal import Decimal,localcontext
import hashlib,json,subprocess,unittest
from unittest.mock import patch
from integrated_fixtures import *
from strategy_factory import indicator_library_v2 as old,library_executor_v3 as executor
from strategy_factory import integrated_graph,library_plan_v3 as planner
from strategy_factory.admission_budget import inspect_json,Definitions,HashBudget,MAX_HASH_BYTES
from strategy_factory.research.integrated_context import IntegratedContext
from test_indicator_library import history_integrity
from strategy_factory import expressions_v4 as errors
CATALOGUE_EVIDENCE={}


class IntegratedAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds,cls.at,cls.meta=fixture();cls.original=originals();cls.results={}
        for label,doc in cls.original.items():
            e=lib.request(adopt(doc),profile='composition_offline');cls.results[label]=lib.evaluate(e,cls.ds,cls.at,opt_in=True)
    def e(self,label='Recurring',profile='composition_offline'):return lib.request(adopt(self.original[label]),profile=profile)
    def run_doc(self,doc,ds=None,at=None):return lib.evaluate(lib.request(doc,profile='composition_offline'),ds or self.ds,at or self.at,opt_in=True)
    def test_A_public_inventory(self):self.assertEqual(lib.registry()['counts']['public'],53)
    def test_B_private_inventory(self):self.assertEqual(lib.registry()['counts']['private'],30)
    def test_C_registry_consistency(self):
        rows=lib.registry()['components'];self.assertEqual({r['name'] for r in rows},set(kernels.FORMULAS))
        for row in rows:self.assertEqual(row['executable_descriptor'],kernels.registry()[row['name']])
    def test_D_catalogue_functional_coverage(self):
        docs=catalogue(self.ds.calendar,self.meta);self.assertEqual(set(docs),set(kernels.PUBLIC))
        for name,doc in docs.items():
            with self.subTest(component=name):
                result=self.run_doc(doc);self.assertEqual(result.status,'available',result.snapshot.unavailable)
                self.assertTrue(isinstance(result.value,bool) or result.value.is_finite());self.assertTrue(result.snapshot.buffers)
                CATALOGUE_EVIDENCE[name]=dict(test=self.id(),subtest=dict(component=name),status=result.status,value=str(result.value),buffers_proved=len(result.snapshot.buffers),kernel_passes=len(result.snapshot.kernel_passes))
    def test_E_previous_contracts_frozen(self):
        for evidence in ('SF_O12_5F_1_VALIDATION.json','SF_O12_5F_2_VALIDATION.json'):
            report=json.loads((ROOT/'docs'/evidence).read_text(encoding='utf8'))
            for name,sha in report['source_sha256_lf'].items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),sha,name)
    def test_F_admission_execution_separate(self):
        metrics=[];variants=lib.alternatives(self.e('H'),metrics=metrics);graph=planner.demand(variants[0][1]);cost=planner.complexity(graph)
        self.assertEqual((metrics[0]['expanded_nodes'],cost['effective_nodes'],cost['effective_kernels']),(39,13,7))
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(self.e('H','legacy'))
    def test_G_validate_before_pruning(self):
        doc=adopt(d.document('KELTNER',d.KELT,self.ds.calendar));doc['nodes']['ohlc']=c.numeric()
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))
        doc=adopt(r.document('SUPERTREND',r.SUPER,self.ds.calendar,'basic_upper'));doc['nodes']['value']['parameters']['period']=1
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_H_absolute_structural_guards(self):
        with self.assertRaises(ValueError):inspect_json({'x':'a'*8193})
        with self.assertRaises(ValueError):inspect_json({'x':['a']*4097})
        cyclic={};cyclic['self']=cyclic
        with self.assertRaises(ValueError):inspect_json(cyclic)
        with patch('strategy_factory.indicator_library_v3.deepcopy',side_effect=AssertionError('copy reached')):
            with self.assertRaises(ValueError):lib.request({'huge':'x'*100000},profile='composition_offline')
    def test_I_incremental_expansion_guard(self):
        definitions=Definitions()
        for n in range(40):definitions[str(n)]={}
        with self.assertRaises(ValueError):definitions['overflow']={}
        self.assertEqual(len(definitions),40)
        doc=adopt(r.document('PARABOLIC_SAR',r.SAR,self.ds.calendar));doc['nodes']={'source':c.numeric()}
        for n in range(20):doc['nodes']['tema'+str(n)]=r.indicator('TEMA',dict(period=7),[r.inp('source')])
        doc['expression']=c.series('tema0')
        with self.assertRaisesRegex(errors.InvalidDocument,'incremental expanded'):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_J_dedup_deterministic(self):
        a=self.e('H');b=deepcopy(a);b['document']['nodes']=dict(reversed(list(b['document']['nodes'].items())))
        self.assertEqual(lib.compile_graph(a),lib.compile_graph(b));self.assertEqual(lib.identities(a),lib.identities(b))
    def test_K_old_identities_preserved(self):
        doc=self.original['Recurring'];a=old.identities(old.request(doc));old.evaluate(old.request(doc),self.ds,self.at,opt_in=True);self.assertEqual(a,old.identities(old.request(doc)))
    def test_L_shared_buffer_union_cost(self):
        p=dict(directional=2,adx_period=2,directional_method='SMMA',adx_method='SMMA');doc=adopt(o.document('ADX_GENERIC',p,self.ds.calendar,'plus_di'));doc['nodes']['other']=deepcopy(doc['nodes']['value']);doc['expression']=h.op('ge',c.series('value','plus_di'),c.series('other','minus_di'))
        cost=kernels.cost
        with patch.object(kernels,'cost',wraps=cost) as observed:self.run_doc(doc)
        full=sum(cost(name,600,params,buffers) for name,_,params,buffers in (call.args for call in observed.call_args_list))
        self.assertEqual(planner.describe(lib.request(doc,profile='composition_offline'),600)['conservative_kernel_work'],full)
    def test_M_original_E(self):self.assertEqual(self.results['E'].status,'available');self.assertEqual(len(self.results['E'].snapshot.kernel_passes),18)
    def test_N_original_H(self):self.assertEqual(self.results['H'].status,'available');self.assertEqual(len(self.results['H'].snapshot.kernel_passes),7)
    def test_O_original_ichimoku(self):
        self.assertEqual(self.results['Ichimoku'].status,'available');self.assertEqual(planner.complexity(lib.compile_graph(self.e('Ichimoku')))['effective_references'],13)
    def test_P_other_original_scenarios(self):
        for key in 'ABCDFG':self.assertEqual(self.results[key].status,'available',key)
        for key,doc in self.original.items():
            adopted=adopt(doc)
            for field in ('nodes','expression','parameters','constraints','calendar','primary'):self.assertEqual(adopted[field],doc[field])
    def test_Q_trend_volatility_integrated(self):self.assertEqual(self.results['B'].status,'available')
    def test_R_volume_integrated(self):self.assertEqual(self.results['C'].status,'available');self.assertTrue(self.results['E'].snapshot.volume_sources)
    def test_S_multitimeframe(self):
        self.assertEqual(self.results['G'].status,'available');self.assertEqual({n['timeframe'] for n in self.original['G']['nodes'].values()},{'M5','M15','H1','D1'})
    def test_T_recurring_compositions(self):self.assertEqual(self.results['Recurring'].status,'available')
    def test_U_independent_buffers(self):
        cases=[(o.document('MACD',o.MACD,self.ds.calendar),'SMA'),(o.document('STOCHASTIC',o.STOCH,self.ds.calendar),'SF_PAIR'),(o.document('ADX_GENERIC',o.ADX,self.ds.calendar,'plus_di'),'SF_ADX'),(d.document('BOLLINGER',d.BOLL,self.ds.calendar),'STDDEV'),(d.document('KELTNER',d.KELT,self.ds.calendar),'ATR'),(v.document('FORCE_INDEX',dict(period=13,method='EMA',**v.REAL),self.ds.calendar,self.meta,buffer='raw'),'EMA'),(r.document('SUPERTREND',r.SUPER,self.ds.calendar,'basic_upper'),'SF_SUPERTREND_STATE'),(r.document('HILO_ACTIVATOR',r.HILO,self.ds.calendar,'high_mean'),'SF_HILO_STATE')]
        for doc,excluded in cases:
            result=self.run_doc(adopt(doc));self.assertEqual(result.status,'available');self.assertFalse(any(n==excluded for _,n,_ in result.snapshot.kernel_passes),excluded)
    def test_V_required_states_retained(self):
        doc=adopt(r.document('PARABOLIC_SAR',r.SAR,self.ds.calendar,'af'));result=self.run_doc(doc);self.assertEqual(sum(n=='PARABOLIC_SAR' for _,n,_ in result.snapshot.kernel_passes),1)
        doc=adopt(r.document('SUPERTREND',r.SUPER,self.ds.calendar,'up'));result=self.run_doc(doc);self.assertTrue(any(n=='SF_SUPERTREND_STATE' for _,n,_ in result.snapshot.kernel_passes))
    def test_W_multiple_boolean_provenances(self):
        ds,at,_=v.datasets();doc=multisource(ds.calendar)
        for op in ('and','or','eq','ne'):
            doc['expression']['kind']=op;result=self.run_doc(doc,ds,at);self.assertEqual(result.status,'available');self.assertEqual(len(result.type.origins),2);self.assertEqual({o.timeframe for o in result.type.origins},{'M5'})
        doc['expression']=dict(kind='not',arg=doc['expression']);self.assertEqual(len(self.run_doc(doc,ds,at).type.origins),2)
    def test_X_dimensional_mixing_rejected(self):
        ds,at,_=v.datasets();doc=multisource(ds.calendar)
        for op in ('add','gt'):
            doc['expression']=h.op(op,c.series('volume','value'),c.series('ticks','value'))
            with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_Y_provenance_proofs_strict(self):
        ds,at,_=v.datasets();result=self.run_doc(multisource(ds.calendar),ds,at);self.assertEqual(len(result.snapshot.volume_sources),2);self.assertTrue(all(x.causal_sha256 for x in result.snapshot.buffers));self.assertEqual({o.unit for o in result.type.origins},{'shares','ticks'})
        faulty,at,_=v.datasets(fault=(399,'pending'));doc=multisource(faulty.calendar);doc['expression']=h.op('or',h.c(True,'boolean'),doc['expression']);self.assertEqual(self.run_doc(doc,faulty,at).status,'unavailable')
    def test_Z_finite_recovery_deferred_diagnostic(self):
        ds,at,_=v.datasets(fault=(100,'missing'));doc=adopt(v.raw_document(ds.calendar));doc['nodes']['mean']=r.indicator('SMA',dict(period=3),[r.inp('volume')]);doc['expression']=c.series('mean');self.assertEqual(self.run_doc(doc,ds,at).status,'unavailable')
    def test_AA_recursive_gap_blocking(self):
        ds,at=r.dataset(drop=(20,2))
        for name,p in [('PARABOLIC_SAR',r.SAR),('SUPERTREND',r.SUPER),('HILO_ACTIVATOR',r.HILO)]:self.assertEqual(self.run_doc(adopt(r.document(name,p,ds.calendar)),ds,at).status,'unavailable')
    def test_AB_transitive_recovery_diagnostic(self):
        ds,at,_=v.datasets(fault=(100,'missing'));doc=adopt(v.raw_document(ds.calendar));doc['nodes']['ema']=r.indicator('EMA',dict(period=9),[r.inp('volume')]);doc['nodes']['sma']=r.indicator('SMA',dict(period=3),[r.inp('ema','main')]);doc['expression']=c.series('sma');self.assertEqual(self.run_doc(doc,ds,at).status,'unavailable')
    def test_AC_future_invariance(self):
        ds,at,_=v.datasets(60);future,_,_=v.datasets();doc=multisource(ds.calendar);self.assertEqual(self.run_doc(doc,ds,at),self.run_doc(doc,future,at))
    def test_AD_invalid_data_rejected(self):
        rows=deepcopy(r.ROWS);rows[2]['high']=0
        with self.assertRaises(ValueError):r.dataset(rows)
        with self.assertRaises(ValueError):inspect_json(dict(x=float('nan')))
    def test_AE_precision_and_undefined(self):
        doc=adopt(d.document('BOLLINGER_BANDWIDTH',d.BOLL,self.ds.calendar,'width',expression=h.c(0,'price','PETR4')));self.assertEqual(self.run_doc(doc).value,0)
        doc['expression']=c.series('value','normalized');self.assertEqual(self.run_doc(doc).status,'unavailable')
        e=self.e('Recurring');expected=lib.evaluate(e,self.ds,self.at,opt_in=True)
        with localcontext() as ctx:
            ctx.prec=8;self.assertEqual(expected,lib.evaluate(e,self.ds,self.at,opt_in=True))
    def test_AF_work_budget(self):
        with self.assertRaises(errors.EvaluationLimitError):lib.evaluate(self.e('E'),self.ds,self.at,opt_in=True,max_work=10)
    def test_AG_memory_budget(self):
        ds,at,_=fixture(5000);doc=adopt(r.document('PARABOLIC_SAR',r.SAR,ds.calendar))
        with patch.object(kernels,'calculate',wraps=kernels.calculate) as calculated:
            with self.assertRaisesRegex(errors.EvaluationLimitError,'memory'):self.run_doc(doc,ds,at)
            self.assertFalse(calculated.called)
    def test_AH_validation_hash_budget(self):
        budget=HashBudget();value={'text':'x'*8000}
        with self.assertRaisesRegex(ValueError,'canonicalization'):
            for _ in range(200):budget.hash(value)
        self.assertLessEqual(budget.bytes,MAX_HASH_BYTES)
        observations=[];lib.alternatives(self.e('H'),metrics=observations);self.assertLess(observations[0]['hash_bytes'],MAX_HASH_BYTES)
    def test_AI_adversarial_cycles_and_domains(self):
        doc=adopt(r.document('SUPERTREND',r.SUPER,self.ds.calendar,'basic_upper'));doc['nodes']['bad']=c.numeric(c.series('bad','value'))
        with self.assertRaisesRegex(errors.InvalidDocument,'cycle'):lib.compile_graph(lib.request(doc,profile='composition_offline'))
        e=self.e('Recurring');e['categories']={str(i):{} for i in range(5)}
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(e)
        doc=adopt(r.document('PARABOLIC_SAR',r.SAR,self.ds.calendar));doc['nodes']['bad']=c.numeric(h.ind('SMA',2))
        with self.assertRaisesRegex(errors.InvalidDocument,'explicit registered DAG'):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_AJ_extrema_cache_preserves_snapshot(self):
        graph=lib.compile_graph(self.e('Ichimoku'));a={};b={}
        from measure_library import DECIMAL
        with localcontext(DECIMAL):
            cached=executor._execute(graph,self.ds,self.at,opt_in=True,metrics=a,cache_ast_hashes=True)
            uncached=executor._execute(graph,self.ds,self.at,opt_in=True,metrics=b,cache_ast_hashes=False)
        self.assertEqual(cached,uncached);self.assertLess(a['ast_hash_calls'],b['ast_hash_calls']);self.assertGreater(a['extrema_inclusive_seconds'],0)
    def test_AK_457_tests_preserved(self):
        report=json.loads((ROOT/'docs/SF_O12_5F_2_VALIDATION.json').read_text(encoding='utf8'));self.assertEqual(report['distinct_tests'],457)
    def test_AL_201_historical_files(self):self.assertEqual(history_integrity(),201)
    def test_AM_setup019_preserved(self):
        base=subprocess.check_output(['git','show','e1f9274:docs/SF_SUCCESSOR_PLAN.md'],cwd=ROOT).decode('utf8');block=base.split('### Setup 019 — matriz formal de capacidades')[1].split('Parabolic SAR e HiLo')[0];self.assertIn(block,(ROOT/'docs/SF_SUCCESSOR_PLAN.md').read_text(encoding='utf8'))
    def test_AN_o12_6_preparation(self):
        text=(ROOT/'docs/SF_O12_5F_3_CLOSURE.md').read_text(encoding='utf8');self.assertIn('SF-O12.6',text);self.assertIn('BarsSince',text)
    def test_AO_pending_inventory(self):
        text=(ROOT/'docs/SF_O12_5F_3_CLOSURE.md').read_text(encoding='utf8');self.assertIn('finite-window recovery',text);self.assertIn('native',text)
    def test_AP_offline_closure_criteria(self):
        self.assertEqual(len(catalogue(self.ds.calendar,self.meta)),53);self.assertTrue(all(result.status=='available' for result in self.results.values()));self.assertEqual(history_integrity(),201)
    def test_encoding_errata_original_untouched(self):
        report=json.loads((ROOT/'docs/SF_O12_5F_3_ENCODING.json').read_text(encoding='utf8'));self.assertTrue(report['original_unchanged']);self.assertEqual(report['tail_ascii_question_marks'],86);self.assertNotIn('?',(ROOT/report['errata']).read_text(encoding='utf8'))
    def test_mixed_boolean_guard_cannot_drop_origins(self):
        ds,at,_=v.datasets();doc=multisource(ds.calendar);doc['expression']=dict(kind='if_then_else',condition=doc['expression'],then=h.c(1),**{'else':h.c(0)})
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_effective_kernel_limit_rejects_extra_unique(self):
        doc=adopt(self.original['E']);doc['nodes']['extra']=r.indicator('EMA',dict(period=23),[r.inp('price')]);doc['expression']['args'].append(h.op('gt',c.series('extra'),h.c(0,'price','PETR4')))
        with self.assertRaisesRegex(errors.InvalidDocument,'kernel limit'):lib.compile_graph(lib.request(doc,profile='composition_offline'))

    def test_boolean_context_survives_numeric_conversion(self):
        ds,at,_=v.datasets();doc=multisource(ds.calendar)
        tick_condition=doc['expression']['args'][1]
        tick_condition['args'][0]=dict(kind='convert',to='percent',arg=tick_condition['args'][0]);tick_condition['args'][1]=h.c(0,'percent')
        result=self.run_doc(doc,ds,at);self.assertEqual(len(result.type.origins),2);self.assertEqual({o.timeframe for o in result.type.origins},{'M5'})

    def test_fixture_rebind_updates_dimensional_literals(self):
        ds,at,meta=fixture(2000);doc=bind(self.original['C'],ds,meta)
        graph=lib.compile_graph(lib.request(doc,profile='composition_offline'));self.assertEqual(graph.root_type.origins[0].provenance,v.types.volume_unit(meta).provenance)
        self.assertEqual(doc['nodes']['volume']['source'],meta)

    def test_declared_duplicates_do_not_evade_structural_cap(self):
        doc=adopt(r.document('PARABOLIC_SAR',r.SAR,self.ds.calendar))
        for i in range(31):doc['nodes']['duplicate'+str(i)]=deepcopy(doc['nodes']['source'])
        with self.assertRaisesRegex(errors.InvalidDocument,'graph node limit'):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_cartesian_categories_stop_before_expansion(self):
        doc=adopt(o.document('MACD',o.MACD,self.ds.calendar));cats={}
        for key in ('fast_method','slow_method','signal_method'):
            cats[key]=dict(node='value',parameter=key,value=doc['nodes']['value']['parameters'][key],domain=['SMA','EMA','WMA','SMMA'])
        e=lib.request(doc,cats,profile='composition_offline')
        with patch.object(integrated_graph,'compile_graph',side_effect=AssertionError('expansion reached')) as compiler:
            with self.assertRaisesRegex(errors.InvalidDocument,'Cartesian budget'):lib.compile_graph(e)
            self.assertFalse(compiler.called)
    def test_source_proofs_and_instrument_mismatch_rejected(self):
        from strategy_factory.research.volume_dataset import identity
        ds,at,_=v.datasets();doc=multisource(ds.calendar);result=self.run_doc(doc,ds,at)
        self.assertEqual({o.provenance for o in result.type.origins},{identity(m) for m in result.snapshot.volume_sources})
        wrong=deepcopy(doc);wrong['calendar']['identity']='0'*64
        with self.assertRaises(errors.InvalidDocument):self.run_doc(wrong,ds,at)
        wrong=deepcopy(doc);wrong['nodes']['volume']['source']['dataset_id']='unproved_source';self.assertEqual(self.run_doc(wrong,ds,at).status,'unavailable')
        other=dict(h.ref(),instrument='VALE3');doc['expression']['args'].append(h.op('gt',other,h.c(0,'price','VALE3')))
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))

    def test_local_extrema_existing_recovery_is_preserved(self):
        ds,at=r.dataset(drop=(20,2));doc=r.document('PARABOLIC_SAR',r.SAR,ds.calendar)
        doc['nodes']={'source':c.numeric(),'value':c.numeric(h.query('highest',c.series('source','value'),5))};doc['expression']=c.series('value','value')
        previous=old.evaluate(old.request(doc),ds,at,opt_in=True);current=self.run_doc(adopt(doc),ds,at)
        self.assertEqual((previous.status,previous.value),('available',current.value));self.assertEqual(current.status,'available')

    def test_effective_references_share_canonicalization_budget(self):
        graph=lib.compile_graph(self.e('Ichimoku'));budget=HashBudget();budget.bytes=MAX_HASH_BYTES
        with self.assertRaisesRegex(errors.InvalidDocument,'canonicalization byte budget'):
            planner.enforce(graph,'composition_offline',budget=budget)
        self.assertLessEqual(budget.bytes,MAX_HASH_BYTES)

if __name__=='__main__':unittest.main()
