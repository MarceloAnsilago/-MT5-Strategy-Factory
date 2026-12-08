"""F.1 checkpoint continuity, independent B delta verification and trusted anchors."""
from dataclasses import replace
from unittest.mock import patch
import gc,unittest
from strategy_factory import semantic_checkpoint_v1 as q
from test_pending_incremental import setup,scenario,p
from test_profiled_operations import fundamental
import test_order_validity as e5
from measure_operational_evidence import retained_python_bytes

EVIDENCE=[]


def exercise(name,source,operations,expected,*,market=False):
    s=q.Session(source,profile=q.v.profiles.BALANCED,opt_in=True,market=market);rows=[]
    for operation,old in zip(operations,expected):
        cp=s.checkpoint;before=s.cumulative_work
        s=q.Session.resume(s.store,cp,trusted_anchor=s.anchor,opt_in=True)
        assert s.cumulative_work>=before
        r=s.apply(*operation,expected_checkpoint=cp.root)
        assert replace(r,cost=())==replace(old,cost=()),(r.status,r.reason)
        rows.append(dict(cost=s.last_cost,work=s.cumulative_work,checkpoint=s.checkpoint.root,delta_B=s.last_verified_delta))
        gc.collect();assert s._last_model() is None
    replay=s.audit();assert replay['verified'];assert replay['states']==s.states and replay['pools']==s.pools
    EVIDENCE.append(dict(name=name,rows=rows,work=s.cumulative_work,replay_work=replay['work'],states=q.events.plain(s.states),pools=q.events.plain(s.pools),
        hot_python_bytes=retained_python_bytes(s),arena_bytes=s.store.bytes,nodes=len(s.store.nodes),checkpoint=s.checkpoint.root,
        semantic_replay=True,no_runtime_retained=True))
    return s


class CheckpointContinuity(unittest.TestCase):
    def test_five_reference_scenarios(self):
        for kind,count,fill,mixed in (('limit',2,'IOC',False),('stop',1,'FOK',True)):
            hot,src,_,ops,expected=scenario(kind,count,fill,mixed)
            s=exercise('two_limit_IOC' if kind=='limit' else 'market_buy_stop',src,ops,expected)
            self.assertEqual(s.states,hot.states)
        import test_market_simulation as f
        _,cmd,tape,src,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
        hot=q.w.Model(src,profile=q.v.profiles.BALANCED,opt_in=True,market=True);r=hot.run(cmd,tape)
        s=exercise('two_market_IOC',src,((cmd,tape),),(r,),market=True)
        cp=s.checkpoint;s=q.Session.resume(s.store,cp,trusted_anchor=s.anchor,opt_in=True)
        duplicate=s.apply(cmd,tape);self.assertEqual(duplicate.status,'idempotent');self.assertEqual(s.states,hot.states)
        for simple in (True,False):
            hot,src,ops,expected,_=fundamental(simple=simple)
            s=exercise('E1_joint_cancel' if simple else 'E2_rejection_retry',src,ops,expected);self.assertEqual(s.states,hot.states)
    def test_five_functional_scenarios(self):
        cases=[]
        h=e5.setup('limit');h.cancel('propose_cancel');h.fill(1,bid='8.95',ask='9');h.cancel('cancel_confirmed',1);cases.append(('fill_during_cancel',h))
        h=e5.setup('limit');h.request(price_role='limit',expression=q.d.memory.Literal('9.5','price','PETR4'));h.confirm();cases.append(('price_revision',h))
        h=e5.setup('limit');h.request(quantity='12');h.confirm();cases.append(('quantity_revision',h))
        h=e5.setup(valid='candles');h.step(h.cmd('expire',seconds=300),'controlled');cases.append(('candle_expiry',h))
        h=e5.single_of_two();h.cancel('propose_cancel');h.cancel('cancel_confirmed');h.step(e5.replacement(h),'admitted');cases.append(('replacement',h))
        for name,h in cases:self.assertEqual(exercise(name,h.src,tuple(h.ops),tuple(h.results)).states,h.m.states)
    def test_no_historical_B_reapplication(self):
        h=e5.setup('limit');s=exercise('initial_for_delta_count',h.src,tuple(h.ops),tuple(h.results))
        cp=s.checkpoint;s=q.Session.resume(s.store,cp,trusted_anchor=s.anchor,opt_in=True)
        cmd=h.cmd('revise_request',quantity='12');h.step(cmd,'controlled');s.apply(cmd,h.tape)
        cmd=h.cmd('revise_confirm',proposal=h.m.proposals[-1].identity)
        calls=[];original=q.b.Book.apply
        def observe(book,event,**kwargs):calls.append(event.kind);return original(book,event,**kwargs)
        with patch.object(q.b.Book,'apply',observe):r=s.apply(cmd,h.tape)
        self.assertEqual(r.status,'controlled');self.assertEqual(calls,['accepted','accepted'])
        self.assertEqual(s.last_verified_delta,1);self.assertTrue(s.audit()['verified'])
    def test_checkpoint_is_data_not_live_motor(self):
        _,ad,t,src,_=setup();s=q.Session(src,profile=q.v.profiles.BALANCED,opt_in=True);s.admit(ad,t)
        gc.collect();self.assertIsNone(s._last_model());self.assertFalse(hasattr(s,'_owner'))
        self.assertTrue(all(type(raw) is bytes for _,raw in s.store.nodes.values()))
        self.assertTrue(all(type(cp) is q.Checkpoint for cp in s.store.receipts.values()))
        self.assertGreater(s.cumulative_work,s.checkpoint.work-1)


class CheckpointIntegrity(unittest.TestCase):
    def setUp(self):
        self.h=e5.setup('limit');self.s=q.Session(self.h.src,profile=q.v.profiles.BALANCED,opt_in=True)
        self.s.apply(*self.h.ops[0]);self.cp=self.s.checkpoint;self.anchor=self.s.anchor
    def test_tampered_foreign_profile_source_root_counters(self):
        for change in (dict(scope='f'*64),dict(profile_hash='f'*64),dict(source='f'*64),dict(prefix='f'*64),
                       dict(work=self.cp.work-1),dict(attempts=0),dict(frontier=('inconsistent',None)),dict(version='foreign')):
            with self.subTest(change=change),self.assertRaises(q.CheckpointError):
                q.Session.resume(self.s.store,replace(self.cp,**change),trusted_anchor=self.anchor,opt_in=True)
        self.assertEqual(self.s.checkpoint,self.cp)
    def test_unknown_provenance_is_not_hash_authentication(self):
        other=q.Store(self.s.admission);other.nodes=dict(self.s.store.nodes);other.datasets=dict(self.s.store.datasets)
        other.source=self.s.store.source;other.current=self.cp;other.work=self.s.cumulative_work;other.attempts=self.s.store.attempts
        with self.assertRaises(q.CheckpointError):q.Session.resume(other,self.cp,trusted_anchor=self.anchor,opt_in=True)
    def test_omitted_identities_and_quotes(self):
        old=dict(self.s.store.index);self.s.store.index.pop(next(iter(old)))
        with self.assertRaises(q.CheckpointError):q.Session.resume(self.s.store,self.cp,trusted_anchor=self.anchor,opt_in=True)
        self.s.store.index=old;quotes=self.s.store.quote_ids;self.s.store.quote_ids=()
        with self.assertRaises(q.CheckpointError):q.Session.resume(self.s.store,self.cp,trusted_anchor=self.anchor,opt_in=True)
        self.s.store.quote_ids=quotes;self.assertTrue(self.s.audit()['verified'])
    def test_missing_or_altered_reference(self):
        raw=self.s.store.nodes[self.cp.prefix]
        self.s.store.nodes.pop(self.cp.prefix)
        with self.assertRaises(q.CheckpointError):q.Session.resume(self.s.store,self.cp,trusted_anchor=self.anchor,opt_in=True)
        self.s.store.nodes[self.cp.prefix]=(raw[0],b'X'+raw[1][1:])
        with self.assertRaises(q.CheckpointError):q.Session.resume(self.s.store,self.cp,trusted_anchor=self.s.anchor,opt_in=True)
        self.s.store.nodes[self.cp.prefix]=raw
    def test_stale_checkpoint_and_duplicate_extension(self):
        cmd=self.h.cmd('revise_request',quantity='12');self.s.apply(cmd,self.h.tape)
        with self.assertRaises(q.CheckpointError):q.Session.resume(self.s.store,self.cp,trusted_anchor=self.s.anchor,opt_in=True)
        with self.assertRaises(q.CheckpointError):q.Session.resume(self.s.store,self.cp,trusted_anchor=self.anchor,opt_in=True)
        with self.assertRaises(q.CheckpointError):self.s.apply(cmd,self.h.tape,expected_checkpoint=self.cp.root)
    def test_causal_rejection_and_failed_work_carried_on_resume(self):
        before=self.s.cumulative_work;cp=self.s.checkpoint
        cmd=replace(self.h.cmd('revise_request',quantity='12'),sequence=3)
        r=self.s.apply(cmd,self.h.tape);self.assertEqual(r.status,'blocked');self.assertEqual(self.s.checkpoint,cp)
        self.assertGreater(self.s.cumulative_work,before)
        resumed=q.Session.resume(self.s.store,cp,trusted_anchor=self.s.anchor,opt_in=True)
        self.assertGreater(resumed.cumulative_work,before);self.assertEqual(resumed.store.started,self.s.store.started)
    def test_capacity_failure_atomic(self):
        cp=self.s.checkpoint;index=dict(self.s.store.index);original=self.s._meter
        def reduced(*args):m=original(*args);m.limit=1;return m
        with patch.object(self.s,'_meter',side_effect=reduced),self.assertRaises(q.events.EvaluationLimitError):self.s.apply(self.h.cmd('revise_request',quantity='12'),self.h.tape)
        self.assertEqual(self.s.checkpoint,cp);self.assertEqual(self.s.store.index,index);self.assertTrue(self.s.audit()['verified'])
    def test_publication_failure_atomic(self):
        cp=self.s.checkpoint;before=self.s.cumulative_work;index=dict(self.s.store.index)
        with self.assertRaises(RuntimeError):self.s.apply(self.h.cmd('revise_request',quantity='12'),self.h.tape,fault='publish')
        self.assertEqual(self.s.checkpoint,cp);self.assertEqual(self.s.store.index,index);self.assertGreater(self.s.cumulative_work,before)
        self.assertFalse(self.s.proposals);self.assertTrue(self.s.audit()['verified'])
    def test_independent_replay_rejects_false_semantic_state(self):
        kind,raw=self.s.store.nodes[self.cp.prefix]
        self.s.store.nodes[self.cp.prefix]=(kind,raw.replace(b'pending',b'changed',1))
        with self.assertRaises(q.CheckpointError):self.s.audit()
        self.s.store.nodes[self.cp.prefix]=(kind,raw)

if __name__=='__main__':unittest.main(failfast=True)
