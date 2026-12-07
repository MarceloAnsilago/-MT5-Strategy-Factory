"""E.3 small isolated resource experiments, with physical safety guards."""
from pathlib import Path
from dataclasses import replace
from time import perf_counter
from unittest.mock import patch
import ast,hashlib,json,sys,tracemalloc
from types import MethodType
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import capacity_lab as lab
from test_capacity_lab import experiment
from test_pending_incremental import setup,p
from measure_operational_evidence import retained_python_bytes


def budget_components():
    """Owner-budget counters: scratch is not inferred from RSS differences."""
    from test_order_controls import fixture,command
    _,tape,source,ins,ops,_=fixture(2)
    model=lab.laboratory(source,lab.BALANCED,opt_in=True)
    original=model._budget;budgets=[];rows=[]
    def metered(instance):
        budget=original();budgets.append(budget);return budget
    model._budget=MethodType(metered,model)
    def record(cmd,t):
        result=lab.apply(model,cmd,t)
        budget=budgets[-1]
        rows.append(dict(command=getattr(cmd,'kind',type(cmd).__name__),cost=dict(result.cost),
            progressive_token_plus_chunk_peak=getattr(budget,'operational_scratch',0),
            sequential_B_budget_peak=getattr(budget,'bridge_peak',0),
            owner_progressive_serialization_traffic=getattr(budget,'serialized_traffic',0),
            source_residence_reserved=getattr(budget,'shared_source_reserved',False)))
        assert result.status not in ('blocked','rejected'),result.reason
    for cmd,t in ops:record(cmd,t)
    for index,kind in enumerate(('propose_cancel','cancel_started','cancel_rejected','propose_cancel','cancel_started','cancel_confirmed'),1):
        record(command(model,tape,kind,'control-'+str(index),tape.rows[-1].sequence+index),tape)
    return dict(version=lab.VERSION,profile=lab.events.plain(lab.BALANCED),rows=rows,
        quantities_not_additive=True,B_peak_includes_retained_candidate_and_scratch=True,
        traffic_is_cumulative_not_resident_bytes=True)


def fundamental(profile,with_checkpoint=False):
    started=perf_counter();samples=[];timings=[]
    original=lab.apply
    def measured(model,command,tape):
        samples.append(lab.safety(started))
        start=perf_counter();result=original(model,command,tape)
        timings.append(dict(command=getattr(command,'kind',type(command).__name__),seconds=perf_counter()-start,
            status=result.status,cost=dict(result.cost),records=model._record_count(model._head)))
        return result
    traced=profile==lab.BALANCED and not with_checkpoint
    if traced:tracemalloc.start()
    with patch.object(lab,'apply',measured):
        model,source,ops,results,cp,overhead=experiment(profile,checkpoint_after=3 if with_checkpoint else None)
    python_memory=tracemalloc.get_traced_memory() if traced else None
    if traced:tracemalloc.stop()
    sample=lab.physical()
    start=perf_counter()
    replay=lab.replay(source,ops[:-1] if results[-1].status=='blocked' else ops,
        results[:-1] if results[-1].status=='blocked' else results,profile)
    replay_seconds=perf_counter()-start
    assert replay['verified']
    extension=lab.verify_extension(model,cp) if cp else None
    used=dict(model.creation_cost)['work']+sum(dict(r.cost)['work'] for r in results)+sum(c['work'] for c in overhead)
    total_with_extension=used+(extension['cost']['work'] if extension else 0)
    assert total_with_extension<=profile.experiment_work
    counts=dict(physical=sample,python_tracemalloc_current_peak=python_memory,
        python_traced_window='this laboratory case; excludes objects allocated before start',
        retained_python_graph_bytes=retained_python_bytes(model),
        logical_head_bytes=len(lab.events.encoded(lab.events.plain(model._material(model._head)))),
        source_bytes=len(lab.events.encoded(lab.n.source_plain(model._source))))
    return dict(profile=lab.events.plain(profile),checkpoint=with_checkpoint,final_status=results[-1].status,
        reason=results[-1].reason,creation=dict(model.creation_cost),operations=timings,
        work_including_creation_and_checkpoint=used,work_including_extension_verification=total_with_extension,
        checkpoint_costs=overhead,extension_verification=extension,
        seconds_excluding_replay=perf_counter()-started-replay_seconds,replay=dict(verified=True,work=replay['work'],seconds=replay_seconds),
        measurements=counts,physical_samples=samples,
        states=lab.events.plain(model.states),pools=lab.events.plain(model.pools),
        results=lab.events.plain(results),published_seal=model._seal)


def growth(profile):
    _,ad,tape,source,ins=setup()
    start=perf_counter();model=lab.laboratory(source,profile,opt_in=True)
    work=dict(model.creation_cost)['work'];ops=[];results=[];rows=[];stop=None
    for index in range(1,129):
        try:sample=lab.safety(start)
        except RuntimeError as exc:
            stop=dict(operation=index,phase='physical_safety',reason=str(exc));break
        if work>=profile.experiment_work:
            stop=dict(operation=index,phase='experiment_work',work=work);break
        model._limits=(profile.records,min(profile.work,profile.experiment_work-work),profile.entries,profile.bytes)
        head,seal=model._head,model._seal
        checkpoint=index in (1,2,4,8,16,32,64,128)
        if checkpoint:tracemalloc.start()
        before=perf_counter()
        if index==1:
            cmd=ad;result=model.admit(cmd,tape)
        else:
            result,cmd,tape=p.evaluate(model,ins[0],tape.rows,(index-1)*1000)
        elapsed=perf_counter()-before
        py=tracemalloc.get_traced_memory() if checkpoint else None
        if checkpoint:tracemalloc.stop()
        work+=dict(result.cost)['work']
        row=dict(operation=index,status=result.status,reason=result.reason,cost=dict(result.cost),
            cumulative_work=work,seconds=elapsed,elapsed_sequence_seconds=perf_counter()-start,
            records=model._record_count(model._head),segments=len(model._head.records),
            unique_sources=1,references=dict(result.cost)['evidence_references'],
            physical=sample,python_operation_traced_current_peak=py,
            retained_python_graph_bytes=retained_python_bytes(model) if checkpoint else None,
            logical_head_bytes=len(lab.events.encoded(lab.events.plain(model._material(model._head)))))
        rows.append(row)
        if result.status in ('blocked','rejected'):
            assert model._head is head and model._seal==seal
            stop=dict(operation=index,phase='runtime',reason=result.reason,head_preserved=True);break
        ops.append((cmd,tape));results.append(result)
    # One full replay of the longest admitted prefix, not a quadratic benchmark
    # of every intermediate prefix. No tracemalloc overhead in this replay.
    replay_start=perf_counter()
    replay=lab.replay(source,tuple(ops),tuple(results),profile)
    replay_time=perf_counter()-replay_start
    points={str(index):next((r for r in rows if r['operation']==index),dict(status='not_run_after_stop')) for index in (1,2,4,8,16,32,64,128)}
    return dict(profile=lab.events.plain(profile),rows=rows,checkpoints=points,first_stop=stop,
        admitted=len(ops),replay=dict(verified=replay['verified'],work=replay['work'],seconds=replay_time,reason=replay.get('reason')),
        peak_python_is_per_checkpoint_operation=True,sequence_safety_seconds=120)


def inventory():
    names=['event_consumption_v1.py','operational_memory_v1.py','operational_transitions_v1.py',
        'operational_persistence_v1.py','order_intents_v1.py','order_lifecycle_v1.py','market_simulation_v1.py',
        'pending_orders_v1.py','pending_orders_incremental_v1.py','operational_evidence_v1.py',
        'order_controls_v1.py','admission_budget.py','composition_graph.py','expressions_v3.py',
        'evidence_segments_v1.py','evidence_stream_store.py','research/trading_calendar.py']
    records=[]
    for name in names:
        path=ROOT/'strategy_factory'/name;text=path.read_text(encoding='utf8');tree=ast.parse(text)
        constants=[];checks=[]
        for node in ast.walk(tree):
            if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and (t.id.startswith('MAX_') or t.id in ('TOTAL_BYTES','SEGMENT_BYTES','CHUNK')) for target in node.targets for t in ast.walk(target)):
                constants.append(dict(line=node.lineno,statement=ast.unparse(node)))
        for index,line in enumerate(text.splitlines(),1):
            if ('raise' in line or 'zip(' in line or 'max_' in line) and any(value in line for value in ('256','4096','128','100000','1048576','2000000','8192','32768')):
                checks.append(dict(line=index,statement=line.strip()))
        records.append(dict(path=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),constants=constants,additional_checks=checks))
    return dict(automated_inventory=records,scope='relevant operational/math/evidence paths; not exhaustive of all repository limits')


def main():
    physical=lab.physical();assert physical['available']
    cases=[fundamental(profile) for profile in lab.PROFILES]
    checkpoint=fundamental(lab.BALANCED,with_checkpoint=True)
    assert cases[0]['final_status']=='blocked' and cases[0]['reason']=='incremental bridge records'
    assert cases[1]['final_status']=='blocked' and cases[1]['reason']=='combined evidence bytes'
    assert cases[2]['final_status']=='controlled' and checkpoint['final_status']=='controlled'
    assert cases[2]['states']==checkpoint['states'] and cases[2]['pools']==checkpoint['pools']
    # Financial IDs/results are unchanged by a retained checkpoint; cost differs.
    for full,continued in zip(cases[2]['results'],checkpoint['results']):
        full=dict(full);continued=dict(continued);full.pop('cost');continued.pop('cost')
        assert full==continued
    curves=[growth(lab.CURRENT),growth(lab.BALANCED)]
    outputs=dict(MEASUREMENTS=dict(version=lab.VERSION,physical_initial=physical,cases=cases,
            checkpoint=checkpoint,approved_limits_modified=False),GROWTH=dict(version=lab.VERSION,curves=curves),
        LIMITS=inventory(),BUDGET_COMPONENTS=budget_components())
    for suffix,data in outputs.items():
        (ROOT/f'docs/SF_O12_8E3_{suffix}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(cases=[dict(profile=x['profile']['name'],status=x['final_status'],last=x['operations'][-1]['cost']) for x in cases],
        curves=[dict(profile=x['profile']['name'],admitted=x['admitted'],stop=x['first_stop'],replay=x['replay']) for x in curves])))


if __name__=='__main__':
    if '--scratch-only' in sys.argv:
        result=budget_components()
        (ROOT/'docs/SF_O12_8E3_BUDGET_COMPONENTS.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(json.dumps(result['rows'][-1]))
    else:main()
