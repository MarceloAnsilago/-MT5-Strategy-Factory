"""Controlled G.1 comparison; budgets and frozen evidence are never rewritten."""
from pathlib import Path
import sys,json,time,tracemalloc,gc
from dataclasses import asdict
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import psutil
import selection_fixtures as e
import factory_integration_fixtures as f
from integrated_fixtures import catalogue
from measure_factory_integration import performance_docs,partial
from strategy_factory import indicator_library_v8 as lib,retention_executor_v1 as experimental
from strategy_factory.research.selection_runtime import verify_bundle,replay_bundle


def measure(doc,ds,at,experimental_mode):
    env=lib.request(doc,profile='composition_offline');graph=lib.compile_graph(env)
    union={}
    for name,buffers in graph.requested.items():union.setdefault(graph.nodes[name].identity,set()).update(buffers)
    planned_buffers=sum(map(len,union.values()))
    process=psutil.Process();gc.collect();rss=process.memory_info().rss
    tracemalloc.start();started=time.perf_counter()
    try:
        result=(experimental.evaluate if experimental_mode else lib.evaluate)(env,ds,at,opt_in=True)
    except experimental.EvaluationLimitError as exc:
        seconds=time.perf_counter()-started
        current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        return dict(status='capacity_blocked',reason=str(exc),partial=partial(exc),seconds=seconds,
                    python_current_bytes=current,python_peak_bytes=peak,rss_before=rss,rss_after=process.memory_info().rss),None
    seconds=time.perf_counter()-started
    current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    s=result.snapshot;m=s.selection_metrics
    snapshot_data=asdict(s)
    proofs={k:snapshot_data[k] for k in experimental.PROOF_FIELDS}
    began=time.perf_counter();verify_bundle(s);verification=time.perf_counter()-began
    began=time.perf_counter()
    (experimental.replay_bundle if experimental_mode else replay_bundle)(s,ds)
    replay=time.perf_counter()-began
    return dict(status=result.status,value=str(result.value),seconds=seconds,
        python_current_bytes=current,python_peak_bytes=peak,rss_before=rss,rss_after=process.memory_info().rss,
        modeled_peak_entries=s.temporary_peak_entries,vector_cells_end=s.vector_cells,
        vector_peak_cells=m.get('peak_vector_cells',s.vector_cells),
        planned_buffers=planned_buffers,
        retained_buffers=m.get('retained_buffers',planned_buffers),
        released_buffers=planned_buffers-m.get('retained_buffers',planned_buffers),
        released_nodes=m.get('released_nodes',0),released_cells=m.get('released_cells',0),
        scratch_peak_entries=m.get('scratch_peak_entries'),work=s.work,
        proof_count=sum(len(v) for v in proofs.values()),
        proof_bytes=len(json.dumps(proofs,default=str,separators=(',',':')).encode()),
        verification_seconds=verification,replay_seconds=replay),result


def main():
    output={'contract':'sf-retention-1','sizes':{},'matrix':{},'memory_semantics':
        'Dataset prebuilt outside tracing; evaluation tracemalloc current/peak are Python allocations, RSS before/after are samples, modeled entries are conservative budget units (512 estimated bytes), not measured bytes. Timings include tracemalloc overhead; single controlled sample per arm, no speed significance claim.'}
    for count in (600,2000,5000):
        cal=e.h.calendar_doc('selection_fixture','2026-01-05','2027-01-05',
            [dict(id='main',segments=[e.h.segment('09:00','11:00')])],days=range(7))
        ds,at,meta,_=e.fixture(count,volume=True,caldoc=cal if count==5000 else None)
        docs=performance_docs(ds,meta)
        if count==600:
            cat=catalogue(ds.calendar,meta)
            for name in ('TEMA','MACD','DONCHIAN','ADX_GENERIC','SUPERTREND'):
                docs[name]=e.adopt(cat[name])
        else:
            docs={k:docs[k] for k in ('simple','compound','ichimoku_multiple_buffers','multiple_buffers')}
        cases={}
        for name,doc in docs.items():
            baseline,a=measure(doc,ds,at,False);candidate,b=measure(doc,ds,at,True)
            equivalence='not_comparable_capacity' if a is None or b is None else 'exact'
            if a is not None and b is not None:
                assert (a.status,a.type,str(a.value))==(b.status,b.type,str(b.value))
                assert all(getattr(a.snapshot,k)==getattr(b.snapshot,k) for k in experimental.PROOF_FIELDS)
            cases[name]=dict(integral=baseline,experimental=candidate,equivalence=equivalence)
            print(count,name,baseline['status'],candidate['status'],flush=True)
        output['sizes'][str(count)]=cases
    for number in range(1,29):
        item=f.case(number);env=lib.request(item['document'],profile='composition_offline')
        a=lib.evaluate(env,item['dataset'],item['decision'],opt_in=True)
        b=experimental.evaluate(env,item['dataset'],item['decision'],opt_in=True)
        assert (a.status,a.type,str(a.value))==(b.status,b.type,str(b.value))
        assert all(getattr(a.snapshot,k)==getattr(b.snapshot,k) for k in experimental.PROOF_FIELDS)
        output['matrix'][str(number)]=dict(title=item['title'],status='exact',proof_fields=list(experimental.PROOF_FIELDS),
            value=str(b.value),type=asdict(b.type),work_equal=a.snapshot.work==b.snapshot.work,
            released_cells=b.snapshot.selection_metrics.get('released_cells',0))
    (ROOT/'docs/SF_O12_6G1_COST.json').write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf8')


if __name__=='__main__':main()
