"""Single small representative samples; no scale/throughput benchmark."""
from pathlib import Path
import json,sys,time,tracemalloc
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_operational_memory as f
from strategy_factory import operational_memory_v1 as m


def main():
    req=f.a.cross();samples={}
    for name,options in (('capture',{}),('record_block',dict(max_records=5)),
                         ('memory_block',dict(max_entries=1)),('work_block',dict(max_work=1)),
                         ('evidence_block',dict(max_evidence_bytes=1))):
        memory=f.book(**options);tracemalloc.start();started=time.perf_counter()
        result=f.capture(memory,req);seconds=time.perf_counter()-started
        _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        samples[name]=dict(statuses=[r.status for r in result],cost=dict(memory.last_cost),
            seconds_with_tracing=seconds,python_peak_bytes=peak,events=len(memory.events),records=len(memory.records))
        if name=='capture':
            signal=result[0].value
            retry=f.capture(memory,req)
            samples['duplicate']=dict(statuses=[r.status for r in retry],cost=dict(memory.last_cost),
                events=len(memory.events),records=len(memory.records))
            query=memory.evaluate(req.consumer,req.decision,m.Op('mul',(m.Ref(f.key(signal,'SignalRange')),m.Literal('0.75'))),opt_in=True)
            samples['frozen_range_math']=dict(status=query.status,value=str(query.value.value),cost=dict(memory.last_cost))
            restored=memory.resolve(f.key(signal,'SignalCandle'),req.consumer,req)
            samples['evidence_resolution']=dict(status=restored.status,cost=dict(memory.last_cost))
    assert samples['capture']['statuses']==['accepted'] and samples['duplicate']['statuses']==['duplicate']
    for name in ('record_block','memory_block','work_block','evidence_block'):
        assert samples[name]['statuses']==['blocked'] and samples[name]['events']==samples[name]['records']==0
    for name in ('capture','duplicate','frozen_range_math','evidence_resolution'):
        cost=samples[name]['cost'];assert cost['work']<=2000000 and cost['entries']<=100000 and cost['evidence_bytes']<=1048576 and cost['evidence_references']<=4096
    report=dict(version='sf-operational-memory-cost-1',date='2026-12-06',samples=samples,
        limits=dict(combined_records=256,record_bytes=8192,signal_metadata_bytes=32768,entries=100000,
                    work_per_operation=2000000,evidence_bytes=1048576,evidence_references=4096,
                    observations_per_capture=8,query_nodes=32,query_depth=8),
        limitations=['Single small synthetic samples; no performance/scale claim.',
                    'Input evaluation/dataset construction outside timed region; supplied calculation is included in modeled combined cost.',
                    'Blocked cost is an attempted reservation, not accepted work/capacity.'])
    (ROOT/'docs/SF_O12_7B_COST.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(samples,ensure_ascii=False))


if __name__=='__main__':main()
