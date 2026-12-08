"""F.2 opt-in physical F.1 certificates and progressive independent audit.

E.6 bounded chunks/readers, F.1 semantic verification, unchanged E.4/E.5/B.
No restart, transactions, automatic orphan adoption or global cache.
"""
from dataclasses import dataclass,replace
from hashlib import sha256
from time import perf_counter
import json,os,weakref
from . import semantic_checkpoint_v1 as q

z=q.codec_base;w=q.w;v=q.v;events=q.events
VERSION='sf-archived-checkpoint-1'
AUDIT='sf-progressive-operational-audit-1'
Error=q.CheckpointError


@dataclass(frozen=True)
class Cursor:
    version:str
    scope:str
    profile_hash:str
    target:str
    initial:str
    current:str
    verified:tuple
    state_hash:str
    frontier:tuple
    index_root:str
    work:int
    complete:bool
    @property
    def root(self):return q.fingerprint(self)


class Meter(q.Budget):
    def _check(self):
        super()._check()
        if self.records+5*self.index_rows+getattr(self,'history_records',0)+getattr(self,'cursor_records',0)>self.profile.limits[0]:raise events.EvaluationLimitError('F.2 accumulated records')
        if self.entries+getattr(self,'cursor_entries',0)>self.profile.limits[2]:raise events.EvaluationLimitError('F.2 cursor entries')
        if self.references+5*self.index_rows+getattr(self,'archive_references',0)>4096:raise events.EvaluationLimitError('F.2 archive references')
    def report(self):
        r=super().report();r['records']+=getattr(self,'cursor_records',0);r['entries']+=getattr(self,'cursor_entries',0)
        r['evidence_references']+=getattr(self,'archive_references',0)
        r['record_composition']=dict(engine=self.records,index_reservations=5*self.index_rows,
            archived_nodes_and_certificates=getattr(self,'history_records',0),audit_cursors=getattr(self,'cursor_records',0))
        return r


class Archive(z.Archive):
    """E.6 chunk format/read guards; new semantic manifest, never legacy adoption."""
    def manifest(self,ref,meter):
        path=self.folder(ref)/'manifest.json'
        try:size=path.stat().st_size
        except OSError as exc:raise Error('missing semantic manifest') from exc
        raw=self._read(path,size,ref.root,meter)
        try:body=json.loads(raw)
        except (ValueError,UnicodeError) as exc:raise Error('invalid manifest') from exc
        if z.canonical(body)!=raw or body.get('version')!=VERSION or body.get('scope')!=self.scope or body.get('sequence')!=ref.sequence:raise Error('foreign semantic manifest')
        return body
    def prepare_blob(self,sequence,kind,raw,meter,*,previous=None,extra=None,fault=None):
        if len(raw)>z.INDIVIDUAL:raise Error('individual JSON/codec 1 MiB')
        self.attempt+=1;stage=self.path/('pending-'+str(sequence)+'-'+str(self.attempt));stage.mkdir()
        def write(name,value):
            meter.archive=self.physical_bytes()+len(value);meter._check();meter.io(len(value),'write')
            with (stage/name).open('xb') as stream:
                if fault=='write':stream.write(value[:len(value)//2]);raise OSError('injected segment write')
                stream.write(value);stream.flush();os.fsync(stream.fileno())
            meter.archive=self.physical_bytes();meter._check()
        chunks=[]
        for j,offset in enumerate(range(0,len(raw),z.SEGMENT)):
            part=raw[offset:offset+z.SEGMENT];name='payload-'+str(j).zfill(4)+'.seg';digest=sha256(part).hexdigest();write(name,part)
            chunks.append(dict(name=name,bytes=len(part),sha256=digest,id=z.digest((z.VERSION,self.scope,sequence,name,digest))))
        if fault=='seal':raise OSError('injected semantic sealing failure')
        body=dict(version=VERSION,scope=self.scope,sequence=sequence,kind=kind,previous=previous,
            payload=dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),chunks=chunks),extra=extra)
        manifest=z.canonical(body);write('manifest.json',manifest)
        ref=z.Reference(self.scope,sequence,sha256(manifest).hexdigest());target=self.folder(ref)
        if target.exists():raise Error('immutable archive path already present; no orphan adoption')
        stage.rename(target)
        if self.blob(ref,self.manifest(ref,meter)['payload'],meter)!=raw:raise Error('archive read-back mismatch')
        return ref


class Store:
    def __init__(self,admission,directory):
        self.admission=admission;self.scope=q.fingerprint((VERSION,admission))
        self.archive=Archive(directory,self.scope,opt_in=True)
        self.locators={};self.datasets={};self.steps=();self.quote_ids=();self.certificate_refs=()
        self.work=self.verification_work=self.attempts=self.generation=self.certificates=self.orphans=0
        self.current=self.certificate=None;self.index_rows=self.index_bytes=0
        self._meter_active=None;self._index=None;self.fault=None
        self.audit_cursor=None;self.audit_started=None;self.audit_work=0
    @property
    def bytes(self):return self.archive.physical_bytes()
    def anchor(self):return q.Anchor(self.scope,self.current.root,self.work,self.attempts,self.verification_work)
    def trusted(self,cp,anchor):
        if type(cp) is not q.Checkpoint or cp.version!=q.VERSION or cp.scope!=self.scope or cp!=self.current:raise Error('checkpoint not locally issued/current')
        if anchor!=self.anchor():raise Error('obsolete or reduced ledger anchor')
        if cp.source!=self.source or cp.profile_hash!=self.admission.profile_hash:raise Error('foreign source/profile')
        if cp.work>self.work or cp.verification_work>self.verification_work or cp.attempts>self.attempts:raise Error('reduced checkpoint counters')
    def release(self):self._meter_active=None;self._index=None;self.fault=None
    @property
    def index(self):
        if self._index is None:
            if self.current is None:return {}
            if self._meter_active is None:raise Error('index resolution requires charged operation')
            self.verify(self._meter_active)
        return self._index
    def verify(self,meter):
        if len(self.steps)!=self.current.ordinal+1 or self.steps[-1]!=self.current.prefix:raise Error('missing or out-of-order step index')
        if len(self.certificate_refs)!=self.current.ordinal+1 or self.certificate_refs[-1]!=self.certificate:raise Error('incomplete certificate reference chain')
        previous=None;index={};last_work=last_verification=last_attempts=0
        for ordinal,ref in enumerate(self.certificate_refs):
            body=self.archive.manifest(ref,meter)
            if body['kind']!='certificate' or ref.sequence!=ordinal or body['previous']!=previous or body['extra']!={'step':self.steps[ordinal]}:raise Error('divergent certificate chain')
            raw=self.archive.blob(ref,body['payload'],meter);value=json.loads(raw)
            if z.canonical(value)!=raw or set(value)!={'checkpoint','index_delta'}:raise Error('noncanonical certificate evidence')
            cp=value['checkpoint']
            if (cp['version'],cp['scope'],cp['source'],cp['profile_hash'],cp['ordinal'],cp['prefix'])!=(q.VERSION,self.scope,self.source,self.admission.profile_hash,ordinal,self.steps[ordinal]):raise Error('foreign historical certificate')
            if cp['work']<last_work or cp['verification_work']<last_verification or cp['attempts']<last_attempts:raise Error('nonmonotonic certificate counters')
            rows=value['index_delta'];normalized=[]
            for row in rows:
                if type(row) is not list or len(row)!=2 or type(row[0]) is not list or len(row[0])!=2 or not all(type(x) is str for x in row[0]) or type(row[1]) is not str:raise Error('index delta schema')
                key=tuple(row[0])
                if key in index:raise Error('duplicated archived index identity')
                index[key]=row[1];normalized.append((key,row[1]))
            if normalized!=sorted(normalized) or q.fingerprint(tuple(sorted(index.items())))!=cp['index_root']:raise Error('omitted/altered segmented index')
            meter.io(len(raw),'certificate_chain_verify');previous=z.ref_dict(ref)
            last_work,last_verification,last_attempts=cp['work'],cp['verification_work'],cp['attempts']
        if value['checkpoint']!=events.plain(self.current):raise Error('incompatible semantic certificate')
        index_bytes=len(z.canonical(tuple(sorted(index.items()))));meter.index_bytes=max(meter.index_bytes,index_bytes);meter.io(index_bytes,'index_verify')
        if len(index)!=self.index_rows or q.fingerprint(self.quote_ids)!=self.current.tape_root:raise Error('omitted historical identities')
        self._index=index
    def put(self,kind,raw,meter):
        key=q.fingerprint((q.VERSION,self.scope,kind,sha256(raw).hexdigest()))
        if key in self.locators:raise Error('existing node is not silently adopted')
        sequence=0 if self.current is None else self.current.ordinal+1
        try:ref=self.archive.prepare_blob(sequence,kind,raw,meter,previous=None if self.current is None else self.current.prefix,
            extra=dict(node=key),fault=self.fault if self.fault in ('write','seal') else None)
        except Exception:self.orphans+=1;raise
        self.locators[key]=(kind,ref,len(raw));meter.history_records=len(self.locators)+self.certificates+self.orphans
        meter.archive=self.bytes;meter._check();return key
    def raw(self,key,meter):
        if key not in self.locators:raise Error('missing node reference')
        kind,ref,_=self.locators[key];body=self.archive.manifest(ref,meter)
        if body['kind']!=kind or body['extra']!={'node':key}:raise Error('node locator mismatch')
        raw=self.archive.blob(ref,body['payload'],meter)
        if q.fingerprint((q.VERSION,self.scope,kind,sha256(raw).hexdigest()))!=key:raise Error('altered semantic node')
        return raw
    def decode(self,key,meter):return q.thaw(self.raw(key,meter),meter,lambda ident:self.raw(self.datasets[ident],meter))
    def chain(self,checkpoint,meter,upto=None):
        if checkpoint!=self.current:raise Error('foreign chain checkpoint')
        end=checkpoint.ordinal if upto is None else upto
        if type(end) is not int or not 0<=end<=checkpoint.ordinal:raise Error('invalid prefix bound')
        previous=None
        for ordinal,key in enumerate(self.steps[:end+1]):
            step=self.decode(key,meter)
            if type(step) is not q.Step or step.previous!=previous or step.ordinal!=ordinal:raise Error('omitted, duplicated or reordered segment')
            meter.hot=max(meter.hot,self._resident_base+2*self.locators[key][2]);meter.io(self.locators[key][2],'stream_materialization')
            yield step
            previous=key


class Session(q.Session):
    @property
    def _audit(self):return self.store.audit_cursor
    @_audit.setter
    def _audit(self,value):self.store.audit_cursor=value
    @property
    def _audit_started(self):return self.store.audit_started
    @_audit_started.setter
    def _audit_started(self,value):self.store.audit_started=value
    @property
    def audit_work(self):return self.store.audit_work
    @audit_work.setter
    def audit_work(self,value):self.store.audit_work=value
    def __init__(self,source,directory,*,profile,opt_in=False,market=False):
        if opt_in is not True or profile!=v.profiles.BALANCED:raise ValueError('explicit F.2 balanced opt-in required')
        self.profile=v.profiles.admit(profile);self.started=perf_counter();v.safety(self.started)
        model=w.Model(source,profile=profile,opt_in=True,market=market)
        self.store=Store(model.admission,directory);self.store.started=self.started;self.admission=model.admission
        self._audit=None;self.audit_work=0;self._audit_started=None
        meter=self._meter();meter.engine(model.creation_cost,'creation',model._owner._record_count(model._owner._head))
        try:
            raw,sources=q.freeze(source,meter);self.store.source=self.store.put('source',raw,meter)
            for key,value in sources.items():self.store.datasets[key]=self.store.put('dataset',value,meter)
            initial=q.Step(None,0,None,None,0,(),None,(),q.core(model),())
            raw,_=q.freeze(initial,meter);node=self.store.put('genesis',raw,meter);self._issue(node,initial,{},meter)
        finally:
            self.store.work+=meter.work;self.last_cost=meter.report();self._last_model=weakref.ref(model);self.store.release()
    def _meter(self,verification=False):
        if self.profile!=v.profiles.BALANCED or self.profile!=self.store.admission.profile:raise Error('foreign capacity profile')
        store=self.store
        hot=len(z.canonical(events.plain((store.locators,store.datasets,store.steps,store.certificate_refs,store.quote_ids,store.current,self.admission,getattr(self,'_audit',None)))))
        meter=Meter(self.profile,self.profile.limits[4]-store.work-store.verification_work,store.bytes,hot,store.index_rows)
        meter.history_records=len(store.locators)+store.certificates+store.orphans
        meter.index_bytes=store.index_bytes
        meter.archive_references=sum(1+(size+z.SEGMENT-1)//z.SEGMENT for _,_,size in store.locators.values())+2*len(store.certificate_refs)+len(store.steps)+len(store.datasets)
        if getattr(self,'_audit',None) is not None:meter.cursor_records=2;meter.cursor_entries=128+64*len(self._audit.verified);meter.archive_references+=len(self._audit.verified)
        meter._check();store._meter_active=meter;store._resident_base=hot
        return meter
    def _issue(self,node,step,index,meter):
        rows=tuple(sorted(index.items()));raw_index=z.canonical(rows)
        meter.index_rows=len(index);meter.index_bytes=max(meter.index_bytes,len(raw_index));meter.io(len(raw_index),'incremental_index')
        meter.scratch=max(meter.scratch,16384);meter.codec_entries=max(meter.codec_entries,160);meter.charge(1536,'checkpoint_seal')
        cp=q.Checkpoint(q.VERSION,self.store.scope,self.store.source,self.admission.profile_hash,node,step.ordinal,
            q.fingerprint(rows),q.fingerprint(self.store.quote_ids+tuple(x.identity for x in step.quotes)),
            self.store.work+meter.work,self.store.verification_work,self.store.attempts,self.store.generation+1,(step.core.watermark,step.core.prefix))
        meter.history_records=len(self.store.locators)+self.store.certificates+self.store.orphans+1;meter._check()
        old_index=self.store._index or {}
        if any(index.get(key)!=proof for key,proof in old_index.items()):raise Error('historical index changed')
        delta=tuple((key,proof) for key,proof in rows if key not in old_index)
        raw=z.canonical(dict(checkpoint=events.plain(cp),index_delta=delta))
        previous=None if self.store.certificate is None else z.ref_dict(self.store.certificate)
        try:
            ref=self.store.archive.prepare_blob(step.ordinal,'certificate',raw,meter,previous=previous,extra=dict(step=node),fault='write' if self.store.fault=='index' else None)
            if self.store.fault in ('index','publish'):raise OSError('injected index/before publication failure')
            v.safety(self.started)
        except Exception:self.store.orphans+=1;raise
        self.store.certificate=ref;self.store.current=cp;self.store.certificates+=1;self.store.generation+=1
        self.store.certificate_refs+=(ref,)
        self.store.steps+= (node,);self.store.index_rows=len(index);self.store.index_bytes=len(raw_index);self.store._index=index
    @classmethod
    def resume(cls,store,checkpoint,*,trusted_anchor,opt_in=False):
        if opt_in is not True:raise ValueError('explicit F.2 continuation required')
        store.trusted(checkpoint,trusted_anchor);s=cls.__new__(cls)
        s.store=store;s.profile=store.admission.profile;s.admission=store.admission;s.started=store.started
        meter=s._meter()
        try:
            store.verify(meter);step=store.decode(checkpoint.prefix,meter)
            if type(step) is not q.Step or step.ordinal!=checkpoint.ordinal or (step.core.watermark,step.core.prefix)!=checkpoint.frontier:raise Error('checkpoint frontier mismatch')
            v.safety(s.started)
        finally:store.work+=meter.work;s.last_cost=meter.report();store.release()
        return s
    def _assemble(self,meter,upto=None):
        self.store.verify(meter);source=self.store.decode(self.store.source,meter)
        model=w.Model(source,profile=self.profile,opt_in=True,market=self.admission.market)
        if model.admission!=self.admission:raise Error('source admission mismatch')
        meter.engine(model.creation_cost,'materialization_source',model._owner._record_count(model._owner._head))
        records=[];histories={};quotes=();index={};current=None;retained=0
        for step in self.store.chain(self.checkpoint,meter,upto):
            current=step.core;quotes+=step.quotes
            kept=len(z.canonical(events.plain((step.record,step.books,step.quotes))))
            retained+=kept;meter.hot=max(meter.hot,self.store._resident_base+retained+2*self.store.locators[self.store.steps[step.ordinal]][2])
            meter.io(kept,'retained_materialization')
            if step.record is not None:records.append(step.record)
            for delta in step.books:
                ex,au=histories.setdefault(delta.owners,([],[]));ex.extend(delta.extensions);au.extend(delta.audits)
            self._identities(index,step.identities)
        books=tuple(q.attach_book(model,desc,*histories[desc.owners],current) for desc in current.books)
        if self.admission.market:head=q.c._Head(tuple(records),current.pools,books,current.watermark,current.prefix)
        else:head=w.Head(tuple(records),current.pools,books,current.watermark,current.prefix,current.orders,current.policies,current.proposals,current.revisions,current.replacements)
        model._owner._head=head;model._owner._seal=current.owner_seal;model._anchor=(head,current.owner_seal);self._allow(model,meter)
        return model,step,quotes,index
    @staticmethod
    def _identities(index,identities):
        for category,key,proof in identities:
            if (category,key) in index and (category!='observations' or index[category,key]!=proof):raise Error('duplicate historical effect')
            index[category,key]=proof
    def _materialize(self,meter):
        model,step,_,index=self._assemble(meter)
        if q.fingerprint(tuple(sorted(index.items())))!=self.checkpoint.index_root:raise Error('incomplete semantic identity index')
        return model,(step,)
    def apply(self,command,tape,*,expected_checkpoint=None,fault=None):
        self.store.fault=fault
        try:return super().apply(command,tape,expected_checkpoint=expected_checkpoint)
        finally:self.store.release()
    def _core(self):
        self._check();meter=self._meter(True)
        try:self.store.verify(meter);return self.store.decode(self.checkpoint.prefix,meter).core
        finally:self.store.verification_work+=meter.work;self.store.release()
    def lookup(self,category,key):
        self._check();meter=self._meter(True)
        try:self.store.verify(meter);return self.store.index.get((category,key))
        finally:self.store.verification_work+=meter.work;self.store.release()
    def begin_audit(self):
        self.store.trusted(self.checkpoint,self.anchor)
        if self.profile!=self.admission.profile or self.admission!=self.store.admission:raise Error('audit admission/profile changed')
        if self._audit is not None:raise Error('audit already started; no budget reset')
        self._audit_started=perf_counter();meter=self._meter(True)
        try:
            self.store.verify(meter);step=self.store.decode(self.store.steps[0],meter);index={}
            original=w.Model(self.store.decode(self.store.source,meter),profile=self.profile,opt_in=True,market=self.admission.market)
            meter.engine(original.creation_cost,'audit_genesis',original._owner._record_count(original._owner._head))
            if original.admission!=self.admission or type(step) is not q.Step or step.ordinal!=0 or step.previous is not None or step.identities or q.core(original)!=step.core:raise Error('false genesis semantic state')
            cursor=Cursor(AUDIT,self.store.scope,self.admission.profile_hash,self.checkpoint.root,self.store.steps[0],self.store.steps[0],
                (self.store.steps[0],),q.fingerprint(q.core(original)),(step.core.watermark,step.core.prefix),q.fingerprint(tuple(sorted(index.items()))),self.audit_work+meter.work,self.checkpoint.ordinal==0)
            self._publish_cursor(cursor,meter)
            return cursor
        finally:self.audit_work+=meter.work;self.store.verification_work+=meter.work;self.last_audit_cost=meter.report();self.store.release()
    def _publish_cursor(self,cursor,meter):
        raw=z.canonical(events.plain(cursor));meter.hot+=2*len(raw);meter.cursor_records=2
        meter.cursor_entries=128+64*len(cursor.verified);meter.archive_references+=len(cursor.verified)
        meter.io(len(raw),'audit_cursor');v.safety(self._audit_started);meter._check();self._audit=cursor
    def _trusted_cursor(self,cursor):
        if type(cursor) is not Cursor or cursor!=self._audit or cursor.version!=AUDIT or cursor.scope!=self.store.scope or cursor.profile_hash!=self.admission.profile_hash or cursor.target!=self.checkpoint.root:raise Error('unknown, adulterated or stale audit cursor')
        if cursor.work>self.audit_work:raise Error('reduced audit ledger')
    def advance_audit(self,cursor,*,fault=None):
        self.store.trusted(self.checkpoint,self.anchor);self._trusted_cursor(cursor);v.safety(self._audit_started)
        if cursor.complete:raise Error('audit already complete; duplicate advance')
        meter=self._meter(True)
        try:
            ordinal=len(cursor.verified)-1
            if cursor.verified!=self.store.steps[:ordinal+1] or cursor.current!=self.store.steps[ordinal]:raise Error('omitted/reordered audit segments')
            model,prior,quotes,index=self._assemble(meter,ordinal)
            if q.fingerprint(q.core(model))!=cursor.state_hash or (prior.core.watermark,prior.core.prefix)!=cursor.frontier or q.fingerprint(tuple(sorted(index.items())))!=cursor.index_root:raise Error('inconsistent audited state')
            key=self.store.steps[ordinal+1];step=self.store.decode(key,meter)
            if type(step) is not q.Step or step.previous!=cursor.current or step.ordinal!=ordinal+1:raise Error('divergent audit extension')
            quotes+=step.quotes;tape=q.c.Tape(**dict(step.tape_meta),rows=quotes[:step.tape_length])
            self._allow(model,meter);model._started=self._audit_started
            result=w.apply(model,step.command,tape)
            meter.engine(result.cost,'progressive_financial_replay',model._owner._record_count(model._owner._head))
            if replace(result,cost=())!=step.record.result or q.core(model)!=step.core:raise Error('independent progressive semantic mismatch')
            ids=q.identity_delta(step.command,result,(step.record,))
            if ids!=step.identities:raise Error('omitted or forged consumed identity')
            self._identities(index,ids);complete=step.ordinal==self.checkpoint.ordinal
            index_root=q.fingerprint(tuple(sorted(index.items())))
            if complete and (key!=self.checkpoint.prefix or index_root!=self.checkpoint.index_root):raise Error('incomplete terminal audit')
            candidate=replace(cursor,current=key,verified=cursor.verified+(key,),state_hash=q.fingerprint(q.core(model)),
                frontier=(step.core.watermark,step.core.prefix),index_root=index_root,work=self.audit_work+meter.work,complete=complete)
            if fault=='publish':raise OSError('injected audit publication failure')
            self._publish_cursor(candidate,meter);return candidate
        finally:self.audit_work+=meter.work;self.store.verification_work+=meter.work;self.last_audit_cost=meter.report();self.store.release()
    def audit_view(self,cursor):
        self._trusted_cursor(cursor);meter=self._meter(True)
        try:
            self.store.verify(meter);core=self.store.decode(cursor.current,meter).core
            if q.fingerprint(core)!=cursor.state_hash:raise Error('altered audited state')
            return dict(verified=cursor.complete,pending=self.checkpoint.ordinal+1-len(cursor.verified),states=tuple(s for book in core.books for s in book.states if s.intent in book.owners),pools=core.pools,work=self.audit_work,cursor=cursor.root)
        finally:self.store.verification_work+=meter.work;self.store.release()
    def audit(self):raise Error('use begin_audit/advance_audit/audit_view; no hidden full-prefix budget reset')
