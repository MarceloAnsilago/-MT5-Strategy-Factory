"""F integration and isolated architectural experiments; no production changes."""
from copy import deepcopy
from dataclasses import replace
from decimal import Decimal,Context,localcontext,getcontext
from pathlib import Path
from unittest.mock import patch
import ast,hashlib,json,subprocess,unittest
import factory_integration_fixtures as f
from factory_integration_fixtures import e,h,c,d,r
import offline_scale_prototypes as proto
from strategy_factory import indicator_library_v8 as lib,expressions_v4 as errors
from strategy_factory.research import recurrent_indicators as kernels
from strategy_factory.research.selection_runtime import verify_bundle,replay_bundle
ROOT=Path(__file__).resolve().parents[1]

class IntegratedCases(unittest.TestCase):
    def check(self,number):
        item=f.case(number);result=f.evaluate(item)
        self.assertEqual(result.status,'available',item['title']);self.assertEqual(result.value,item['expected'],item['oracle'])
        self.assertTrue(verify_bundle(result.snapshot));return item,result
    def test_01_low_and_mean(self):self.check(1)
    def test_02_structural_distance(self):self.check(2)
    def test_03_excluded_current_low(self):
        item,result=self.check(3);low=min(98+j for j in range(42,47));self.assertEqual(low,140)
        self.assertEqual(result.value,148<Decimal('.98')*low)
    def test_04_selected_projection(self):self.check(4)
    def test_05_obv_ema_slope(self):self.check(5)
    def test_06_daily_retracement_filters(self):self.check(6)
    def test_07_consecutive_composite(self):self.check(7)
    def test_08_reference_half_percent(self):self.check(8)
    def test_09_historical_percentage(self):self.check(9)
    def test_10_session_breakout(self):self.check(10)
    def test_11_structural_retest(self):self.check(11)
    def test_12_frozen_support_contacts(self):self.check(12)
    def test_13_bollinger_rejection(self):self.check(13)
    def test_14_cross_adx(self):self.check(14)
    def test_15_independent_adx_times(self):self.check(15)
    def test_16_timed_threshold(self):self.check(16)
    def test_17_opening_range_breakout(self):self.check(17)
    def test_18_relative_volume_trend(self):self.check(18)
    def test_19_h1_ichimoku_m5(self):self.check(19)
    def test_20_monthly_m5(self):self.check(20)
    def test_21_h1_structure_m5_touch(self):self.check(21)
    def test_22_compound_delta(self):self.check(22)
    def test_23_strict_rising_falling(self):self.check(23)
    def test_24_endpoints_ols_distinct(self):self.check(24)
    def test_25_bars_since_breakout(self):self.check(25)
    def test_26_count_rejections(self):self.check(26)
    def test_27_multiple_provenances(self):
        _,result=self.check(27);self.assertEqual(len(result.type.origins),2);self.assertIsNone(result.type.volume)
    def test_28_calendar_volume_structure_time(self):self.check(28)

class IntegratedCausality(unittest.TestCase):
    def test_future_price_and_structural_proofs(self):
        item=f.case(21);future_rows=[]
        for x in [100,120,105,130,110,125,115,150,120,149]:future_rows.extend([dict(open=x,high=x+3,low=x-2,close=x+1)]*12)
        future_rows[119]=dict(open=149,high=154,low=148,close=150);future_rows.extend([dict(open=200,high=205,low=195,close=203)]*24)
        future,_,_,_=e.fixture(144,rows=future_rows)
        a=f.evaluate(item);b=lib.evaluate(lib.request(item['document'],profile='composition_offline'),future,item['decision'],opt_in=True)
        self.assertEqual(a.value,b.value)
        for name in ('temporal_proofs','confirmed_structures','zones','interaction_candles','buffers','observations'):self.assertEqual(getattr(a.snapshot,name),getattr(b.snapshot,name))
    def test_future_volume_prefix_proofs(self):
        from strategy_factory.research.volume_dataset import VolumeDataset
        full,at,meta,_=e.fixture(72,volume=True);prefix,end,_,_=e.fixture(48)
        stream=next(iter(full.volume_records.values()));rows=[dict(time=t.isoformat(),state=state,value=str(value)) for t,(state,value) in stream.items() if t<prefix.until]
        prefix=VolumeDataset(prefix,dict(version='sf-volume-dataset-1',classification='synthetic_only',sources=[dict(metadata=meta,rows=rows)]))
        nodes={'volume':dict(kind='volume_source',instrument='PETR4',timeframe='M5',source=meta)}
        a=e.run(e.rvol(),prefix,end,nodes);b=e.run(e.rvol(),full,end,nodes)
        self.assertEqual(a.value,b.value);self.assertEqual(a.snapshot.selection_proofs,b.snapshot.selection_proofs)
    def test_before_after_confirmation(self):
        item=f.case(21);expr=item['document']['expression'];res=lib.evaluate(lib.request(item['document'],profile='composition_offline'),item['dataset'],'2026-01-09T10:05:00Z',opt_in=True)
        point=next(p for p in res.snapshot.confirmed_structures if p.value=='153')
        self.assertEqual(point.available_at,'2026-01-09T10:00:00+00:00');self.assertLess(point.origin,point.available_at)
        before=lib.evaluate(lib.request(item['document'],profile='composition_offline'),item['dataset'],'2026-01-09T09:59:59Z',opt_in=True)
        self.assertNotIn('153',[p.value for p in before.snapshot.confirmed_structures])
    def test_selected_boundary(self):
        ds,_,_,_=e.fixture();expr=e.select(h.ref('high'),ordinal=3)
        a=e.run(expr,ds,'2026-01-06T09:14:59Z');b=e.run(expr,ds,'2026-01-06T09:15:00Z');self.assertEqual(a.status,'unavailable');self.assertEqual(b.value,129)
    def test_mtf_native_event_not_repeated(self):
        ds,_,_,_=e.fixture();expr=e.gate(times=['09:00'],tf='H1')
        self.assertTrue(e.run(expr,ds,'2026-01-06T10:00:00Z').value);self.assertFalse(e.run(expr,ds,'2026-01-06T10:05:00Z').value)
    def test_insufficient_history_distinct(self):
        ds,at,_,_=e.fixture(2);res=e.run(e.select(c.series('value'),ordinal=2),ds,at,e.indicator('EMA',5));self.assertEqual(res.status,'unavailable');self.assertIsNone(res.value)
    def test_gap_no_finite_window_recovery(self):
        ds,at,_,_=e.fixture(drop=(20,2));res=e.run(e.select(c.series('value'),by='last_closed'),ds,at,e.indicator('SMA',3));self.assertEqual(res.status,'unavailable')
        # Direct local extrema on pristine last slots already recover in v4.
        direct=e.run(e.select(h.query('highest',h.ref('high'),3),by='last_closed'),ds,at);self.assertEqual(direct.status,'available')
    def test_missing_volume_not_false(self):
        ds,at,meta,_=e.fixture(volume=True);from strategy_factory.research.volume_dataset import VolumeDataset
        streams=[]
        for manifest in ds.volume_manifests.values():
            records=ds.volume_records[next(iter(ds.volume_records))]
            rows=[dict(time=t.isoformat(),state='missing' if i==len(records)-1 else s,value=None if i==len(records)-1 else str(v)) for i,(t,(s,v)) in enumerate(records.items())]
            streams.append(dict(metadata=dict(manifest),rows=rows))
        bad=VolumeDataset(ds,dict(version='sf-volume-dataset-1',classification='synthetic_only',sources=streams));nodes={'volume':dict(kind='volume_source',instrument='PETR4',timeframe='M5',source=meta)}
        res=e.run(e.rvol(),bad,at,nodes);self.assertEqual(res.status,'unavailable');self.assertTrue(any(x.reason=='volume_missing' for x in res.snapshot.unavailable))
    def test_no_structure_and_no_event_distinct(self):
        a=e.run(d.atom(price=d.nth(lookback=2),reference='structural'));b=e.run(d.seq('bars_since',d.atom('breakout'),3))
        self.assertEqual(a.status,'unavailable');self.assertEqual(b.status,'unavailable');self.assertNotEqual(a.snapshot.unavailable[0].reason,b.snapshot.unavailable[0].reason)
    def test_zero_comparable_denominator(self):
        ds,at,meta,_=e.fixture(volume=True,zero_volume=True);nodes={'volume':dict(kind='volume_source',instrument='PETR4',timeframe='M5',source=meta)}
        res=e.run(e.rvol(),ds,at,nodes);self.assertTrue(any(x.reason=='zero_comparable_volume_denominator' for x in res.snapshot.unavailable))
    def test_wrong_units_rejected(self):
        with self.assertRaises(errors.InvalidDocument):e.run(h.op('lt',e.select(h.ref('range')),h.c(10,'points','PETR4')))
    def test_integrity_tamper_and_replay(self):
        item=f.case(28);res=f.evaluate(item);self.assertTrue(replay_bundle(res.snapshot,item['dataset']));row=res.snapshot.selection_proofs[0]
        with self.assertRaises(ValueError):verify_bundle(replace(res.snapshot,selection_proofs=(replace(row,data=dict(row.data,value='999')),*res.snapshot.selection_proofs[1:])))
    def test_preserved_e_boundary_is_historical(self):
        from test_selections import SelectionAcceptance
        with patch.object(Path,'exists',return_value=True):SelectionAcceptance('test_CJ_f_not_started').test_CJ_f_not_started()
    def test_test_correction_only_one_method(self):
        raw=subprocess.check_output(['git','show','3f662dc:tests/test_selections.py'],cwd=ROOT,text=True)
        before=ast.parse(raw);after=ast.parse((ROOT/'tests/test_selections.py').read_text())
        for tree in (before,after):
            for cls in tree.body:
                if isinstance(cls,ast.ClassDef):
                    for fun in cls.body:
                        if isinstance(fun,ast.FunctionDef) and fun.name in ('test_CJ_f_not_started','test_CF_frozen_contracts'):fun.body=[ast.Pass()]
        self.assertEqual(ast.dump(before),ast.dump(after))
        # The second exception is this exact authorized boundary correction.
        # Keep the historical test ID and prohibit any future selection-test edit.
        self.assertEqual(hashlib.sha256((ROOT/'tests/test_selections.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest(),'a12f02b2200c18714d011413d072d35e9846cfb36616cd5b29a6d55a5f3c3e02')

class IncrementalExperiments(unittest.TestCase):
    def values(self,n=600):return [Decimal(1000+(i*7)%29)/10 for i in range(n)]
    def full(self,name,values,period):return kernels.calculate(name,values,dict(period=period),('main',))[0]['main']
    def test_sma_exact_fixture(self):
        data=self.values();self.assertEqual(list(proto.sma(data,20)),self.full('SMA',data,20))
    def test_ema_exact_fixture(self):
        data=self.values();self.assertEqual(list(proto.ema(data,20)),self.full('EMA',data,20))
    def test_extrema_exact(self):
        data=self.values();actual=list(proto.extremes(data,20));expected=[None]*19+[(max(data[i-19:i+1]),min(data[i-19:i+1])) for i in range(19,len(data))];self.assertEqual(actual,expected)
    def test_boolean_exact(self):
        data=[i%3==0 for i in range(600)];self.assertEqual(list(proto.boolean_counts(data,20)),[None]*19+[sum(data[i-19:i+1]) for i in range(19,600)])
    def test_sma_cancellation_is_divergent(self):
        data=[Decimal('1e25'),Decimal('1e-20'),Decimal('-1e25'),Decimal(7)]
        self.assertNotEqual(list(proto.sma(data,3)),self.full('SMA',data,3))
    def test_float_not_exact_decimal(self):
        data=self.values();floats=[float(x) for x in data];state=sum(floats[:20])/20
        self.assertNotEqual(Decimal.from_float(state),sum(data[:20])/20)
    def test_checkpoint_exact(self):
        data=self.values();state=proto.EMA(20);first=[state.update(x) for x in data[:321]];saved=state.checkpoint();restored=proto.EMA.restore(saved)
        self.assertEqual(first+[restored.update(x) for x in data[321:]],self.full('EMA',data,20));self.assertEqual(saved['count'],321)
    def test_checkpoint_warmup_exact(self):
        data=self.values(100);state=proto.EMA(20);first=[state.update(x) for x in data[:5]];state=proto.EMA.restore(state.checkpoint());self.assertEqual(first+[state.update(x) for x in data[5:]],self.full('EMA',data,20))
    def test_checkpoint_wrong_state_diverges(self):
        state=proto.EMA(3)
        for x in self.values(20):state.update(x)
        saved=state.checkpoint();saved['average']='0';self.assertNotEqual(proto.EMA.restore(saved).update(Decimal(100)),state.update(Decimal(100)))
    def test_restart_without_checkpoint_diverges(self):
        data=self.values();full=self.full('EMA',data,20);restarted=list(proto.ema(data[300:],20));self.assertNotEqual(restarted[-1],full[-1])
    def test_gap_sticky_not_zero(self):
        for fun in (proto.sma,proto.ema,proto.extremes):self.assertTrue(all(x is None for x in list(fun([Decimal(1)]*30+[None]+[Decimal(2)]*30,3))[30:]))
        self.assertTrue(all(x is None for x in list(proto.boolean_counts([True]*30+[None]+[False]*30,3))[30:]))
    def test_seeding_warmup(self):self.assertEqual(list(proto.ema([Decimal(1),Decimal(2),Decimal(3)],3)),[None,None,Decimal(2)])
    def test_session_continuity(self):
        values=self.values(100);state=proto.EMA(3);one=[state.update(x) for x in values[:50]];two=[state.update(x) for x in values[50:]];self.assertEqual(one+two,self.full('EMA',values,3))
    def test_decimal_context_not_leaked(self):
        precision=getcontext().prec;generator=proto.sma(self.values(30),3);next(generator);self.assertEqual(getcontext().prec,precision);generator.close()
    def test_intern_resolves_full_payloads(self):
        payload=[dict(expression='close>EMA20',calendar='versioned')]*10;bundle=proto.intern(payload);self.assertEqual(len(bundle['records']),1);self.assertEqual(proto.verify_intern(bundle),payload)
    def test_shared_record_tamper(self):
        bundle=proto.intern([dict(value=1)]);next(iter(bundle['records'].values()))['value']=2
        with self.assertRaises(ValueError):proto.verify_intern(bundle)
    def test_shared_missing_record(self):
        bundle=proto.intern([dict(value=1)]);bundle['records'].clear()
        with self.assertRaises(ValueError):proto.verify_intern(bundle)
    def test_no_runtime_prototype_imports(self):
        for p in (ROOT/'strategy_factory').rglob('*.py'):self.assertNotIn('offline_scale_prototypes',p.read_text(encoding='utf8'))


class EvidenceDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cost=json.loads((ROOT/'docs/SF_O12_6F_COST.json').read_text());cls.inventory=json.loads((ROOT/'docs/SF_O12_6F_INVENTORY.json').read_text())
    def test_generated_registry_exact(self):self.assertEqual(self.inventory['indicators'],lib.registry())
    def test_public_private_counts(self):self.assertEqual(self.inventory['indicators']['counts'],{'public':53,'private':30})
    def test_generated_catalogues_exact(self):
        for name,entry in self.inventory['catalogues'].items():self.assertEqual(entry,getattr(lib,name+'_registry')())
    def test_inventory_source_fingerprints(self):
        for name,digest in self.inventory['source_sha256_lf'].items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest)
    def test_all28_verified_replayed(self):
        cases=json.loads((ROOT/'docs/SF_O12_6F_CASES.json').read_text());self.assertEqual(set(cases),set(map(str,range(1,29))))
        for item in cases.values():self.assertEqual(item['status'],'functional_approved');self.assertTrue(item['verification']);self.assertGreaterEqual(item['replay_seconds'],0)
    def test_selective_f3_blockers(self):
        historical=self.cost['historical'];self.assertEqual(len(historical['F3_all_ten_frozen_reference']),10)
        for name in ('F3_A_5000','F3_Ichimoku_5000'):self.assertEqual(historical[name]['outcome'],'blocked_by_capacity')
    def test_a1211_canonicalization(self):
        a=self.cost['historical']['A_canonical_2000'];self.assertEqual(a['effective_queries'],1211);self.assertEqual(a['metrics']['temporal_key_hash_bytes'],1047916);self.assertEqual(a['reason'],'absolute canonicalization byte budget')
    def test_ichimoku_capacity_decomposition(self):
        x=self.cost['performance']['2000']['ichimoku_multiple_buffers'];p=x['partial'];self.assertEqual(x['outcome'],'blocked_by_capacity');self.assertEqual(p['temporal_proofs'],0)
        total=p['planned_vector_cells']+p['source_proofs']+p['buffer_proofs']+p['memo_entries']+p['ast_fingerprints']+sum(p['context_components'].values())+p['capacity']['scratch']
        self.assertEqual(total,101966);self.assertEqual(total,p['capacity']['entries'])
    def test_progressive_numeric_scales(self):
        measured=self.cost['prototypes']['measured'];self.assertEqual(set(measured),{'600','2000','5000','10000','50000','100000'})
        for size,items in measured.items():
            for item in items.values():self.assertTrue(item['measured']);self.assertEqual(item['available_outputs'],int(size)-19)
    def test_static_not_canonical_execution(self):
        for size in ('10000','50000','100000'):
            self.assertEqual(self.cost['static_scale'][size]['mode'],'static_lower_bound');self.assertNotIn(size,self.cost['performance'])
    def test_precision_classification_honest(self):
        p=self.cost['prototypes']['precision'];self.assertEqual(p['EMA']['classification'],'exact');self.assertEqual(p['SMA_cancellation']['classification'],'divergent');self.assertEqual(p['float_seed']['classification'],'divergent')
    def test_sharing_sizes_and_static1000(self):
        s=self.cost['sharing'];self.assertEqual(set(s),{'1','10','32','100','1000'});self.assertEqual(s['1000']['mode'],'static_projection');self.assertEqual(s['100']['declared_dependencies'],400);self.assertEqual(s['100']['unique_dependencies'],11)
    def test_shared_single_has_overhead(self):self.assertLess(self.cost['sharing']['1']['serialized_saving_ratio'],0)
    def test_incompatible_keys_not_shared(self):
        base=dict(instrument='PETR4',timeframe='M5',dataset='r1',calendar='r1',formula='EMA',version='v1',parameters={'p':20},provenance='real',availability='closed',origin='start',warmup=20)
        for key in base:
            changed=dict(base);changed[key]='changed';self.assertEqual(len(proto.intern([base,changed])['records']),2)
    def test_budgets_unchanged(self):
        from strategy_factory import admission_budget as budget,composition_graph as graph,expressions_v3 as expr
        self.assertEqual(expr.MAX_EVALUATION_WORK,2000000);self.assertEqual(graph.MAX_VECTOR_CELLS,100000);self.assertEqual(graph.ESTIMATED_CELL_BYTES,512);self.assertEqual(budget.MAX_HASH_BYTES,1048576);self.assertEqual(budget.MAX_HASH_VALUE_BYTES,131072)
    def test_no_native_runtime_changes(self):
        from historical_document_boundary import exclude_authorized_document
        changed=subprocess.check_output(['git','diff','3f662dc','--name-only','--diff-filter=MDR'],cwd=ROOT,text=True).splitlines()
        changed=exclude_authorized_document(changed,ROOT)
        self.assertFalse(set(changed)-{'.gitignore','docs/SF_SUCCESSOR_PLAN.md','tests/test_selections.py'})
    def test_authorization_complete(self):
        text=(ROOT/'docs/SF_O12_6F_AUTHORIZATION.md').read_text(encoding='utf8');self.assertIn('### 33.',text);self.assertIn('### 1.',text);self.assertGreater(len(text),20000)
    def test_historical_and_roadmap_prefix(self):
        from test_indicator_library import history_integrity
        self.assertEqual(history_integrity(),201)
        before=subprocess.check_output(['git','show','3f662dc:docs/SF_SUCCESSOR_PLAN.md'],cwd=ROOT).replace(b'\r\n',b'\n');self.assertTrue((ROOT/'docs/SF_SUCCESSOR_PLAN.md').read_bytes().replace(b'\r\n',b'\n').startswith(before))

if __name__=='__main__':unittest.main()
