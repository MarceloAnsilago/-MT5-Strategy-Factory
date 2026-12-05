"""Opt-in G.2.1 facade reusing G.2 validation and G.1 mathematics."""
from time import perf_counter
from . import evidence_v1 as previous, evidence_stream_executor as executor
from . import retention_executor_v1 as retention
from .evidence_stream_store import Arena,Archive,VERSION,EvidenceError,LazyTuple
from .evidence_segments_v1 import MAX_WORK,canonical
import hashlib


def scope(envelope,dataset,decision,revision):
    result=previous.scope(envelope,dataset,decision,revision)
    result['contract']=VERSION
    return result


def evaluate(envelope,dataset,decision,*,directory,revision,opt_in=False,max_work=MAX_WORK):
    if opt_in is not True:raise EvidenceError('explicit progressive evidence opt-in required')
    arena=Arena(scope(envelope,dataset,decision,revision),directory);arena.max_work=max_work
    result=executor.evaluate(envelope,dataset,decision,arena=arena,opt_in=True,max_work=max_work)
    # The last actual live base, not the earlier scratch peak. Payloads already on disk
    # remain included in cumulative canonical/storage/work budgets.
    arena.evaluation_work=result.snapshot.work
    sealed_during_evaluation=len(arena.nodes.segments)
    began=perf_counter();root=arena.put(result);pack_time=perf_counter()-began
    archive=arena.commit(directory,root)
    metrics=dict(declared_records=arena.declared,unique_records=len(arena.nodes),shared_references=arena.references,
        identity_reuses=arena.hash_reuses,canonical_bytes=arena.bytes,
        identity_hash_bytes=arena.hash_work_bytes,legacy_hash_bytes=arena.legacy_bytes,
        storage_bytes=sum(p.stat().st_size for p in archive.path.iterdir()),
        segments=len(arena.nodes.segments),segment_bytes=[v['bytes'] for v in arena.nodes.segments],
        sealed_during_evaluation=sealed_during_evaluation,released_payload_bytes=arena.nodes.released_bytes,
        index_observed_bytes=arena.observed_index_bytes,index_modeled_entries=(arena.observed_index_bytes+511)//512,
        storage_read_bytes=arena.nodes.read_bytes,storage_hash_bytes=arena.nodes.hash_bytes,
        arena_peak_entries=arena.modeled_peak,live_base_at_pack=arena.base_entries,
        evaluation_modeled_peak=result.snapshot.temporary_peak_entries,
        combined_modeled_peak=max(result.snapshot.temporary_peak_entries,arena.base_entries+arena.modeled_peak),
        evidence_work=arena.work,total_work=result.snapshot.work+arena.work,
        identification_seconds=arena.identification_seconds,canonicalization_seconds=arena.canonical_seconds,
        localized_production_resolution_work=arena.resolution_work,pack_seconds=pack_time,
        legacy_metrics=dict(result.snapshot.selection_metrics))
    return previous.Evaluation(VERSION,result.status,result.type,result.value,archive,metrics)


def verify(evaluation):return previous.verify(evaluation)


def replay(evaluation,dataset,*,revision,directory):
    original=verify(evaluation);envelope=evaluation.archive.manifest['scope']['envelope']
    binding=scope(envelope,dataset,original.snapshot.decision,revision)
    if hashlib.sha256(canonical(binding)).hexdigest()!=evaluation.archive.expected_scope:
        raise EvidenceError('progressive replay dataset/revision/provenance mismatch')
    repeated=evaluate(envelope,dataset,original.snapshot.decision,directory=directory,revision=revision,opt_in=True)
    actual=verify(repeated)
    if (original.status,original.type,type(original.value),str(original.value))!=(actual.status,actual.type,type(actual.value),str(actual.value)):
        raise EvidenceError('progressive replay value/type mismatch')
    # Both complete bundles have just passed semantic verification. Their scoped,
    # typed native subroots compare exact content/order without decoding it again.
    names=retention.PROOF_FIELDS+('expression_identity','calendar_identity','decision','unavailable','volume_sources',
        'evaluation.status','evaluation.type','evaluation.value')
    for name in names:
        if evaluation.archive.semantic_roots[name]!=repeated.archive.semantic_roots[name]:
            raise EvidenceError('progressive replay mismatch: '+name)
    return True
