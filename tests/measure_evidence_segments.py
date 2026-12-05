"""G.2 controlled samples; records, expanded hash work and all limits stay visible."""
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import asdict,is_dataclass,fields
import gc,hashlib,json,sys,time,tracemalloc
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import psutil
import factory_integration_fixtures as f
import selection_fixtures as e
from temporal_fixtures import fixture as temporal_fixture
from measure_temporal import scenarios,measure as historical_measure
from measure_factory_integration import performance_docs,partial
from strategy_factory import evidence_v1 as g,indicator_library_v8 as lib,retention_executor_v1 as one
from strategy_factory.evidence_segments_v1 import Arena,EvidenceError,canonical
from strategy_factory.research.selection_runtime import verify_bundle,replay_bundle


def owned_size(value,seen=None):
    seen=set() if seen is None else seen
    if id(value) in seen:return 0
    seen.add(id(value));total=sys.getsizeof(value)
    if isinstance(value,dict):return total+sum(owned_size(k,seen)+owned_size(v,seen) for k,v in value.items())
    if isinstance(value,(list,tuple,set,frozenset)):return total+sum(owned_size(v,seen) for v in value)
    if is_dataclass(value) and not isinstance(value,type):return total+sum(owned_size(getattr(value,f.name),seen) for f in fields(value))
    if isinstance(value,g.Archive):return total+owned_size(vars(value),seen)
    return total


def measure(document,dataset,decision,mode,directory):
    env=lib.request(document,profile='composition_offline');process=psutil.Process()
    gc.collect();rss_before=process.memory_info().rss;tracemalloc.start();began=time.perf_counter()
    try:
        if mode=='g2':result=g.evaluate(env,dataset,decision,directory=directory/'store',revision='fixture-1',opt_in=True)
        else:result=(lib.evaluate if mode=='integral' else one.evaluate)(env,dataset,decision,opt_in=True)
    except (one.EvaluationLimitError,EvidenceError) as exc:
        seconds=time.perf_counter()-began;current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        detail=partial(exc);trace=exc.__traceback__
        while trace:
            arena=trace.tb_frame.f_locals.get('arena')
            if isinstance(arena,Arena):
                detail.update(unique_records=len(arena.nodes),canonical_bytes=arena.bytes,
                    legacy_hash_bytes=arena.legacy_bytes,identity_hash_bytes=arena.hash_work_bytes,
                    evidence_work=arena.work,arena_modeled_entries=arena.modeled_entries)
                break
            trace=trace.tb_next
        return dict(status='capacity_blocked',reason=str(exc),seconds=seconds,partial=detail,
            python_current_bytes=current,python_peak_bytes=peak,rss_before=rss_before,rss_after=process.memory_info().rss),None
    seconds=time.perf_counter()-began;current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    retained=owned_size(result);metrics=result.metrics if mode=='g2' else dict(work=result.snapshot.work,modeled_peak=result.snapshot.temporary_peak_entries)
    began=time.perf_counter()
    if mode=='g2':resolved=result.archive.resolve()
    else:resolved=result
    resolution=time.perf_counter()-began
    began=time.perf_counter()
    if mode=='g2':g.verify(result)
    else:verify_bundle(result.snapshot)
    verification=time.perf_counter()-began
    began=time.perf_counter()
    if mode=='g2':g.replay(result,dataset,revision='fixture-1',directory=directory/'replay')
    else:(replay_bundle if mode=='integral' else one.replay_bundle)(result.snapshot,dataset)
    replay=time.perf_counter()-began
    records=[p for name in one.PROOF_FIELDS for p in getattr(resolved.snapshot,name)]
    encoded=[canonical(asdict(p)) for p in records]
    return dict(status=result.status,value=str(result.value),seconds=seconds,
        python_current_bytes=current,python_peak_bytes=peak,retained_python_object_graph_bytes=retained,
        rss_before=rss_before,rss_after=process.memory_info().rss,
        proofs_declared=len(records),unique_proof_payloads=len({hashlib.sha256(v).digest() for v in encoded}),
        expanded_proof_bytes=sum(map(len,encoded)),expanded_snapshot_bytes=len(json.dumps(asdict(resolved),default=str,separators=(',',':')).encode()),
        resolution_seconds=resolution,verification_seconds=verification,replay_seconds=replay,metrics=metrics),resolved


def dictionary_profiles():
    output={}
    for name,values in [('repeated',[dict(value='100',formula='EMA-1',origin='dataset-a',available='t')]*600),
                        ('distinct',[hashlib.sha256(str(i).encode()).hexdigest() for i in range(600)])]:
        arena=Arena(dict(dataset='fixture',revision='1'));root=arena.put(values)
        with TemporaryDirectory() as tmp:
            archive=arena.commit(Path(tmp)/'store',root)
            assert archive.resolve()==values
            output[name]=dict(before_bytes=len(canonical(values)),after_bytes=archive.storage_bytes,
                declared_records=arena.declared,unique_records=len(arena.nodes),references=arena.references,
                canonical_bytes=arena.bytes,identity_hash_bytes=arena.hash_work_bytes,work=arena.work)
    return output


def main():
    refresh='--refresh-g2' in sys.argv
    output=dict(contract='sf-evidence-segments-1',sizes={},matrix={},dictionary_profiles=dictionary_profiles(),
        semantics='Single controlled sample per arm; evaluation includes tracing overhead. Dataset construction excluded. RSS is before evaluation and after resolution/verification/replay, not peak. Object graph size is CPython getsizeof with shared objects counted once, before verification. Tracemalloc is evaluation-only Python current/peak. Modeled entries, stored bytes and expanded hash work are distinct; blocked arms are not functionally comparable.')
    cached=json.loads((ROOT/'docs/SF_O12_6G2_COST.json').read_text()) if refresh else None
    for size in (600,2000,5000):
        ds,at,meta=temporal_fixture(size)
        docs=performance_docs(ds,meta)
        selected={name:docs[name] for name in (('simple','ichimoku_multiple_buffers','multiple_buffers','selection') if size!=5000 else ('simple','ichimoku_multiple_buffers'))}
        selected['temporal_vector_consumer']=e.adopt(scenarios(ds,meta)['temporal_vector_consumer'])
        cases={}
        for name,document in selected.items():
            arms={};completed={}
            with TemporaryDirectory() as tmp:
                for mode in ('integral','g1','g2'):
                    if refresh and mode!='g2':
                        arms[mode]=cached['sizes'][str(size)][name][mode];completed[mode]=None
                        continue
                    folder=Path(tmp)/mode;folder.mkdir()
                    arms[mode],completed[mode]=measure(document,ds,at,mode,folder)
                    print(size,name,mode,arms[mode]['status'],flush=True)
                if completed['g2'] is not None:
                    for mode in ('integral','g1'):
                        ref=completed[mode]
                        if ref is None:
                            if not refresh:arms[mode]['comparison']='not_comparable_capacity'
                            continue
                        candidate=completed['g2']
                        assert (ref.status,ref.type,str(ref.value))==(candidate.status,candidate.type,str(candidate.value))
                        assert all(getattr(ref.snapshot,k)==getattr(candidate.snapshot,k) for k in one.PROOF_FIELDS)
                        arms[mode]['comparison']='exact_semantic_evidence'
            cases[name]=arms
        output['sizes'][str(size)]=cases
    ds,at,meta=temporal_fixture(2000)
    output['historical_A_2000']=cached['historical_A_2000'] if refresh else historical_measure(scenarios(ds,meta)['temporal_vector_consumer'],ds,at)
    if refresh:output['sampling_note']='Only G.2 samples refreshed after tightening cumulative-work guards and accounting for full identity-hash domain bytes and three bounded staging buffers; frozen integral/G.1 samples reused without repeating their evaluations. Exact semantic equivalence is independently tested by the consolidated suite.'
    for n in range(1,29):
        item=f.case(n);env=lib.request(item['document'],profile='composition_offline')
        refs=[lib.evaluate(env,item['dataset'],item['decision'],opt_in=True),one.evaluate(env,item['dataset'],item['decision'],opt_in=True)]
        with TemporaryDirectory() as tmp:
            result=g.evaluate(env,item['dataset'],item['decision'],directory=Path(tmp)/'a',revision='fixture-1',opt_in=True)
            actual=g.verify(result)
            assert all((r.status,r.type,str(r.value))==(actual.status,actual.type,str(actual.value)) for r in refs)
            assert all(getattr(r.snapshot,k)==getattr(actual.snapshot,k) for r in refs for k in one.PROOF_FIELDS)
            output['matrix'][str(n)]=dict(title=item['title'],status='exact_semantic_evidence',value=str(actual.value),new_root=result.archive.expected_root,
                fields=list(one.PROOF_FIELDS),legacy_ids_preserved=True,storage_bytes=result.metrics['storage_bytes'])
    (ROOT/'docs/SF_O12_6G2_COST.json').write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf8')


if __name__=='__main__':main()
