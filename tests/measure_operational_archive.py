"""One directed E.6 growth run; stop on first real boundary, never expand quotas."""
from pathlib import Path
from time import perf_counter
import gc,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from strategy_factory import operational_archive_v1 as z
from strategy_factory.resource_safety_v1 import physical
from test_pending_incremental import setup,p,f
from measure_operational_evidence import retained_python_bytes


def main():
    _,ad,tape,source,ins=setup();directory=ROOT/'artifacts/SF_O12_8E6_GROWTH_FINAL_ARCHIVE'
    cold=z.Session(source,directory,profile=z.v.profiles.BALANCED,opt_in=True)
    start=perf_counter();rows=[];stop=None;admitted=0
    for i in range(1,129):
        if i==1:command=ad;candidate=tape
        else:
            ms=(i-1)*1000;quote=p.quote(ins[0],ms)
            candidate=f.tape(ins[0],tape.rows+(quote,),until=ms)
            command=z.w.d.Evaluation('evaluate-'+str(ms),quote.available_at,quote.observation_id)
        prior=cold._head;before=cold.cumulative_work;began=perf_counter()
        try:
            result=cold.apply(command,candidate)
            if result.status in ('blocked','rejected','unavailable'):raise z.ArchiveError(result.reason)
        except (z.ArchiveError,z.events.EvaluationLimitError,z.old.PersistenceError,RuntimeError) as exc:
            assert cold._head is prior
            stop=dict(operation=i,reason=str(exc),exception=type(exc).__name__,head_preserved=True)
            rows.append(dict(operation=i,status='blocked',reason=str(exc),cost=cold.last_cost,cumulative_work=cold.cumulative_work,
                             attempted_work=cold.cumulative_work-before,seconds=perf_counter()-began,physical=physical()))
            break
        tape=candidate;admitted=i
        assert all(s.remaining==10 and s.executed==0 and not s.fills for s in cold.states)
        if i in (1,32,64,128):
            gc.collect()
            rows.append(dict(operation=i,status=result.status,cost=cold.last_cost,cumulative_work=cold.cumulative_work,
                hot_python_bytes=retained_python_bytes(cold),seconds=perf_counter()-began,
                elapsed_seconds=perf_counter()-start,physical=physical()))
    # One semantic reconstruction of the largest admitted prefix, also supplies
    # the direct reachable-graph comparison while that transient engine exists.
    meter=cold._meter(True);audit_start=perf_counter();model,_=cold._rebuild(meter,audit_start)
    budget=model._owner._budget();model._owner._resident(budget,model._owner._head)
    assert model._owner._integrity(budget,model._owner._head)==model._owner._seal
    meter.engine(z.v.c._cost(budget),'audit',model._owner._record_count(model._owner._head))
    assert model.states==cold.states and model.pools==cold.pools
    hot_graph=retained_python_bytes(model);cold_graph=retained_python_bytes(cold)
    source_bytes=len(z.canonical(z.w.n.source_plain(model._owner._source)))
    logical_head=len(z.canonical(z.events.plain(model._owner._material(model._owner._head))))
    cold.verification_work+=meter.work
    audit=dict(verified=True,cost=meter.report(),seconds=perf_counter()-audit_start,
               hot_engine_python_graph=hot_graph,cold_session_python_graph=cold_graph,
               hot_source_canonical_bytes=source_bytes,hot_head_canonical_bytes=logical_head,
               cold_current_canonical_bytes=len(z.canonical(z.events.plain(cold._head.current))))
    assert cold_graph<hot_graph
    del model;gc.collect()
    files={p.relative_to(directory).as_posix():dict(bytes=p.stat().st_size,sha256=z.sha256(p.read_bytes()).hexdigest()) for p in directory.rglob('*') if p.is_file()}
    baseline=json.loads((ROOT/'docs/SF_O12_8E4_GROWTH.json').read_text(encoding='utf8'))
    result=dict(version=z.VERSION,profile=z.events.plain(cold.profile),admitted=admitted,first_stop=stop,points=rows,
        audit=audit,archive_directory=directory.relative_to(ROOT).as_posix(),anchor=z.ref_dict(cold._head.reference),
        physical_archive_bytes=cold.archive.physical_bytes(),files=files,
        historical_E4_balanced=baseline[1]['points'],workload='one Stop without activation, not 128 fills or independent orders',
        measurements_not_controlled_speed_benchmark=True,physical_final=physical())
    (ROOT/'docs/SF_O12_8E6_GROWTH.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(admitted=admitted,stop=stop,audit=audit,physical_archive_bytes=result['physical_archive_bytes'])))

if __name__=='__main__':main()
