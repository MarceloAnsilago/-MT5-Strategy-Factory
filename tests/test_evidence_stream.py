"""G.2.1 directed invariants; frozen references are never patched or replaced."""
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import asdict,replace
from decimal import Decimal
from unittest.mock import patch
import hashlib,json,struct,unittest
import weakref
import factory_integration_fixtures as f
import selection_fixtures as e
from strategy_factory import evidence_stream as stream, evidence_v1 as g2
from strategy_factory import indicator_library_v8 as integral,retention_executor_v1 as g1
from strategy_factory import evidence_stream_store as store
from strategy_factory.evidence_segments_v1 import EvidenceError,canonical


def exact(test,a,b):
    test.assertEqual((a.status,a.type,type(a.value),str(a.value)),(b.status,b.type,type(b.value),str(b.value)))
    for name in g1.PROOF_FIELDS:test.assertEqual(getattr(a.snapshot,name),getattr(b.snapshot,name),name)


class Equivalence(unittest.TestCase):pass


def integrated(number):
    def test(self):
        i=f.case(number);env=integral.request(i['document'],profile='composition_offline')
        refs=[integral.evaluate(env,i['dataset'],i['decision'],opt_in=True),g1.evaluate(env,i['dataset'],i['decision'],opt_in=True)]
        with TemporaryDirectory() as tmp:
            old=g2.evaluate(env,i['dataset'],i['decision'],directory=Path(tmp)/'old',revision='fixture-1',opt_in=True)
            refs.append(g2.verify(old))
            result=stream.evaluate(env,i['dataset'],i['decision'],directory=Path(tmp)/'new',revision='fixture-1',opt_in=True)
            resolved=stream.verify(result)
            for ref in refs:exact(self,ref,resolved)
            self.assertTrue(stream.replay(result,i['dataset'],revision='fixture-1',directory=Path(tmp)/'replay'))
    return test


for number in range(1,29):setattr(Equivalence,'test_%02d'%number,integrated(number))


class Integrity(unittest.TestCase):
    def setUp(self):self.tmp=TemporaryDirectory();self.path=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def archive(self,value=None):
        arena=store.Arena(dict(dataset='audited',revision='1'),self.path/'store')
        root=arena.put(dict(a=[1,2,3],when='2026-01-05T09:00:00+00:00') if value is None else value)
        return arena,arena.commit(arena.nodes.path,root)
    def rewrite(self,archive,transform):
        path=archive.path/'manifest.json';manifest=json.loads(path.read_bytes())
        segment=archive.path/manifest['segments'][0]['name'];raw=segment.read_bytes();rows=[];offset=0
        while offset<len(raw):
            size=struct.unpack('<I',raw[offset:offset+4])[0]+4;rows.append(raw[offset:offset+size]);offset+=size
        transform(rows);raw=b''.join(rows);segment.write_bytes(raw)
        manifest['segments'][0].update(bytes=len(raw),count=len(rows),sha256=hashlib.sha256(raw).hexdigest())
        path.write_bytes(canonical(manifest))
    def test_payload_tamper(self):
        _,archive=self.archive();p=archive.path/'00000.seg';raw=bytearray(p.read_bytes());raw[-1]^=1;p.write_bytes(raw)
        with self.assertRaises(EvidenceError):archive.resolve()
    def test_missing_reference(self):
        _,archive=self.archive();self.rewrite(archive,lambda rows:rows.__setitem__(-1,store.encode('T',(99999,))))
        with self.assertRaisesRegex(EvidenceError,'reference'):archive.resolve()
    def test_circular_reference(self):
        _,archive=self.archive();self.rewrite(archive,lambda rows:rows.__setitem__(0,store.encode('T',(0,))))
        with self.assertRaisesRegex(EvidenceError,'reference'):archive.resolve()
    def test_forward_reference(self):
        _,archive=self.archive();self.rewrite(archive,lambda rows:rows.__setitem__(0,store.encode('T',(1,))))
        with self.assertRaisesRegex(EvidenceError,'reference'):archive.resolve()
    def test_missing_segment(self):
        _,archive=self.archive();(archive.path/'00000.seg').unlink()
        with self.assertRaisesRegex(EvidenceError,'missing'):archive.resolve()
    def test_incomplete_segment(self):
        _,archive=self.archive();p=archive.path/'00000.seg';p.write_bytes(p.read_bytes()[:-3])
        with self.assertRaises(EvidenceError):archive.resolve()
    def test_duplicate_record(self):
        _,archive=self.archive();self.rewrite(archive,lambda rows:rows.append(rows[0]))
        with self.assertRaisesRegex(EvidenceError,'duplicate'):archive.resolve()
    def test_incompatible_scope_and_root(self):
        _,archive=self.archive()
        for kwargs in [dict(expected_scope='0'*64),dict(expected_root='0'*64)]:
            with self.assertRaises(EvidenceError):store.Archive(archive.path,**kwargs).resolve()
    def test_progressive_sealing_releases_payloads(self):
        values=[str(i)+'x'*200 for i in range(1000)]
        arena=store.Arena({},self.path/'store');root=arena.put(values)
        self.assertGreater(len(arena.nodes.segments),0)
        self.assertEqual(arena.nodes.released_bytes,sum(v['bytes'] for v in arena.nodes.segments))
        self.assertLessEqual(len(arena.nodes.block),131072)
        self.assertGreater(arena.bytes,arena.nodes.released_bytes)
        archive=arena.commit(arena.nodes.path,root);self.assertEqual(archive.resolve(),values)
    def test_sealed_tamper_cannot_publish(self):
        arena=store.Arena({},self.path/'store');root=arena.put([str(i)+'x'*200 for i in range(1000)])
        first=arena.nodes.path/'00000.seg';raw=bytearray(first.read_bytes());raw[-1]^=1;first.write_bytes(raw)
        with self.assertRaises(EvidenceError):arena.commit(arena.nodes.path,root)
        self.assertFalse((arena.nodes.path/'manifest.json').exists())
    def interrupted(self,phase):
        arena=store.Arena({},self.path/'store');root=arena.put('complete payload')
        with self.assertRaises(EvidenceError):arena.commit(arena.nodes.path,root,interrupt=phase)
        with self.assertRaisesRegex(EvidenceError,'incomplete'):store.Archive(arena.nodes.path).resolve()
    def test_interrupted_segment(self):self.interrupted('segment')
    def test_interrupted_manifest(self):self.interrupted('manifest')
    def test_recovery_and_no_open_handles(self):
        _,archive=self.archive(list(range(100)))
        recovered=store.Archive(archive.path,expected_scope=archive.expected_scope,expected_root=archive.expected_root)
        self.assertEqual(recovered.resolve(),list(range(100)))
        segment=archive.path/'00000.seg';renamed=archive.path/'moved.seg';segment.replace(renamed);renamed.replace(segment)
    def test_publication_cannot_be_overwritten(self):
        arena,archive=self.archive();before=(archive.path/'manifest.json').read_bytes()
        with self.assertRaises(EvidenceError):arena.put('later')
        with self.assertRaises(EvidenceError):arena.commit(arena.nodes.path,0)
        self.assertEqual(before,(archive.path/'manifest.json').read_bytes())
    def test_resolution_io_failure(self):
        _,archive=self.archive()
        with patch.object(Path,'read_bytes',side_effect=OSError('injected')):
            with self.assertRaises(EvidenceError):archive.resolve()
    def test_localized_read_detects_later_tamper(self):
        arena,archive=self.archive([hashlib.sha256(str(i).encode()).hexdigest() for i in range(100)])
        reader=store.Reader(archive)
        p=archive.path/'00000.seg';raw=bytearray(p.read_bytes());raw[10]^=1;p.write_bytes(raw)
        with self.assertRaises(EvidenceError):reader.decode(0)
    def test_cumulative_storage_not_reset_per_segment(self):
        with patch('strategy_factory.evidence_segments_v1.TOTAL_BYTES',20000):
            arena=store.Arena({},self.path/'store')
            with self.assertRaises(EvidenceError):arena.put([str(i)+'x'*200 for i in range(1000)])
    def test_record_limit(self):
        arena=store.Arena({},self.path/'store')
        with patch('strategy_factory.evidence_segments_v1.SEGMENT_BYTES',32):
            with self.assertRaises(EvidenceError):arena.put('x'*100)
    def test_cumulative_work(self):
        arena=store.Arena({},self.path/'store');arena.max_work=10
        with self.assertRaises(EvidenceError):arena.put([str(i) for i in range(100)])
    def test_resolution_checks_work_after_final_leaf(self):
        _,archive=self.archive('one');reader=store.Reader(archive);reader.counter[0]=1999999
        with self.assertRaises(EvidenceError):reader.decode(archive.manifest['root'])
    def test_cumulative_memory(self):
        arena=store.Arena({},self.path/'store');arena.base_entries=100000
        with self.assertRaises(EvidenceError):arena.put('one')
    def test_reused_id_is_not_rehashed(self):
        arena=store.Arena({},self.path/'store');first=arena.put(dict(a='constant',b=True));before=arena.hash_work_bytes;work=arena.work
        self.assertEqual(arena.put(dict(a='constant',b=True)),first)
        self.assertEqual(arena.hash_work_bytes,before)
        self.assertGreater(arena.work,work)
    def test_compact_index_resolves_collisions(self):
        ids=store.Digests();index=store.CompactIndex(ids)
        for i in range(4):
            value=bytes(8)+bytes([i])*24;self.assertIsNone(index.get(value));index[value]=i;ids.append(value)
        for i in range(4):self.assertEqual(index.get(bytes(8)+bytes([i])*24),i)
    def test_decimal_types_and_string_factoring(self):
        values=[Decimal('1.00'),Decimal('1'),True,1,-0.0,0.0,'ação','2026-01-05T09:00:00+00:00','a'*64]
        _,archive=self.archive(values);actual=archive.resolve()
        self.assertEqual([type(v) for v in actual],[type(v) for v in values])
        self.assertEqual(list(map(str,actual)),list(map(str,values)))
    def test_different_origin_not_shared(self):
        arena=store.Arena({},self.path/'store')
        first=arena.put(dict(value='1',origin='a',formula='EMA',available='t'))
        for key,val in [('origin','b'),('formula','SMA'),('available','t+1')]:
            record=dict(value='1',origin='a',formula='EMA',available='t');record[key]=val
            self.assertNotEqual(first,arena.put(record))
    def test_cycles(self):
        arena=store.Arena({},self.path/'store');value=[];value.append(value)
        with self.assertRaises(EvidenceError):arena.put(value)
    def test_legacy_hash_reconciliation(self):
        arena=store.Arena({},self.path/'store');value=dict(at='2026-01-05T09:00:00+00:00',identity='a'*64,text='ação',numbers=[True,1,None])
        self.assertEqual(arena.legacy_hash(value),hashlib.sha256(canonical(value)).hexdigest())


class RuntimeSafety(unittest.TestCase):
    def test_producer_lifetime_ends_without_gc(self):
        captured=[]
        class TrackedArena(store.Arena):
            def __init__(self,*args,**kwargs):
                super().__init__(*args,**kwargs);captured.append(weakref.ref(self))
        item=f.case(1);env=integral.request(item['document'],profile='composition_offline')
        with TemporaryDirectory() as tmp:
            with patch.object(stream,'Arena',TrackedArena):
                result=stream.evaluate(env,item['dataset'],item['decision'],directory=Path(tmp)/'a',revision='1',opt_in=True)
            self.assertIsNone(captured[0]())
            self.assertTrue(stream.verify(result).value)
    def test_opt_in_required(self):
        with self.assertRaises(EvidenceError):stream.evaluate({},None,None,directory='unused',revision='1')
    def test_gap_and_warmup(self):
        for count,drop in [(48,(5,0)),(2,None)]:
            ds,at,_,_=e.fixture(count,drop=drop);env=integral.request(e.document(ds.calendar,e.c.series('value'),e.indicator('EMA',3)),profile='composition_offline')
            a=g1.evaluate(env,ds,at,opt_in=True)
            with TemporaryDirectory() as tmp:
                b=stream.verify(stream.evaluate(env,ds,at,directory=Path(tmp)/'a',revision='1',opt_in=True));exact(self,a,b)
                self.assertEqual(b.snapshot.unavailable,a.snapshot.unavailable)
    def test_large_temporal_window_is_reconstructed_as_tuple(self):
        from temporal_fixtures import temporal
        ds,at,_,_=e.fixture(100);env=integral.request(e.document(ds.calendar,temporal('rising',e.c.series('price','value'),n=64),{'price':e.c.numeric()}),profile='composition_offline')
        a=g1.evaluate(env,ds,at,opt_in=True)
        with TemporaryDirectory() as tmp:
            b=stream.verify(stream.evaluate(env,ds,at,directory=Path(tmp)/'a',revision='1',opt_in=True));exact(self,a,b)
            self.assertIsInstance(b.snapshot.temporal_proofs[0].expected_observations,tuple)
    def test_revision_rejected(self):
        item=f.case(1);env=integral.request(item['document'],profile='composition_offline')
        with TemporaryDirectory() as tmp:
            r=stream.evaluate(env,item['dataset'],item['decision'],directory=Path(tmp)/'a',revision='1',opt_in=True)
            with self.assertRaises(EvidenceError):stream.replay(r,item['dataset'],revision='2',directory=Path(tmp)/'b')


class Priorities(unittest.TestCase):
    def test_A_2000_with_kernel_oracle_and_replay(self):
        from temporal_fixtures import fixture
        from measure_temporal import scenarios
        from strategy_factory.research import recurrent_indicators as kernels
        ds,at,meta=fixture(2000);env=integral.request(e.adopt(scenarios(ds,meta)['temporal_vector_consumer']),profile='composition_offline')
        with TemporaryDirectory() as tmp:
            result=stream.evaluate(env,ds,at,directory=Path(tmp)/'a',revision='1',opt_in=True)
            resolved=stream.verify(result)
            closes=[bar.close for bar in ds._bars[4::5]]
            differences=[b-a for a,b in zip(closes,closes[1:])]
            oracle=kernels.calculate('SMA',differences,dict(period=3),('main',))[0]['main'][-1]
            self.assertEqual(str(result.value),str(oracle))
            self.assertEqual(len(resolved.snapshot.temporal_proofs),2000)
            self.assertLessEqual(result.metrics['evaluation_modeled_peak'],100000)
            self.assertLessEqual(result.metrics['storage_bytes'],1048576)
            self.assertGreater(result.metrics['sealed_during_evaluation'],0)
            self.assertTrue(stream.replay(result,ds,revision='1',directory=Path(tmp)/'b'))
    def test_ichimoku_2000_G1_and_replay(self):
        from temporal_fixtures import fixture
        from measure_factory_integration import performance_docs
        ds,at,meta=fixture(2000);env=integral.request(performance_docs(ds,meta)['ichimoku_multiple_buffers'],profile='composition_offline')
        reference=g1.evaluate(env,ds,at,opt_in=True)
        with TemporaryDirectory() as tmp:
            result=stream.evaluate(env,ds,at,directory=Path(tmp)/'a',revision='1',opt_in=True)
            exact(self,reference,stream.verify(result))
            self.assertLessEqual(result.metrics['evaluation_modeled_peak'],100000)
            self.assertEqual(result.metrics['legacy_metrics']['scratch_peak_entries'],27986)
            self.assertTrue(stream.replay(result,ds,revision='1',directory=Path(tmp)/'b'))


if __name__=='__main__':unittest.main()
