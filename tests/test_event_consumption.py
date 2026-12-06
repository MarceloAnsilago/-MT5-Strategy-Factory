"""O12.7A independent small-fixture acceptance and adversarial admission."""
from copy import deepcopy
from dataclasses import replace, FrozenInstanceError
import unittest
import selection_fixtures as f
import structural_fixtures as s
import interaction_fixtures as i
import temporal_fixtures as t
from strategy_factory import indicator_library_v8 as lib
from strategy_factory.event_consumption_v1 import Consumer, Request, Ledger, MAX_WORK, event_identity


def consumer(**changes):
    return replace(Consumer('strategy','1','instance','1','producer','synthetic','r1','offline-synthetic'),**changes)


def request(expr,ds=None,at=None,*,c=None,mode='native',nodes=None):
    if ds is None:ds,at,_,_=f.fixture(6)
    at=at or ds.until.isoformat()
    # v8 requires reachable DAG definitions for standalone A-C operators.
    nodes=deepcopy(nodes or {})
    def bind(x):
        if type(x) is dict:
            if x.get('kind')=='price_ref':
                name='price_'+x['timeframe']+'_'+x['series']
                source=f.c.numeric(dict(x,shift=1),tf=x['timeframe']);nodes[name]=source
                return dict(kind='series_ref',node=name,buffer='value',shift=x['shift'])
            return {k:bind(v) for k,v in x.items()}
        if type(x) is list:return [bind(v) for v in x]
        return x
    expr=bind(expr)
    env=lib.request(f.document(ds.calendar,expr,nodes),profile='composition_offline')
    ev=lib.evaluate(env,ds,at,opt_in=True)
    return Request(env,ds,ev,c or consumer(),at,mode)


def cross(values=(9,11,9,11),kind='cross_above',at=None):
    ds,end=t.vector(list(values))
    return request(s.temporal(kind,f.h.ref(),other=f.h.c(10,'price','PETR4')),ds,at or end)


class EventAcceptance(unittest.TestCase):
    def ledger(self,**kw):return Ledger(opt_in=True,**kw)
    def accepted(self,ledger,req):
        result=ledger.consume([req]);self.assertEqual(result[0].status,'accepted',result)
        return result[0].event

    def test_A_H1_M5_repeated_queries(self):
        # Exact F diagnostic: H1 close 10:00, M5 decisions 10:00 / 10:05.
        rows=[i.bar(10,11,8,9)]*24+[i.bar(10,12,9,11)]*24
        ds,_,_,_=f.fixture(48,rows=rows)
        expr=s.temporal('cross_above',f.h.ref(tf='H1'),other=f.h.c(10,'price','PETR4'),tf='H1')
        a=request(expr,ds,'2026-01-06T10:00:00Z');b=request(expr,ds,'2026-01-06T10:05:00Z')
        ledger=self.ledger();event=self.accepted(ledger,a);again=ledger.consume([b])[0]
        self.assertEqual(again.status,'duplicate',again);self.assertEqual(event.identity,again.event.identity)
        self.assertNotEqual(event.evidence,again.event.evidence);self.assertEqual(len(ledger.records),1)

    def test_B_distinct_crossings_same_values(self):
        req=cross();early=replace(req,decision='2026-01-05T09:10:00Z',evaluation=lib.evaluate(req.envelope,req.dataset,'2026-01-05T09:10:00Z',opt_in=True))
        ledger=self.ledger();a=self.accepted(ledger,early);b=self.accepted(ledger,req)
        self.assertNotEqual(a.identity,b.identity)

    def test_C_persistent_true_never_implicit_event(self):
        ds,_,_,_=f.fixture(6);expr=f.h.op('gt',f.h.ref(),f.h.c(50,'price','PETR4'))
        ledger=self.ledger()
        for at in ('2026-01-05T09:15:00Z','2026-01-05T09:20:00Z'):
            self.assertEqual(ledger.consume([request(expr,ds,at,mode='persistent')])[0].status,'persistent')
        self.assertFalse(ledger.records)
        self.assertEqual(ledger.consume([request(expr,ds)])[0].status,'rejected')

    def test_D_simultaneous_rules_deterministic(self):
        a=cross();b=replace(a,consumer=consumer(rule='other'))
        left=self.ledger();right=self.ledger()
        x=left.consume([a,b]);y=right.consume([b,a])
        self.assertEqual([r.status for r in x],['accepted','accepted']);self.assertEqual(x,y)
        self.assertEqual(left.records,right.records)

    def test_E_strategy_instance_and_explicit_consumer_partition(self):
        a=cross();ledger=self.ledger();base=self.accepted(ledger,a)
        for c in (consumer(strategy='independent'),consumer(instance='second'),consumer(consumption_partition='risk-rule')):
            event=self.accepted(ledger,replace(a,consumer=c))
            if c.consumption_partition:self.assertEqual(base.identity,event.identity)
            else:self.assertNotEqual(base.identity,event.identity)
        self.assertEqual(len(ledger.records),4)

    def test_F_instrument_incompatibility_rejected(self):
        a=cross();bad=deepcopy(a.envelope);bad['document']['primary']['instrument']='VALE3'
        ledger=self.ledger();self.assertEqual(ledger.consume([replace(a,envelope=bad)])[0].status,'rejected');self.assertFalse(ledger.records)

    def test_G_before_confirmation_no_event(self):
        ds,at=t.vector([1,5,2]);expr=s.pivot(l=1,r=1)
        req=request(expr,ds,'2026-01-05T09:10:00Z')
        result=self.ledger().consume([req])[0];self.assertEqual(result.status,'unavailable',result)

    def test_H_after_confirmation_available(self):
        event=self.accepted(self.ledger(),cross())
        self.assertLessEqual(event.confirmation,event.available_at);self.assertLessEqual(event.available_at,event.decision)

    def test_I_absent_or_tampered_evidence(self):
        req=cross()
        for ev in (None,replace(req.evaluation,value=False),replace(req.evaluation,snapshot=replace(req.evaluation.snapshot,temporal_proofs=()))):
            ledger=self.ledger();self.assertEqual(ledger.consume([replace(req,evaluation=ev)])[0].status,'rejected');self.assertFalse(ledger.records)

    def test_J_unavailable_and_capacity_distinct(self):
        ds,at=t.vector([9]);req=request(s.temporal('cross_above',f.h.ref(),other=f.h.c(10,'price','PETR4')),ds,at)
        self.assertEqual(self.ledger().consume([req])[0].status,'unavailable')
        self.assertEqual(self.ledger(max_work=1).consume([cross()])[0].status,'blocked')

    def test_K_idempotent_retry(self):
        req=cross();ledger=self.ledger();self.accepted(ledger,req);before=ledger.records
        self.assertEqual(ledger.consume([req])[0].status,'duplicate');self.assertEqual(ledger.records,before)

    def test_L_atomic_admission_and_budget_failure(self):
        a=cross();b=replace(a,consumer=consumer(rule='second'))
        for ledger,req in ((self.ledger(),replace(b,evaluation=None)),(self.ledger(max_records=1),b)):
            self.assertIn(ledger.consume([a,req])[0].status,('rejected','blocked'));self.assertFalse(ledger.records)

    def test_M_late_event_rejected_without_rewinding(self):
        req=cross();early=replace(req,decision='2026-01-05T09:10:00Z',evaluation=lib.evaluate(req.envelope,req.dataset,'2026-01-05T09:10:00Z',opt_in=True))
        ledger=self.ledger();self.accepted(ledger,req);before=ledger.records
        self.assertEqual(ledger.consume([early])[0].status,'rejected');self.assertEqual(before,ledger.records)
        other=self.ledger();self.assertEqual([r.status for r in other.consume([req,early])],['accepted','accepted'])

    def test_N_history_extension_preserves_event(self):
        a=cross((9,11));b=cross((9,11,9,11));b=replace(b,decision=a.decision,evaluation=lib.evaluate(b.envelope,b.dataset,a.decision,opt_in=True))
        ledger=self.ledger();event=self.accepted(ledger,a);result=ledger.consume([b])[0]
        self.assertEqual(result.status,'duplicate',result);self.assertEqual(result.event.identity,event.identity)

    def test_O_revision_in_same_namespace_rejected(self):
        a=cross();changed=cross((8,11,9,11));ledger=self.ledger();self.accepted(ledger,a)
        self.assertEqual(ledger.consume([changed])[0].status,'rejected')
        self.accepted(ledger,replace(changed,consumer=consumer(revision='r2')))

    def test_P_confirmed_pivot_no_anticipation(self):
        ds,at=t.vector([1,5,2]);req=request(s.pivot(l=1,r=1),ds,at)
        event=self.accepted(self.ledger(),req)
        self.assertEqual(event.origin,'2026-01-05T09:10:00+00:00');self.assertEqual(event.confirmation,'2026-01-05T09:15:00+00:00')

    def test_Q_breakout_retest_distinct(self):
        ds,at=i.dataset(i.UP_RETEST)
        a=request(i.atom('breakout'),ds,'2026-01-05T09:10:00Z')
        b=request(i.retest(n=2),ds,at)
        ledger=self.ledger();x=self.accepted(ledger,a);y=self.accepted(ledger,b)
        self.assertNotEqual(x.identity,y.identity);self.assertEqual((x.kind,y.kind),('breakout','retest'))

    def test_R_discrete_time_and_session(self):
        for expr in (f.gate(ordinals=[2]),f.relative(start=300,end=600)):
            ds,_,_,_=f.fixture(6);req=request(expr,ds,'2026-01-05T09:10:00Z')
            self.accepted(self.ledger(),req)
            later=replace(req,decision='2026-01-05T09:11:00Z',evaluation=lib.evaluate(req.envelope,ds,'2026-01-05T09:11:00Z',opt_in=True))
            self.assertEqual(self.ledger().consume([later])[0].status,'no_event')

    def test_S_limits_and_immutability(self):
        with self.assertRaises(ValueError):self.ledger(max_work=MAX_WORK+1)
        with self.assertRaises(ValueError):consumer(strategy='x'*257)
        with self.assertRaises(ValueError):Ledger()
        event=self.accepted(self.ledger(),cross())
        with self.assertRaises(FrozenInstanceError):event.identity='forged'

    def test_T_deterministic_replay(self):
        req=cross();a=self.ledger();b=self.ledger()
        for _ in range(2):self.assertEqual(a.consume([req]),b.consume([req]))
        self.assertEqual(a.records,b.records);self.assertEqual(a.last_cost,b.last_cost)

    def test_U_explicit_false_to_true(self):
        ds,at=t.vector([9,11]);condition=f.h.op('gt',f.h.ref(),f.h.c(10,'price','PETR4'))
        req=request(s.temporal('changed',condition,1),ds,at,mode='rising_edge')
        event=self.accepted(self.ledger(),req);self.assertEqual(event.kind,'rising_edge')

    def test_V_cross_below_and_simultaneous_directions(self):
        a=cross(kind='cross_below',values=(11,9));self.accepted(self.ledger(),a)
        # Both can occur simultaneously from distinct producer expressions.
        b=request(s.temporal('cross_above',f.h.c(10,'price','PETR4'),other=f.h.ref()),a.dataset,a.decision)
        ledger=self.ledger();self.assertEqual([x.status for x in ledger.consume([a,b])],['accepted','accepted'])

    def test_W_touch_rejection_and_episodes_policy(self):
        ds,at=i.dataset([i.bar(9,12,8,9)]*4)
        for expr in (i.atom(),i.atom('rejection')):self.accepted(self.ledger(),request(expr,ds,at))
        req=request(i.episodes(n=2),ds,at);self.assertEqual(self.ledger().consume([req])[0].status,'rejected')

    def test_X_changed_expression_version_and_provenance_isolated(self):
        req=cross();ledger=self.ledger();base=self.accepted(ledger,req)
        for c in (consumer(strategy_version='2'),consumer(instance_version='2'),consumer(provenance='new-source')):
            self.assertNotEqual(self.accepted(ledger,replace(req,consumer=c)).identity,base.identity)

    def test_Y_unavailable_rolls_back_other_events(self):
        a=cross();ds,at=t.vector([9]);b=request(s.pivot(),ds,at)
        ledger=self.ledger();self.assertEqual(ledger.consume([a,b])[0].status,'unavailable');self.assertFalse(ledger.records)

    def test_Z_future_decision_and_root_binding(self):
        req=cross();ledger=self.ledger()
        self.assertEqual(ledger.consume([replace(req,decision='2026-01-05T09:19:00Z')])[0].status,'rejected')
        env=deepcopy(req.envelope);env['document']['expression']=f.h.c(True,'boolean')
        self.assertEqual(ledger.consume([replace(req,envelope=env)])[0].status,'rejected')

    def test_AA_memory_and_evidence_joint_limits(self):
        req=cross()
        for ledger in (self.ledger(max_entries=1),self.ledger(max_evidence_bytes=1)):
            self.assertEqual(ledger.consume([req])[0].status,'blocked');self.assertFalse(ledger.records)
        ledger=self.ledger();self.accepted(ledger,req)
        for key,limit in (('work','max_work'),('entries','max_entries'),('evidence_bytes','max_evidence_bytes')):
            self.assertLessEqual(ledger.last_cost[key],getattr(ledger,limit))

    def test_AB_instruments_are_independent(self):
        event=self.accepted(self.ledger(),cross())
        args=(event.consumer,event.producer_expression,event.kind)
        x=event_identity(*args,'PETR4',event.native_timeframe,event.native_identity,event.calendar)
        y=event_identity(*args,'VALE3',event.native_timeframe,event.native_identity,event.calendar)
        self.assertEqual(x,event.identity);self.assertNotEqual(x,y)
        # Actual foreign datasets remain explicitly outside the frozen auditor.
        from strategy_factory.research.causal_dataset import CausalDataset
        with self.assertRaisesRegex(ValueError,'PETR4'):
            CausalDataset(dict(ok=True,symbol='VALE3',period='M1',history=[dict(time='2026-01-05T09:00:00Z',open=1,high=2,low=1,close=2,tick_volume=1,volume=1,spread=0)]),timezone_label='UTC',availability='synthetic_nominal_close')

    def test_AC_native_timeframe_tampering(self):
        req=cross();proof=req.evaluation.snapshot.temporal_proofs[0]
        snapshot=replace(req.evaluation.snapshot,temporal_proofs=(replace(proof,sampling_timeframe='H1'),))
        self.assertEqual(self.ledger().consume([replace(req,evaluation=replace(req.evaluation,snapshot=snapshot))])[0].status,'rejected')

    def test_AD_duplicate_batch_permutation(self):
        req=cross();a=self.ledger();b=self.ledger()
        self.assertEqual(a.consume([req,req]),b.consume([req,req]));self.assertEqual(len(a.records),1)

    def test_AE_false_edge_is_not_rising(self):
        ds,at=t.vector([11,9]);expr=s.temporal('changed',f.h.op('gt',f.h.ref(),f.h.c(10,'price','PETR4')),1)
        req=request(expr,ds,at,mode='rising_edge');self.assertEqual(self.ledger().consume([req])[0].status,'rejected')

    def test_AF_fractal_confirmation(self):
        ds,at=t.vector([1,2,7,3,2]);req=request(s.pivot(fractal=True),ds,at)
        event=self.accepted(self.ledger(),req);self.assertEqual(event.confirmation,'2026-01-05T09:25:00+00:00')

    def test_AG_old_duplicate_after_new_event(self):
        req=cross();early=replace(req,decision='2026-01-05T09:10:00Z',evaluation=lib.evaluate(req.envelope,req.dataset,'2026-01-05T09:10:00Z',opt_in=True))
        ledger=self.ledger();self.accepted(ledger,early);self.accepted(ledger,req)
        self.assertEqual(ledger.consume([early])[0].status,'duplicate')

    def test_AH_forged_telemetry_cannot_credit_budget(self):
        req=cross();clean=self.ledger();self.accepted(clean,req)
        snapshot=replace(req.evaluation.snapshot,selection_metrics=dict(temporal_key_hash_bytes=-10**12))
        changed=replace(req,evaluation=replace(req.evaluation,snapshot=snapshot));ledger=self.ledger()
        self.accepted(ledger,changed);self.assertEqual(clean.last_cost,ledger.last_cost)
        restricted=self.ledger(max_evidence_bytes=clean.last_cost['evidence_bytes']-1)
        self.assertEqual(restricted.consume([changed])[0].status,'blocked');self.assertFalse(restricted.records)


if __name__=='__main__':unittest.main()
