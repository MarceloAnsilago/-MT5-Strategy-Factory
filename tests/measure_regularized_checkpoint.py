"""One successor Stop curve; audit the issued 66-prefix, never rerun history."""
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gc,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from strategy_factory import regularized_checkpoint_v1 as a
from strategy_factory.resource_safety_v1 import physical
from test_pending_incremental import setup,p,f
from measure_operational_evidence import retained_python_bytes

def main():
    target=ROOT/'docs/SF_O12_8F21_GROWTH.json';directory=ROOT/'artifacts/SF_O12_8F21_GROWTH_ARCHIVE'
    if target.exists() or directory.exists():raise RuntimeError('single directed curve only')
    _,ad,tape,source,ins=setup();s=a.Session(source,directory,profile=a.v.profiles.BALANCED,resources=a.EXPERIMENTAL,opt_in=True)
    start=perf_counter();points=[];stop=None;admitted=0;reference=None;observed={};original=a.Session._meter
    def traced(session,verification=False):
        meter=original(session,verification);observed['meter']=meter;return meter
    with patch.object(a.Session,'_meter',traced),(ROOT/'artifacts/SF_O12_8F21_GROWTH.log').open('w',encoding='utf8') as log:
        for i in range(1,129):
            if i==1:cmd=ad;candidate=tape
            else:
                ms=(i-1)*1000;quote=p.quote(ins[0],ms);candidate=f.tape(ins[0],tape.rows+(quote,),until=ms)
                cmd=a.q.d.Evaluation('evaluate-'+str(ms),quote.available_at,quote.observation_id)
            cp=s.checkpoint;before=s.operational_work;began=perf_counter();resume=None;phase='resume';observed['meter']=None
            try:
                s=a.Session.resume(s.store,cp,trusted_anchor=s.anchor,resources=a.EXPERIMENTAL,opt_in=True);resume=s.last_cost
                observed['meter']=None;phase='apply';r=s.apply(cmd,candidate,expected_checkpoint=cp.root)
                if r.status in ('blocked','rejected','unavailable'):raise a.Error(r.reason)
            except (ValueError,RuntimeError,OSError) as exc:
                assert s.checkpoint==cp
                stop=dict(operation=i,phase=phase,reason=str(exc),exception=type(exc).__name__,head_preserved=True)
                points.append(dict(operation=i,status='blocked',cost=None if observed['meter'] is None else observed['meter'].report(),resume_cost=resume,
                    operational_work=s.operational_work,audit_work=s.audit_budget_work,combined_work=s.cumulative_work,attempted_work=s.operational_work-before,seconds=perf_counter()-began,physical=physical()));break
            tape=candidate;admitted=i
            if i==66:reference=s.checkpoint
            row=dict(operation=i,status=r.status,cost=s.last_cost,resume_cost=resume,operational_work=s.operational_work,audit_work=s.audit_budget_work,
                combined_work=s.cumulative_work,seconds=perf_counter()-began,archive_bytes=s.store.bytes,auditability=s.auditability())
            if i in (1,32,35,64,66,67,128):gc.collect();row.update(resident_python_bytes=retained_python_bytes(s),physical=physical())
            points.append(row);log.write(json.dumps(dict(operation=i,work=s.last_cost['work'],operational=s.operational_work))+'\n');log.flush()
    audit_rows=[];cursor=None;audit_start=perf_counter();before_op=s.operational_work;audit_stop=None
    audit_target=reference or s.checkpoint
    try:
        cursor=s.begin_audit(audit_target);audit_rows.append(dict(ordinal=0,cost=s.last_audit_cost,work=s.audit_budget_work,cursor=cursor.root))
        while not cursor.complete:
            cursor=s.advance_audit(cursor);audit_rows.append(dict(ordinal=len(cursor.verified)-1,cost=s.last_audit_cost,work=s.audit_budget_work,cursor=cursor.root))
        view=s.audit_view(cursor);assert view['verified'] and view['pending']==0
        assert all(x.executed==0 and x.remaining==10 and not x.fills for x in view['states'])
        audit=dict(target_ordinal=audit_target.ordinal,verified=True,pending=0,work=s.audit_budget_work,semantic_replay_work=s.audit_work,cursor=cursor.root)
    except (ValueError,RuntimeError,OSError) as exc:
        audit_stop=dict(reason=str(exc),exception=type(exc).__name__,cursor_preserved=cursor is None or s._audit==cursor)
        audit=dict(target_ordinal=audit_target.ordinal,verified=False,pending=None if cursor is None else audit_target.ordinal+1-len(cursor.verified),work=s.audit_budget_work,stop=audit_stop,failed_cost=getattr(s,'last_audit_cost',None))
    assert s.operational_work==before_op
    audit.update(advances=audit_rows,seconds=perf_counter()-audit_start,operational_work_unchanged=True)
    gc.collect();files={p.relative_to(directory).as_posix():dict(bytes=p.stat().st_size,sha256=a.old.sha256(p.read_bytes()).hexdigest()) for p in directory.rglob('*') if p.is_file()}
    value=dict(version=a.VERSION,resources=a.events.plain(a.EXPERIMENTAL),admitted=admitted,first_stop=stop,points=points,audit=audit,
        operational_work=s.operational_work,audit_work=s.audit_budget_work,combined_work=s.cumulative_work,
        archive_directory=directory.relative_to(ROOT).as_posix(),archive_bytes=s.store.bytes,files=files,resident_python_bytes=retained_python_bytes(s),
        physical_final=physical(),seconds=perf_counter()-start,current_checkpoint=s.checkpoint.root,reference_66=None if reference is None else reference.root,
        no_budget_resets=True,no_global_cache=True,no_operational_prefix_replay=True,
        historical=dict(E4_admitted=128,E6_admitted=34,F1_admitted=66,F1_record_attempt=1026,F2_admitted=66,F2_audit_completed_extensions=54,F2_audit_pending=12,F2_combined_work=64000005),
        workload='same historical single Stop without activation; admission is operation 1; resume before every operation',controlled_speed_benchmark=False)
    target.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(admitted=admitted,first_stop=stop,audit_target=audit_target.ordinal,audit_verified=audit['verified'],audit_stop=audit_stop,operational=s.operational_work,audit=s.audit_budget_work,combined=s.cumulative_work)))

if __name__=='__main__':main()
