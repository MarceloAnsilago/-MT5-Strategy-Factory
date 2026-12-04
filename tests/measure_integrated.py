"""F.3 capacity measurements with full originals and explicitly bound larger fixtures."""
from pathlib import Path
from copy import deepcopy
from decimal import localcontext
import json,sys,time,statistics,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from integrated_fixtures import *
from strategy_factory import library_plan_v3 as plan,library_executor_v3 as executor
from strategy_factory.research.integrated_context import IntegratedContext
from strategy_factory.history_audit import audit_snapshot
from strategy_factory import expressions_v4 as errors
from measure_library import elapsed,metric,DECIMAL


def partial_state(exception):
    """Read-only numeric telemetry from an interrupted trusted executor frame."""
    trace=exception.__traceback__
    while trace:
        frame=trace.tb_frame
        if frame.f_code.co_name=='_execute' and frame.f_globals.get('__name__')==executor.__name__:
            values=frame.f_locals;context=values.get('ctx')
            return dict(executed_nodes=len(values.get('counts',{})),
                completed_kernel_passes=[list(p) for p in values.get('passes',[])],
                requested_unique_buffers=sum(len(bs) for bs in values.get('requested',{}).values()),
                vector_cells_planned_before_abort=values.get('cells',0),
                modeled_peak_attempted_entries=values.get('temporary_peak',0),
                buffer_proofs=len(values.get('proofs',{})),source_proofs=len(context.proofs) if context else 0)
        trace=trace.tb_next
    return {}


def measure(doc,ds,at,*,samples=3,cache=True):
    all_samples=[];envelope=lib.request(doc,profile='composition_offline')
    for _ in range(samples):
        phases=[];ctx=None;execution={};sample={}
        try:
            variants,total=elapsed(lambda:lib.alternatives(envelope,metrics=phases));sample['admission_seconds']=total;sample['admission_phases']=phases
            graph,planning=elapsed(lambda:plan.demand(variants[0][1]));sample['planning_seconds']=planning
            complexity,budget_time=elapsed(lambda:plan.enforce(graph,envelope['profile']));sample['effective_check_seconds']=budget_time;sample['complexity']=complexity
            manifests={n.specification['source']['id']:n.specification['source'] for n in graph.nodes.values() if n.specification['kind']=='volume_source'}
            ctx,context_time=elapsed(lambda:IntegratedContext(ds,at,max_work=2_000_000,manifests=list(manifests.values()),metrics=execution));sample['context_seconds']=context_time
            began=time.perf_counter()
            with localcontext(DECIMAL):result=executor._execute(graph,ds,at,opt_in=True,context=ctx,metrics=execution,cache_ast_hashes=cache)
            sample['evaluation_including_proofs_seconds']=time.perf_counter()-began
            sample.update(metric(result));sample['outcome']='functional_available' if result.status=='available' else 'functional_unavailable'
            proof_seconds=execution.get('source_proof_seconds',0)+execution.get('buffer_proof_seconds',0)
            sample['proof_construction_seconds']=proof_seconds;sample['evaluation_excluding_measured_proofs_seconds']=sample['evaluation_including_proofs_seconds']-proof_seconds
            sample['proof_counts']=dict(source=len(result.snapshot.observations),buffer=len(result.snapshot.buffers))
            sample['requested_buffers']=sum(map(len,graph.requested.values()))
        except (errors.InvalidDocument,errors.EvaluationLimitError) as exc:
            capacity=isinstance(exc,errors.EvaluationLimitError) or any(word in str(exc) for word in ('limit','budget'))
            sample.update(outcome='blocked_by_capacity' if capacity else 'invalid_document_or_fixture',exception=type(exc).__name__,reason=str(exc),partial_work=ctx.work if ctx else None,partial_state=partial_state(exc))
            if ctx is not None:sample['partial_evaluation_seconds']=time.perf_counter()-began
            if ctx is not None:sample['partial_context_entries']=ctx.modeled_entries()
        sample['execution_profile']=execution;all_samples.append(sample)
        if sample['outcome']=='blocked_by_capacity':break
    output=dict(outcome=all_samples[-1]['outcome'],samples=all_samples,completed_samples=len(all_samples),cache_ast_hashes=cache)
    if output['outcome']=='functional_available':
        fields=['admission_seconds','planning_seconds','effective_check_seconds','context_seconds','evaluation_including_proofs_seconds','proof_construction_seconds','evaluation_excluding_measured_proofs_seconds']
        output['medians']={field:statistics.median(s[field] for s in all_samples) for field in fields}
    return output


def main():
    source=originals();output=dict(version='sf-o12-5f-3-cost-1',date='2026-12-04',synthetic_only=True,original_documents=source,
        original_document_sha256={name:hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':')).encode()).hexdigest() for name,d in source.items()},sizes={},
        note='Offline controlled profile only. Larger sizes rebind fixture coverage/calendar/source metadata, preserving every formula/condition/parameter. 512 bytes per modeled entry, not RSS. Proof timings are measured subintervals of evaluation; extrema inclusive timings overlap proof/lookup work. Audit and construction overlap and must not be added. Public envelope identity hashing excluded from internal execution timings.')
    for count in (600,2000,5000):
        (ds,at,meta),construction=elapsed(lambda:fixture(count));raw=h.snapshot_of(ds.source)
        _,audit=elapsed(lambda:audit_snapshot(raw,source_id='integrated_fixture',timezone_label='UTC',origin='synthetic_only'))
        size=dict(M5_observations=count,M1_rows=len(ds._bars),dataset_construction_including_audit_seconds=construction,isolated_price_audit_seconds=audit,scenarios={})
        assert len(ds._bars)==count*5
        for name,original in source.items():
            doc=adopt(original) if count==600 else bind(original,ds,meta)
            size['scenarios'][name]=measure(doc,ds,at)
            print(count,name,size['scenarios'][name]['outcome'],flush=True)
        output['sizes'][str(count)]=size
        if count==600:
            doc=adopt(source['Ichimoku']);output['extrema_recomputed_hash_control']=measure(doc,ds,at,cache=False)
            import test_volatility_indicators as vol
            probe=adopt(vol.document('DONCHIAN',dict(period=20,offset=1),ds.calendar,'upper'))
            size['scenarios']['Donchian_probe']=measure(probe,ds,at)
    (ROOT/'docs/SF_O12_5F_3_COST.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf8')
    return output

if __name__=='__main__':main()
