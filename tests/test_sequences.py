"""A--BA boolean acceptance, frozen-oracle examples and bounded aggregation tests."""
from sequence_fixtures import *
from pathlib import Path
from dataclasses import replace
import unittest,json,hashlib
from unittest.mock import patch
from strategy_factory import expressions_v4 as errors,library_plan_v5 as plan,sequence_types as types
from strategy_factory.research.sequence_runtime import verify_bundle,replay_bundle,SequenceProof
from test_indicator_library import history_integrity
ROOT=Path(__file__).resolve().parents[1]

class SequenceAcceptance(unittest.TestCase):
    def check(self,kind,values,n,expected):
        result=run(seq(kind,n=n),values);self.assertEqual(result.status,'available',result.snapshot.unavailable);self.assertEqual(result.value,expected);verify_bundle(result.snapshot);return result
    def unavailable(self,kind='count_true',n=3,values=None,drop=(1,2)):
        ds,at=vector(values or [True,False,True],drop=drop);result=run(seq(kind,n=n),ds=ds,at=at);self.assertEqual(result.status,'unavailable');verify_bundle(result.snapshot);return result
    def reject(self,expr,nodes=None):
        ds,at=vector([True]*4)
        with self.assertRaises((ValueError,errors.InvalidDocument)):lib.compile_graph(lib.request(document(ds.calendar,expr,nodes),profile='composition_offline'))
    def test_A_all_true(self):self.check('consecutive_true',[True]*3,3,True)
    def test_B_interrupted(self):self.check('consecutive_true',[True,False,True],3,False)
    def test_C_single(self):self.check('all_true',[False,True],1,True)
    def test_D_anchor(self):self.check('consecutive_true',[True,True,False],3,False)
    def test_E_longer_run(self):self.check('consecutive_true',[True]*6,3,True)
    def test_F_alias(self):
        expr=h.op('eq',seq('consecutive_true'),seq('all_true'));result=run(expr,[True]*3)
        self.assertTrue(result.value);self.assertEqual(result.snapshot.temporal_queries,1);self.assertGreater(result.snapshot.temporal_shared,0)
    def test_G_zero_count(self):self.check('count_true',[False]*5,5,0)
    def test_H_partial_count(self):self.check('count_true',[True,False,True,True,False],5,3)
    def test_I_full_count(self):self.check('count_true',[True]*5,5,5)
    def test_J_integer_parameter(self):
        ds,at=vector([True,False,True]);doc=document(ds.calendar,h.op('ge',seq('count_true'),dict(kind='parameter',name='threshold')));doc['parameters']={'threshold':h.integer(2,[1,2,3])}
        self.assertTrue(lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True).value)
    def test_K_any_positive(self):self.check('any_true',[False,False,True,False],4,True)
    def test_L_any_negative(self):self.check('any_true',[False]*4,4,False)
    def test_M_any_count_equivalence(self):
        for values in ([False]*5,[True]*5,[True,False,True,False,False]):
            self.assertTrue(run(h.op('eq',seq('any_true',n=5),h.op('gt',seq('count_true',n=5),h.c(0,'integer'))),values).value)
    def test_N_event_anchor(self):self.check('bars_since',[False,False,True],2,0)
    def test_O_event_previous(self):self.check('bars_since',[False,True,False],2,1)
    def test_P_distant(self):self.check('bars_since',[True,False,False,False],3,3)
    def test_Q_multiple(self):self.check('bars_since',[True,True,False,False],3,2)
    def test_R_inclusive(self):self.check('bars_since',[True]+[False]*10,10,10)
    def test_S_no_occurrence(self):
        result=run(seq('bars_since',n=3),[False]*4);self.assertEqual(result.status,'unavailable');self.assertIsNone(result.value);self.assertEqual(result.snapshot.temporal_proofs[0].reason,'no_occurrence_in_window');verify_bundle(result.snapshot)
    def test_T_insufficient(self):self.unavailable('bars_since',n=5,drop=None)
    def test_U_gap_before_older_event(self):self.unavailable('bars_since',n=2,values=[True,False,False])
    def test_V_persistence_vs_event(self):
        # Close crosses a constant15 once; persistence remains true at all subsequent anchors.
        values=[False,True,True,True]
        self.check('bars_since',values,2,0)
        result=run(seq('bars_since',temporal('cross_above',h.ref(),other=h.c(15,'price','PETR4')),2),values);self.assertEqual(result.value,2)
    def test_W_missing_not_false(self):
        result=self.unavailable(values=[False,True,True]);rows=result.snapshot.boolean_observations;self.assertTrue(any(o.value is False for o in rows));self.assertTrue(any(o.value is None and o.reason for o in rows))
    def test_X_missing_count(self):self.unavailable('count_true')
    def test_Y_missing_all(self):self.unavailable('all_true')
    def test_Z_missing_any(self):self.unavailable('any_true')
    def test_AA_missing_bars(self):self.unavailable('bars_since',n=2,values=[False,False,True])
    def test_AB_no_silent_substitution(self):self.unavailable('consecutive_true',values=[False,True,False])
    def test_AC_logic(self):
        b=condition();expr=h.op('and',b,h.op('or',b,dict(kind='not',arg=b)))
        self.assertEqual(run(seq('count_true',expr,4),[False,True,False,True]).value,2)
    def test_AD_cross_sequence(self):
        result=run(seq('count_true',temporal('cross_above',h.ref(),other=h.c(15,'price','PETR4')),4),[False,True,False,True,True]);self.assertEqual(result.value,2)
    def test_AE_rising_falling_sequence(self):
        ds,at=a.vector([1,2,3,2,1]);expr=seq('count_true',h.op('or',temporal('rising',n=1),temporal('falling',n=1)),4)
        self.assertEqual(run(expr,ds=ds,at=at).value,4)
    def test_AF_compound_indicator(self):
        ds,at=a.vector([10,12,14,16,18,20]);nodes={'source':c.numeric(),'dema':r.indicator('DEMA',dict(period=2),[r.inp('source')])}
        result=run(seq('all_true',h.op('gt',c.series('dema'),h.c(0,'price','PETR4')),3),ds=ds,at=at,nodes=nodes);self.assertTrue(result.value)
    def test_AG_nested(self):
        self.assertEqual(run(seq('count_true',seq('consecutive_true',n=3),4),[False,True,True,True,True,True]).value,3)
        self.assertTrue(run(seq('consecutive_true',h.op('ge',seq('count_true',n=3),h.c(2,'integer')),3),[True,True,False,True,True]).value)
    def test_AH_offset(self):self.assertEqual(run(temporal('at_offset',seq('count_true',n=3),2),[True,True,True,False,False]).value,3)
    def test_AI_domain(self):
        ds,at=vector([True]*5);doc=document(ds.calendar,seq('all_true',n={'parameter':'n'}));doc['parameters']={'n':h.integer(2,[2,5])};env=lib.request(doc,profile='composition_offline')
        self.assertTrue(lib.evaluate(env,ds,at,opt_in=True).value);self.assertEqual(plan.temporal_requirements(env)['variants'][0]['operators'][0]['maximum_path_observations'],5)
    def test_AJ_mtf(self):
        from strategy_factory import expressions_v4 as old
        ds,at,meta=fixture();expr=seq('count_true',h.op('gt',h.ref(),h.ref(tf='H1')),5);result=run(expr,ds=ds,at=at)
        records=sorted(result.snapshot.boolean_observations,key=lambda o:o.reference);expected=[]
        for row in records:
            x=old.evaluate(h.doc(h.ref(),ds.calendar),ds,row.reference,opt_in=True).value;y=old.evaluate(h.doc(h.ref(tf='H1'),ds.calendar),ds,row.reference,opt_in=True).value;expected.append(x>y)
        self.assertEqual(result.value,sum(expected));self.assertEqual([o.value for o in records],expected)
        hourly=run(seq('count_true',h.op('gt',h.ref(),h.ref(tf='H1')),5,tf='H1'),ds=ds,at=at)
        self.assertNotEqual(result.type.observation_context,hourly.type.observation_context)
    def test_AK_multi_origins(self):
        import test_volume_indicators as v
        ds,at,_=v.datasets();doc=adopt(integrated.multisource(ds.calendar));doc['expression']=seq('count_true',doc['expression'],3)
        result=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);self.assertEqual(result.status,'available');self.assertGreaterEqual(len(result.type.origins),2);self.assertIsNone(result.type.volume)
        self.assertGreaterEqual(len(result.snapshot.boolean_definitions[0].provenance),2);verify_bundle(result.snapshot)
    def test_AL_session_continuity(self):self.check('all_true',[True]*25,3,True)
    def test_AM_overnight(self):
        _,datasets=h.fixtures();ds=datasets['overnight'];result=run(seq('all_true',h.op('gt',h.ref(),h.c(0,'price','PETR4')),12),ds=ds,at=ds.until.isoformat());self.assertTrue(result.value)
    def test_AN_future_invariance(self):
        ds,at=vector([True,False,True]);future,_=vector([True,False,True,False]);expr=seq('count_true');x=run(expr,ds=ds,at=at);y=run(expr,ds=future,at=at)
        self.assertEqual(x.snapshot.boolean_observations,y.snapshot.boolean_observations);self.assertEqual(x.snapshot.temporal_proofs,y.snapshot.temporal_proofs)
    def test_AO_queries_reused(self):
        result=run(h.op('and',h.op('ge',seq('count_true'),h.c(1,'integer')),seq('any_true')),[True,False,True]);self.assertTrue(result.value)
        self.assertEqual(len(result.snapshot.boolean_observations),3);self.assertEqual(len(result.snapshot.boolean_definitions),1)
    def test_AP_proofs_resolve(self):
        ds,at=vector([True,False,True]);result=run(seq('count_true'),ds=ds,at=at);self.assertEqual(verify_bundle(result.snapshot)['observations'],3);self.assertTrue(replay_bundle(result.snapshot,ds))
        altered=replace(result.snapshot.boolean_observations[0],value=not result.snapshot.boolean_observations[0].value)
        with self.assertRaises(ValueError):verify_bundle(replace(result.snapshot,boolean_observations=(altered,)+result.snapshot.boolean_observations[1:]))
    def test_AQ_identity(self):
        ds,at=vector([True]*5);doc=document(ds.calendar,seq('all_true',n={'parameter':'n'}));doc['parameters']={'n':h.integer(2,[2,3])};x=lib.identities(lib.request(doc,profile='composition_offline'));doc['parameters']['n']['value']=3;y=lib.identities(lib.request(doc,profile='composition_offline'))
        self.assertEqual(x['structure'],y['structure']);self.assertNotEqual(x['assignment'],y['assignment']);self.assertNotEqual(x['expression'],y['expression'])
    def test_AR_window_bound(self):self.reject(seq('all_true',n=65));self.reject(seq('bars_since',n=256))
    def test_AS_expansion(self):self.reject(seq('count_true',seq('all_true',n=64),64))
    def test_AT_memory(self):
        with patch('strategy_factory.library_executor_v5.MAX_VECTOR_CELLS',1):
            with self.assertRaises(errors.EvaluationLimitError):run(seq('all_true'),[True]*3)
    def test_AU_canonicalization(self):
        with patch('strategy_factory.research.sequence_runtime.SequenceRuntime.bounded_hash',side_effect=errors.EvaluationLimitError('canonicalization budget')):
            with self.assertRaises(errors.EvaluationLimitError):run(seq('all_true'),[True]*3)
    def test_AV_adversarial(self):
        for n in (0,-1,1.5,True):self.reject(seq('all_true',n=n))
        self.reject(seq('all_true',h.ref()));bad=seq('all_true');bad['availability']='ignore_missing';self.reject(bad)
    def test_AW_frozen(self):
        report=json.loads((ROOT/'docs/SF_O12_6A_VALIDATION.json').read_text(encoding='utf8'))
        for n,sha in report['source_sha256_lf'].items():self.assertEqual(hashlib.sha256((ROOT/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),sha,n)
    def test_AX_previous585(self):self.assertEqual(json.loads((ROOT/'docs/SF_O12_6A_VALIDATION.json').read_text(encoding='utf8'))['distinct_tests'],585)
    def test_AY_history(self):self.assertEqual(history_integrity(),201)
    def test_AZ_setup(self):self.assertIn('SF-O12.6B',(ROOT/'docs/SF_SUCCESSOR_PLAN.md').read_text(encoding='utf8'))
    def test_BA_no_structures(self):self.assertFalse({'pivot','fractal','support','resistance'} & set(lib.sequence_registry()['operators']))

class SequenceAdversarial(unittest.TestCase):
    reject=SequenceAcceptance.reject
    def test_no_boolean_numeric_source(self):self.reject(c.series('b','value'),{'b':c.numeric(seq('count_true'))})
    def test_no_boolean_coercion(self):self.reject(seq('count_true',h.c(1,'integer')))
    def test_closed_only(self):self.reject(seq('all_true',h.op('gt',h.ref(mode='forming',shift=0),h.c(0,'price','PETR4'))))
    def test_complete_parameter_domain(self):
        ds,at=vector([True]*4);doc=document(ds.calendar,seq('count_true',n={'parameter':'n'}));doc['parameters']={'n':h.integer(2,[2,65])}
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_distinct_public_alias_identity(self):
        ds,at=vector([True]*3);ids=[lib.identities(lib.request(document(ds.calendar,seq(k)),profile='composition_offline')) for k in ('all_true','consecutive_true')];self.assertNotEqual(ids[0]['expression'],ids[1]['expression'])
    def test_offset_count_not_interchangeable(self):self.reject(h.op('eq',seq('count_true'),seq('bars_since')))
    def test_count_not_financial_quantity(self):self.reject(h.op('mul',seq('count_true'),h.ref()))
    def test_no_count_percent_conversion(self):self.reject(dict(kind='convert',arg=seq('count_true'),to='percent'))
    def test_no_cross_context_counts(self):self.reject(h.op('eq',seq('count_true'),seq('count_true',tf='H1')))
    def test_combined_depth(self):self.reject(seq('all_true',seq('all_true',seq('all_true',seq('all_true')))))
    def test_combined_queries(self):
        with patch.object(contract,'MAX_QUERIES',2):
            with self.assertRaises(errors.EvaluationLimitError):run(seq('all_true'),[True]*3)
    def test_work(self):
        ds,at=vector([True]*3)
        with self.assertRaises(errors.EvaluationLimitError):lib.evaluate(lib.request(document(ds.calendar,seq('all_true')),profile='composition_offline'),ds,at,opt_in=True,max_work=1)
    def test_no_global_cache(self):self.assertEqual(run(seq('count_true'),[True]*3).value,3);self.assertEqual(run(seq('count_true'),[False]*3).value,0)
    def test_strict_bars_even_anchor_true(self):SequenceAcceptance.unavailable(self,'bars_since',n=2,values=[False,False,True])
    def test_duplicate_windows_all_any(self):
        result=run(h.op('and',seq('all_true'),seq('any_true')),[True]*3);self.assertEqual(len(result.snapshot.boolean_observations),3);self.assertEqual(len(result.snapshot.temporal_proofs),2)
    def test_incremental_direct_reference(self):
        # Nested queries request consecutive anchors; compare with independent list slicing.
        import random
        rng=random.Random(1256)
        for _ in range(8):
            values=[bool(rng.getrandbits(1)) for _ in range(20)]
            inner=seq('count_true',n=5);expr=seq('count_true',h.op('ge',inner,h.c(3,'integer')),10)
            expected=sum(sum(values[i-4:i+1])>=3 for i in range(10,20))
            result=run(expr,values);self.assertEqual(result.value,expected);verify_bundle(result.snapshot)
    def test_missing_incremental(self):
        ds,at=vector([True]*15,drop=(6,2));result=run(seq('count_true',seq('all_true',n=3),10),ds=ds,at=at);self.assertEqual(result.status,'unavailable');verify_bundle(result.snapshot)
    def test_dst_existing_calendar(self):
        _,datasets=h.fixtures()
        for name in ('dst_spring','dst_fall'):
            ds=datasets[name];self.assertTrue(run(seq('all_true',h.op('gt',h.ref(),h.c(0,'price','PETR4')),25),ds=ds,at=ds.until.isoformat()).value)
    def test_required_generic_examples(self):
        from strategy_factory import indicator_library_v4 as old
        from datetime import datetime
        ds,at,meta=fixture()
        for name,doc in required(ds,meta).items():
            with self.subTest(example=name):
                # Sequence operand is evaluated independently using the frozen A facade.
                root=doc['expression'];node=root['args'][0] if root['kind']=='ge' else root
                envelope=lib.request(doc,profile='composition_offline');result=lib.evaluate(envelope,ds,at,opt_in=True);verify_bundle(result.snapshot)
                records=sorted(result.snapshot.boolean_observations,key=lambda o:o.reference);values=[]
                for record in records:
                    oracle=deepcopy(doc);oracle.update(version='sf-expression-12',types='sf-types-5',evaluation='strict_temporal_snapshot');oracle['expression']=node['arg']
                    point=old.evaluate(old.request(oracle,profile='composition_offline'),ds,record.reference,opt_in=True);self.assertEqual(point.status,'available');values.append(point.value)
                if node['kind']=='bars_since':
                    distance=next((i for i,v in enumerate(reversed(values)) if v),None)
                    self.assertEqual(result.value,distance);self.assertEqual(result.status,'unavailable' if distance is None else 'available')
                elif node['kind']=='count_true':self.assertEqual(result.value,sum(values)>=3)
                elif node['kind']=='any_true':self.assertEqual(result.value,any(values))
                else:self.assertEqual(result.value,all(values))

    def test_incremental_telemetry(self):
        from strategy_factory import library_executor_v5 as executor
        ds,at=vector([True,False]*10);expr=seq('count_true',h.op('ge',seq('count_true',n=5),h.c(3,'integer')),10)
        env=lib.request(document(ds.calendar,expr),profile='composition_offline');metrics={};graph=lib.compile_graph(env)
        result=executor._execute(graph,ds,at,opt_in=True,metrics=metrics)
        self.assertEqual(result.value,5);self.assertGreaterEqual(metrics['incremental_updates'],9);self.assertGreater(metrics['boolean_observation_reuses'],0)
        self.assertEqual(len(result.snapshot.boolean_observations),24)
    def test_mtf_ema_h1_oracle(self):
        from strategy_factory import expressions_v4 as old
        ds,at,meta=fixture();nodes={'h1':c.numeric(h.ref(tf='H1'),tf='H1'),'ema':dict(r.indicator('EMA',dict(period=20),[r.inp('h1')]),timeframe='H1')}
        result=run(seq('count_true',h.op('gt',h.ref(),c.series('ema')),5),ds=ds,at=at,nodes=nodes);rows=sorted(result.snapshot.boolean_observations,key=lambda o:o.reference);hs=[];expected=[]
        for row in rows:
            ema=old.evaluate(h.doc(h.ind('EMA',20,tf='H1'),ds.calendar),ds,row.reference,opt_in=True).value
            close=old.evaluate(h.doc(h.ref(),ds.calendar),ds,row.reference,opt_in=True).value;hs.append(ema);expected.append(close>ema)
        self.assertEqual(result.value,sum(expected));self.assertEqual([o.value for o in rows],expected);self.assertEqual(len(set(hs[:-1])),1);self.assertNotEqual(hs[-1],hs[-2])
    def test_scheduled_weekend_holiday_pause(self):
        from datetime import datetime,timedelta,timezone
        from strategy_factory.research.trading_calendar import TradingCalendar
        from strategy_factory.research.causal_dataset import CausalDataset
        from strategy_factory.research.calendar_series import CalendarDataset
        for name,first,until,segments,holidays in [
            ('weekend','2026-01-09','2026-01-13',[h.segment('09:00','09:10')],[]),
            ('holiday','2026-01-09','2026-01-14',[h.segment('09:00','09:10')],['2026-01-12']),
            ('pause','2026-01-05','2026-01-06',[h.segment('09:00','09:10'),h.segment('09:20','09:30')],[])]:
            doc=h.calendar_doc(name,first,until,[dict(id='main',segments=segments)]);doc['holidays']=holidays;cal=TradingCalendar(doc)
            slots=cal.slots('M5',horizon=datetime.fromisoformat(until).replace(tzinfo=timezone.utc));raw=[]
            selected=slots[:3]
            for slot in selected:
                for minute in range(5):raw.append(dict(time=(slot.start+timedelta(minutes=minute)).isoformat(),open=20,high=21,low=19,close=20,tick_volume=1,volume=1,spread=0))
            ds=CalendarDataset(CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=raw),timezone_label='UTC',availability='synthetic_nominal_close'),cal,coverage_from=selected[0].start.isoformat(),coverage_until=selected[-1].end.isoformat())
            result=run(seq('all_true',n=2),ds=ds,at=ds.until.isoformat());self.assertTrue(result.value,name)
            rows=sorted(result.snapshot.boolean_observations,key=lambda o:o.reference);self.assertGreater(datetime.fromisoformat(rows[-1].reference)-datetime.fromisoformat(rows[0].reference),timedelta(minutes=5))
    def test_graph_binding_tamper(self):
        ds,at=vector([True]*3);result=run(seq('all_true'),ds=ds,at=at);bad=deepcopy(result.snapshot.boolean_graph);bad['expression']['period']=2
        with self.assertRaises(ValueError):verify_bundle(replace(result.snapshot,boolean_graph=bad))
    def test_no_count_as_scalar(self):self.reject(h.op('ge',seq('count_true'),h.c(2)))
    def test_bars_zero_rejected(self):self.reject(seq('bars_since',n=0))
    def test_unknown_formula(self):
        node=seq('all_true');node['formula']='unknown';self.reject(node)
    def test_oversized_plain_document(self):
        with self.assertRaises(ValueError):lib.request({'x':'x'*65537},profile='composition_offline')
    def test_missing_references_detected(self):
        ds,at=vector([True]*3);snap=run(seq('all_true'),ds=ds,at=at).snapshot
        with self.assertRaises((ValueError,KeyError)):verify_bundle(replace(snap,boolean_observations=snap.boolean_observations[:-1]))
    def test_count_offset_metadata_preserved(self):
        result=run(temporal('at_offset',seq('count_true'),1),[True]*4);self.assertEqual(result.type.observation_context[-1],'count')
    def test_bounded_search_no_older_event(self):
        result=run(seq('bars_since',n=2),[True,False,False,False]);self.assertEqual(result.status,'unavailable');self.assertEqual(result.snapshot.temporal_proofs[0].reason,'no_occurrence_in_window')
    def test_bars_does_not_count_new_events(self):
        result=run(seq('count_true',n=5),[True]*5);self.assertEqual(result.value,5)
    def test_changed_boolean_composition(self):
        expr=seq('count_true',temporal('changed',condition(),1),4);self.assertEqual(run(expr,[False,True,True,False,True]).value,3)
    def test_all_missing_operand_branch_strict(self):
        ds,at=vector([True,True,True],drop=(1,1));expr=seq('any_true',h.op('or',h.c(True,'boolean'),condition()),3)
        self.assertEqual(run(expr,ds=ds,at=at).status,'unavailable')

if __name__=='__main__':unittest.main()
