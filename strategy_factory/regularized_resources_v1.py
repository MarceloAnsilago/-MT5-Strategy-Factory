"""F.2.1 opt-in resource units and a structurally shared immutable index."""
from dataclasses import dataclass
from hashlib import sha256
from bisect import bisect_left
from heapq import merge
from . import archived_checkpoint_v1 as old

z=old.z;events=old.events;Error=old.Error

@dataclass(frozen=True)
class Resources:
    version:str='sf-operational-audit-resources-2'
    logical_records:int=1024
    resident_records:int=1024
    entries:int=200000
    combined_bytes:int=4194304
    individual_work:int=4000000
    operational_work:int=64000000
    audit_work:int=520000000
    combined_work:int=584000000
    max_extensions:int=128
    audit_control_calls:int=2
    def credit(self,ordinal):
        if type(ordinal) is not int or not 0<=ordinal<=self.max_extensions:raise Error('bounded audit target required')
        return (ordinal+self.audit_control_calls)*self.individual_work

EXPERIMENTAL=Resources()

@dataclass(frozen=True)
class Index:
    chunks:tuple=()
    size:int=0
    def get(self,key,default=None):
        for chunk in reversed(self.chunks):
            pos=bisect_left(chunk,(key,''))
            if pos<len(chunk) and chunk[pos][0]==key:return chunk[pos][1]
        return default
    def rows(self):return merge(*self.chunks,key=lambda row:row[0])
    def extend(self,rows,meter=None):
        delta=tuple(sorted(rows))
        if any(type(key) is not tuple or len(key)!=2 or not all(type(x) is str for x in key) or type(proof) is not str for key,proof in delta):raise Error('index row schema')
        if len({key for key,_ in delta})!=len(delta) or any(self.get(key) is not None for key,_ in delta):raise Error('duplicate immutable index identity')
        candidate=Index(self.chunks+(delta,),self.size+len(delta)) if delta else self
        if meter is not None:
            meter.index_rows=max(meter.index_rows,candidate.size);meter.index_delta=max(meter.index_delta,len(delta))
            meter.delta_bytes=max(meter.delta_bytes,len(z.canonical(events.plain(delta))))
            meter.index_chunks=max(meter.index_chunks,len(candidate.chunks));meter.charge(1+self.size+len(delta),'immutable_index_extend')
        return candidate
    def identities(self,identities,meter=None):
        rows=[]
        for category,key,proof in identities:
            prior=self.get((category,key))
            if prior is not None:
                if category!='observations' or prior!=proof:raise Error('duplicated historical effect')
            else:rows.append(((category,key),proof))
        return self.extend(rows,meter)
    def root(self,meter=None):
        digest=sha256();digest.update(b'[');size=2;maximum=0
        for i,row in enumerate(self.rows()):
            raw=z.canonical(events.plain(row));maximum=max(maximum,len(raw));size+=len(raw)+(i>0)
            if size>z.INDIVIDUAL:raise Error('index canonical JSON 1 MiB')
            if i:digest.update(b',')
            digest.update(raw)
        digest.update(b']')
        if meter is not None:
            meter.index_rows=max(meter.index_rows,self.size);meter.index_bytes=max(meter.index_bytes,size)
            meter.index_chunks=max(meter.index_chunks,len(self.chunks));meter.scratch=max(meter.scratch,2*maximum)
            meter.codec_entries=max(meter.codec_entries,64+(size+511)//512)
            meter.charge(256+(size+15)//16,'stream_index_root')
        return digest.hexdigest()


class Meter(z.Meter):
    def __init__(self,profile,remaining,archive,hot,index_rows,*,lane,combined_remaining):
        self.lane=lane;self.combined_remaining=combined_remaining
        self.history_records=self.metadata_records=self.cursor_records=self.cursor_entries=self.archive_references=0
        self.logical_engine_floor=0
        self.index_delta=self.delta_bytes=self.index_chunks=0
        super().__init__(profile,min(remaining,combined_remaining),archive,hot,index_rows)
    def _check(self):
        r=EXPERIMENTAL
        index_live=self.index_rows+3*self.index_delta+2
        chunk_slots=3*self.index_chunks+2
        self.entries=64*(index_live+chunk_slots+self.metadata_records)+self.codec_entries+self.engine_entries+self.cursor_entries
        self.bytes=self.archive+self.hot+self.scratch+self.engine_bytes+self.index_bytes+3*self.delta_bytes+64*chunk_slots
        logical=max(self.records,self.logical_engine_floor)+self.index_rows+self.history_records+(1 if self.cursor_records else 0)
        resident=self.records+index_live+chunk_slots+self.metadata_records+self.cursor_records
        references=self.references+index_live+chunk_slots+self.archive_references
        for name,value,maximum in (('work',self.work,self.limit),('entries',self.entries,r.entries),('bytes',self.bytes,r.combined_bytes),('logical accumulated records',logical,r.logical_records),('simultaneous resident records',resident,r.resident_records),('references',references,4096)):
            if value>maximum:raise events.EvaluationLimitError('F.2.1 '+name+' ('+self.lane+')')
    def report(self):
        live=self.index_rows+3*self.index_delta+2
        slots=3*self.index_chunks+2
        return dict(work=self.work,operation_limit=self.limit,experiment_remaining=self.remaining,lane=self.lane,
            entries=self.entries,evidence_bytes=self.bytes,evidence_references=self.references+live+slots+self.archive_references,
            records=max(self.records,self.logical_engine_floor)+self.index_rows+self.history_records+(1 if self.cursor_records else 0),
            resident_records=self.records+live+slots+self.metadata_records+self.cursor_records,
            record_composition=dict(engine=self.records,logical_engine_floor=self.logical_engine_floor,logical_index=self.index_rows,archived_nodes_certificates_orphans=self.history_records,
                simultaneous_index_rows=live,delta_rows=self.index_delta,index_heap_metadata=slots,resident_metadata=self.metadata_records,audit_cursors=self.cursor_records),
            historical_five_copy_shadow=5*self.index_rows,index_working_bytes=self.index_bytes+3*self.delta_bytes+64*slots,
            history_bytes=self.archive,hot_bytes=self.hot,scratch=self.scratch,engine_bytes=self.engine_bytes,engine_entries=self.engine_entries,
            index_rows=self.index_rows,index_chunks=self.index_chunks,read_bytes=self.read_bytes,written_bytes=self.written_bytes,phase_work=dict(self.phases),
            prefix_financial_replayed=0)
