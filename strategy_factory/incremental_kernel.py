"""Graph adapter and resolvable input pages for selected incremental kernels."""
from time import perf_counter
import json
from .incremental_math import State,KERNELS
from .evidence_segments_v1 import canonical,EvidenceError
from .expressions_v4 import Missing
from .research.causal_dataset import timestamp


class Feed:
    def __init__(self,arena):self.arena=arena;self.rows=[];self.pages=[];self.bytes=0
    def add(self,at,value,reason):
        wire=[str(x) for x in value] if isinstance(value,(list,tuple)) else None if value is None else str(value)
        self.rows.append([at,wire,reason])
        if len(self.rows)==16:self.flush()
    def flush(self):
        if not self.rows:return
        text=canonical(self.rows).decode('ascii')
        if len(text)>8192:raise EvidenceError('checkpoint feed page string limit')
        index=self.arena.put(text)
        self.pages.append(dict(record=index,identity=bytes(self.arena.ids[index]).hex()))
        self.bytes+=len(text);self.rows=[]


def execute(node,graph,slots,sources,parameters,buffers,ctx,arena,capacity,metrics,not_ready):
    name=node.specification['indicator'];state=None;feed=Feed(arena);block=None;started=False
    out={b:{} for b in sorted(buffers)};origin=timestamp(parameters['origin']) if name=='CUMSUM' else None
    scratch=2*parameters.get('period',2 if name=='SF_SIGNED_VOLUME' else 1)+64
    metrics['scratch_peak_entries']=max(metrics.get('scratch_peak_entries',0),scratch)
    capacity(scratch)
    began=perf_counter();updates=0
    for slot in slots:
        ctx.charge()
        if origin is not None and slot.start<origin:
            for b in buffers:out[b][slot.identity]=Missing('origin_not_reached',parameters['origin'])
            continue
        if origin is not None and origin<ctx.data.first:block=Missing('insufficient_history','prefix origin outside data coverage')
        values=[source.get(slot.identity,Missing('insufficient_history',node.specification['inputs'][0]['node'])) for source in sources]
        value=next((v for v in values if isinstance(v,Missing)),values[0] if len(values)==1 else values)
        if block is None and isinstance(value,Missing):
            if origin is None and not started and value.reason in not_ready:
                parent=node.specification['inputs'][0]['node'];buffer=node.specification['inputs'][0]['buffer']
                for b in buffers:out[b][slot.identity]=Missing('dependency_not_ready',graph.nodes[parent].buffers[buffer].identity+':'+value.reason)
                continue
            block=value
        if state is None:
            binding=dict(instrument=node.specification['instrument'],timeframe=node.specification['timeframe'],
                dataset_id=ctx.data.source.audit['source_id']+':'+ctx.data.symbol,revision=arena.scope_data['revision'],
                calendar=graph.document['calendar'],provenance=dict(source_contract=ctx.data.source.audit['schema_version'],
                    timezone=ctx.data.source.audit['timezone'],volume_sources=list(ctx.volume_sources)),
                origin=slot.start.isoformat(),dependencies=[graph.nodes[p].buffers[b].identity for p,b in node.dependencies])
            state=State(name,parameters,binding,outputs=buffers)
            ctx.charge(state.work)
        reason=block.reason if block is not None else None;value=None if block is not None else value
        before=state.work;result=state.update(value,at=slot.end.isoformat(),reason=reason);ctx.charge(state.work-before)
        if name not in ('SF_DONCHIAN','SF_PRICE_MIDPOINT'):feed.add(slot.end.isoformat(),value,reason)
        updates+=1
        if block is not None:
            for b in buffers:out[b][slot.identity]=block
        else:
            started=True
            for b in buffers:
                item=result[b] if isinstance(result,dict) else result
                out[b][slot.identity]=Missing('output_not_ready',node.buffers[b].identity) if item is None else item
        capacity(scratch)
    feed.flush()
    stateless=name in ('SF_DONCHIAN','SF_PRICE_MIDPOINT')
    record=dict(node=node.identity,name=name,parameters=parameters,status='stateless' if stateless else 'not_started' if state is None else 'checkpoint',
        checkpoint=None if state is None or stateless else state.checkpoint(),pages=feed.pages,input_bytes=feed.bytes,
        graph_dependencies=[graph.nodes[p].buffers[b].identity for p,b in node.dependencies],graph_warmup={b:node.buffers[b].warmup for b in buffers})
    metrics.setdefault('incremental_checkpoints',[]).append(record)
    if record['checkpoint'] is not None:ctx.charge(1+(len(canonical(record['checkpoint']))+63)//64)
    metrics['incremental_update_seconds']=metrics.get('incremental_update_seconds',0)+(perf_counter()-began)
    metrics['incremental_updates']=metrics.get('incremental_updates',0)+updates
    metrics['incremental_state_peak_entries']=max(metrics.get('incremental_state_peak_entries',0),0 if state is None else state.retained_peak)
    capacity(scratch)
    return out
