"""Small O12.7A cost samples only; no scale benchmark."""
from pathlib import Path
import json,sys,tempfile,time,tracemalloc
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from test_event_consumption import cross,request,consumer
from strategy_factory.event_consumption_v1 import Ledger,plain
from strategy_factory import retention_executor_v1,evidence_v1,evidence_stream,incremental
import selection_fixtures as f
import interaction_fixtures as i


def main():
    req=cross();samples={}
    for name,ledger,requests in (
        ('cross_first',Ledger(opt_in=True),[req]),
        ('cross_retry_batch',Ledger(opt_in=True),[req,req]),
        ('work_blocked',Ledger(opt_in=True,max_work=1),[req]),
        ('memory_blocked',Ledger(opt_in=True,max_entries=1),[req]),
        ('evidence_blocked',Ledger(opt_in=True,max_evidence_bytes=1),[req])):
        tracemalloc.start();start=time.perf_counter();result=ledger.consume(requests)
        seconds=time.perf_counter()-start;_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        samples[name]=dict(statuses=[a.status for a in result],cost=ledger.last_cost,
                           seconds=seconds,python_peak_bytes=peak,records=len(ledger.records))
    compatibility={}
    retained=retention_executor_v1.evaluate(req.envelope,req.dataset,req.decision,opt_in=True)
    compatibility['g1']=dict(value_equal=retained.value==req.evaluation.value,
        admission=Ledger(opt_in=True).consume([type(req)(req.envelope,req.dataset,retained,req.consumer,req.decision)])[0].status)
    for name,module in (('g2',evidence_v1),('g21',evidence_stream),('g3',incremental)):
        with tempfile.TemporaryDirectory() as tmp:
            ev=module.evaluate(req.envelope,req.dataset,req.decision,directory=Path(tmp)/name,revision='r1',opt_in=True)
            verified=module.verify(ev)
            compatibility[name]=dict(value_equal=ev.value==req.evaluation.value,verified=True,
                native_proofs_equal=plain(verified.snapshot.temporal_proofs)==plain(req.evaluation.snapshot.temporal_proofs),
                admission=Ledger(opt_in=True).consume([type(req)(req.envelope,req.dataset,ev,req.consumer,req.decision)])[0].status)
    rows=[i.bar(10,11,8,9)]*24+[i.bar(10,12,9,11)]*24
    ds,_,_,_=f.fixture(48,rows=rows);ledger=Ledger(opt_in=True);diagnostic=[]
    expr=i.temporal('cross_above',f.h.ref(tf='H1'),other=f.h.c(10,'price','PETR4'),tf='H1')
    for decision in ('2026-01-06T10:00:00Z','2026-01-06T10:05:00Z'):
        result=ledger.consume([request(expr,ds,decision)])[0]
        diagnostic.append(dict(status=result.status,event=plain(result.event),ordinal=result.ordinal,cost=dict(ledger.last_cost)))
    report=dict(version='sf-strategy-events-cost-1',date='2026-12-06',samples=samples,
        H1_M5_diagnostic=diagnostic,compatibility=compatibility,
        limitations=['Single small synthetic sample per case; timings with tracemalloc are not throughput benchmarks.',
                      'Evaluation supplied by caller is outside timed region, but its work/memory/proof costs are included in modeled budget.',
                      'Experimental runtime equivalence sampled only for one small crossing; admission remains integral-only.'])
    (ROOT/'docs/SF_O12_7A_COST.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(samples=samples,compatibility=compatibility),ensure_ascii=False))


if __name__=='__main__':main()
