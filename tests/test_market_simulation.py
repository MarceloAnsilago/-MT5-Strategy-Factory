"""C small quote fixtures; explicit manual price/quantity/time oracles."""
from dataclasses import replace,FrozenInstanceError
from datetime import timedelta
from decimal import Decimal,localcontext,ROUND_DOWN
import unittest
import test_order_lifecycle as f
import test_event_consumption as ef
from strategy_factory import market_simulation_v1 as c


def instant(i,ms):return (c.memory.timestamp(i.issued_at)+timedelta(milliseconds=ms)).isoformat()


def policy(**kw):
    return replace(c.Policy(0,0,'first_eligible_at_delivery','sequence_or_block','unique_priority',
        'synthetic_zero',0,'reject','unavailable'),**kw)


def quote(i,ms=1000,**kw):
    for name in ('bid','ask','last','bid_quantity','ask_quantity'):
        if name in kw and kw[name] is not None:kw[name]=Decimal(kw[name])
    o=c.Observation('quote-'+str(ms),i.instrument,i.metadata.provider,i.consumer.dataset,i.consumer.revision,
        instant(i,ms),instant(i,ms),2,'test-sequence',Decimal('10'),Decimal('10.10'),Decimal('10.05'),
        Decimal(20),Decimal(20),'bid-pool','ask-pool',i.quantity.unit,i.metadata.identity,True,True,
        'synthetic','explicit-test-quote','fixture-row-'+str(ms))
    return c.observation(replace(o,**kw))


def request(ins,*,key='request',as_of=1000,submitted=0,fill='FOK',priorities=None,p=None,sequence=1):
    priorities=priorities if priorities is not None else tuple(range(len(ins)))
    return c.Request(key,instant(ins[0],submitted),instant(ins[0],as_of),sequence,'test-sequence',
        tuple(c.Ticket(i.identity,fill,priority) for i,priority in zip(ins,priorities)),p or policy())


def tape(i,rows=None,until=1000,**kw):
    values=dict(provider=i.metadata.provider,dataset=i.consumer.dataset,revision=i.consumer.revision,
        coverage_from=i.issued_at,coverage_until=instant(i,until),rows=rows if rows is not None else (quote(i),))
    values.update(kw)
    return c.Tape(**values)


def fixture(*,count=1,side='buy',kind='market',q=None,fill='FOK',p=None,**request_kw):
    src,ins=f.source(kind,side,count)
    model=c.Model(src,opt_in=True)
    r=request(ins,fill=fill,p=p,**request_kw)
    return model,r,tape(ins[0],(q(ins[0]) if q else quote(ins[0]),)),src,ins


class MarketAcceptance(unittest.TestCase):
    def simulated(self,m,r,t):
        result=m.run(r,t);self.assertEqual(result.status,'simulated',result.reason);return result

    def test_A_buy_ask(self):
        m,r,t,_,_=fixture();x=self.simulated(m,r,t)
        self.assertEqual(x.states[0].fills[0].price,Decimal('10.10'));self.assertEqual(x.prices[0][1].base,Decimal('10.10'))

    def test_B_sell_bid(self):
        m,r,t,_,_=fixture(side='sell');x=self.simulated(m,r,t)
        self.assertEqual(x.states[0].fills[0].price,10);self.assertEqual(x.states[0].executed,10)

    def test_C_nonzero_spread(self):
        m,r,t,_,_=fixture();p=self.simulated(m,r,t).prices[0][1]
        self.assertEqual((p.spread,p.spread_points,p.spread_ticks),(Decimal('.10'),10,2))
        self.assertEqual(p.simulated,Decimal('10.10'))

    def test_D_explicit_slippage(self):
        for side,want in (('buy','10.20'),('sell','9.90')):
            m,r,t,_,_=fixture(side=side,p=policy(slippage='adverse_ticks',slippage_ticks=2))
            p=self.simulated(m,r,t).prices[0][1];self.assertEqual(p.simulated,Decimal(want))
            self.assertEqual(abs(p.slippage),Decimal('.10'))

    def test_E_missing_policy(self):
        m,r,t,_,_=fixture();self.assertEqual(m.run(replace(r,policy=None),t).status,'rejected');self.assertFalse(m.results)

    def test_F_invalid_quote(self):
        for values in (dict(bid='11',ask='10'),dict(ask='-1'),dict(ask='10.01')):
            m,r,t,_,_=fixture(q=lambda i:quote(i,**values))
            self.assertEqual(m.run(r,t).status,'rejected');self.assertFalse(m.pools)

    def test_G_stale(self):
        m,r,_,_,ins=fixture(p=policy(max_age_ms=100));i=ins[0]
        t=tape(i,(quote(i,100,available_at=instant(i,1000)),))
        self.assertEqual(m.run(r,t).status,'unavailable');self.assertFalse(m.results)

    def test_H_before_intention(self):
        m,r,_,_,ins=fixture();i=ins[0];o=quote(i,-1000)
        t=tape(i,(o,),coverage_from=instant(i,-1000))
        self.assertEqual(m.run(r,t).status,'unavailable');self.assertFalse(m.pools)

    def test_I_not_yet_available(self):
        m,r,_,_,ins=fixture();i=ins[0]
        t=tape(i,(quote(i,1000,available_at=instant(i,2000)),),until=2000)
        self.assertEqual(m.run(r,t).status,'unavailable');self.assertFalse(m.pools)

    def test_J_next_eligible(self):
        m,r,_,_,ins=fixture();i=ins[0]
        t=tape(i,(quote(i,100,ask='10.20'),quote(i,1000,ask='12.00')),until=1000)
        r=replace(r,submitted_at=instant(i,200))
        self.assertEqual(self.simulated(m,r,t).states[0].fills[0].price,12)

    def test_K_simultaneous_unordered(self):
        m,r,_,_,ins=fixture(as_of=0);i=ins[0]
        t=tape(i,(quote(i,0,sequence=None),),until=0)
        self.assertEqual(m.run(r,t).status,'blocked');self.assertFalse(m.results)

    def test_L_latency(self):
        m,r,_,_,ins=fixture(p=policy(latency_ms=500));i=ins[0]
        t=tape(i,(quote(i,100),quote(i,1000,ask='11.00')),until=1000)
        self.assertEqual(self.simulated(m,r,t).states[0].fills[0].price,11)

    def test_M_price_gap(self):
        m,r,t,_,_=fixture(q=lambda i:quote(i,bid='30',ask='30.10',last='30.05'))
        x=self.simulated(m,r,t);self.assertEqual(x.states[0].fills[0].price,Decimal('30.10'))
        self.assertIsNone(x.prices[0][1].reference)

    def test_N_closed_market(self):
        m,r,t,_,_=fixture(q=lambda i:quote(i,market_open=False))
        self.assertEqual(m.run(r,t).status,'unavailable');self.assertFalse(m.pools)

    def test_O_required_side_missing(self):
        for side,kw in (('buy',dict(ask=None)),('sell',dict(bid=None))):
            m,r,t,_,_=fixture(side=side,q=lambda i:quote(i,**kw))
            self.assertEqual(m.run(r,t).status,'unavailable');self.assertFalse(m.results)

    def test_P_last_not_bid_ask(self):
        m,r,t,_,_=fixture(q=lambda i:quote(i,bid=None,ask=None,last='10'))
        self.assertEqual(m.run(r,t).status,'unavailable');self.assertFalse(m.pools)

    def test_Q_full(self):
        m,r,t,_,_=fixture(q=lambda i:quote(i,ask_quantity='10'))
        x=self.simulated(m,r,t);self.assertEqual((x.states[0].execution,x.states[0].executed,x.states[0].remaining),('filled',10,0))
        self.assertEqual(x.consumptions[0].quantity,10);self.assertEqual(m.pools[0].consumed,10)

    def test_R_partial(self):
        m,r,t,_,_=fixture(fill='IOC',q=lambda i:quote(i,ask_quantity='4'))
        x=self.simulated(m,r,t);s=x.states[0]
        self.assertEqual((s.executed,s.cancelled,s.remaining),(4,6,0));self.assertEqual(s.execution,'cancelled')
        self.assertEqual([e.event.kind for e in x.events],['propose_send','request_started','ack','accepted','fill','propose_cancel','cancel_confirmed'])

    def test_S_insufficient_liquidity(self):
        m,r,t,_,_=fixture(q=lambda i:quote(i,ask_quantity='4'))
        x=self.simulated(m,r,t);self.assertEqual(x.states[0].submission,'rejected');self.assertFalse(x.states[0].fills)
        self.assertFalse(x.consumptions);self.assertEqual(m.pools[0].consumed,0)

    def test_T_zero_liquidity(self):
        m,r,t,_,_=fixture(fill='IOC',q=lambda i:quote(i,ask_quantity='0'))
        x=self.simulated(m,r,t);self.assertEqual((x.states[0].executed,x.states[0].cancelled),(0,10));self.assertFalse(x.consumptions)

    def test_U_unavailable_liquidity(self):
        m,r,t,_,_=fixture(q=lambda i:quote(i,ask_quantity=None))
        self.assertEqual(m.run(r,t).status,'unavailable');self.assertFalse(m.pools)

    def test_V_fok_rejection(self):
        m,r,t,_,_=fixture(fill='FOK',q=lambda i:quote(i,ask_quantity='9'))
        x=self.simulated(m,r,t);self.assertEqual(x.events[-1].event.kind,'request_rejected');self.assertEqual(x.states[0].executed,0)

    def test_W_ioc_remainder(self):
        m,r,t,_,_=fixture(fill='IOC',q=lambda i:quote(i,ask_quantity='3'))
        x=self.simulated(m,r,t);self.assertEqual((x.states[0].executed,x.states[0].cancelled),(3,7))
        self.assertEqual(x.events[-1].event.quantity,7)

    def test_X_competing_orders(self):
        m,r,t,_,ins=fixture(count=2,q=lambda i:quote(i,ask_quantity='10'))
        x=self.simulated(m,r,t);states={s.intent:s for s in x.states}
        # Larger declared priority wins; first ticket has priority zero.
        self.assertEqual(states[ins[1].identity].executed,10);self.assertEqual(states[ins[0].identity].executed,0)
        self.assertEqual(sum(p.consumed for p in m.pools),10)

    def test_Y_unresolved_priority(self):
        for priorities in ((None,None),(1,1)):
            m,r,t,_,_=fixture(count=2,priorities=priorities)
            self.assertEqual(m.run(r,t).status,'blocked');self.assertFalse(m.results);self.assertFalse(m.pools)

    def test_Z_idempotence(self):
        m,r,t,_,_=fixture();first=self.simulated(m,r,t);head=m._head
        again=m.run(r,t);self.assertEqual(again.status,'idempotent');self.assertEqual(again.events,first.events)
        self.assertIs(m._head,head);self.assertEqual(sum(p.consumed for p in m.pools),10)

    def test_AA_divergent_identity(self):
        m,r,t,_,_=fixture();self.simulated(m,r,t);head=m._head
        bad=replace(r,policy=policy(slippage='adverse_ticks',slippage_ticks=1))
        self.assertEqual(m.run(bad,t).status,'rejected');self.assertIs(m._head,head)

    def test_AB_incompatible_units_instrument(self):
        for kw in (dict(unit='lots'),dict(instrument='VALE3'),dict(metadata='different'),dict(provider='other')):
            m,r,_,_,ins=fixture();i=ins[0]
            o=quote(i,**kw)
            t=c.Tape(o.provider,o.dataset,o.revision,i.issued_at,instant(i,1000),(o,))
            self.assertEqual(m.run(r,t).status,'rejected');self.assertFalse(m.pools)

    def test_AC_no_implicit_price_normalization(self):
        m,r,t,_,_=fixture(q=lambda i:quote(i,ask='10.12'))
        self.assertEqual(m.run(r,t).status,'rejected');self.assertFalse(m.results)
        with self.assertRaises(ValueError):policy(price_normalization='nearest_half_up')

    def test_AD_tampered_evidence(self):
        m,r,t,_,_=fixture();head=m._head
        object.__setattr__(t.rows[0],'evidence','missing')
        self.assertEqual(m.run(r,t).status,'rejected');self.assertIs(m._head,head)

    def test_AE_atomic_failure(self):
        m,r,t,_,_=fixture(count=2);head=m._head;seal=m._seal
        m._limits=(256,2000000,100,1048576)
        self.assertEqual(m.run(r,t).status,'blocked');self.assertIs(m._head,head);self.assertEqual(m._seal,seal)
        self.assertFalse(m.pools);self.assertTrue(all(s.executed==0 for s in m.states))

    def test_AF_combined_limits(self):
        for limits in ((256,1000,100000,1048576),(256,2000000,100,1048576),(256,2000000,100000,1000),(10,2000000,100000,1048576)):
            m,r,t,_,_=fixture();head=m._head;m._limits=limits
            self.assertEqual(m.run(r,t).status,'blocked');self.assertIs(m._head,head)

    def test_AG_replay(self):
        m,r,t,src,_=fixture(fill='IOC',q=lambda i:quote(i,ask_quantity='4'))
        first=self.simulated(m,r,t)
        v=c.replay(src,((r,t),),expected=(first,),opt_in=True)
        self.assertTrue(v['verified'],v['reason']);self.assertEqual(v['states'],m.states);self.assertEqual(v['pools'],m.pools)
        self.assertLessEqual(v['work'],2000000)

    def test_AH_future_prefix_extension(self):
        m,r,t,src,ins=fixture();first=self.simulated(m,r,t);i=ins[0]
        extended=tape(i,t.rows+(quote(i,2000,ask='9.00',bid='8.90',ask_liquidity='future-ask',bid_liquidity='future-bid'),),until=2000)
        again=m.run(r,extended);self.assertEqual(again.status,'idempotent');self.assertEqual(again.events,first.events)
        other=c.Model(src,opt_in=True);second=self.simulated(other,r,extended)
        self.assertEqual(replace(first,cost=()),replace(second,cost=()))

    def test_AI_lifecycle_integration(self):
        m,r,t,_,_=fixture();x=self.simulated(m,r,t);book=m._head.lifecycle_books[0][1]
        self.assertEqual(tuple(a.event for a in book.audits),tuple(e.event for e in x.events))
        self.assertTrue(all(e.origin=='market_model_simulation' and e.bridge==c.BRIDGE_VERSION for e in x.events))
        self.assertTrue(all(e.event.provenance.startswith(c.VERSION) for e in x.events))
        self.assertEqual(x.states[0],book.state(x.states[0].intent))
        self.assertEqual(x.events[0].event.occurred_at,c.memory.stamp(r.submitted_at))
        self.assertEqual(x.events[0].event.available_at,x.observation.available_at)

    def test_AJ_no_ohlc_trajectory(self):
        m,r,t,_,_=fixture();self.assertFalse(hasattr(t.rows[0],'high'));self.assertFalse(hasattr(t.rows[0],'close'))
        with self.assertRaises(ValueError):c.observation(replace(t.rows[0],kind='ohlc'))

    def test_AK_no_invented_costs(self):
        m,r,t,_,ins=fixture();x=self.simulated(m,r,t)
        self.assertIsNone(x.prices[0][1].financial_costs);self.assertIsNone(ins[0].effective_execution_price)
        self.assertFalse(hasattr(m,'equity'));self.assertFalse(hasattr(m,'profit'))

    def test_AL_pending_rejected(self):
        for kind in ('stop','limit','stop_limit'):
            m,r,t,_,_=fixture(kind=kind);self.assertEqual(m.run(r,t).status,'rejected');self.assertFalse(m.pools)

    def test_return_reserved(self):
        m,r,t,_,_=fixture(fill='RETURN');self.assertEqual(m.run(r,t).status,'rejected')

    def test_simultaneous_sequence_valid(self):
        m,r,_,_,ins=fixture(as_of=0);i=ins[0]
        self.simulated(m,r,tape(i,(quote(i,0,sequence=2),),until=0))

    def test_multiple_simultaneous_quote_ambiguity(self):
        m,r,_,_,ins=fixture();i=ins[0]
        one=quote(i,sequence=None);two=quote(i,observation_id='second',sequence=None,ask='10.20')
        self.assertEqual(m.run(r,tape(i,(one,two))).status,'blocked');self.assertFalse(m.pools)

    def test_simultaneous_quotes_sequence_not_best(self):
        m,r,_,_,ins=fixture();i=ins[0]
        one=quote(i,sequence=2,ask='10.20');two=quote(i,observation_id='second',sequence=3,ask='10.10')
        x=self.simulated(m,r,tape(i,(two,one)))
        self.assertEqual(x.states[0].fills[0].price,Decimal('10.20'))

    def test_no_skipping_missed_first_quote(self):
        m,r,_,_,ins=fixture();i=ins[0]
        t=tape(i,(quote(i,100,ask='11.00'),quote(i,1000,ask='10.10')))
        self.assertEqual(m.run(r,t).status,'unavailable');self.assertFalse(m.pools)

    def test_discontinuous_data(self):
        m,r,t,_,_=fixture(q=lambda i:quote(i,continuous=False));self.assertEqual(m.run(r,t).status,'unavailable')

    def test_late_out_of_order_tape(self):
        m,r,_,_,ins=fixture();i=ins[0]
        t=tape(i,(quote(i,500),quote(i,100,available_at=instant(i,1000))))
        self.assertEqual(m.run(r,t).status,'blocked');self.assertFalse(m.pools)

    def test_negative_or_missing_pool(self):
        for kw in (dict(ask_quantity='-1'),dict(ask_quantity='.5'),dict(ask_liquidity=None)):
            m,r,t,_,_=fixture(q=lambda i:quote(i,**kw));self.assertIn(m.run(r,t).status,('rejected','unavailable'))
            self.assertFalse(m.pools)

    def test_opposite_side_absent_remains_unknown(self):
        m,r,t,_,_=fixture(q=lambda i:quote(i,bid=None,bid_quantity=None,bid_liquidity=None))
        p=self.simulated(m,r,t).prices[0][1];self.assertIsNone(p.bid);self.assertIsNone(p.spread);self.assertIsNone(p.spread_ticks)

    def test_source_revision(self):
        m,r,_,_,ins=fixture();i=ins[0];o=quote(i,revision='changed')
        t=c.Tape(o.provider,o.dataset,o.revision,i.issued_at,instant(i,1000),(o,))
        self.assertEqual(m.run(r,t).status,'rejected');self.assertFalse(m.results)

    def test_non_synthetic_origin_not_promoted(self):
        for origin in ('observed','authenticated'):
            m,r,t,_,_=fixture(q=lambda i:quote(i,origin=origin));self.assertEqual(m.run(r,t).status,'rejected')

    def test_future_price_unavailable(self):
        m,r,_,_,ins=fixture();i=ins[0]
        future=quote(i,2000,bid='1.00',ask='1.05')
        self.assertEqual(m.run(r,tape(i,(future,),until=2000)).status,'unavailable');self.assertFalse(m.pools)

    def test_replay_mismatch(self):
        m,r,t,src,_=fixture();x=self.simulated(m,r,t)
        v=c.replay(src,((r,t),),expected=(replace(x,execution='invented'),),opt_in=True)
        self.assertFalse(v['verified'])

    def test_context_independence(self):
        m,r,t,src,_=fixture(fill='IOC',p=policy(slippage='adverse_ticks',slippage_ticks=1),q=lambda i:quote(i,ask_quantity='4'))
        with localcontext() as ctx:
            ctx.prec=3;ctx.rounding=ROUND_DOWN;x=m.run(r,t)
        self.assertEqual(x.status,'simulated',x.reason);other=c.Model(src,opt_in=True)
        y=other.run(r,t);self.assertEqual(replace(x,cost=()),replace(y,cost=()))

    def test_no_repeat_intention_new_request(self):
        m,r,t,_,_=fixture();self.simulated(m,r,t);head=m._head
        self.assertEqual(m.run(replace(r,key='second'),t).status,'rejected');self.assertIs(m._head,head)

    def test_opt_in_and_quota(self):
        src,_=f.source()
        with self.assertRaises(ValueError):c.Model(src)
        with self.assertRaises(ValueError):c.Model(src,opt_in=True,max_work=2000001)

    def test_sealed_number_and_observation_identity(self):
        _,ins=f.source();i=ins[0]
        with self.assertRaises(ValueError):quote(i,ask='NaN')
        with self.assertRaises(ValueError):quote(i,ask=Decimal('Infinity'))
        q=quote(i)
        with self.assertRaises(ValueError):tape(i,(q,q))
        with self.assertRaises(FrozenInstanceError):q.ask=Decimal(1)

    def test_liquidity_across_requests(self):
        m,_,t,src,ins=fixture(count=2,q=lambda i:quote(i,ask_quantity='10'))
        one=request((ins[0],),sequence=1,key='one');two=request((ins[1],),sequence=2,key='two')
        self.simulated(m,one,t);x=self.simulated(m,two,t)
        self.assertEqual(x.states[0].executed,0);self.assertEqual(sum(p.consumed for p in m.pools),10)
        self.assertEqual([s.executed for s in m.states],[10,0])
        fresh=c.Model(src,opt_in=True);other=self.simulated(fresh,two,t)
        self.assertEqual(other.states[0].executed,10)
        self.assertNotEqual(x.causal_context,other.causal_context)
        self.assertNotEqual(x.execution,other.execution)
        self.assertNotEqual(x.events[0].event.event_id,other.events[0].event.event_id)

    def test_same_time_requests_need_order(self):
        m,_,t,_,ins=fixture(count=2,q=lambda i:quote(i,ask_quantity='10'))
        one=request((ins[0],),sequence=1,key='one');two=request((ins[1],),sequence=None,key='two')
        self.simulated(m,one,t);head=m._head
        self.assertEqual(m.run(two,t).status,'blocked');self.assertIs(m._head,head)
        alias=replace(two,as_of=two.as_of.replace('+00:00','Z'))
        self.assertEqual(m.run(alias,t).status,'blocked');self.assertIs(m._head,head)

    def test_pool_identity_restatement_does_not_refill(self):
        m,_,t,_,ins=fixture(count=2,q=lambda i:quote(i,ask_quantity='10'))
        self.simulated(m,request((ins[0],),key='one'),t)
        later=quote(ins[0],2000,ask_quantity='10')
        extended=tape(ins[0],t.rows+(later,),until=2000)
        x=self.simulated(m,request((ins[1],),key='two',as_of=2000,submitted=1500),extended)
        self.assertEqual(x.states[0].executed,0);self.assertEqual(sum(p.consumed for p in m.pools),10)

    def test_pool_identity_divergent_content(self):
        m,_,t,_,ins=fixture(count=2,q=lambda i:quote(i,ask_quantity='10'))
        self.simulated(m,request((ins[0],),key='one'),t);head=m._head
        extended=tape(ins[0],t.rows+(quote(ins[0],2000,ask_quantity='20'),),until=2000)
        self.assertEqual(m.run(request((ins[1],),key='two',as_of=2000,submitted=1500),extended).status,'rejected');self.assertIs(m._head,head)

    def test_prior_quote_prefix_cannot_change(self):
        m,_,t,_,ins=fixture(count=2);self.simulated(m,request((ins[0],),key='one'),t);head=m._head
        changed=tape(ins[0],(quote(ins[0],ask='10.20'),quote(ins[0],2000,ask_liquidity='new')),until=2000)
        self.assertEqual(m.run(request((ins[1],),key='two',as_of=2000),changed).status,'rejected');self.assertIs(m._head,head)

    def test_failure_after_private_lifecycle_work(self):
        m,r,t,_,_=fixture();head=m._head;m._limits=(256,190000,100000,1048576)
        x=m.run(r,t);self.assertEqual(x.status,'blocked');self.assertIs(m._head,head)
        self.assertFalse(m.pools);self.assertFalse(m.results);self.assertEqual(m.states[0].executed,0)
        self.assertGreater(dict(x.cost)['work'],100000)

    def test_two_ioc_capacity_block_not_partial_publication(self):
        m,r,t,_,_=fixture(count=2,fill='IOC',q=lambda i:quote(i,ask_quantity='15'));head=m._head
        x=m.run(r,t);self.assertEqual(x.status,'blocked');self.assertIs(m._head,head)
        self.assertFalse(m.pools);self.assertTrue(all(s.executed==0 for s in m.states))
        self.assertGreater(dict(x.cost)['entries'],100000)

    def test_explicit_slippage_cannot_make_invalid_price(self):
        m,r,t,_,_=fixture(side='sell',p=policy(slippage='adverse_ticks',slippage_ticks=1000))
        self.assertEqual(m.run(r,t).status,'rejected');self.assertFalse(m.pools)

    def test_replay_includes_idempotent_retry(self):
        m,r,t,src,_=fixture();one=self.simulated(m,r,t);two=m.run(r,t)
        v=c.replay(src,((r,t),(r,t)),expected=(one,two),opt_in=True)
        self.assertTrue(v['verified'],v['reason']);self.assertEqual(v['states'][0].executed,10)

    def test_replay_cumulative_budget(self):
        m,r,t,src,_=fixture();x=self.simulated(m,r,t)
        maximum=dict(m.creation_cost)['work']+10000
        v=c.replay(src,((r,t),),expected=(x,),opt_in=True,max_work=maximum)
        self.assertFalse(v['verified']);self.assertEqual(v['states'][0].executed,0)

    def test_unknown_market_or_continuity(self):
        for kw in (dict(market_open=None),dict(continuous=None)):
            m,r,t,_,_=fixture(q=lambda i:quote(i,**kw));self.assertEqual(m.run(r,t).status,'unavailable');self.assertFalse(m.pools)

    def test_dataset_coverage_missing(self):
        m,r,t,_,ins=fixture();t=tape(ins[0],(),until=500)
        self.assertEqual(m.run(r,t).status,'unavailable');self.assertFalse(m.results)

    def test_before_intention_request(self):
        m,r,t,_,ins=fixture();r=replace(r,submitted_at=instant(ins[0],-1000))
        self.assertEqual(m.run(r,t).status,'rejected');self.assertFalse(m.pools)

    def test_unlinked_strategy_instance(self):
        m,r,t,_,_=fixture();req=ef.cross()
        _,other_ins=f.source(req=replace(req,consumer=replace(req.consumer,instance='another')))
        r=replace(r,tickets=(c.Ticket(other_ins[0].identity,'FOK',1),))
        self.assertEqual(m.run(r,t).status,'rejected');self.assertFalse(m.pools)

    def test_no_transport_or_persistence(self):
        m,r,t,_,_=fixture();self.simulated(m,r,t)
        for name in ('send','connect','position','persist','schedule','activate_stop'):
            self.assertFalse(hasattr(m,name))


if __name__=='__main__':unittest.main()
