"""D.1 manual quantity/price oracles, historical equivalence and failure isolation."""
import unittest
from dataclasses import replace
from unittest.mock import patch
import test_pending_orders as p
import test_market_simulation as f
from measure_pending_orders import mixed_source
from strategy_factory import pending_orders_incremental_v1 as n


def setup(kind='stop', count=1, fill='FOK', mixed=False, **limits):
    _, command, tape, source, ins = p.fixture(kind,count=count,fill=fill,
        src=mixed_source() if mixed else None)
    command = replace(command,tickets=tuple(replace(t,priority=100-index) for index,t in enumerate(command.tickets)))
    return n.Model(source,opt_in=True,**limits),command,tape,source,ins


def state_values(states):
    return tuple((s.intent,s.local_order,s.requested,s.authorized,s.executed,s.cancelled,
        s.expired,s.remaining,s.average_price,s.execution,s.submission,s.cancellation,
        s.last_sequence,s.last_occurrence,s.last_availability,s.last_delivery,
        s.accepted,s.reconciliation,s.reason,s.version,
        tuple(value is not None for value in (s.request,s.attempt,s.cancel_request,s.cancel_attempt,s.venue_order,s.venue_source)),
        tuple((x.quantity,x.price,x.unit,x.occurred_at) for x in s.fills)) for s in states)


def event_values(result):
    return tuple((e.intent,e.local_order,e.strategy,e.instance,e.instrument,e.metadata,
                  e.kind,e.sequence,e.occurred_at,e.available_at,e.quantity,e.price,e.unit,e.reason)
                 for e in result.events)


def scenario(kind='stop', count=1, fill='FOK', mixed=False):
    m,ad,t,src,ins=setup(kind,count,fill,mixed)
    x=m.admit(ad,t)
    assert x.status=='admitted',x.reason
    ops,results=[(ad,t)],[x]
    if kind in ('stop','stop_limit') or mixed:
        x,cmd,t=p.evaluate(m,ins[0],t.rows,1000,bid='12.95',ask='13',ask_quantity='10',ask_liquidity='shared')
        assert x.status==('evaluated' if mixed else 'activated'),x.reason
        ops.append((cmd,t));results.append(x)
        ms=2000
    else:
        ms=1000
    ask='9' if kind=='limit' else '11' if kind=='stop_limit' else '13'
    x,cmd,t=p.evaluate(m,ins[0],t.rows,ms,bid=str(p.Decimal(ask)-p.Decimal('.05')),ask=ask,
        ask_quantity='15' if count==2 else '4' if fill=='IOC' else '10',
        ask_liquidity='shared' if mixed else 'execution')
    assert x.status=='evaluated',x.reason
    ops.append((cmd,t));results.append(x)
    return m,src,ins,tuple(ops),tuple(results)


class IncrementalAcceptance(unittest.TestCase):
    def test_two_limit_ioc_manual(self):
        m,_,ins,_,rs=scenario('limit',2,'IOC')
        self.assertEqual([(s.executed,s.cancelled) for s in m.states],[(10,0),(5,5)])
        self.assertEqual(sum(x.quantity for x in rs[-1].consumptions),15)
        self.assertEqual(sum(x.consumed for x in m.pools),15)
        self.assertEqual([s.average_price for s in m.states],[9,9])

    def test_market_ioc_manual_and_replay(self):
        _,r,t,src,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
        m=n.MarketModel(src,opt_in=True);x=m.run(r,t)
        self.assertEqual(x.status,'simulated',x.reason)
        self.assertEqual([(s.executed,s.cancelled) for s in x.states],[(10,0),(5,5)])
        self.assertEqual(sum(c.quantity for c in x.consumptions),15)
        self.assertEqual(x.states[0].average_price,p.Decimal('10.10'))
        self.assertTrue(n.replay(src,((r,t),),expected=(x,),market=True,opt_in=True)['verified'])

    def test_market_single_exact_event_identity(self):
        old,r,t,src,_=f.fixture()
        a=old.run(r,t);z=n.MarketModel(src,opt_in=True).run(r,t)
        self.assertEqual(a.status,z.status)
        self.assertEqual(a.events,z.events)
        self.assertEqual(a.states,z.states)
        self.assertEqual(a.prices,z.prices)
        self.assertEqual(a.consumptions,z.consumptions)

    def test_mixed_causality_and_shared_exhaustion(self):
        m,_,ins,_,rs=scenario(mixed=True)
        first=rs[1]
        self.assertEqual(len(first.activations),1)
        self.assertEqual([(s.executed,s.execution) for s in first.states],[(10,'filled'),(0,'activated')])
        self.assertEqual(sum(p.consumed for p in m.pools),10)
        self.assertEqual(m.states[1].executed,0)
        self.assertEqual(m.states[1].execution,'rejected')
        self.assertGreater(rs[-1].observation.available_at,first.activations[0].available_at)

    def test_mixed_later_available_pool(self):
        m,ad,t,_,ins=setup(mixed=True)
        self.assertEqual(m.admit(ad,t).status,'admitted')
        x,_,t=p.evaluate(m,ins[0],t.rows,1000,bid='12.95',ask='13',ask_quantity='10',ask_liquidity='first')
        self.assertEqual(x.states[1].executed,0)
        x,_,_=p.evaluate(m,ins[0],t.rows,2000,bid='12.95',ask='13',ask_quantity='10',ask_liquidity='second')
        self.assertEqual(x.status,'evaluated',x.reason)
        self.assertEqual([s.executed for s in m.states],[10,10])

    def test_activated_phase_latency(self):
        m,ad,t,_,ins=setup()
        ad=replace(ad,policy=replace(ad.policy,execution=replace(ad.policy.execution,latency_ms=500)))
        self.assertEqual(m.admit(ad,t).status,'admitted')
        x,_,t=p.evaluate(m,ins[0],t.rows,1000,bid='12.95',ask='13')
        self.assertEqual(x.status,'activated');self.assertEqual(x.states[0].executed,0)
        x,_,t=p.evaluate(m,ins[0],t.rows,1200,bid='12.95',ask='13')
        self.assertEqual(x.status,'waiting');self.assertEqual(x.states[0].executed,0)
        x,_,_=p.evaluate(m,ins[0],t.rows,2000,bid='12.95',ask='13')
        self.assertEqual(x.status,'evaluated');self.assertEqual(x.states[0].executed,10)

    def test_extension_cannot_change_old_event(self):
        m,_,_,_,_=scenario();prior=m._head.lifecycle_books[0][1];fx=prior._fixtures[0]
        changed=replace(fx.rows[0],event_id='different-event')
        extra=replace(fx.rows[-1],event_id='new-event')
        new=n.b.fixture(fx.name,fx.provenance,(changed,)+fx.rows[1:]+(extra,))
        extension=n.Extension(m.reference,prior.audit_root,n.events.digest(n.events.plain(fx.rows)),new)
        with self.assertRaises(ValueError):m._extend(prior,extension,m._budget())

    def test_replay_tampered_result(self):
        _,src,_,ops,rs=scenario()
        expected=rs[:-1]+(replace(rs[-1],identity='tampered'),)
        self.assertFalse(n.replay(src,ops,expected=expected,opt_in=True)['verified'])

    def test_reconstructed_source_without_python_identity(self):
        m,_,_,ops,results=scenario()
        _,_,_,other,_=setup()
        self.assertNotIn(' object at 0x',str(n.source_plain(other)))
        self.assertEqual(m.reference,n.Model(other,opt_in=True).reference)
        self.assertTrue(n.replay(other,ops,expected=results,opt_in=True)['verified'])

    def test_event_identity_with_divergent_content(self):
        m,_,_,_,_=scenario();book=m._head.lifecycle_books[0][1];head=book._head
        event=replace(book.audits[-1].event,quantity=p.Decimal('9'))
        x=book.apply(event,at=event.available_at)
        self.assertEqual(x.status,'rejected');self.assertIs(book._head,head)

    def test_individual_equivalence(self):
        for kind,fill in [('stop','FOK'),('stop_limit','FOK'),('limit','IOC')]:
            with self.subTest(kind=kind):
                m,src,_,ops,results=scenario(kind,fill=fill)
                old=p.d.Model(src,opt_in=True)
                for (cmd,tape),actual in zip(ops,results):
                    expected=old.admit(cmd,tape) if type(cmd) is p.d.Admission else old.evaluate(cmd,tape)
                    self.assertEqual(expected.status,actual.status)
                    self.assertEqual(state_values(expected.states),state_values(actual.states))
                    self.assertEqual(event_values(expected),event_values(actual))
                    self.assertEqual(expected.prices,actual.prices)
                    self.assertEqual([(x.quantity,x.pool) for x in expected.consumptions],
                                     [(x.quantity,x.pool) for x in actual.consumptions])
                    self.assertEqual([(x.stop,x.limit,x.occurred_at,x.available_at) for x in expected.activations],
                                     [(x.stop,x.limit,x.occurred_at,x.available_at) for x in actual.activations])

    def test_replay_all_pending(self):
        for kind,count,fill,mixed in [('stop',1,'FOK',False),('stop_limit',1,'FOK',False),
                ('limit',1,'IOC',False),('limit',2,'IOC',False),('stop',1,'FOK',True)]:
            with self.subTest(kind=kind,count=count,mixed=mixed):
                m,src,_,ops,results=scenario(kind,count,fill,mixed)
                replay=n.replay(src,ops,expected=results,opt_in=True)
                self.assertTrue(replay['verified'])
                self.assertEqual(replay['states'],m.states)
                self.assertEqual(replay['pools'],m.pools)
                self.assertEqual(replay['work'],dict(m.creation_cost)['work']+sum(dict(x.cost)['work'] for x in results))

    def test_idempotence_no_extra_liquidity(self):
        m,_,_,ops,rs=scenario('limit',2,'IOC');head=m._head
        x=m.evaluate(*ops[-1])
        self.assertEqual(x.status,'idempotent')
        self.assertIs(m._head,head)
        self.assertEqual(sum(p.consumed for p in m.pools),15)

    def test_divergent_command_identity(self):
        m,_,_,ops,_=scenario();head=m._head
        cmd,tape=ops[-1]
        x=m.evaluate(replace(cmd,observation_id='other'),tape)
        self.assertEqual(x.status,'rejected');self.assertIs(m._head,head)

    def test_future_prefix(self):
        m,_,ins,ops,rs=scenario();cmd,tape=ops[-1];head=m._head
        future=p.quote(ins[0],3000)
        tape=replace(tape,rows=tape.rows+(future,),coverage_until=f.instant(ins[0],3000))
        x=m.evaluate(cmd,tape)
        self.assertEqual(x.status,'idempotent');self.assertIs(m._head,head)

    def test_changed_prefix(self):
        m,_,ins,ops,_=scenario();cmd,tape=ops[-1];head=m._head
        changed=p.quote(ins[0],0,ask='10.20')
        x=m.evaluate(cmd,replace(tape,rows=(changed,)+tape.rows[1:]))
        self.assertEqual(x.status,'rejected');self.assertIs(m._head,head)

    def test_second_order_failure_atomic(self):
        for failure in ('integrity','capacity'):
            m,ad,t,_,ins=setup('limit',2,'IOC');self.assertEqual(m.admit(ad,t).status,'admitted')
            head,seal=m._head,m._seal
            original=n.Bridge.apply
            def fail(book,event,**kw):
                if event.intent==ins[1].identity:
                    if failure=='capacity':
                        return n.b.Result('blocked','injected second order capacity')
                    return original(book,replace(event,evidence='altered'),**kw)
                return original(book,event,**kw)
            with patch.object(n.Bridge,'apply',fail):
                x,_,_=p.evaluate(m,ins[0],t.rows,1000,ask='9',bid='8.95',ask_quantity='15')
            self.assertIn(x.status,('blocked','rejected'))
            self.assertIs(m._head,head);self.assertEqual(m._seal,seal)
            self.assertFalse(m.pools);self.assertTrue(all(s.executed==0 for s in m.states))

    def test_actual_capacity_failure_atomic(self):
        m,ad,t,_,ins=setup('limit',2,'IOC');self.assertEqual(m.admit(ad,t).status,'admitted')
        head=m._head;m._limits=(256,2000000,30000,1048576)
        x,_,_=p.evaluate(m,ins[0],t.rows,1000,ask='9',bid='8.95',ask_quantity='15')
        self.assertEqual(x.status,'blocked');self.assertIs(m._head,head)

    def test_second_order_activation_failure_atomic(self):
        m,ad,t,_,ins=setup(mixed=True);self.assertEqual(m.admit(ad,t).status,'admitted')
        head,seal=m._head,m._seal
        original=n.Bridge.apply
        def fail(book,event,**kw):
            if event.intent==ins[1].identity:
                return n.b.Result('blocked','injected activation capacity')
            return original(book,event,**kw)
        with patch.object(n.Bridge,'apply',fail):
            x,_,_=p.evaluate(m,ins[0],t.rows,1000,ask='13',bid='12.95',ask_quantity='10')
        self.assertEqual(x.status,'blocked');self.assertIs(m._head,head);self.assertEqual(m._seal,seal)
        self.assertFalse(m.pools);self.assertFalse(m.orders[1].activation)
        self.assertTrue(all(s.executed==0 for s in m.states))

    def test_extension_rejections(self):
        m,_,_,_,_=scenario();prior=m._head.lifecycle_books[0][1]
        old=prior._fixtures[0]
        extension=n.Extension(m.reference,prior.audit_root,n.events.digest(n.events.plain(old.rows)),old)
        for value in [replace(extension,previous='wrong'),replace(extension,prefix='wrong'),
                replace(extension,reference=replace(m.reference,experiment='foreign')),
                replace(extension,reference=replace(m.reference,source='missing')),
                replace(extension,reference=replace(m.reference,revision='wrong')),
                replace(extension,fixture=None)]:
            with self.assertRaises(ValueError):m._extend(prior,value,m._budget())

    def test_source_tampering(self):
        m,ad,t,_,_=setup();head=m._head
        m._source=replace(m._source,batches=())
        x=m.admit(ad,t)
        self.assertEqual(x.status,'rejected');self.assertIs(m._head,head)

    def test_retained_manifest_tampering(self):
        for target in ('reference','extensions','fixture'):
            m,_,_,ops,_=scenario();head=m._head;book=head.lifecycle_books[0][1]
            if target=='reference':book.reference=replace(book.reference,source='missing')
            elif target=='extensions':book.extensions=book.extensions[:-1]
            else:book._fixtures=(replace(book._fixtures[0],rows=book._fixtures[0].rows[:-1]),)
            x=m.evaluate(*ops[-1]);self.assertEqual(x.status,'rejected');self.assertIs(m._head,head)

    def test_unavailable_evidence(self):
        m,ad,t,_,ins=setup();self.assertEqual(m.admit(ad,t).status,'admitted');head=m._head
        command=p.d.Evaluation('missing',f.instant(ins[0],1000),'absent')
        x=m.evaluate(command,replace(t,coverage_until=command.as_of))
        self.assertEqual(x.status,'unavailable');self.assertIs(m._head,head)

    def test_opt_in_and_quotas(self):
        _,_,_,src,_=setup()
        with self.assertRaises(ValueError):n.Model(src)
        with self.assertRaises(ValueError):n.Model(src,opt_in=True,max_entries=100001)


if __name__=='__main__':unittest.main()
