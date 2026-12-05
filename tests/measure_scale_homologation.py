"""G.4 bounded progressive qualification; old measurements remain immutable."""
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import asdict
import gc, hashlib, json, statistics, sys, time, tracemalloc
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import psutil
import selection_fixtures as e
import factory_integration_fixtures as f
from temporal_fixtures import fixture
from measure_temporal import scenarios
from measure_factory_integration import performance_docs, partial
from integrated_fixtures import catalogue
from strategy_factory import incremental as g3, evidence_stream as g21
from strategy_factory import indicator_library_v8 as lib, retention_executor_v1 as integral
from strategy_factory.evidence_segments_v1 import EvidenceError, canonical

TARGET=ROOT/'docs/SF_O12_6G4_CAPACITY.json'
NAMES=('simple','recursive','compound','obv_ema','ADX_GENERIC','multiple_buffers',
       'DONCHIAN','ichimoku_multiple_buffers','delta_sma','sequence','structure',
       'interaction','multitimeframe','ATR')


def read(path):return json.loads((ROOT/path).read_text(encoding='utf8'))
def sha(path):return hashlib.sha256((ROOT/path).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def save(output):TARGET.write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf8')


def static_bound(n):
    # This applies only to these dense M1 -> M5 fixtures, not arbitrary candles.
    lower=10*n+1
    return dict(status='static_blocked' if lower>100000 else 'not_proven_blocked',
                lower_bound_entries=lower,ceiling=100000,
                basis='5 M1 rows per M5 observation, two retained source arrays plus one live entry; excludes slots, outputs, memo, proofs and scratch',
                executed=False,fixture='dense synthetic M1 to M5')


def documents(n):
    ds,at,meta=fixture(n)
    docs=performance_docs(ds,meta);cat=catalogue(ds.calendar,meta)
    for name in ('ADX_GENERIC','DONCHIAN','ATR'):docs[name]=e.adopt(cat[name])
    docs['delta_sma']=e.adopt(scenarios(ds,meta)['temporal_vector_consumer'])
    # Build the original OBV chain on this same dataset/calendar.
    item=f.case(5);doc=item['document'];doc['calendar']=dict(version='sf-calendar-1',identity=ds.calendar.identity)
    doc['nodes']['volume']['source']=meta
    from datetime import timedelta
    from strategy_factory.research.causal_dataset import timestamp
    doc['nodes']['obv']['parameters']['origin']=(timestamp(meta['coverage_from'])+timedelta(minutes=5)).isoformat()
    # The typed zero in the slope comparison carries the same volume provenance.
    doc['expression']['args'][1]['args'][1]['volume']=meta
    docs['obv_ema']=doc
    return ds,at,{k:docs[k] for k in NAMES}


def exact(a,b):
    assert (a.status,a.type,type(a.value),str(a.value))==(b.status,b.type,type(b.value),str(b.value))
    for name in integral.PROOF_FIELDS:
        assert getattr(a.snapshot,name)==getattr(b.snapshot,name),name
    return dict(status='exact',proof_fields=list(integral.PROOF_FIELDS),value_type=True,unavailable=a.snapshot.unavailable==b.snapshot.unavailable)


def sample(doc,ds,at,mode,directory,*,traced=False):
    module={'g3':g3,'g21':g21}[mode]
    env=lib.request(doc,profile='composition_offline');proc=psutil.Process();gc.collect()
    result=dict(runtime=mode,instrumentation='tracemalloc_evaluation_only' if traced else 'untraced',
                rss_before=proc.memory_info().rss,phase='evaluation',status='pending')
    phase='evaluation';began=time.perf_counter()
    if traced:tracemalloc.start()
    try:
        evaluated=module.evaluate(env,ds,at,directory=directory/'store',revision='fixture-1',opt_in=True)
        result['evaluation_seconds']=time.perf_counter()-began
        if traced:
            result['python_current_bytes'],result['python_peak_bytes']=tracemalloc.get_traced_memory();tracemalloc.stop()
        else:result.update(python_current_bytes=None,python_peak_bytes=None)
        result['rss_after_evaluation']=proc.memory_info().rss
        metrics=evaluated.metrics;m=metrics['legacy_metrics']
        result['metrics']={k:metrics[k] for k in ('combined_modeled_peak','evaluation_modeled_peak','storage_bytes','canonical_bytes','total_work','evidence_work','declared_records','unique_records','segments')}
        result.update(scratch=m.get('scratch_peak_entries'),retained_vectors=m.get('retained_vector_cells'),
                      state_peak_entries=m.get('incremental_state_peak_entries',0),
                      fallbacks=m.get('integral_fallback_nodes',[]),
                      checkpoint_bytes=sum(len(canonical(r['checkpoint'])) for r in m.get('incremental_checkpoints',[]) if r['checkpoint'] is not None),
                      checkpoint_feed_bytes=sum(r['input_bytes'] for r in m.get('incremental_checkpoints',[])))
        phase='verification';began=time.perf_counter();resolved=module.verify(evaluated)
        result['verification_seconds']=time.perf_counter()-began
        result['verification_work']=getattr(evaluated.archive,'checkpoint_verification_work',evaluated.archive.resolution_work)
        result['proof_counts']={k:len(getattr(resolved.snapshot,k)) for k in integral.PROOF_FIELDS}
        result['unavailable_reasons']=sorted({x.reason for x in resolved.snapshot.unavailable})
        phase='replay';began=time.perf_counter()
        assert module.replay(evaluated,ds,revision='fixture-1',directory=directory/'replay')
        result['replay_seconds']=time.perf_counter()-began
        result.update(status=resolved.status,phase='complete',value=str(resolved.value),value_type=asdict(resolved.type),replay=True,verified=True)
        result['rss_after_replay']=proc.memory_info().rss
        return result,evaluated
    except (EvidenceError,integral.EvaluationLimitError) as exc:
        result.update(status='observed_blocked',phase=phase,reason=str(exc),failed_phase_seconds=time.perf_counter()-began,partial=partial(exc),rss_after_failure=proc.memory_info().rss)
        if traced and tracemalloc.is_tracing():
            result['python_current_bytes'],result['python_peak_bytes']=tracemalloc.get_traced_memory();tracemalloc.stop()
        return result,None
    finally:
        if traced and tracemalloc.is_tracing():tracemalloc.stop()


def summarize(samples):
    groups={}
    for row in samples:
        key=(row['scenario'],row['runtime'],row['instrumentation'])
        groups.setdefault(key,[]).append(row)
    output=[]
    for key,rows in sorted(groups.items()):
        assert len(rows)==3 and all(r['phase']=='complete' for r in rows),key
        stats={}
        for name in ('evaluation_seconds','verification_seconds','replay_seconds'):
            vals=[r[name] for r in rows]
            stats[name]=dict(min=min(vals),median=statistics.median(vals),max=max(vals),sample_stdev=statistics.stdev(vals))
        output.append(dict(scenario=key[0],runtime=key[1],instrumentation=key[2],samples=3,statistics=stats))
    return output


def historical():
    cells=[]
    for stem in ('6G1','6G2','6G21','6G3'):
        path='docs/SF_O12_'+stem+'_COST.json';d=read(path)
        for size,cases in d['sizes'].items():
            for name,arms in cases.items():
                name='delta_sma' if name=='temporal_vector_consumer' else name
                for mode,row in arms.items():
                    if not isinstance(row,dict) or 'status' not in row:continue
                    mode='g1' if mode=='experimental' else mode
                    cells.append(dict(size=int(size),scenario=name,runtime=mode,status=row['status'],
                                      source=path,source_sha256_lf=sha(path),historical=True,measurement=row))
    return cells


def larger_oracles(output):
    """Additional root oracles reuse saved G.3 results; never rerun that arm."""
    ds,at,docs=documents(5000)
    results=output.setdefault('larger_oracles',{})
    for row in output['new_cells']:
        if row['size']!=5000 or row['phase']!='complete' or row['scenario'] in results:continue
        name=row['scenario'];doc=docs[name]
        if name=='recursive':
            from decimal import Context,localcontext
            from strategy_factory.research import recurrent_indicators as kernels
            values=[bar.close for bar in ds._bars[::5]]
            with localcontext(Context(prec=34)):
                value=kernels.calculate('EMA',values,doc['nodes']['value']['parameters'],['main'])[0]['main'][-1]
            assert str(value)==row['value']
            results[name]=dict(status='exact_root_frozen_math',value=str(value),python_type=type(value).__name__,
                scope='Full frozen mathematical vector evaluated; last output compared to saved verified/replayed G.3 result. Not a complete integral runtime or 14-field comparison.')
        else:
            from strategy_factory.research.selection_runtime import verify_bundle,replay_bundle
            ref=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True)
            assert (ref.status,str(ref.value),canonical(asdict(ref.type)))==(row['status'],row['value'],canonical(row['value_type']))
            assert verify_bundle(ref.snapshot) and replay_bundle(ref.snapshot,ds)
            results[name]=dict(status='exact_root_integral',verified=True,replayed=True,value=str(ref.value),
                scope='Status, lexical value and financial type compared to saved G.3 result; no new claim of full 14-field equality at 5000.')
        save(output);print('oracle5000',name,results[name]['status'],flush=True)


def equivalence(output):
    matrices={}
    for mode,stem in [('g1','6G1'),('g2','6G2'),('g21','6G21'),('g3','6G3')]:
        source='docs/SF_O12_'+stem+'_COST.json'
        matrices[mode]=dict(source=source,source_sha256_lf=sha(source),cases=read(source)['matrix'])
    result=dict(version='sf-scale-equivalence-1',historical_integrated_matrices=matrices,
        new_comparisons=[dict(size=r['size'],scenario=r['scenario'],status=r['status'],phase=r['phase'],
            reference=r.get('reference'),equivalence=r.get('equivalence'),blocked_reason=r.get('reason')) for r in output['new_cells']],
        larger_root_oracles=output['larger_oracles'],
        new_integrated_coverage='All 28 integrated G.3 vs integral tests and previous runtime suites are included in final consolidated validation; see actual test IDs and result there.',
        limitations='Exact full 14-field comparison for newly completed 600/2000 cells. 5000 root-only oracles are explicitly narrower. Historical SMA5000 includes a full frozen math-output oracle, not full integral runtime equivalence. Blocked reference results are never invented.')
    (ROOT/'docs/SF_O12_6G4_EQUIVALENCE.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')


def main():
    output=read(str(TARGET.relative_to(ROOT))) if '--resume' in sys.argv and TARGET.exists() else dict(
        version='sf-scale-qualification-1',base='19e7314',historical_cells=historical(),new_cells=[],repeated=[],
        static={str(n):static_bound(n) for n in (600,2000,5000,10000,50000,100000)},
        semantics='Synthetic offline only; historical samples cited, never pooled with new repetitions. RSS sampled, not peak. Timing excludes dataset construction/admission. tracemalloc covers evaluation only. Model units are not bytes. Checkpoint feed and canonical/storage costs are cumulative. Null is unmeasured, never zero.',complete=False)
    save(output)
    for n in (600,2000,5000):
        ds,at,docs=documents(n)
        for name,doc in docs.items():
            old=next((r for r in reversed(output['historical_cells']) if r['size']==n and r['scenario']==name and r['runtime']=='g3'),None)
            if old or any(r['size']==n and r['scenario']==name for r in output['new_cells']):continue
            with TemporaryDirectory() as tmp:
                root=Path(tmp);row,ev=sample(doc,ds,at,'g3',root/'g3')
                row.update(size=n,scenario=name,dataset_rows=len(ds._bars),document=doc)
                if ev is not None:
                    # Compare each newly qualified result to a real available reference.
                    # Independent readers isolate this comparison from verify/replay budgets.
                    if n<=2000:
                        try:
                            ref=lib.evaluate(lib.request(doc,profile='composition_offline'),ds,at,opt_in=True)
                            row['equivalence']=exact(ref,ev.archive.resolve());row['reference']='integral'
                        except integral.EvaluationLimitError as exc:
                            row['integral_reference_blocked']=str(exc)
                            other,ref=sample(doc,ds,at,'g21',root/'reference')
                            row['reference_measurement']=other
                            row['equivalence']=dict(status='not_observed') if ref is None else exact(ref.archive.resolve(),ev.archive.resolve())
                            row['reference']='g21'
                    else:
                        # At this size the full reference may be blocked. No invented equality.
                        row['equivalence']=dict(status='verified_replayed_no_full_reference',basis='selected algorithms and smaller exact cases; no universal claim')
                output['new_cells'].append(row);save(output)
                print(n,name,row['status'],row['phase'],flush=True)
    ds,at,docs=documents(600)
    for name in ('simple','compound'):
        for mode in ('g21','g3'):
            for traced in (False,True):
                for trial in range(3):
                    if any(r['scenario']==name and r['runtime']==mode and r['traced']==traced and r['trial']==trial for r in output['repeated']):continue
                    with TemporaryDirectory() as tmp:
                        row,_=sample(docs[name],ds,at,mode,Path(tmp),traced=traced)
                        row.update(scenario=name,size=600,traced=traced,trial=trial)
                        output['repeated'].append(row);save(output)
                        print('repeat',name,mode,traced,trial,row['status'],flush=True)
    output['repeat_summary']=summarize(output['repeated']);larger_oracles(output)
    output['complete']=True;save(output);equivalence(output)


if __name__=='__main__':main()
