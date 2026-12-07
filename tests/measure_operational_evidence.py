"""Small E.1 diagnostics; writes new evidence only, never historical files."""
from pathlib import Path
from collections import defaultdict
from dataclasses import replace
import inspect
import json
import sys
import tracemalloc
import types
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from test_operational_evidence import cancellation, compare_scenario, setup, old, e, n, f
from test_pending_incremental import p


def retained_python_bytes(value):
    """Reachable Python graph by identity; excludes code/types/modules and RSS."""
    seen = set()
    def visit(node):
        if id(node) in seen or isinstance(node,(type,types.ModuleType,types.FunctionType,types.MethodType)):
            return 0
        seen.add(id(node))
        total = sys.getsizeof(node)
        if isinstance(node,dict):
            total += sum(visit(k)+visit(v) for k,v in node.items())
        elif isinstance(node,(tuple,list,set,frozenset)):
            total += sum(visit(v) for v in node)
        elif hasattr(node,'__dict__'):
            total += visit(vars(node))
        return total
    return visit(value)


def trace_cancel(new):
    traces, streams = [], []
    original_charge, original_stream = n.b._charge, e.stream
    def charge(budget, value):
        caller = inspect.currentframe().f_back
        if caller.f_code.co_name == '_charge':
            caller = caller.f_back
        label = Path(caller.f_code.co_filename).name+':'+caller.f_code.co_name
        raw = n.events.encoded(n.events.plain(value))
        before = budget.bytes
        try:
            return original_charge(budget, value)
        finally:
            traces.append(dict(budget=id(budget), category=label, logical_bytes=len(raw),
                               charged_bytes=budget.bytes-before))
    def stream(value, budget):
        before = budget.bytes
        digest, size = original_stream(value, budget)
        streams.append(dict(budget=id(budget), traffic=size, scratch_increment=budget.bytes-before,
                            scratch_peak=getattr(budget,'operational_scratch',0)))
        return digest, size
    captured = []
    original_setup = old.setup
    def capture(*args, **kwargs):
        model, a, t, s, ins = original_setup(*args, **kwargs)
        captured.append(model)
        return model, a, t, s, ins
    tracemalloc.start()
    with patch.object(n.b, '_charge', charge), patch.object(e, 'stream', stream):
        if new:
            model, result = cancellation()
        else:
            with patch.object(old, 'setup', capture):
                result = old.probe()
            model = captured[0]
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    # Budgets are sequential objects; IDs may be reused. These traces are grouped
    # by call site, not falsely summed into a single combined budget.
    categories = defaultdict(lambda:dict(calls=0, logical_serialization_bytes=0, charged_bytes_across_budgets=0))
    for trace in traces:
        row = categories[trace['category']]
        row['calls'] += 1
        row['logical_serialization_bytes'] += trace['logical_bytes']
        row['charged_bytes_across_budgets'] += trace['charged_bytes']
    source_bytes = len(n.events.encoded(n.source_plain(model._source)))
    material = model._material(model._head)
    components = dict(original_source=source_bytes,
        verified_A=len(n.events.encoded(n.events.plain(model._a_material()))),
        retained_head_logical=len(n.events.encoded(n.events.plain(material))),
        cumulative_fixtures=sum(len(n.events.encoded(n.events.plain(book._fixtures))) for _,book in model._head.lifecycle_books),
        incremental_envelopes=sum(len(n.events.encoded(n.events.plain(book.extensions))) for _,book in model._head.lifecycle_books),
        audits=sum(len(n.events.encoded(n.events.plain(book.audits))) for _,book in model._head.lifecycle_books),
        states=sum(len(n.events.encoded(n.events.plain(book.states))) for _,book in model._head.lifecycle_books),
        source_references=len(model._head.lifecycle_books),
        fixture_index_references=sum(len(book._fixtures[0].rows) for _,book in model._head.lifecycle_books))
    return model, dict(result=result, overlapping_logical_components_not_additive=components,
        charge_sites=dict(categories), streaming=dict(calls=len(streams),
            logical_traffic=sum(s['traffic'] for s in streams),
            maximum_token_scratch=max((s['scratch_peak'] for s in streams),default=0)),
        python_tracemalloc_peak_bytes=peak, peak_includes_fixture_and_instrumentation=True,
        retained_python_graph_bytes=retained_python_bytes(model),
        retained_python_graph_excludes_code_and_native_buffers=True,
        physical_payload_archive_bytes=0, representation='original object graph plus segment descriptors; no duplicate payload store')


def growth(profile=True):
    _, admission, tape, source, ins = setup()
    model = e.Model(source, opt_in=True)
    ops, results, rows = [], [], []
    cumulative = dict(model.creation_cost)['work']
    first_block = None
    python_peak = 0
    if profile:
        tracemalloc.start()
    for index in range(1,33):
        if cumulative >= 2000000:
            first_block=dict(operation=index,phase='cumulative_work',work=cumulative)
            break
        model._limits=(model._limits[0],2000000-cumulative,model._limits[2],model._limits[3])
        head, seal = model._head, model._seal
        if index == 1:
            command = admission
            result = model.admit(command,tape)
        else:
            result, command, tape = p.evaluate(model,ins[0],tape.rows,(index-1)*1000)
        cumulative += dict(result.cost)['work']
        row = dict(operation=index,status=result.status,reason=result.reason,cost=dict(result.cost),
            cumulative_work=cumulative, unique_sources=1, segments=len(model._head.records),
            references=dict(result.cost)['evidence_references'],
            logical_retained_head_bytes=len(n.events.encoded(n.events.plain(model._material(model._head)))),
            python_tracemalloc_peak_bytes=tracemalloc.get_traced_memory()[1] if profile else 0)
        if result.status in ('blocked','rejected'):
            assert model._head is head and model._seal == seal
            first_block = row
            rows.append(row)
            break
        ops.append((command,tape));results.append(result)
        if index in (1,2,4,8,16,32):
            if profile:
                python_peak=max(python_peak,tracemalloc.get_traced_memory()[1])
                tracemalloc.stop()
            replay = e.replay(source,tuple(ops),expected=tuple(results),opt_in=True)
            row['replay'] = dict(verified=replay['verified'],work=replay['work'],reason=replay.get('reason'))
            if profile:
                tracemalloc.start()
        else:
            row['replay']=dict(verified=None,reason='only requested checkpoints replayed')
        rows.append(row)
        if row['replay']['verified'] is False:
            first_block = dict(operation=index,phase='cumulative_replay',**row['replay'])
            break
    if profile:
        tracemalloc.stop()
    checkpoints = {str(size):next((row for row in rows if row['operation']==size),
        dict(status='not_run_after_first_block')) for size in (1,2,4,8,16,32)}
    return dict(rows=rows,checkpoints=checkpoints,first_effective_block=first_block,
                per_operation_budgets_share_cumulative_work=True,cumulative_replay_limit=2000000,
                python_profile_excludes_separate_replays=True,
                stops_at_first_operation_or_replay_block=True)


def main():
    historical,before = trace_cancel(False)
    model,after = trace_cancel(True)
    assert before['result']['cost']==dict(entries=82839,evidence_bytes=1052835,evidence_references=478,work=171158)
    assert after['result']['status']=='completed_lower_bound'
    assert after['result']['cost']['evidence_bytes']<=786432
    assert before['result']['candidate_states']==after['result']['retained_states']
    replay_model, replay_result = cancellation()
    assert model._material(model._head)==replay_model._material(replay_model._head)
    segments = model.segments(model._budget())
    assert segments==replay_model.segments(replay_model._budget())
    assert all(model.resolve(s,model._budget())==replay_model.resolve(s,replay_model._budget()) for s in segments)
    equivalence=[]
    for args in [('limit',2,'IOC'),('stop',1,'FOK',True),('stop',1,'FOK'),('stop_limit',1,'FOK')]:
        m,source,ops,results=compare_scenario(*args)
        replay=e.replay(source,ops,expected=results,opt_in=True)
        assert replay['verified']
        equivalence.append(dict(scenario=args,exact_result_identity_and_semantics=True,
            replay_verified=True,work=replay['work'],results=n.events.plain(results),segments=n.events.plain(replay['segments'])))
    cost=dict(version=e.VERSION,before=before,after=after,
        byte_margin=1048576-after['result']['cost']['evidence_bytes'],
        margin_fraction=1-after['result']['cost']['evidence_bytes']/1048576,
        target_25_percent_met=True,unchanged_budget_coefficients=True)
    outputs=dict(COST=cost,GROWTH=growth(),EQUIVALENCE=dict(cases=equivalence),
        REPLAY=dict(verified=True,scope='synthetic E capacity diagnostic, not functional E',
            complete_material_equal=True,seal_equal=model._seal==replay_model._seal,
            segments=n.events.plain(segments),results=after['result'],
            cumulative_work=sum(dict(x)['work'] for x in (model.creation_cost,))+
                sum(after['result'][k]['work'] for k in ('admission','activation','cost'))))
    assert outputs['REPLAY']['cumulative_work']<=2000000
    for suffix,data in outputs.items():
        (ROOT/f'docs/SF_O12_8E1_{suffix}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(bytes=after['result']['cost']['evidence_bytes'],margin=cost['margin_fraction'],
        growth_first_block=outputs['GROWTH']['first_effective_block'])))


def refresh():
    """Reconcile final replay accounting with an already measured Python curve."""
    path=ROOT/'docs/SF_O12_8E1_GROWTH.json'
    profiled=json.loads(path.read_text(encoding='utf8'))
    current=growth(profile=False)
    for row in current['rows']:
        prior=next(r for r in profiled['rows'] if r['operation']==row['operation'])
        assert prior['cost']==row['cost'] and prior['status']==row['status']
        row['python_tracemalloc_peak_bytes']=prior['python_tracemalloc_peak_bytes']
    current['python_profile_reused_for_identical_operations']=True
    path.write_text(json.dumps(current,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    costpath=ROOT/'docs/SF_O12_8E1_COST.json'
    cost=json.loads(costpath.read_text(encoding='utf8'))
    m,r=cancellation()
    assert r==cost['after']['result']
    cost['after']['retained_python_graph_bytes']=retained_python_bytes(m)
    cost['after']['retained_python_graph_excludes_code_and_native_buffers']=True
    replaypath=ROOT/'docs/SF_O12_8E1_REPLAY.json'
    replay=json.loads(replaypath.read_text(encoding='utf8'))
    budget=m._budget()
    m._resident(budget,m._head)
    segments=m.segments(budget)
    for segment in segments:
        m.resolve(segment,budget)
    replay['final_resolution_cost']=dict(n.c._cost(budget))
    replay['cumulative_work']=dict(m.creation_cost)['work']+sum(r[k]['work'] for k in ('admission','activation','cost'))+budget.work
    assert replay['cumulative_work']<=2000000
    replaypath.write_text(json.dumps(replay,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    costpath.write_text(json.dumps(cost,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    equivalence=[]
    for args in [('limit',2,'IOC'),('stop',1,'FOK',True),('stop',1,'FOK'),('stop_limit',1,'FOK')]:
        model,source,ops,results=compare_scenario(*args)
        replay=e.replay(source,ops,expected=results,opt_in=True)
        assert replay['verified']
        equivalence.append(dict(scenario=args,exact_result_identity_and_semantics=True,
            replay_verified=True,work=replay['work'],results=n.events.plain(results),segments=n.events.plain(replay['segments'])))
    _,command,tape,source,_=f.fixture(count=2,fill='IOC',priorities=(100,99),q=lambda i:f.quote(i,ask_quantity='15'))
    legacy=n.MarketModel(source,opt_in=True).run(command,tape)
    market=e.MarketModel(source,opt_in=True)
    actual=market.run(command,tape)
    assert replace(legacy,cost=())==replace(actual,cost=())
    replay=e.replay(source,((command,tape),),expected=(actual,),market=True,opt_in=True)
    assert replay['verified']
    equivalence.append(dict(scenario='two_market_IOC',exact_result_identity_and_semantics=True,
        replay_verified=True,work=replay['work'],before_cost=dict(legacy.cost),after_cost=dict(actual.cost),
        results=n.events.plain((actual,)),segments=n.events.plain(replay['segments'])))
    (ROOT/'docs/SF_O12_8E1_EQUIVALENCE.json').write_text(json.dumps(dict(cases=equivalence),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(first_block=current['first_effective_block'], replay_resolution_work=budget.work)))


if __name__=='__main__':
    refresh() if '--refresh-finalization' in sys.argv else main()
