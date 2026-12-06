"""D A--Z, real process interruptions and adversarial restoration."""
from dataclasses import replace
from contextlib import closing
from pathlib import Path
import json,os,sqlite3,subprocess,sys,tempfile,unittest
import test_operational_transitions as f
from strategy_factory import operational_persistence_v1 as p

RECOVERY_RESULTS=[]
ROOT=Path(__file__).resolve().parents[1]


class PersistenceAcceptance(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'operational.db';self.req=f.f.cross();self.definition=f.definition(self.req)
        self.store=p.Store(self.path,opt_in=True);self.live=self.store.create(self.definition,self.req.consumer)

    def publish(self,decision=None,identity='request',live=None):
        live=live or self.live
        out=live.publish(decision or f.decision(self.req),identity,expected_head=live.head)
        self.assertEqual(out.status,'committed',out.reason);self.assertTrue(out.durable);return out

    def restore(self,**kw):return self.store.restore(self.definition,self.req.consumer,**kw)
    def sql(self,query,args=()):
        with closing(sqlite3.connect(self.path)) as db, db:return db.execute(query,args).fetchall()
    def error(self,status,call):
        with self.assertRaises(p.PersistenceError) as ctx:call()
        self.assertEqual(ctx.exception.status,status,str(ctx.exception))

    def crash(self,point,expected):
        child=subprocess.run([sys.executable,str(ROOT/'tests/operational_persistence_worker.py'),str(self.path),point],
                             capture_output=True,text=True,timeout=20)
        self.assertEqual(child.returncode,86,child.stderr)
        restored=self.restore();self.assertEqual(restored.sequence,expected)
        self.assertEqual((restored.state.generation,len(restored.events),len(restored.records)),(expected,expected,14*expected))
        RECOVERY_RESULTS.append(dict(point=point,exit_code=child.returncode,recovered_sequence=expected,
                                     phase=restored.state.phase,consumptions=len(restored.events),records=len(restored.records)))
        return restored

    def test_A_initial_state(self):
        restored=self.restore();self.assertEqual(restored.state.phase,'waiting');self.assertEqual(restored.sequence,0)
        self.assertFalse(restored.events);self.assertFalse(restored.records);self.assertEqual(restored.head,self.live.head)

    def test_B_event_frozen_memory(self):
        self.publish();restored=self.restore();self.assertEqual(len(restored.events),1);self.assertEqual(len(restored.records),14)
        self.assertEqual(restored.signals[0].origin.close,11);self.assertEqual(restored.signals[0].origin.high,13)
        self.assertEqual(restored.records,self.live.records)

    def test_C_transition(self):
        out=self.publish();restored=self.restore()
        self.assertEqual(restored.state.phase,'signal');self.assertEqual(restored.receipts[0].identity,out.transition_identity)
        self.assertEqual(restored.state.identity,self.live.state.identity)

    def test_D_normal_reopen(self):
        self.publish();store=p.Store(self.path,opt_in=True);restored=store.restore(self.definition,self.req.consumer)
        self.assertEqual(restored.head,self.live.head);self.assertEqual(restored.events,self.live.events)

    def test_E_interruptions_before_commit(self):
        for point in ('before_begin','prepared','written','before_commit'):
            with self.subTest(point=point):self.crash(point,0)

    def test_F_after_commit_before_response(self):
        restored=self.crash('after_commit',1)
        out=restored.publish(f.decision(self.req),'crash-request',expected_head='lost-ack-head')
        self.assertEqual(out.status,'already_committed');self.assertEqual(restored.sequence,1)

    def test_G_idempotent_restart(self):
        old=self.live.head;out=self.publish();restored=self.restore()
        retry=restored.publish(f.decision(self.req),'request',expected_head=old)
        self.assertEqual(retry.status,'already_committed');self.assertEqual(retry.operation_head,out.head)
        self.assertEqual(len(restored.receipts),1);self.assertEqual(len(restored.events),1)
        self.error('rejected',lambda:restored.publish(f.decision(replace(self.req,consumer=replace(self.req.consumer,rule='changed'))),
                                                       'request',expected_head=restored.head))

    def test_H_H1_M5_after_restore(self):
        rows=[f.f.i.bar(10,11,8,9)]*24+[f.f.i.bar(10,12,9,11)]*24
        ds,_,_,_=f.fixtures.fixture(48,rows=rows)
        expr=f.f.s.temporal('cross_above',f.fixtures.h.ref(tf='H1'),other=f.fixtures.h.c(10,'price','PETR4'),tf='H1')
        req=f.f.request(expr,ds,'2026-01-06T10:00:00Z');later=f.at(req,'2026-01-06T10:05:00Z');d=f.definition(req)
        store=p.Store(Path(self.tmp.name)/'hour.db',opt_in=True);live=store.create(d,req.consumer)
        self.publish(f.decision(req),live=live);restored=store.restore(d,req.consumer)
        out=restored.publish(f.decision(later),'m5',expected_head=restored.head)
        self.assertEqual(out.status,'duplicate');self.assertFalse(out.durable);self.assertEqual(restored.sequence,1)
        self.assertEqual(restored.signals[0].origin.timeframe,'H1')

    def test_I_signal_candle_immutable(self):
        self.publish();r=self.restore();self.assertEqual(r.signals,self.live.signals)
        self.assertEqual((r.signals[0].origin.open,r.signals[0].origin.high,r.signals[0].origin.low,r.signals[0].origin.close),(11,13,10.5,11))

    def test_J_replacement_invalidation(self):
        req,d,seq=f.TransitionsAcceptance().sequence();store=p.Store(Path(self.tmp.name)/'life.db',opt_in=True);live=store.create(d,req.consumer)
        for n,dec in enumerate(seq[:3]):self.publish(dec,'life'+str(n),live)
        restored=store.restore(d,req.consumer);self.assertEqual(restored.state.phase,'invalid')
        self.assertFalse(restored.state.aliases);self.assertEqual(len(restored.records),28)
        self.assertTrue(all(r.status==f.m.Lifecycle.INVALIDATED for r in restored.records))
        self.assertEqual(restored.records,live.records);self.assertEqual(len(restored.events),2)

    def test_K_expiration(self):
        rules=(p.transitions.Rule('record','waiting','signal','cross','capture'),p.transitions.Rule('expire','signal','waiting','tick','expire',
               p.transitions.After(600),trigger_kind='condition',persistent_policy='once_per_decision'))
        d=replace(self.definition,rules=rules);store=p.Store(Path(self.tmp.name)/'expire.db',opt_in=True);live=store.create(d,self.req.consumer)
        self.publish(f.decision(f.at(self.req,'2026-01-05T09:10:00Z')),live=live)
        self.publish(f.decision(f.tick(self.req,self.req.decision),'tick','condition'),'expire',live)
        restored=store.restore(d,self.req.consumer);self.assertEqual(restored.state.phase,'waiting')
        self.assertTrue(all(r.status==f.m.Lifecycle.EXPIRED for r in restored.records));self.assertEqual(len(restored.events),1)

    def test_L_corrupt_record(self):
        self.publish();self.sql("UPDATE op_namespaces SET snapshot=CAST(snapshot||'x' AS BLOB)")
        self.error('rejected',self.restore)

    def test_M_missing_or_tampered_source(self):
        self.publish();payload=self.sql('SELECT payload FROM op_sources')[0][0]
        self.sql('UPDATE op_sources SET payload=?',(payload+b'x',));self.error('rejected',self.restore)
        self.sql('DELETE FROM op_sources');self.error('unavailable',self.restore)

    def test_N_incompatible_version(self):
        self.sql('UPDATE op_meta SET version=?',('future-contract',));self.error('rejected',self.restore)

    def test_O_history_revision(self):
        self.publish();other=replace(self.req.consumer,revision='r2')
        self.error('unavailable',lambda:self.store.restore(self.definition,other))
        changed=f.f.cross((9,11,8,11));d=f.decision(changed)
        out=self.live.publish(d,'revision',expected_head=self.live.head)
        self.assertEqual(out.status,'rejected');self.assertEqual(self.live.sequence,1)

    def test_P_record_order(self):
        self.publish();self.sql('UPDATE op_commits SET seq=2');self.error('rejected',self.restore)

    def test_Q_stale_head_and_session(self):
        stale=self.restore();old=self.live.head;self.publish()
        self.error('conflict',lambda:stale.publish(f.decision(self.req),'other',expected_head=old))
        self.error('conflict',lambda:self.live.publish(f.decision(self.req),'other',expected_head=old))
        self.error('conflict',lambda:self.restore(expected_head=old))

    def test_R_namespace_isolation(self):
        self.publish()
        for changes in (dict(strategy='another'),dict(instance='another'),dict(revision='r2')):
            consumer=replace(self.req.consumer,**changes);live=self.store.create(self.definition,consumer)
            self.assertEqual(live.sequence,0);self.assertNotEqual(live.state.namespace,self.live.state.namespace)
            self.assertEqual(self.store.restore(self.definition,consumer).state.phase,'waiting')
        self.assertEqual(self.restore().sequence,1)

    def test_S_resource_limits(self):
        self.publish()
        for limits in (dict(max_work=1000),dict(max_entries=1000),dict(max_evidence_bytes=1024)):
            store=p.Store(self.path,opt_in=True,**limits)
            self.error('blocked',lambda:store.restore(self.definition,self.req.consumer))

    def test_T_failure_no_partial_publication(self):
        store=p.Store(Path(self.tmp.name)/'limited.db',opt_in=True,max_work=100000);live=store.create(self.definition,self.req.consumer)
        old=(live.head,live.state,live.records)
        self.error('blocked',lambda:live.publish(f.decision(self.req),'limited',expected_head=live.head))
        self.assertEqual((live.head,live.state,live.records),old)
        restored=store.restore(self.definition,self.req.consumer);self.assertEqual(restored.sequence,0)
        with closing(sqlite3.connect(store.path)) as db, db:self.assertEqual(db.execute('SELECT count(*) FROM op_sources').fetchone()[0],0)

    def test_U_deterministic_replay(self):
        self.publish();one=self.restore();two=self.restore();reference=f.engine(self.req);reference.step(f.decision(self.req))
        self.assertEqual(one.receipts,two.receipts);self.assertEqual(one.state,reference.state)
        self.assertEqual(one.events,reference.events);self.assertEqual(one.records,reference.records)

    def test_V_future_extension(self):
        req=f.f.cross((9,11));future=f.at(f.f.cross((9,11,9,11)),req.decision);d=f.definition(req)
        store=p.Store(Path(self.tmp.name)/'prefix.db',opt_in=True);live=store.create(d,req.consumer)
        out=self.publish(f.decision(req),live=live);restored=store.restore(d,req.consumer)
        retry=restored.publish(f.decision(future),'request',expected_head=restored.head)
        self.assertEqual(retry.status,'already_committed');self.assertEqual(retry.head,out.head)
        other=p.Store(Path(self.tmp.name)/'extended.db',opt_in=True).create(d,req.consumer)
        self.assertEqual(self.publish(f.decision(future),live=other).head,out.head)

    def test_W_unselected_candidates_retained(self):
        req,other,d=f.TransitionsAcceptance().simultaneous();store=p.Store(Path(self.tmp.name)/'priority.db',opt_in=True);live=store.create(d,req.consumer)
        dec=p.transitions.Decision(req.decision,(p.transitions.Input('a',f.m.Capture(req)),p.transitions.Input('b',f.m.Capture(other))))
        self.publish(dec,live=live);restored=store.restore(d,req.consumer)
        material=json.loads(restored.receipts[0].material);self.assertEqual(len(material['inputs']),2)
        self.assertEqual(restored.receipts[0].rule,'buy');self.assertEqual(len(restored.events),1)
        with closing(sqlite3.connect(store.path)) as db, db:
            ns=restored.state.namespace;raw=db.execute('SELECT decision FROM op_commits').fetchone()[0]
            codec=p.Codec(p.Cost(store.limits),lambda i:store._source(db,ns,i))
            original=codec.thaw(p._parse(raw,codec.cost));self.assertEqual(len(original.inputs),2)
            self.assertIsNotNone(original.inputs[1].capture.request.evaluation.snapshot)
            self.assertEqual(len(original.inputs[1].capture.request.dataset.source.audit['records']),20)

    def test_X_concurrent_writer(self):
        child=subprocess.Popen([sys.executable,str(ROOT/'tests/operational_persistence_worker.py'),str(self.path),'before_commit','pause'],
                               stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            # communicate through a bounded reader, so a broken child cannot hang the suite.
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                ready=pool.submit(child.stdout.readline)
                try:self.assertEqual(ready.result(timeout=20).strip(),'READY')
                except BaseException:child.kill();raise
            self.error('conflict',lambda:self.live.publish(f.decision(self.req),'competing',expected_head=self.live.head))
        finally:
            child.kill();child.communicate(timeout=20)
        self.assertEqual(self.restore().sequence,0)
        self.publish();self.assertEqual(self.restore().sequence,1)

    def test_Y_structural_integrity_not_semantic_verification(self):
        self.publish()
        with closing(sqlite3.connect(self.path)) as db, db:
            ns,config_sha,initial=db.execute('SELECT ns,config_sha,initial FROM op_namespaces').fetchone()
            row=db.execute('SELECT seq,request_id,identity,previous,head,decision,decision_sha,snapshot_sha,transition_id,integrity FROM op_commits').fetchone()
            index,rid,identity,old,head,raw,_,post,transition,_=row;cost=p.Cost(self.store.limits)
            codec=p.Codec(cost,lambda i:self.store._source(db,ns,i));decision=codec.thaw(p._parse(raw,cost))
            inp=decision.inputs[0];req=inp.capture.request
            bad=replace(req,evaluation=replace(req.evaluation,value=False))
            decision=replace(decision,inputs=(replace(inp,capture=replace(inp.capture,request=bad)),))
            node=json.loads(raw)
            def alter(value):
                if type(value) is list:
                    if len(value)==3 and value[0]=='record' and value[1]==p.events.Evaluation.__module__+'.Evaluation':
                        for pair in value[2]:
                            if pair[0]=='value':pair[1]=['atom',False]
                    else:
                        for child in value:alter(child)
            alter(node);body=p._dump(node,cost);identity=p._signature(decision,cost)
            head=p._head(ns,index,old,identity,post,transition)
            chain=p._integrity(p.events.digest((p.VERSION,config_sha,initial)),ns,index,rid,identity,old,head,p._hash(body),post,transition)
            db.execute('UPDATE op_commits SET identity=?,head=?,decision=?,decision_sha=?,integrity=?',(identity,head,body,p._hash(body),chain))
            db.execute('UPDATE op_namespaces SET head=?,integrity=?',(head,chain))
        structural=self.store.inspect(self.definition,self.req.consumer)
        self.assertFalse(structural.semantically_verified);self.assertFalse(hasattr(structural,'state'))
        self.error('rejected',self.restore)

    def test_Z_complete_integrated_sequence(self):
        req,d,seq=f.TransitionsAcceptance().sequence();store=p.Store(Path(self.tmp.name)/'integrated.db',opt_in=True);live=store.create(d,req.consumer)
        self.assertEqual(live.state.phase,'waiting')
        child=subprocess.run([sys.executable,str(ROOT/'tests/operational_persistence_worker.py'),str(store.path),
                              'after_commit','run','sequence'],capture_output=True,text=True,timeout=20)
        self.assertEqual(child.returncode,86,child.stderr)
        live=store.restore(d,req.consumer);out=live.publish(seq[0],'first',expected_head=live.head)
        self.assertEqual(out.status,'already_committed')
        for n,dec in enumerate(seq[1:]):self.publish(dec,'next'+str(n),live)
        restored=store.restore(d,req.consumer)
        self.assertEqual((restored.state.phase,restored.sequence,len(restored.events),len(restored.records)),('waiting',4,2,28))
        self.assertEqual(restored.receipts,live.receipts);self.assertFalse(restored.state.aliases)
        self.assertEqual([r.rule for r in restored.receipts],['record','replace','invalidate','reset'])
        RECOVERY_RESULTS.append(dict(point='integrated_after_commit',exit_code=86,recovered_sequence=restored.sequence,
                                     phase=restored.state.phase,consumptions=len(restored.events),records=len(restored.records)))

    def test_AA_interrupt_open_and_restore(self):
        self.publish()
        for point in ('opening','restoring'):self.crash(point,1)

    def test_AB_schema_trigger_rejected(self):
        self.sql('CREATE TRIGGER unexpected AFTER INSERT ON op_commits BEGIN DELETE FROM op_sources; END')
        self.error('rejected',self.restore)

    def test_AC_opt_in_and_no_missing_defaults(self):
        with self.assertRaises(ValueError):p.Store(self.path)
        store=p.Store(Path(self.tmp.name)/'absent.db',opt_in=True)
        self.error('unavailable',lambda:store.restore(self.definition,self.req.consumer));self.assertFalse(store.path.exists())
        self.error('conflict',lambda:self.store.create(self.definition,self.req.consumer))

    def test_AD_changed_parameters_separate_namespace(self):
        d=replace(self.definition,parameters=(('threshold',f.m.Literal(10,'price','PETR4')),));self.assertNotEqual(d.identity,self.definition.identity)
        self.error('unavailable',lambda:self.store.restore(d,self.req.consumer))

    def test_AE_invalid_payload_no_partial_commit(self):
        old=self.live.head;bad=replace(self.req,evaluation=None)
        self.error('rejected',lambda:self.live.publish(f.decision(bad),'bad',expected_head=old))
        self.assertEqual(self.restore().head,old);self.assertEqual(self.sql('SELECT count(*) FROM op_commits')[0][0],0)

    def test_AF_no_implicit_quotas_enlargement(self):
        with self.assertRaises(AttributeError):self.store.limits=(256,4000000,100000,1048576)
        for limits in (dict(max_work=2000001),dict(max_entries=100001),dict(max_evidence_bytes=1048577)):
            with self.assertRaises(ValueError):p.Store(self.path,opt_in=True,**limits)

    def test_AG_precommit_exception_rolls_back(self):
        class Failing(p.Store):
            def _checkpoint(self,point):
                if point=='written':raise InterruptedError('injected write interruption')
        live=Failing(self.path,opt_in=True).restore(self.definition,self.req.consumer);old=live.head
        self.error('rejected',lambda:live.publish(f.decision(self.req),'failed',expected_head=old))
        self.assertEqual(live.head,old);self.assertEqual(self.restore().sequence,0)
        self.assertEqual(self.sql('SELECT count(*) FROM op_sources')[0][0],0)

    def test_AH_uncertain_ack_requires_verified_restore(self):
        class Failing(p.Store):
            def _checkpoint(self,point):
                if point=='after_commit':raise InterruptedError('lost response')
        live=Failing(self.path,opt_in=True).restore(self.definition,self.req.consumer);old=live.head
        self.error('uncertain',lambda:live.publish(f.decision(self.req),'ack',expected_head=old))
        self.error('unavailable',lambda:live.state)
        restored=self.restore();self.assertEqual(restored.sequence,1)
        self.assertEqual(restored.publish(f.decision(self.req),'ack',expected_head=old).status,'already_committed')

    def test_AI_unknown_type_and_duplicate_json_keys(self):
        cost=p.Cost(self.store.limits);codec=p.Codec(cost)
        self.error('rejected',lambda:codec.thaw(['record','os.system',[]]))
        self.error('rejected',lambda:p._parse(b'{"a":1,"a":2}',cost))
        self.error('blocked',lambda:codec.thaw(['atom',2**300]))

    def test_AJ_snapshot_watermark_forgery(self):
        self.publish();raw=self.sql('SELECT snapshot FROM op_namespaces')[0][0]
        state=json.loads(raw);state['watermarks']=[];cost=p.Cost(self.store.limits);body=p._dump(state,cost);post=p._hash(body)
        with closing(sqlite3.connect(self.path)) as db, db:
            ns,config_sha,initial=db.execute('SELECT ns,config_sha,initial FROM op_namespaces').fetchone()
            seq,rid,identity,old,transition,decision_sha=db.execute('SELECT seq,request_id,identity,previous,transition_id,decision_sha FROM op_commits').fetchone()
            head=p._head(ns,seq,old,identity,post,transition)
            chain=p._integrity(p.events.digest((p.VERSION,config_sha,initial)),ns,seq,rid,identity,old,head,decision_sha,post,transition)
            db.execute('UPDATE op_commits SET head=?,snapshot_sha=?,integrity=?',(head,post,chain))
            db.execute('UPDATE op_namespaces SET snapshot=?,snapshot_sha=?,head=?,integrity=?',(body,post,head,chain))
        self.assertFalse(self.store.inspect(self.definition,self.req.consumer).semantically_verified)
        self.error('rejected',self.restore)

    def test_AK_retained_source_storage_limit(self):
        self.publish();store=p.Store(self.path,opt_in=True,max_evidence_bytes=60000)
        self.error('blocked',lambda:store.restore(self.definition,self.req.consumer))
        self.assertEqual(self.restore().sequence,1)

    def test_AL_orphan_evidence_rejected(self):
        self.publish();raw=b'{"not":"committed"}'
        self.sql('INSERT INTO op_sources VALUES(?,?,?)',(self.live.state.namespace,p._hash(raw),raw))
        self.error('rejected',self.restore)

    def test_AM_typed_observation_and_parameters(self):
        observation=f.b.observation(self.req,f.fixtures.h.ref())
        capture=f.m.Capture(self.req,(f.m.Observation('HistoricalPrice',observation),))
        decision=p.transitions.Decision(self.req.decision,(p.transitions.Input('cross',capture),))
        d=replace(self.definition,parameters=(('threshold',f.m.Literal(10,'price','PETR4')),))
        store=p.Store(Path(self.tmp.name)/'typed.db',opt_in=True);live=store.create(d,self.req.consumer)
        self.publish(decision,live=live);restored=store.restore(d,self.req.consumer)
        self.assertEqual(restored.records,live.records);self.assertEqual(len(restored.records),15)
        observed=next(r for r in restored.records if r.key.name=='HistoricalPrice')
        self.assertEqual(observed.data.value,11)

    def test_AN_native_duplicate_new_request_after_restore(self):
        self.publish();restored=self.restore();before=(restored.head,restored.records,restored.receipts)
        out=restored.publish(f.decision(self.req),'new_request_same_event',expected_head=restored.head)
        self.assertEqual(out.status,'duplicate');self.assertFalse(out.durable)
        self.assertEqual((restored.head,restored.records,restored.receipts),before)
        self.assertEqual(self.sql('SELECT count(*) FROM op_commits')[0][0],1)


if __name__=='__main__':unittest.main()
