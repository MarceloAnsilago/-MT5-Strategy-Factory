"""F.2 physical/semantic continuity and independent progressive replay."""
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import gc,tempfile,unittest
from strategy_factory import archived_checkpoint_v1 as a
from test_pending_incremental import setup,scenario,p
from test_profiled_operations import fundamental
import test_order_validity as e5
from measure_operational_evidence import retained_python_bytes

EVIDENCE=[];FAULTS=[]

def progressive(s):
    cursor=s.begin_audit();rows=[]
    while not cursor.complete:
        cursor=s.advance_audit(cursor);rows.append(s.last_audit_cost)
    result=s.audit_view(cursor);assert result['verified'] and result['pending']==0
    return result,rows

def exercise(name,src,ops,expected,market=False):
    with tempfile.TemporaryDirectory() as tmp:
        s=a.Session(src,Path(tmp)/'archive',profile=a.v.profiles.BALANCED,opt_in=True,market=market);rows=[]
        for operation,old in zip(ops,expected):
            cp=s.checkpoint;before=s.cumulative_work
            s=a.Session.resume(s.store,cp,trusted_anchor=s.anchor,opt_in=True)
            assert s.cumulative_work>=before
            r=s.apply(*operation,expected_checkpoint=cp.root)
            assert replace(r,cost=())==replace(old,cost=()),(name,r.status,r.reason)
            rows.append(dict(cost=s.last_cost,work=s.cumulative_work,checkpoint=s.checkpoint.root))
            gc.collect();assert s._last_model() is None and s.store._index is None
        replay,advances=progressive(s)
        full=a.w.replay(src,tuple(ops),expected=tuple(expected),admission=s.admission,opt_in=True)
        assert full['verified'] and replay['states']==full['states']==s.states and replay['pools']==full['pools']==s.pools
        cp=s.checkpoint;duplicate=s.apply(*ops[-1]);assert duplicate.status=='idempotent' and s.checkpoint==cp
        EVIDENCE.append(dict(name=name,operations=rows,states=a.events.plain(s.states),pools=a.events.plain(s.pools),
            progressive_verified=True,full_reference_verified=True,audit_advances=advances,audit_work=s.audit_work,
            physical_bytes=s.store.bytes,resident_python_bytes=retained_python_bytes(s),no_live_motor=True,
            no_payload_arena=not hasattr(s.store,'nodes'),no_duplicate_effect=True))


class PhysicalContinuity(unittest.TestCase):
    def test_five_reference_scenarios(self):
        for kind,count,fill,mixed in (('limit',2,'IOC',False),('stop',1,'FOK',True)):
            hot,src,_,ops,expected=scenario(kind,count,fill,mixed)
            exercise('two_limit_IOC' if kind=='limit' else 'market_buy_stop',src,ops,expected)
        import test_market_simulation as f
        _,cmd,tape,src,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
        hot=a.w.Model(src,profile=a.v.profiles.BALANCED,opt_in=True,market=True)
        exercise('two_market_IOC',src,((cmd,tape),),(hot.run(cmd,tape),),market=True)
        for simple in (True,False):
            _,src,ops,expected,_=fundamental(simple=simple)
            exercise('E1_joint_cancel' if simple else 'E2_rejection_retry',src,ops,expected)
    def test_five_functional_scenarios(self):
        cases=[]
        h=e5.setup('limit');h.cancel('propose_cancel');h.fill(1,bid='8.95',ask='9');h.cancel('cancel_confirmed',1);cases.append(('fill_during_cancel',h))
        h=e5.setup('limit');h.request(price_role='limit',expression=a.q.d.memory.Literal('9.5','price','PETR4'));h.confirm();cases.append(('price_revision',h))
        h=e5.setup('limit');h.request(quantity='12');h.confirm();cases.append(('quantity_revision',h))
        h=e5.setup(valid='candles');h.step(h.cmd('expire',seconds=300),'controlled');cases.append(('candle_expiry',h))
        h=e5.single_of_two();h.cancel('propose_cancel');h.cancel('cancel_confirmed');h.step(e5.replacement(h),'admitted');cases.append(('replacement',h))
        for name,h in cases:exercise(name,h.src,tuple(h.ops),tuple(h.results))
    def test_only_new_financial_events(self):
        h=e5.setup('limit')
        with tempfile.TemporaryDirectory() as tmp:
            s=a.Session(h.src,Path(tmp)/'a',profile=a.v.profiles.BALANCED,opt_in=True)
            s.apply(*h.ops[0]);cmd=h.cmd('revise_request',quantity='12');h.step(cmd,'controlled');s.apply(cmd,h.tape)
            calls=[];original=a.q.b.Book.apply
            def observe(book,event,**kw):calls.append(event.kind);return original(book,event,**kw)
            cmd=h.cmd('revise_confirm',proposal=s.proposals[-1].identity)
            with patch.object(a.q.b.Book,'apply',observe):r=s.apply(cmd,h.tape)
            self.assertEqual(r.status,'controlled');self.assertEqual(calls,['accepted','accepted'])
    def test_no_hot_arena_and_physical_binding(self):
        _,ad,t,src,_=setup()
        with tempfile.TemporaryDirectory() as tmp:
            s=a.Session(src,Path(tmp)/'a',profile=a.v.profiles.BALANCED,opt_in=True);s.apply(ad,t);gc.collect()
            self.assertIsNone(s._last_model());self.assertFalse(hasattr(s.store,'nodes'));self.assertIsNone(s.store._index)
            self.assertTrue(all(type(v[0]) is str and type(v[1]) is a.z.Reference and type(v[2]) is int for v in s.store.locators.values()))
            self.assertTrue(s.lookup('commands',ad.key));self.assertGreater(s.store.bytes,0)


class PhysicalFailures(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.h=e5.setup('limit')
        self.s=a.Session(self.h.src,Path(self.tmp.name)/'a',profile=a.v.profiles.BALANCED,opt_in=True)
        self.s.apply(*self.h.ops[0]);self.cp=self.s.checkpoint
    def test_missing_or_altered_segment(self):
        ref=self.s.store.locators[self.cp.prefix][1];path=next(self.s.store.archive.folder(ref).glob('*.seg'));raw=path.read_bytes()
        path.unlink()
        with self.assertRaises(ValueError):self.s.apply(self.h.cmd('revise_request',quantity='12'),self.h.tape)
        path.write_bytes(b'X'+raw[1:])
        cursor=self.s.begin_audit()
        with self.assertRaises(ValueError):self.s.advance_audit(cursor)
        path.write_bytes(raw);self.assertEqual(self.cp,self.s.checkpoint)
    def test_old_and_current_index_tampering(self):
        for ref in self.s.store.certificate_refs:
            path=next(self.s.store.archive.folder(ref).glob('*.seg'));raw=path.read_bytes();path.write_bytes(b'X'+raw[1:])
            with self.assertRaises(ValueError):a.Session.resume(self.s.store,self.cp,trusted_anchor=self.s.anchor,opt_in=True)
            path.write_bytes(raw)
        self.assertEqual(self.s.checkpoint,self.cp)
    def test_foreign_checkpoint_profile_source_and_root(self):
        for change in (dict(scope='f'*64),dict(source='f'*64),dict(profile_hash='f'*64),dict(prefix='f'*64),dict(work=self.cp.work-1),dict(frontier=('false',None))):
            with self.subTest(change=change),self.assertRaises(ValueError):a.Session.resume(self.s.store,replace(self.cp,**change),trusted_anchor=self.s.anchor,opt_in=True)
    def test_missing_reference_and_out_of_order_steps(self):
        meta=self.s.store.locators.pop(self.cp.prefix)
        with self.assertRaises(ValueError):self.s.apply(self.h.cmd('revise_request',quantity='12'),self.h.tape)
        self.s.store.locators[self.cp.prefix]=meta;steps=self.s.store.steps
        for wrong in ((steps[-1],),tuple(reversed(steps)),(steps[0],steps[0])):
            self.s.store.steps=wrong
            with self.assertRaises(ValueError):self.s.begin_audit()
        self.s.store.steps=steps;self.assertEqual(self.s.checkpoint,self.cp)
    def test_reduced_ledger_and_stale_index(self):
        work=self.s.store.work;self.s.store.work=self.cp.work-1
        with self.assertRaises(ValueError):a.Session.resume(self.s.store,self.cp,trusted_anchor=self.s.anchor,opt_in=True)
        self.s.store.work=work;current=self.s.store.certificate;self.s.store.certificate=self.s.store.certificate_refs[0]
        with self.assertRaises(ValueError):self.s.apply(self.h.cmd('revise_request',quantity='12'),self.h.tape)
        self.s.store.certificate=current
    def test_capacity_failure_atomic(self):
        before=self.s.cumulative_work;original=self.s._meter
        def low(*args):meter=original(*args);meter.limit=1;return meter
        with patch.object(self.s,'_meter',side_effect=low),self.assertRaises(a.events.EvaluationLimitError):self.s.apply(self.h.cmd('revise_request',quantity='12'),self.h.tape)
        self.assertEqual(self.s.checkpoint,self.cp);self.assertGreater(self.s.cumulative_work,before)
    def test_publication_failures_preserve_head(self):
        for fault in ('write','seal','index','publish'):
            before=self.s.cumulative_work;size=self.s.store.bytes
            with self.subTest(fault=fault),self.assertRaises((ValueError,OSError)):
                self.s.apply(replace(self.h.cmd('revise_request',quantity='12'),key='fault-'+fault),self.h.tape,fault=fault)
            self.assertEqual(self.s.checkpoint,self.cp);self.assertGreater(self.s.cumulative_work,before);self.assertGreater(self.s.store.bytes,size)
            FAULTS.append(dict(fault=fault,head_preserved=True,prior=self.cp.root,after=self.s.checkpoint.root,work=self.s.cumulative_work,physical_bytes=self.s.store.bytes,orphans=self.s.store.orphans))
        self.assertFalse(self.s.proposals);self.assertTrue(progressive(self.s)[0]['verified'])
    def test_duplicate_extension_and_effect(self):
        prior=self.s.checkpoint;work=self.s.cumulative_work;r=self.s.apply(*self.h.ops[0])
        self.assertEqual(r.status,'idempotent');self.assertEqual(self.s.checkpoint,prior);self.assertGreater(self.s.cumulative_work,work)
        with self.assertRaises(ValueError):self.s.apply(*self.h.ops[0],expected_checkpoint='f'*64)


class ProgressiveAudit(unittest.TestCase):
    setUp=PhysicalFailures.setUp
    def test_pending_and_final_diagnostic(self):
        cursor=self.s.begin_audit();view=self.s.audit_view(cursor)
        self.assertFalse(view['verified']);self.assertEqual(view['pending'],1)
        cursor=self.s.advance_audit(cursor);view=self.s.audit_view(cursor)
        self.assertTrue(view['verified']);self.assertEqual(view['pending'],0);self.assertNotIsInstance(view,a.Session)
        with self.assertRaises(ValueError):self.s.advance_audit(cursor)
    def test_tampered_cursor_and_counters(self):
        cursor=self.s.begin_audit()
        for change in (dict(scope='f'*64),dict(target='f'*64),dict(profile_hash='f'*64),dict(initial='f'*64),dict(current='f'*64),dict(verified=()),dict(state_hash='f'*64),dict(work=0),dict(complete=True)):
            with self.subTest(change=change),self.assertRaises(ValueError):self.s.advance_audit(replace(cursor,**change))
        self.assertEqual(self.s._audit,cursor)
    def test_resume_preserves_cursor_and_audit_ledger(self):
        cursor=self.s.begin_audit();before=self.s.cumulative_work;work=self.s.audit_work;started=self.s._audit_started
        other=a.Session.resume(self.s.store,self.cp,trusted_anchor=self.s.anchor,opt_in=True)
        self.assertEqual(other._audit,cursor);self.assertEqual(other.audit_work,work);self.assertEqual(other._audit_started,started)
        self.assertGreater(other.cumulative_work,before);self.assertTrue(other.advance_audit(cursor).complete)
    def test_independent_semantic_mismatch_atomic(self):
        cursor=self.s.begin_audit();original=a.w.apply
        def false(model,cmd,tape):return replace(original(model,cmd,tape),reason='forged semantic result')
        with patch.object(a.w,'apply',false),self.assertRaises(ValueError):self.s.advance_audit(cursor)
        self.assertEqual(self.s._audit,cursor);self.assertEqual(self.s.checkpoint,self.cp)
    def test_audit_failure_capacity_and_publication(self):
        cursor=self.s.begin_audit();before=self.s.cumulative_work
        with self.assertRaises(OSError):self.s.advance_audit(cursor,fault='publish')
        self.assertEqual(self.s._audit,cursor);self.assertGreater(self.s.cumulative_work,before)
        original=self.s._meter
        def low(*args):meter=original(*args);meter.limit=1;return meter
        with patch.object(self.s,'_meter',side_effect=low),self.assertRaises(a.events.EvaluationLimitError):self.s.advance_audit(cursor)
        self.assertEqual(self.s._audit,cursor);self.assertEqual(self.s.checkpoint,self.cp)

if __name__=='__main__':unittest.main(failfast=True)
