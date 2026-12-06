"""Small C sequences, per-decision and cumulative cost; no scale benchmark."""
from pathlib import Path
import hashlib,json,sys,time,tracemalloc
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_operational_transitions as f
from strategy_factory import operational_transitions_v1 as t


def sample(engine,decision):
    tracemalloc.start();start=time.perf_counter();result=engine.step(decision)
    seconds=time.perf_counter()-start;_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    return result,dict(status=result.status,reason=result.reason,cost=dict(result.cost),
        seconds_with_tracing=seconds,python_peak_bytes=peak,phase=engine.state.phase,generation=engine.state.generation,
        native_events=len(engine.events),memory_records=len(engine.records),transitions=len(engine.receipts),
        transition_identity=result.receipt.identity if result.receipt else None)


def main():
    req=f.f.cross();simple=f.engine(req);first,capture=sample(simple,f.decision(req));_,duplicate=sample(simple,f.decision(req))
    req,d,seq=f.TransitionsAcceptance().sequence();engine=f.engine(req,d);rows=[]
    for dec in seq:
        result,row=sample(engine,dec);assert result.status=='applied',result.reason;rows.append(row)
    replay=t.replay(d,req.consumer,seq,opt_in=True)
    assert replay.verified and replay.state==engine.state and replay.receipts==engine.receipts and replay.records==engine.records
    left,right,priority=f.TransitionsAcceptance().simultaneous()
    both=t.Decision(left.decision,(t.Input('a',f.m.Capture(left)),t.Input('b',f.m.Capture(right))))
    _,simultaneous=sample(f.engine(left,priority),both)
    blocked_engine=f.engine(left,priority,max_work=160000);_,blocked=sample(blocked_engine,both)
    assert blocked['status']=='blocked' and not blocked_engine.events and not blocked_engine.receipts
    for row in [capture,duplicate,simultaneous]+rows:
        cost=row['cost'];assert cost['work']<=2000000 and cost['entries']<=100000 and cost['evidence_bytes']<=1048576 and cost['evidence_references']<=4096
    baseline_path=ROOT/'docs/SF_O12_7B_COST.json';baseline=json.loads(baseline_path.read_text(encoding='utf8'))
    result=dict(version='sf-operational-transitions-cost-1',date='2026-12-06',
        prior_B=dict(path='docs/SF_O12_7B_COST.json',sha256_lf=hashlib.sha256(baseline_path.read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
                     work=baseline['samples']['capture']['cost']['work'],measurement_repeated=False),
        single_capture=capture,duplicate=duplicate,simultaneous_priority=simultaneous,combined_work_block=blocked,
        sequence=dict(per_decision=rows,cumulative_decision_work=sum(r['cost']['work'] for r in rows),
                      cumulative_processed_bytes=sum(r['cost']['evidence_bytes'] for r in rows),
                      state_identity=engine.state.identity,transition_identities=[r.identity for r in engine.receipts]),
        replay=dict(verified=replay.verified,identities_equal=True,memory_equal=True,cumulative_work=replay.cumulative_work,
                    verification_cost=dict(replay.verification_cost),integrity_status=replay.integrity_status),
        limits=dict(entries=100000,work_per_decision=2000000,work_per_replay_call=2000000,evidence_bytes=1048576,
                    references=4096,combined_records=256,states=8,rules=16,inputs=8,active_aliases=8,audits=128,audit_bytes=32768,
                    transitions_per_decision=1),
        limitations=['Single small synthetic samples, not throughput or scale qualification.',
                     'Tracemalloc times/peaks separated from modeled work/entries; input evaluation construction outside timing but its model costs are included.',
                     'Cumulative processed bytes include repeated retained metadata and are not unique storage bytes.',
                     'Replay includes fresh proof validation and a budgeted chain-integrity operation; no persistent restore.'])
    (ROOT/'docs/SF_O12_7C_COST.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    evidence=dict(version=t.VERSION,diagnostic_only=True,persistent_restoration_contract=False,
        fixture='tests/test_operational_transitions.py:TransitionsAcceptance.sequence',
        source_closes=[9,11,9,11,12,13],definition=t.events.plain(d),consumer=t.events.plain(req.consumer),
        decisions=[q.at for q in seq],verified=replay.verified,final_state=t.events.plain(replay.state),
        receipts=t.events.plain(replay.receipts),identities_equal_to_independent_run=True,
        memory_equal_to_independent_run=True,
        proof_resolution='Reconstruct the original Requests with the named fixture; no import/restore API is defined.')
    (ROOT/'docs/SF_O12_7C_REPLAY.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(single_capture=capture['cost'],sequence_work=result['sequence']['cumulative_decision_work'],
                         replay_work=replay.cumulative_work,sequence_statuses=[r['status'] for r in rows],replay_verified=replay.verified,
                         blocked=blocked['status'])))


if __name__=='__main__':main()
