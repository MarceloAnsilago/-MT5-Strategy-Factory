"""Evaluation-local canonical evidence dictionary; no global runtime mutation."""
from .research.selection_runtime import SelectionRuntime
from .evidence_segments_v1 import EvidenceError
from .expressions_v4 import EvaluationLimitError
from collections.abc import MutableMapping
from .research.temporal_runtime import TemporalProof
from .evidence_segments_v1 import SequenceView


class ProofMap(MutableMapping):
    def __init__(self,arena):self.arena=arena;self.cold={};self.hot={}
    def __getitem__(self,key):
        if key in self.hot:return self.hot[key]
        return self.arena.resolve_node(self.cold[key])
    def __setitem__(self,key,value):
        if isinstance(value,TemporalProof):self.cold[key]=self.arena.put(value)
        else:self.hot[key]=value
    def __delitem__(self,key):
        if key in self.hot:del self.hot[key]
        else:del self.cold[key]
    def __iter__(self):return iter(tuple(self.hot)+tuple(self.cold))
    def __len__(self):return len(self.hot)+len(self.cold)
    def __contains__(self,key):return key in self.hot or key in self.cold


class SharedBudget:
    def __init__(self,arena):self.arena=arena;self.calls=0
    @property
    def bytes(self):return self.arena.bytes
    def hash(self,value):
        self.calls+=1
        return self.arena.legacy_hash(value)


class EvidenceRuntime(SelectionRuntime):
    def __init__(self,*args,arena,**kwargs):
        super().__init__(*args,**kwargs)
        self.budget=SharedBudget(arena)
        self.proofs=ProofMap(arena)

    def finish(self,key,n,anchor,path,references,values,available,result,deps,reserve):
        existed=key in self.cache
        value=super().finish(key,n,anchor,path,references,values,available,result,deps,reserve)
        if not existed:
            self.entries-=(reserve or 20+len(deps))
            self.entries+=2 # cold key/reference index; payload is counted by arena
            self.metrics['temporal_entries']=self.entries
            self.capacity()
        return value

    def proof_sequence(self):return SequenceView(self.proofs)

    def bounded_hash(self,value):
        try:
            self.budget.arena.evaluation_work=self.ctx.work
            result=super().bounded_hash(value)
            self.budget.arena.evaluation_work=self.ctx.work
            self.budget.arena.charge(0)
            return result
        except EvidenceError as exc:raise EvaluationLimitError(str(exc)) from exc
