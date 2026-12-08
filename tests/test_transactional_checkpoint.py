"""F.3 targeted equivalence, real crash recovery and transactional negatives."""
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import json,os,shutil,sqlite3,subprocess,sys,tempfile,time,unittest
from strategy_factory import transactional_checkpoint_v1 as t
from test_pending_incremental import scenario
from test_profiled_operations import fundamental
import test_order_validity as e
from measure_operational_evidence import retained_python_bytes

EQUIVALENCE=[];CRASHES=[];MEASUREMENTS=[];CONCURRENCY=[]
KW=dict(experiment='test',profile=t.a.v.profiles.BALANCED,resources=t.LIMIT,opt_in=True)
ROOT=Path(__file__).resolve().parents[1]
def create(path,src=None):return t.Session.create(src or e.setup('limit').src,path,**KW)
def reopen(path,**kw):return t.Session.open(path,**KW,**kw)
def files(root):return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
def child(path,mode,fault):
    return subprocess.Popen([sys.executable,str(ROOT/'tests/transactional_worker.py'),str(path),mode,fault],cwd=ROOT,env=dict(os.environ,PYTHONPATH=str(ROOT)+os.pathsep+str(ROOT/'tests')),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def wait(p):
    out,err=p.communicate(timeout=30)
    return p.returncode,(out+err).decode('utf8',errors='replace')

def exercise(name,src,ops,expected,market=False):
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'a';s=t.Session.create(src,path,market=market,**KW);points=[]
        for n,(operation,want) in enumerate(zip(ops,expected)):
            cp=s.checkpoint;last_previous=cp.root;anchor=s.anchor;before=s.cumulative_work;s.close()
            started=time.perf_counter();s=reopen(path,trusted_anchor=anchor);resume=time.perf_counter()-started
            assert s.checkpoint==cp and s.cumulative_work>before
            started=time.perf_counter();r=s.apply(*operation,request_id='op'+str(n),expected_checkpoint=cp.root);publication=time.perf_counter()-started
            assert replace(r,cost=())==replace(want,cost=()),(name,r,want)
            points.append(dict(ordinal=s.checkpoint.ordinal,resume_seconds=resume,publication_seconds=publication,work=s.cumulative_work,persistence=s.last_persistence_cost))
        head=s.checkpoint;s.close();s=reopen(path)
        assert s.apply(*ops[-1],request_id='op'+str(len(ops)-1),expected_checkpoint=last_previous)==r
        assert s.checkpoint==head
        states,pools=s.view(request_id='view')
        cp=s.checkpoint;c=s.begin_audit(request_id='begin');audit_before=s._totals()[0]
        steps=0
        while not c.complete:
            anchor=s.anchor;s.close();s=reopen(path,trusted_anchor=anchor)
            assert s._inner.store.audit_cursor==c
            c=s.advance_audit(c,request_id='advance'+str(steps));steps+=1
        view=s.audit_view(c,request_id='audit-view');assert view['verified'] and view['pending']==0
        full=t.a.w.replay(src,tuple(ops),expected=tuple(expected),admission=s._inner.admission,opt_in=True)
        assert full['verified'] and full['states']==view['states']==states and full['pools']==view['pools']==pools
        assert s.checkpoint==cp
        record=dict(name=name,points=points,states=t.a.events.plain(states),pools=t.a.events.plain(pools),verified=True,
                    cursor_restart=True,physical_bytes=t.physical(path),resident_python_bytes=retained_python_bytes(s),work=s.cumulative_work,
                    operational_work=s._totals()[0],audit_work=s._totals()[1])
        EQUIVALENCE.append(record)

class Equivalence(unittest.TestCase):
    def test_reference_five(self):
        for kind,count,fill,mixed in (('limit',2,'IOC',False),('stop',1,'FOK',True)):
            _,src,_,ops,expected=scenario(kind,count,fill,mixed)
            exercise('two_limit_IOC' if kind=='limit' else 'market_buy_stop',src,ops,expected)
        import test_market_simulation as f
        _,cmd,tape,src,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
        hot=t.a.w.Model(src,profile=KW['profile'],opt_in=True,market=True)
        exercise('two_market_IOC',src,((cmd,tape),),(hot.run(cmd,tape),),market=True)
        for simple in (True,False):
            _,src,ops,expected,_=fundamental(simple=simple)
            exercise('E1_joint_cancel' if simple else 'E2_rejection_retry',src,ops,expected)
    def test_functional_five(self):
        cases=[]
        h=e.setup('limit');h.cancel('propose_cancel');h.fill(1,bid='8.95',ask='9');h.cancel('cancel_confirmed',1);cases.append(('fill_during_cancel',h))
        h=e.setup('limit');h.request(price_role='limit',expression=t.a.q.d.memory.Literal('9.5','price','PETR4'));h.confirm();cases.append(('price_revision',h))
        h=e.setup('limit');h.request(quantity='12');h.confirm();cases.append(('quantity_revision',h))
        h=e.setup(valid='candles');h.step(h.cmd('expire',seconds=300),'controlled');cases.append(('candle_expiry',h))
        h=e.single_of_two();h.cancel('propose_cancel');h.cancel('cancel_confirmed');h.step(e.replacement(h),'admitted');cases.append(('replacement',h))
        for name,h in cases:exercise(name,h.src,tuple(h.ops),tuple(h.results))

class Durable(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'a';self.h=e.setup('limit');self.s=create(self.path,self.h.src)
    def test_normal_restart_and_exact_request(self):
        cp=self.s.checkpoint.root;r=self.s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=cp)
        anchor=self.s.anchor;self.s.close();s=reopen(self.path,trusted_anchor=anchor);before=s.checkpoint
        self.assertEqual(s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=cp),r)
        self.assertEqual(s.checkpoint,before);self.assertGreater(s.anchor.operational_work,anchor.operational_work)
    def test_request_divergence_stale_and_head_conflict(self):
        cp=self.s.checkpoint.root;self.s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=cp)
        with self.assertRaises(t.Error):self.s.apply(replace(self.h.ops[0][0],request=replace(self.h.ops[0][0].request,key='divergent')),self.h.ops[0][1],request_id='one',expected_checkpoint=cp)
        s=reopen(self.path);before=s.checkpoint
        with self.assertRaises(t.Error):s.apply(*self.h.ops[0],request_id='new',expected_checkpoint=cp)
        s=reopen(self.path);self.assertEqual(s.checkpoint,before)
    def test_real_crash_matrix(self):
        self.s.close()
        for point in ('before_prepare','during_write','after_seal','before_commit','after_prepare','after_commit','before_response'):
            path=Path(self.tmp.name)/point;shutil.copytree(self.path,path)
            before=reopen(path);cp=before.checkpoint;work=before.cumulative_work;before.close()
            p=child(path,'apply',point);code,out=wait(p);self.assertEqual(code,93,out)
            started=time.perf_counter();s=reopen(path);elapsed=time.perf_counter()-started
            committed=point in ('after_commit','before_response')
            self.assertEqual(s.checkpoint.ordinal,1 if committed else 0)
            if not committed:self.assertEqual(s.checkpoint,cp)
            after=s.cumulative_work;self.assertGreater(after,work)
            r=s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=cp.root)
            self.assertEqual(r.status,'admitted');self.assertEqual(s.checkpoint.ordinal,1)
            original=s.checkpoint;s.close();s=reopen(path)
            self.assertEqual(s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=cp.root),r);self.assertEqual(s.checkpoint,original)
            orphans=s.orphans()
            if point in ('during_write','after_seal','before_commit','after_prepare'):self.assertTrue(orphans['orphans'])
            CRASHES.append(dict(point=point,exit_code=code,committed=committed,recovery_seconds=elapsed,work_before=work,work_recovered=after,
                                ordinal=s.checkpoint.ordinal,no_duplicate=True,orphans=orphans))
    def test_interruption_during_recovery(self):
        self.s.close();code,out=wait(child(self.path,'apply','during_write'));self.assertEqual(code,93,out)
        code,out=wait(child(self.path,'recover','during_recovery'));self.assertEqual(code,93,out)
        s=reopen(self.path);self.assertEqual(s.checkpoint.ordinal,0);self.assertGreaterEqual(s.anchor.operational_work,4000000)
        self.assertEqual(s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=s.checkpoint.root).status,'admitted')
    def test_two_process_writers(self):
        self.s.close();p=child(self.path,'hold','none');self.addCleanup(lambda:p.kill() if p.poll() is None else None)
        deadline=time.monotonic()+20
        while not (self.path/'ready').exists() and time.monotonic()<deadline:
            if p.poll() is not None:self.fail(wait(p)[1])
            time.sleep(.02)
        self.assertTrue((self.path/'ready').exists())
        with self.assertRaises((OSError,sqlite3.OperationalError)):reopen(self.path)
        (self.path/'release').write_text('release',encoding='utf8');code,out=wait(p);self.assertEqual(code,0,out)
        s=reopen(self.path);self.assertEqual(s.checkpoint.ordinal,1)
        CONCURRENCY.append(dict(real_processes=True,second_writer_rejected=True,ordinal=1))
    def test_stale_session(self):
        stale=reopen(self.path)
        with self.assertRaises(t.Error):self.s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=self.s.checkpoint.root)
        s=reopen(self.path);self.assertEqual(s.checkpoint.ordinal,0)
    def test_foreign_experiment_profile_and_format(self):
        with self.assertRaises(t.Error):t.Session.open(self.path,**dict(KW,experiment='foreign'))
        with self.assertRaises(t.Error):t.Session.open(self.path,**dict(KW,profile='foreign'))
        db=sqlite3.connect(self.path/'authority.sqlite');db.execute('PRAGMA user_version=2');db.close()
        with self.assertRaises(t.Error):reopen(self.path)
    def test_namespace_cannot_be_reused(self):
        before=files(self.path)
        with self.assertRaises(FileExistsError):create(self.path,self.h.src)
        self.assertEqual(files(self.path),before)
    def test_independent_anchor_rejects_rollback(self):
        saved=Path(self.tmp.name)/'old';shutil.copytree(self.path,saved)
        self.s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=self.s.checkpoint.root);anchor=self.s.anchor
        with self.assertRaises(t.Error):reopen(saved,trusted_anchor=anchor)
        self.assertEqual(reopen(saved).checkpoint.ordinal,0) # explicit limitation without independent anchor
    def test_missing_and_tampered_evidence(self):
        segment=next((self.path/'evidence').rglob('*.seg'));raw=segment.read_bytes();segment.write_bytes(b'X'+raw[1:])
        with self.assertRaises(ValueError):reopen(self.path)
        segment.write_bytes(raw);self.assertEqual(reopen(self.path).checkpoint.ordinal,0)
    def test_read_only_and_internal_guards(self):
        before=files(self.path);s=reopen(self.path,read_only=True)
        for call in (lambda:s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=s.checkpoint.root),lambda:s._save(None,None),lambda:s._reserve(None,'operational'),lambda:s._recover(None),lambda:s.__init__()):
            with self.assertRaises(t.Error):call()
        with patch.object(Path,'mkdir',side_effect=AssertionError('mkdir')),patch.object(Path,'open',side_effect=AssertionError('open')):
            with self.assertRaises(ValueError):s._inner.store.archive.prepare_blob(0,'extension',b'a',None)
        self.assertEqual(files(self.path),before)
    def test_no_budget_reset_after_crash(self):
        before=self.s.anchor;self.s.close();code,out=wait(child(self.path,'apply','during_write'));self.assertEqual(code,93,out)
        s=reopen(self.path);after=s.anchor;self.assertGreaterEqual(after.operational_work,before.operational_work+4000000)
        self.assertEqual(after.audit_work,0);self.assertEqual(after.combined_work,after.operational_work+after.audit_work)
    def test_orphans_retained_not_adopted(self):
        folder=self.path/'evidence'/'pending-unknown';folder.mkdir();(folder/'proof').write_bytes(b'potential evidence')
        before=files(folder);s=reopen(self.path);self.assertEqual(files(folder),before)
        self.assertEqual(s.orphans()['orphans'][0]['path'],'pending-unknown');self.assertEqual(s.checkpoint.ordinal,0)
    def test_uncertain_market_fills_do_not_consume_twice(self):
        import test_market_simulation as f
        _,cmd,tape,src,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
        path=Path(self.tmp.name)/'market';s=t.Session.create(src,path,market=True,**KW);cp=s.checkpoint;s.close()
        code,out=wait(child(path,'market','before_response'));self.assertEqual(code,93,out)
        s=reopen(path);head=s.checkpoint;first=s.apply(cmd,tape,request_id='one',expected_checkpoint=cp.root)
        states,pools=s.view(request_id='view1');s.close();s=reopen(path)
        again=s.apply(cmd,tape,request_id='one',expected_checkpoint=cp.root)
        states2,pools2=s.view(request_id='view2')
        self.assertEqual(first,again);self.assertEqual(head,s.checkpoint);self.assertEqual((states,pools),(states2,pools2))
        self.assertTrue(any(state.fills for state in first.states));self.assertTrue(pools)
        CRASHES.append(dict(point='market_before_response',exit_code=code,committed=True,no_duplicate=True,fill_count=sum(len(state.fills) for state in first.states),pools=t.a.events.plain(pools)))
    def test_audit_lane_and_credit_include_durable_costs(self):
        self.s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=self.s.checkpoint.root)
        op=self.s.anchor.operational_work;cp=self.s.checkpoint
        c=self.s.begin_audit(request_id='begin')
        while not c.complete:c=self.s.advance_audit(c,request_id='advance'+str(len(c.verified)))
        self.assertTrue(self.s.audit_view(c,request_id='view')['verified'])
        self.assertEqual(self.s.anchor.operational_work,op);self.assertGreater(self.s.anchor.audit_work,0)
        self.assertEqual(self.s.checkpoint,cp)
        self.assertEqual(self.s._inner.auditability()['available'],t.LIMIT.audit_work-self.s.anchor.audit_work)
    def test_reservation_exhaustion_never_borrows_audit(self):
        db=sqlite3.connect(self.path/'authority.sqlite')
        db.execute('UPDATE authority SET operational_total=64000000');db.commit();db.close()
        before=files(self.path)
        with self.assertRaises(t.Error):reopen(self.path)
        self.assertEqual(files(self.path),before)
    def test_request_payload_corruption_detected_at_restart(self):
        self.s.apply(*self.h.ops[0],request_id='one',expected_checkpoint=self.s.checkpoint.root)
        db=sqlite3.connect(self.path/'authority.sqlite');db.execute("UPDATE requests SET result=x'01'");db.commit();db.close()
        with self.assertRaises(t.Error):reopen(self.path)
    def test_repeated_recovery_interruptions_remain_charged(self):
        self.s.close()
        for _ in range(2):
            code,out=wait(child(self.path,'recover','during_recovery'));self.assertEqual(code,93,out)
        s=reopen(self.path);self.assertGreaterEqual(s.anchor.operational_work,8000000)
    def test_long_downtime_does_not_reset_original_clock(self):
        s=self.s;s.epoch=time.time()-121
        db=s._connect()
        try:
            db.execute('BEGIN IMMEDIATE');s._save(db,None);db.execute('COMMIT')
        finally:db.close()
        with self.assertRaises(RuntimeError):reopen(self.path)
    def test_corrupt_state_is_not_defaulted(self):
        db=sqlite3.connect(self.path/'authority.sqlite');db.execute("UPDATE authority SET state=x'01'");db.commit();db.close()
        with self.assertRaises(t.Error):reopen(self.path)

if __name__=='__main__':unittest.main()
