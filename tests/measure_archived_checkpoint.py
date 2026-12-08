"""One F.2 growth curve, no historical benchmark reruns or quota changes."""
from pathlib import Path
from time import perf_counter
import gc,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from strategy_factory import archived_checkpoint_v1 as a
from strategy_factory.resource_safety_v1 import physical
from test_pending_incremental import setup,p,f
from measure_operational_evidence import retained_python_bytes

def main():
    target=ROOT/'docs/SF_O12_8F2_GROWTH.json';directory=ROOT/'artifacts/SF_O12_8F2_GROWTH_ARCHIVE'
    if target.exists() or directory.exists():raise RuntimeError('one directed growth only')
    _,ad,tape,source,ins=setup();s=a.Session(source,directory,profile=a.v.profiles.BALANCED,opt_in=True)
    start=perf_counter();points=[];stop=None;admitted=0
    with (ROOT/'artifacts/SF_O12_8F2_GROWTH.log').open('w',encoding='utf8') as log:
        for i in range(1,129):
            if i==1:cmd=ad;candidate=tape
            else:
                ms=(i-1)*1000;quote=p.quote(ins[0],ms);candidate=f.tape(ins[0],tape.rows+(quote,),until=ms)
                cmd=a.q.d.Evaluation('evaluate-'+str(ms),quote.available_at,quote.observation_id)
            cp=s.checkpoint;before=s.cumulative_work;began=perf_counter();resume=None
            try:
                s=a.Session.resume(s.store,cp,trusted_anchor=s.anchor,opt_in=True);resume=s.last_cost
                r=s.apply(cmd,candidate,expected_checkpoint=cp.root)
                if r.status in ('blocked','rejected','unavailable'):raise a.Error(r.reason)
            except (ValueError,RuntimeError,OSError) as exc:
                assert s.checkpoint==cp;stop=dict(operation=i,reason=str(exc),exception=type(exc).__name__,head_preserved=True)
                points.append(dict(operation=i,status='blocked',cost=s.last_cost,resume_cost=resume,cumulative_work=s.cumulative_work,
                    attempted_work=s.cumulative_work-before,seconds=perf_counter()-began,physical=physical()));break
            tape=candidate;admitted=i
            row=dict(operation=i,status=r.status,cost=s.last_cost,resume_cost=resume,cumulative_work=s.cumulative_work,
                seconds=perf_counter()-began,archive_bytes=s.store.bytes,delta_B=s.last_verified_delta)
            if i in (1,32,35,64,66,67,128):
                gc.collect();row.update(resident_python_bytes=retained_python_bytes(s),physical=physical())
            points.append(row);log.write(json.dumps(dict(operation=i,work=s.last_cost['work'],cumulative=s.cumulative_work))+'\n');log.flush()
    audit_rows=[];cursor=None;audit_start=perf_counter();audit_stop=None
    try:
        cursor=s.begin_audit();audit_rows.append(dict(ordinal=0,cost=s.last_audit_cost,cumulative_work=s.cumulative_work,cursor=cursor.root))
        while not cursor.complete:
            previous=cursor;cursor=s.advance_audit(cursor)
            audit_rows.append(dict(ordinal=len(cursor.verified)-1,cost=s.last_audit_cost,cumulative_work=s.cumulative_work,cursor=cursor.root))
        view=s.audit_view(cursor);assert view['verified'] and view['pending']==0
        assert all(x.executed==0 and x.remaining==10 and not x.fills for x in view['states'])
        audit=dict(verified=True,pending=0,work=s.audit_work,cursor=cursor.root,state_hash=cursor.state_hash)
    except (ValueError,RuntimeError,OSError) as exc:
        audit_stop=dict(reason=str(exc),exception=type(exc).__name__,cursor_preserved=cursor is None or s._audit==cursor)
        audit=dict(verified=False,pending=None if cursor is None else s.checkpoint.ordinal+1-len(cursor.verified),work=s.audit_work,stop=audit_stop,
            failed_cost=getattr(s,'last_audit_cost',None))
    audit['advances']=audit_rows;audit['seconds']=perf_counter()-audit_start;gc.collect()
    files={p.relative_to(directory).as_posix():dict(bytes=p.stat().st_size,sha256=a.sha256(p.read_bytes()).hexdigest()) for p in directory.rglob('*') if p.is_file()}
    value=dict(version=a.VERSION,profile=a.events.plain(s.profile),admitted=admitted,first_stop=stop,points=points,audit=audit,
        total_work=s.cumulative_work,operational_work=s.store.work,verification_work=s.store.verification_work,
        archive_directory=directory.relative_to(ROOT).as_posix(),archive_bytes=s.store.bytes,files=files,
        resident_python_bytes=retained_python_bytes(s),no_payload_arena=True,no_operational_prefix_replay=True,
        physical_final=physical(),seconds=perf_counter()-start,checkpoint=s.checkpoint.root,
        orphan_envelopes=s.store.orphans,unpublished_nodes=len(s.store.locators)-len(s.store.steps)-1-len(s.store.datasets),
        historical=dict(E4_admitted=128,E6_admitted=34,E6_blocked_work=4000657,F1_admitted=66,F1_blocked_records=1026,
            F1_operation_35_apply=396385,F1_full_audit_66_attempt=4000158,F1_arena_bytes=828161,F1_resident_python_bytes=911509),
        workload='same historical Stop without activation; admission is operation 1; resume before every operation',controlled_speed_benchmark=False)
    target.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(admitted=admitted,first_stop=stop,audit_verified=audit['verified'],audit_stop=audit_stop,total_work=s.cumulative_work,resident_python_bytes=value['resident_python_bytes'],archive_bytes=value['archive_bytes'])))

if __name__=='__main__':main()
