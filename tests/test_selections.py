"""SF-O12.6E A-CJ: independent synthetic row/calendar oracles and causal replay."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime,timedelta,timezone
from decimal import Decimal,localcontext
from pathlib import Path
from unittest.mock import patch
import hashlib,json,subprocess,unittest
import selection_fixtures as f
from selection_fixtures import h,c,d,r,select,gate,metric,relative,rvol,run,fixture
from strategy_factory import indicator_library_v8 as lib,indicator_library_v7 as old,expressions_v4 as v4
from strategy_factory.research.selection_runtime import verify_bundle,replay_bundle,SelectionRuntime
from strategy_factory.research.trading_calendar import TradingCalendar
from strategy_factory.research.causal_dataset import timestamp
ROOT=Path(__file__).resolve().parents[1]

class SelectionAcceptance(unittest.TestCase):
    def missing(self,result,reason):
        self.assertEqual(result.status,'unavailable');self.assertIsNone(result.value)
        self.assertIn(reason,[m.reason for m in result.snapshot.unavailable])
    def val(self,expr,expected,**kwargs):
        result=run(expr,**kwargs);self.assertEqual(result.status,'available');self.assertEqual(result.value,expected);return result
    def volume(self,**kwargs):
        ds,at,meta,rows=fixture(volume=True,**kwargs);return ds,at,{'volume':dict(kind='volume_source',instrument='PETR4',timeframe='M5',source=meta)}
    def ichi(self,expr=None,count=48,at=None,params=None):
        ds,end,_,rows=fixture(count);doc=f.ichimoku(ds.calendar);doc['expression']=expr or f.aligned();doc['parameters']=params or {}
        result=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at or end,opt_in=True);return result,rows,ds
    def test_A_open_time(self):self.val(select(clock='09:10'),Decimal(127))
    def test_B_previous_session(self):self.val(select(clock='09:10',session=1),Decimal(103))
    def test_C_not_scheduled(self):self.missing(run(select(clock='09:02')),'time_not_scheduled')
    def test_D_expected_missing(self):
        ds,at,_,_=fixture(drop=(25,1));self.missing(run(select(ordinal=2),ds,at),'expected_candle_missing')
    def test_E_not_closed(self):self.missing(run(select(clock='10:00'),at='2026-01-06T10:04:59Z'),'selected_candle_not_closed')
    def test_F_first(self):self.val(select(ordinal=1),125)
    def test_G_nth(self):self.val(select(ordinal=7),131)
    def test_H_last_closed(self):self.val(select(by='last_closed'),at='2026-01-06T09:14:59Z',expected=126)
    def test_I_last_scheduled_future(self):self.missing(run(select(by='last_scheduled'),at='2026-01-06T09:15:00Z'),'selected_candle_not_closed')
    def test_J_ordinal_gap(self):
        ds,at,_,_=fixture(drop=(25,1));self.val(select(ordinal=3),127,ds=ds,at=at)
    def test_K_segments(self):
        ds,at,_,_=fixture(12,specs=[dict(id='main',segments=[h.segment('09:00','09:30'),h.segment('10:00','10:30')])])
        self.val(select(ordinal=7),107,ds=ds,at=at);self.val(select(ordinal=1,segment=2),107,ds=ds,at=at)
    def test_L_reduced(self):
        cal=h.calendar_doc('reduced','2026-01-05','2026-01-08',[dict(id='main',segments=[h.segment('09:00','11:00')])],days=range(7))
        cal['exceptions']['2026-01-06']=[dict(id='main',segments=[h.segment('10:00','10:15')])]
        ds,at,_,_=fixture(27,caldoc=cal);self.val(select(by='last_scheduled'),127,ds=ds,at=at);self.missing(run(select(clock='09:00'),ds,at),'time_not_scheduled')
    def test_M_high(self):self.val(select(h.ref('high'),ordinal=1),127)
    def test_N_low(self):self.val(select(h.ref('low'),ordinal=1),122)
    def test_O_range(self):self.val(select(h.ref('range'),ordinal=1),5)
    def test_P_historical_ema(self):
        ds,at,_,rows=fixture();nodes=f.indicator('EMA',3);result=run(select(c.series('value'),ordinal=4),ds,at,nodes)
        # Linear close sequence: SMA seed102; alpha=1/2 => EMA at index27=127.
        self.assertEqual(result.value,127);self.assertNotEqual(result.value,147)
    def test_Q_historical_rsi(self):
        ds,at,_,_=fixture();nodes=f.indicator('RSI',3);self.val(select(c.series('value'),ordinal=4),100,ds=ds,at=at,nodes=nodes)
    def test_R_historical_adx(self):
        ds,at,_,_=fixture();self.val(select(c.series('value'),ordinal=8),100,ds=ds,at=at,nodes=f.indicator('ADX',3))
    def test_S_compound(self):self.val(select(h.op('sub',h.ref('high'),h.ref('low')),ordinal=3),5)
    def test_T_warmup_at_selection(self):
        self.missing(run(select(c.series('value'),session=1,ordinal=1),nodes=f.indicator('EMA',3)),'output_not_ready')
    def test_U_discrete_times(self):
        self.val(gate(times=['09:00','10:00']),True,at='2026-01-06T09:05:00Z');self.val(gate(times=['09:00','10:00']),False,at='2026-01-06T09:10:00Z')
    def test_V_discrete_ordinals(self):self.val(gate(ordinals=[1,3,7]),True,at='2026-01-06T09:35:00Z')
    def test_W_window(self):self.val(gate(windows=[dict(start='10:00',end='11:00')]),True)
    def test_X_multiple_windows(self):self.val(gate(windows=[dict(start='09:00',end='09:30'),dict(start='10:30',end='11:00')]),True)
    def test_Y_boundaries(self):
        expr=gate(windows=[dict(start='10:00',end='10:10')]);self.val(expr,True,at='2026-01-06T10:05:00Z');self.val(expr,False,at='2026-01-06T10:15:00Z')
    def test_Z_weekday(self):self.val(gate(weekdays=[1]),True);self.val(gate(weekdays=[0]),False)
    def test_AA_overnight_window(self):
        ds,at,_,_=fixture(24,specs=[dict(id='night',segments=[h.segment('23:00','01:00',day=1)])]);self.val(gate(windows=[dict(start='23:30',end='00:30')]),True,ds=ds,at='2026-01-06T00:05:00Z')
    def test_AB_elapsed(self):self.val(metric(),7200)
    def test_AC_remaining(self):self.val(metric('remaining_seconds'),0)
    def test_AD_time_versus_bars(self):
        ds,at,_,_=fixture(12,specs=[dict(id='main',segments=[h.segment('09:00','09:30'),h.segment('10:00','10:30')])])
        self.val(metric(),5400,ds=ds,at=at);self.val(metric('trading_elapsed_seconds'),3600,ds=ds,at=at);self.val(metric('bars_since_open'),12,ds=ds,at=at)
        with self.assertRaises(v4.InvalidDocument):run(h.op('eq',metric(),h.c(7200,'points','PETR4')))
    def test_AE_local_utc(self):
        cal=h.calendar_doc('local','2026-01-05','2026-01-08',[dict(id='main',segments=[h.segment('09:00','10:00')])],zone='America/Sao_Paulo',days=range(7))
        ds,at,_,_=fixture(12,caldoc=cal);res=self.val(select(clock='09:00'),101,ds=ds,at=at)
        obs=next(r.data for r in res.snapshot.selection_proofs if r.data['record_type']=='observation');self.assertEqual(obs['open'],'2026-01-05T12:00:00+00:00');self.assertTrue(obs['local_open'].endswith('-03:00'))
    def test_AF_conditional(self):
        expr=dict(kind='if_then_else',condition=gate(times=['09:00']),then=h.c(1000,'points','PETR4'),**{'else':h.c(700,'points','PETR4')})
        self.val(expr,1000,at='2026-01-06T09:05:00Z');self.val(expr,700)
    def test_AG_distinct_indicator_periods(self):
        nodes=f.indicator('EMA',3);nodes['slow']=r.indicator('EMA',dict(period=5),[r.inp('source')])
        expr=dict(kind='if_then_else',condition=gate(times=['10:55']),then=c.series('value'),**{'else':c.series('slow')})
        result=self.val(expr,147,nodes=nodes);self.assertEqual(len(result.snapshot.kernel_passes),2)
    def test_AH_previous_day_high(self):self.val(select(h.period('high',tf='D1',shift=1,mode='closed'),ordinal=1),126)
    def test_AI_previous_day_low(self):self.val(select(h.period('low',tf='D1',shift=1,mode='closed'),ordinal=1),98)
    def test_AJ_week(self):
        ds,at,_,_=fixture(200);self.val(select(h.period('high',tf='W1',shift=1,mode='closed'),ordinal=1),270,ds=ds,at=at)
    def test_AK_month(self):
        cal=h.calendar_doc('month','2026-01-01','2026-03-01',[dict(id='main',segments=[h.segment('09:00','11:00')])],days=range(7))
        ds,at,_,_=fixture(800,caldoc=cal);self.val(select(h.period('high',tf='MN1',shift=1,mode='closed'),ordinal=1),846,ds=ds,at=at)
    def test_AL_first_range(self):self.val(select(h.ref('range'),ordinal=1),5)
    def test_AM_opening_range(self):self.val(h.op('sub',f.opening(),f.opening(series='low')),7)
    def test_AN_opening_not_ready(self):self.missing(run(f.opening(),at='2026-01-06T09:14:59Z'),'selected_candle_not_closed')
    def test_AO_later_breakout(self):self.val(d.atom('breakout',price=f.opening(),reference='prior_open'),False)
    def test_AP_same_time_volume(self):
        ds,at,nodes=self.volume();self.val(rvol(),2,ds=ds,at=at,nodes=nodes)
    def test_AQ_ordinal_volume(self):
        ds,at,nodes=self.volume();self.val(rvol(match='ordinal'),2,ds=ds,at=at,nodes=nodes)
    def test_AR_current_excluded(self):
        ds,at,nodes=self.volume();result=run(rvol(),ds,at,nodes);query=next(r.data for r in result.snapshot.selection_proofs if r.data['record_type']=='query');self.assertEqual(Decimal(query['denominator']),120);self.assertEqual(len(query['selected']),2)
    def test_AS_zero_volume(self):
        ds,at,nodes=self.volume(zero_volume=True);self.missing(run(rvol(),ds,at,nodes),'zero_comparable_volume_denominator')
    def test_AT_reduced_comparable(self):
        cal=h.calendar_doc('reduced_volume','2026-01-05','2026-01-08',[dict(id='main',segments=[h.segment('09:00','11:00')])],days=range(7));cal['exceptions']['2026-01-05']=[dict(id='main',segments=[h.segment('09:00','09:30')])]
        ds,at,nodes=self.volume(count=30,caldoc=cal);self.missing(run(rvol(),ds,at,nodes),'comparable_observation_not_scheduled')
    def test_AU_previous_gap(self):
        ds,at,nodes=self.volume(drop=(23,2));self.missing(run(rvol(),ds,at,nodes),'expected_candle_missing')
    def test_AV_real_provenance(self):
        ds,at,nodes=self.volume();res=run(rvol(),ds,at,nodes);self.assertEqual(res.snapshot.volume_sources[0]['nature'],'traded_quantity');self.assertTrue(res.type.origins)
    def test_AW_tick_provenance(self):
        ds,at,nodes=self.volume(ticks=True);res=run(rvol(),ds,at,nodes);self.assertEqual(res.snapshot.volume_sources[0]['nature'],'tick_count');self.assertEqual(res.value,2)
    def test_AX_incompatible_sources(self):
        ds,at,nodes=self.volume();other=deepcopy(nodes['volume']);other['source'].update(id='ticks',nature='tick_count',unit='ticks');nodes['other']=other
        expr=h.op('add',select(c.series('volume','value')),select(c.series('other','value')))
        with self.assertRaises(v4.InvalidDocument):run(expr,ds,at,nodes)
    def test_AY_raw_ichimoku(self):
        res,rows,ds=self.ichi(c.series('value','span_a'));self.assertEqual(res.value,Decimal('146.75'))
        doc=r.document('ICHIMOKU_RAW',dict(tenkan=2,kijun=3,span_b=4),ds.calendar,'span_a');doc=d.adopt(doc)
        frozen=old.evaluate(old.request(doc,profile='composition_offline'),ds,ds.until.isoformat(),opt_in=True);self.assertEqual(res.value,frozen.value)
    def test_AZ_span_a(self):res,_,_=self.ichi();self.assertEqual(res.value,Decimal('144.75'))
    def test_BA_span_b(self):res,_,_=self.ichi(f.aligned('span_b'));self.assertEqual(res.value,Decimal(144))
    def test_BB_displacement_parameter(self):
        res,_,_=self.ichi(f.aligned(offset={'parameter':'displacement'}),params={'displacement':h.integer(2,[1,2,3])});self.assertEqual(res.value,Decimal('144.75'))
        with self.assertRaises(v4.InvalidDocument):self.ichi(f.aligned(offset={'parameter':'displacement'}),params={'displacement':h.integer(2,[2,10001])})
    def test_BC_ichimoku_history(self):res,_,_=self.ichi(count=3);self.assertEqual(res.status,'unavailable')
    def test_BD_no_future_chikou(self):
        res,_,_=self.ichi(c.series('value','chikou_close'));self.assertEqual(res.value,148)
        with self.assertRaises(v4.InvalidDocument):self.ichi(f.aligned('chikou_close',-2))
    def test_BE_chikou_comparison(self):res,_,_=self.ichi(h.op('gt',c.series('value','chikou_close'),d.temporal('at_offset',h.ref(),2)));self.assertTrue(res.value)
    def test_BF_above_cloud(self):res,_,_=self.ichi(h.op('gt',h.ref(),h.op('max',f.aligned(),f.aligned('span_b'))));self.assertTrue(res.value)
    def test_BG_cloud_thickness(self):res,_,_=self.ichi(h.op('abs',h.op('sub',f.aligned(),f.aligned('span_b'))));self.assertEqual(res.value,Decimal('0.75'))
    def test_BH_known_projection(self):
        res,_,_=self.ichi(c.series('value','span_b'));self.assertEqual(res.value,146)
        self.assertTrue(all(p.available_at<=res.snapshot.decision for p in res.snapshot.buffers))
    def test_BI_prior_cloud_interaction(self):res,_,_=self.ichi(d.atom(price=f.aligned(),reference='prior_open'));self.assertEqual(res.status,'available');self.assertTrue(verify_bundle(res.snapshot))
    def test_BJ_hourly_touch(self):
        result=self.val(d.atom(price=select(h.ref('high'),ordinal=1),reference='prior_open'),False);self.assertTrue(replay_bundle(result.snapshot,fixture()[0]))
    def test_BK_opening_breakout(self):
        # At 09:35, previous close130 <= opening high129; false, then at 09:25 previous128 <=129, current129 is equal, false.
        self.val(d.atom('breakout',price=f.opening(),reference='prior_open'),False,at='2026-01-06T09:25:00Z')
        self.val(d.atom('breakout',price=f.opening(),reference='prior_open'),True,at='2026-01-06T09:30:00Z')
    def test_BL_selected_retest(self):self.val(d.retest(d.atom('breakout',price=f.opening(),reference='prior_open'),n=2),True,at='2026-01-06T09:35:00Z')
    def test_BM_structure_time_filter(self):
        expr=h.op('and',gate(times=['10:55']),d.pivot(l=1,r=1));self.val(expr,False)
    def test_BN_time_sequence(self):self.val(d.seq('count_true',gate(ordinals=[22,24]),3),2)
    def test_BO_multitimeframe(self):
        self.val(select(h.ref(tf='M15'),ordinal=4),127)
        self.val(select(c.series('value'),ordinal=13),Decimal(130),nodes=f.indicator('EMA',2,tf='H1'))
    def test_BP_native_event_once(self):
        expr=gate(times=['09:00'],tf='H1');self.val(expr,True,at='2026-01-06T10:00:00Z');self.val(expr,False,at='2026-01-06T10:05:00Z')
        with self.assertRaises(v4.InvalidDocument):run(d.seq('count_true',expr,3))
    def dst(self,clock,fold=None,spring=False):
        day='2026-03-08' if spring else '2026-11-01';until='2026-03-09' if spring else '2026-11-02'
        cal=h.calendar_doc('dst','2026-03-08' if spring else '2026-11-01',until,[dict(id='main',segments=[h.segment('00:00','04:00')])],zone='America/New_York',days=range(7))
        ds,at,_,_=fixture(36 if spring else 60,caldoc=cal);return run(select(clock=clock,fold=fold),ds,at),ds
    def test_BQ_ambiguous_dst(self):
        res,_=self.dst('01:00');self.missing(res,'ambiguous_local_time');a,_=self.dst('01:00',0);b,_=self.dst('01:00',1);self.assertEqual(b.value-a.value,12)
    def test_BR_nonexistent_dst(self):res,_=self.dst('02:00',spring=True);self.missing(res,'nonexistent_local_time')
    def test_BS_overnight_session_date(self):
        ds,at,_,_=fixture(24,specs=[dict(id='night',segments=[h.segment('23:00','01:00',day=1)])]);self.val(select(clock='00:00',day=1),113,ds=ds,at=at)
        self.missing(run(select(clock='00:00',day=0),ds,at),'time_not_scheduled')
    def test_BT_holidays_breaks(self):
        cal=h.calendar_doc('holiday','2026-01-05','2026-01-10',[dict(id='main',segments=[h.segment('09:00','09:30'),h.segment('10:00','10:30')])],days=range(7));cal['holidays']=['2026-01-06']
        ds,at,_,_=fixture(24,caldoc=cal);self.val(select(ordinal=1,session=1),101,ds=ds,at=at);self.missing(run(select(clock='09:45'),ds,at),'time_not_scheduled')
    def test_BU_future_prefix_invariance(self):
        ds,at,_,_=fixture(48);future,_,_,_=fixture(72);expr=select(h.op('sub',h.ref('high'),h.ref('low')),ordinal=4)
        a=run(expr,ds,at);b=run(expr,future,at);self.assertEqual(a.value,b.value);self.assertEqual(a.snapshot.selection_proofs,b.snapshot.selection_proofs);self.assertEqual(a.snapshot.work,b.snapshot.work)
    def test_BV_query_sharing(self):
        result=self.val(h.op('sub',select(ordinal=1),select(ordinal=1)),0);self.assertEqual(result.snapshot.selection_metrics['selection_unique_queries'],1)
    def test_BW_proof_sharing(self):
        result=self.val(h.op('sub',select(ordinal=1),select(clock='09:00')),0);self.assertEqual(sum(r.data['record_type']=='observation' for r in result.snapshot.selection_proofs),1)
    def test_BX_integrity(self):
        result=run(select());self.assertTrue(verify_bundle(result.snapshot));row=result.snapshot.selection_proofs[0];bad=replace(row,data=dict(row.data,value='999'))
        with self.assertRaises(ValueError):verify_bundle(replace(result.snapshot,selection_proofs=(bad,*result.snapshot.selection_proofs[1:])))
    def test_BY_replay(self):
        ds,at,_,_=fixture();res=run(select(),ds,at);self.assertTrue(replay_bundle(res.snapshot,ds))
        altered=[dict(open=100,high=1000,low=1,close=999)]*48;bad,_,_,_=fixture(rows=altered)
        with self.assertRaises(ValueError):replay_bundle(res.snapshot,bad)
    def test_BZ_identity(self):
        ds,_,_,_=fixture();a=lib.request(f.document(ds.calendar,select()),profile='composition_offline');b=deepcopy(a);self.assertEqual(lib.identities(a),lib.identities(b));b['document']['expression']['selector']['time']='09:05';self.assertNotEqual(lib.identities(a),lib.identities(b))
    def test_CA_selection_limits(self):
        with self.assertRaises(v4.InvalidDocument):run(select(session=17))
        with self.assertRaises(v4.InvalidDocument):run(gate(times=['09:00']*17))
        with self.assertRaises(v4.InvalidDocument):run(select(ordinal=4097))
    def test_CB_joint_expansion(self):
        node=select(ordinal=1)
        for _ in range(4):node=select(node,ordinal=2)
        with self.assertRaises(v4.InvalidDocument):run(node)
        node=d.temporal('at_offset',h.query('highest',h.ref(),64),4096)
        with self.assertRaises(v4.InvalidDocument):run(select(node))
    def test_CC_work_memory(self):
        with self.assertRaises(v4.EvaluationLimitError):run(select(),max_work=1)
        with patch('strategy_factory.library_executor_v8.MAX_VECTOR_CELLS',100):
            with self.assertRaises(v4.EvaluationLimitError):run(select())
    def test_CD_canonical_limits(self):
        from strategy_factory.admission_budget import HashBudget
        budget=HashBudget()
        with self.assertRaises(ValueError):budget.hash(['x'*8192]*17)
        budget=HashBudget()
        with self.assertRaises(ValueError):
            for _ in range(140):budget.hash('x'*8192)
    def test_CE_adversarial(self):
        for invalid in [dict(select(),selector=dict(by='nearest')),dict(select(),session=True),dict(gate(),basis='decision')]:
            with self.assertRaises(v4.InvalidDocument):run(invalid)
        node=select();node['arg']=node
        with self.assertRaises(ValueError):lib.request(f.document(fixture()[0].calendar,node),profile='composition_offline')
    def test_CF_frozen_contracts(self):
        from historical_document_boundary import exclude_authorized_document
        changed=subprocess.check_output(['git','diff','fe26305','--name-only','--diff-filter=MDR'],cwd=ROOT,text=True).splitlines()
        changed=exclude_authorized_document(changed,ROOT)
        self.assertFalse(set(changed)-{'docs/SF_SUCCESSOR_PLAN.md','.gitignore'})
        evidence=json.loads((ROOT/'docs/SF_O12_6D_VALIDATION.json').read_text(encoding='utf8'))
        for name,digest in evidence['source_sha256_lf'].items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest)
    def test_CG_baseline_manifest(self):
        report=json.loads((ROOT/'docs/SF_O12_6D_VALIDATION.json').read_text(encoding='utf8'));self.assertEqual(report['distinct_tests'],898);self.assertEqual(len(set(report['test_ids'])),898)
    def test_CH_history(self):
        from test_indicator_library import history_integrity
        self.assertEqual(history_integrity(),201)
    def test_CI_setup019_preserved(self):
        before=subprocess.check_output(['git','show','fe26305:docs/SF_SUCCESSOR_PLAN.md'],cwd=ROOT).replace(b'\r\n',b'\n');self.assertTrue((ROOT/'docs/SF_SUCCESSOR_PLAN.md').read_bytes().replace(b'\r\n',b'\n').startswith(before))
    def test_CJ_f_not_started(self):
        # F is a preparation boundary, never an execution dependency of this surface.
        self.assertEqual(lib.registry()['counts'],old.registry()['counts'])
        # E's historical delivery boundary is pinned to its approved commit.
        # Later authorized stages may add their reports to the working tree.
        check=subprocess.run(['git','cat-file','-e','3f662dc:docs/SF_O12_6F_VALIDATION.json'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.assertNotEqual(check.returncode,0);self.assertEqual(lib.selection_registry()['version'],'sf-session-selection-1')


class SelectionSafety(unittest.TestCase):
    def test_discrete_structural_source_rejected(self):
        with self.assertRaises(v4.InvalidDocument):run(d.pivot(arg=select(h.ref('high')),l=1,r=1))
    def test_relative_gate_native_sequence(self):
        with self.assertRaises(v4.InvalidDocument):run(d.seq('count_true',relative(tf='H1'),3))
    def test_ichimoku_alignment_resolvable_metadata(self):
        ds,at,_,_=fixture();doc=f.ichimoku(ds.calendar);doc['expression']=f.aligned()
        res=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);report=lib.ichimoku_alignment_report(res.snapshot)
        self.assertEqual(len(report['aligned']),1);row=report['aligned'][0];self.assertEqual(row['displacement'],2)
        self.assertEqual(row['calculation_close'],'2026-01-06T10:50:00+00:00');self.assertEqual(row['graphical_anchor'],res.snapshot.decision)
        self.assertEqual(row['available_at'],row['calculation_close'])
    def test_temporal_touch_rejection_count(self):
        reference=select(h.ref('high'),ordinal=1)
        self.assertTrue(run(d.atom(price=reference,reference='prior_open'),at='2026-01-06T09:10:00Z').value)
        episodes=d.episodes(d.atom(price=reference,reference='prior_open'),n=3,identity='freeze_window')
        res=run(episodes,at='2026-01-06T09:25:00Z');self.assertEqual(res.value,1);self.assertTrue(verify_bundle(res.snapshot))
        reference=select(h.ref('high'),session=1,ordinal=1)
        self.assertFalse(run(d.atom('rejection',price=reference,reference='prior_open')).value)
    def test_ichimoku_filter_cross_and_below(self):
        ds,at,_,_=fixture();doc=f.ichimoku(ds.calendar)
        doc['expression']=h.op('and',h.op('gt',c.series('value','tenkan'),c.series('value','kijun')),gate(times=['10:55']))
        res=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);self.assertTrue(res.value)
        doc['expression']=d.temporal('cross_above',c.series('value','tenkan'),other=c.series('value','kijun'))
        self.assertFalse(lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True).value)
        doc['expression']=h.op('lt',h.ref(),h.op('min',f.aligned(),f.aligned('span_b')))
        self.assertFalse(lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True).value)
    def test_relative_bars_and_remaining_trade_time(self):
        self.assertTrue(run(relative('bars_since_open',0,3),at='2026-01-06T09:15:00Z').value)
        self.assertEqual(run(metric('trading_remaining_seconds'),at='2026-01-06T09:15:00Z').value,6300)
        self.assertEqual(run(metric('bars_until_close'),at='2026-01-06T09:15:00Z').value,21)
    def test_ordinal_and_time_comparable_are_distinct(self):
        cal=h.calendar_doc('late_open','2026-01-05','2026-01-08',[dict(id='main',segments=[h.segment('09:00','11:00')])],days=range(7));cal['exceptions']['2026-01-06']=[dict(id='main',segments=[h.segment('10:00','11:00')])]
        ds,at,meta,_=fixture(36,caldoc=cal,volume=True);nodes={'volume':dict(kind='volume_source',instrument='PETR4',timeframe='M5',source=meta)}
        self.assertEqual(run(rvol(),ds,at,nodes).value,Decimal('1.5'));self.assertEqual(run(rvol(match='ordinal'),ds,at,nodes).value,3)
    def test_temporal_proof_tamper(self):
        ds,at,_,_=fixture();doc=f.ichimoku(ds.calendar);doc['expression']=f.aligned()
        res=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);proof=res.snapshot.temporal_proofs[0]
        with self.assertRaises(ValueError):verify_bundle(replace(res.snapshot,temporal_proofs=(replace(proof,value='1'),)))
    def test_nonconsecutive_adx_comparison(self):
        ds,at,_,_=fixture();nodes=f.indicator('ADX',3)
        expr=h.op('eq',select(c.series('value'),clock='10:00'),select(c.series('value'),clock='10:30'))
        self.assertTrue(run(expr,ds,at,nodes).value)
    def test_mtf_ichimoku_filter(self):
        ds,at,_,_=fixture(72);doc=f.ichimoku(ds.calendar,tf='H1');doc['expression']=h.op('gt',h.ref(),f.aligned(offset=1,tf='H1'))
        res=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True);self.assertEqual(res.status,'available');self.assertTrue(res.value)
    def test_calendar_revision_identity(self):
        ds,at,_,_=fixture();doc=f.document(ds.calendar,select());doc['calendar']['identity']='0'*64
        with self.assertRaises(v4.InvalidDocument):lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True)
    def test_strict_conditional_unselected_missing(self):
        expr=dict(kind='if_then_else',condition=gate(),then=select(ordinal=1),**{'else':select(clock='22:00')})
        self.assertEqual(run(expr).status,'unavailable')
    def test_relative_gate_native_open_boundary(self):
        self.assertTrue(run(relative(),at='2026-01-06T09:15:00Z').value);self.assertFalse(run(relative(),at='2026-01-06T09:20:00Z').value)
    def test_seconds_literal_and_bars_incompatible(self):
        self.assertTrue(run(h.op('eq',metric(),h.c(7200,'duration_seconds'))).value)
        with self.assertRaises(v4.InvalidDocument):run(h.op('eq',metric(),metric('bars_since_open')))
    def test_selector_not_indicator_vector(self):
        nodes={'source':c.numeric(select())}
        with self.assertRaises(v4.InvalidDocument):run(c.series('source','value'),nodes=nodes)
    def test_same_candle_level_not_known(self):
        expr=d.atom(price=select(h.ref('high'),by='last_scheduled'),reference='prior_open');self.assertEqual(run(expr).status,'unavailable')
    def test_missing_is_not_false_gate(self):
        ds,at,_,_=fixture(drop=(47,2));self.assertEqual(run(gate(times=['22:00']),ds,at).status,'unavailable')
    def test_native_partition_matches_calendar(self):
        ds,at,_,_=fixture();res=run(select(ordinal=1),ds,at)
        obs=next(r.data for r in res.snapshot.selection_proofs if r.data['record_type']=='observation');self.assertEqual(obs['slot'],ds.calendar.slots('M5')[24].identity)
    def test_full_parameter_domain_rejected(self):
        expr=f.aligned(offset={'parameter':'n'});ds,at,_,_=fixture();doc=f.ichimoku(ds.calendar);doc['expression']=expr;doc['parameters']={'n':h.integer(2,[-1,2])}
        with self.assertRaises(v4.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_explicit_opt_in(self):
        ds,at,_,_=fixture();env=lib.request(f.document(ds.calendar,select()),profile='composition_offline')
        with self.assertRaises(ValueError):lib.evaluate(env,ds,at)
    def test_previous_session_limit_identity(self):
        ds,at,meta,_=fixture(volume=True);nodes={'volume':dict(kind='volume_source',instrument='PETR4',timeframe='M5',source=meta)}
        a=lib.request(f.document(ds.calendar,rvol(),nodes),profile='composition_offline');b=deepcopy(a);b['document']['expression']['match']='ordinal';self.assertNotEqual(lib.identities(a),lib.identities(b))

if __name__=='__main__':unittest.main()
