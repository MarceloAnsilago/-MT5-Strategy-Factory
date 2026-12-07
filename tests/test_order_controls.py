"""Partial E.2 cancellation and the mandatory capacity stop gate."""
from dataclasses import replace
from unittest.mock import patch
import unittest
from test_pending_incremental import setup, p, n
from strategy_factory import order_controls_v1 as v


def fixture(count=1, kind='stop_limit', activated=True):
    _,ad,tape,source,ins=setup(kind,count,'IOC')
    model=v.Model(source,opt_in=True)
    result=model.admit(ad,tape)
    assert result.status=='admitted',result.reason
    ops,results=[(ad,tape)],[result]
    if activated:
        result,cmd,tape=p.evaluate(model,ins[0],tape.rows,1000,
            bid='12.95',ask='13',ask_quantity='20',ask_liquidity='activation')
        assert result.status=='activated',result.reason
        ops.append((cmd,tape));results.append(result)
    return model,tape,source,ins,ops,results


def command(model,tape,kind,key,sequence):
    return v.Command(key,tuple(s.intent for s in model.states),kind,
        tape.rows[-1].available_at,tape.rows[-1].available_at,sequence,tape.rows[-1].sequence_domain,
        tuple(s.identity for s in model.states),'explicit synthetic cancellation',('fixture:E2',))


def blocked_scenario():
    model,tape,source,ins,ops,results=fixture(2)
    failure=None
    for index,kind in enumerate(('propose_cancel','cancel_started','cancel_rejected',
            'propose_cancel','cancel_started','cancel_confirmed'),1):
        cmd=command(model,tape,kind,'control-'+str(index),tape.rows[-1].sequence+index)
        head,seal=model._head,model._seal
        count=model._record_count(head)
        result=model.control(cmd,tape)
        ops.append((cmd,tape));results.append(result)
        if result.status=='blocked':
            assert model._head is head and model._seal==seal
            failure=dict(command=cmd,global_records=count,
                candidate_record_reserve=model._limits[0]-count,
                unchanged_head=True,unchanged_seal=True)
            break
        assert result.status=='controlled',result.reason
    assert failure is not None,'capacity gate unexpectedly changed'
    return model,source,tuple(ops),tuple(results),failure


class OrderControlTests(unittest.TestCase):
    def test_simple_two_activated_limit_phase_cancellation(self):
        model,tape,src,ins,ops,results=fixture(2)
        for index,kind in enumerate(('propose_cancel','cancel_started','cancel_confirmed'),3):
            cmd=command(model,tape,kind,'simple-'+kind,index)
            result=model.control(cmd,tape)
            self.assertEqual(result.status,'controlled',result.reason)
            ops.append((cmd,tape));results.append(result)
            if kind!='cancel_confirmed':
                self.assertTrue(all(s.execution=='activated' and s.remaining==10 for s in model.states))
        self.assertEqual([(s.executed,s.cancelled,s.remaining) for s in model.states],[(0,10,0)]*2)
        self.assertTrue(all(not s.fills and s.execution=='cancelled' for s in model.states))
        self.assertEqual(model.pools,())
        self.assertTrue(v.replay(src,tuple(ops),expected=tuple(results),opt_in=True)['verified'])

    def test_rejected_cancel_retry_capacity_atomic(self):
        model,src,ops,results,failure=blocked_scenario()
        self.assertEqual(results[-1].status,'blocked')
        self.assertEqual(results[-1].reason,'incremental bridge records')
        self.assertTrue(failure['unchanged_head'] and failure['unchanged_seal'])
        self.assertEqual([(s.execution,s.cancellation,s.remaining,s.executed) for s in model.states],
            [('activated','processing',10,0)]*2)
        self.assertEqual(model.pools,())
        self.assertTrue(all(not s.fills for s in model.states))
        self.assertLess(sum(dict(r.cost)['work'] for r in results)+dict(model.creation_cost)['work'],2000000)

    def test_replay_of_admitted_prefix(self):
        model,src,ops,results,failure=blocked_scenario()
        replay=v.replay(src,ops[:-1],expected=results[:-1],opt_in=True)
        self.assertTrue(replay['verified'])
        self.assertEqual(replay['states'],model.states)
        self.assertEqual(replay['pools'],model.pools)

    def test_block_reconstruction_deterministic(self):
        left,src,ops,results,failure=blocked_scenario()
        right,_,ops2,results2,failure2=blocked_scenario()
        self.assertEqual(ops,ops2)
        self.assertEqual(results,results2)
        self.assertEqual(failure,failure2)
        self.assertEqual(left._seal,right._seal)

    def test_duplicate_and_divergent_identity(self):
        model,tape,*_=fixture()
        cmd=command(model,tape,'propose_cancel','once',3)
        self.assertEqual(model.control(cmd,tape).status,'controlled')
        head=model._head
        self.assertEqual(model.control(cmd,tape).status,'idempotent')
        self.assertIs(model._head,head)
        self.assertEqual(model.control(replace(cmd,reason='divergent'),tape).status,'rejected')
        self.assertEqual(model.control(replace(cmd,evidence=('altered',)),tape).status,'rejected')
        self.assertIs(model._head,head)

    def test_stale_state_guard(self):
        model,tape,*_=fixture()
        cmd=command(model,tape,'propose_cancel','stale',3)
        head=model._head
        self.assertEqual(model.control(replace(cmd,expected_states=('bad',)),tape).status,'rejected')
        self.assertIs(model._head,head)

    def test_simultaneous_without_order(self):
        model,tape,*_=fixture()
        cmd=command(model,tape,'propose_cancel','tie',2)
        head=model._head
        self.assertEqual(model.control(cmd,tape).status,'blocked')
        self.assertIs(model._head,head)

    def test_confirmation_needs_request(self):
        model,tape,*_=fixture()
        self.assertEqual(model.control(command(model,tape,'cancel_confirmed','no-request',3),tape).status,'rejected')

    def test_prefix_segments_resolve_after_control(self):
        model,tape,*_=fixture()
        prefix=model.segments(model._budget())
        self.assertEqual(model.control(command(model,tape,'propose_cancel','request',3),tape).status,'controlled')
        self.assertEqual(model.segments(model._budget())[:len(prefix)],prefix)
        for segment in prefix:
            self.assertEqual(model.resolve(segment,model._budget()),model._head.records[segment.ordinal])

    def test_unknown_preserves_order_and_stops_monitor(self):
        model,tape,*_=fixture()
        self.assertEqual(model.control(command(model,tape,'propose_cancel','request',3),tape).status,'controlled')
        result=model.control(command(model,tape,'unknown','uncertain',4),tape)
        self.assertEqual(result.status,'controlled',result.reason)
        self.assertEqual(model.states[0].execution,'activated')
        self.assertEqual(model.states[0].cancellation,'unknown')
        self.assertEqual(model.states[0].reconciliation,'required')
        self.assertTrue(model.orders[0].attempted)

    def test_atomic_candidate_segment_failure(self):
        model,tape,*_=fixture()
        head,seal=model._head,model._seal
        original=model._segments
        def fail(candidate,budget):
            if candidate is not head:raise ValueError('candidate segment corruption')
            return original(candidate,budget)
        with patch.object(model,'_segments',side_effect=fail):
            result=model.control(command(model,tape,'propose_cancel','request',3),tape)
        self.assertEqual(result.status,'rejected')
        self.assertIs(model._head,head)
        self.assertEqual(model._seal,seal)

    def test_bounded_evidence_and_foreign_target(self):
        model,tape,*_=fixture()
        cmd=command(model,tape,'propose_cancel','bad',3)
        for bad in (replace(cmd,evidence=('proof',)*17),replace(cmd,targets=('foreign',)),
                    replace(cmd,sequence_domain='foreign')):
            self.assertIn(model.control(bad,tape).status,('rejected','blocked'))

    def test_cancel_before_activation_and_terminal_duplicate(self):
        model,tape,*_=fixture(activated=False)
        for seq,kind in enumerate(('propose_cancel','cancel_started','cancel_confirmed'),4):
            cmd=command(model,tape,kind,'pre-'+kind,seq)
            result=model.control(cmd,tape)
            self.assertEqual(result.status,'controlled',result.reason)
        head=model._head
        self.assertEqual(model.control(cmd,tape).status,'idempotent')
        self.assertIs(model._head,head)
        self.assertEqual(model.control(command(model,tape,'propose_cancel','again',7),tape).status,'rejected')
        self.assertIs(model._head,head)
        self.assertEqual(model.states[0].cancelled,10)

    def test_fill_between_request_and_confirmation_preserved(self):
        model,tape,source,ins,*_=fixture()
        result=model.control(command(model,tape,'propose_cancel','request',3),tape)
        self.assertEqual(result.status,'controlled')
        result,_,tape=p.evaluate(model,ins[0],tape.rows,2000,bid='10.95',ask='11',ask_quantity='20',ask_liquidity='fill-between')
        self.assertEqual(result.status,'evaluated',result.reason)
        self.assertEqual(model.states[0].executed,10)
        self.assertEqual(model.states[0].average_price,11)
        head=model._head
        result=model.control(command(model,tape,'cancel_confirmed','late-confirmation',3),tape)
        self.assertEqual(result.status,'rejected')
        self.assertIs(model._head,head)
        self.assertEqual(len(model.states[0].fills),1)
        self.assertEqual(sum(pool.consumed for pool in model.pools),10)


if __name__=='__main__':unittest.main()
