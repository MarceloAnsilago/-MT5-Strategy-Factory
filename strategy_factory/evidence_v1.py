"""Opt-in G.2 facade; returns a resolvable archive, never a truncated snapshot."""
from dataclasses import dataclass
from time import perf_counter
from .evidence_segments_v1 import Arena, Archive, EvidenceError, MAX_WORK
from . import indicator_library_v8 as integral
from . import retention_executor_v1 as retention
from . import evidence_executor_v1 as executor
from .research.causal_dataset import timestamp
from .research.selection_runtime import verify_bundle


@dataclass(frozen=True)
class Evaluation:
    contract:str
    status:str
    type:object
    value:object
    archive:Archive
    metrics:dict


def scope(envelope,dataset,decision,revision):
    if type(revision) is not str or not 1<=len(revision)<=160:raise EvidenceError('explicit bounded dataset revision required')
    return dict(contract='sf-evidence-segments-1',expression=integral._identities(envelope),
        envelope=envelope,
        instrument=dataset.symbol,timeframe=dataset.period,
        dataset=dataset.source.audit['payload_sha256'],revision=revision,
        volume=dict(getattr(dataset,'volume_audit',{})),calendar=envelope['document']['calendar'],
        decision=timestamp(decision).isoformat(),precision='Decimal-34-half-even; frozen kernels')


def archive_result(result,directory,*,scope_data,arena=None):
    arena=arena or Arena(scope_data)
    if arena.scope_data!=scope_data:raise EvidenceError('incompatible archive scope')
    arena.base_entries=result.snapshot.temporary_peak_entries
    arena.evaluation_work=result.snapshot.work
    began=perf_counter();root=arena.put(result);pack_time=perf_counter()-began
    if result.snapshot.work+arena.work>MAX_WORK:raise EvidenceError('combined evaluation/evidence work limit')
    archive=arena.commit(directory,root)
    storage=sum(p.stat().st_size for p in archive.path.iterdir())
    metrics=dict(declared_records=arena.declared,unique_records=len(arena.nodes),shared_references=arena.references,
        canonical_bytes=arena.bytes,legacy_hash_bytes=arena.legacy_bytes,
        identity_hash_bytes=arena.hash_work_bytes,storage_bytes=storage,
        arena_modeled_entries=arena.modeled_entries,evaluation_modeled_peak=result.snapshot.temporary_peak_entries,
        evidence_work=arena.work,total_work=result.snapshot.work+arena.work,
        identification_seconds=arena.identification_seconds,canonicalization_seconds=arena.canonical_seconds,
        pack_seconds=pack_time,legacy_metrics=dict(result.snapshot.selection_metrics))
    return Evaluation('sf-evidence-segments-1',result.status,result.type,result.value,archive,metrics)


def evaluate(envelope,dataset,decision,*,directory,revision,opt_in=False,max_work=MAX_WORK):
    if opt_in is not True:raise EvidenceError('explicit segmented evidence opt-in required')
    binding=scope(envelope,dataset,decision,revision);arena=Arena(binding);arena.max_work=max_work
    result=executor.evaluate(envelope,dataset,decision,arena=arena,opt_in=True,max_work=max_work)
    return archive_result(result,directory,scope_data=binding,arena=arena)


def verify(evaluation):
    result=evaluation.archive.resolve()
    if (result.status,result.type,result.value)!=(evaluation.status,evaluation.type,evaluation.value):
        raise EvidenceError('evaluation/archive binding mismatch')
    if type(result.value) is not type(evaluation.value) or str(result.value)!=str(evaluation.value):
        raise EvidenceError('typed evaluation/archive value mismatch')
    binding=evaluation.archive.manifest['scope']
    if result.snapshot.decision!=binding['decision'] or result.snapshot.calendar_identity!=binding['calendar']['identity']:
        raise EvidenceError('snapshot decision/calendar scope mismatch')
    envelope=evaluation.archive.manifest['scope']['envelope']
    if integral.compile_graph(envelope).document!=result.snapshot.selection_graph:
        raise EvidenceError('archive graph/envelope mismatch')
    if integral._identities(envelope)['expression']!=result.snapshot.expression_identity:
        raise EvidenceError('archive expression identity mismatch')
    decision=timestamp(result.snapshot.decision)
    for group in retention.PROOF_FIELDS:
        for record in getattr(result.snapshot,group):
            calendar=getattr(record,'calendar_identity',None)
            if calendar not in (None,result.snapshot.calendar_identity):raise EvidenceError('incompatible proof calendar')
            for field in ('decision','available_at','anchor','confirmation','observed_until'):
                value=getattr(record,field,None)
                if value is not None and timestamp(value)>decision:
                    raise EvidenceError('invalid causal order: '+field)
            available=getattr(record,'available_at',None);anchor=getattr(record,'anchor',None)
            if available is not None and anchor is not None and timestamp(available)>timestamp(anchor):
                raise EvidenceError('availability after causal anchor')
    verify_bundle(result.snapshot)
    return result


def replay(evaluation,dataset,*,revision,directory):
    original=verify(evaluation)
    envelope=evaluation.archive.manifest['scope']['envelope']
    binding=scope(envelope,dataset,original.snapshot.decision,revision)
    from .evidence_segments_v1 import canonical
    import hashlib
    if hashlib.sha256(canonical(binding)).hexdigest()!=evaluation.archive.expected_scope:
        raise EvidenceError('dataset, revision, provenance or calendar mismatch')
    replayed=evaluate(envelope,dataset,original.snapshot.decision,directory=directory,revision=revision,opt_in=True)
    actual=verify(replayed)
    if (original.status,original.type,str(original.value))!=(actual.status,actual.type,str(actual.value)):
        raise EvidenceError('semantic replay result mismatch')
    for field in retention.PROOF_FIELDS:
        if getattr(original.snapshot,field)!=getattr(actual.snapshot,field):
            raise EvidenceError('semantic replay evidence mismatch: '+field)
    return True
