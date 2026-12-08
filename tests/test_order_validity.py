"""Small independent E.5 time/quantity/price oracles for all original E criteria."""
from dataclasses import replace
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from unittest.mock import patch
import unittest
from strategy_factory import order_validity_v1 as w
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.calendar_series import CalendarDataset
from strategy_factory.research.trading_calendar import TradingCalendar
import test_order_intents as a
import test_pending_orders as p
import test_market_simulation as f
from test_calendar_history import calendar_doc,segment
from test_profiled_operations import fundamental

EVIDENCE=[]
ACTIVE=[]
EQUIVALENCE=[]


def setup(kind='stop',side='buy',count=1,valid='gtc',candles=1,tf='M5',session='normal',gap=False,admit_count=None,independent=False):
    specs=[dict(id='main',segments=[segment('09:00','11:00')])]
    start=datetime(2026,1,5,9,tzinfo=timezone.utc)
    if session=='break':specs=[dict(id='main',segments=[segment('09:00','09:30'),segment('10:00','11:00')])]
    if session=='night':
        specs=[dict(id='main',segments=[segment('23:00','02:00',1)])];start=start.replace(hour=23)
    if session=='early':specs=[dict(id='main',segments=[segment('09:00','09:30')])]
    document=calendar_doc('E5_'+session,'2026-01-05','2026-01-07',specs,days=range(7))
    if session=='early':document['exceptions']={'2026-01-05':[dict(id='main',segments=[segment('09:00','09:25')])]}
    cal=TradingCalendar(document)
    span=30 if tf=='M15' else 20
    total=span+(candles*15 if tf=='M15' else 5*candles) if valid=='candles' else 20
    history=[]
    for minute in range(total):
        if gap and minute==span+1:continue
        close=9 if minute//(15 if tf=='M15' else 5)%2==0 else 11
        history.append(dict(time=(start+timedelta(minutes=minute)).isoformat(),open=close,high=close+2,low=close-.5,close=close,tick_volume=1,volume=1,spread=0))
    until=(start+timedelta(minutes=total)).isoformat()
    ds=CalendarDataset(CausalDataset(dict(ok=True,symbol='PETR4',period='M1',history=history),timezone_label='UTC',availability='synthetic_nominal_close'),cal,coverage_from=start.isoformat(),coverage_until=until)
    at=(start+timedelta(minutes=span)).isoformat()
    expr=a.f.s.temporal('cross_above',a.f.f.h.ref(tf=tf),other=a.f.f.h.c(10,'price','PETR4'),tf=tf)
    req=a.f.request(expr,ds,at)
    original=w.d.intents.Validity('gtc')
    if valid=='until':original=w.d.intents.Validity('until',until=(start+timedelta(minutes=span,seconds=2)).isoformat())
    if valid=='session':original=w.d.intents.Validity('session',session=cal.sessions[0].identity,calendar=cal.identity)
    if valid=='candles':original=w.d.intents.Validity('candles',calendar=cal.identity,candles=candles,timeframe=tf)
    expressions=None
    if valid=='candles':expressions=(('activation',a.t.Slot('signal','SignalLow' if side=='sell' else 'SignalHigh')),)
    if kind=='limit' and valid=='session':expressions=(('limit',a.m.Op('sub',(a.t.Slot('signal','SignalLow'),a.m.Literal('1.5','distance','PETR4')))),)
    src,ins=p.source(kind,side,count,validity=original,req=req,expressions=expressions)
    if independent:
        decision,declarations=src.batches[0]
        declarations=(declarations[0],replace(declarations[1],validity=w.d.intents.Validity('gtc')))
        book=a.o.Book(src.definition,src.consumer,src.metadata,opt_in=True)
        result=book.publish(decision,declarations);assert result.status=='created',result.reason
        src=replace(src,batches=((decision,declarations),));ins=result.intents
    m=w.Model(src,profile=w.v.profiles.BALANCED,opt_in=True)
    ad=w.d.Admission('admit',at,3,'test-sequence',tuple(w.c.Ticket(i.identity,'IOC',100-j) for j,i in enumerate(ins)),p.policy())
    tape=f.tape(ins[0],(f.quote(ins[0],0,**(dict(bid='12',ask='12.1') if side=='sell' else {})),),until=0)
    reference=next((s.identity for s in cal.slots(tf) if s.end==w.d.memory.timestamp(at)),'') if valid=='candles' else ''
    if admit_count is not None:ad=replace(ad,tickets=ad.tickets[:admit_count])
    ad=w.Admission(ad,tuple(w.validity(i,src,reference=reference) for i in ins[:admit_count]))
    harness=Harness(m,src,ins,tape)
    harness.step(ad,'admitted')
    return harness


class Harness:
    def __init__(self,m,src,ins,tape):self.m,self.src,self.ins,self.tape=m,src,ins,tape;self.ops=[];self.results=[];self.rows=[];self._replay=None;ACTIVE.append(self)
    def step(self,cmd,status=None,tape=None):
        if tape is not None:self.tape=tape
        prior=(self.m._owner._head,self.m._owner._seal)
        r=w.apply(self.m,cmd,self.tape)
        if status is not None:assert r.status==status,(r.status,r.reason,status)
        if r.status in ('blocked','rejected','unavailable'):
            assert self.m._owner._head is prior[0] and self.m._owner._seal==prior[1]
        else:self.ops.append((cmd,self.tape));self.results.append(r)
        self.rows.append(dict(status=r.status,reason=r.reason,cost=dict(r.cost),cumulative=self.m.cumulative_work,head_preserved=self.m._owner._head is prior[0],prior_seal=prior[1],seal=self.m._owner._seal))
        return r
    def clock(self,seconds):
        at=(w.d.memory.timestamp(self.ins[0].issued_at)+timedelta(seconds=seconds)).isoformat()
        self.tape=replace(self.tape,coverage_until=at);return at
    def cmd(self,kind,*,seconds=0,index=0,sequence=None,**kw):
        at=self.clock(seconds);s=next(s for s in self.m.states if s.intent==self.ins[index].identity)
        return w.Command('cmd-'+str(len(self.rows)),s.intent,kind,at,at,sequence if sequence is not None else 10+len(self.rows),'test-sequence',s.identity,len([r for r in self.m.revisions if r.intent==s.intent]),('fixture:E5',),**kw)
    def cancel(self,kind,seconds=0,index=0):
        at=self.clock(seconds);s=next(s for s in self.m.states if s.intent==self.ins[index].identity)
        cmd=w.v.controls.Command('cancel-'+str(len(self.rows)),(s.intent,),kind,at,at,10+len(self.rows),'test-sequence',(s.identity,),'synthetic-explicit-cancellation',('fixture:E5',))
        return self.step(cmd)
    def quote(self,seconds,**kw):
        o=p.quote(self.ins[0],int(seconds*1000),**kw)
        self.tape=f.tape(self.ins[0],self.tape.rows+(o,),until=int(seconds*1000));return o
    def evaluate(self,seconds,**kw):
        o=self.quote(seconds,**kw)
        return self.step(w.d.Evaluation('eval-'+str(len(self.rows)),o.available_at,o.observation_id))
    def request(self,**kw):return self.step(self.cmd('revise_request',**kw),'controlled')
    def confirm(self,**kw):return self.step(self.cmd('revise_confirm',proposal=self.m.proposals[-1].identity,**kw),'controlled')
    def fill(self,seconds,quantity='4',**quote):
        self.quote(seconds,**quote)
        return self.step(self.cmd('reported_fill',seconds=seconds,quantity=quantity),'controlled')
    def replay(self):
        result=w.replay(self.src,tuple(self.ops),expected=tuple(self.results),admission=self.m.admission,opt_in=True)
        assert result['verified'],result
        assert result['states']==self.m.states and result['pools']==self.m.pools
        self._replay=dict(verified=True,work=result['work'],verification_work=result['verification_work'])
        return result


class EvidenceCase(unittest.TestCase):
    def setUp(self):ACTIVE.clear()
    def tearDown(self):
        for h in ACTIVE:
            EVIDENCE.append(dict(test=self.id(),operations=h.rows,creation=dict(h.m.creation_cost),
                work=h.m.cumulative_work,verification_work=h.m.verification_work,replay=h._replay,
                final_telemetry=h.m.telemetry[-1] if h.m.telemetry else None,
                states=w.events.plain(h.m.states),revisions=w.events.plain(h.m.revisions),
                segments=len(h.m._owner._head.records),source=w.events.plain(h.m.admission)))
        ACTIVE.clear()


class ValidityAcceptance(EvidenceCase):
    def test_01_gtc(self):
        h=setup();self.assertEqual(h.step(h.cmd('expire',seconds=3600)).status,'waiting');self.assertEqual(h.m.states[0].remaining,10);h.replay()
    def test_02_session(self):
        h=setup('limit',valid='session');h.step(h.cmd('expire',seconds=6000),'controlled');self.assertEqual(h.m.states[0].expired,10);h.replay()
    def test_03_break(self):
        h=setup(valid='session',session='break');h.step(h.cmd('expire',seconds=900),'waiting');self.assertEqual(h.m.states[0].remaining,10);h.replay()
    def test_04_night(self):
        h=setup(valid='session',session='night');h.step(h.cmd('expire',seconds=9600),'controlled');self.assertEqual(h.m.states[0].expired,10);h.replay()
    def test_05_early(self):
        h=setup(valid='session',session='early');h.step(h.cmd('expire',seconds=300),'controlled');self.assertEqual(h.m.states[0].expired,10);h.replay()
    def test_06_timestamp(self):
        h=setup(valid='until');h.step(h.cmd('expire',seconds=2),'controlled');self.assertEqual(h.m.states[0].execution,'expired');h.replay()
    def test_07_boundary(self):
        h=setup(valid='until');h.step(h.cmd('expire',seconds=1),'waiting');h.step(h.cmd('expire',seconds=2),'controlled');self.assertEqual(h.m.states[0].remaining,0);h.replay()
    def candles(self,n,tf='M5'):
        h=setup(side='sell' if n==3 else 'buy',valid='candles',candles=n,tf=tf)
        end=n*(900 if tf=='M15' else 300)
        h.step(h.cmd('expire',seconds=end-1),'waiting');h.step(h.cmd('expire',seconds=end),'controlled')
        self.assertEqual(h.m.states[0].expired,10);h.replay()
    def test_08_one_candle(self):self.candles(1)
    def test_09_three_candles(self):self.candles(3)
    def test_10_five_candles(self):self.candles(5)
    def test_11_multitimeframe(self):self.candles(1,'M15')
    def test_12_gap(self):
        h=setup(valid='candles',gap=True);h.step(h.cmd('expire',seconds=300),'unavailable');self.assertEqual(h.m.states[0].remaining,10);h.replay()
    def test_13_cancel_pending(self):
        h=setup();h.cancel('propose_cancel');self.assertEqual(h.m.states[0].remaining,10);h.cancel('cancel_confirmed');self.assertEqual(h.m.states[0].cancelled,10);h.replay()
    def test_14_cancel_activated(self):
        h=setup();h.evaluate(1,bid='12.95',ask='13');h.cancel('propose_cancel',1);h.cancel('cancel_confirmed',1);self.assertEqual(h.m.states[0].executed,0);self.assertIsNotNone(h.m.orders[0].activation);h.replay()
    def test_15_cancel_limit_phase(self):
        h=setup('stop_limit');h.evaluate(1,bid='12.95',ask='13');h.cancel('propose_cancel',1);h.cancel('cancel_confirmed',1);self.assertEqual(h.m.states[0].cancelled,10);self.assertFalse(h.m.states[0].fills);h.replay()
    def test_16_partial_cancel(self):
        h=setup('limit');h.fill(1,bid='8.95',ask='9');h.cancel('propose_cancel',1);h.cancel('cancel_confirmed',1)
        s=h.m.states[0];self.assertEqual((s.executed,s.cancelled,s.average_price),(4,6,9));self.assertEqual(sum(p.consumed for p in h.m.pools),4);h.replay()
    def test_17_fill_during_cancel(self):
        h=setup('limit');h.cancel('propose_cancel');h.fill(1,bid='8.95',ask='9');h.cancel('cancel_confirmed',1);self.assertEqual((h.m.states[0].executed,h.m.states[0].cancelled),(4,6));h.replay()
    def test_18_cancel_rejected(self):
        h=setup();h.cancel('propose_cancel');h.cancel('cancel_rejected');self.assertEqual(h.m.states[0].remaining,10);h.cancel('propose_cancel');h.cancel('cancel_confirmed');h.replay()
    def test_19_duplicate(self):
        h=setup();h.cancel('propose_cancel');cmd,tape=h.ops[-1];head=h.m._owner._head;h.step(cmd,'idempotent');self.assertIs(h.m._owner._head,head);self.assertEqual(h.m.states[0].remaining,10)
    def test_20_price(self):
        h=setup('limit');old=h.m._owner.intentions[0].prices;h.request(price_role='limit',expression=w.d.memory.Literal('9.53','price','PETR4'),normalization='floor');h.confirm()
        self.assertEqual(dict(h.m._owner.intentions[0].prices)['limit'].normalized,Decimal('9.50'));self.assertEqual(dict(old)['limit'].normalized,9);self.assertEqual(len(h.m.revisions),1);h.replay()
    def test_21_price_invalid(self):
        h=setup('limit');h.step(h.cmd('revise_request',price_role='limit',expression=w.d.memory.Literal('9.53','price','PETR4')),'rejected');self.assertFalse(h.m.revisions)
    def test_22_quantity(self):
        h=setup('limit');h.request(quantity='15');h.confirm();self.assertEqual((h.m.states[0].authorized,h.m.states[0].remaining),(15,15));h.request(quantity='7');h.confirm();self.assertEqual(h.m.states[0].remaining,7);h.replay()
    def test_23_below_executed(self):
        h=setup('limit');h.fill(1,bid='8.95',ask='9');h.step(h.cmd('revise_request',seconds=1,quantity='3'),'rejected');self.assertEqual(h.m.states[0].executed,4);h.replay()
    def test_24_stale_revision(self):
        h=setup('limit');h.request(quantity='12');h.confirm();h.step(replace(h.cmd('revise_request',quantity='11'),revision=0),'rejected');self.assertEqual(h.m.states[0].authorized,12)
    def replacement(self,confirmed=True):
        h=setup('limit',count=2)
        # Both intentions exist in A; only the first is admitted initially.
        return h
    def test_25_replacement(self):
        h=single_of_two();h.cancel('propose_cancel');h.cancel('cancel_confirmed');cmd=replacement(h);h.step(cmd,'admitted');self.assertEqual(len(h.m.orders),2);self.assertIsNone(h.m.orders[-1].activation);self.assertNotEqual(h.m.orders[0].identity,h.m.orders[1].identity);h.replay()
    def test_26_replacement_rejected(self):
        h=single_of_two();h.cancel('propose_cancel');h.cancel('cancel_confirmed');cmd=replacement(h);bad=replace(cmd,request=replace(cmd.request,tickets=(replace(cmd.request.tickets[0],fill_policy='RETURN'),)));h.step(bad,'rejected');self.assertEqual(h.m.states[0].cancelled,10);self.assertEqual(len(h.m.orders),1);h.replay()
    def test_27_cancel_unconfirmed(self):
        h=single_of_two();h.cancel('propose_cancel');h.step(replacement(h),'rejected');h.cancel('unknown');h.step(replacement(h),'rejected');self.assertEqual(h.m.states[0].remaining,10)
    def test_28_expiry_fill(self):
        h=setup('limit',valid='until');h.fill(1,bid='8.95',ask='9');h.quote(2,bid='8.95',ask='9');h.step(h.cmd('reported_fill',seconds=2,quantity='2'),'blocked');h.step(h.cmd('expire',seconds=2),'controlled');self.assertEqual((h.m.states[0].executed,h.m.states[0].expired),(4,6));h.replay()
    def test_29_cancel_activation(self):
        h=setup();h.cancel('propose_cancel');h.evaluate(1,bid='12.95',ask='13');self.assertEqual(h.m.states[0].execution,'activated');h.cancel('cancel_confirmed',1);self.assertEqual(h.m.states[0].executed,0);h.replay()
    def test_30_revision_fill(self):
        h=setup('limit');h.request(quantity='5');h.fill(1,quantity='6',bid='8.95',ask='9');h.step(h.cmd('revise_confirm',seconds=1,proposal=h.m.proposals[-1].identity),'rejected');self.assertEqual(h.m.states[0].executed,6);self.assertEqual(h.m.states[0].authorized,10);h.replay()
    def test_31_ambiguous(self):
        h=setup();cmd=h.cmd('revise_request',quantity='12',sequence=3);h.step(cmd,'blocked');self.assertEqual(h.m.states[0].remaining,10)
    def test_32_identity(self):
        h=setup();h.cancel('propose_cancel');cmd,t=h.ops[-1];h.step(replace(cmd,reason='different'),'rejected');self.assertEqual(h.m.states[0].cancellation,'proposed')
    def test_33_tampered_evidence(self):
        h=setup();head=h.m._owner._head;seal=h.m._owner._seal
        h.m._owner._head=replace(head,policies=(replace(head.policies[0],origin='altered'),))
        with self.assertRaises(ValueError):h.m.verify()
        h.m._owner._head=head;self.assertEqual(h.m._owner._seal,seal);h.replay()
    def test_34_calendar(self):
        h=setup();policy=replace(h.m._owner._head.policies[0],calendar='foreign');head=h.m._owner._head
        with self.assertRaises(ValueError):h.m._owner._policy(policy,h.m._owner._budget())
        self.assertIs(h.m._owner._head,head)
    def test_35_atomic_publication(self):
        h=setup();head,seal=h.m._owner._head,h.m._owner._seal
        original=h.m._owner._commit
        def fail(*args):original(*args);raise RuntimeError('injected E.5 publication failure')
        with patch.object(h.m._owner,'_commit',side_effect=fail):h.step(h.cmd('revise_request',quantity='12'),'blocked')
        self.assertIs(h.m._owner._head,head);self.assertEqual(h.m._owner._seal,seal);self.assertFalse(h.m.proposals);h.replay()
    def test_36_independent_validity(self):
        h=setup(count=2,valid='until',independent=True);head=h.m._owner._head
        # Each policy/target has independent identity; expire one, preserve the other.
        self.assertNotEqual(head.policies[0].identity,head.policies[1].identity)
        h.step(h.cmd('expire',seconds=2,index=0),'controlled');h.step(h.cmd('expire',seconds=2,index=1),'waiting');self.assertEqual([(s.expired,s.remaining) for s in h.m.states],[(10,0),(0,10)]);h.replay()
    def test_37_regressions(self):
        from test_pending_incremental import scenario
        for args in (('limit',2,'IOC',False),('stop',1,'FOK',True)):
            _,src,_,ops,expected=scenario(*args)
            m=w.Model(src,profile=w.v.profiles.BALANCED,opt_in=True)
            actual=tuple(w.apply(m,*op) for op in ops)
            self.assertEqual(tuple(replace(x,cost=()) for x in actual),tuple(replace(x,cost=()) for x in expected))
            self.assertTrue(w.replay(src,ops,expected=actual,admission=m.admission,opt_in=True)['verified'])
            EQUIVALENCE.append(dict(name='two_limit_IOC' if args[0]=='limit' else 'market_buy_stop',exact_results=True,states=w.events.plain(m.states),pools=w.events.plain(m.pools),replay=True,work=m.cumulative_work,costs=[dict(x.cost) for x in actual]))
        _,cmd,tape,src,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
        old=w.e.MarketModel(src,opt_in=True).run(cmd,tape)
        m=w.Model(src,profile=w.v.profiles.BALANCED,opt_in=True,market=True);actual=m.run(cmd,tape)
        self.assertEqual(replace(actual,cost=()),replace(old,cost=()))
        self.assertTrue(w.replay(src,((cmd,tape),),expected=(actual,),admission=m.admission,opt_in=True)['verified'])
        EQUIVALENCE.append(dict(name='two_market_IOC',exact_results=True,replay=True,work=m.cumulative_work,cost=dict(actual.cost)))
        for simple in (True,False):
            old,src,ops,expected,_=fundamental(simple=simple)
            m=w.Model(src,profile=w.v.profiles.BALANCED,opt_in=True)
            actual=tuple(w.apply(m,*op) for op in ops)
            self.assertEqual(tuple(replace(x,cost=()) for x in actual),tuple(replace(x,cost=()) for x in expected))
            self.assertTrue(w.replay(src,ops,expected=actual,admission=m.admission,opt_in=True)['verified'])
            EQUIVALENCE.append(dict(name='E1_joint_cancel' if simple else 'E2_rejection_retry_confirm',exact_results=True,replay=True,work=m.cumulative_work,costs=[dict(x.cost) for x in actual]))
    def test_38_replay(self):
        h=setup('limit');h.request(quantity='12');h.confirm();h.replay()
        bad=tuple(h.results[:-1]+[replace(h.results[-1],reason='altered')]);self.assertFalse(w.replay(h.src,tuple(h.ops),expected=bad,admission=h.m.admission,opt_in=True)['verified'])
    def test_39_prefix(self):
        h=setup('limit');h.request(quantity='12');segments=h.m.verify();h.confirm();self.assertEqual(h.m.verify()[:len(segments)],segments);self.assertEqual(h.m.verify(segments[0]),h.m._owner._head.records[0]);h.replay()
    def test_40_capacity(self):
        h=setup();head,seal=h.m._owner._head,h.m._owner._seal;original=h.m._owner._budget
        def reduced():budget=original();budget.max_bytes=budget.bytes;return budget
        with patch.object(h.m._owner,'_budget',side_effect=reduced):h.step(h.cmd('revise_request',quantity='12'),'blocked')
        self.assertIs(h.m._owner._head,head);self.assertEqual(h.m._owner._seal,seal);h.replay()


class ValidityIntegration(EvidenceCase):
    def test_new_confirmed_high(self):
        h=integrated('maximum')
        original=dict(h.m._owner.intentions[0].prices)['activation'].normalized
        self.assertEqual(original,13)
        h.quote(600,bid='10',ask='10.1')
        h.request(seconds=600,price_role='activation',expression=a.t.Slot('signal','SignalHigh'))
        h.confirm(seconds=600)
        self.assertEqual(dict(h.m._owner.intentions[0].prices)['activation'].normalized,17)
        self.assertTrue(h.m.revisions[0].evidence);h.replay()

    def test_indicator_distance(self):
        import selection_fixtures as fixtures
        import test_operational_memory as mf
        req=a.f.cross();observed=mf.observation(req,fixtures.c.series('value'),nodes=fixtures.indicator('EMA',2))
        src,ins=p.source('limit',req=req,observations=(a.m.Observation('HistoricalMean',observed),))
        h=from_source(src,ins)
        expr=a.m.Op('sub',(a.t.Slot('signal','HistoricalMean'),a.m.Literal('.5','distance','PETR4')))
        h.request(price_role='limit',expression=expr,normalization='floor');h.confirm()
        self.assertEqual(dict(h.m._owner.intentions[0].prices)['limit'].normalized,Decimal('9.90'))
        self.assertGreater(len(h.m.revisions[0].evidence),1);h.replay()

    def test_signal_invalidation_event(self):
        h=integrated('invalidate')
        receipt=h.m._owner._a._head.causal.receipts[-1]
        self.assertEqual(receipt.rule,'invalidate')
        h.step(h.cmd('invalidate',seconds=600,trigger=receipt.identity),'controlled')
        self.assertEqual((h.m.states[0].cancellation,h.m.states[0].remaining),('proposed',10))
        h.cancel('cancel_confirmed',600);self.assertEqual(h.m.states[0].cancelled,10)
        h.quote(601,bid='10',ask='10.1')
        cmd=replacement(h);cmd=replace(cmd,trigger=receipt.identity,request=replace(cmd.request,at=h.clock(601)))
        h.step(cmd,'admitted');self.assertEqual(h.m.states[1].executed,0);h.replay()

    def test_partial_revision_preserves_fill(self):
        h=setup('limit');h.fill(1,bid='8.95',ask='9');fills=h.m.states[0].fills
        h.request(seconds=1,quantity='15');h.confirm(seconds=1)
        self.assertEqual((h.m.states[0].executed,h.m.states[0].remaining),(4,11));self.assertEqual(h.m.states[0].fills,fills)
        h.fill(2,quantity='2',bid='8.95',ask='9');self.assertEqual((h.m.states[0].executed,h.m.states[0].remaining),(6,9));h.replay()

    def test_activation_revision_conflict(self):
        h=setup('stop_limit');h.request(price_role='activation',expression=a.m.Literal('14','price','PETR4'))
        h.evaluate(1,bid='12.95',ask='13');activation=h.m.orders[0].activation
        h.step(h.cmd('revise_confirm',seconds=1,proposal=h.m.proposals[-1].identity),'rejected')
        self.assertEqual(h.m.orders[0].activation,activation)
        h.request(seconds=1,price_role='limit',expression=a.m.Literal('11.5','price','PETR4'));h.confirm(seconds=1)
        self.assertEqual(dict(h.m._owner.intentions[0].prices)['limit'].normalized,Decimal('11.5'));self.assertEqual(h.m.orders[0].activation,activation);h.replay()
        h=setup(valid='until');h.evaluate(2,bid='12.95',ask='13');self.assertIsNone(h.m.orders[0].activation)
        h.step(h.cmd('expire',seconds=2),'controlled');self.assertEqual(h.m.states[0].expired,10);h.replay()

    def test_terminal_cancellation_and_late_fill(self):
        for terminal in ('filled','cancelled','expired'):
            h=setup('limit',valid='until' if terminal=='expired' else 'gtc')
            if terminal=='filled':h.fill(1,quantity='10',bid='8.95',ask='9');seconds=1
            elif terminal=='cancelled':h.cancel('propose_cancel');h.cancel('cancel_confirmed');seconds=0
            else:h.step(h.cmd('expire',seconds=2),'controlled');seconds=2
            old=h.m.states[0];h.cancel('propose_cancel',seconds)
            self.assertEqual(h.m.states[0],old);h.step(h.cmd('reported_fill',seconds=seconds,quantity='1'),'rejected');self.assertEqual(h.m.states[0],old);h.replay()

    def test_replacement_preserves_old_fill_and_rejects_late(self):
        h=single_of_two();h.cancel('propose_cancel');h.fill(1,bid='8.95',ask='9');h.cancel('cancel_confirmed',1)
        cmd=replacement(h);cmd=replace(cmd,request=replace(cmd.request,at=h.clock(1)))
        # New Limit at 9 would be marketable at this quote: own admission must reject.
        h.step(cmd,'rejected');self.assertEqual(h.m.states[0].executed,4)
        h.quote(2,bid='10',ask='10.1');cmd=replace(cmd,key='replace-after-new-quote',request=replace(cmd.request,key='new2',at=h.clock(2)))
        h.step(cmd,'admitted');old=h.m.states[0];new=h.m.states[1]
        self.assertEqual((old.executed,old.cancelled,new.executed,new.remaining),(4,6,0,10))
        h.step(h.cmd('reported_fill',seconds=2,index=0,quantity='1',sequence=51),'rejected');self.assertEqual(h.m.states[1],new);h.replay()

    def test_calendar_unavailable_revision_tamper_and_profile(self):
        h=setup('limit');policy=h.m._owner._head.policies[0]
        with self.assertRaises(ValueError):h.m._owner._policy(replace(policy,available_at=h.clock(1)),h.m._owner._budget())
        h.request(quantity='12');h.confirm();head=h.m._owner._head
        h.m._owner._head=replace(head,revisions=(replace(head.revisions[0],number=2),))
        with self.assertRaises(ValueError):h.m.verify()
        h.m._owner._head=head
        with self.assertRaises(ValueError):w.Model(h.src,profile=w.v.profiles.REFERENCE,opt_in=True)
        self.assertEqual(h.m.profile.limits,(1024,4000000,200000,4194304,64000000));h.replay()


def from_source(src,ins):
    m=w.Model(src,profile=w.v.profiles.BALANCED,opt_in=True)
    ad=w.d.Admission('admit',ins[0].issued_at,3,'test-sequence',(w.c.Ticket(ins[0].identity,'IOC',100),),p.policy())
    tape=f.tape(ins[0],(f.quote(ins[0],0),),until=0)
    h=Harness(m,src,ins,tape);h.step(w.Admission(ad,(w.validity(ins[0],src),)),'admitted');return h


def integrated(mode):
    import test_operational_transitions as t
    req=a.f.cross(values=(9,11,9,15));definition=t.lifecycle(req)
    book=a.o.Book(definition,req.consumer,(a.metadata(),),opt_in=True)
    early=t.at(req,'2026-01-05T09:10:00Z');first=t.decision(early)
    spec=a.spec(order_type='stop',prices=(('activation',a.t.Slot('signal','SignalHigh')),))
    r=book.publish(first,(spec,));assert r.status=='created',r.reason
    if mode=='maximum':second=t.decision(req)
    else:
        tick=t.tick(req,req.decision);second=t.decision(tick,name='tick',kind='condition')
    other=a.spec(key='other')
    r=book.publish(second,(other,));assert r.status=='created',r.reason
    src=w.b.IntentSource(definition,req.consumer,(a.metadata(),),((first,(spec,)),(second,(other,))))
    return from_source(src,book.intents)


def single_of_two():
    return setup('limit',count=2,admit_count=1)


def replacement(h):
    ad=h.ops[0][0].request
    req=replace(ad,key='new-admission',sequence=50,tickets=(replace(ad.tickets[0],intent=h.ins[1].identity,priority=None),))
    return w.Replacement('replacement',h.ins[0].identity,h.m.states[0].identity,req,('fixture:E5-condition-change',))

if __name__=='__main__':unittest.main(failfast=True)
