"""Only synthetic fixtures and mocks; no native invocation or account access."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from strategy_factory.analysis import read_artifact, compare_runs
from strategy_factory.batch_manifest import fingerprint
from strategy_factory.content_store import ContentStore, LegacyContentStore
from strategy_factory.compile_shared import (export_shared, validate_shared, capture_shared_compilation)
from strategy_factory.research.operational_scale import (OfflineScaleController,
    plan_demo_refresh, plan_operational_budget, compare_grouped)
import test_compile_policy as policy_fixtures
import test_analysis as analysis_fixtures

ROOT = Path(__file__).resolve().parents[1]


class IncrementalIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)/'cas'
        self.store = ContentStore(self.root,opt_in=True,min_free_bytes=0)
        self.addCleanup(self.store.close)

    def put(self, index=0):
        return self.store.put(b'shared compiler bytes',candidate_id=f'c{index}',
            compilation_id=f'compile_{index}',role='compiler_snapshot',name='compiler')

    def test_no_complete_scan_in_steady_state_and_actual_bytes_checked(self):
        count = self.store.reconciliation_count
        with patch.object(self.store, '_scan', side_effect=AssertionError('quadratic scan')):
            refs = [self.put(i) for i in range(100)]
            for ref in refs:
                self.assertEqual(self.store.read(ref), b'shared compiler bytes')
        self.assertEqual(count, self.store.reconciliation_count)
        self.assertEqual(self.store.reconcile()['logical_bytes'],self.store.usage_bytes())

    def test_external_growth_or_new_unindexed_file_not_hidden_by_index(self):
        ref = self.put()
        path = self.root/'objects'/ref['sha256']
        path.write_bytes(b'tampered and larger object')
        with self.assertRaises(ValueError): self.put(1)
        with self.assertRaises(ValueError): self.store.read(ref)

    def test_index_modification_and_rollback_rejected(self):
        self.put()
        path = self.root/'index.jsonl'
        raw = path.read_bytes()
        self.put(1)
        path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'rollback'): self.put(2)

    def test_malformed_chain_is_not_silently_rebuilt(self):
        self.put()
        path = self.root/'index.jsonl'
        lines = path.read_bytes().splitlines()
        row = json.loads(lines[0]); row['size'] += 1
        lines[0] = json.dumps(row).encode()
        path.write_bytes(b'\n'.join(lines)+b'\n')
        with self.assertRaises(ValueError): self.store.reconcile()
        self.assertEqual(path.read_bytes(),b'\n'.join(lines)+b'\n')

    def test_interrupted_commit_reconciles_without_overwriting_payload(self):
        original = self.store._append
        def interrupt(phase, relative, size, digest):
            if phase == 'commit' and relative.startswith('objects/'):
                raise OSError('interrupted after atomic object publication')
            return original(phase,relative,size,digest)
        with patch.object(self.store,'_append',side_effect=interrupt), self.assertRaises(OSError):
            self.put()
        objects = {p.name:p.read_bytes() for p in (self.root/'objects').iterdir()}
        reopened = ContentStore(self.root,opt_in=True,min_free_bytes=0)
        self.addCleanup(reopened.close)
        self.store = reopened
        ref = self.put()
        self.assertEqual(reopened.read(ref), b'shared compiler bytes')
        self.assertEqual(objects,{p.name:p.read_bytes() for p in (self.root/'objects').iterdir()})

    def test_v1_cas_payloads_and_reference_bytes_preserved(self):
        oldroot = Path(self.temp.name)/'legacy'
        legacy = LegacyContentStore(oldroot,opt_in=True,min_free_bytes=0)
        ref = legacy.put(b'legacy snapshot',candidate_id='c',compilation_id='old',
                         role='compiler_snapshot',name='compiler')
        before = {p:p.read_bytes() for folder in ('objects','references') for p in (oldroot/folder).iterdir()}
        indexed = ContentStore(oldroot,opt_in=True,min_free_bytes=0)
        self.addCleanup(indexed.close)
        self.assertEqual(indexed.read(ref),b'legacy snapshot')
        self.assertEqual(before,{p:p.read_bytes() for p in before})

    def test_torn_trailing_index_record_preserved_and_reconciled(self):
        self.put()
        path=self.root/'index.jsonl'
        before=path.read_bytes()
        fragment=b'{"seq":999,"unfinished":'
        with path.open('ab') as stream:stream.write(fragment)
        report=self.store.reconcile()
        self.assertGreater(report['audit_sequence'],0)
        self.assertTrue(path.read_bytes().startswith(before+fragment))
        reopened=ContentStore(self.root,opt_in=True,min_free_bytes=0)
        self.addCleanup(reopened.close)
        self.assertEqual(reopened.reconcile()['logical_bytes'],reopened.usage_bytes())


class SharedCompilationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = policy_fixtures.CompilePolicyTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.f = self.fixture.f
        self.store = ContentStore(self.f.root/'cas',opt_in=True,min_free_bytes=0)
        self.addCleanup(self.store.close)
        self.envelope = export_shared(self.f.package,self.f.receipt,store=self.store,
            compilation_id='compilation_1',capture=self.fixture.capture,opt_in=True)

    def validate(self, **kwargs):
        values = dict(store=self.store,invocation_root=self.f.evidence,
            capture=self.fixture.capture,expected_envelope_sha256=fingerprint(self.envelope),
            opt_in=True,policy=self.fixture.policy)
        values.update(kwargs)
        return validate_shared(self.f.package,self.envelope,**values)

    def test_existing_policy_and_receipt_verifier_reused_with_cas_inputs(self):
        result = self.validate()
        self.assertEqual(result['policy']['assessment'],'eligible_offline')
        self.assertEqual(result['validation']['status'],'review_required')
        self.assertFalse(result['native_execution_authorized'])
        self.assertFalse(result['invocation_authenticated'])

    def test_only_fresh_outputs_needed_locally(self):
        # A new fixture directory contains only invocation-local source/log/EX5.
        local = self.f.root/'new_invocation_view';local.mkdir()
        for key in ('source','log','ex5'):
            name = self.f.record[key]['path']
            (local/name).write_bytes((self.f.evidence/name).read_bytes())
        self.assertEqual(self.validate(invocation_root=local)['policy']['assessment'],'eligible_offline')

    def test_tampered_anchors_bindings_and_outputs_rejected(self):
        with self.assertRaises(ValueError): self.validate(expected_envelope_sha256='0'*64)
        original = deepcopy(self.envelope)
        self.envelope['shared_inputs'][0]['compilation_id']='other'
        with self.assertRaises(ValueError): self.validate()
        self.envelope = original
        path = self.f.evidence/self.f.record['ex5']['path']
        path.write_bytes(b'old or tampered output')
        with self.assertRaises(ValueError): self.validate()

    def test_native_or_default_capture_never_launches(self):
        from strategy_factory.compile_capture import SimulatedCompilerBackend
        with self.assertRaises(PermissionError):
            capture_shared_compilation(self.f.package,self.f.root/'disabled',
                backend=SimulatedCompilerBackend(),store=self.store,compilation_id='x')
        with self.assertRaises(PermissionError):
            capture_shared_compilation(self.f.package,self.f.root/'native',
                backend=object(),store=self.store,compilation_id='x',opt_in=True)

    def test_two_fresh_simulated_invocations_share_only_inputs(self):
        from strategy_factory.compile_capture import SimulatedCompilerBackend
        outputs=[]
        for index in range(2):
            result=capture_shared_compilation(self.f.package,self.f.root/f'invocation_{index}',
                backend=SimulatedCompilerBackend(),store=self.store,compilation_id=f'i{index}',opt_in=True)
            outputs.append(result)
            self.assertEqual(result['producer_result']['invocation_count'],1)
        self.assertNotEqual(outputs[0]['envelope']['legacy_receipt_sha256'],outputs[1]['envelope']['legacy_receipt_sha256'])
        self.assertEqual(outputs[0]['envelope']['shared_inputs'][0]['sha256'],outputs[1]['envelope']['shared_inputs'][0]['sha256'])


class ScalePlanningTests(unittest.TestCase):
    def manifest(self, count):
        manifest = read_artifact(ROOT/'config/batches/example.json')
        strategy = manifest['strategies'][0]; run = manifest['runs'][0]
        manifest['batch_id']=f'synthetic_scale_{count}'
        manifest['strategies']=[dict(deepcopy(strategy),strategy_id=f'c{i}') for i in range(count)]
        manifest['runs']=[dict(deepcopy(run),run_id=f'r{i}',strategy_id=f'c{i}') for i in range(count)]
        b=manifest['budget']; b.update(max_strategies=count,max_backtests=count,max_attempts_per_test=1,
            timeout_batch_seconds=count*b['timeout_per_test_seconds'])
        return manifest

    def test_tiers_plan_32_100_1000_with_existing_ledger_no_native_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            for tier, count in [('pilot',32),('expanded',100),('large',1000)]:
                worker=OfflineScaleController(Path(tmp)/tier,tier=tier,opt_in=True)
                state=worker.plan(self.manifest(count))
                self.assertEqual(len(state['runs']),count)
                self.assertFalse(state['live_execution_enabled'])
                self.assertEqual(worker.status(state['batch_id'])['status'],'planned')
                with self.assertRaises(PermissionError):worker.execute(state['batch_id'],{})

    def test_tier_cotas_and_attempt_duration_envelopes(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker=OfflineScaleController(Path(tmp)/'pilot',opt_in=True)
            with self.assertRaises(ValueError):worker.plan(self.manifest(100))
            for field,value in [('timeout_batch_seconds',1),('max_attempts_per_test',4),
                                ('max_artifact_bytes',1),('max_concurrency',2)]:
                document=self.manifest(32);document['budget'][field]=value
                with self.assertRaises(ValueError):worker.plan(document)

    def test_existing_simulation_worker_attempt_ledger_cancel_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker=OfflineScaleController(Path(tmp)/'simulate',opt_in=True)
            doc=self.manifest(2);state=worker.plan(doc)
            result=worker.simulate(state['batch_id'])
            self.assertEqual(result['status'],'simulated')
            self.assertTrue(all(len(r['attempts'])==1 for r in result['runs'].values()))
            report=worker.consolidate(state['batch_id'],max_pairs=1)
            self.assertTrue(report['simulation_only'])
            self.assertLessEqual(len(report['comparison']['pairs']),1)
            folder=next((worker.root/state['batch_id']/'runs').glob('*/attempt_1'))
            (folder/'run_summary.json').write_bytes(b'{}')
            from strategy_factory.batch_control import BatchBlocked
            with self.assertRaises(BatchBlocked):worker.consolidate(state['batch_id'])

    def test_demo_refresh_before_expiry_preserves_900_seconds(self):
        plan=plan_demo_refresh([195]*100,proof_age_seconds=800)
        self.assertEqual(plan['proof_ttl_seconds'],900)
        self.assertTrue(plan['steps'][0]['renew_before'])
        self.assertTrue(all(s['proof_age_at_end']+60 < 900 for s in plan['steps']))
        self.assertEqual(plan['parallelism'],1)
        self.assertFalse(plan['identity_verified'])
        self.assertEqual(plan_demo_refresh([195],proof_age_seconds=645)['renewals'],1)
        for durations in ([841],[float('nan')],[-1],[]):
            with self.assertRaises(ValueError):plan_demo_refresh(durations)

    def test_operational_budget_includes_every_attempt_control_and_refresh(self):
        doc=self.manifest(100)
        with self.assertRaises(ValueError):plan_operational_budget(doc)
        doc['budget']['timeout_batch_seconds']+=10000
        plan=plan_operational_budget(doc)
        self.assertEqual(plan['attempts_reserved'],100)
        self.assertGreater(plan['required_seconds'],100*doc['budget']['timeout_per_test_seconds'])
        self.assertGreater(plan['headroom_seconds'],0)

    def test_grouped_bounded_comparison_preserves_original_pair_verdicts(self):
        fixture=analysis_fixtures.AnalysisTests();fixture.setUp()
        items=[fixture.summary(f'synthetic_{i:04}') for i in range(1000)]
        result=compare_grouped(items,max_pairs=10,opt_in=True)
        self.assertEqual(len(result['pairs']),10)
        self.assertEqual(result['unevaluated_pairs'],499490)
        by_id={s['run_id']:s for s in items}
        for pair in result['pairs']:
            expected=compare_runs([by_id[pair['left']],by_id[pair['right']]])['pairs'][0]
            self.assertEqual({k:pair[k] for k in expected},expected)
        changed=fixture.summary('different',parameters=dict(fixture.parameters,currency='USD'))
        grouped=compare_grouped(items[:2]+[changed],opt_in=True,max_pairs=1)
        self.assertEqual(grouped['cross_context_pairs_not_evaluated'],2)
        self.assertEqual(grouped['unevaluated_pairs'],2)
        with self.assertRaises(ValueError):compare_grouped([items[0],items[0]],opt_in=True)


if __name__ == '__main__': unittest.main()
