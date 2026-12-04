"""A--CB prior-level interaction acceptance and independent adversarial references."""
from interaction_fixtures import *
from dataclasses import replace
from pathlib import Path
from datetime import datetime,timedelta
import unittest,json,hashlib
from unittest.mock import patch
from strategy_factory import expressions_v4 as errors,library_plan_v7 as plan
from strategy_factory.research.interaction_runtime import verify_bundle,replay_bundle,InteractionProof,Record
from test_indicator_library import history_integrity
ROOT=Path(__file__).resolve().parents[1]
class InteractionAcceptance(unittest.TestCase):
    def check(self,expr,rows,expected):
        result=run(expr,rows);self.assertEqual(result.status,'available',result.snapshot.unavailable);self.assertEqual(result.value,expected);verify_bundle(result.snapshot);return result
    def reject(self,expr,nodes=None):
        ds,at=dataset(UP_RETEST)
        with self.assertRaises((ValueError,errors.InvalidDocument)):lib.compile_graph(lib.request(document(ds.calendar,expr,nodes),profile='composition_offline'))
    def test_A_fixed(self):self.check(atom(),[bar()],True)
    def test_B_dynamic_prior(self):
        result=self.check(atom(price=h.ref(),reference='prior_open'),[bar(10,11,9,10),bar(10,20,9,19)],True);self.assertEqual(Decimal(result.snapshot.zones[0].data['level']),10)
    def test_C_structural(self):
        ds,at=cfix.vector([12,10,12,10,12,10,12]);result=run(atom(price=nth('low',lookback=1),reference='structural'),ds=ds,at=at);self.assertEqual(result.status,'available');verify_bundle(result.snapshot);self.assertTrue(result.snapshot.zones[0].data['structural_points'])
    def test_D_unavailable_reference(self):self.assertEqual(run(atom(price=h.ref(),reference='prior_open'),[bar()]).status,'unavailable')
    def test_E_symmetric(self):
        result=self.check(atom(lo=2),[bar()],True);z=result.snapshot.zones[0].data;self.assertEqual((z['lower'],z['upper']),('8','12'))
    def test_F_asymmetric(self):
        result=self.check(atom(lo=1,hi=3),[bar()],True);z=result.snapshot.zones[0].data;self.assertEqual((z['lower'],z['upper']),('9','13'))
    def test_G_zero(self):self.check(atom(),[bar(10,10,10,10)],True)
    def test_H_negative(self):self.reject(atom(lo=-1))
    def test_I_atr(self):
        ds,at,meta=fixture();doc=adopt(cfix.b.integrated.catalogue(ds.calendar,meta)['ATR']);doc['expression']=atom(lo=doc['expression'],reference='prior_open');result=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);self.assertEqual(result.status,'available');verify_bundle(result.snapshot)
    def test_J_dimensions(self):self.reject(atom(price=h.c(10)));self.reject(atom(lo=h.c(1,'points','PETR4')))
    def test_K_exact(self):self.check(atom(),[bar(10,10,10,10)],True)
    def test_L_partial(self):self.check(atom(lo=1),[bar(12,13,10.5,12)],True)
    def test_M_inside(self):self.check(atom(lo=1),[bar(10,10.5,9.5,10)],True)
    def test_N_spanning(self):self.check(atom(lo=1),[bar(8,12,8,12)],True)
    def test_O_no_contact(self):self.check(atom(),[bar(8,9,7,8)],False)
    def test_P_from_above(self):self.check(atom(direction='from_above'),[bar(12,12,9,11)],True)
    def test_Q_from_below(self):self.check(atom(direction='from_below'),[bar(8,11,8,10)],True)
    def test_R_open_inside(self):self.check(atom(lo=1,direction='from_above'),[bar()],False)
    def test_S_gap_skip(self):self.check(atom(),[bar(8,9,7,8),bar(12,13,11,12)],False)
    def test_T_equality_edges(self):self.check(atom(lo=1),[bar(8,9,8,9)],True);self.check(atom(lo=1),[bar(11,12,11,12)],True)
    def test_U_breakout_up(self):self.check(atom('breakout'),[bar(9,10,8,9),bar(9,12,9,11)],True)
    def test_V_breakout_down(self):self.check(atom('breakout',direction='down'),[bar(11,12,10,11),bar(11,11,8,9)],True)
    def test_W_no_break_equal(self):self.check(atom('breakout'),[bar(9,10,8,9),bar(9,11,9,10)],False)
    def test_X_stays_beyond(self):self.check(atom('breakout'),[bar(11,12,11,11),bar(11,13,11,12)],False)
    def test_Y_distance_filter(self):
        expr=h.op('and',atom('breakout'),h.op('gt',h.op('sub',h.ref(),atom('zone_value',component='upper')),h.c(1,'distance','PETR4')));self.check(expr,[bar(9,10,8,9),bar(9,13,9,12)],True)
    def test_Z_break_gap(self):self.check(atom('breakout'),[bar(8,9,7,8),bar(12,13,11,12)],True)
    def test_AA_level_move_not_break(self):
        rows=[bar(11,11,9,10),bar(9,11,9,10),bar(10,11,9,10)];self.check(atom('breakout',price=h.ref('open'),reference='prior_open'),rows,False)
    def test_AB_cross_distinction(self):
        rows=[bar(11,11,9,10),bar(9,11,9,10),bar(10,11,9,10)];self.check(temporal('cross_above',h.ref(),other=h.ref('open',shift=2)),rows,True)
    def test_AC_rejection_up(self):self.check(atom('rejection'),[bar(9,11,8,9)],True)
    def test_AD_rejection_down(self):self.check(atom('rejection',direction='down'),[bar(11,12,9,11)],True)
    def test_AE_no_return(self):self.check(atom('rejection'),[bar(9,12,9,11)],False)
    def test_AF_return_close(self):self.check(atom('rejection'),[bar(9,12,8,9)],True)
    def test_AG_rejection_zone(self):self.check(atom('rejection',lo=1),[bar(9,12,8,8.5)],True)
    def test_AH_no_path_claim(self):
        result=self.check(atom(),[bar(9,12,8,9)],True);self.assertEqual(result.snapshot.contacts[0].data['semantics'],'closed_OHLC_geometry_only')
    def test_AI_retest_up(self):self.check(retest(),UP_RETEST,True)
    def test_AJ_retest_down(self):self.check(retest(atom('breakout',direction='down')),DOWN_RETEST,True)
    def test_AK_frozen(self):
        result=self.check(retest(atom('breakout',price=h.ref('open'),reference='prior_open')),MOVING,True);f=result.snapshot.frozen_references[0].data;z=next(z.data for z in result.snapshot.zones if z.identity==f['zone']);self.assertEqual(Decimal(z['level']),10)
    def test_AL_updated_level_differs(self):self.check(atom(price=h.ref('open'),reference='prior_open'),MOVING,False)
    def test_AM_no_break(self):self.assertEqual(run(retest(),[bar(12,13,11,12)]*4).status,'unavailable')
    def test_AN_outside_window(self):self.assertEqual(run(retest(n=1),UP_RETEST).status,'unavailable')
    def test_AO_invalidated(self):self.check(retest(),[UP_RETEST[0],UP_RETEST[1],bar(11,12,8,9),UP_RETEST[-1]],False)
    def test_AP_latest(self):
        rows=[bar(9,10,8,9),bar(9,12,9,11),bar(11,11,8,9),bar(9,13,9,12),bar(12,12,10,11)];result=self.check(retest(n=3),rows,True);p=next(p for p in result.snapshot.temporal_proofs if isinstance(p,InteractionProof) and p.kind=='retest');event=next(x for x in result.snapshot.temporal_proofs if getattr(x,'identity',None)==p.data['selected']);self.assertEqual(event.anchor,(datetime.fromisoformat(result.snapshot.decision)-timedelta(minutes=5)).isoformat())
    def test_AQ_not_same_candle(self):self.reject(retest(n=0));self.assertEqual(run(retest(n=1),[bar(9,10,8,9),bar(9,12,9,11)]).status,'unavailable')
    def test_AR_contact_candles(self):self.check(seq('count_true',atom(),8),contacts([False,True,True,True,False,True,True,False]),5)
    def test_AS_episodes(self):self.check(episodes(),contacts([False,True,True,True,False,True,True,False]),2)
    def test_AT_persistent(self):self.check(episodes(n=3),contacts([True]*3),1)
    def test_AU_rearm(self):self.check(episodes(n=5),contacts([True,True,False,True,True]),2)
    def test_AV_boundary(self):self.check(episodes(n=2,boundary='started'),contacts([False,True,True,True]),0);self.check(episodes(n=2),contacts([False,True,True,True]),1)
    def test_AW_structural_identity_change(self):
        ds,at=cfix.vector([12,10,12,10,12,10,12]);expr=episodes(atom(price=nth('low',lookback=1),reference='structural'),3);result=run(expr,ds=ds,at=at);self.assertEqual(result.status,'unavailable');self.assertTrue(any(p.reason=='level_identity_changed' for p in result.snapshot.temporal_proofs))
    def test_AX_equal_prices_different_id(self):
        ds,at=cfix.vector([12,10,12,10,12,10,12]);result=run(episodes(atom(price=nth('low',lookback=1),reference='structural'),3),ds=ds,at=at);zones=[z.data for z in result.snapshot.zones if z.data['status']=='available'];self.assertEqual(len({z['level'] for z in zones}),1);self.assertGreater(len({z['level_identity'] for z in zones}),1)
    def test_AY_parameter(self):
        ds,at=dataset(contacts([False,True,True,False]));doc=document(ds.calendar,episodes(n={'parameter':'n'}));doc['parameters']={'n':h.integer(4,[2,3,4])};self.assertEqual(lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True).value,1)
    def test_AZ_ema(self):
        ds,at=cfix.vector([10,12,14,13,12]);nodes={'source':c.numeric(),'ema':r.indicator('EMA',dict(period=2),[r.inp('source')])};result=run(atom(price=c.series('ema'),reference='prior_open'),ds=ds,at=at,nodes=nodes);self.assertEqual(result.status,'available');verify_bundle(result.snapshot)
    def test_BA_bollinger(self):
        ds,at,meta=fixture();doc=adopt(cfix.b.integrated.catalogue(ds.calendar,meta)['BOLLINGER']);doc['expression']=atom('rejection',price=c.series('value','upper'),reference='prior_open');result=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);self.assertEqual(result.status,'available');verify_bundle(result.snapshot)
    def test_BB_pivot(self):
        ds,at=cfix.vector([1,2,5,3,2,4,3,2,1]);expr=atom(price=nth(descriptor=pivot(arg=h.ref(),fractal=True),lookback=2),reference='structural');result=run(expr,ds=ds,at=at);self.assertEqual(result.status,'available');verify_bundle(result.snapshot)
    def test_BC_retracement(self):
        expr=atom(price=level(h.ref('low'),h.ref('high'),'0.5'),reference='prior_open');self.check(expr,[bar(),bar(10,12,10,11)],True)
    def test_BD_line(self):
        ds,at=cfix.vector(cfix.UP);expr=atom(price=line(nth(order=2,lookback=6),nth(lookback=6)),reference='structural');result=run(expr,ds=ds,at=at);self.assertEqual(result.status,'available');verify_bundle(result.snapshot)
    def test_BE_rising(self):self.check(h.op('and',atom(),temporal('rising',h.ref(),2)),[bar(8,9,7,8),bar(9,10,8,9),bar(10,11,9,10)],True)
    def test_BF_sequences(self):self.check(seq('all_true',atom(),3),contacts([True]*3),True)
    def test_BG_volume(self):
        import test_volume_indicators as v
        ds,at,_=v.datasets();doc=adopt(v.raw_document(ds.calendar));volume=doc['expression'];doc['expression']=h.op('and',atom(price=h.ref(),reference='prior_open'),h.op('gt',volume,v.quantity(0,'volume')));result=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);self.assertEqual(result.status,'available');self.assertTrue(result.type.origins);verify_bundle(result.snapshot)
    def test_BH_mtf(self):
        from strategy_factory import expressions_v4 as old
        ds,at,meta=fixture();result=run(atom(price=h.ref(tf='H1'),reference='prior_open'),ds=ds,at=at);z=result.snapshot.zones[0].data;expected=old.evaluate(h.doc(h.ref(tf='H1'),ds.calendar),ds,z['known_at'],opt_in=True).value;self.assertEqual(Decimal(z['level']),expected);verify_bundle(result.snapshot)
    def test_BI_no_upper_event_duplication(self):
        rows=[bar(9,10,8,9)]*12+[bar(11,12,10,11)]*12+[bar(12,13,11,12)]
        ds,at=dataset(rows);first=(datetime.fromisoformat(at)-timedelta(hours=22,minutes=5)).isoformat();expr=atom('breakout',tf='H1')
        x=run(expr,ds=ds,at=first);y=run(expr,ds=ds,at=at);self.assertTrue(x.value);self.assertTrue(y.value)
        ids=lambda r:next(p.data['event_identity'] for p in r.snapshot.temporal_proofs if isinstance(p,InteractionProof))
        self.assertEqual(ids(x),ids(y));self.reject(seq('count_true',expr,3))
    def test_BJ_sessions(self):self.check(episodes(n=3),contacts([True]*25),1)
    def test_BK_overnight_dst(self):
        _,datasets=h.fixtures()
        for name in ('overnight','dst_spring','dst_fall'):
            ds=datasets[name];result=run(atom(price=h.ref(),reference='prior_open'),ds=ds,at=ds.until.isoformat());self.assertEqual(result.status,'available');verify_bundle(result.snapshot)
    def test_BL_real_gap(self):
        ds,at=dataset(UP_RETEST,drop=(2,2));self.assertEqual(run(retest(),ds=ds,at=at).status,'unavailable')
    def test_BM_future_invariance(self):
        ds,at=dataset(UP_RETEST);future,_=dataset(UP_RETEST+[bar(30,31,29,30)]);expr=retest();x=run(expr,ds=ds,at=at);y=run(expr,ds=future,at=at);self.assertEqual(x.snapshot.zones,y.snapshot.zones);self.assertEqual(x.snapshot.temporal_proofs,y.snapshot.temporal_proofs)
    def test_BN_queries(self):
        x=atom();result=self.check(h.op('eq',x,deepcopy(x)),[bar()],True);self.assertEqual(result.snapshot.temporal_queries,1)
    def test_BO_proof_sharing(self):
        self.check(h.op('and',atom(),atom('rejection')),[bar(9,11,8,9)],True)
        result=run(h.op('and',atom(),atom('rejection')),[bar(9,11,8,9)]);self.assertEqual(len(result.snapshot.zones),1);self.assertEqual(len(result.snapshot.zone_definitions),1)
    def test_BP_integrity(self):
        snapshot=run(atom(),[bar()]).snapshot;z=snapshot.zones[0];bad=replace(z,data=dict(z.data,level='999'))
        with self.assertRaises(ValueError):verify_bundle(replace(snapshot,zones=(bad,)))
    def test_BQ_replay(self):
        ds,at=dataset(UP_RETEST);result=run(retest(),ds=ds,at=at);self.assertTrue(replay_bundle(result.snapshot,ds))
    def test_BR_identity(self):
        ds,at=dataset([bar()]);doc=document(ds.calendar,atom(lo=dict(kind='parameter',name='tol')));doc['parameters']={'tol':dict(type='distance',instrument='PETR4',mode='variable',value='0',domain=['0','1'])};x=lib.identities(lib.request(doc,profile='composition_offline'));doc['parameters']['tol']['value']='1';y=lib.identities(lib.request(doc,profile='composition_offline'));self.assertEqual(x['structure'],y['structure']);self.assertNotEqual(x['assignment'],y['assignment'])
    def test_BS_search_limits(self):self.reject(retest(n=17));self.reject(episodes(n=33))
    def test_BT_expansion(self):self.reject(seq('count_true',retest(atom('breakout',price=nth(lookback=64,l=8,r=8),reference='structural'),n=16),64))
    def test_BU_work_memory(self):
        ds,at=dataset([bar()]);env=lib.request(document(ds.calendar,atom()),profile='composition_offline')
        with self.assertRaises(errors.EvaluationLimitError):lib.evaluate(env,ds,at,opt_in=True,max_work=1)
        with patch('strategy_factory.library_executor_v7.MAX_VECTOR_CELLS',1):
            with self.assertRaises(errors.EvaluationLimitError):lib.evaluate(env,ds,at,opt_in=True)
    def test_BV_canonicalization(self):
        with patch('strategy_factory.research.interaction_runtime.InteractionRuntime.bounded_hash',side_effect=errors.EvaluationLimitError('canonicalization')):
            with self.assertRaises(errors.EvaluationLimitError):run(atom(),[bar()])
    def test_BW_adversarial(self):
        expr=atom();expr['reference']='contemporary_close';self.reject(expr);self.reject(atom(lo=h.c(True,'boolean')))
    def test_BX_frozen_contracts(self):
        report=json.loads((ROOT/'docs/SF_O12_6C_VALIDATION.json').read_text(encoding='utf8'))
        for n,d in report['source_sha256_lf'].items():self.assertEqual(hashlib.sha256((ROOT/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),d,n)
    def test_BY_777(self):self.assertEqual(json.loads((ROOT/'docs/SF_O12_6C_VALIDATION.json').read_text(encoding='utf8'))['distinct_tests'],777)
    def test_BZ_201(self):self.assertEqual(history_integrity(),201)
    def test_CA_setup(self):self.assertIn('SF-O12.6D',(ROOT/'docs/SF_SUCCESSOR_PLAN.md').read_text(encoding='utf8'))
    def test_CB_preparation(self):self.assertFalse({'session_first','session_last','at_time','ichimoku_shift'} & set(lib.interaction_registry()['operators']))

class InteractionAdversarial(unittest.TestCase):
    reject=InteractionAcceptance.reject
    def test_random_geometry_oracle(self):
        import random
        rng=random.Random(1264)
        for _ in range(24):
            o=rng.randint(5,15);close=rng.randint(5,15);hi=max(o,close)+rng.randint(0,3);lo=min(o,close)-rng.randint(0,3);lower=rng.randint(0,2);upper=rng.randint(0,2)
            row=bar(o,hi,lo,close);result=run(atom(lo=lower,hi=upper),[row]);self.assertEqual(result.value,hi>=10-lower and lo<=10+upper);verify_bundle(result.snapshot)
    def test_breakout_independent_oracle(self):
        for previous,current in ((9,11),(10,11),(11,12),(9,10),(11,9),(10,9)):
            rows=[bar(previous,previous+1,previous-1,previous),bar(current,current+1,current-1,current)]
            self.assertEqual(run(atom('breakout'),rows).value,previous<=10 and current>10)
            self.assertEqual(run(atom('breakout',direction='down'),rows).value,previous>=10 and current<10)
    def test_retest_invalidation_none(self):self.assertTrue(run(retest(invalidation='none'),[UP_RETEST[0],UP_RETEST[1],bar(11,12,8,9),UP_RETEST[-1]]).value)
    def test_retest_contact_variant(self):
        rows=UP_RETEST[:-1]+[bar(12,12,9,10)];self.assertTrue(run(retest(confirmation='contact',invalidation='none'),rows).value);self.assertFalse(run(retest(invalidation='none'),rows).value)
    def test_current_breakout_not_a_retest(self):
        rows=[bar(9,9,8,9),bar(9,9,8,9),bar(9,12,9,11)];result=run(retest(n=1),rows);self.assertEqual(result.status,'unavailable');self.assertTrue(any(p.reason=='no_prior_breakout_in_window' for p in result.snapshot.temporal_proofs));verify_bundle(result.snapshot)
    def test_strict_missing_older_candidate(self):
        ds,at=dataset(UP_RETEST,drop=(0,2));result=run(retest(),ds=ds,at=at);self.assertEqual(result.status,'unavailable');verify_bundle(result.snapshot)
    def test_episode_random_reference(self):
        import random
        rng=random.Random(42)
        for _ in range(12):
            bits=[bool(rng.getrandbits(1)) for _ in range(12)];expected=sum(bits[i] and not bits[i-1] for i in range(1,12));self.assertEqual(run(episodes(n=11,boundary='started'),contacts(bits)).value,expected)
            expected=sum(bits[i] and (i==0 or not bits[i-1]) for i in range(1,12)) # intersecting window starts at index1
            expected=int(bits[1])+sum(bits[i] and not bits[i-1] for i in range(2,12));self.assertEqual(run(episodes(n=11),contacts(bits)).value,expected)
    def test_episode_boundary_requires_predecessor(self):
        result=run(episodes(n=3,boundary='started'),contacts([True]*3));self.assertEqual(result.status,'unavailable')
    def test_dynamic_count_requires_freeze(self):self.reject(episodes(atom(price=h.ref(),reference='prior_open'),n=3))
    def test_freeze_window_dynamic(self):
        bits=[False,True,True,False,True,False];rows=[bar()]+contacts(bits);result=run(episodes(atom(price=h.ref(),reference='prior_open'),n=6,identity='freeze_window'),rows);self.assertEqual(result.value,2);self.assertEqual(len(result.snapshot.frozen_references),1);verify_bundle(result.snapshot)
    def test_freeze_window_started_epoch(self):
        result=run(episodes(atom(price=h.ref(),reference='prior_open'),n=3,boundary='started',identity='freeze_window'),[bar()]+contacts([False,True,True,False]));self.assertEqual(result.value,1);f=result.snapshot.frozen_references[0].data;self.assertLess(f['freeze_at'],result.snapshot.decision);verify_bundle(result.snapshot)
    def test_structural_freeze_window(self):
        ds,at=cfix.vector([12,10,12,10,12,10,12]);result=run(episodes(atom(price=nth('low',lookback=1),reference='structural'),3,identity='freeze_window'),ds=ds,at=at);self.assertEqual(result.value,1);verify_bundle(result.snapshot)
    def test_negative_tolerance_domain(self):
        ds,at=dataset([bar()]);doc=document(ds.calendar,atom(lo=dict(kind='parameter',name='tol')));doc['parameters']={'tol':dict(type='distance',instrument='PETR4',mode='variable',value='1',domain=['-1','1'])}
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_composite_negative_tolerance_runtime(self):
        expr=atom(lo=h.op('sub',h.ref('range'),h.c(20,'distance','PETR4')),reference='prior_open');result=run(expr,[bar(),bar()]);self.assertEqual(result.status,'unavailable');self.assertTrue(any(z.data['reason']=='negative_zone_tolerance' for z in result.snapshot.zones));verify_bundle(result.snapshot)
    def test_percent_explicit_distance(self):
        price=h.c(10,'price','PETR4');pct=dict(kind='convert',arg=h.c(10,'percent'),to='scalar');width=h.op('sub',h.op('mul',price,h.op('add',h.c(1),pct)),price)
        result=run(atom(lo=width),[bar()]);self.assertTrue(result.value);self.assertEqual(Decimal(result.snapshot.zones[0].data['lower']),9)
    def test_direction_previous_close(self):
        result=run(atom(direction='from_above',basis='previous_close'),[bar(12,13,11,12),bar(8,11,8,10)]);self.assertTrue(result.value);verify_bundle(result.snapshot)
    def test_no_current_pivot_level(self):
        ds,at=cfix.vector([1,2,5,3,2]);descriptor=cfix.origin(1,pivot(arg=h.ref()))
        result=run(atom(price=descriptor,reference='structural'),ds=ds,at=at);self.assertEqual(result.status,'unavailable');self.assertTrue(any(z.data['reason']=='structure_not_yet_confirmed' for z in result.snapshot.zones))
    def test_rsi_not_price(self):self.reject(atom(price=h.c(30),reference='fixed'))
    def test_no_financial_count(self):self.reject(atom(lo=seq('count_true',h.c(True,'boolean'),1)))
    def test_no_numeric_source_release(self):self.reject(c.series('s','value'),{'s':c.numeric(atom('zone_value'))})
    def test_forming_rejected(self):self.reject(atom(price=h.ref(mode='forming',shift=0),reference='prior_open'))
    def test_foreign_instrument(self):
        node=atom();node['instrument']='VALE3';self.reject(node)
    def test_combined_record_quota(self):
        with patch.object(contract,'MAX_QUERIES',2):
            with self.assertRaises(errors.EvaluationLimitError):run(atom(),[bar()])
    def test_real_canonicalization_budget(self):
        from strategy_factory import library_executor_v7 as executor
        ds,at=dataset([bar()]);graph=lib.compile_graph(lib.request(document(ds.calendar,atom()),profile='composition_offline'))
        with patch('strategy_factory.admission_budget.MAX_HASH_BYTES',500):
            with self.assertRaises(errors.EvaluationLimitError):executor._execute(graph,ds,at,opt_in=True)
    def test_future_knowledge_tamper(self):
        snap=run(atom(),[bar()]).snapshot;z=snap.zones[0];bad=replace(z,data=dict(z.data,known_at=snap.decision))
        with self.assertRaises(ValueError):verify_bundle(replace(snap,zones=(bad,)))
    def test_unresolved_frozen_reference(self):
        snap=run(retest(),UP_RETEST).snapshot
        with self.assertRaises((ValueError,KeyError)):verify_bundle(replace(snap,frozen_references=()))
    def test_no_global_cache(self):self.assertTrue(run(atom(),[bar()]).value);self.assertFalse(run(atom(),[bar(20,21,19,20)]).value)
    def test_episode_gap_not_false(self):
        ds,at=dataset(contacts([True,False,True]),drop=(1,2));self.assertEqual(run(episodes(n=3),ds=ds,at=at).status,'unavailable')
    def test_proximity_not_touch(self):
        rows=[bar(9,9.5,9,9.5)];self.assertFalse(run(atom(),rows).value);expr=h.op('lt',h.op('abs',h.op('sub',h.ref(),atom('zone_value'))),h.c(1,'distance','PETR4'));self.assertTrue(run(expr,rows).value)
    def test_ret_structural_frozen(self):
        rows=[bar(v,v+1,v-1,v) for v in (7,8,10,8,9)]+UP_RETEST[1:];expr=retest(atom('breakout',price=nth(arg=h.ref(),lookback=2),reference='structural'))
        result=run(expr,rows);self.assertTrue(result.value);verify_bundle(result.snapshot)
    def test_fixed_policy_no_series(self):self.reject(atom(price=h.ref()))
    def test_structural_policy_explicit(self):self.reject(atom(price=nth(),reference='prior_open'))
    def test_oversized_document(self):
        with self.assertRaises(ValueError):lib.request({'data':'x'*65537},profile='composition_offline')
    def test_fractional_windows(self):self.reject(episodes(n=1.5));self.reject(retest(n=True))

    def test_required_compositions(self):
        ds,at,meta=fixture()
        for name,doc in examples(ds,meta).items():
            with self.subTest(example=name):
                result=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);verify_bundle(result.snapshot)
                self.assertIn(result.status,('available','unavailable'))
                if result.status=='unavailable':self.assertTrue(any(p.reason in ('no_prior_breakout_in_window','no_occurrence_in_window','no_confirmed_structure_in_window') for p in result.snapshot.temporal_proofs))
    def test_prior_ema_independent_oracle(self):
        from strategy_factory import indicator_library_v6 as old
        ds,at=cfix.vector([10,12,14,13,12]);nodes={'source':c.numeric(),'ema':r.indicator('EMA',dict(period=2),[r.inp('source')])};doc=document(ds.calendar,atom(price=c.series('ema'),reference='prior_open'),nodes)
        result=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);z=result.snapshot.zones[0].data;oracle=cfix.document(ds.calendar,c.series('ema'),nodes);expected=old.evaluate(old.request(oracle,profile='composition_offline'),ds,z['known_at'],opt_in=True).value
        self.assertEqual(Decimal(z['level']),expected);self.assertEqual(result.value,Decimal(13)>=expected and Decimal(11.5)<=expected)
    def test_calendar_weekend_pause_holiday(self):
        from datetime import timezone
        from strategy_factory.research.trading_calendar import TradingCalendar
        from strategy_factory.research.causal_dataset import CausalDataset
        from strategy_factory.research.calendar_series import CalendarDataset
        for name,first,until,segments,holidays in [
            ('weekend','2026-01-09','2026-01-13',[h.segment('09:00','09:10')],[]),
            ('holiday','2026-01-09','2026-01-14',[h.segment('09:00','09:10')],['2026-01-12']),
            ('pause','2026-01-05','2026-01-06',[h.segment('09:00','09:10'),h.segment('09:20','09:30')],[])]:
            doc=h.calendar_doc(name,first,until,[dict(id='main',segments=segments)]);doc['holidays']=holidays;cal=TradingCalendar(doc);slots=cal.slots('M5',horizon=datetime.fromisoformat(until).replace(tzinfo=timezone.utc))[:3];raw=[]
            for slot in slots:
                for m in range(5):raw.append(dict(time=(slot.start+timedelta(minutes=m)).isoformat(),**bar(),tick_volume=1,volume=1,spread=0))
            ds=CalendarDataset(CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=raw),timezone_label='UTC',availability='synthetic_nominal_close'),cal,coverage_from=slots[0].start.isoformat(),coverage_until=slots[-1].end.isoformat())
            result=run(episodes(n=3),ds=ds,at=ds.until.isoformat());self.assertEqual(result.value,1);verify_bundle(result.snapshot)
    def test_episode_missing_not_false(self):
        ds,at=dataset(contacts([True,True,True]),drop=(0,1));result=run(episodes(n=2,boundary='started'),ds=ds,at=at);self.assertEqual(result.status,'unavailable')
    def test_zone_view_provenance_and_boundaries(self):
        result=run(atom('zone_value',lo=1,hi=2,component='upper'),[bar()]);self.assertEqual(result.type.kind,'price');self.assertEqual(result.value,12);verify_bundle(result.snapshot)

    def test_native_retest_identity_stable(self):
        rows=[row for row in UP_RETEST for _ in range(12)]+[bar(20,21,19,20)];ds,at=dataset(rows)
        first=(datetime.fromisoformat(at)-timedelta(hours=22,minutes=5)).isoformat();expr=retest(atom('breakout',tf='H1'),tf='H1')
        x=run(expr,ds=ds,at=first);y=run(expr,ds=ds,at=at);self.assertTrue(x.value);self.assertTrue(y.value)
        event=lambda result:next(p.data['event_identity'] for p in result.snapshot.temporal_proofs if isinstance(p,InteractionProof) and p.kind=='retest')
        self.assertEqual(event(x),event(y));verify_bundle(y.snapshot)

    def test_frozen_reference_quota(self):
        with patch.object(contract,'MAX_FROZEN',0):
            with self.assertRaises(errors.EvaluationLimitError):run(retest(),UP_RETEST)

if __name__=='__main__':unittest.main()
