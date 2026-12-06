"""C A--Z plus adversarial determinism, causal guards and transactional budgets."""
from dataclasses import replace,FrozenInstanceError
from decimal import Decimal
import json
import unittest
import test_event_consumption as f
import test_operational_memory as b
import selection_fixtures as fixtures
from strategy_factory import operational_transitions_v1 as t,operational_memory_v1 as m


def at(req,decision):
    return replace(req,decision=decision,evaluation=f.lib.evaluate(req.envelope,req.dataset,decision,opt_in=True))


def definition(req=None,guard=t.Truth(),action='capture',**kw):
    req=req or f.cross()
    return t.Definition('demo','PETR4',req.dataset.calendar.identity,('waiting','signal'),'waiting',
                        (t.Rule('record','waiting','signal','cross',action,guard),),**kw)


def engine(req=None,d=None,**kw):
    req=req or f.cross();return t.Engine(d or definition(req),req.consumer,opt_in=True,**kw)


def decision(req,name='cross',kind='event',extra=()):
    return t.Decision(req.decision,(t.Input(name,m.Capture(req),kind),)+extra)


def lifecycle(req):
    rules=(t.Rule('record','waiting','signal','cross','capture'),
           t.Rule('replace','signal','signal','cross','replace'),
           t.Rule('invalidate','signal','invalid','tick','invalidate',trigger_kind='condition',persistent_policy='once_per_decision'),
           t.Rule('reset','invalid','waiting','tick','reset',trigger_kind='condition',persistent_policy='once_per_decision'))
    return t.Definition('lifecycle','PETR4',req.dataset.calendar.identity,('waiting','signal','invalid'),'waiting',rules,allow_reset=True)


def tick(req,when):
    cond=fixtures.h.op('gt',fixtures.h.ref(),fixtures.h.c(0,'price','PETR4'))
    return f.request(cond,req.dataset,when,c=req.consumer,mode='persistent')


class TransitionsAcceptance(unittest.TestCase):
    def applied(self,e,d):
        result=e.step(d);self.assertEqual(result.status,'applied',result.reason);return result

    def test_A_valid_initial_transition(self):
        req=f.cross();e=engine(req);old=e.state;r=self.applied(e,decision(req))
        self.assertEqual((old.phase,e.state.phase,e.state.generation),('waiting','signal',1))
        self.assertEqual(len(e.events),1);self.assertEqual(r.receipt.previous,old.identity);self.assertTrue(e.verify_receipts())

    def test_B_false_guard_no_consumption(self):
        req=f.cross();e=engine(req,definition(req,t.Truth(False)));old=e.state
        self.assertEqual(e.step(decision(req)).status,'no_transition');self.assertEqual(old,e.state)
        self.assertFalse(e.events);self.assertFalse(e.records)

    def test_C_unavailable_not_false(self):
        req=f.cross();guard=t.Predicate(m.Op('gt',(t.Slot('absent','SignalHigh'),m.Literal(0,'price','PETR4'))))
        e=engine(req,definition(req,guard));r=e.step(decision(req))
        self.assertEqual(r.status,'unavailable');self.assertFalse(e.events)

    def test_D_duplicate_no_additional_effect(self):
        req=f.cross();e=engine(req);self.applied(e,decision(req));old=(e.state,e.records,e.receipts)
        self.assertEqual(e.step(decision(req)).status,'duplicate');self.assertEqual((e.state,e.records,e.receipts),old)

    def test_E_H1_repeated_M5(self):
        rows=[f.i.bar(10,11,8,9)]*24+[f.i.bar(10,12,9,11)]*24
        ds,_,_,_=fixtures.fixture(48,rows=rows)
        expr=f.s.temporal('cross_above',fixtures.h.ref(tf='H1'),other=fixtures.h.c(10,'price','PETR4'),tf='H1')
        one=f.request(expr,ds,'2026-01-06T10:00:00Z');two=f.request(expr,ds,'2026-01-06T10:05:00Z')
        e=engine(one);r=self.applied(e,decision(one));self.assertEqual(e.step(decision(two)).status,'duplicate')
        self.assertEqual(e.state.generation,1);self.assertEqual(e.signals[0].origin.timeframe,'H1')
        self.assertEqual(r.receipt.native_event[1],e.events[0].event.identity)

    def test_F_captured_memory_preserved(self):
        req=f.cross();e=engine(req);self.applied(e,decision(req));r=e.read('signal','SignalHigh',req.decision)
        self.assertEqual(r.status,'available');self.assertEqual(r.value.value,13)
        self.assertEqual(e.signals[0].origin.close,11)

    def test_G_explicit_replacement(self):
        req=f.cross();early=at(req,'2026-01-05T09:10:00Z');e=engine(req,lifecycle(req))
        self.applied(e,decision(early));old=e.signals[0].keys[0];original=next(r.data for r in e.records if r.key==old)
        r=self.applied(e,decision(req));self.assertEqual(r.receipt.rule,'replace');self.assertEqual(len(e.events),2)
        archived=next(r for r in e.records if r.key==old);self.assertEqual(archived.status,m.Lifecycle.INVALIDATED)
        self.assertEqual(archived.data,original);self.assertTrue(r.receipt.changes)

    def test_H_unauthorized_overwrite_rejected(self):
        req=f.cross();early=at(req,'2026-01-05T09:10:00Z')
        rules=(t.Rule('record','waiting','signal','cross','capture'),t.Rule('overwrite','signal','signal','cross','capture'))
        d=replace(definition(req),rules=rules);e=engine(req,d);self.applied(e,decision(early));before=(e.state,e.records,e.events)
        self.assertEqual(e.step(decision(req)).status,'rejected');self.assertEqual(before,(e.state,e.records,e.events))

    def test_I_temporal_expiration(self):
        req=f.cross();early=at(req,'2026-01-05T09:10:00Z')
        rules=(t.Rule('record','waiting','signal','cross','capture'),
               t.Rule('expire','signal','waiting','tick','expire',t.After(600),trigger_kind='condition',persistent_policy='once_per_decision'))
        e=engine(req,replace(definition(req),rules=rules));self.applied(e,decision(early))
        self.assertEqual(e.step(decision(tick(req,'2026-01-05T09:15:00Z'),'tick','condition')).status,'no_transition')
        self.applied(e,decision(tick(req,req.decision),'tick','condition'))
        self.assertEqual(e.state.phase,'waiting');self.assertFalse(e.state.aliases)
        self.assertTrue(all(r.status==m.Lifecycle.EXPIRED for r in e.records));self.assertEqual(len(e.events),1)

    def test_J_invalidation(self):
        req=f.cross();e=engine(req,lifecycle(req));self.applied(e,decision(at(req,'2026-01-05T09:10:00Z')))
        self.applied(e,decision(tick(req,req.decision),'tick','condition'));self.assertEqual(e.state.phase,'invalid')
        self.assertFalse(e.state.aliases);self.assertEqual(len(e.events),1)

    def test_K_authorized_reset(self):
        with self.assertRaises(ValueError):
            req=f.cross();replace(definition(req),rules=(t.Rule('reset','waiting','waiting','x','reset'),))
        req=f.cross((9,11,9,11,12));e=engine(req,lifecycle(req));self.applied(e,decision(at(req,'2026-01-05T09:10:00Z')))
        self.applied(e,decision(tick(req,'2026-01-05T09:20:00Z'),'tick','condition'))
        self.applied(e,decision(tick(req,req.decision),'tick','condition'))
        self.assertEqual(e.state.phase,'waiting');self.assertFalse(e.state.aliases);self.assertEqual(e.state.generation,3)
        self.assertEqual(len(e.events),1)

    def simultaneous(self,policy='priority',priorities=(2,1)):
        req=f.cross();other=replace(req,consumer=replace(req.consumer,rule='other'))
        rules=(t.Rule('buy','waiting','signal','a','capture',priority=priorities[0],intent='buy'),
               t.Rule('sell','waiting','signal','b','capture',priority=priorities[1],intent='sell'))
        d=replace(definition(req),rules=rules,conflict=policy)
        return req,other,d

    def test_L_explicit_priority_simultaneity(self):
        req,other,d=self.simultaneous();one=engine(req,d);two=engine(req,replace(d,rules=tuple(reversed(d.rules))))
        ins=(t.Input('a',m.Capture(req)),t.Input('b',m.Capture(other)))
        r=self.applied(one,t.Decision(req.decision,ins));s=self.applied(two,t.Decision(req.decision,tuple(reversed(ins))))
        self.assertEqual(r.receipt.identity,s.receipt.identity);self.assertEqual(r.receipt.rule,'buy')
        self.assertEqual(len(one.events),1);self.assertEqual(len(json.loads(r.receipt.material)['inputs']),2)

    def test_M_no_implicit_conflict_choice(self):
        for policy,priorities in (('reject',(None,None)),('priority',(1,1))):
            req,other,d=self.simultaneous(policy,priorities);e=engine(req,d)
            result=e.step(t.Decision(req.decision,(t.Input('a',m.Capture(req)),t.Input('b',m.Capture(other)))))
            self.assertEqual(result.status,'rejected');self.assertFalse(e.events);self.assertEqual(e.state.generation,0)

    def test_N_isolation(self):
        req=f.cross();e=engine(req)
        for c in (replace(req.consumer,strategy='other'),replace(req.consumer,instance='other')):
            self.assertEqual(e.step(decision(replace(req,consumer=c))).status,'rejected')
        self.assertFalse(e.events)

    def test_O_out_of_order(self):
        req=f.cross();e=engine(req);self.applied(e,decision(req));old=e.state
        self.assertEqual(e.step(decision(at(req,'2026-01-05T09:10:00Z'))).status,'rejected');self.assertEqual(e.state,old)

    def test_P_revision_rejected(self):
        req=f.cross();e=engine(req,lifecycle(req));self.applied(e,decision(at(req,'2026-01-05T09:10:00Z')))
        changed=f.cross((8,11,9,11));self.assertEqual(e.step(decision(changed)).status,'rejected');self.assertEqual(e.state.generation,1)

    def test_Q_missing_tampered_evidence(self):
        req=f.cross()
        for ev in (None,replace(req.evaluation,value=False)):
            e=engine(req);r=e.step(decision(replace(req,evaluation=ev)));self.assertEqual(r.status,'rejected');self.assertFalse(e.events)

    def test_R_failed_guard_has_no_partial_publication(self):
        req=f.cross();bad=t.Predicate(m.Op('gt',(t.Slot('trigger','SignalHigh'),m.Literal(1,'ticks','PETR4'))))
        e=engine(req,definition(req,bad));old=e.state;self.assertEqual(e.step(decision(req)).status,'rejected')
        self.assertEqual(e.state,old);self.assertFalse(e.records);self.assertFalse(e.receipts);self.assertFalse(e.events)

    def test_S_combined_limits(self):
        req=f.cross()
        for limits in (dict(max_work=1),dict(max_entries=1),dict(max_records=5),dict(max_evidence_bytes=1)):
            e=engine(req,**limits);r=e.step(decision(req));self.assertEqual(r.status,'blocked');self.assertFalse(e.events)

    def sequence(self):
        req=f.cross((9,11,9,11,12,13));d=lifecycle(req)
        seq=(decision(at(req,'2026-01-05T09:10:00Z')),decision(at(req,'2026-01-05T09:20:00Z')),
             decision(tick(req,'2026-01-05T09:25:00Z'),'tick','condition'),
             decision(tick(req,req.decision),'tick','condition'))
        return req,d,seq

    def test_T_complete_sequence_replay(self):
        req,d,seq=self.sequence();left=t.replay(d,req.consumer,seq,opt_in=True);right=t.replay(d,req.consumer,seq,opt_in=True)
        self.assertTrue(left.verified,[o.reason for o in left.outcomes]);self.assertEqual(left,right)
        self.assertEqual([o.current.phase for o in left.outcomes],['signal','signal','invalid','waiting'])

    def test_U_future_extension_preserves_prefix(self):
        req=f.cross((9,11));future=f.cross((9,11,9,11));extended=at(future,req.decision)
        one=engine(req);two=engine(extended)
        a=self.applied(one,decision(req));b_=self.applied(two,decision(extended))
        self.assertEqual(a.receipt,b_.receipt);self.assertEqual(one.records,two.records)

    def test_V_declared_persistent_reentry_no_native_event(self):
        req=f.cross();condition=tick(req,'2026-01-05T09:15:00Z')
        rule=t.Rule('wait','waiting','waiting','truth','preserve',t.BooleanInput('truth'),trigger_kind='condition',persistent_policy='once_per_decision')
        d=replace(definition(req),states=('waiting',),rules=(rule,));e=engine(req,d)
        one=self.applied(e,decision(condition,'truth','condition'));self.assertIsNone(one.receipt.native_event)
        self.assertEqual(e.step(decision(condition,'truth','condition')).status,'duplicate')
        self.applied(e,decision(tick(req,req.decision),'truth','condition'));self.assertEqual(e.state.generation,2)
        self.assertFalse(e.events);self.assertFalse(e.records)

    def test_W_cycle_and_excessive_chain(self):
        req=f.cross()
        with self.assertRaises(ValueError):replace(definition(req),chain_limit=2)
        e=engine(req);self.applied(e,decision(req))
        # A different event cannot trigger a second same-decision hop.
        other=replace(req,consumer=replace(req.consumer,rule='other'))
        self.assertEqual(e.step(decision(other)).status,'rejected');self.assertEqual(e.state.generation,1)

    def test_X_financial_state_and_variable_unavailable(self):
        req=f.cross()
        with self.assertRaises(ValueError):replace(definition(req),states=('waiting','active'),rules=(t.Rule('bad','waiting','active','x'),))
        e=engine(req);self.applied(e,decision(req));self.assertEqual(e.read('signal','EntryPrice',req.decision).status,'unavailable')

    def test_Y_semantic_transition_identities(self):
        req=f.cross();one=engine(req);two=engine(req,definition(req,action='preserve'))
        a=self.applied(one,decision(req));b_=self.applied(two,decision(req));self.assertNotEqual(a.receipt.identity,b_.receipt.identity)

    def test_Z_multiple_signals_invalidation_reset(self):
        req,d,seq=self.sequence();e=engine(req,d)
        for dec in seq:self.applied(e,dec)
        self.assertEqual(e.state.phase,d.initial);self.assertEqual(len(e.events),2);self.assertEqual(len(e.receipts),4)
        self.assertTrue(all(r.status==m.Lifecycle.INVALIDATED for r in e.records))
        self.assertTrue(e.verify_receipts())

    def test_AA_preview_is_pure(self):
        req=f.cross();e=engine(req);old=(e.state,e.events,e.records,e.receipts,e.last_cost)
        one=e.preview(decision(req));two=e.preview(decision(req));self.assertEqual(one,two)
        self.assertEqual(old,(e.state,e.events,e.records,e.receipts,e.last_cost))
        self.assertEqual(e.step(decision(req)),one)

    def test_AB_typed_memory_math_parameters(self):
        req=f.cross();guard=t.Predicate(m.Op('gt',(t.Slot('trigger','SignalRange'),t.Parameter('minimum'))))
        d=definition(req,guard,parameters=(('minimum',m.Literal(2,'distance','PETR4')),))
        e=engine(req,d);self.applied(e,decision(req))
        self.assertTrue(e.verify_receipts())

    def test_AC_current_observation_and_strict_logic(self):
        req=f.cross();price=b.observation(req,fixtures.h.ref())
        pred=t.Predicate(m.Op('lt',(t.Current('price'),t.Slot('trigger','SignalHigh'))))
        e=engine(req,definition(req,t.Logic('and',(t.BooleanInput('cross'),pred))))
        extra=(t.Input('price',m.Capture(price),'observation'),);self.applied(e,decision(req,extra=extra))
        missing=t.Predicate(m.Op('gt',(t.Slot('absent','SignalHigh'),m.Literal(0,'price','PETR4'))))
        e=engine(req,definition(req,t.Logic('and',(t.Truth(False),missing))))
        self.assertEqual(e.step(decision(req)).status,'unavailable')

    def test_AD_replay_missing_evidence_not_verified(self):
        req=f.cross();bad=replace(req,evaluation=None)
        replay=t.replay(definition(req),req.consumer,[decision(bad)],opt_in=True)
        self.assertFalse(replay.verified);self.assertFalse(replay.receipts)

    def test_AE_receipt_tampering_detected(self):
        req=f.cross();e=engine(req);r=self.applied(e,decision(req));before=e._head
        for altered in (replace(r.receipt,rule='other'),replace(r.receipt,evidence=()),replace(r.receipt,material='{}')):
            e._head=replace(before,receipts=(altered,))
            with self.assertRaises(ValueError):e.verify_receipts()
        e._head=before;self.assertTrue(e.verify_receipts())

    def test_AF_expiry_cannot_bypass_time(self):
        req=f.cross();bad=t.Rule('expire','waiting','waiting','tick','expire',t.Logic('or',(t.Truth(True),t.After(600))),trigger_kind='condition',persistent_policy='once_per_decision')
        with self.assertRaises(ValueError):replace(definition(req),states=('waiting',),rules=(bad,))

    def test_AG_no_arbitrary_execution_or_opt_in(self):
        req=f.cross()
        with self.assertRaises(ValueError):definition(req,lambda:True)
        with self.assertRaises(ValueError):t.Engine(definition(req),req.consumer)
        with self.assertRaises(FrozenInstanceError):engine(req).state.phase='active'

    def test_AH_false_event_is_legitimate_absence(self):
        req=f.cross((9,8));e=engine(req);self.assertEqual(e.step(decision(req)).status,'no_transition')
        self.assertFalse(e.events);self.assertFalse(e.receipts)

    def test_AI_multitimeframe_priority(self):
        rows=[f.i.bar(10,11,8,9)]*24+[f.i.bar(10,12,9,11)]*24
        ds,_,_,_=fixtures.fixture(48,rows=rows);at_='2026-01-06T10:00:00Z'
        expr=f.s.temporal('cross_above',fixtures.h.ref(tf='H1'),other=fixtures.h.c(10,'price','PETR4'),tf='H1')
        h1=f.request(expr,ds,at_);m5=f.request(fixtures.gate(ordinals=[12]),ds,at_)
        rules=(t.Rule('hourly','waiting','signal','h1','capture',priority=2),t.Rule('clock','waiting','signal','m5','capture',priority=1))
        e=engine(h1,replace(definition(h1),rules=rules,conflict='priority'))
        r=self.applied(e,t.Decision(at_,(t.Input('m5',m.Capture(m5)),t.Input('h1',m.Capture(h1)))))
        self.assertEqual(r.receipt.rule,'hourly');self.assertEqual(e.signals[0].origin.timeframe,'H1');self.assertEqual(len(e.events),1)

    def test_AJ_unselected_native_identity_bound_to_audit(self):
        req,other,d=self.simultaneous();one=engine(req,d);two=engine(req,d)
        a=self.applied(one,t.Decision(req.decision,(t.Input('a',m.Capture(req)),t.Input('b',m.Capture(other)))))
        changed=replace(other,consumer=replace(other.consumer,rule='another'))
        b_=self.applied(two,t.Decision(req.decision,(t.Input('a',m.Capture(req)),t.Input('b',m.Capture(changed)))))
        self.assertNotEqual(a.receipt.identity,b_.receipt.identity)

    def test_AK_lifecycle_does_not_delete_evidence(self):
        req,d,seq=self.sequence();e=engine(req,d)
        for q in seq:self.applied(e,q)
        self.assertEqual(len(e.records),28)
        self.assertTrue(all(r.data.evidence for r in e.records));self.assertEqual(len(e.signals),2)
        self.assertTrue(e.verify_receipts())

    def test_AL_unused_missing_observation_not_verified(self):
        req=f.cross();e=engine(req)
        extra=(t.Input('unused',m.Capture(replace(req,evaluation=None)),'observation'),)
        self.assertEqual(e.step(decision(req,extra=extra)).status,'rejected');self.assertFalse(e.events)

    def test_AM_parameters_and_definition_cannot_silently_change(self):
        req=f.cross();e=engine(req)
        with self.assertRaises(AttributeError):e.definition=definition(req,t.Truth(False))
        with self.assertRaises(ValueError):replace(definition(req),chain_limit=True)

    def test_AN_persistent_capture_not_event(self):
        req=f.cross()
        with self.assertRaises(ValueError):replace(definition(req),rules=(t.Rule('bad','waiting','signal','x','capture',trigger_kind='condition',persistent_policy='once_per_decision'),))

    def test_AO_branch_budgets_are_combined(self):
        req,other,d=self.simultaneous();e=engine(req,d,max_work=160000)
        r=e.step(t.Decision(req.decision,(t.Input('a',m.Capture(req)),t.Input('b',m.Capture(other)))))
        self.assertEqual(r.status,'blocked');self.assertFalse(e.events);self.assertFalse(e.receipts)
        self.assertGreater(dict(r.cost)['work'],160000)

    def test_AP_condition_memo_is_local_and_causal(self):
        req=f.cross();guard=t.Predicate(m.Op('gt',(t.Slot('trigger','SignalHigh'),m.Literal(0,'price','PETR4'))))
        rules=(t.Rule('a','waiting','signal','cross','capture',guard,priority=2),
               t.Rule('b','waiting','signal','cross','capture',guard,priority=1))
        e=engine(req,replace(definition(req),rules=rules,conflict='priority'));r=self.applied(e,decision(req))
        self.assertEqual(r.receipt.rule,'a');self.assertEqual(len(e.events),1);self.assertTrue(e.verify_receipts())

    def test_AQ_budget_attempt_recorded_even_before_admission(self):
        req=f.cross();r=engine(req,max_work=1).step(decision(req))
        self.assertEqual(r.status,'blocked');self.assertGreater(dict(r.cost)['work'],1)

    def test_AR_reset_retains_consumption_identity(self):
        rows=[f.i.bar(10,11,8,9)]*24+[f.i.bar(10,12,9,11)]*24
        ds,_,_,_=fixtures.fixture(48,rows=rows)
        expr=f.s.temporal('cross_above',fixtures.h.ref(tf='H1'),other=fixtures.h.c(10,'price','PETR4'),tf='H1')
        req=f.request(expr,ds,'2026-01-06T10:00:00Z');e=engine(req,lifecycle(req))
        self.applied(e,decision(req))
        self.applied(e,decision(tick(req,'2026-01-06T10:05:00Z'),'tick','condition'))
        self.applied(e,decision(tick(req,'2026-01-06T10:10:00Z'),'tick','condition'))
        later=at(req,'2026-01-06T10:15:00Z')
        self.assertEqual(e.step(decision(later)).status,'duplicate')
        self.assertEqual(e.state.phase,'waiting');self.assertEqual(len(e.events),1)

    def test_AS_late_native_event_at_newer_decision(self):
        rows=[f.i.bar(10,11,8,9)]*24+[f.i.bar(10,12,9,11)]*24
        ds,_,_,_=fixtures.fixture(48,rows=rows)
        first=f.request(fixtures.gate(ordinals=[13]),ds,'2026-01-06T10:05:00Z')
        expr=f.s.temporal('cross_above',fixtures.h.ref(tf='H1'),other=fixtures.h.c(10,'price','PETR4'),tf='H1')
        late=f.request(expr,ds,'2026-01-06T10:10:00Z')
        rules=(t.Rule('record','waiting','signal','m5','capture'),t.Rule('replace','signal','signal','h1','replace'))
        e=engine(first,replace(definition(first),rules=rules));self.applied(e,decision(first,'m5'))
        self.assertEqual(e.step(decision(late,'h1')).status,'rejected');self.assertEqual(len(e.events),1)

    def test_AT_replay_cumulative_work_is_bounded(self):
        req=f.cross();d=lifecycle(req)
        early=decision(at(req,'2026-01-05T09:10:00Z'));later=decision(req)
        result=t.replay(d,req.consumer,[early,later],opt_in=True,max_work=180000)
        self.assertFalse(result.verified);self.assertEqual(result.outcomes[1].status,'blocked')

    def test_AU_no_quota_enlargement(self):
        req=f.cross();e=engine(req);e._limits=(256,2000001,100000,1048576)
        self.assertEqual(e.step(decision(req)).status,'rejected');self.assertFalse(e.events)

    def test_AV_future_effects_remain_empty(self):
        req=f.cross();e=engine(req);result=self.applied(e,decision(req))
        self.assertEqual(result.receipt.future_effects,())
        e._head=replace(e._head,receipts=(replace(result.receipt,future_effects=('order',)),))
        with self.assertRaises(ValueError):e.verify_receipts()


if __name__=='__main__':unittest.main()
