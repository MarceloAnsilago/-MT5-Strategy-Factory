"""E.6 semantic oracles, cold lifecycle, authenticated indices and fault isolation."""
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import gc,json,shutil,tempfile,unittest
from strategy_factory import operational_archive_v1 as z
from test_pending_incremental import setup,scenario,p
from test_profiled_operations import fundamental
import test_order_validity as e5
from measure_operational_evidence import retained_python_bytes

EVIDENCE=[]


def cold_case(source,operations,expected,*,market=False,profile=z.v.profiles.BALANCED,name='unnamed'):
    with tempfile.TemporaryDirectory() as tmp:
        cold=z.Session(source,Path(tmp)/'archive',profile=profile,market=market,opt_in=True)
        rows=[]
        for op,old in zip(operations,expected):
            result=cold.apply(*op)
            assert replace(result,cost=())==replace(old,cost=()),(result.status,result.reason,old.status)
            rows.append(cold.last_cost)
        gc.collect();assert cold._last_model() is None
        audit=cold.audit();assert audit['verified']
        index=cold.index()
        # Resolve at least one representative in each populated category.
        for category in z.CATEGORIES:
            key=next((r[1] for r in index if r[0]==category),None)
            if key is not None:assert cold.lookup(category,key) is not None
        EVIDENCE.append(dict(name=name,operations=rows,work=cold.cumulative_work,audit_work=audit['work'],
            audit_cost=audit['cost'],verification_work=cold.verification_work,
            current_states=z.events.plain(cold.states),physical_archive=cold.archive.physical_bytes(),
            hot_python_bytes=retained_python_bytes(cold),index_rows=len(index),
            categories=sorted({r[0] for r in index}),released=True,semantic_replay=True,
            root=cold._head.reference.root))
        return audit['states'],audit['pools']


class ArchiveSemanticTests(unittest.TestCase):
    def test_five_reference_scenarios(self):
        for kind,count,fill,mixed in (('limit',2,'IOC',False),('stop',1,'FOK',True)):
            hot,source,_,ops,expected=scenario(kind,count,fill,mixed)
            states,pools=cold_case(source,ops,expected,name='two_limit_IOC' if kind=='limit' else 'market_buy_stop')
            self.assertEqual(states,hot.states);self.assertEqual(pools,hot.pools)
        import test_market_simulation as f
        _,cmd,tape,source,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
        hot=z.w.Model(source,profile=z.v.profiles.BALANCED,opt_in=True,market=True);r=hot.run(cmd,tape)
        self.assertEqual(cold_case(source,((cmd,tape),),(r,),market=True,name='two_market_IOC')[0],hot.states)
        for simple in (True,False):
            hot,source,ops,expected,_=fundamental(simple=simple)
            self.assertEqual(cold_case(source,ops,expected,name='E1_joint_cancel' if simple else 'E2_rejection_retry_confirm')[0],hot.states)

    def test_six_functional_scenarios(self):
        cases=[]
        h=e5.setup(valid='candles');h.step(h.cmd('expire',seconds=300),'controlled');cases.append(h)
        h=e5.setup('limit');h.cancel('propose_cancel');h.fill(1,bid='8.95',ask='9');h.cancel('cancel_confirmed',1);cases.append(h)
        h=e5.setup('limit');h.request(price_role='limit',expression=z.w.d.memory.Literal('9.5','price','PETR4'));h.confirm();cases.append(h)
        h=e5.setup('limit');h.request(quantity='12');h.confirm();cases.append(h)
        h=e5.single_of_two();h.cancel('propose_cancel');h.cancel('cancel_confirmed');h.step(e5.replacement(h),'admitted');cases.append(h)
        h=e5.setup(count=2,valid='until',independent=True);h.step(h.cmd('expire',seconds=2),'controlled');cases.append(h)
        for name,h in zip(('candles_expiry','fill_during_cancel','price_revision','quantity_revision','replacement','independent_validities'),cases):
            self.assertEqual(cold_case(h.src,tuple(h.ops),tuple(h.results),name=name)[0],h.m.states)

    def test_reference_profile_preserved(self):
        _,ad,t,source,_=setup()
        hot=z.v.Model(source,profile=z.v.profiles.REFERENCE,opt_in=True);r=hot.admit(ad,t)
        self.assertEqual(cold_case(source,((ad,t),),(r,),profile=z.v.profiles.REFERENCE,name='historical_reference_admission')[0],hot.states)

    def test_hot_release_and_no_runtime_change(self):
        _,ad,t,source,_=setup()
        hot=z.w.Model(source,profile=z.v.profiles.BALANCED,opt_in=True);hot.admit(ad,t)
        with tempfile.TemporaryDirectory() as tmp:
            cold=z.Session(source,Path(tmp)/'archive',profile=z.v.profiles.BALANCED,opt_in=True)
            cold.admit(ad,t);gc.collect()
            self.assertIsNone(cold._last_model())
            self.assertLess(retained_python_bytes(cold),retained_python_bytes(hot))
            self.assertFalse(hasattr(cold,'_owner'));self.assertEqual(hot.profile.limits,(1024,4000000,200000,4194304,64000000))

    def test_standalone_audit_is_not_operational_resume(self):
        _,ad,t,source,_=setup()
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'archive'
            cold=z.Session(source,directory,profile=z.v.profiles.BALANCED,opt_in=True);cold.admit(ad,t)
            anchor=cold._head.reference;states=cold.states
            del cold;gc.collect()
            result=z.audit_archive(directory,anchor,profile=z.v.profiles.BALANCED,opt_in=True)
            self.assertTrue(result['verified']);self.assertEqual(result['states'],states);self.assertFalse(result['operational_resume'])
            reader=z.Archive.open(directory,anchor.scope,opt_in=True)
            with self.assertRaises(z.ArchiveError):reader.prepare(anchor,None,[],z.Meter(z.v.profiles.BALANCED,4000000,reader.physical_bytes(),0,0))
            with self.assertRaises(z.ArchiveError):z.audit_archive(directory,anchor,profile=z.v.profiles.REFERENCE,opt_in=True)


class ArchiveFaultTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.h=e5.setup('limit');self.h.fill(1,bid='8.95',ask='9');self.h.cancel('propose_cancel',1)
        self.cold=z.Session(self.h.src,Path(self.tmp.name)/'archive',profile=z.v.profiles.BALANCED,opt_in=True)
        for op in self.h.ops:self.cold.apply(*op)
    def test_write_seal_index_publish_failures(self):
        prefix=tuple(self.h.ops)
        self.h.cancel('cancel_confirmed',1);command,tape=self.h.ops[-1]
        for fault in ('write','seal','index','publish'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as tmp:
                cold=z.Session(self.h.src,Path(tmp)/'archive',profile=z.v.profiles.BALANCED,opt_in=True)
                for op in prefix:cold.apply(*op)
                head=cold._head;work=cold.cumulative_work
                with self.assertRaises(OSError):cold.apply(command,tape,fault=fault)
                self.assertIs(cold._head,head);self.assertEqual((cold.states[0].executed,cold.states[0].remaining),(4,6))
                self.assertGreater(cold.cumulative_work,work);self.assertTrue(cold.audit()['verified'])
                EVIDENCE.append(dict(fault=fault,head_preserved=True,prior_root=head.reference.root,after_root=cold._head.reference.root,work=cold.cumulative_work,physical=cold.archive.physical_bytes()))
    def test_incomplete_or_tampered_segment(self):
        ref=self.cold._head.reference;m=self.cold._meter(True);body=self.cold.archive.manifest(ref,m)
        path=self.cold.archive.folder(ref)/body['payload']['chunks'][0]['name'];raw=path.read_bytes();head=self.cold._head
        for changed in (raw[:-1],b'X'+raw[1:]):
            path.write_bytes(changed)
            with self.assertRaises(z.ArchiveError):self.cold.audit()
            self.assertIs(self.cold._head,head);path.write_bytes(raw)
        self.assertTrue(self.cold.audit()['verified'])
    def test_tampered_index(self):
        path=self.cold.archive.folder(self.cold._head.reference)/'index.json';raw=path.read_bytes();head=self.cold._head
        path.write_bytes(raw.replace(b'orders',b'xxxxxx',1))
        with self.assertRaises(z.ArchiveError):self.cold.index()
        self.assertIs(self.cold._head,head);path.write_bytes(raw);self.assertTrue(self.cold.audit()['verified'])
    def test_incomplete_stale_foreign_indices_even_with_new_local_hash(self):
        archive=self.cold.archive;ref=self.cold._head.reference;body=archive.manifest(ref,self.cold._meter(True))
        original=json.loads((archive.folder(ref)/'index.json').read_bytes())
        for kind in ('incomplete','stale','foreign'):
            index=json.loads(json.dumps(original))
            if kind=='incomplete':index['rows'].pop()
            if kind=='stale':index['sequence']-=1
            if kind=='foreign':index['scope']='f'*64
            raw=z.canonical(index);newbody=dict(body,index_bytes=len(raw),index_sha256=z.sha256(raw).hexdigest())
            encoded=z.canonical(newbody);newref=replace(ref,root=z.sha256(encoded).hexdigest());folder=archive.folder(newref);folder.mkdir()
            for path in archive.folder(ref).iterdir():
                if path.name not in ('index.json','manifest.json'):shutil.copyfile(path,folder/path.name)
            (folder/'index.json').write_bytes(raw);(folder/'manifest.json').write_bytes(encoded)
            with self.assertRaises(z.ArchiveError):archive.verify_index(newref,self.cold._meter(True))
    def test_missing_reference_and_identity(self):
        head=self.cold._head
        with self.assertRaises(z.ArchiveError):self.cold.lookup('fills','nonexistent')
        with self.assertRaises(z.ArchiveError):self.cold.archive.manifest(replace(head.reference,scope='f'*64),self.cold._meter(True))
        self.assertIs(self.cold._head,head)
        self.cold._head=replace(head,reference=replace(head.reference,root='f'*64))
        with self.assertRaises(z.ArchiveError):self.cold.audit()
        self.cold._head=head
    def test_capacity_failure_no_publication(self):
        head=self.cold._head;original=self.cold._meter
        def reduced(*args):m=original(*args);m.limit=1;return m
        with patch.object(self.cold,'_meter',side_effect=reduced),self.assertRaises(z.events.EvaluationLimitError):self.cold.apply(*self.h.ops[-1])
        self.assertIs(self.cold._head,head);self.assertTrue(self.cold.audit()['verified'])
    def test_codec_not_payload_directed(self):
        meter=self.cold._meter(True)
        raw=z.canonical(['record','os.system',[]])
        with self.assertRaises(z.old.PersistenceError):z.thaw(raw,meter,lambda _:None)
    def test_prefix_immutable_deterministic_and_counters_cumulative(self):
        _,ad,t,source,ins=setup()
        with tempfile.TemporaryDirectory() as tmp:
            one=z.Session(source,Path(tmp)/'one',profile=z.v.profiles.BALANCED,opt_in=True)
            two=z.Session(source,Path(tmp)/'two',profile=z.v.profiles.BALANCED,opt_in=True)
            self.assertEqual(one._head.reference,two._head.reference)
            first=one._head.reference;source_manifest=(one.archive.folder(first)/'manifest.json').read_bytes()
            one.admit(ad,t);two.admit(ad,t)
            self.assertEqual(one._head.reference,two._head.reference)
            self.assertEqual(source_manifest,(one.archive.folder(first)/'manifest.json').read_bytes())
            self.assertEqual(one.cumulative_work,two.cumulative_work);work=one.cumulative_work
            one.admit(ad,t);self.assertGreater(one.cumulative_work,work)
            self.assertTrue(one.audit()['verified'])

if __name__=='__main__':unittest.main(failfast=True)
