"""Focused G.2.1 comparison; one final sample of each pertinent arm, no 5,000 run."""
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import fields,is_dataclass,asdict
from decimal import Decimal
import gc,hashlib,json,sys,time,tracemalloc
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import psutil
import factory_integration_fixtures as f
import selection_fixtures as e
from temporal_fixtures import fixture
from measure_temporal import scenarios
from measure_factory_integration import performance_docs,partial
from measure_evidence_segments import measure as reference_measure,owned_size
from strategy_factory import evidence_stream as stream,indicator_library_v8 as integral,retention_executor_v1 as g1,evidence_v1 as g2
from strategy_factory.evidence_segments_v1 import canonical,EvidenceError
from strategy_factory.evidence_stream_store import LazyTuple


def plain(value):
    if is_dataclass(value):return {f.name:plain(getattr(value,f.name)) for f in fields(value)}
    if isinstance(value,(tuple,list,LazyTuple)):return [plain(v) for v in value]
    if isinstance(value,dict):return {k:plain(v) for k,v in value.items()}
    if isinstance(value,Decimal):return str(value)
    return value


def measure_new(document,dataset,decision,directory):
    env=integral.request(document,profile='composition_offline');process=psutil.Process()
    gc.collect();rss=process.memory_info().rss;tracemalloc.start();began=time.perf_counter()
    try:result=stream.evaluate(env,dataset,decision,directory=directory/'store',revision='fixture-1',opt_in=True)
    except (g1.EvaluationLimitError,EvidenceError) as exc:
        duration=time.perf_counter()-began;current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        return dict(status='capacity_blocked',reason=str(exc),seconds=duration,partial=partial(exc),
            python_current_bytes=current,python_peak_bytes=peak,rss_before=rss,rss_after=process.memory_info().rss),None
    duration=time.perf_counter()-began;current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    retained=owned_size(result)
    began=time.perf_counter();resolved=result.archive.resolve();metadata_time=time.perf_counter()-began
    began=time.perf_counter();records=[p for name in g1.PROOF_FIELDS for p in getattr(resolved.snapshot,name)]
    full_resolution=metadata_time+time.perf_counter()-began
    began=time.perf_counter();stream.verify(result);verification=time.perf_counter()-began
    began=time.perf_counter();stream.replay(result,dataset,revision='fixture-1',directory=directory/'replay');replay=time.perf_counter()-began
    encoded=[canonical(plain(p)) for p in records]
    return dict(status=result.status,value=str(result.value),seconds=duration,python_current_bytes=current,python_peak_bytes=peak,
        retained_python_object_graph_bytes=retained,rss_before=rss,rss_after=process.memory_info().rss,
        proofs_declared=len(records),unique_proof_payloads=len({hashlib.sha256(v).digest() for v in encoded}),
        expanded_proof_bytes=sum(map(len,encoded)),expanded_snapshot_bytes=len(json.dumps(plain(resolved),separators=(',',':')).encode()),
        resolution_metadata_seconds=metadata_time,resolution_seconds=full_resolution,
        verification_seconds=verification,replay_seconds=replay,resolution_work=result.archive.resolution_work,
        progressive_verification_peak_entries=result.archive.validation_peak_entries,metrics=result.metrics),resolved


def main():
    refresh='--refresh-new' in sys.argv
    output=dict(contract='sf-evidence-stream-1',sizes={},matrix={},
        semantics='One controlled final sample per arm; same synthetic fixture, fixed quotas, dataset built before tracing. Evaluation tracemalloc current/peak, partial owned Python object graph before verification, sampled RSS before evaluation/after resolution+verification+replay, modeled entries and storage are different quantities. New full-resolution time iterates every proof; metadata-only resolution is also shown. Encoding diagnostic JSON is outside runtime tracing/timing. No statistical speed claim.',
        larger_sizes=dict(tested_5000=False,justification='Lower bound for SMA5000: 60002 source-time/hash/slot/end entries, ignoring bar cache, evidence/index/memo; +10000 simultaneous vector cells +35028 frozen kernel scratch =105030 >100000. No admissibility demonstrated; no 5000/10000 run. G.4 remains unstarted.'))
    target=ROOT/'docs/SF_O12_6G21_COST.json'
    cached=json.loads(target.read_text()) if refresh else None
    if refresh:output['sampling_note']='New arm refreshed after fixing recursive AST lifetime and redundant replay decoding; completed frozen-reference samples preserved, missing reference samples completed. Independent exact comparisons and replay are covered by the consolidated suite.'
    for size in (600,2000):
        ds,at,meta=fixture(size);docs=performance_docs(ds,meta)
        docs={name:docs[name] for name in ('simple','ichimoku_multiple_buffers')}
        docs['temporal_vector_consumer']=e.adopt(scenarios(ds,meta)['temporal_vector_consumer'])
        cases={};output['sizes'][str(size)]=cases
        for name,doc in docs.items():
            arms={};completed={}
            with TemporaryDirectory() as tmp:
                for mode in ('integral','g1','g2','g21'):
                    if refresh and mode!='g21' and mode in cached['sizes'].get(str(size),{}).get(name,{}):
                        arms[mode]=cached['sizes'][str(size)][name][mode];completed[mode]=None;continue
                    directory=Path(tmp)/mode;directory.mkdir()
                    if mode=='g21':arms[mode],completed[mode]=measure_new(doc,ds,at,directory)
                    else:arms[mode],completed[mode]=reference_measure(doc,ds,at,mode,directory)
                    print(size,name,mode,arms[mode]['status'],flush=True)
                    cases[name]=arms;target.write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
                candidate=completed['g21']
                if candidate is not None:
                    for mode in ('integral','g1','g2'):
                        ref=completed[mode]
                        if ref is None:
                            if not refresh:arms[mode]['comparison']='not_comparable_capacity'
                            continue
                        assert (ref.status,ref.type,type(ref.value),str(ref.value))==(candidate.status,candidate.type,type(candidate.value),str(candidate.value))
                        assert all(getattr(ref.snapshot,k)==getattr(candidate.snapshot,k) for k in g1.PROOF_FIELDS)
                        arms[mode]['comparison']='exact_semantic_evidence'
            cases[name]=arms;target.write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    for n in range(1,29):
        item=f.case(n);env=integral.request(item['document'],profile='composition_offline')
        refs=[integral.evaluate(env,item['dataset'],item['decision'],opt_in=True),g1.evaluate(env,item['dataset'],item['decision'],opt_in=True)]
        with TemporaryDirectory() as tmp:
            prior=g2.evaluate(env,item['dataset'],item['decision'],directory=Path(tmp)/'g2',revision='fixture-1',opt_in=True);refs.append(g2.verify(prior))
            new=stream.evaluate(env,item['dataset'],item['decision'],directory=Path(tmp)/'new',revision='fixture-1',opt_in=True);actual=stream.verify(new)
            assert all((r.status,r.type,type(r.value),str(r.value))==(actual.status,actual.type,type(actual.value),str(actual.value)) for r in refs)
            assert all(getattr(r.snapshot,k)==getattr(actual.snapshot,k) for r in refs for k in g1.PROOF_FIELDS)
            output['matrix'][str(n)]=dict(title=item['title'],status='exact_against_integral_G1_G2',value=str(actual.value),fields=list(g1.PROOF_FIELDS),storage_bytes=new.metrics['storage_bytes'])
    output['complete']=True
    target.write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf8')


if __name__=='__main__':main()
