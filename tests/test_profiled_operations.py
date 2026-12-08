"""E.4 admission, financial equivalence, independent budgets and atomic failures."""
from dataclasses import replace
from unittest.mock import patch
import unittest
from strategy_factory import profiled_operations_v1 as v
from test_order_controls import fixture, command
from test_pending_incremental import scenario
from test_capacity_lab import experiment as laboratory

ATOMICITY=[]


def fundamental(profile=v.profiles.BALANCED, simple=False):
    _,tape,source,ins,operations,_=fixture(2)
    model=v.Model(source,profile=profile,opt_in=True)
    ops=[];results=[];rows=[]
    for cmd,t in operations:
        result=v.apply(model,cmd,t);ops.append((cmd,t));results.append(result);rows.append(model.telemetry[-1])
    kinds=('propose_cancel','cancel_started','cancel_confirmed') if simple else ('propose_cancel','cancel_started','cancel_rejected','propose_cancel','cancel_started','cancel_confirmed')
    for i,kind in enumerate(kinds,1):
        cmd=command(model,tape,kind,'control-'+str(i),tape.rows[-1].sequence+i)
        prior=(model._owner._head,model._owner._seal)
        result=model.control(cmd,tape);ops.append((cmd,tape));results.append(result);rows.append(model.telemetry[-1])
        if result.status=='blocked':
            assert (model._owner._head,model._owner._seal)==prior
            break
        assert result.status=='controlled',result.reason
    return model,source,tuple(ops),tuple(results),rows


class ProfiledOperationsTests(unittest.TestCase):
    def test_admission_allowlist_and_no_override(self):
        _,_,src,*_=fixture()
        for profile in (None,{},replace(v.profiles.BALANCED,limits=(-1,1,1,1,1)),
                replace(v.profiles.BALANCED,facade='foreign'),replace(v.profiles.BALANCED,revision='2'),
                replace(v.profiles.BALANCED,identity='backtest'),replace(v.profiles.BALANCED,limits=(True,1,1,1,1))):
            with self.subTest(profile=profile),self.assertRaises(ValueError):v.Model(src,profile=profile,opt_in=True)
        with self.assertRaises(ValueError):v.Model(src)
        with self.assertRaises(TypeError):v.Model(src,opt_in=True,max_records=9999)
        self.assertEqual(v.Model(src,opt_in=True).profile,v.profiles.REFERENCE)

    def test_fundamental_balanced_matches_laboratory(self):
        m,src,ops,rs,_=fundamental()
        old,_,_,expected,_,_=laboratory()
        self.assertEqual(tuple(replace(r,cost=()) for r in rs),tuple(replace(r,cost=()) for r in expected))
        self.assertEqual(m.states,old.states);self.assertEqual(m.pools,())
        self.assertEqual([(s.executed,s.cancelled,s.remaining) for s in m.states],[(0,10,0)]*2)
        self.assertTrue(all(not s.fills for s in m.states))
        self.assertEqual(m.cumulative_work,dict(m.creation_cost)['work']+sum(dict(r.cost)['work'] for r in rs))
        replay=v.replay(src,ops,expected=rs,admission=m.admission,opt_in=True)
        self.assertTrue(replay['verified']);self.assertEqual(replay['states'],m.states)
        before=m.cumulative_work
        segments=m.verify();self.assertEqual(m.verify(segments[-1]).result,m._owner._head.records[-1].result)
        self.assertEqual(m.cumulative_work,before);self.assertGreater(m.verification_work,0)

    def test_reference_preserves_gate_and_prefix_replay(self):
        m,src,ops,rs,_=fundamental(v.profiles.REFERENCE)
        self.assertEqual(rs[-1].status,'blocked');self.assertEqual(rs[-1].reason,'incremental bridge records')
        self.assertTrue(all(s.cancellation=='processing' and s.remaining==10 for s in m.states))
        self.assertTrue(v.replay(src,ops[:-1],expected=rs[:-1],admission=m.admission,opt_in=True)['verified'])

    def test_d1_scenarios_exact_identity(self):
        for kind,count,fill,mixed in (('limit',2,'IOC',False),('stop',1,'FOK',True)):
            old,src,ins,ops,expected=scenario(kind,count,fill,mixed)
            m=v.Model(src,profile=v.profiles.BALANCED,opt_in=True)
            results=tuple(v.apply(m,*op) for op in ops)
            self.assertEqual(tuple(replace(r,cost=()) for r in results),tuple(replace(r,cost=()) for r in expected))
            self.assertEqual(m.states,old.states);self.assertEqual(m.pools,old.pools)

    def test_two_market_ioc(self):
        import test_market_simulation as f
        from strategy_factory import operational_evidence_v1 as e
        _,cmd,t,src,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
        old=e.MarketModel(src,opt_in=True).run(cmd,t)
        m=v.Model(src,profile=v.profiles.BALANCED,opt_in=True,market=True)
        result=m.run(cmd,t)
        self.assertEqual(replace(result,cost=()),replace(old,cost=()))
        self.assertEqual([(s.executed,s.cancelled) for s in m.states],[(10,0),(5,5)])
        self.assertTrue(v.replay(src,((cmd,t),),expected=(result,),admission=m.admission,opt_in=True)['verified'])

    def test_e1_joint_cancellation(self):
        m,src,ops,rs,_=fundamental(simple=True)
        self.assertEqual(rs[-1].status,'controlled')
        self.assertTrue(all(s.remaining==0 and s.cancelled==10 for s in m.states))
        self.assertTrue(v.replay(src,ops,expected=rs,admission=m.admission,opt_in=True)['verified'])

    def test_all_capacity_dimensions_preserve_head(self):
        _,t,src,ins,ops,_=fixture()
        for resource in ('records','entries','bytes','work','cumulative'):
            with self.subTest(resource=resource):
                m=v.Model(src,profile=v.profiles.BALANCED,opt_in=True)
                head,seal=m._owner._head,m._owner._seal
                original=m._owner._budget
                def reduced():
                    budget=original()
                    if resource=='entries':budget.max_entries=budget.entries
                    if resource=='bytes':budget.max_bytes=budget.bytes
                    if resource=='work':budget.limit=budget.work
                    return budget
                if resource=='cumulative':m._work=m.profile.limits[4]-1
                with patch.object(m._owner,'_budget',side_effect=reduced):
                    if resource=='records':
                        with patch.object(m._owner,'_record_count',return_value=m.profile.limits[0]+1):r=v.apply(m,*ops[0])
                    else:r=v.apply(m,*ops[0])
                self.assertEqual(r.status,'blocked',r.reason)
                self.assertIs(m._owner._head,head);self.assertEqual(m._owner._seal,seal)
                self.assertGreater(m.cumulative_work,dict(m.creation_cost)['work'])
                ATOMICITY.append(dict(case=resource,status=r.status,reason=r.reason,prior_seal=seal,after_seal=m._owner._seal,head_identity_preserved=m._owner._head is head,work=m.cumulative_work))

    def test_profile_and_identity_substitution(self):
        _,t,src,ins,ops,_=fixture()
        for field,value in (('_resource_profile',v.profiles.REFERENCE),('_limits',(1,2,3,4)),('_profile_hash','altered'),('reference',None)):
            m=v.Model(src,profile=v.profiles.BALANCED,opt_in=True);head=m._owner._head
            setattr(m._owner,field,value)
            with self.assertRaises(ValueError):v.apply(m,*ops[0])
            self.assertIs(m._owner._head,head)
            ATOMICITY.append(dict(case='substitution:'+field,rejected=True,head_identity_preserved=True))
        m=v.Model(src,profile=v.profiles.BALANCED,opt_in=True)
        m._admission=replace(m.admission,profile=v.profiles.REFERENCE)
        with self.assertRaises(ValueError):v.apply(m,*ops[0])

    def test_reference_tampering_and_replay_identity(self):
        m,src,ops,rs,_=fundamental(simple=True)
        segment=m.verify()[0];head=m._owner._head;seal=m._owner._seal
        with self.assertRaises(ValueError):m.verify(replace(segment,digest='altered'))
        self.assertIs(m._owner._head,head);self.assertEqual(m._owner._seal,seal)
        ATOMICITY.append(dict(case='altered_reference',rejected=True,prior_seal=seal,after_seal=m._owner._seal,head_identity_preserved=True))
        with self.assertRaises(ValueError):v.replay(src,ops,expected=rs,admission=replace(m.admission,profile=v.profiles.REFERENCE),opt_in=True)
        bad=rs[:-1]+(replace(rs[-1],identity='altered'),)
        self.assertFalse(v.replay(src,ops,expected=bad,admission=m.admission,opt_in=True)['verified'])

    def test_publication_failure_and_physical_failure(self):
        _,t,src,ins,ops,_=fixture()
        m=v.Model(src,profile=v.profiles.BALANCED,opt_in=True)
        head,seal=m._owner._head,m._owner._seal
        original=m._owner._commit
        def fail(*args):
            original(*args)
            raise RuntimeError('injected publication failure')
        with patch.object(m._owner,'_commit',side_effect=fail):r=v.apply(m,*ops[0])
        self.assertEqual(r.status,'blocked');self.assertIs(m._owner._head,head);self.assertEqual(m._owner._seal,seal)
        ATOMICITY.append(dict(case='publication_after_internal_commit',status=r.status,prior_seal=seal,after_seal=m._owner._seal,head_identity_preserved=True))
        with patch.object(v,'safety',side_effect=RuntimeError('injected physical guard')):r=v.apply(m,*ops[0])
        self.assertEqual(r.status,'blocked');self.assertIs(m._owner._head,head)

    def test_retained_bridge_and_command_identity(self):
        m,src,ops,rs,_=fundamental(simple=True)
        head=m._owner._head;seal=m._owner._seal
        cmd,t=ops[-1]
        r=m.control(replace(cmd,reason='divergent'),t)
        self.assertEqual(r.status,'rejected');self.assertIs(m._owner._head,head);self.assertEqual(m._owner._seal,seal)
        ATOMICITY.append(dict(case='divergent_command_identity',status=r.status,prior_seal=seal,after_seal=m._owner._seal,head_identity_preserved=True))
        book=head.lifecycle_books[0][1]
        before=book._head
        book._head=replace(before,root='altered')
        with self.assertRaises(ValueError):m.verify()
        book._head=before
        self.assertIs(m._owner._head,head)

if __name__=='__main__':unittest.main()
