"""One F.1 growth measurement, unchanged historical workload and capacity gates."""
from pathlib import Path
from time import perf_counter
import gc,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from strategy_factory import semantic_checkpoint_v1 as q
from strategy_factory.resource_safety_v1 import physical
from test_pending_incremental import setup,p,f
from measure_operational_evidence import retained_python_bytes

def main():
    target=ROOT/'docs/SF_O12_8F1_GROWTH.json'
    if target.exists():raise RuntimeError('directed growth already measured')
    _,ad,tape,source,ins=setup();s=q.Session(source,profile=q.v.profiles.BALANCED,opt_in=True)
    start=perf_counter();rows=[];stop=None;admitted=0
    for i in range(1,129):
        if i==1:command=ad;candidate=tape
        else:
            ms=(i-1)*1000;quote=p.quote(ins[0],ms)
            candidate=f.tape(ins[0],tape.rows+(quote,),until=ms)
            command=q.d.Evaluation('evaluate-'+str(ms),quote.available_at,quote.observation_id)
        prior=s.checkpoint;before=s.cumulative_work;began=perf_counter();resume_cost=None
        try:
            s=q.Session.resume(s.store,prior,trusted_anchor=s.anchor,opt_in=True);resume_cost=s.last_cost
            result=s.apply(command,candidate,expected_checkpoint=prior.root)
            if result.status in ('blocked','rejected','unavailable'):raise q.CheckpointError(result.reason)
        except (q.CheckpointError,q.events.EvaluationLimitError,q.codec_base.old.PersistenceError,RuntimeError) as exc:
            assert s.checkpoint==prior
            stop=dict(operation=i,reason=str(exc),exception=type(exc).__name__,head_preserved=True)
            rows.append(dict(operation=i,status='blocked',resume_cost=resume_cost,cost=s.last_cost,
                cumulative_work=s.cumulative_work,attempted_work=s.cumulative_work-before,seconds=perf_counter()-began,physical=physical()))
            break
        tape=candidate;admitted=i
        rows.append(dict(operation=i,status=result.status,resume_cost=resume_cost,cost=s.last_cost,
            cumulative_work=s.cumulative_work,delta_B=s.last_verified_delta,seconds=perf_counter()-began,
            arena_bytes=s.store.bytes,elapsed_seconds=perf_counter()-start,
            **(dict(resident_session_python_bytes=retained_python_bytes(s),physical=physical()) if i in (1,32,35,64,128) else {})))
        print(json.dumps(dict(operation=i,work=s.last_cost['work'],cumulative=s.cumulative_work)),flush=True)
    audit_start=perf_counter()
    try:
        audit=s.audit();assert audit['verified']
        audit={k:v for k,v in audit.items() if k not in ('states','pools')}
    except (q.events.EvaluationLimitError,q.codec_base.old.PersistenceError,RuntimeError) as exc:
        audit=dict(verified=False,blocked=True,reason=str(exc))
    audit['seconds']=perf_counter()-audit_start;gc.collect()
    value=dict(version=q.VERSION,profile=q.events.plain(s.profile),admitted=admitted,first_stop=stop,points=rows,audit=audit,
        total_work_including_audit=s.cumulative_work,operational_work=s.store.work,verification_work=s.store.verification_work,
        arena_bytes=s.store.bytes,resident_session_python_bytes=retained_python_bytes(s),nodes=len(s.store.nodes),
        certificate=s.checkpoint.root,physical_final=physical(),seconds=perf_counter()-start,
        workload='historical single Stop monitoring without activation; admission counts as operation 1',
        historical_E6=dict(admitted=34,blocked_operation=35,attempted_work=4000657,reconstruction=3377139,forward=150345,
            materialized_python_bytes=279041,cold_session_python_bytes=30041),
        no_operational_prefix_replay=True,E6_physical_integration=False,controlled_speed_benchmark=False)
    target.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(admitted=admitted,stop=stop,audit=audit)))

if __name__=='__main__':main()
