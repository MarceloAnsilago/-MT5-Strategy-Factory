"""O12.8B: declared synthetic facts, manual quantity/time oracles, no market model."""
from dataclasses import replace,FrozenInstanceError
from datetime import timedelta
from decimal import Decimal,localcontext,ROUND_DOWN
import unittest
import test_order_intents as a
from strategy_factory import order_lifecycle_v1 as b


def policy():return b.Policy('contiguous_sequence','quarantine','quarantine','block','half_even')


def source(order_type='market',side='buy',count=1,req=None):
    original,decision,md=a.fixture(req=req)
    prices=() if order_type=='market' else (('limit' if order_type=='limit' else 'activation',a.t.Slot('signal','SignalHigh')),)
    if order_type=='stop_limit':prices=prices+(('limit',a.t.Slot('signal','SignalLow')),)
    specs=tuple(a.spec(md,key='entry-'+str(n),side=side,order_type=order_type,prices=prices) for n in range(count))
    r=original.publish(decision,specs);assert r.status=='created',r
    return b.IntentSource(original._engine.definition,original._engine.consumer,(md,),((decision,specs),)),r.intents


def row(i,kind,n,**kw):
    at=(b.memory.timestamp(i.issued_at)+timedelta(seconds=n)).isoformat()
    cancel=kind in ('propose_cancel','cancel_started','cancel_confirmed','cancel_rejected')
    request='local:cancel-request-'+i.request_key if cancel else 'local:request-'+i.request_key
    attempt='local:cancel-attempt-'+i.request_key if cancel else 'local:attempt-'+i.request_key
    venue=None if kind in ('propose_send','request_started','ack','intent_rejected','request_rejected') else 'synthetic:order-'+i.request_key
    if kind=='intent_rejected':request=attempt=None
    base=b.Event('event-'+i.request_key+'-'+str(n),i.identity,b.order_identity(i),i.consumer.strategy,
                 i.consumer.instance,i.instrument,i.metadata.identity,kind,at,at,n,
                 request=request,attempt=attempt,venue_order=venue)
    if kind=='fill':base=replace(base,fill_id='synthetic:fill-'+i.request_key+'-'+str(n))
    for name in ('quantity','price'):
        if name in kw and kw[name] is not None:kw[name]=Decimal(kw[name])
    if kw.get('quantity') is not None:kw.setdefault('unit',i.quantity.unit)
    return replace(base,**kw)


PREFIX=('propose_send','request_started','ack','accepted')


def scenario(tail=(),*,order_type='market',prefix=PREFIX,source_value=None,limits=None):
    src,ins=source_value or source(order_type)
    i=ins[0]
    rows=tuple(row(i,k,n+1) for n,k in enumerate(prefix))
    rows+=tuple(row(i,k,len(prefix)+j+1,**kw) for j,(k,kw) in enumerate(tail))
    fx=b.fixture('offline-declarations','synthetic-test-only',rows)
    return b.Book(src,(fx,),policy(),opt_in=True,**(limits or {})),fx,src,ins


def run(book,fx,until=None):
    return tuple(book.apply(e,at=e.available_at) for e in fx.rows[:until])


class LifecycleAcceptance(unittest.TestCase):
    def applied(self,r):self.assertEqual(r.status,'applied',r.reason);return r.state

    def test_A_register_intention(self):
        x,fx,src,ins=scenario();s=x.states[0]
        self.assertEqual((s.execution,s.submission,s.reconciliation),('registered','idle','clear'))
        self.assertEqual((s.requested,s.authorized,s.executed,s.remaining),(10,10,0,10))
        self.assertEqual(x.intentions,ins);self.assertEqual(x.intentions[0].declaration,src.batches[0][1][0])

    def test_B_proposed_no_execution(self):
        x,fx,_,_=scenario();s=self.applied(run(x,fx,1)[0]);self.assertEqual(s.submission,'proposed')
        self.assertEqual(s.executed,0);self.assertIsNone(s.average_price)

    def test_C_ack_not_acceptance(self):
        x,fx,_,_=scenario();s=self.applied(run(x,fx,3)[-1])
        self.assertEqual((s.submission,s.execution),('acknowledged','registered'));self.assertIsNone(s.venue_order)

    def test_D_acceptance_no_fill(self):
        x,fx,_,_=scenario();s=self.applied(run(x,fx)[-1]);self.assertEqual(s.execution,'accepted')
        self.assertIsNone(s.accepted);self.assertEqual((s.executed,s.remaining),(0,10))

    def test_E_pending(self):
        x,fx,_,_=scenario((('pending',{}),),order_type='stop');s=self.applied(run(x,fx)[-1])
        self.assertEqual((s.execution,s.executed),('pending',0))

    def test_F_activation_not_fill(self):
        x,fx,_,_=scenario((('pending',{}),('activated',{})),order_type='stop_limit')
        s=self.applied(run(x,fx)[-1]);self.assertEqual((s.execution,s.executed),('activated',0));self.assertIsNone(s.average_price)

    def partials(self):
        return scenario((('fill',dict(quantity='4',price='10')),('fill',dict(quantity='3',price='12')),('fill',dict(quantity='3',price='14'))))

    def test_G_first_partial(self):
        x,fx,_,_=self.partials();s=self.applied(run(x,fx,5)[-1]);self.assertEqual((s.executed,s.remaining,s.average_price),(4,6,10))
        self.assertEqual(s.execution,'partial');self.assertEqual(s.fills[0].price,10)

    def test_H_second_partial(self):
        x,fx,_,_=self.partials();s=self.applied(run(x,fx,6)[-1]);self.assertEqual((s.executed,s.remaining),(7,3))
        self.assertEqual(len(s.fills),2)

    def test_I_total(self):
        x,fx,_,_=self.partials();s=self.applied(run(x,fx)[-1]);self.assertEqual((s.execution,s.executed,s.remaining),('filled',10,0))

    def test_J_weighted_average(self):
        x,fx,_,_=self.partials();s=self.applied(run(x,fx)[-1]);self.assertEqual(s.average_price,Decimal('11.8'))
        self.assertEqual(sum(f.quantity for f in s.fills),10)

    def test_K_overfill(self):
        x,fx,_,_=scenario((('fill',dict(quantity='11',price='10')),));run(x,fx,4);head=x._head
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertIs(x._head,head);self.assertEqual(x.states[0].executed,0)

    def test_L_duplicate_fill(self):
        src,ins=source();i=ins[0]
        rows=tuple(row(i,k,n+1) for n,k in enumerate(PREFIX))+(row(i,'fill',5,quantity='4',price='10'),)
        rows+=(replace(rows[-1],event_id='second-envelope',sequence=6),)
        fx=b.fixture('fx','synthetic',rows);x=b.Book(src,(fx,),policy(),opt_in=True)
        run(x,fx,5);head=x._head;r=x.apply(fx.rows[-1],at=fx.rows[-1].available_at)
        self.assertEqual(r.status,'duplicate_fill');self.assertIs(x._head,head);self.assertEqual(x.states[0].executed,4)
        self.assertEqual(x.apply(fx.rows[4],at=fx.rows[4].available_at).status,'duplicate')

    def test_M_event_identity_conflict(self):
        x,fx,_,_=scenario();run(x,fx,1);head=x._head
        bad=replace(fx.rows[0],reason='divergent-content')
        bad=replace(bad,evidence=b._event_proof(bad))
        self.assertEqual(x.apply(bad,at=bad.available_at).status,'rejected');self.assertIs(x._head,head)

    def test_N_unlinked_event(self):
        src,ins=source();e=row(ins[0],'propose_send',1,intent='unlinked')
        fx=b.fixture('fx','synthetic',(e,));x=b.Book(src,(fx,),policy(),opt_in=True)
        self.assertEqual(run(x,fx)[0].status,'rejected');self.assertFalse(x.audits)

    def test_O_before_availability(self):
        x,fx,_,ins=scenario();r=x.apply(fx.rows[0],at=ins[0].issued_at)
        self.assertEqual(r.status,'rejected');self.assertFalse(x.audits)

    def test_P_out_of_order(self):
        x,fx,_,_=scenario();r=x.apply(fx.rows[1],at=fx.rows[1].available_at)
        # Missing proposal is a linkage failure, not an invented request.
        self.assertEqual(r.status,'rejected');run(x,fx,1)
        r=x.apply(fx.rows[2],at=fx.rows[2].available_at)
        self.assertEqual(r.status,'quarantined');self.assertEqual(x.states[0].reconciliation,'required')
        self.assertEqual(x.states[0].submission,'proposed')

    def test_Q_simultaneous_ambiguous(self):
        src,ins=source();i=ins[0];one=row(i,'propose_send',1)
        second=row(i,'request_started',2,sequence=None,occurred_at=one.occurred_at,available_at=one.available_at)
        fx=b.fixture('fx','synthetic',(one,second));x=b.Book(src,(fx,),policy(),opt_in=True)
        self.assertEqual(run(x,fx)[-1].status,'quarantined');self.assertEqual(x.states[0].executed,0)

    def test_R_explicit_rejection(self):
        for kind,prefix in [('intent_rejected',()),('request_rejected',PREFIX[:3]),('order_rejected',PREFIX)]:
            x,fx,_,_=scenario(((kind,dict(reason='declared-rejection')),),prefix=prefix)
            s=self.applied(run(x,fx)[-1]);self.assertEqual(s.reason,'declared-rejection');self.assertEqual(s.executed,0)
            self.assertTrue(s.execution in ('locally_rejected','rejected') or s.submission=='rejected')

    def test_S_unknown_result(self):
        for kind in ('communication_failure','no_response','unknown'):
            x,fx,_,_=scenario(((kind,dict(reason='synthetic-timeout')),),prefix=PREFIX[:3])
            s=self.applied(run(x,fx)[-1]);self.assertEqual((s.submission,s.reconciliation),('unknown','required'))
            self.assertEqual(s.remaining,10);self.assertIsNone(s.average_price)

    def test_T_cancel_request_not_confirmation(self):
        x,fx,_,_=scenario((('propose_cancel',{}),));s=self.applied(run(x,fx)[-1])
        self.assertEqual((s.execution,s.cancellation,s.cancelled),('accepted','proposed',0))

    def test_U_fill_during_cancellation(self):
        x,fx,_,_=scenario((('propose_cancel',{}),('cancel_started',{}),('fill',dict(quantity='4',price='10'))))
        s=self.applied(run(x,fx)[-1]);self.assertEqual((s.execution,s.cancellation,s.executed,s.remaining),('partial','processing',4,6))

    def test_V_cancel_confirmed_remaining(self):
        x,fx,_,_=scenario((('fill',dict(quantity='4',price='10')),('propose_cancel',{}),('cancel_confirmed',dict(quantity='6'))))
        s=self.applied(run(x,fx)[-1]);self.assertEqual((s.execution,s.executed,s.cancelled,s.remaining),('cancelled',4,6,0))
        self.assertEqual(s.average_price,10)

    def test_W_cancel_rejected(self):
        x,fx,_,_=scenario((('propose_cancel',{}),('cancel_rejected',dict(reason='declared-too-late'))))
        s=self.applied(run(x,fx)[-1]);self.assertEqual((s.execution,s.cancellation,s.remaining),('accepted','rejected',10))

    def test_X_reported_expiry(self):
        x,fx,_,_=scenario((('fill',dict(quantity='4',price='10')),('expired',dict(quantity='6'))))
        s=self.applied(run(x,fx)[-1]);self.assertEqual((s.execution,s.expired,s.executed,s.remaining),('expired',6,4,0))

    def test_Y_late_fill_after_terminal(self):
        for terminal in ('expired','cancel_confirmed'):
            tail=(('propose_cancel',{}),) if terminal=='cancel_confirmed' else ()
            x,fx,_,_=scenario(tail+((terminal,dict(quantity='10')),('fill',dict(quantity='2',price='10'))))
            r=run(x,fx)[-1];self.assertEqual(r.status,'quarantined');s=x.states[0]
            self.assertEqual((s.executed,s.remaining,s.reconciliation),(0,0,'required'));self.assertFalse(s.fills)
            self.assertEqual(x.audits[-1].event.kind,'fill')

    def test_Z_forbidden_transition(self):
        x,fx,_,_=scenario((('activated',{}),));run(x,fx,4);head=x._head
        self.assertEqual(x.apply(fx.rows[-1],at=fx.rows[-1].available_at).status,'rejected');self.assertIs(x._head,head)

    def test_AA_units(self):
        x,fx,_,_=scenario((('fill',dict(quantity='1',price='10',unit='lots')),));run(x,fx,4);head=x._head
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertIs(x._head,head)

    def test_AB_metadata(self):
        src,ins=source();e=row(ins[0],'propose_send',1,metadata='incompatible-revision-hash')
        fx=b.fixture('fx','synthetic',(e,));x=b.Book(src,(fx,),policy(),opt_in=True)
        self.assertEqual(run(x,fx)[0].status,'rejected');self.assertFalse(x.audits)

    def test_AC_independent_orders(self):
        src,ins=source(count=2);rows=[]
        for i in ins:rows.extend(row(i,k,n+1) for n,k in enumerate(PREFIX))
        rows.append(row(ins[0],'fill',5,quantity='4',price='10'))
        rows.append(row(ins[1],'fill',5,quantity='2',price='12'))
        fx=b.fixture('fx','synthetic',tuple(rows));x=b.Book(src,(fx,),policy(),opt_in=True)
        for r in run(x,fx):self.applied(r)
        self.assertEqual([s.executed for s in x.states],[4,2]);self.assertNotEqual(x.states[0].local_order,x.states[1].local_order)

    def test_AD_scope_isolation(self):
        for field in ('strategy','instance'):
            src,ins=source();e=row(ins[0],'propose_send',1,**{field:'other'})
            fx=b.fixture('fx','synthetic',(e,));x=b.Book(src,(fx,),policy(),opt_in=True)
            self.assertEqual(run(x,fx)[0].status,'rejected');self.assertFalse(x.audits)

    def test_AE_atomicity(self):
        x,fx,_,_=scenario((('fill',dict(quantity='11',price='10')),));run(x,fx,4);head=x._head;seal=x._seal
        self.assertEqual(x.apply(fx.rows[-1],at=fx.rows[-1].available_at).status,'rejected')
        self.assertIs(head,x._head);self.assertEqual(seal,x._seal);self.assertFalse(x.states[0].fills)

    def test_AF_combined_limits(self):
        x,fx,_,_=scenario()
        for limits in ((256,1,100000,1048576),(256,2000000,1,1048576),(256,2000000,100000,100),(1,2000000,100000,1048576)):
            x._limits=limits;head=x._head
            self.assertEqual(x.apply(fx.rows[0],at=fx.rows[0].available_at).status,'blocked');self.assertIs(head,x._head)
        src,ins=source();fx=b.fixture('fx','synthetic',(row(ins[0],'propose_send',1),))
        with self.assertRaises(b.LifecycleError) as caught:b.Book(src,(fx,),policy(),opt_in=True,max_work=1000)
        self.assertEqual(caught.exception.status,'blocked')

    def test_AG_replay(self):
        x,fx,src,_=self.partials();results=run(x,fx)
        deliveries=tuple(b.Delivery(e,e.available_at) for e in fx.rows)
        r=b.replay(src,(fx,),policy(),deliveries,expected=results,opt_in=True)
        self.assertTrue(r.verified,r.reason);self.assertEqual(r.states,x.states);self.assertEqual(r.audit_root,x.audit_root)
        self.assertLessEqual(r.work,2000000)

    def test_AH_no_financial_execution(self):
        x,fx,_,ins=self.partials();run(x,fx)
        self.assertEqual(len(x.states[0].fills),3);self.assertIsNone(ins[0].effective_execution_price)
        self.assertTrue(all(a.event.origin=='synthetic_fixture' for a in x.audits))
        self.assertFalse(hasattr(x,'send'));self.assertFalse(hasattr(x,'position'));self.assertFalse(hasattr(x,'simulate'))

    def test_all_eight_intention_types(self):
        for kind in a.o.ORDER_TYPES:
            for side in ('buy','sell'):
                src,ins=source(kind,side)
                fx=b.fixture('fx','synthetic',(row(ins[0],'propose_send',1),))
                x=b.Book(src,(fx,),policy(),opt_in=True)
                self.assertEqual((x.intentions[0].order_type,x.intentions[0].side),(kind,side))

    def test_accepted_quantity_cap(self):
        src,ins=source();i=ins[0]
        rows=tuple(row(i,k,n+1,**(dict(quantity='6') if k=='accepted' else {})) for n,k in enumerate(PREFIX))
        rows+=(row(i,'fill',5,quantity='7',price='10'),)
        fx=b.fixture('fx','synthetic',rows);x=b.Book(src,(fx,),policy(),opt_in=True)
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertEqual(x.states[0].remaining,6)

    def test_acceptance_above_requested(self):
        x,fx,_,_=scenario((('accepted',dict(quantity='11')),),prefix=PREFIX[:3])
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertIsNone(x.states[0].accepted)

    def test_fill_conflicting_identity(self):
        src,ins=source();i=ins[0];rows=tuple(row(i,k,n+1) for n,k in enumerate(PREFIX))
        fill=row(i,'fill',5,quantity='4',price='10');rows+=(fill,replace(fill,event_id='conflicting',sequence=6,quantity=Decimal(3)))
        fx=b.fixture('fx','synthetic',rows);x=b.Book(src,(fx,),policy(),opt_in=True)
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertEqual(x.states[0].executed,4)

    def test_late_occurrence_is_quarantined(self):
        src,ins=source();i=ins[0];rows=tuple(row(i,k,n+1) for n,k in enumerate(PREFIX))
        rows+=(row(i,'fill',5,quantity='1',price='10',occurred_at=rows[1].occurred_at),)
        fx=b.fixture('fx','synthetic',rows);x=b.Book(src,(fx,),policy(),opt_in=True)
        self.assertEqual(run(x,fx)[-1].status,'quarantined');self.assertEqual(x.states[0].executed,0)

    def test_simultaneous_with_explicit_sequence(self):
        src,ins=source();i=ins[0];rows=tuple(row(i,k,n+1) for n,k in enumerate(PREFIX))
        rows=tuple(replace(e,occurred_at=rows[-1].occurred_at,available_at=rows[-1].available_at) for e in rows)
        fx=b.fixture('fx','synthetic',rows);x=b.Book(src,(fx,),policy(),opt_in=True)
        for r in run(x,fx):self.applied(r)
        self.assertEqual(x.states[0].execution,'accepted')

    def test_unknown_blocks_new_fills(self):
        x,fx,_,_=scenario((('unknown',dict(reason='uncertain')),('fill',dict(quantity='1',price='10'))))
        results=run(x,fx);self.assertEqual(results[-1].status,'quarantined');self.assertEqual(x.states[0].executed,0)

    def test_cancel_uncertainty_distinct(self):
        src,ins=source();i=ins[0]
        x,fx,_,_=scenario((('propose_cancel',{}),('no_response',dict(reason='timeout',request='local:cancel-request-'+i.request_key,
            attempt='local:cancel-attempt-'+i.request_key))),source_value=(src,ins))
        s=self.applied(run(x,fx)[-1]);self.assertEqual((s.submission,s.cancellation,s.reconciliation),('accepted','unknown','required'))

    def test_cancel_terminal_quantity_requires_proof(self):
        x,fx,_,_=scenario((('propose_cancel',{}),('cancel_confirmed',dict(quantity='9'))))
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertEqual(x.states[0].cancelled,0)

    def test_fill_without_price_or_identity(self):
        for changes in (dict(quantity='1'),dict(quantity='1',price='10',fill_id=None)):
            x,fx,_,_=scenario((('fill',changes),));self.assertEqual(run(x,fx)[-1].status,'rejected')

    def test_off_grid_price_and_quantity(self):
        for kw in (dict(quantity='1',price='10.01'),dict(quantity='.5',price='10'),dict(quantity='0',price='10')):
            x,fx,_,_=scenario((('fill',kw),));self.assertEqual(run(x,fx)[-1].status,'rejected')

    def test_correction_blocked_auditably(self):
        src,ins=source();i=ins[0]
        tail=(('correction',dict(reason='explicit-correction',correction_of='event-'+i.request_key+'-4')),)
        x,fx,_,_=scenario(tail,source_value=(src,ins));r=run(x,fx)[-1]
        self.assertEqual(r.status,'quarantined');self.assertEqual(x.states[0].reconciliation,'blocked')
        self.assertEqual(x.states[0].execution,'accepted');self.assertEqual(x.audits[-1].event.correction_of,fx.rows[3].event_id)

    def test_real_origin_and_external_names_rejected(self):
        x,fx,_,_=scenario((('accepted',dict(venue_order='broker-order-123')),),prefix=PREFIX[:3])
        self.assertEqual(run(x,fx)[-1].status,'rejected')
        with self.assertRaises(ValueError):b.fixture('fx','real',(replace(fx.rows[0],origin='broker'),))

    def test_bad_fixture_proof(self):
        x,fx,_,_=scenario();bad=replace(fx.rows[0],evidence='invented')
        self.assertEqual(x.apply(bad,at=bad.available_at).status,'rejected');self.assertFalse(x.audits)

    def test_replay_detects_divergent_admission(self):
        x,fx,src,_=scenario();results=run(x,fx);expected=results[:-1]+(replace(results[-1],status='invented'),)
        r=b.replay(src,(fx,),policy(),tuple(b.Delivery(e,e.available_at) for e in fx.rows),expected=expected,opt_in=True)
        self.assertFalse(r.verified)

    def test_replay_preserves_duplicates_and_rejections(self):
        x,fx,src,_=scenario((('fill',dict(quantity='11',price='10')),))
        deliveries=tuple(b.Delivery(e,e.available_at) for e in fx.rows)+(b.Delivery(fx.rows[0],fx.rows[-1].available_at),)
        results=tuple(x.apply(d.event,at=d.at) for d in deliveries)
        self.assertEqual(results[-2].status,'rejected');self.assertEqual(results[-1].status,'duplicate')
        r=b.replay(src,(fx,),policy(),deliveries,expected=results,opt_in=True);self.assertTrue(r.verified,r.reason)

    def test_context_independent_decimal(self):
        x,fx,_,_=self.partials()
        with localcontext() as ctx:
            ctx.prec=3;ctx.rounding=ROUND_DOWN
            results=run(x,fx)
        self.assertEqual(results[-1].status,'applied');self.assertEqual(x.states[0].average_price,Decimal('11.8'))

    def test_source_reconstruction_rejects_adulteration(self):
        src,ins=source();decision,specs=src.batches[0];inp=decision.inputs[0];req=inp.capture.request
        req=replace(req,evaluation=replace(req.evaluation,value=False))
        decision=replace(decision,inputs=(replace(inp,capture=replace(inp.capture,request=req)),))
        src=replace(src,batches=((decision,specs),));fx=b.fixture('fx','synthetic',(row(ins[0],'propose_send',1),))
        with self.assertRaises(b.LifecycleError):b.Book(src,(fx,),policy(),opt_in=True)

    def test_opt_in_policy_and_quotas(self):
        src,ins=source();fx=b.fixture('fx','synthetic',(row(ins[0],'propose_send',1),))
        with self.assertRaises(ValueError):b.Book(src,(fx,),policy())
        with self.assertRaises(ValueError):b.Book(src,(fx,),policy(),opt_in=True,max_work=2000001)
        with self.assertRaises(ValueError):b.Policy('sort_favorably','quarantine','quarantine','block','half_even')

    def test_immutable_state_and_events(self):
        x,fx,_,_=scenario()
        with self.assertRaises(FrozenInstanceError):x.states[0].executed=Decimal(999)
        with self.assertRaises(FrozenInstanceError):fx.rows[0].price=Decimal(999)

    def test_integrity_mutation_no_partial_state(self):
        x,fx,_,_=scenario();head=x._head
        object.__setattr__(fx.rows[0],'reason','tampered')
        self.assertEqual(x.apply(fx.rows[0],at=fx.rows[0].available_at).status,'rejected');self.assertIs(x._head,head)

    def test_stop_requires_declared_activation(self):
        x,fx,_,_=scenario((('fill',dict(quantity='1',price='10')),),order_type='stop')
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertEqual(x.states[0].executed,0)

    def test_temporal_contradictions(self):
        src,ins=source();i=ins[0];e=row(i,'propose_send',1,available_at=i.issued_at)
        fx=b.fixture('fx','synthetic',(e,));x=b.Book(src,(fx,),policy(),opt_in=True)
        self.assertEqual(x.apply(fx.rows[0],at=fx.rows[0].occurred_at).status,'rejected');self.assertFalse(x.audits)

    def test_replay_cumulative_ceiling(self):
        x,fx,src,_=self.partials();results=run(x,fx)
        maximum=dict(x.creation_cost)['work']+dict(results[0].cost)['work']+1
        r=b.replay(src,(fx,),policy(),tuple(b.Delivery(e,e.available_at) for e in fx.rows),
                   expected=results,opt_in=True,max_work=maximum)
        self.assertFalse(r.verified);self.assertLess(len(r.results),len(results))

    def test_partial_then_rejection_cannot_erase_fill(self):
        x,fx,_,_=scenario((('fill',dict(quantity='4',price='10')),('order_rejected',dict(reason='contradictory'))))
        results=run(x,fx);self.assertEqual(results[-1].status,'rejected');self.assertEqual(x.states[0].executed,4)

    def test_fill_before_acceptance(self):
        x,fx,_,_=scenario((('fill',dict(quantity='1',price='10')),),prefix=PREFIX[:3])
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertFalse(x.states[0].fills)

    def test_cancel_confirmed_without_request(self):
        x,fx,_,_=scenario((('cancel_confirmed',dict(quantity='10')),))
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertEqual(x.states[0].remaining,10)

    def test_no_automatic_retry_after_unknown(self):
        x,fx,_,_=scenario((('unknown',dict(reason='timeout')),
                          ('propose_send',dict(request='local:new-request',attempt='local:new-attempt',venue_order=None))),prefix=PREFIX[:3])
        self.assertEqual(run(x,fx)[-1].status,'quarantined');self.assertEqual(x.states[0].request,'local:request-entry-0')

    def test_accepted_reduction_is_not_cancelled_quantity(self):
        x,fx,_,_=scenario((('accepted',dict(quantity='6')),('fill',dict(quantity='6',price='10'))),prefix=PREFIX[:3])
        s=self.applied(run(x,fx)[-1]);self.assertEqual((s.requested,s.authorized,s.accepted,s.executed,s.cancelled,s.expired),(10,10,6,6,0,0))

    def test_repeating_after_terminal_is_idempotent(self):
        x,fx,_,_=self.partials();run(x,fx);head=x._head
        for event in fx.rows:
            self.assertEqual(x.apply(event,at=fx.rows[-1].available_at).status,'duplicate');self.assertIs(x._head,head)

    def test_missing_rejection_reason(self):
        x,fx,_,_=scenario((('request_rejected',{}),),prefix=PREFIX[:3])
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertEqual(x.states[0].submission,'acknowledged')

    def test_cancel_complete_fill_race(self):
        x,fx,_,_=scenario((('propose_cancel',{}),('fill',dict(quantity='10',price='10')),('cancel_confirmed',dict(quantity='10'))))
        results=run(x,fx);self.assertEqual(results[-1].status,'quarantined')
        self.assertEqual((x.states[0].execution,x.states[0].executed,x.states[0].cancelled),('filled',10,0))

    def test_no_precedence_between_independent_orders(self):
        src,ins=source(count=2);rows=tuple(row(i,k,n+1) for i in ins for n,k in enumerate(PREFIX))
        fx=b.fixture('fx','synthetic',rows)
        x=b.Book(src,(fx,),policy(),opt_in=True);y=b.Book(src,(fx,),policy(),opt_in=True)
        run(x,fx)
        for event in fx.rows[4:]+fx.rows[:4]:self.applied(y.apply(event,at=event.available_at))
        self.assertEqual(x.states,y.states);self.assertNotEqual(x.audit_root,y.audit_root)

    def test_cancellation_attempt_identity_not_reused(self):
        src,ins=source();i=ins[0]
        tail=(('propose_cancel',{}),('cancel_rejected',dict(reason='denied')),
              ('propose_cancel',dict(request='local:new-cancel',attempt='local:new-cancel-attempt')),
              ('cancel_rejected',dict(reason='denied',request='local:new-cancel',attempt='local:new-cancel-attempt')),
              ('propose_cancel',{}))
        x,fx,_,_=scenario(tail,source_value=(src,ins));self.assertEqual(run(x,fx)[-1].status,'rejected')
        self.assertEqual(x.states[0].cancel_request,'local:new-cancel')

    def test_unknown_wrong_venue_order(self):
        x,fx,_,_=scenario((('unknown',dict(reason='timeout',venue_order='synthetic:other-order')),))
        self.assertEqual(run(x,fx)[-1].status,'rejected');self.assertEqual(x.states[0].reconciliation,'clear')

    def test_average_need_not_be_on_price_grid(self):
        x,fx,_,_=scenario((('fill',dict(quantity='1',price='10')),('fill',dict(quantity='1',price='10.05'))))
        s=self.applied(run(x,fx)[-1]);self.assertEqual(s.average_price,Decimal('10.025'))
        self.assertEqual((s.executed,s.remaining),(2,8))


if __name__=='__main__':unittest.main()
