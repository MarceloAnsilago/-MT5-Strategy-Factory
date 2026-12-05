"""Opt-in G.3 selected incremental mathematics and verifiable checkpoints."""
from time import perf_counter
from . import evidence_v1 as previous, incremental_executor as executor
from . import retention_executor_v1 as retention
from .evidence_stream_store import Arena,Archive,EvidenceError,LazyTuple,Reader
VERSION="sf-incremental-runtime-1"
from .evidence_segments_v1 import MAX_WORK,canonical
import hashlib


def scope(envelope,dataset,decision,revision):
    result=previous.scope(envelope,dataset,decision,revision)
    result['contract']=VERSION
    result['calendar_document']=None if dataset.calendar is None else dataset.calendar.document
    result['source_contract']={k:dataset.source.audit[k] for k in ('source_id','schema_version','timezone')}
    result['coverage_from']=dataset.first.isoformat()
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


def verify(evaluation):
    result=previous.verify(evaluation)
    verify_checkpoints(evaluation,result)
    return result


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
    original_cp=original.snapshot.selection_metrics.get('incremental_checkpoints',[])
    actual_cp=actual.snapshot.selection_metrics.get('incremental_checkpoints',[])
    if original_cp!=actual_cp:raise EvidenceError('incremental checkpoint/feed replay mismatch')
    return True


def verify_checkpoints(evaluation,result=None):
    from .incremental_math import restore,KERNELS
    from .research.trading_calendar import TradingCalendar
    from .research.causal_dataset import timestamp
    from . import indicator_library_v8 as library
    from .research import recurrent_indicators as kernels
    import json
    result=previous.verify(evaluation) if result is None else result
    scope=evaluation.archive.manifest['scope'];records=result.snapshot.selection_metrics.get('incremental_checkpoints',[])
    graph=library.compile_graph(scope['envelope']);nodes={n.identity:n for n in graph.nodes.values()}
    calendar=None if scope['calendar_document'] is None else TradingCalendar(scope['calendar_document'])
    if calendar is not None and calendar.identity!=scope['calendar']['identity']:raise EvidenceError('incremental calendar document mismatch')
    executes=calendar is not None and calendar.status(result.snapshot.decision)!='calendar_unknown'
    expected={n.identity for n in graph.nodes.values() if executes and n.specification.get('indicator') in KERNELS and n.specification['instrument']==scope['instrument']}
    if {r['node'] for r in records}!=expected or len(records)!=len(expected):raise EvidenceError('missing/duplicate incremental component checkpoint')
    reader=next((getattr(result.snapshot,k).reader for k in retention.PROOF_FIELDS if isinstance(getattr(result.snapshot,k),LazyTuple)),None)
    prior_work=0 if reader is not None else evaluation.archive.resolution_work
    reader=Reader(evaluation.archive) if reader is None else reader
    work=prior_work
    for record in records:
        node=nodes[record['node']];spec=node.specification
        if record['status'] not in ('stateless','not_started','checkpoint'):raise EvidenceError('invalid checkpoint lifecycle status')
        params={k:kernels.resolve(v,graph.document['parameters']) for k,v in spec['parameters'].items()}
        deps=[graph.nodes[p].buffers[b].identity for p,b in node.dependencies]
        if record['name']!=spec['indicator'] or record['parameters']!=params or record['graph_dependencies']!=deps:
            raise EvidenceError('incompatible checkpoint graph binding')
        if record['graph_warmup']!={b:m.warmup for b,m in node.buffers.items()}:raise EvidenceError('checkpoint warmup mismatch')
        if record['status'] in ('stateless','not_started'):
            if record['checkpoint'] is not None or record['pages']:raise EvidenceError('invalid non-resumable component state')
            if record['status']=='stateless' and record['name'] not in ('SF_DONCHIAN','SF_PRICE_MIDPOINT'):raise EvidenceError('stateful component checkpoint missing')
            continue
        cp=record['checkpoint'];binding=cp['spec']['binding']
        expected_binding=dict(binding,instrument=spec['instrument'],timeframe=spec['timeframe'],
            dataset_id=scope['source_contract']['source_id']+':'+scope['instrument'],revision=scope['revision'],calendar=scope['calendar'],
            provenance=dict(source_contract=scope['source_contract']['schema_version'],timezone=scope['source_contract']['timezone'],volume_sources=list(result.snapshot.volume_sources)),dependencies=deps)
        if binding!=expected_binding or timestamp(binding['origin'])<timestamp(scope['coverage_from']) or timestamp(cp['state']['last'])>timestamp(result.snapshot.decision):
            raise EvidenceError('checkpoint causal origin/provenance/revision mismatch')
        def prefix():
            ordinal=0
            for page in record['pages']:
                index=page['record']
                if bytes(reader.ids[index]).hex()!=page['identity']:raise EvidenceError('checkpoint input reference mismatch')
                rows=json.loads(reader.decode(index))
                if not isinstance(rows,list) or len(rows)>16:raise EvidenceError('invalid checkpoint input page')
                for row in rows:
                    if type(row) is not list or len(row)!=3:raise EvidenceError('incomplete checkpoint observation')
                    yield dict(at=row[0],value=row[1],reason=row[2],ordinal=ordinal)
                    ordinal+=1
        state=restore(cp,binding=expected_binding,prefix=prefix(),calendar=calendar)
        work+=state.work+2+(2*len(canonical(cp))+63)//64
        if work+reader.counter[0]>2_000_000:raise EvidenceError('checkpoint verification cumulative work limit')
    evaluation.archive.checkpoint_verification_work=work+reader.counter[0]
    return True
