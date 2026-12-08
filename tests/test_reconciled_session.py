"""G/F.3 atomic derived positions, restart and ten frozen financial scenarios."""
from dataclasses import replace
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import patch
import hashlib,os,sqlite3,subprocess,sys,tempfile,time,unittest
from strategy_factory import reconciled_session_v1 as r
from strategy_factory import account_reconciliation_v1 as g
from test_pending_incremental import scenario
from test_profiled_operations import fundamental
from measure_operational_evidence import retained_python_bytes
import test_market_simulation as market
import test_order_validity as e
from test_account_reconciliation import account

ROOT=Path(__file__).resolve().parents[1]
KW=dict(experiment='G-test',profile=g.a.v.profiles.BALANCED,resources=g.t.LIMIT,opt_in=True)
EQUIVALENCE=[];RECOVERY=[];RESOURCES=[]

def routes_for(ac,result,consumed=(),*,model='netting'):
    known={key for key,_ in consumed};routes=[]
    for state in getattr(result,'states',()):
        for fill in state.fills:
            if (fill.source,fill.identity) not in known:
                routes.append(g.Route(ac.identity,state.intent,fill.source,fill.identity,'net','','entry-'+state.intent))
    return tuple(routes)

def market_case():
    _,cmd,tape,src,ins=market.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:market.quote(i,ask_quantity='15'))
    hot=g.a.w.Model(src,profile=KW['profile'],opt_in=True,market=True);want=hot.run(cmd,tape)
    return src,cmd,tape,ins,want

def exercise(name,src,ops,expected,market=False):
    ac=account()
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'g';s=r.Session.create(src,path,account=ac,market=market,**KW);rows=[]
        for index,(op,want) in enumerate(zip(ops,expected)):
            cp=s.checkpoint;anchor=s.anchor;prior=s.projection;work=s.cumulative_work;s.close()
            started=time.perf_counter();s=r.Session.open(path,account=ac,trusted_anchor=anchor,**KW);resume_seconds=time.perf_counter()-started
            assert s.projection==prior and s.cumulative_work>work
            routes=routes_for(ac,want,s.projection.consumed)
            started=time.perf_counter();result=s.apply(*op,request_id='op'+str(index),expected_checkpoint=cp.root,routes=routes)
            assert replace(result,cost=())==replace(want,cost=()),(name,result.status,result.reason)
            rows.append(dict(ordinal=s.checkpoint.ordinal,publication_seconds=time.perf_counter()-started,resume_seconds=resume_seconds,
                             combined_work=s.cumulative_work,persistence=s.last_persistence_cost,projection=s.projection.root))
        projection=s.projection;head=s.checkpoint;prior_head=cp.root;anchor=s.anchor;s.close()
        s=r.Session.open(path,account=ac,trusted_anchor=anchor,**KW)
        assert s.apply(*ops[-1],request_id='op'+str(len(ops)-1),expected_checkpoint=prior_head,routes=routes)==result
        assert s.checkpoint==head and s.projection==projection
        operational=s.anchor.operational_work
        independent=s.audit_reconciliation(request_id='G-audit');assert independent['verified']
        assert not s.reconcile(g.Report.from_projection(projection),request_id='reconcile')
        assert s.anchor.operational_work==operational
        cursor=s.begin_audit(request_id='F-begin')
        if not cursor.complete:cursor=s.advance_audit(cursor,request_id='F-advance1')
        anchor=s.anchor;s.close();s=r.Session.open(path,account=ac,trusted_anchor=anchor,**KW)
        assert s._inner.store.audit_cursor==cursor and s.projection==projection
        while not cursor.complete:cursor=s.advance_audit(cursor,request_id='F-advance'+str(len(cursor.verified)))
        audited=s.audit_view(cursor,request_id='F-audit-view');assert audited['verified'] and audited['pending']==0
        full=g.a.w.replay(src,tuple(ops),expected=tuple(expected),admission=s._inner.admission,opt_in=True)
        assert full['verified'] and full['states']==audited['states'] and full['pools']==audited['pools']
        EQUIVALENCE.append(dict(name=name,financial_results_exact=True,full_financial_replay=True,independent_G_replay=True,
                               cursor_restart=True,duplicate_no_effect=True,points=rows,projection=g.events.plain(projection),
                               physical_bytes=g.t.physical(path),resident_python_bytes=retained_python_bytes(s),
                               operational_work=s.anchor.operational_work,audit_work=s.anchor.audit_work,combined_work=s.cumulative_work))

class FinancialEquivalence(unittest.TestCase):
    def test_five_reference(self):
        for kind,count,fill,mixed in (('limit',2,'IOC',False),('stop',1,'FOK',True)):
            _,src,_,ops,expected=scenario(kind,count,fill,mixed)
            exercise('two_limit_IOC' if kind=='limit' else 'market_buy_stop',src,ops,expected)
        src,cmd,tape,_,want=market_case();exercise('two_market_IOC',src,((cmd,tape),),(want,),market=True)
        for simple in (True,False):
            _,src,ops,expected,_=fundamental(simple=simple)
            exercise('E1_joint_cancel' if simple else 'E2_rejection_retry',src,ops,expected)
    def test_five_functional(self):
        cases=[]
        h=e.setup('limit');h.cancel('propose_cancel');h.fill(1,bid='8.95',ask='9');h.cancel('cancel_confirmed',1);cases.append(('fill_during_cancel',h))
        h=e.setup('limit');h.request(price_role='limit',expression=g.a.q.d.memory.Literal('9.5','price','PETR4'));h.confirm();cases.append(('price_revision',h))
        h=e.setup('limit');h.request(quantity='12');h.confirm();cases.append(('quantity_revision',h))
        h=e.setup(valid='candles');h.step(h.cmd('expire',seconds=300),'controlled');cases.append(('candle_expiry',h))
        h=e.single_of_two();h.cancel('propose_cancel');h.cancel('cancel_confirmed');h.step(e.replacement(h),'admitted');cases.append(('replacement',h))
        for name,h in cases:exercise(name,h.src,tuple(h.ops),tuple(h.results))

def files(path):return {p.relative_to(path).as_posix():p.read_bytes() for p in path.rglob('*') if p.is_file()}

class Persistence(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'g';self.ac=account()
        self.src,self.cmd,self.tape,self.ins,self.want=market_case()
        self.s=r.Session.create(self.src,self.path,account=self.ac,market=True,**KW)
    def apply(self,**changes):
        args=dict(request_id='fill',expected_checkpoint=self.s.checkpoint.root,routes=routes_for(self.ac,self.want))
        args.update(changes);return self.s.apply(self.cmd,self.tape,**args)
    def test_14_reconciliation_after_restart(self):
        self.apply();projection=self.s.projection;anchor=self.s.anchor;work=self.s.cumulative_work;self.s.close()
        s=r.Session.open(self.path,account=self.ac,trusted_anchor=anchor,**KW)
        self.assertEqual(s.projection,projection);self.assertGreater(s.cumulative_work,work)
        self.assertEqual(s.reconcile(g.Report.from_projection(projection),request_id='reconcile'),())
        self.assertTrue(s.audit_reconciliation(request_id='audit')['verified'])
        RECOVERY.append(dict(name='14_restart_reconcile',projection=projection.root,identities_preserved=True,work_before=work,work_after=s.cumulative_work,independently_audited=True))
    def test_missing_route_rolls_back_financial_and_derived_together(self):
        cp=self.s.checkpoint;projection=self.s.projection
        with self.assertRaises(g.Error) as error:self.apply(routes=())
        self.assertIsInstance(error.exception.diagnostic,g.Diagnostic)
        s=r.Session.open(self.path,account=self.ac,**KW)
        self.assertEqual(s.checkpoint,cp);self.assertEqual(s.projection,projection);self.assertTrue(s.orphans()['orphans'])
        self.assertGreaterEqual(s.anchor.operational_work,4000000)
        s.apply(self.cmd,self.tape,request_id='fill',expected_checkpoint=cp.root,routes=routes_for(self.ac,self.want))
        self.assertEqual(s.projection.exposure('PETR4').net,15)
    def test_typed_report_divergence_is_inconclusive_without_correction(self):
        self.apply();before=self.s.projection;report=g.Report.from_projection(before)
        report=replace(report,deals=())
        diagnostics=self.s.reconcile(report,request_id='divergence')
        self.assertEqual(diagnostics[0].code,'deal_mismatch');self.assertEqual(self.s.projection,before)
        self.assertTrue(self.s.reconciliation_required)
        anchor=self.s.anchor;self.s.close();s=r.Session.open(self.path,account=self.ac,trusted_anchor=anchor,**KW)
        self.assertTrue(s.reconciliation_required);self.assertEqual(s.projection,before)
        self.assertEqual(s.reconcile(g.Report.from_projection(before),request_id='still-unresolved')[0].code,'unresolved_prior_reconciliation')
        with self.assertRaisesRegex(g.Error,'unresolved'):s.apply(self.cmd,self.tape,request_id='new',expected_checkpoint=s.checkpoint.root,routes=())
    def test_account_model_revision_and_F3_open_incompatible(self):
        for ac in (account(name='other'),account('hedging'),replace(self.ac,revision='r2')):
            with self.assertRaises(ValueError):r.Session.open(self.path,account=ac,**KW)
        with self.assertRaises(ValueError):g.t.Session.open(self.path,**KW)
        with self.assertRaises(ValueError):g.t.Session.open(self.path,**dict(KW,experiment=self.s.experiment))
    def test_read_only_helpers_before_filesystem_effects(self):
        self.apply();before=files(self.path);s=r.Session.open(self.path,account=self.ac,read_only=True,**KW)
        for call in (lambda:s.apply(self.cmd,self.tape,request_id='x',expected_checkpoint=s.checkpoint.root),lambda:s._save(None,None),lambda:s.reconcile(g.Report.from_projection(s.projection),request_id='x')):
            with self.assertRaises(ValueError):call()
        self.assertEqual(files(self.path),before)
    def test_tampered_G_envelope_or_checkpoint_rejected(self):
        self.apply();key=self.s._inner.store.datasets[r.MARKER];ref=self.s._inner.store.locators[key][1]
        path=next(self.s._inner.store.archive.folder(ref).glob('*.seg'));raw=path.read_bytes();path.write_bytes(b'X'+raw[1:])
        with self.assertRaises(ValueError):r.Session.open(self.path,account=self.ac,**KW)
        path.write_bytes(raw);s=r.Session.open(self.path,account=self.ac,**KW);self.assertEqual(s.projection.exposure('PETR4').net,15)
    def test_rehashed_false_projection_rejected_by_semantic_reconstruction(self):
        self.apply();s=self.s;bad=replace(s.projection,positions=(replace(s.projection.positions[0],quantity=D(99)),))
        db=s._connect()
        try:
            db.execute('BEGIN IMMEDIATE');meter=s._inner._meter()
            raw=r.encode((g.VERSION,s.account,s.checkpoint.root,s._routes,bad),meter)
            key=s._inner.store.put('source',raw,meter);s._inner.store.datasets[r.MARKER]=key
            s.op_extra+=meter.work;s._inner.store.release()
            # Adversarial storage rewrite bypasses the G API; all envelope hashes
            # and the F.3 snapshot digest remain coherent.
            g.t.Session._save(s,db,None);db.execute('COMMIT')
        finally:db.close()
        with self.assertRaisesRegex(g.Error,'diverges'):r.Session.open(self.path,account=self.ac,**KW)
    def test_real_process_before_and_after_commit(self):
        self.s.close()
        for point in ('after_prepare','before_response'):
            import shutil
            path=Path(self.tmp.name)/point;shutil.copytree(self.path,path)
            child=subprocess.run([sys.executable,str(ROOT/'tests/reconciled_worker.py'),str(path),point],cwd=ROOT,
                                 env=dict(os.environ,PYTHONPATH=str(ROOT)+os.pathsep+str(ROOT/'tests')),capture_output=True,timeout=30)
            self.assertEqual(child.returncode,93,child.stderr.decode(errors='replace'))
            s=r.Session.open(path,account=self.ac,**KW);committed=point=='before_response'
            self.assertEqual(s.checkpoint.ordinal,1 if committed else 0)
            self.assertEqual(len(s.projection.deals),2 if committed else 0)
            cp=self.s.checkpoint
            s.apply(self.cmd,self.tape,request_id='fill',expected_checkpoint=cp.root,routes=routes_for(self.ac,self.want))
            self.assertEqual(s.projection.exposure('PETR4').net,15)
            self.assertTrue(s.audit_reconciliation(request_id='audit')['verified'])
            RECOVERY.append(dict(name=point,exit_code=child.returncode,committed=committed,net='15',no_duplicate=True,projection=s.projection.root))
    def test_capacity_guard_counts_G_residency_and_preserves_head(self):
        cp=self.s.checkpoint
        original=self.s._inner._meter
        def low(*args):
            meter=original(*args);meter.metadata_records=1024;meter._check();return meter
        with patch.object(self.s._inner,'_meter',side_effect=low),self.assertRaises(ValueError):self.s._save(None,None)
        self.assertEqual(self.s.checkpoint,cp)
    def test_hedging_persisted_specific_position(self):
        ac=account('hedging');path=Path(self.tmp.name)/'hedge';s=r.Session.create(self.src,path,account=ac,market=True,**KW)
        routes=[]
        for state in self.want.states:
            i=next(i for i in self.ins if i.identity==state.intent);pid=g.position_id(ac,i.metadata,i.identity)
            for fill in state.fills:routes.append(g.Route(ac.identity,i.identity,fill.source,fill.identity,'open',pid,'entry'))
        s.apply(self.cmd,self.tape,request_id='hedge',expected_checkpoint=s.checkpoint.root,routes=tuple(routes))
        p=s.projection;self.assertEqual(len(p.positions),2);anchor=s.anchor;s.close()
        s=r.Session.open(path,account=ac,trusted_anchor=anchor,**KW);self.assertEqual(s.projection,p);self.assertTrue(s.audit_reconciliation(request_id='audit')['verified'])
    def test_persisted_netting_reversal(self):
        from test_account_reconciliation import fixture
        source,_,_,ins,_,_=fixture([('buy','10',[('10','10')]),('sell','15',[('15','10')])])
        cmd=market.request(ins[:1],key='long',fill='IOC',priorities=(100,));tape=market.tape(ins[0],(market.quote(ins[0],ask_quantity='20',bid_quantity='20'),))
        second=market.request(ins[1:],key='reverse',fill='IOC',priorities=(100,),as_of=2000,sequence=2,submitted=1001)
        tape2=market.tape(ins[0],tape.rows+(market.quote(ins[0],2000,ask_quantity='20',bid_quantity='20'),),until=2000)
        hot=g.a.w.Model(source,profile=KW['profile'],opt_in=True,market=True);want=hot.run(cmd,tape);want2=hot.run(second,tape2)
        self.assertEqual((want.status,want2.status),('simulated','simulated'));ac=account();pid=g.position_id(ac,ins[0].metadata)
        buy=want.states[0].fills[0];sell=next(st for st in want2.states if st.intent==ins[1].identity).fills[0]
        first_route=g.Route(ac.identity,ins[0].identity,buy.source,buy.identity,'net',pid,'long')
        second_route=g.Route(ac.identity,ins[1].identity,sell.source,sell.identity,'net',pid,'short',((g.leg_id(ac,ins[0].metadata,pid,'long'),D('10')),))
        path=Path(self.tmp.name)/'reverse';s=r.Session.create(source,path,account=ac,market=True,**KW)
        s.apply(cmd,tape,request_id='long',expected_checkpoint=s.checkpoint.root,routes=(first_route,))
        s.apply(second,tape2,request_id='reverse',expected_checkpoint=s.checkpoint.root,routes=(second_route,));p=s.projection
        self.assertEqual(p.positions[0].quantity,-5);self.assertEqual(p.positions[0].average,g.Ratio(10,1))
        self.assertEqual((p.deals[-1].closed,p.deals[-1].opened),(10,5));anchor=s.anchor;s.close()
        s=r.Session.open(path,account=ac,trusted_anchor=anchor,**KW);self.assertEqual(s.projection,p);self.assertTrue(s.audit_reconciliation(request_id='audit')['verified'])
    def test_persisted_hedge_specific_partial_close(self):
        from test_account_reconciliation import fixture
        source,_,_,ins,_,_=fixture([('buy','10',[('10','10')]),('buy','5',[('5','10')]),('sell','4',[('4','10')])])
        ac=account('hedging');pid1=g.position_id(ac,ins[0].metadata,'p1');pid2=g.position_id(ac,ins[1].metadata,'p2')
        cmd1=market.request(ins[:2],key='open',fill='IOC',priorities=(100,99))
        tape1=market.tape(ins[0],(market.quote(ins[0],ask_quantity='20',bid_quantity='20'),))
        cmd2=market.request(ins[2:],key='close',fill='IOC',priorities=(100,),as_of=2000,sequence=2,submitted=1001)
        tape2=market.tape(ins[0],tape1.rows+(market.quote(ins[0],2000,ask_quantity='20',bid_quantity='20'),),until=2000)
        hot=g.a.w.Model(source,profile=KW['profile'],opt_in=True,market=True);want1=hot.run(cmd1,tape1);want2=hot.run(cmd2,tape2)
        self.assertEqual((want1.status,want2.status),('simulated','simulated'))
        path=Path(self.tmp.name)/'specific';s=r.Session.create(source,path,account=ac,market=True,**KW)
        routes=[]
        for state in want1.states:
            pid=pid1 if state.intent==ins[0].identity else pid2
            for fill in state.fills:routes.append(g.Route(ac.identity,state.intent,fill.source,fill.identity,'open',pid,'entry'))
        s.apply(cmd1,tape1,request_id='open',expected_checkpoint=s.checkpoint.root,routes=tuple(routes))
        state=next(x for x in want2.states if x.intent==ins[2].identity);fill=state.fills[0]
        close=g.Route(ac.identity,state.intent,fill.source,fill.identity,'close',pid1,'',((g.leg_id(ac,ins[0].metadata,pid1,'entry'),D('4')),))
        s.apply(cmd2,tape2,request_id='close',expected_checkpoint=s.checkpoint.root,routes=(close,));p=s.projection
        self.assertEqual([(x.identity,x.quantity) for x in p.positions],[(pid1,6),(pid2,5)])
        anchor=s.anchor;s.close();s=r.Session.open(path,account=ac,trusted_anchor=anchor,**KW)
        self.assertEqual(s.projection,p);self.assertTrue(s.audit_reconciliation(request_id='audit')['verified'])

if __name__=='__main__':unittest.main()
