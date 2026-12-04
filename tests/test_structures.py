"""Structural acceptance A--BT and separately named adversarial regression cases."""
from structural_fixtures import *
from dataclasses import replace
from pathlib import Path
from datetime import datetime,timedelta
from unittest.mock import patch
import unittest,json,hashlib
from strategy_factory import expressions_v4 as errors,library_plan_v6 as plan,structural_types as types
from strategy_factory.research.structural_runtime import verify_bundle,replay_bundle,StructuralProof
from test_indicator_library import history_integrity
ROOT=Path(__file__).resolve().parents[1]
class StructuralAcceptance(unittest.TestCase):
    def event(self,values,side='high',l=2,r=2,fractal=False):
        result=run(pivot(side,h.ref(),l,r,fractal=fractal),values);verify_bundle(result.snapshot);return result
    def ref(self,values=UP,side='high',order=1,lookback=10):
        result=run(nth(side,order,lookback,arg=h.ref()),values);verify_bundle(result.snapshot);return result
    def reject(self,expr,nodes=None):
        ds,at=vector(UP)
        with self.assertRaises((ValueError,errors.InvalidDocument)):lib.compile_graph(lib.request(document(ds.calendar,expr,nodes),profile='composition_offline'))
    def test_A_pivot_high(self):self.assertTrue(self.event([1,2,5,3,2]).value)
    def test_B_pivot_low(self):self.assertTrue(self.event([5,4,1,3,4],'low').value)
    def test_C_asymmetric(self):self.assertTrue(self.event([1,2,3,5,4],l=3,r=1).value);self.assertTrue(self.event([1,8,7,6,5,4,3,2,1],l=1,r=7).value)
    def test_D_left_tie(self):self.assertFalse(self.event([5,2,5,3,2]).value)
    def test_E_right_tie(self):self.assertFalse(self.event([1,2,5,5,2]).value)
    def test_F_plateau(self):self.assertFalse(self.event([1,5,5,5,2]).value)
    def test_G_constant(self):self.assertFalse(self.event([2]*5).value)
    def test_H_fractal_high(self):self.assertTrue(self.event([1,2,5,3,2],fractal=True).value)
    def test_I_fractal_low(self):self.assertTrue(self.event([5,4,1,3,4],'low',fractal=True).value)
    def test_J_alias(self):
        expr=h.op('eq',pivot(arg=h.ref()),pivot(arg=h.ref(),fractal=True));result=run(expr,[1,2,5,3,2]);self.assertTrue(result.value);self.assertEqual(len(result.snapshot.confirmed_structures),1);self.assertEqual(result.snapshot.temporal_queries,1)
    def test_K_origin_confirmation(self):
        point=self.event([1,2,5,3,2]).snapshot.confirmed_structures[0];self.assertEqual(point.confirmation_ordinal-point.origin_ordinal,2);self.assertNotEqual(point.origin,point.confirmation);self.assertEqual(point.available_at,point.confirmation)
    def test_L_pending(self):
        result=run(origin(0,pivot(arg=h.ref())),[1,2,5]);self.assertEqual(result.status,'unavailable');self.assertEqual(result.snapshot.temporal_proofs[0].reason,'structure_not_yet_confirmed')
    def test_M_confirmation_event(self):
        ds,at=vector([1,2,5,3,2]);before=(datetime.fromisoformat(at)-timedelta(microseconds=1)).isoformat();expr=pivot(arg=h.ref());self.assertNotEqual(run(expr,ds=ds,at=before).value,True);self.assertTrue(run(expr,ds=ds,at=at).value)
    def test_N_persistence(self):
        self.assertEqual(self.ref([1,2,5,3,2,1],lookback=2).value,5);self.assertFalse(self.event([1,2,5,3,2,1]).value)
    def test_O_no_backfill(self):
        ds,at=vector([1,2,5,3,2]);when=(datetime.fromisoformat(at)-timedelta(minutes=10)).isoformat();result=run(origin(0,pivot(arg=h.ref())),ds=ds,at=when);self.assertEqual(result.status,'unavailable');self.assertFalse(result.snapshot.confirmed_structures)
    def test_P_future_invariance(self):
        ds,at=vector(UP);future,_=vector(UP+[20,30,20]);expr=nth(arg=h.ref());a1=run(expr,ds=ds,at=at);a2=run(expr,ds=future,at=at);self.assertEqual(a1.snapshot.confirmed_structures,a2.snapshot.confirmed_structures);self.assertEqual(a1.snapshot.temporal_proofs,a2.snapshot.temporal_proofs)
    def test_Q_gap(self):
        ds,at=vector([1,2,5,3,2],drop=(3,2));result=run(pivot(arg=h.ref()),ds=ds,at=at);self.assertEqual(result.status,'unavailable');self.assertFalse(result.snapshot.confirmed_structures);verify_bundle(result.snapshot)
    def test_R_last_high(self):self.assertEqual(self.ref().value,22)
    def test_S_previous_high(self):self.assertEqual(self.ref(order=2).value,20)
    def test_T_last_low(self):self.assertEqual(self.ref(side='low').value,13)
    def test_U_previous_low(self):self.assertEqual(self.ref(side='low',order=2).value,12)
    def test_V_nth(self):self.assertEqual(self.ref(order=3).value,18)
    def test_W_absent(self):
        result=self.ref([2]*15);self.assertEqual(result.status,'unavailable');self.assertEqual(next(p.reason for p in result.snapshot.temporal_proofs if isinstance(p,StructuralProof) and p.kind=='confirmed_pivot'), 'no_confirmed_structure_in_window')
    def test_X_insufficient(self):self.assertEqual(self.ref(UP[:4],lookback=10).status,'unavailable')
    def test_Y_bounded(self):self.assertEqual(self.ref([1,5,2,3,4,5],lookback=1).status,'unavailable')
    def test_Z_higher_high(self):self.assertTrue(run(trend(),UP).value)
    def test_AA_higher_low(self):self.assertTrue(run(trend('low'),UP).value)
    def test_AB_lower_high(self):self.assertTrue(run(trend('high','lt'),DOWN).value)
    def test_AC_lower_low(self):self.assertTrue(run(trend('low','lt'),DOWN).value)
    def test_AD_equal(self):self.assertFalse(run(trend(lookback=4),[1,5,1,5,1,5,1]).value)
    def test_AE_ascending(self):self.assertTrue(run(h.op('and',trend(),trend('low')),UP).value)
    def test_AF_descending(self):self.assertTrue(run(h.op('and',trend('high','lt'),trend('low','lt')),DOWN).value)
    def test_AG_event_persistence(self):
        values=UP+[15];self.assertTrue(run(trend(),values).value);self.assertFalse(run(pivot(l=1,r=1),values).value)
    def test_AH_support(self):self.assertEqual(run(nth('low'),UP).type.kind,'price')
    def test_AI_resistance(self):self.assertEqual(run(nth(),UP).type.kind,'price')
    def test_AJ_existing_extreme(self):self.assertEqual(run(h.query('highest',h.ref(),3),UP).value,max(UP[-3:]))
    def test_AK_line(self):
        x=nth(order=2,arg=h.ref());y=nth(arg=h.ref());result=run(line(x,y),UP);self.assertEqual(result.value,23);verify_bundle(result.snapshot)
    def test_AL_line_before_confirmation(self):
        x=origin(4,pivot(l=1,r=1,arg=h.ref()));y=origin(0,pivot(l=1,r=1,arg=h.ref()));self.assertEqual(run(line(x,y),UP).status,'unavailable')
    def test_AM_line_unit(self):
        result=run(line(nth(order=2,arg=h.ref()),nth(arg=h.ref()),output='slope'),UP);self.assertEqual(result.value,1);self.assertEqual(result.type.kind,'price_per_bar');self.assertEqual(result.type.rate_context,('PETR4','M5'))
    def test_AN_explicit_axis(self):
        expr=line(nth(order=2),nth());expr['axis']='seconds';self.reject(expr)
    def test_AO_coincident(self):self.reject(line(nth(),nth()))
    def test_AP_half(self):self.assertEqual(run(level(h.ref('low'),h.ref('high'),'0.5'),[10]).value,Decimal('10.75'))
    def test_AQ_three_quarters(self):self.assertEqual(run(level(h.ref('low'),h.ref('high'),'0.75'),[10]).value,Decimal('11.375'))
    def test_AR_directions(self):
        self.assertEqual(run(level(h.ref('low'),h.ref('high'),'0.25'),[10]).value,Decimal('10.125'));self.assertEqual(run(level(h.ref('high'),h.ref('low'),'0.25'),[10]).value,Decimal('11.375'))
    def test_AS_amplitude_projection(self):self.assertEqual(run(projection(h.ref(),h.ref('range'),2),[10]).value,15)
    def test_AT_structural_projection(self):self.assertEqual(run(projection(nth('high',arg=h.ref()),h.op('sub',nth('high',arg=h.ref()),nth('low',arg=h.ref())),2),UP).value,40)
    def test_AU_parameters(self):
        ds,at=vector(UP);expr=nth(arg=h.ref(),l={'parameter':'left'});doc=document(ds.calendar,expr);doc['parameters']={'left':h.integer(1,[1,2,5])};env=lib.request(doc,profile='composition_offline');self.assertEqual(lib.evaluate(env,ds,at,opt_in=True).value,22)
    def test_AV_indicator(self):
        ds,at=vector(UP);nodes={'source':c.numeric(),'sma':r.indicator('SMA',dict(period=2),[r.inp('source')])};result=run(pivot(arg=c.series('sma'),l=1,r=1),ds=ds,at=at,nodes=nodes);self.assertEqual(result.status,'available');verify_bundle(result.snapshot)
    def test_AW_composite(self):
        ds,at=vector(UP);nodes={'source':c.numeric(),'dema':r.indicator('DEMA',dict(period=2),[r.inp('source')])};result=run(pivot(arg=c.series('dema'),l=1,r=1),ds=ds,at=at,nodes=nodes);self.assertEqual(result.status,'available');verify_bundle(result.snapshot)
    def test_AX_mtf(self):
        from strategy_factory import expressions_v4 as old
        ds,at,meta=fixture();expr=nth(arg=h.ref('high',tf='H1'),l=1,r=2,lookback=5,tf='H1');result=run(expr,ds=ds,at=at)
        values=[old.evaluate(h.doc(h.ref('high',tf='H1',shift=i),ds.calendar),ds,at,opt_in=True).value for i in range(9,0,-1)]
        expected=events(values,1,2);self.assertEqual(result.value,expected[-1][2] if expected else None)
        self.assertEqual(len([p for p in result.snapshot.temporal_proofs if isinstance(p,StructuralProof) and p.kind=='pivot_high']),6)
        for point in result.snapshot.confirmed_structures:
            self.assertEqual(point.confirmation_ordinal-point.origin_ordinal,2);self.assertLessEqual(point.available_at,at.replace('Z','+00:00'))
        verify_bundle(result.snapshot)
    def test_AY_bars_since(self):self.assertEqual(run(seq('bars_since',pivot(l=1,r=1,arg=h.ref()),3),UP+[15]).value,1)
    def test_AZ_count_confirmation(self):self.assertEqual(run(seq('count_true',pivot(l=1,r=1,arg=h.ref()),4),UP).value,2)
    def test_BA_persistent_sequence(self):self.assertTrue(run(seq('consecutive_true',trend(lookback=8),2),UP+[15]).value)
    def test_BB_existing_cross(self):
        result=run(temporal('cross_above',h.ref(),other=nth(arg=h.ref(),lookback=8)),UP+[25]);self.assertTrue(result.value)
    def test_BC_provenance(self):
        import test_volume_indicators as v
        ds,at,_=v.datasets();doc=adopt(v.document('OBV',dict(origin=v.OBV_ORIGIN,**v.REAL),ds.calendar));doc['expression']=pivot(arg=doc['expression'],l=1,r=1)
        result=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);self.assertTrue(result.type.origins);self.assertTrue(result.snapshot.structural_sources[0].value_type['origins'])
    def test_BD_sessions(self):
        values=[10]*23+[12,15,11];result=self.event(values,l=1,r=1);self.assertTrue(result.value)
    def test_BE_overnight_dst(self):
        _,datasets=h.fixtures()
        for name in ('overnight','dst_spring','dst_fall'):
            ds=datasets[name];result=run(pivot(l=1,r=1,arg=h.ref()),ds=ds,at=ds.until.isoformat());self.assertEqual(result.status,'available');verify_bundle(result.snapshot)
    def test_BF_query_reuse(self):
        x=nth(arg=h.ref());result=run(h.op('eq',x,deepcopy(x)),UP);self.assertTrue(result.value);self.assertGreater(result.snapshot.temporal_shared,0)
    def test_BG_proof_sharing(self):
        result=run(h.op('gt',nth(arg=h.ref()),nth(order=2,arg=h.ref())),UP);self.assertTrue(result.value);self.assertEqual(len(result.snapshot.structural_observations),13);self.assertEqual(len(result.snapshot.structural_sources),1)
    def test_BH_integrity(self):
        result=self.event([1,2,5,3,2]);bad=replace(result.snapshot.confirmed_structures[0],value='999')
        with self.assertRaises(ValueError):verify_bundle(replace(result.snapshot,confirmed_structures=(bad,)))
    def test_BI_replay(self):
        ds,at=vector(UP);result=run(nth(arg=h.ref()),ds=ds,at=at);self.assertTrue(replay_bundle(result.snapshot,ds))
    def test_BJ_identity(self):
        ds,at=vector(UP);doc=document(ds.calendar,pivot(l={'parameter':'l'},r=1));doc['parameters']={'l':h.integer(1,[1,2])};x=lib.identities(lib.request(doc,profile='composition_offline'));doc['parameters']['l']['value']=2;y=lib.identities(lib.request(doc,profile='composition_offline'));self.assertEqual(x['structure'],y['structure']);self.assertNotEqual(x['assignment'],y['assignment'])
    def test_BK_structural_limits(self):self.reject(pivot(l=9));self.reject(nth(order=9));self.reject(nth(lookback=65))
    def test_BL_expansion(self):self.reject(seq('count_true',h.op('gt',nth(l=8,r=8,lookback=64),h.ref()),64))
    def test_BM_work_memory(self):
        ds,at=vector(UP);env=lib.request(document(ds.calendar,nth()),profile='composition_offline')
        with self.assertRaises(errors.EvaluationLimitError):lib.evaluate(env,ds,at,opt_in=True,max_work=1)
        with patch('strategy_factory.library_executor_v6.MAX_VECTOR_CELLS',1):
            with self.assertRaises(errors.EvaluationLimitError):lib.evaluate(env,ds,at,opt_in=True)
    def test_BN_canonicalization(self):
        with patch('strategy_factory.research.structural_runtime.StructuralRuntime.bounded_hash',side_effect=errors.EvaluationLimitError('canonicalization budget')):
            with self.assertRaises(errors.EvaluationLimitError):self.event([1,2,5,3,2])
    def test_BO_adversarial(self):
        for x in (0,-1,1.5,True):self.reject(pivot(l=x))
        self.reject(pivot(arg=h.c(True,'boolean')))
    def test_BP_frozen(self):
        report=json.loads((ROOT/'docs/SF_O12_6B_VALIDATION.json').read_text(encoding='utf8'))
        for n,d in report['source_sha256_lf'].items():self.assertEqual(hashlib.sha256((ROOT/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),d,n)
    def test_BQ_671(self):self.assertEqual(json.loads((ROOT/'docs/SF_O12_6B_VALIDATION.json').read_text(encoding='utf8'))['distinct_tests'],671)
    def test_BR_201(self):self.assertEqual(history_integrity(),201)
    def test_BS_setup(self):self.assertIn('SF-O12.6C',(ROOT/'docs/SF_SUCCESSOR_PLAN.md').read_text(encoding='utf8'))
    def test_BT_preparation(self):self.assertFalse({'touch','breakout','retest','rejection'} & set(lib.structural_registry()['operators']))

class StructuralAdversarial(unittest.TestCase):
    reject=StructuralAcceptance.reject
    def test_random_manual_oracle(self):
        import random
        rng=random.Random(1263)
        for _ in range(8):
            values=[rng.randint(5,20) for _ in range(30)]
            for side in ('high','low'):
                expected=events(values,2,3,side)
                result=run(pivot(side,h.ref(),2,3),values);self.assertEqual(result.value,any(e[0]==len(values)-1 for e in expected));verify_bundle(result.snapshot)
                for order in (1,2,3):
                    candidates=[e for e in expected if e[0]>=len(values)-1-20]
                    result=run(nth(side,order,20,arg=h.ref(),l=2,r=3),values)
                    self.assertEqual(result.value,candidates[-order][2] if len(candidates)>=order else None);verify_bundle(result.snapshot)
    def test_no_boolean_source(self):self.reject(pivot(arg=h.c(True,'boolean')))
    def test_no_count_source(self):self.reject(pivot(arg=seq('count_true')))
    def test_no_numeric_source_release(self):self.reject(c.series('s','value'),{'s':c.numeric(nth())})
    def test_no_forming(self):self.reject(pivot(arg=h.ref(mode='forming',shift=0)))
    def test_complete_left_domain(self):
        ds,at=vector(UP);doc=document(ds.calendar,pivot(l={'parameter':'l'}));doc['parameters']={'l':h.integer(1,[1,9])}
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_order_domain(self):
        ds,at=vector(UP);doc=document(ds.calendar,nth(order={'parameter':'n'}));doc['parameters']={'n':h.integer(1,[1,9])}
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_strict_search_even_recent_point(self):
        ds,at=vector(UP,drop=(4,2));result=run(nth(arg=h.ref(),lookback=10),ds=ds,at=at);self.assertEqual(result.status,'unavailable');verify_bundle(result.snapshot)
    def test_source_unit_rsi_not_price(self):
        ds,at=vector(UP);nodes={'source':c.numeric(),'rsi':r.indicator('RSI',dict(period=2),[r.inp('source')])};expr=h.op('gt',h.ref(),nth(arg=c.series('rsi')))
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(document(ds.calendar,expr,nodes),profile='composition_offline'))
    def test_generic_indicator_oracle(self):
        from strategy_factory import indicator_library_v5 as old
        ds,at=vector(UP);nodes={'source':c.numeric(),'dema':r.indicator('DEMA',dict(period=2),[r.inp('source')])};expr=pivot(arg=c.series('dema'),l=1,r=1)
        result=run(expr,ds=ds,at=at,nodes=nodes);values=[]
        for i in (2,1,0):
            doc=b.document(ds.calendar,c.series('dema'),nodes);when=(datetime.fromisoformat(at)-timedelta(minutes=5*i)).isoformat();values.append(old.evaluate(old.request(doc,profile='composition_offline'),ds,when,opt_in=True).value)
        self.assertEqual(result.value,values[1]>values[0] and values[1]>values[2])
    def test_mixed_trend_compositions(self):
        for expression in (h.op('and',trend(),trend('low','lt')),h.op('and',trend('high','lt'),trend('low'))):self.assertFalse(run(expression,UP).value)
    def test_parameter_occurrence_gap(self):
        ds,at=vector(UP);expr=h.op('gt',nth(arg=h.ref()),nth(order={'parameter':'order'},arg=h.ref()));doc=document(ds.calendar,expr);doc['parameters']={'order':h.integer(3,[2,3,4])};self.assertTrue(lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True).value)
    def test_interpolation_known_now(self):
        # Origins9 and11; at decision12, target10 interpolates21. Availability remains at decision12.
        result=run(line(nth(order=2,arg=h.ref()),nth(arg=h.ref()),offset=2),UP);self.assertEqual(result.value,21);verify_bundle(result.snapshot)
        proof=next(p for p in result.snapshot.temporal_proofs if isinstance(p,StructuralProof) and p.kind=='structural_line');self.assertGreater(proof.data['available_at'],proof.data['target_reference'])
    def test_pending_then_confirmed_origin(self):
        ds,at=vector([1,2,5,3,2]);expr=origin(2,pivot(arg=h.ref()));result=run(expr,ds=ds,at=at);self.assertEqual(result.value,5);self.assertTrue(replay_bundle(result.snapshot,ds))
    def test_rejected_origin(self):
        result=run(origin(2,pivot(arg=h.ref())),[1,2,3,4,5]);self.assertEqual(result.status,'unavailable');self.assertEqual(next(p.reason for p in result.snapshot.temporal_proofs if p.kind=='pivot_at_origin'),'origin_not_a_confirmed_structure')
    def test_alias_public_identity(self):
        ds,at=vector(UP);x=[lib.identities(lib.request(document(ds.calendar,pivot(fractal=f)),profile='composition_offline')) for f in (True,False)];self.assertNotEqual(x[0]['expression'],x[1]['expression'])
    def test_combined_record_limit(self):
        with patch.object(contract,'MAX_QUERIES',2):
            with self.assertRaises(errors.EvaluationLimitError):run(pivot(arg=h.ref()),[1,2,5,3,2])
    def test_line_cross_frame_rejected(self):self.reject(line(nth(tf='M5'),nth(tf='H1')))
    def test_no_implicit_time_axis(self):
        node=line(nth(),nth(order=2));node.pop('axis');self.reject(node)
    def test_no_epsilon(self):
        node=pivot();node['epsilon']='0.01';self.reject(node)
    def test_runtime_coincident_points(self):
        # Same origin, two different source expressions, both strict high points.
        descriptor=pivot(arg=h.op('add',h.ref(),h.c(1,'distance','PETR4')),l=1,r=1)
        result=run(line(nth(arg=h.ref(),lookback=2),nth(descriptor=descriptor,lookback=2)),UP);self.assertEqual(result.status,'unavailable');self.assertTrue(any(p.reason=='coincident_structural_points' for p in result.snapshot.temporal_proofs))
    def test_structural_graph_tampering(self):
        snapshot=run(pivot(arg=h.ref()),[1,2,5,3,2]).snapshot;bad=deepcopy(snapshot.structural_graph);bad['expression']['left']=1
        with self.assertRaises(ValueError):verify_bundle(replace(snapshot,structural_graph=bad))
    def test_unresolved_observation(self):
        snapshot=run(pivot(arg=h.ref()),[1,2,5,3,2]).snapshot
        with self.assertRaises((ValueError,KeyError)):verify_bundle(replace(snapshot,structural_observations=snapshot.structural_observations[:-1]))
    def test_no_global_cache(self):
        self.assertTrue(run(pivot(arg=h.ref()),[1,2,5,3,2]).value);self.assertFalse(run(pivot(arg=h.ref()),[1,2,3,4,5]).value)
    def test_daily_session_levels_reuse(self):
        from strategy_factory import expressions_v4 as old
        ds,at,meta=fixture()
        for frame in ('D1','SESSION'):
            low=h.period('low',tf=frame,shift=1,mode='closed');high=h.period('high',tf=frame,shift=1,mode='closed');expr=h.op('gt',h.ref(),level(low,high,'0.5'))
            result=run(expr,ds=ds,at=at);expected=old.evaluate(h.doc(expr,ds.calendar),ds,at,opt_in=True);self.assertEqual(result.value,expected.value)
    def test_fraction_parameter(self):
        ds,at=vector([10]);expr=level(h.ref('low'),h.ref('high'),dict(kind='parameter',name='fraction'));doc=document(ds.calendar,expr);doc['parameters']={'fraction':dict(type='scalar',instrument=None,mode='variable',value='0.5',domain=['0.25','0.5','0.75'])};self.assertEqual(lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True).value,Decimal('10.75'))
    def test_no_financial_offset(self):self.reject(projection(h.ref(),seq('bars_since'),2))
    def test_projection_direction(self):self.assertEqual(run(projection(h.ref(),h.ref('range'),-2),[10]).value,5)
    def test_pivot_on_low_equals_manual(self):
        result=run(pivot('low',l=1,r=1),[5,1,5]);self.assertTrue(result.value);self.assertEqual(result.snapshot.confirmed_structures[0].value,'0.5')
    def test_structural_depth(self):self.reject(seq('all_true',seq('all_true',seq('all_true',pivot()))))

    def test_weekend_holiday_pause_points(self):
        from datetime import timezone
        from strategy_factory.research.trading_calendar import TradingCalendar
        from strategy_factory.research.causal_dataset import CausalDataset
        from strategy_factory.research.calendar_series import CalendarDataset
        for name,first,until,segments,holidays in [
            ('weekend','2026-01-09','2026-01-13',[h.segment('09:00','09:10')],[]),
            ('holiday','2026-01-09','2026-01-14',[h.segment('09:00','09:10')],['2026-01-12']),
            ('pause','2026-01-05','2026-01-06',[h.segment('09:00','09:10'),h.segment('09:20','09:30')],[])]:
            doc=h.calendar_doc(name,first,until,[dict(id='main',segments=segments)]);doc['holidays']=holidays;cal=TradingCalendar(doc);slots=cal.slots('M5',horizon=datetime.fromisoformat(until).replace(tzinfo=timezone.utc))[:3];raw=[]
            for slot,v in zip(slots,[5,10,5]):
                for m in range(5):raw.append(dict(time=(slot.start+timedelta(minutes=m)).isoformat(),open=v,high=v+1,low=v-1,close=v,tick_volume=1,volume=1,spread=0))
            ds=CalendarDataset(CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=raw),timezone_label='UTC',availability='synthetic_nominal_close'),cal,coverage_from=slots[0].start.isoformat(),coverage_until=slots[-1].end.isoformat())
            result=run(pivot(arg=h.ref(),l=1,r=1),ds=ds,at=ds.until.isoformat());self.assertTrue(result.value);point=result.snapshot.confirmed_structures[0]
            self.assertEqual(point.confirmation_ordinal-point.origin_ordinal,1);self.assertGreater(datetime.fromisoformat(point.confirmation)-datetime.fromisoformat(point.origin),timedelta(minutes=5));verify_bundle(result.snapshot)
    def test_real_hash_budget_error_path(self):
        from strategy_factory import library_executor_v6 as executor
        ds,at=vector([1,2,5,3,2]);graph=lib.compile_graph(lib.request(document(ds.calendar,pivot(arg=h.ref())),profile='composition_offline'))
        with patch('strategy_factory.admission_budget.MAX_HASH_BYTES',1500):
            with self.assertRaises(errors.EvaluationLimitError):executor._execute(graph,ds,at,opt_in=True)

    def test_transitive_history_domain(self):
        ds,at=vector(UP);doc=document(ds.calendar,nth(arg=h.ref(),l={'parameter':'l'},r=2,lookback=10));doc['parameters']={'l':h.integer(2,[2,5])}
        row=plan.temporal_requirements(lib.request(doc,profile='composition_offline'))['variants'][0]
        self.assertEqual(row['minimum_same_context_root_observations'],15);self.assertEqual(row['maximum_same_context_root_observations'],18)

    def test_unresolved_confirmed_structure(self):
        snapshot=run(pivot(arg=h.ref()),[1,2,5,3,2]).snapshot
        with self.assertRaises(ValueError):verify_bundle(replace(snapshot,confirmed_structures=()))

if __name__=='__main__':unittest.main()
