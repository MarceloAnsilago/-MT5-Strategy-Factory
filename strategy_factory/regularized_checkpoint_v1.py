"""F.2.1 successor: immutable index sharing, isolated budgets and read-only guards."""
from dataclasses import dataclass,replace
from time import perf_counter
import json,weakref
from . import archived_checkpoint_v1 as old
from .regularized_resources_v1 import EXPERIMENTAL,Index,Meter

q=old.q;z=old.z;w=old.w;v=old.v;events=old.events;Error=old.Error
VERSION='sf-regularized-checkpoint-1'
AUDIT='sf-regularized-audit-1'

def writable(archive):
    if getattr(archive,'read_only',True) is not False:raise Error('read_only: mutation forbidden before effects')

def budget_lane(store,meter,lane):
    if type(meter) is not Meter or meter.lane!=lane or meter is not store._meter_active:raise Error('budget lane: active authorized meter required')

class Archive(old.Archive):
    def __init__(self,directory,scope,*,opt_in=False,read_only=False):
        if getattr(self,'read_only',False):raise Error('read_only: archive reinitialization forbidden')
        if read_only is not False:raise Error('read_only: use open on an existing archive, no creation')
        super().__init__(directory,scope,opt_in=opt_in)
    def prepare_blob(self,sequence,kind,raw,meter,**kwargs):
        writable(self)
        lane='audit' if kind=='audit-receipt' else 'operational'
        if kind not in ('source','dataset','genesis','extension','certificate','audit-receipt') or type(meter) is not Meter or meter.lane!=lane:raise Error('budget lane: archive mutation kind mismatch')
        return super().prepare_blob(sequence,kind,raw,meter,**kwargs)
    def prepare(self,*args,**kwargs):
        writable(self);raise Error('legacy prepare is not a successor mutation surface')

@dataclass(frozen=True)
class Anchor:
    scope:str
    checkpoint:str
    operational_work:int
    audit_work:int
    combined_work:int
    attempts:int
    resources_hash:str

@dataclass(frozen=True)
class RecordHead:
    checkpoint:str
    engine:int
    index_rows:int

class Store(old.Store):
    def __init__(self,admission,directory,resources):
        if hasattr(self,'archive'):writable(self.archive)
        if resources!=EXPERIMENTAL:raise Error('closed successor resource contract required')
        self.resources=resources;self.resources_hash=q.fingerprint(resources)
        self.admission=admission;self.scope=q.fingerprint((VERSION,admission,resources))
        self.archive=Archive(directory,self.scope,opt_in=True)
        self.locators={};self.datasets={};self.steps=();self.quote_ids=();self.certificate_refs=();self.issued_roots=()
        self.work=self.verification_work=self.attempts=self.generation=self.certificates=self.orphans=0
        self.current=self.certificate=None;self.index_rows=self.index_bytes=0
        self._meter_active=self._index=None;self.fault=None
        self.audit_cursor=None;self.audit_started=None;self.audit_work=0;self.audit_target=None;self.audit_receipts=()
        self.audit_credit=resources.credit(0)
        self.record_head=self._record_pin=None;self.history_floor=0
    def history_count(self):
        return max(self.history_floor,len(self.locators)+self.certificates+self.orphans+len(self.audit_receipts))
    def anchor(self):return Anchor(self.scope,self.current.root,self.work,self.verification_work,self.work+self.verification_work,self.attempts,self.resources_hash)
    def trusted(self,cp,anchor):
        if self.resources!=EXPERIMENTAL or self.resources_hash!=q.fingerprint(self.resources) or self.scope!=q.fingerprint((VERSION,self.admission,self.resources)):raise Error('resource contract changed')
        if self.record_head is not self._record_pin or self.record_head.checkpoint!=self.current.root or self.index_rows!=self.record_head.index_rows:raise Error('logical record ledger changed')
        if not self.certificate_refs or self.certificate_refs[-1]!=self.certificate:raise Error('stale physical certificate')
        super().trusted(cp,anchor)
    def known(self,cp):
        if type(cp) is not q.Checkpoint or cp.scope!=self.scope or not 0<=cp.ordinal<len(self.issued_roots) or self.issued_roots[cp.ordinal]!=cp.root:raise Error('checkpoint not issued by this successor experiment')
    def issued(self,cp,meter):
        self.known(cp);ref=self.certificate_refs[cp.ordinal];body=self.archive.manifest(ref,meter)
        raw=self.archive.blob(ref,body['payload'],meter);value=json.loads(raw)
        if value['checkpoint']!=events.plain(cp) or value['resources']!=events.plain(self.resources):raise Error('foreign target certificate')
    @property
    def index(self):
        if self._index is None:
            if self.current is None:return Index()
            if self._meter_active is None:raise Error('charged index resolution required')
            return self.verify(self._meter_active)
        return self._index
    def verify(self,meter,*,target=None,end=None):
        target=target or self.current;self.known(target)
        end=target.ordinal if end is None else end
        if type(end) is not int or not 0<=end<=target.ordinal:raise Error('bounded certificate prefix required')
        if len(self.steps)!=self.current.ordinal+1 or len(self.certificate_refs)!=len(self.steps) or len(self.issued_roots)!=len(self.steps) or self.steps[-1]!=self.current.prefix:raise Error('incomplete physical head')
        previous=None;prior_step=None;index=Index();quote_ids=();last=(0,0,0);last_engine=0
        for ordinal,ref in enumerate(self.certificate_refs[:end+1]):
            body=self.archive.manifest(ref,meter)
            if body['kind']!='certificate' or ref.sequence!=ordinal or body['previous']!=previous or body['extra']!={'step':self.steps[ordinal],'resources':self.resources_hash}:raise Error('certificate chain mismatch')
            raw=self.archive.blob(ref,body['payload'],meter);value=json.loads(raw)
            if z.canonical(value)!=raw or set(value)!={'checkpoint','index_delta','resources','audit_credit','engine_records'} or value['resources']!=events.plain(self.resources):raise Error('successor certificate schema')
            cp=value['checkpoint']
            if q.fingerprint(cp)!=self.issued_roots[ordinal] or (cp['version'],cp['scope'],cp['source'],cp['profile_hash'],cp['ordinal'],cp['prefix'])!=(q.VERSION,self.scope,self.source,self.admission.profile_hash,ordinal,self.steps[ordinal]):raise Error('foreign certificate or resource binding')
            counters=(cp['work'],cp['verification_work'],cp['attempts'])
            if any(new<old for new,old in zip(counters,last)):raise Error('reduced certificate counters')
            if value['audit_credit']!=self.resources.credit(ordinal):raise Error('altered audit credit')
            if type(value['engine_records']) is not int or value['engine_records']<last_engine:raise Error('reduced logical engine ledger')
            last_engine=value['engine_records']
            step=self.decode(self.steps[ordinal],meter)
            if type(step) is not q.Step or step.ordinal!=ordinal or step.previous!=prior_step:raise Error('reordered or omitted semantic step')
            ids=() if ordinal==0 else q.identity_delta(step.command,step.record.result,(step.record,))
            if step.identities!=ids:raise Error('false semantic identities')
            meter.io(len(z.canonical(events.plain((step.command,ids)))),'identity_verification')
            candidate=index.identities(ids,meter)
            delta=() if candidate is index else candidate.chunks[-1]
            if events.plain(delta)!=value['index_delta'] or candidate.root(meter)!=cp['index_root']:raise Error('divergent immutable index')
            quote_ids+=tuple(x.identity for x in step.quotes)
            if q.fingerprint(quote_ids)!=cp['tape_root']:raise Error('quote identity prefix mismatch')
            index=candidate;previous=z.ref_dict(ref);prior_step=self.steps[ordinal];last=counters
            meter.io(len(raw),'certificate_verify')
        if end==target.ordinal and value['checkpoint']!=events.plain(target):raise Error('target checkpoint mismatch')
        if target==self.current and end==target.ordinal and (index.size!=self.index_rows or quote_ids!=self.quote_ids):raise Error('incomplete current index')
        if target==self.current and end==target.ordinal and last_engine!=self.record_head.engine:raise Error('logical record floor mismatch')
        if not self.archive.read_only:self._index=index
        return index
    def put(self,kind,raw,meter):
        writable(self.archive);budget_lane(self,meter,'operational')
        try:return super().put(kind,raw,meter)
        finally:
            self.history_floor=self.history_count();meter.history_records=self.history_floor;meter._check()
    def chain(self,checkpoint,meter,upto=None):
        self.known(checkpoint);end=checkpoint.ordinal if upto is None else upto
        if type(end) is not int or not 0<=end<=checkpoint.ordinal:raise Error('invalid chain prefix')
        previous=None
        for ordinal,key in enumerate(self.steps[:end+1]):
            step=self.decode(key,meter)
            if type(step) is not q.Step or step.ordinal!=ordinal or step.previous!=previous:raise Error('divergent semantic chain')
            meter.hot=max(meter.hot,self._resident_base+2*self.locators[key][2]);meter.io(self.locators[key][2],'stream_materialization')
            yield step;previous=key

class Session(old.Session):
    @property
    def _audit(self):return self.store.audit_cursor
    @_audit.setter
    def _audit(self,value):
        writable(self.store.archive);budget_lane(self.store,self.store._meter_active,'audit');self.store.audit_cursor=value
    @property
    def _audit_started(self):return self.store.audit_started
    @_audit_started.setter
    def _audit_started(self,value):
        writable(self.store.archive);raise Error('audit clock is managed by validated target admission')
    @property
    def audit_work(self):return self.store.audit_work
    @audit_work.setter
    def audit_work(self,value):
        writable(self.store.archive);raise Error('audit ledger is monotonic and internally managed')
    @property
    def resources(self):return self.store.resources
    @property
    def operational_work(self):return self.store.work
    @property
    def audit_budget_work(self):return self.store.verification_work
    def __init__(self,source,directory,*,profile,resources,opt_in=False,market=False):
        if hasattr(self,'store'):writable(self.store.archive)
        if opt_in is not True or profile!=v.profiles.BALANCED or resources!=EXPERIMENTAL:raise ValueError('explicit successor resources and balanced opt-in required')
        self.profile=v.profiles.admit(profile);self.started=perf_counter();v.safety(self.started)
        model=w.Model(source,profile=profile,opt_in=True,market=market)
        self.store=Store(model.admission,directory,resources);self.store.started=self.started;self.admission=model.admission
        meter=self._meter();meter.engine(model.creation_cost,'creation',model._owner._record_count(model._owner._head))
        try:
            raw,sources=q.freeze(source,meter);self.store.source=self.store.put('source',raw,meter)
            for key,value in sources.items():self.store.datasets[key]=self.store.put('dataset',value,meter)
            initial=q.Step(None,0,None,None,0,(),None,(),q.core(model),())
            raw,_=q.freeze(initial,meter);node=self.store.put('genesis',raw,meter);self._issue(node,initial,Index(),meter)
        finally:self.store.work+=meter.work;self.last_cost=meter.report();self._last_model=weakref.ref(model);self.store.release()
    def _meter(self,verification=False):
        s=self.store;r=self.resources
        if r!=EXPERIMENTAL or self.profile!=s.admission.profile or self.profile!=v.profiles.BALANCED:raise Error('foreign successor resources')
        if s.current is not None:s.trusted(s.current,s.anchor())
        hot=len(z.canonical(events.plain((s.locators,s.datasets,s.steps,s.certificate_refs,s.issued_roots,s.quote_ids,s.current,self.admission,s.audit_cursor,s.audit_target,s.audit_receipts,r))))
        remaining=r.audit_work-s.verification_work if verification else r.operational_work-s.work
        meter=Meter(self.profile,remaining,s.bytes,hot,s.index_rows,lane='audit' if verification else 'operational',combined_remaining=r.combined_work-s.work-s.verification_work)
        meter.history_records=s.history_count();meter.logical_engine_floor=0 if s.record_head is None else s.record_head.engine
        meter.metadata_records=len(s.locators)+len(s.certificate_refs)+len(s.audit_receipts)+16
        meter.index_bytes=s.index_bytes
        meter.archive_references=sum(1+(size+z.SEGMENT-1)//z.SEGMENT for _,_,size in s.locators.values())+2*len(s.certificate_refs)+len(s.steps)+len(s.datasets)+len(s.issued_roots)+2*len(s.audit_receipts)
        if self._audit is not None:meter.cursor_records=2;meter.cursor_entries=128+64*len(self._audit.verified);meter.archive_references+=len(self._audit.verified)
        meter._check();s._meter_active=meter;s._resident_base=hot;return meter
    def auditability(self,ordinal=None):
        ordinal=self.checkpoint.ordinal if ordinal is None else ordinal;required=self.resources.credit(ordinal)
        return dict(ordinal=ordinal,required=required,available=self.resources.audit_work-self.audit_budget_work,
            funded=self.resources.audit_work-self.audit_budget_work>=required,
            guarantee='credit at admission for one successful bounded replay; not universal feasibility or irrevocable reservation')
    def _issue(self,node,step,index,meter):
        writable(self.store.archive);budget_lane(self.store,meter,'operational')
        if type(index) is not Index:raise Error('immutable index required')
        credit=self.auditability(step.ordinal)
        if not credit['funded']:raise Error('future audit credit admission gate')
        prior=self.store._index or Index()
        if index.size<prior.size or any(a is not b for a,b in zip(prior.chunks,index.chunks)):raise Error('index base was not shared immutably')
        delta=() if index.size==prior.size else index.chunks[-1]
        root=index.root(meter);meter.io(len(z.canonical(events.plain(delta))),'index_delta')
        meter.scratch=max(meter.scratch,16384);meter.codec_entries=max(meter.codec_entries,160);meter.charge(1536,'checkpoint_seal')
        cp=q.Checkpoint(q.VERSION,self.store.scope,self.store.source,self.admission.profile_hash,node,step.ordinal,root,
            q.fingerprint(self.store.quote_ids+tuple(x.identity for x in step.quotes)),self.store.work+meter.work,self.store.verification_work,
            self.store.attempts,self.store.generation+1,(step.core.watermark,step.core.prefix))
        meter.history_records=len(self.store.locators)+self.store.certificates+self.store.orphans+len(self.store.audit_receipts)+1;meter._check()
        raw=z.canonical(dict(checkpoint=events.plain(cp),index_delta=events.plain(delta),resources=events.plain(self.resources),audit_credit=credit['required'],engine_records=max(meter.records,meter.logical_engine_floor)))
        previous=None if self.store.certificate is None else z.ref_dict(self.store.certificate)
        try:
            ref=self.store.archive.prepare_blob(step.ordinal,'certificate',raw,meter,previous=previous,extra=dict(step=node,resources=self.store.resources_hash),fault='write' if self.store.fault=='index' else None)
            if self.store.fault in ('index','publish'):raise OSError('injected index/before publication failure')
            v.safety(self.started)
        except Exception:self.store.orphans+=1;raise
        self.store.current=cp;self.store.certificate=ref;self.store.certificates+=1;self.store.generation+=1
        self.store.certificate_refs+=(ref,);self.store.issued_roots+=(cp.root,);self.store.steps+=(node,)
        self.store.index_rows=index.size;self.store.index_bytes=meter.index_bytes;self.store._index=index;self.store.audit_credit=credit['required']
        self.store.record_head=RecordHead(cp.root,max(meter.records,meter.logical_engine_floor),index.size);self.store._record_pin=self.store.record_head
        self.store.history_floor=self.store.history_count()
    @classmethod
    def resume(cls,store,checkpoint,*,trusted_anchor,resources,opt_in=False):
        writable(store.archive)
        if resources!=EXPERIMENTAL or resources!=store.resources:raise Error('explicit successor resource binding required')
        return super().resume(store,checkpoint,trusted_anchor=trusted_anchor,opt_in=opt_in)
    def _assemble(self,meter,upto=None):
        target=self.store.audit_target if meter.lane=='audit' and self.store.audit_target is not None else self.checkpoint
        index=self.store.verify(meter,target=target,end=upto);source=self.store.decode(self.store.source,meter)
        model=w.Model(source,profile=self.profile,opt_in=True,market=self.admission.market)
        if model.admission!=self.admission:raise Error('source admission mismatch')
        meter.engine(model.creation_cost,'materialization_source',model._owner._record_count(model._owner._head))
        records=[];histories={};quotes=();retained=0
        for step in self.store.chain(target,meter,upto):
            current=step.core;quotes+=step.quotes
            kept=len(z.canonical(events.plain((step.record,step.books,step.quotes))));retained+=kept
            meter.hot=max(meter.hot,self.store._resident_base+retained+2*self.store.locators[self.store.steps[step.ordinal]][2]);meter.io(kept,'retained_materialization')
            if step.record is not None:records.append(step.record)
            for delta in step.books:
                ex,au=histories.setdefault(delta.owners,([],[]));ex.extend(delta.extensions);au.extend(delta.audits)
        books=tuple(q.attach_book(model,desc,*histories[desc.owners],current) for desc in current.books)
        if self.admission.market:head=q.c._Head(tuple(records),current.pools,books,current.watermark,current.prefix)
        else:head=w.Head(tuple(records),current.pools,books,current.watermark,current.prefix,current.orders,current.policies,current.proposals,current.revisions,current.replacements)
        model._owner._head=head;model._owner._seal=current.owner_seal;model._anchor=(head,current.owner_seal);self._allow(model,meter)
        return model,step,quotes,index
    def _materialize(self,meter):
        model,step,_,index=self._assemble(meter)
        if index.root(meter)!=self.checkpoint.index_root:raise Error('incomplete semantic index')
        return model,(step,)
    def apply(self,command,tape,*,expected_checkpoint=None,fault=None):
        writable(self.store.archive);self._check()
        if expected_checkpoint is not None and expected_checkpoint!=self.checkpoint.root:raise Error('stale extension anchor')
        self.store.fault=fault;meter=self._meter();self.store.attempts+=1;model=None;prior=self.checkpoint
        try:
            model,_=self._materialize(meter);old_head=model._owner._head
            oldbooks=tuple((book,book._head,book._seal,book.extensions,book._fixtures) for _,book in old_head.lifecycle_books)
            self._allow(model,meter);result=w.apply(model,command,tape);meter.engine(result.cost,'forward',model._owner._record_count(model._owner._head))
            if result.status in ('blocked','rejected','unavailable'):return result
            for book,head,seal,extensions,fixtures in oldbooks:
                if book._head is not head or book._seal!=seal or book.extensions!=extensions or book._fixtures!=fixtures:raise Error('mutated prefix')
            record,deltas,count=q.delta_verify(model,old_head,command,tape,result,meter)
            if not record:return result
            ids=q.identity_delta(command,result,record);index=self.store.index.identities(ids,meter)
            rowids=tuple(x.identity for x in tape.rows)
            if len(rowids)<len(self.store.quote_ids):
                if rowids!=self.store.quote_ids[:len(rowids)]:raise Error('divergent quote prefix')
                quotes=()
            else:
                if rowids[:len(self.store.quote_ids)]!=self.store.quote_ids:raise Error('divergent quote prefix')
                quotes=tape.rows[len(self.store.quote_ids):]
            meta=tuple((f.name,getattr(tape,f.name)) for f in z.fields(tape) if f.name!='rows')
            step=q.Step(prior.prefix,prior.ordinal+1,command,meta,len(tape.rows),tuple(quotes),record[0],deltas,q.core(model),ids)
            raw,sources=q.freeze(step,meter)
            if sources:raise Error('unexpected mathematical source')
            node=self.store.put('extension',raw,meter)
            if self.store.decode(node,meter)!=step:raise Error('typed read-back mismatch')
            self._issue(node,step,index,meter);self.store.quote_ids+=tuple(x.identity for x in quotes);self.last_verified_delta=count;return result
        finally:
            self.store.work+=meter.work;self.last_cost=meter.report();self.store.release()
            if model is not None:self._last_model=weakref.ref(model)
    def _trusted_cursor(self,cursor):
        target=self.store.audit_target
        if type(cursor) is not old.Cursor or cursor!=self._audit or cursor.version!=AUDIT or target is None or cursor.target!=target.root or cursor.scope!=self.store.scope or cursor.profile_hash!=self.admission.profile_hash:raise Error('unknown or adulterated successor cursor')
        self.store.known(target)
        if cursor.work>self.audit_work:raise Error('reduced audit ledger')
    def begin_audit(self,checkpoint=None):
        writable(self.store.archive);self.store.trusted(self.checkpoint,self.anchor)
        target=checkpoint or self.checkpoint;self.store.known(target)
        if self._audit is not None and (not self._audit.complete or self._audit.target==target.root):raise Error('audit target already active or complete')
        old_target,old_started=self.store.audit_target,self._audit_started
        started=perf_counter();meter=self._meter(True)
        try:
            self.store.audit_target=target;self.store.audit_started=started
            self.store.issued(target,meter);self.store.verify(meter,target=target,end=0)
            step=self.store.decode(self.store.steps[0],meter)
            model=w.Model(self.store.decode(self.store.source,meter),profile=self.profile,opt_in=True,market=self.admission.market)
            meter.engine(model.creation_cost,'audit_genesis',model._owner._record_count(model._owner._head))
            if model.admission!=self.admission or q.core(model)!=step.core or step.previous is not None:raise Error('false audit genesis')
            cursor=old.Cursor(AUDIT,self.store.scope,self.admission.profile_hash,target.root,self.store.steps[0],self.store.steps[0],
                (self.store.steps[0],),q.fingerprint(q.core(model)),(step.core.watermark,step.core.prefix),Index().root(meter),self.audit_work+meter.work,target.ordinal==0)
            self._publish_cursor(cursor,meter);return cursor
        except Exception:self.store.audit_target=old_target;self.store.audit_started=old_started;raise
        finally:self.store.audit_work+=meter.work;self.store.verification_work+=meter.work;self.last_audit_cost=meter.report();self.store.release()
    def _publish_cursor(self,cursor,meter):
        writable(self.store.archive);budget_lane(self.store,meter,'audit');ref=None
        try:
            if cursor.complete:
                meter.history_records+=1;meter._check()
                raw=z.canonical(dict(version=AUDIT,cursor=events.plain(cursor),resources=self.store.resources_hash))
                ref=self.store.archive.prepare_blob(len(cursor.verified)-1,'audit-receipt',raw,meter,extra=dict(target=cursor.target))
            super()._publish_cursor(cursor,meter)
        except Exception:
            if ref is not None:self.store.orphans+=1
            raise
        if ref is not None:self.store.audit_receipts+=((cursor.target,cursor.root,ref),);self.store.history_floor=self.store.history_count()
    def advance_audit(self,cursor,*,fault=None):
        writable(self.store.archive);self.store.trusted(self.checkpoint,self.anchor);self._trusted_cursor(cursor);v.safety(self._audit_started)
        if cursor.complete:raise Error('audit already complete')
        target=self.store.audit_target;meter=self._meter(True)
        try:
            self.store.issued(target,meter);ordinal=len(cursor.verified)-1
            if cursor.verified!=self.store.steps[:ordinal+1] or cursor.current!=self.store.steps[ordinal]:raise Error('audit prefix omitted or reordered')
            model,prior,quotes,index=self._assemble(meter,ordinal)
            if q.fingerprint(q.core(model))!=cursor.state_hash or (prior.core.watermark,prior.core.prefix)!=cursor.frontier or index.root(meter)!=cursor.index_root:raise Error('inconsistent prior audited state')
            key=self.store.steps[ordinal+1];step=self.store.decode(key,meter)
            if type(step) is not q.Step or step.previous!=cursor.current or step.ordinal!=ordinal+1:raise Error('divergent audit extension')
            quotes+=step.quotes;tape=q.c.Tape(**dict(step.tape_meta),rows=quotes[:step.tape_length])
            self._allow(model,meter);model._started=self._audit_started;result=w.apply(model,step.command,tape)
            meter.engine(result.cost,'independent_financial_replay',model._owner._record_count(model._owner._head))
            if replace(result,cost=())!=step.record.result or q.core(model)!=step.core:raise Error('independent replay mismatch')
            ids=q.identity_delta(step.command,result,(step.record,))
            if ids!=step.identities:raise Error('false consumed identities')
            index=index.identities(ids,meter);root=index.root(meter);complete=step.ordinal==target.ordinal
            if complete and (key!=target.prefix or root!=target.index_root):raise Error('incomplete terminal replay')
            candidate=replace(cursor,current=key,verified=cursor.verified+(key,),state_hash=q.fingerprint(q.core(model)),frontier=(step.core.watermark,step.core.prefix),index_root=root,work=self.audit_work+meter.work,complete=complete)
            if fault=='publish':raise OSError('injected audit publication failure')
            self._publish_cursor(candidate,meter);return candidate
        finally:self.store.audit_work+=meter.work;self.store.verification_work+=meter.work;self.last_audit_cost=meter.report();self.store.release()
    def audit_view(self,cursor):
        self._trusted_cursor(cursor);meter=self._meter(True)
        try:
            self.store.issued(self.store.audit_target,meter);core=self.store.decode(cursor.current,meter).core
            if q.fingerprint(core)!=cursor.state_hash:raise Error('altered audited core')
            return dict(verified=cursor.complete,pending=self.store.audit_target.ordinal+1-len(cursor.verified),states=tuple(s for book in core.books for s in book.states if s.intent in book.owners),pools=core.pools,work=self.audit_work,cursor=cursor.root)
        finally:self.store.verification_work+=meter.work;self.store.release()
