"""Focused G.3 math, canonical evidence and checkpoint measurements."""
from pathlib import Path
from tempfile import TemporaryDirectory
from decimal import Decimal,Context,localcontext
from datetime import datetime,timedelta,timezone
import gc,hashlib,json,sys,time,tracemalloc
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import psutil
import factory_integration_fixtures as f
import selection_fixtures as e
from temporal_fixtures import fixture
from measure_temporal import scenarios
from measure_factory_integration import performance_docs,partial
from measure_evidence_segments import measure as frozen_measure,owned_size
from measure_evidence_stream import measure_new as previous_measure,plain
from strategy_factory import incremental as run,indicator_library_v8 as lib,retention_executor_v1 as legacy
from strategy_factory.incremental_math import State,restore,KERNELS,OPERATORS
from strategy_factory.evidence_segments_v1 import EvidenceError,canonical
from strategy_factory.research import recurrent_indicators as kernels


def save(name,value):
    (ROOT/'docs'/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf8')


def inventory():
    reg=lib.registry();partial_names={'DEMA','TEMA','MACD','OBV','DONCHIAN','ICHIMOKU_RAW','BOLLINGER','BOLLINGER_PERCENT_B','BOLLINGER_BANDWIDTH','KELTNER','ENVELOPES','CHAIKIN_OSCILLATOR','ACCUMULATION_DISTRIBUTION','CMF','VWAP','FORCE_INDEX','MFI','RVI','ADX_GENERIC','HILO_ACTIVATOR','AWESOME','STOCHASTIC','TRIX'}
    output=[]
    for c in reg['components']:
        name=c['name'];selected=name in KERNELS
        output.append(dict(name=name,visibility=c['visibility'],formula=c['formula_identity'],
            status='selected_graph_streaming' if selected else 'partial_recipe_selected_dependencies' if name in partial_names else 'integral_fallback',
            family='recurrence' if name in ('EMA','SMMA') else 'window_exact_recomputation_34' if name=='SMA' else
                'rolling_sum_128' if name=='SUM' else 'prefix_accumulator_128' if name=='CUMSUM' else
                'pointwise_or_one_predecessor' if selected else 'mixed_expanded_recipe' if name in partial_names else 'frozen_unconverted',
            precision=c['executable_descriptor'].get('precision'),minimum_history=c['minimum_history'],seeds=c['seeds'],dependencies=c['dependencies'],
            local_memory='window p during seed, then scalar' if name in ('EMA','SMMA') else 'p inputs; chronological sum' if name in ('SMA','SUM') else
                'scalar total' if name=='CUMSUM' else 'one predecessor or pointwise row' if selected else 'unchanged full frozen kernel allocation',
            notes='ATR legacy float/Wilder path unchanged' if name=='ATR' else 'Method-dependent: WMA/other unselected dependencies fall back, never universal recipe conversion' if name in partial_names else
                'Output histories retained for graph consumers; bounded math state does not imply bounded whole evaluation' if selected else 'No incremental equivalence asserted'))
    return dict(version='sf-incremental-inventory-1',counts=reg['counts'],components=output,
        operators={name:dict(status='exact_standalone_state; graph operator remains frozen',window_maximum=64,
            tie_policy='first chronological equal value' if name in ('highest','lowest') else 'strict boolean observations, not trading events') for name in sorted(OPERATORS)},
        stateful_graph=sorted(KERNELS-{'SF_DONCHIAN','SF_PRICE_MIDPOINT'}),pointwise_graph=['SF_DONCHIAN','SF_PRICE_MIDPOINT'],
        precision='SMA/EMA 34; SMMA/SUM/CUMSUM/private pointwise 128 internal, 34 output; no new Decimal-to-float path',
        scope='synthetic offline exact selected algorithms; partial recipes classify potential selected dependencies, not individual homologation; no universal equivalence or native homologation')


def measure_new(doc,ds,at,directory):
    env=lib.request(doc,profile='composition_offline');proc=psutil.Process();gc.collect();rss=proc.memory_info().rss
    tracemalloc.start();began=time.perf_counter()
    try:r=run.evaluate(env,ds,at,directory=directory/'store',revision='fixture-1',opt_in=True)
    except (EvidenceError,legacy.EvaluationLimitError) as exc:
        seconds=time.perf_counter()-began;current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        return dict(status='capacity_blocked',reason=str(exc),seconds=seconds,partial=partial(exc),python_current_bytes=current,python_peak_bytes=peak,rss_before=rss,rss_after=proc.memory_info().rss),None
    seconds=time.perf_counter()-began;current,peak=tracemalloc.get_traced_memory();tracemalloc.stop();retained=owned_size(r)
    began=time.perf_counter();resolved=run.verify(r);verify=time.perf_counter()-began
    verification_work=r.archive.checkpoint_verification_work
    began=time.perf_counter();run.replay(r,ds,revision='fixture-1',directory=directory/'replay');replay=time.perf_counter()-began
    cp=resolved.snapshot.selection_metrics.get('incremental_checkpoints',[])
    proof_count=sum(len(getattr(resolved.snapshot,field)) for field in legacy.PROOF_FIELDS)
    metrics=r.metrics;m=metrics['legacy_metrics'];updates=m.get('incremental_updates',0)
    return dict(status=r.status,value=str(r.value),seconds=seconds,python_current_bytes=current,python_peak_bytes=peak,
        retained_python_object_graph_bytes=retained,rss_before=rss,rss_after=proc.memory_info().rss,metrics=metrics,
        update_seconds=m.get('incremental_update_seconds',0),update_mean_seconds=m.get('incremental_update_seconds',0)/max(1,updates),
        state_peak_entries=m.get('incremental_state_peak_entries',0),checkpoint_payload_bytes=sum(len(canonical(x['checkpoint'])) for x in cp if x['checkpoint'] is not None),
        checkpoint_input_bytes=sum(x['input_bytes'] for x in cp),checkpoint_count=sum(x['status']=='checkpoint' for x in cp),
        proofs_declared=proof_count,proof_bytes=None,proof_bytes_note='No second full decode solely for telemetry; cumulative native canonical/storage bytes include proofs and checkpoint feeds',
        verification_seconds=verify,replay_seconds=replay,checkpoint_verification_work=verification_work),resolved


def math_profiles():
    binding=dict(instrument='PETR4',timeframe='M5',dataset_id='math-only',revision='1',calendar='synthetic-index-1',provenance={},origin='2026-01-01T00:00:00Z',dependencies=[])
    result={}
    for n in (600,2000,5000):
        values=[Decimal(100+(i*7)%19) for i in range(n)];rows=[dict(value=v,at=(datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(minutes=5*i)).isoformat()) for i,v in enumerate(values)]
        profiles={}
        for name in ('SMA','EMA','SMMA','SUM','CUMSUM'):
            p=dict(origin=binding['origin']) if name=='CUMSUM' else dict(period=20)
            tracemalloc.start();began=time.perf_counter()
            with localcontext(Context(prec=34)):full=kernels.calculate(name,values,p,['main'])[0]['main']
            full_seconds=time.perf_counter()-began;_,full_peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            tracemalloc.start();began=time.perf_counter();state=State(name,p,binding);last=None
            for i,row in enumerate(rows):
                last=state.update(**row)
                assert type(last) is type(full[i]) and str(last)==str(full[i]),(name,i)
            update_seconds=time.perf_counter()-began;_,state_peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            checkpoint=state.checkpoint();cut=n//2;prefix=State(name,p,binding)
            for row in rows[:cut]:prefix.update(**row)
            began=time.perf_counter();resumed=restore(prefix.checkpoint(),binding=binding,prefix=rows[:cut]);audit=time.perf_counter()-began
            for row in rows[cut:]:resumed.update(**row)
            assert resumed.checkpoint()==checkpoint
            profiles[name]=dict(exact_all_outputs=True,full_seconds=full_seconds,update_seconds=update_seconds,
                full_python_peak_bytes=full_peak,state_python_peak_bytes=state_peak,state_retained_entries=state.retained_entries,
                state_payload_bytes=len(canonical(checkpoint['state'])),checkpoint_bytes=len(canonical(checkpoint)),
                prefix_verification_seconds=audit,work=state.work,scope='math-only; data/calendar/evidence costs excluded; full output vector vs state with last output only')
        result[str(n)]=profiles
    return result


def main():
    save('SF_O12_6G3_INVENTORY.json',inventory())
    output=json.loads((ROOT/'docs/SF_O12_6G3_COST.json').read_text(encoding='utf8')) if '--resume' in sys.argv else dict(version='sf-incremental-cost-1',sizes={},matrix={},math_only=math_profiles(),
        scope='One traced controlled sample per arm; same fixtures; RSS sampled, not peak. Update timing includes input-page production. Verification includes prefix-state replay. Math-only figures exclude dataset/calendar/evidence and cannot establish production capacity.',
        admissibility_5000='One SMA probe: bounded scratch 78 replaces 35028, projected model below 94000 with fixed dataset, full vectors, memo, evidence index and checkpoint metadata; unchanged guards enforce actual admission. Not G.4; no 10000 probe.')
    for n in (600,2000,5000):
        ds,at,meta=fixture(n);docs=performance_docs(ds,meta)
        selected={k:(docs[k],ds,at) for k in (('simple','recursive','compound') if n==600 else ('simple','recursive') if n==2000 else ('simple',))}
        if n<5000:
            selected['delta_sma']=(e.adopt(scenarios(ds,meta)['temporal_vector_consumer']),ds,at)
        if n==600:
            item=f.case(5,count=600);selected['obv_ema']=(item['document'],item['dataset'],item['decision'])
        cases=output['sizes'].setdefault(str(n),{})
        for name,(doc,data,decision) in selected.items():
            arms=cases.setdefault(name,{});completed={}
            with TemporaryDirectory() as tmp:
                for mode in (('integral','g21','g3') if n<5000 else ('g3',)):
                    if mode in arms:
                        completed[mode]=None
                        continue
                    path=Path(tmp)/mode;path.mkdir()
                    if mode=='integral':arms[mode],completed[mode]=frozen_measure(doc,data,decision,'integral',path)
                    elif mode=='g21':arms[mode],completed[mode]=previous_measure(doc,data,decision,path)
                    else:arms[mode],completed[mode]=measure_new(doc,data,decision,path)
                    print(n,name,mode,arms[mode]['status'],flush=True)
                    cases[name]=arms;save('SF_O12_6G3_COST.json',output)
                if completed['g3'] is not None:
                    for mode in ('integral','g21'):
                        if mode not in completed or completed[mode] is None:continue
                        a=completed[mode];b=completed['g3']
                        assert (a.status,a.type,type(a.value),str(a.value))==(b.status,b.type,type(b.value),str(b.value))
                        assert all(getattr(a.snapshot,k)==getattr(b.snapshot,k) for k in legacy.PROOF_FIELDS)
            cases[name]=arms;save('SF_O12_6G3_COST.json',output)
    for n in range(1,29):
        item=f.case(n);env=lib.request(item['document'],profile='composition_offline');a=lib.evaluate(env,item['dataset'],item['decision'],opt_in=True)
        with TemporaryDirectory() as tmp:
            r=run.evaluate(env,item['dataset'],item['decision'],directory=Path(tmp)/'one',revision='fixture-1',opt_in=True);b=run.verify(r)
            assert (a.status,a.type,type(a.value),str(a.value))==(b.status,b.type,type(b.value),str(b.value))
            assert all(getattr(a.snapshot,k)==getattr(b.snapshot,k) for k in legacy.PROOF_FIELDS)
            output['matrix'][str(n)]=dict(title=item['title'],status='exact_semantic_evidence',value=str(b.value),updates=r.metrics['legacy_metrics'].get('incremental_updates',0),fallbacks=r.metrics['legacy_metrics'].get('integral_fallback_nodes',[]))
    output['complete']=True;save('SF_O12_6G3_COST.json',output)


if __name__=='__main__':main()
