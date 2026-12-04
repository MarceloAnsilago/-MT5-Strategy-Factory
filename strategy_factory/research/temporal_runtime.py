"""Universal temporal evaluation over the existing causal context and AST evaluator."""
from dataclasses import dataclass,asdict
from bisect import bisect_right
import json
from .. import expressions_v2 as hashes,expressions_v4 as errors
from ..composition_graph import children
from ..admission_budget import HashBudget
from .trading_calendar import DataUnavailable
from . import recurrent_indicators as indicators,temporal_contract as contract


@dataclass(frozen=True)
class TemporalProof:
    query:str
    kind:str
    formula:str
    instrument:str
    sampling_timeframe:str
    calendar_identity:str
    decision:str
    anchor:str|None
    references:tuple
    available_at:str|None
    expected_observations:tuple
    source_prefixes:tuple
    dependencies:tuple
    operand_values:tuple
    status:str
    value:str|None
    reason:str|None
    causal_sha256:str


class TemporalRuntime:
    """Callbacks below are built-in executor closures, never document functions."""
    def __init__(self,context,graph,evaluate_ast,capacity,numeric,metrics):
        self.ctx=context;self.graph=graph;self.ev=evaluate_ast;self.capacity=capacity;self.numeric=numeric;self.metrics=metrics
        self.keys={};self.cache={};self.proofs={};self.entries=0;self.requests=0;self.budget=HashBudget()

    def bounded_hash(self,value):
        before=self.budget.bytes
        try:digest=self.budget.hash(value)
        except ValueError as exc:raise errors.EvaluationLimitError(str(exc)) from exc
        self.ctx.charge(1+(self.budget.bytes-before)//64)
        return digest

    def definition(self,n):
        if id(n) in self.keys:return self.keys[id(n)]
        dependencies=set()
        def canonical(value):
            if type(value) is dict:
                if value.get('kind')=='series_ref':
                    meta=self.graph.nodes[value['node']].buffers[value['buffer']];dependencies.add(meta.identity)
                    return dict(kind='causal_buffer',identity=meta.identity,shift=indicators.resolve(value['shift'],self.graph.document['parameters']))
                if set(value)=={'parameter'}:return indicators.resolve(value,self.graph.document['parameters'])
                if value.get('kind')=='parameter':
                    p=self.graph.document['parameters'][value['name']]
                    return dict(kind='assigned_parameter',type=p['type'],instrument=p['instrument'],volume=p.get('volume'),value=p['value'])
                return {k:canonical(v) for k,v in value.items()}
            if type(value) is list:return [canonical(v) for v in value]
            return value
        query=self.bounded_hash(dict(contract=contract.VERSION,calendar=self.graph.document['calendar'],expression=canonical(n)))
        self.keys[id(n)]=(query,tuple(sorted(dependencies)))
        return self.keys[id(n)]

    def evaluate(self,n,at):
        query,deps=self.definition(n);anchor=None;path=();references=();values=();available=None;reserve=0
        try:
            if n['instrument']!=self.ctx.data.symbol:raise DataUnavailable('instrument_unavailable')
            anchor=self.ctx.select(n['timeframe'],'closed',1,at)
            key=(query,anchor.identity)
        except DataUnavailable as exc:
            key=(query,'unanchored:'+at.isoformat())
            return self.finish(key,n,None,(),(),(),None,errors.Missing(exc.reason,exc.context),deps,0)
        if key in self.cache:return self.cache[key]
        if len(self.cache)>=contract.MAX_QUERIES:raise errors.EvaluationLimitError('temporal unique query budget exceeded')
        try:
            k=n['kind'];count=1 if k in contract.CROSS else indicators.resolve(n['offset' if k=='at_offset' else 'period'],self.graph.document['parameters'])
            path=self.ctx.window(n['timeframe'],count+1,0,anchor.end)
            selected=(path[0],) if k=='at_offset' else path if k in contract.SEQUENCE else (path[0],path[-1])
            references=tuple(slot.end.isoformat() for slot in selected)
            args=n['args'] if k in contract.CROSS else [n['arg']]
            reserve=20+2*len(path)+2*len(selected)*len(args)+len(deps)
            self.capacity(reserve);self.entries+=reserve
            values=tuple(tuple(self.ev(arg,slot.end) for slot in selected) for arg in args)
            missing=next((v for row in values for v in row if isinstance(v,errors.Missing)),None)
            if missing is not None:result=missing
            else:
                self.ctx.charge(len(selected)*len(args)+count+1)
                if k in contract.CROSS:
                    a,b=values
                    prior=a[0]<=b[0] if k=='cross_above' else a[0]>=b[0]
                    current=a[-1]>b[-1] if k=='cross_above' else a[-1]<b[-1]
                    result=prior and current
                else:
                    x=values[0]
                    if k=='at_offset':result=x[0]
                    elif k=='changed':result=x[-1]!=x[0]
                    elif k in ('rising','falling'):
                        comparisons=[b>a if k=='rising' else b<a for a,b in zip(x,x[1:])];result=all(comparisons)
                    elif k=='roc_temporal':
                        if x[0]==0:result=errors.Missing('undefined_temporal_roc','zero_denominator')
                        elif any(v<=0 for v in x):result=errors.Missing('temporal_domain_violation','strict_positive_path')
                        else:result=self.numeric('mul',[100,self.numeric('div',[self.numeric('sub',[x[-1],x[0]]),x[0]])])
                    else:
                        result=self.numeric('sub',[x[-1],x[0]])
                        if k=='slope_endpoints':result=self.numeric('div',[result,count])
                available=selected[-1].end.isoformat() if k=='at_offset' else anchor.end.isoformat()
        except DataUnavailable as exc:result=errors.Missing(exc.reason,exc.context)
        return self.finish(key,n,anchor,path,references,values,available,result,deps,reserve)

    def finish(self,key,n,anchor,path,references,values,available,result,deps,reserve):
        if key in self.cache:return self.cache[key]
        if len(self.cache)>=contract.MAX_QUERIES:raise errors.EvaluationLimitError('temporal unique query budget exceeded')
        if not reserve:
            reserve=20+len(deps);self.capacity(reserve);self.entries+=reserve
        self.ctx.charge(reserve)
        missing=isinstance(result,errors.Missing)
        rows=tuple(tuple('missing:'+v.reason if isinstance(v,errors.Missing) else indicators.proof_number(v) for v in row) for row in values)
        prefixes=[]
        for slot in path:
            i=bisect_right(self.ctx.source_times,slot.end)-1
            prefixes.append(self.ctx.source_hashes[i] if i>=0 else None)
        proof=TemporalProof(key[0],n['kind'],n['formula'],n['instrument'],n['timeframe'],self.graph.document['calendar']['identity'],
            self.ctx.decision.isoformat(),anchor.end.isoformat() if anchor else None,references,None if missing else available,
            tuple(slot.end.isoformat() for slot in path),tuple(prefixes),deps,rows,'unavailable' if missing else 'available',
            None if missing else indicators.proof_number(result),result.reason if missing else None,'')
        data=asdict(proof);data.pop('causal_sha256');digest=self.bounded_hash(json.loads(json.dumps(data)))
        proof=TemporalProof(**data,causal_sha256=digest)
        self.proofs[key]=proof;self.cache[key]=result
        self.metrics['temporal_effective_queries']=len(self.cache);self.metrics['temporal_entries']=self.entries
        self.metrics['temporal_key_hash_bytes']=self.budget.bytes
        self.capacity()
        return result
