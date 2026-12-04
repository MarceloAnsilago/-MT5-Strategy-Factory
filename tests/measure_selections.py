"""Reproducible E-only costs. Capacity failures remain explicit, never raise quotas."""
from dataclasses import asdict
from decimal import Context,localcontext
from pathlib import Path
from time import perf_counter
import json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import selection_fixtures as f
from strategy_factory import indicator_library_v8 as lib,library_plan_v8 as plan
from strategy_factory.library_executor_v8 import _execute,EvaluationLimitError
from strategy_factory.admission_budget import HashBudget
from strategy_factory.research.integrated_context import IntegratedContext

def scenarios(ds,meta):
    h,c,d=f.h,f.c,f.d;docs={}
    def put(name,expr,nodes=None):docs[name]=f.document(ds.calendar,expr,nodes)
    put('single_time',f.select(clock='10:00'))
    put('multiple_times',h.op('sub',f.select(clock='10:00'),f.select(clock='09:00')))
    put('ordinals',h.op('sub',f.select(ordinal=3),f.select(ordinal=1)))
    put('windows',f.gate(windows=[dict(start='09:00',end='09:30'),dict(start='10:30',end='11:00')]))
    put('compound_selected',f.select(h.op('sub',h.ref('high'),h.ref('low')),ordinal=3))
    put('opening_range',h.op('sub',f.opening(),f.opening(series='low')))
    put('multitimeframe',f.select(f.c.series('value'),ordinal=13),f.indicator('EMA',2,tf='H1'))
    nodes={'volume':dict(kind='volume_source',instrument='PETR4',timeframe='M5',source=meta)}
    put('same_time_volume',f.rvol(sessions=3),nodes)
    put('same_ordinal_volume',f.rvol(sessions=3,match='ordinal'),nodes)
    doc=f.ichimoku(ds.calendar);doc['expression']=h.op('gt',h.ref(),h.op('max',f.aligned(),f.aligned('span_b')));docs['ichimoku_aligned']=doc
    put('temporal_interaction',d.atom(price=f.select(h.ref('high'),ordinal=1),reference='prior_open'))
    put('time_sequence',d.seq('count_true',f.gate(ordinals=[1,3,7,24]),8))
    return docs

def measure(document,ds,at):
    phases=[];began=perf_counter();envelope=lib.request(document,profile='composition_offline')
    variants=lib.alternatives(envelope,metrics=phases);validation=perf_counter()-began
    began=perf_counter();budget=HashBudget();graph=plan.demand(variants[0][1],budget=budget);plan.enforce(graph,'composition_offline',budget=budget)
    planning=perf_counter()-began;metrics={};context=None;context_seconds=0.0;began=perf_counter()
    try:
        with localcontext(Context(prec=34)):
            context_start=perf_counter()
            manifests=[n.specification['source'] for n in graph.nodes.values() if n.specification['kind']=='volume_source']
            context=IntegratedContext(ds,at,max_work=2000000,manifests=manifests,metrics=metrics)
            context_seconds=perf_counter()-context_start
            evaluation=_execute(graph,ds,at,opt_in=True,context=context,metrics=metrics,expression_identity=lib._identities(envelope)['expression'])
        snapshot=evaluation.snapshot
        report=dict(outcome=evaluation.status,value=str(evaluation.value),reasons=sorted({m.reason for m in snapshot.unavailable}),
            work=snapshot.work,modeled_entries=snapshot.temporary_peak_entries,estimated_bytes=snapshot.estimated_temporary_bytes,
            declared_queries=sum(x.get('kind') in f.contract.OPERATORS for x in walk(document['expression'])),
            declared_selection_queries=sum(x.get('kind') in f.contract.SELECTIONS for x in walk(document['expression'])),
            effective_queries=snapshot.temporal_queries,shared_queries=snapshot.temporal_shared,
            sessions_examined=metrics.get('sessions_examined',0),selected_observations=metrics.get('selected_observations',0),
            unique_selection_proofs=len(snapshot.selection_proofs),unique_temporal_proofs=len(snapshot.temporal_proofs),
            temporal_canonical_bytes=metrics.get('temporal_key_hash_bytes',0),metrics=metrics)
    except EvaluationLimitError as exc:report=dict(outcome='blocked_by_capacity',reason=str(exc),metrics=metrics,
        work=context.work if context is not None else None,required_entries_at_failure=metrics.get('blocked_required_entries'),
        temporal_canonical_bytes=metrics.get('temporal_key_hash_bytes',0),declared_queries=sum(x.get('kind') in f.contract.OPERATORS for x in walk(document['expression'])))
    report.update(validation_seconds=validation,planning_seconds=planning,execution_seconds=perf_counter()-began,admission=phases,
        context_seconds=context_seconds,selection_inclusive_seconds=metrics.get('selection_inclusive_seconds',0),
        source_proof_seconds=metrics.get('source_proof_seconds',0),vector_kernel_seconds=metrics.get('vector_kernel_seconds',0),
        interaction_proof_seconds=metrics.get('interaction_proof_seconds',0),canonicalization_seconds=metrics.get('sequence_canonicalization_seconds',0),
        memory='modeled entries, not RSS; 512 estimated bytes per entry')
    return report

def walk(n):
    yield n
    from strategy_factory.composition_graph import children
    for child in children(n):yield from walk(child)

def main():
    results={};documents={}
    for size in (600,2000):
        ds,at,meta,_=f.fixture(size,volume=True);docs=scenarios(ds,meta)
        results[str(size)]={name:measure(doc,ds,at) for name,doc in docs.items()}
        documents[str(size)]=docs
        print(size,{name:r['outcome'] for name,r in results[str(size)].items()},flush=True)
    payload=dict(version='sf-o12-6e-cost-1',date='2026-12-04',fixture='tests/selection_fixtures.py: 24 M5 per synthetic daily session; audited M1 OHLC and explicit volume sidecar',
        sizes=results,scenario_documents=documents,limits=dict(work=2000000,entries=100000,bytes_per_entry=512,combined_records=4096,joint_expansion=4096,temporal_canonical_bytes=1048576,canonical_value_bytes=131072),
        scale_history='F.3 5000 and A 1211 proofs/1MiB remain frozen diagnostics. No general retention refactor and no F execution.')
    (ROOT/'docs/SF_O12_6E_COST.json').write_text(json.dumps(payload,indent=2)+'\n',encoding='utf8')
    ds,at,meta,_=f.fixture(volume=True);docs=scenarios(ds,meta);examples={}
    for name,doc in docs.items():
        evaluation=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True)
        examples[name]=dict(document=doc,status=evaluation.status,value=str(evaluation.value),snapshot=asdict(evaluation.snapshot),
            ichimoku_alignment=lib.ichimoku_alignment_report(evaluation.snapshot) if name=='ichimoku_aligned' else None)
    (ROOT/'docs/SF_O12_6E_EXAMPLES.json').write_text(json.dumps(dict(version='sf-o12-6e-examples-1',fixture_count=48,examples=examples),indent=2)+'\n',encoding='utf8')

if __name__=='__main__':main()
