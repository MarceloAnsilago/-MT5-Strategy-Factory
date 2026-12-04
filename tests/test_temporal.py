"""Temporal acceptance vectors A--AW and independent adversarial assertions."""
from temporal_fixtures import *
from pathlib import Path
import hashlib,json,unittest
from strategy_factory import expressions_v4 as errors,library_plan_v4 as plan,temporal_types as types
from strategy_factory.research import temporal_contract as contract
from test_indicator_library import history_integrity
ROOT=Path(__file__).resolve().parents[1]

class TemporalAcceptance(unittest.TestCase):
    def cross(self,kind,values,opens):return run(temporal(kind),values,opens).value
    def check(self,kind,values,n,expected,arg=None):
        result=run(temporal(kind,arg,n),values);self.assertEqual(result.status,'available',result.snapshot.unavailable);self.assertEqual(result.value,expected);return result
    def reject(self,expr,nodes=None):
        ds,at=vector([1,2,3]);doc=document(ds.calendar,expr,nodes)
        with self.assertRaises((ValueError,errors.InvalidDocument)):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_A_cross_above(self):self.assertTrue(self.cross('cross_above',[9,11],[10,10]))
    def test_B_cross_below(self):self.assertTrue(self.cross('cross_below',[11,9],[10,10]))
    def test_C_prior_equality(self):self.assertTrue(self.cross('cross_above',[10,11],[10,10]));self.assertTrue(self.cross('cross_below',[10,9],[10,10]))
    def test_D_current_equality(self):self.assertFalse(self.cross('cross_above',[9,10],[10,10]));self.assertFalse(self.cross('cross_below',[11,10],[10,10]))
    def test_E_already_above(self):self.assertFalse(self.cross('cross_above',[11,12],[10,10]))
    def test_F_multiple_equalities(self):self.assertFalse(self.cross('cross_above',[10,10,10],[10,10,10]));self.assertTrue(self.cross('cross_above',[10,10,11],[10,10,10]))
    def test_G_indicator_cross(self):
        ds,at=vector([10,9,8,12]);nodes={'source':c.numeric(),'ema':r.indicator('EMA',dict(period=2),[r.inp('source')]),'slow':r.indicator('EMA',dict(period=3),[r.inp('source')])}
        result=run(temporal('cross_above',c.series('ema'),other=c.series('slow')),ds=ds,at=at,nodes=nodes)
        # Fast EMA: seed9.5, then8.5, then65/6; slow EMA: seed9, then10.5.
        self.assertTrue(result.value);self.assertEqual(len(result.snapshot.kernel_passes),2)
    def test_H_compound_cross(self):
        self.assertTrue(run(temporal('cross_above',h.op('sub',h.ref(),h.ref('open')),other=h.c(0,'distance','PETR4')),[9,11],[10,10]).value)
    def test_I_explicit_mtf(self):
        ds,at,_=fixture();expr=temporal('cross_above',h.ref(),other=h.ref(tf='H1'));result=run(expr,ds=ds,at=at)
        from strategy_factory import expressions_v4 as old
        # Independent point snapshots of the frozen calendar evaluator.
        p=result.snapshot.temporal_proofs[0];values=[]
        for when in p.references:
            values.append([old.evaluate(h.doc(x,ds.calendar),ds,when,opt_in=True).value for x in (h.ref(),h.ref(tf='H1'))])
        self.assertEqual(result.value,values[0][0]<=values[0][1] and values[1][0]>values[1][1]);self.assertEqual(p.sampling_timeframe,'M5')
    def test_J_price_delta(self):self.check('delta',[10,12,15],2,Decimal(5))
    def test_K_indicator_delta(self):
        ds,at=vector([10,9,8,12]);nodes={'source':c.numeric(),'sma':r.indicator('SMA',dict(period=2),[r.inp('source')])}
        result=run(temporal('delta',c.series('sma')),ds=ds,at=at,nodes=nodes);self.assertEqual(result.value,Decimal('1.5'))
    def test_L_compound_delta(self):self.check('delta',[10,12,15],2,Decimal(10),h.op('mul',h.ref(),h.c(2)))
    def test_M_volume_delta(self):
        from test_volume_indicators import datasets,raw_document
        ds,at,_=datasets();doc=adopt(raw_document(ds.calendar));doc['expression']=temporal('delta',doc['expression']);result=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True)
        self.assertEqual(result.status,'available');self.assertEqual(result.type.kind,'signed_volume');self.assertTrue(result.type.origins)
    def test_N_positive_roc(self):self.check('roc_temporal',[10,11,12],2,Decimal(20))
    def test_O_negative_return(self):self.check('roc_temporal',[10,9,8],2,Decimal(-20))
    def test_P_zero_denominator(self):
        result=run(temporal('roc_temporal'),[0,3]);self.assertEqual(result.status,'unavailable');self.assertEqual(result.snapshot.temporal_proofs[0].reason,'undefined_temporal_roc')
    def test_Q_signed_refusal(self):
        result=run(temporal('roc_temporal'),[-2,-1]);self.assertEqual(result.status,'unavailable');self.assertEqual(result.snapshot.temporal_proofs[0].reason,'temporal_domain_violation')
    def test_R_parameter_history(self):
        ds,at=vector([10,12,15]);doc=document(ds.calendar,temporal('delta',n={'parameter':'n'}));doc['parameters']={'n':h.integer(1,[1,2])}
        env=lib.request(doc,profile='composition_offline');self.assertEqual(lib.evaluate(env,ds,at,opt_in=True).value,3)
        self.assertEqual(plan.temporal_requirements(env)['variants'][0]['operators'][0]['maximum_path_observations'],3)
    def test_S_rising(self):self.check('rising',[1,2,3,4],3,True)
    def test_T_falling(self):self.check('falling',[4,3,2,1],3,True)
    def test_U_positive_delta_not_rising(self):self.check('delta',[1,3,2],2,Decimal(1));self.check('rising',[1,3,2],2,False)
    def test_V_ties(self):self.check('rising',[1,2,2],2,False);self.check('falling',[3,2,2],2,False)
    def test_W_transition_count(self):
        result=run(temporal('rising',n=3),[1,2,3]);self.assertEqual(result.status,'unavailable')
        p=self.check('rising',[1,2,3,4],3,True).snapshot.temporal_proofs[0];self.assertEqual(len(p.expected_observations),4)
    def test_X_compound_indicator_sequence(self):
        ds,at=vector([1,2,3,4,5]);nodes={'source':c.numeric(),'sma':r.indicator('SMA',dict(period=2),[r.inp('source')])}
        self.assertTrue(run(temporal('rising',h.op('mul',c.series('sma'),h.c(2)),2),ds=ds,at=at,nodes=nodes).value)
    def test_Y_endpoint_slope(self):self.check('slope_endpoints',[2,8,10],2,Decimal(4))
    def test_Z_distinct_ols(self):
        self.check('slope_endpoints',[0,9,1,6],3,Decimal(2));self.assertNotEqual(Decimal(2),Decimal('1')) # OLS numerator5/denominator5=1
    def test_AA_slope_unit(self):
        result=self.check('slope_endpoints',[2,8,10],2,Decimal(4));self.assertEqual(result.type.kind,'price_per_bar');self.assertEqual(result.type.rate_context,('PETR4','M5'))
    def test_AB_boolean_changed(self):self.check('changed',[1,3],1,True,h.op('gt',h.ref(),h.c(2,'price','PETR4')))
    def test_AC_numeric_changed(self):self.check('changed',[1,3],1,True)
    def test_AD_unchanged(self):self.check('changed',[3,3],1,False)
    def test_AE_whole_offset(self):
        result=run(temporal('at_offset',h.op('sub',h.ref(),h.ref('open')),1),[10,20],[3,8]);self.assertEqual(result.value,7)
        self.check('at_offset',[1,2],0,Decimal(2))
    def test_AF_nested(self):self.check('delta',[1,3,6],1,Decimal(1),temporal('delta'))
    def test_AG_shared_buffer(self):
        ds,at=vector([10,9,8,12]);nodes={'source':c.numeric(),'a':r.indicator('SMA',dict(period=2),[r.inp('source')]),'b':r.indicator('SMA',dict(period=2),[r.inp('source')])}
        result=run(h.op('eq',temporal('delta',c.series('a')),temporal('delta',c.series('b'))),ds=ds,at=at,nodes=nodes)
        self.assertTrue(result.value);self.assertEqual(len(result.snapshot.kernel_passes),1);self.assertEqual(result.snapshot.temporal_queries,1)
    def test_AH_shared_query(self):
        expr=temporal('delta');result=run(h.op('eq',expr,deepcopy(expr)),[1,2]);self.assertEqual(result.snapshot.temporal_queries,1);self.assertGreater(result.snapshot.temporal_shared,0)
    def test_AI_insufficient(self):self.assertEqual(run(temporal('delta',n=3),[1,2]).status,'unavailable')
    def test_AJ_expected_gap(self):
        ds,at=vector([1,2,3],drop=(1,2));result=run(temporal('delta',n=2),ds=ds,at=at);self.assertEqual(result.status,'unavailable')
    def test_AK_sessions(self):
        self.check('delta',list(range(1,26)),1,Decimal(1))
    def test_AL_overnight(self):
        from strategy_factory.research.trading_calendar import TradingCalendar
        from strategy_factory.research.causal_dataset import CausalDataset
        from strategy_factory.research.calendar_series import CalendarDataset
        cal=TradingCalendar(h.calendar_doc('night','2026-01-05','2026-01-09',[dict(id='night',segments=[h.segment('23:00','01:00',1)])],days=range(7)))
        raw=[]
        from datetime import datetime,timedelta,timezone
        start=datetime(2026,1,5,23,tzinfo=timezone.utc)
        for i in range(120):raw.append(dict(time=(start+timedelta(minutes=i)).isoformat(),open=i//5+1,high=i//5+2,low=i//5+0.5,close=i//5+1,tick_volume=1,volume=1,spread=0))
        ds=CalendarDataset(CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=raw),timezone_label='UTC',availability='synthetic_nominal_close'),cal,coverage_from=start.isoformat(),coverage_until=(start+timedelta(minutes=120)).isoformat())
        self.assertEqual(run(temporal('delta'),ds=ds,at=ds.until.isoformat()).value,1)
    def test_AM_future_invariance(self):
        ds,at=vector([1,3]);larger,_=vector([1,3,99]);expr=temporal('delta');a=run(expr,ds=ds,at=at);b=run(expr,ds=larger,at=at)
        self.assertEqual(a.snapshot.temporal_proofs,b.snapshot.temporal_proofs);self.assertEqual(a.value,b.value)
    def test_AN_boolean_origins(self):
        from strategy_factory.integrated_types import BooleanOrigin
        a=types.ValueType('boolean',None,None,(BooleanOrigin('PETR4','M5','x','a','p'),),())
        b=types.ValueType('boolean',None,None,(BooleanOrigin('PETR4','H1','y','b','q'),),())
        self.assertEqual(len(types.temporal_type('changed',[types.boolean(a,b)],('PETR4','M5')).origins),2)
    def test_AO_dimensions(self):self.reject(temporal('cross_above',h.ref(),other=h.c(2)));self.reject(temporal('delta',h.op('gt',h.ref(),h.c(2,'price','PETR4'))))
    def test_AP_expansion(self):self.reject(temporal('delta',temporal('delta',n=64),64))
    def test_AQ_budgets(self):
        ds,at=vector([1,2,3]);env=lib.request(document(ds.calendar,temporal('delta')),profile='composition_offline')
        with self.assertRaises(errors.EvaluationLimitError):lib.evaluate(env,ds,at,opt_in=True,max_work=1)
        from unittest.mock import patch
        with patch('strategy_factory.library_executor_v4.MAX_VECTOR_CELLS',1):
            with self.assertRaises(errors.EvaluationLimitError):lib.evaluate(env,ds,at,opt_in=True)
    def test_AR_identities(self):
        ds,at=vector([1,2,3]);doc=document(ds.calendar,temporal('delta',n={'parameter':'n'}));doc['parameters']={'n':h.integer(1,[1,2])}
        a=lib.identities(lib.request(doc,profile='composition_offline'));doc['parameters']['n']['value']=2;b=lib.identities(lib.request(doc,profile='composition_offline'))
        self.assertEqual(a['structure'],b['structure']);self.assertNotEqual(a['assignment'],b['assignment']);self.assertNotEqual(a['expression'],b['expression'])
    def test_AS_old_contracts(self):
        report=json.loads((ROOT/'docs/SF_O12_5F_3_VALIDATION.json').read_text(encoding='utf8'))
        for name,digest in report['source_sha256_lf'].items():self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest,name)
    def test_AT_previous_509(self):self.assertEqual(json.loads((ROOT/'docs/SF_O12_5F_3_VALIDATION.json').read_text(encoding='utf8'))['distinct_tests'],509)
    def test_AU_201_historical(self):self.assertEqual(history_integrity(),201)
    def test_AV_setup_formal_block(self):
        text=(ROOT/'docs/SF_SUCCESSOR_PLAN.md').read_text(encoding='utf8');self.assertIn('Setup019',text);self.assertIn('SF-O12.6A',text)
    def test_AW_boolean_preparation(self):
        self.assertFalse({'count_true','bars_since','consecutive_true','all_true','any_true'} & set(lib.temporal_registry()['operators']))

class TemporalAdversarial(unittest.TestCase):
    def reject(self,expr):return TemporalAcceptance.reject(self,expr)
    def test_closed_zero_rejected(self):self.reject(temporal('delta',h.ref(shift=0)))
    def test_forming_rejected(self):self.reject(temporal('delta',h.ref(shift=0,mode='forming')))
    def test_negative_offset(self):self.reject(temporal('at_offset',n=-1))
    def test_float_period(self):self.reject(temporal('delta',n=1.5))
    def test_boolean_period(self):self.reject(temporal('delta',n=True))
    def test_domain_maximum(self):self.reject(temporal('rising',n=65))
    def test_depth(self):self.reject(temporal('delta',temporal('delta',temporal('delta',temporal('delta')))))
    def test_unknown_formula(self):
        expr=temporal('delta');expr['formula']='guess';self.reject(expr)
    def test_unknown_sampling(self):
        expr=temporal('delta');expr['sampling']='last_valid';self.reject(expr)
    def test_roc_path_not_just_endpoints(self):self.assertEqual(run(temporal('roc_temporal',n=2),[2,-1,3]).status,'unavailable')
    def test_all_fields(self):
        for field in ('open','high','low','close','range','body','upper_wick','lower_wick','median','typical','weighted'):
            result=run(temporal('delta',h.ref(field)),[2,3]);self.assertEqual(result.status,'available',field)
    def test_rate_sampling_mismatch(self):
        a=types.temporal_type('slope_endpoints',[types.ValueType('price','PETR4')],('PETR4','M5'));b=types.temporal_type('slope_endpoints',[types.ValueType('price','PETR4')],('PETR4','H1'))
        with self.assertRaises(ValueError):types.compatible(a,b)
    def test_no_cross_boolean(self):self.reject(temporal('cross_above',h.c(True,'boolean'),other=h.c(False,'boolean')))
    def test_query_cap(self):
        from unittest.mock import patch
        with patch.object(contract,'MAX_QUERIES',0):
            with self.assertRaises(errors.EvaluationLimitError):run(temporal('delta'),[1,2])
    def test_strict_missing_even_false_cross(self):
        ds,at=vector([1,2],drop=(0,2));self.assertEqual(run(temporal('cross_above',other=h.c(999,'price','PETR4')),ds=ds,at=at).status,'unavailable')
    def test_no_global_query_cache(self):
        a=run(temporal('delta'),[1,2]);b=run(temporal('delta'),[3,8]);self.assertEqual((a.value,b.value),(1,5));self.assertEqual(b.snapshot.temporal_queries,1)

    def test_mtf_ema_closed_oracle(self):
        from measure_temporal import scenarios
        from strategy_factory import expressions_v4 as old
        ds,at,meta=fixture();doc=scenarios(ds,meta)['mtf_cross'];from datetime import datetime,timedelta;at=(datetime.fromisoformat(at.replace('Z','+00:00'))-timedelta(minutes=5)).isoformat();result=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True)
        p=result.snapshot.temporal_proofs[0];pairs=[]
        for when in p.references:
            pairs.append([old.evaluate(h.doc(expr,ds.calendar),ds,when,opt_in=True).value for expr in (h.ref(),h.ind('EMA',20,tf='H1'))])
        self.assertEqual(result.value,pairs[0][0]<=pairs[0][1] and pairs[1][0]>pairs[1][1]);self.assertEqual(pairs[0][1],pairs[1][1])
    def test_boolean_offset(self):
        self.assertFalse(run(temporal('at_offset',h.op('gt',h.ref(),h.c(2,'price','PETR4')),1),[1,3]).value)
    def test_registered_roc_preserved(self):
        from strategy_factory.research import recurrent_indicators as k
        self.assertEqual(lib.registry()['counts'],{'public':53,'private':30})
        self.assertNotEqual(k.FORMULAS['ROC'],contract.FORMULAS['roc_temporal'])
    def test_signed_volume_static_refusal(self):
        t=types.ValueType('signed_volume','PETR4')
        with self.assertRaises(ValueError):types.temporal_type('roc_temporal',[t],('PETR4','M5'))
    def test_proof_budget_is_limit(self):
        from unittest.mock import patch
        with patch('strategy_factory.research.temporal_runtime.HashBudget') as budget:
            budget.return_value.bytes=0;budget.return_value.hash.side_effect=ValueError('absolute canonicalization byte budget')
            with self.assertRaises(errors.EvaluationLimitError):run(temporal('delta'),[1,2])
    def test_offset_upper_bound(self):self.reject(temporal('at_offset',n=256))
    def test_parameter_whole_domain_validated(self):
        ds,at=vector([1,2,3]);doc=document(ds.calendar,temporal('delta',n={'parameter':'n'}));doc['parameters']={'n':h.integer(1,[1,256])}
        with self.assertRaises(errors.InvalidDocument):lib.compile_graph(lib.request(doc,profile='composition_offline'))
    def test_temporal_numeric_source(self):
        ds,at=vector([1,3,6,10]);nodes={'source':c.numeric(),'delta':c.numeric(temporal('delta',c.series('source','value'))),'sma':r.indicator('SMA',dict(period=2),[r.inp('delta')])}
        result=run(c.series('sma'),ds=ds,at=at,nodes=nodes);self.assertEqual(result.value,Decimal('3.5'))
    def test_operator_count_bound(self):
        expr=h.op('and',*[temporal('rising') for _ in range(6)])
        self.reject(h.op('and',expr,deepcopy(expr),deepcopy(expr)))
    def test_forming_legacy_indicator_rejected(self):self.reject(temporal('delta',h.ind(shift=0)|{'mode':'forming'}))

    def test_existing_dst_and_session_calendars(self):
        from strategy_factory import expressions_v4 as old
        _,datasets=h.fixtures()
        for name,at,n in [('compact','2026-01-06T09:05:00Z',1),('dst_spring','2026-03-08T08:00:00Z',24),('dst_fall','2026-11-01T09:00:00Z',24)]:
            with self.subTest(calendar=name):
                ds=datasets[name];result=run(temporal('delta',n=n),ds=ds,at=at)
                prior=old.evaluate(h.doc(h.ref(shift=n+1),ds.calendar),ds,at,opt_in=True)
                current=old.evaluate(h.doc(h.ref(),ds.calendar),ds,at,opt_in=True)
                self.assertEqual(result.status,'available');self.assertEqual(result.value,current.value-prior.value)
                self.assertEqual(len(result.snapshot.temporal_proofs[0].expected_observations),n+1)

if __name__=='__main__':unittest.main()
