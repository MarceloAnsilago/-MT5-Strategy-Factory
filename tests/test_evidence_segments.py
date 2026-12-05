"""G.2 semantic equivalence, negative integrity and bounded transaction tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace,asdict
from copy import deepcopy
from decimal import Decimal
from unittest.mock import patch
import hashlib,json,unittest
import factory_integration_fixtures as f
from strategy_factory import evidence_v1 as g, indicator_library_v8 as lib
from strategy_factory import retention_executor_v1 as one
from strategy_factory.evidence_segments_v1 import Arena,Archive,EvidenceError,canonical


class Equivalence(unittest.TestCase):pass


def integrated(number):
    def test(self):
        i=f.case(number);env=lib.request(i['document'],profile='composition_offline')
        a=lib.evaluate(env,i['dataset'],i['decision'],opt_in=True)
        b=one.evaluate(env,i['dataset'],i['decision'],opt_in=True)
        with TemporaryDirectory() as tmp:
            x=g.evaluate(env,i['dataset'],i['decision'],directory=Path(tmp)/'g2',revision='fixture-1',opt_in=True)
            c=g.verify(x)
            for reference in (a,b):
                self.assertEqual((reference.status,reference.type,str(reference.value)),(c.status,c.type,str(c.value)))
                for name in one.PROOF_FIELDS:self.assertEqual(getattr(reference.snapshot,name),getattr(c.snapshot,name),name)
            self.assertTrue(g.replay(x,i['dataset'],revision='fixture-1',directory=Path(tmp)/'replay'))
    return test


for number in range(1,29):setattr(Equivalence,'test_%02d'%number,integrated(number))


class Integrity(unittest.TestCase):
    def setUp(self):self.tmp=TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def archive(self,value=None):
        arena=Arena(dict(dataset='audited',revision='1',calendar='calendar',instrument='PETR4'))
        root=arena.put(dict(a=[1,2,3],metadata='same') if value is None else value)
        return arena,arena.commit(self.root/'store',root)
    def rewrite(self,archive,transform):
        path=archive.path/'manifest.json';manifest=json.loads(path.read_bytes())
        segment=archive.path/manifest['segments'][0]['name']
        lines=segment.read_bytes().splitlines();transform(lines)
        raw=b'\n'.join(lines)+b'\n';segment.write_bytes(raw)
        manifest['segments'][0].update(bytes=len(raw),count=len(lines),sha256=hashlib.sha256(raw).hexdigest())
        path.write_bytes(canonical(manifest))

    def test_payload_tamper(self):
        _,a=self.archive();p=a.path/'00000.seg';p.write_bytes(p.read_bytes().replace(b'metadata',b'METADATA'))
        with self.assertRaises(EvidenceError):a.resolve()
    def test_missing_reference(self):
        _,a=self.archive();self.rewrite(a,lambda lines:lines.__setitem__(-1,canonical(['T',[99999]])))
        with self.assertRaisesRegex(EvidenceError,'reference'):a.resolve()
    def test_circular_reference(self):
        _,a=self.archive();self.rewrite(a,lambda lines:lines.__setitem__(0,canonical(['T',[0]])))
        with self.assertRaisesRegex(EvidenceError,'reference'):a.resolve()
    def test_forward_reference(self):
        _,a=self.archive();self.rewrite(a,lambda lines:lines.__setitem__(0,canonical(['T',[1]])))
        with self.assertRaisesRegex(EvidenceError,'reference'):a.resolve()
    def test_missing_segment(self):
        _,a=self.archive();(a.path/'00000.seg').unlink()
        with self.assertRaisesRegex(EvidenceError,'missing'):a.resolve()
    def test_incomplete_segment(self):
        _,a=self.archive();p=a.path/'00000.seg';p.write_bytes(p.read_bytes()[:-5])
        with self.assertRaises(EvidenceError):a.resolve()
    def test_duplicate_record(self):
        _,a=self.archive();self.rewrite(a,lambda lines:lines.append(lines[0]))
        with self.assertRaisesRegex(EvidenceError,'duplicate'):a.resolve()
    def test_incompatible_scope(self):
        _,a=self.archive()
        with self.assertRaises(EvidenceError):Archive(a.path,expected_scope='0'*64).resolve()
    def test_trusted_root(self):
        _,a=self.archive()
        with self.assertRaises(EvidenceError):Archive(a.path,expected_root='0'*64).resolve()
    def test_immutable_records(self):
        _,a=self.archive();value=a.resolve();value['a'][0]=100
        self.assertEqual(a.resolve()['a'][0],1)
    def test_numeric_equality_is_not_proof_identity(self):
        arena=Arena(dict(dataset='one'))
        x=arena.put(dict(value='1',formula='EMA',origin='a',available='t'))
        for key,value in [('formula','SMA'),('origin','b'),('available','t+1')]:
            record=dict(value='1',formula='EMA',origin='a',available='t');record[key]=value
            self.assertNotEqual(arena.ids[x],arena.ids[arena.put(record)])
        self.assertNotEqual(arena.ids[arena.put(1)],arena.ids[arena.put(True)])
    def test_deterministic_identity_independent_of_local_order(self):
        a=Arena(dict(dataset='one'));b=Arena(dict(dataset='one'));b.put('unrelated')
        self.assertEqual(a.ids[a.put(dict(value=Decimal('1.00')))],b.ids[b.put(dict(value=Decimal('1.00')))])
    def test_dataset_namespace_not_shared(self):
        a=Arena(dict(dataset='a'));b=Arena(dict(dataset='b'))
        self.assertNotEqual(a.ids[a.put('1')],b.ids[b.put('1')])
    def test_cumulative_canonical_limit(self):
        with patch('strategy_factory.evidence_segments_v1.TOTAL_BYTES',150):
            arena=Arena(dict(dataset='one'))
            with self.assertRaises(EvidenceError):
                for n in range(100):arena.put(str(n)*30)
    def test_record_limit(self):
        arena=Arena({})
        with patch('strategy_factory.evidence_segments_v1.SEGMENT_BYTES',30):
            with self.assertRaises(EvidenceError):arena.put('x'*31)
    def test_total_storage_limit(self):
        arena=Arena({});root=arena.put('one')
        with patch('strategy_factory.evidence_segments_v1.TOTAL_BYTES',100):
            with self.assertRaises(EvidenceError):arena.commit(self.root/'store',root)
        with self.assertRaises(EvidenceError):Archive(self.root/'store').resolve()
    def test_interrupt_segment(self):self.interrupt('segment')
    def test_interrupt_manifest(self):self.interrupt('manifest')
    def interrupt(self,phase):
        arena=Arena({});root=arena.put('one')
        with self.assertRaises(EvidenceError):arena.commit(self.root/'store',root,interrupt=phase)
        with self.assertRaisesRegex(EvidenceError,'incomplete'):Archive(self.root/'store').resolve()
    def test_recovery_committed(self):
        _,a=self.archive();recovered=Archive(a.path,expected_scope=a.expected_scope,expected_root=a.expected_root)
        self.assertEqual(a.resolve(),recovered.resolve())
    def test_cross_segment_dependencies(self):
        values=[str(i)+('x'*3000) for i in range(60)]
        _,archive=self.archive(values)
        self.assertEqual(archive.resolve(),values)
        self.assertGreaterEqual(len(archive.manifest['segments']),2)
    def test_resolution_io_failure(self):
        _,a=self.archive()
        with patch.object(Path,'read_bytes',side_effect=OSError('injected read failure')):
            with self.assertRaisesRegex(EvidenceError,'resolution failed'):a.resolve()
    def test_plain_input_cycle(self):
        value=[];value.append(value)
        with self.assertRaisesRegex(EvidenceError,'circular'):Arena({}).put(value)
    def test_hash_reconciliation_and_cumulative_work(self):
        arena=Arena({});value={'b':[1,True,None],'a':'a\u00e7\u00e3o'}
        digest=arena.legacy_hash(value);before=arena.bytes;work=arena.work
        self.assertEqual(digest,hashlib.sha256(canonical(value)).hexdigest())
        self.assertEqual(arena.legacy_hash(value),digest)
        self.assertEqual(arena.bytes,before+4)
        self.assertGreater(arena.work,work)


class Binding(unittest.TestCase):
    def test_A_2000_first_barrier_removed_but_memory_still_blocks(self):
        from temporal_fixtures import fixture
        from measure_temporal import scenarios
        from measure_factory_integration import partial
        import selection_fixtures as e
        ds,at,meta=fixture(2000)
        env=lib.request(e.adopt(scenarios(ds,meta)['temporal_vector_consumer']),profile='composition_offline')
        with TemporaryDirectory() as tmp:
            try:g.evaluate(env,ds,at,directory=Path(tmp)/'a',revision='1',opt_in=True)
            except one.EvaluationLimitError as exc:
                state=partial(exc)
                self.assertEqual(state['temporal_proofs'],2000)
                self.assertLess(state['temporal_canonical_bytes'],1048576)
                self.assertEqual(state['completed_kernel_passes'],0)
                self.assertGreater(state['modeled_peak_attempted'],100000)
            else:self.fail('expected unchanged modeled memory protection')
    def test_gap_and_warmup_equivalence(self):
        import selection_fixtures as e
        for count,drop in [(48,(5,0)),(2,None)]:
            ds,at,_,_=e.fixture(count,drop=drop)
            doc=e.document(ds.calendar,e.c.series('value'),e.indicator('EMA',3))
            env=lib.request(doc,profile='composition_offline')
            original=lib.evaluate(env,ds,at,opt_in=True)
            with TemporaryDirectory() as tmp:
                result=g.evaluate(env,ds,at,directory=Path(tmp)/'a',revision='1',opt_in=True)
                restored=g.verify(result)
                self.assertEqual(restored.status,'unavailable')
                self.assertEqual(restored.snapshot.unavailable,original.snapshot.unavailable)
    def test_standalone_archival_of_integral(self):
        item=f.case(1);env=lib.request(item['document'],profile='composition_offline')
        original=lib.evaluate(env,item['dataset'],item['decision'],opt_in=True)
        with TemporaryDirectory() as tmp:
            result=g.archive_result(original,Path(tmp)/'archive',scope_data=g.scope(env,item['dataset'],item['decision'],'1'))
            self.assertEqual(g.verify(result).value,original.value)
    def test_explicit_opt_in(self):
        with self.assertRaises(EvidenceError):g.evaluate({},None,None,directory='unused',revision='1')
    def result(self,tmp):
        item=f.case(7);env=lib.request(item['document'],profile='composition_offline')
        return item,g.evaluate(env,item['dataset'],item['decision'],directory=Path(tmp)/'a',revision='1',opt_in=True)
    def test_dataset_revision(self):
        with TemporaryDirectory() as tmp:
            i,x=self.result(tmp)
            with self.assertRaisesRegex(EvidenceError,'revision'):g.replay(x,i['dataset'],revision='2',directory=Path(tmp)/'b')
    def test_result_binding(self):
        with TemporaryDirectory() as tmp:
            _,x=self.result(tmp)
            with self.assertRaises(EvidenceError):g.verify(replace(x,value=not x.value))
    def test_causal_order_invalid(self):
        with TemporaryDirectory() as tmp:
            i,x=self.result(tmp);original=g.verify(x)
            proof=original.snapshot.temporal_proofs[0]
            from strategy_factory.expressions_v2 import _hash
            for changed in ('decision','available_at'):
                damaged=replace(proof,**{changed:'2099-01-01T00:00:00+00:00'})
                data=asdict(damaged);field='identity' if 'identity' in data else 'causal_sha256'
                data.pop(field);damaged=replace(damaged,**{field:_hash(data)})
                snapshot=replace(original.snapshot,temporal_proofs=(damaged,)+original.snapshot.temporal_proofs[1:])
                corrupt=g.archive_result(replace(original,snapshot=snapshot),Path(tmp)/('bad_'+changed),scope_data=x.archive.manifest['scope'])
                with self.assertRaises(ValueError):g.verify(corrupt)


if __name__=='__main__':unittest.main()
