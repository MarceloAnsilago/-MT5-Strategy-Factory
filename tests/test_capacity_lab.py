"""E.3 isolated resource profiles and volatile checkpoint experiments."""
from dataclasses import replace
import unittest
import capacity_lab as lab
from test_order_controls import fixture,command
from test_pending_incremental import scenario


def experiment(profile=lab.BALANCED,checkpoint_after=None):
    _,tape,source,ins,ops,_=fixture(2)
    model=lab.laboratory(source,profile,opt_in=True)
    operations=[];results=[];cp=None;overhead=[]
    for cmd,t in ops:
        result=lab.apply(model,cmd,t);operations.append((cmd,t));results.append(result)
    for index,kind in enumerate(('propose_cancel','cancel_started','cancel_rejected','propose_cancel','cancel_started','cancel_confirmed'),1):
        cmd=command(model,tape,kind,'control-'+str(index),tape.rows[-1].sequence+index)
        head,seal=model._head,model._seal
        result=lab.apply(model,cmd,tape)
        operations.append((cmd,tape));results.append(result)
        if result.status=='blocked':
            assert model._head is head and model._seal==seal
            break
        assert result.status=='controlled',result.reason
        if checkpoint_after==index:
            cp,cost=lab.checkpoint(model);overhead.append(cost)
            model,cost=lab.resume(model,cp,trusted_anchor=cp.anchor);overhead.append(cost)
    return model,source,tuple(operations),tuple(results),cp,overhead


class CapacityLabTests(unittest.TestCase):
    def test_physical_counters_available(self):
        values=lab.physical()
        self.assertTrue(values['available'])
        self.assertGreater(values['total_ram'],values['available_ram'])
        self.assertGreater(values['working_set'],0)

    def test_current_profile_preserves_historical_gate(self):
        model,_,_,results,_,_=experiment(lab.CURRENT)
        self.assertEqual(results[-1].status,'blocked')
        self.assertEqual(results[-1].reason,'incremental bridge records')
        self.assertTrue(all(s.cancellation=='processing' and s.executed==0 and s.remaining==10 for s in model.states))

    def test_record_only_change_exposes_next_bottleneck(self):
        _,_,_,results,_,_=experiment(lab.RECORDS_ONLY)
        self.assertEqual(results[-1].status,'blocked')
        self.assertEqual(results[-1].reason,'combined evidence bytes')

    def test_balanced_profile_completes_with_margin(self):
        model,_,_,results,_,_=experiment()
        self.assertEqual(results[-1].status,'controlled')
        self.assertEqual([(s.executed,s.cancelled,s.remaining) for s in model.states],[(0,10,0)]*2)
        self.assertFalse(model.pools)
        self.assertTrue(all(not s.fills for s in model.states))
        self.assertLess(dict(results[-1].cost)['evidence_bytes'],lab.BALANCED.bytes//2)

    def test_full_replay_equivalence(self):
        model,source,operations,results,_,_=experiment()
        replay=lab.replay(source,operations,results,lab.BALANCED)
        self.assertTrue(replay['verified'])
        self.assertEqual(replay['states'],model.states)
        self.assertEqual(replay['pools'],model.pools)

    def test_checkpoint_continuity_and_no_duplicate_effects(self):
        full,_,_,results,_,_=experiment()
        continued,source,ops,resumed,cp,_=experiment(checkpoint_after=3)
        self.assertEqual(tuple(replace(r,cost=()) for r in results),tuple(replace(r,cost=()) for r in resumed))
        self.assertEqual(full.states,continued.states)
        self.assertTrue(lab.verify_extension(continued,cp)['verified'])
        head=continued._head
        self.assertEqual(lab.apply(continued,*ops[-1]).status,'idempotent')
        self.assertIs(continued._head,head)

    def test_checkpoint_header_tampering_and_foreign_profile(self):
        model,_,_,_,cp,_=experiment(checkpoint_after=3)
        with self.assertRaises(ValueError):lab.resume(model,replace(cp,header=cp.header+('altered',)),trusted_anchor=cp.anchor)
        foreign=lab.bind(model,lab.RECORDS_ONLY)
        with self.assertRaises(ValueError):lab.resume(foreign,cp,trusted_anchor=cp.anchor)

    def test_checkpoint_retained_material_tampering(self):
        model,_,_,_,cp,_=experiment(checkpoint_after=3)
        altered=replace(cp,head=replace(cp.head,prefix='altered'))
        with self.assertRaises(ValueError):lab.resume(model,altered,trusted_anchor=cp.anchor)

    def test_checkpoint_preserves_fill_activation_and_liquidity(self):
        historical,source,ins,ops,expected=scenario('stop',1,'FOK',True)
        model=lab.laboratory(source,lab.BALANCED,opt_in=True)
        for index,(cmd,tape) in enumerate(ops):
            result=lab.apply(model,cmd,tape)
            self.assertEqual(replace(result,cost=()),replace(expected[index],cost=()))
            if index==1:
                cp,_=lab.checkpoint(model);model,_=lab.resume(model,cp,trusted_anchor=cp.anchor)
        self.assertEqual(model.states,historical.states)
        self.assertEqual(model.pools,historical.pools)
        self.assertEqual(sum(pool.consumed for pool in model.pools),10)

    def test_approved_instances_and_classes_unchanged(self):
        original,tape,source,ins,ops,results=fixture(2)
        prototype=lab.laboratory(source,lab.BALANCED,opt_in=True)
        self.assertNotIn('_budget',original.__dict__)
        self.assertEqual(original._limits,(256,2000000,100000,1048576))
        with self.assertRaises(ValueError):lab.controls.Model(source,opt_in=True,max_records=1024)
        self.assertIs(prototype._budget.__self__,prototype)
        with self.assertRaises(ValueError):lab.laboratory(source,lab.BALANCED)

    def test_profile_safety_ceiling(self):
        model,*_=experiment()
        model._limits=(1025,4000000,200000,4194304)
        with self.assertRaises(ValueError):model._budget()

    def test_checkpoint_capacity_failure_has_no_publication(self):
        model,*_=experiment()
        head,seal=model._head,model._seal
        model._limits=(1024,4000000,200000,16384)
        with self.assertRaises(lab.events.EvaluationLimitError):lab.checkpoint(model)
        self.assertIs(model._head,head)
        self.assertEqual(model._seal,seal)
        self.assertNotIn('_e3_checkpoints',model.__dict__)

    def test_extension_alteration_rejected(self):
        model,_,_,_,cp,_=experiment(checkpoint_after=3)
        head=model._head
        model._head=replace(head,prefix='altered-extension')
        with self.assertRaises(ValueError):lab.verify_extension(model,cp)
        model._head=head


if __name__=='__main__':unittest.main()
