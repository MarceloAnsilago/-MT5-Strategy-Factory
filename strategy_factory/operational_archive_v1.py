"""Opt-in E.6 cold evidence, authenticated indices, no operational restore API.

Reuses O12.7D's bounded trusted codec and O12.6G's immutable segment/last seal
principles. B/E.5/E.4 remain the computation authority. Archives contain replay
inputs and complete result evidence, never a directly hydrated financial engine.
"""
from dataclasses import dataclass,fields,is_dataclass,replace
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from types import MethodType
import json,os,re,weakref
from . import operational_persistence_v1 as old
from . import order_validity_v1 as w

v,events=w.v,w.events
VERSION='sf-operational-archive-1'
INDEX='sf-operational-index-1'
SEGMENT=128*1024
INDIVIDUAL=1048576
CATEGORIES=('orders','events','activations','fills','cancellations','revisions','requests','substitutions','liquidity','segments','references')

class ArchiveError(ValueError):pass


def canonical(value):return events.encoded(value)
def digest(value):return sha256(canonical(value)).hexdigest()

@dataclass(frozen=True)
class Reference:
    scope: str
    sequence: int
    root: str

@dataclass(frozen=True)
class Payload:
    command: object
    tape: object
    result: object
    proposals: tuple
    revisions: tuple
    orders: tuple

@dataclass(frozen=True)
class Current:
    states: tuple
    pools: tuple
    orders: tuple
    intentions: tuple

@dataclass(frozen=True)
class Head:
    reference: Reference
    current: Current
    index_rows: int
    payloads: int


class Meter:
    """Same quotas; archive physical bytes also count in the combined envelope.

Work is cumulative; sequential codec/engine reservations use maxima, while their
coexistence with archive, old hot view and candidate is conservatively additive.
"""
    def __init__(self,profile,remaining,archive,hot,index_rows):
        self.remaining=remaining;self.profile=profile;self.limit=min(profile.limits[1],max(0,remaining))
        self.work=0;self.archive=archive;self.hot=hot;self.index_rows=index_rows
        self.codec_entries=self.engine_entries=self.scratch=self.engine_bytes=0
        self.entries=self.bytes=self.references=self.records=0
        self.index_bytes=0;self.phases={};self.read_bytes=self.written_bytes=0;self._check()
    def _check(self):
        self.entries=5*64*self.index_rows+self.codec_entries+self.engine_entries
        self.bytes=self.archive+self.hot+self.scratch+self.engine_bytes+5*self.index_bytes
        limits=self.profile.limits
        for name,value,maximum in (('work',self.work,self.limit),('entries',self.entries,limits[2]),('bytes',self.bytes,limits[3]),('records',self.records+5*self.index_rows,limits[0]),('references',self.references+5*self.index_rows,4096)):
            if value>maximum:raise events.EvaluationLimitError('E.6 '+('cumulative work' if name=='work' and self.remaining<=self.profile.limits[1] else 'combined '+name))
    def charge(self,n,phase):
        self.work+=n;self.phases[phase]=self.phases.get(phase,0)+n;self._check()
    def io(self,n,phase):
        self.scratch=max(self.scratch,2*n)
        self.codec_entries=max(self.codec_entries,64+(n+511)//512)
        if phase=='read':self.read_bytes+=n
        if phase=='write':self.written_bytes+=n
        self.charge(256+(n+15)//16,phase)
    def codec(self,cost):
        self.codec_entries=max(self.codec_entries,cost.entries)
        self.scratch=max(self.scratch,cost.buffer+cost.transient)
        self.charge(cost.work,'codec')
    def engine(self,cost,phase,records=0):
        cost=dict(cost);self.engine_entries=max(self.engine_entries,cost.get('entries',0))
        self.engine_bytes=max(self.engine_bytes,cost.get('evidence_bytes',0))
        self.references=max(self.references,cost.get('evidence_references',0))
        self.records=max(self.records,records)
        self.charge(cost.get('work',0),phase)
    def report(self):
        return dict(work=self.work,entries=self.entries,evidence_bytes=self.bytes,evidence_references=self.references+5*self.index_rows,
            operation_limit=self.limit,experiment_remaining=self.remaining,archive_bytes=self.archive,hot_bytes=self.hot,scratch=self.scratch,engine_bytes=self.engine_bytes,
            engine_entries=self.engine_entries,index_rows=self.index_rows,index_copy_reservations=5,index_working_bytes=5*self.index_bytes,records=self.records+5*self.index_rows,
            read_bytes=self.read_bytes,written_bytes=self.written_bytes,phase_work=dict(self.phases))


class Codec(old.Codec):
    def __init__(self,cost,resolver=None):
        super().__init__(cost,resolver)
        for module in (w.d.intents,w.b,w.c,w.d,w.n,w.e,v,v.controls,w,w.revisions,v.profiles):
            for cls in vars(module).values():
                if isinstance(cls,type) and is_dataclass(cls):self.types[cls.__module__+'.'+cls.__qualname__]=cls
        for cls in (Reference,Payload,Current):self.types[cls.__module__+'.'+cls.__qualname__]=cls


def codec_cost(meter):
    # Historical source/codec ceilings remain independent of the operational profile.
    return old.Cost((min(256,meter.profile.limits[0]),min(2000000,max(0,meter.limit-meter.work)),
                     min(100000,meter.profile.limits[2]-64*meter.index_rows),min(INDIVIDUAL,meter.profile.limits[3])))


def freeze(value,meter):
    cost=codec_cost(meter);codec=Codec(cost)
    try:return old._dump(codec.freeze(value),cost),codec.sources
    finally:meter.codec(cost)


def thaw(raw,meter,resolver):
    cost=codec_cost(meter);codec=Codec(cost,resolver)
    try:return codec.thaw(old._parse(raw,cost))
    finally:meter.codec(cost)


def ref_dict(ref):return None if ref is None else dict(scope=ref.scope,sequence=ref.sequence,root=ref.root)
def as_ref(raw):
    if type(raw) is not dict or set(raw)!=set(('scope','sequence','root')):raise ArchiveError('reference schema')
    return Reference(**raw)


def index_add(rows,category,key,ordinal,field,offset,proof,meter):
    meter.charge(1+len(rows),'index')
    entry=[category,key,ordinal,field,offset,proof]
    old_entry=next((r for r in rows if r[:2]==entry[:2]),None)
    if old_entry is not None:
        if old_entry[-1]!=proof:raise ArchiveError('divergent indexed identity')
        return
    rows.append(entry)


def index_payload(rows,payload,ordinal,segment_id,chunks,meter):
    index_add(rows,'segments',segment_id,ordinal,'payload',0,segment_id,meter)
    for i,chunk in enumerate(chunks):index_add(rows,'references',chunk['id'],ordinal,'chunk',i,chunk['sha256'],meter)
    if type(payload) is not Payload:return
    r=payload.result
    for i,state in enumerate(r.states):
        for key in ('intent:'+state.intent,'local:'+state.local_order):
            index_add(rows,'orders',key,ordinal,'states',i,digest((state.intent,state.local_order)),meter)
    for i,order in enumerate(payload.orders):
        index_add(rows,'orders','operational:'+order.identity,ordinal,'orders',i,digest(order.identity),meter)
    for i,raw_event in enumerate(r.events):
        event=getattr(raw_event,'event',raw_event)
        proof=digest(events.plain(raw_event));index_add(rows,'events',event.event_id,ordinal,'events',i,proof,meter)
        if event.fill_id:index_add(rows,'fills',event.fill_id,ordinal,'events',i,proof,meter)
        if event.kind in ('propose_cancel','cancel_started','cancel_rejected','cancel_confirmed'):
            index_add(rows,'cancellations',event.event_id,ordinal,'events',i,proof,meter)
        if event.kind in ('propose_send','propose_cancel') and event.request:
            index_add(rows,'requests',event.request,ordinal,'events',i,proof,meter)
    for category,values in (('activations',getattr(r,'activations',())),('liquidity',r.consumptions),('revisions',payload.revisions),('requests',payload.proposals)):
        field='consumptions' if category=='liquidity' else 'proposals' if values is payload.proposals else category
        for i,value in enumerate(values):index_add(rows,category,value.identity,ordinal,field,i,digest(events.plain(value)),meter)
    if type(payload.command) is w.Replacement:index_add(rows,'substitutions',payload.command.key,ordinal,'command',0,digest(events.plain(payload.command)),meter)


class Archive:
    """Read/write experimental evidence only; every read needs the live trusted anchor."""
    def __init__(self,directory,scope,*,opt_in=False):
        if opt_in is not True or not re.fullmatch('[0-9a-f]{64}',scope):raise ValueError('explicit isolated archive scope required')
        self.path=Path(directory).resolve();self.path.mkdir(parents=True,exist_ok=False)
        self.scope=scope;self.attempt=0;self.read_only=False
    @classmethod
    def open(cls,directory,scope,*,opt_in=False):
        if opt_in is not True or not re.fullmatch('[0-9a-f]{64}',scope):raise ValueError('explicit trusted archive scope required')
        result=cls.__new__(cls);result.path=Path(directory).resolve()
        if not result.path.is_dir() or result.path.is_symlink():raise ArchiveError('existing isolated archive required')
        result.scope=scope;result.attempt=0;result.read_only=True
        return result

    def physical_bytes(self):
        total=0
        for p in self.path.rglob('*'):
            if p.is_symlink():raise ArchiveError('archive symlink forbidden')
            if p.is_file():total+=p.stat().st_size
        return total
    def folder(self,ref):
        if type(ref) is not Reference or ref.scope!=self.scope or type(ref.sequence) is not int or not 0<=ref.sequence<=128 or not re.fullmatch('[0-9a-f]{64}',ref.root):raise ArchiveError('foreign or invalid reference')
        p=self.path/(str(ref.sequence).zfill(4)+'-'+ref.root)
        if p.is_symlink() or not p.resolve().is_relative_to(self.path):raise ArchiveError('archive path escape')
        return p
    def _read(self,path,size,expected,meter,maximum=INDIVIDUAL):
        if not 0<=size<=maximum or path.is_symlink():raise ArchiveError('bounded immutable file required')
        try:
            with path.open('rb') as stream:raw=stream.read(size+1)
        except OSError as exc:raise ArchiveError('missing archived evidence') from exc
        meter.io(len(raw),'read')
        if len(raw)!=size or sha256(raw).hexdigest()!=expected:raise ArchiveError('incomplete or altered archived file')
        return raw
    def manifest(self,ref,meter):
        folder=self.folder(ref);p=folder/'manifest.json'
        try:size=p.stat().st_size
        except OSError as exc:raise ArchiveError('missing sealed manifest') from exc
        raw=self._read(p,size,ref.root,meter)
        try:body=json.loads(raw)
        except (ValueError,UnicodeError) as exc:raise ArchiveError('manifest JSON') from exc
        if canonical(body)!=raw or body.get('version')!=VERSION or body.get('scope')!=self.scope or body.get('sequence')!=ref.sequence:raise ArchiveError('foreign/noncanonical manifest')
        return body
    def blob(self,ref,descriptor,meter):
        result=[];total=0
        if type(descriptor) is not dict or set(descriptor)!=set(('bytes','sha256','chunks')):raise ArchiveError('blob descriptor schema')
        for j,part in enumerate(descriptor['chunks']):
            if set(part)!=set(('name','bytes','sha256','id')) or not re.fullmatch('[a-z0-9-]+[.]seg',part['name']):raise ArchiveError('invalid segment reference')
            raw=self._read(self.folder(ref)/part['name'],part['bytes'],part['sha256'],meter,SEGMENT)
            expected=digest((VERSION,self.scope,ref.sequence,part['name'],part['sha256']))
            if part['id']!=expected:raise ArchiveError('segment identity mismatch')
            result.append(raw);total+=len(raw)
            if total>INDIVIDUAL:raise ArchiveError('individual codec/hash 1 MiB remains')
        raw=b''.join(result);meter.io(len(raw),'resolution')
        if total!=descriptor['bytes'] or sha256(raw).hexdigest()!=descriptor['sha256']:raise ArchiveError('blob digest mismatch')
        return raw
    def chain(self,anchor,meter):
        chain=[];current=anchor
        while True:
            body=self.manifest(current,meter);chain.append((current,body))
            if body['previous'] is None:
                if current.sequence!=0:raise ArchiveError('incomplete manifest chain')
                break
            previous=as_ref(body['previous'])
            if previous.sequence!=current.sequence-1:raise ArchiveError('manifest causal ordinal')
            current=previous
        return tuple(reversed(chain))
    def source(self,chain,meter):
        ref,body=chain[0]
        def resolve(identity):
            if identity not in body['datasets']:raise ArchiveError('unresolved source reference')
            return self.blob(ref,body['datasets'][identity],meter)
        return thaw(self.blob(ref,body['payload'],meter),meter,resolve)
    def payload(self,ref,body,meter,source_body,source_ref):
        def resolve(identity):
            if identity not in source_body['datasets']:raise ArchiveError('foreign dataset reference')
            return self.blob(source_ref,source_body['datasets'][identity],meter)
        return thaw(self.blob(ref,body['payload'],meter),meter,resolve)
    def verify_index(self,anchor,meter):
        chain=self.chain(anchor,meter);expected=[]
        for ref,body in chain:
            payload=None if ref.sequence==0 else self.payload(ref,body,meter,chain[0][1],chain[0][0])
            segment=digest((VERSION,self.scope,ref.sequence,body['previous'],body['payload']['sha256']))
            if body['segment']!=segment:raise ArchiveError('segment root mismatch')
            index_payload(expected,payload,ref.sequence,segment,body['payload']['chunks'],meter)
            for identity,descriptor in sorted(body['datasets'].items()):
                if ref.sequence!=0:raise ArchiveError('unexpected new source')
                self.blob(ref,descriptor,meter)
                for i,chunk in enumerate(descriptor['chunks']):index_add(expected,'references',chunk['id'],ref.sequence,'source:'+identity,i,chunk['sha256'],meter)
        ref,body=chain[-1]
        raw=self._read(self.folder(ref)/'index.json',body['index_bytes'],body['index_sha256'],meter)
        meter.index_bytes=max(meter.index_bytes,len(raw));meter._check()
        index=json.loads(raw)
        expected=sorted(expected,key=lambda row:(row[0],row[1]))
        if canonical(index)!=raw or index!={'version':INDEX,'scope':self.scope,'sequence':ref.sequence,'rows':expected}:raise ArchiveError('altered, stale, incomplete or foreign index')
        meter.index_rows=len(expected);meter._check()
        return chain,expected
    def prepare(self,previous,payload,rows,meter,*,fault=None):
        if self.read_only:raise ArchiveError('read-only evidence archive, no operational resume')
        sequence=0 if previous is None else previous.sequence+1
        if sequence>128:raise ArchiveError('bounded 128 operation contract')
        raw,sources=freeze(payload,meter)
        if sequence and sources:raise ArchiveError('new mathematical source not admitted')
        self.attempt+=1;stage=self.path/('pending-'+str(sequence)+'-'+str(self.attempt));stage.mkdir()
        def write(name,value):
            meter.archive=self.physical_bytes()+len(value);meter._check()
            meter.io(len(value),'write')
            with (stage/name).open('xb') as stream:
                if fault=='write':stream.write(value[:len(value)//2]);raise OSError('injected segment write')
                stream.write(value);stream.flush();os.fsync(stream.fileno())
            meter.archive=self.physical_bytes();meter._check()
        def blob(prefix,value):
            parts=[]
            for j,offset in enumerate(range(0,len(value),SEGMENT)):
                piece=value[offset:offset+SEGMENT];name=prefix+'-'+str(j).zfill(4)+'.seg';sha=sha256(piece).hexdigest()
                write(name,piece)
                parts.append(dict(name=name,bytes=len(piece),sha256=sha,id=digest((VERSION,self.scope,sequence,name,sha))))
            return dict(bytes=len(value),sha256=sha256(value).hexdigest(),chunks=parts)
        if (sequence==0 and type(payload) is not w.b.IntentSource) or (sequence>0 and type(payload) is not Payload):raise ArchiveError('typed archive payload required')
        descriptor=blob('payload',raw)
        datasets={key:blob('source-'+key,value) for key,value in sorted(sources.items())}
        if fault=='seal':raise OSError('injected segment sealing failure')
        segment=digest((VERSION,self.scope,sequence,ref_dict(previous),descriptor['sha256']))
        candidate=[list(r) for r in rows];index_payload(candidate,payload,sequence,segment,descriptor['chunks'],meter);candidate.sort(key=lambda row:(row[0],row[1]))
        for identity,source in sorted(datasets.items()):
            for i,chunk in enumerate(source['chunks']):index_add(candidate,'references',chunk['id'],sequence,'source:'+identity,i,chunk['sha256'],meter)
        candidate.sort(key=lambda row:(row[0],row[1]))
        meter.index_rows=len(candidate);meter._check()
        index=canonical(dict(version=INDEX,scope=self.scope,sequence=sequence,rows=candidate))
        meter.index_bytes=max(meter.index_bytes,len(index));meter._check()
        write('index.json',index)
        if fault=='index':raise OSError('injected index publication failure')
        body=dict(version=VERSION,origin='isolated-synthetic-offline',scope=self.scope,sequence=sequence,previous=ref_dict(previous),segment=segment,
                  payload=descriptor,datasets=datasets,index_bytes=len(index),index_sha256=sha256(index).hexdigest())
        encoded=canonical(body);write('manifest.json',encoded)
        ref=Reference(self.scope,sequence,sha256(encoded).hexdigest());target=self.folder(ref)
        if target.exists():raise ArchiveError('immutable committed path already exists')
        stage.rename(target)
        # Read the new files and the complete chain/index before the live pointer swap.
        self.verify_index(ref,meter)
        if sequence==0:
            resolved=self.source(self.chain(ref,meter),meter)
            if w.n.source_plain(resolved)!=w.n.source_plain(payload):raise ArchiveError('source roundtrip mismatch')
        if fault=='publish':raise OSError('injected failure before live publication')
        return ref,len(candidate)


def reserved_records(owner,head):
    return type(owner)._record_count(owner,head)+owner._e6_record_reservation


class Session:
    """Cold between operations; no checkpoint, restart or automatic transaction recovery."""
    def __init__(self,source,directory,*,profile,opt_in=False,market=False):
        if opt_in is not True:raise ValueError('explicit E.6 opt-in required')
        self.profile=v.profiles.admit(profile);self.market=market;self._started=perf_counter()
        self._work=0;self.verification_work=0;self.last_cost={};self._head=None
        v.safety(self._started)
        model=self._new(source)
        self.admission=model.admission;self.scope=digest((VERSION,events.plain(self.admission)))
        self.archive=Archive(directory,self.scope,opt_in=True)
        meter=Meter(profile,profile.limits[4],0,0,0)
        meter.engine(model.creation_cost,'creation',model._owner._record_count(model._owner._head))
        try:
            current=self._current(model);meter.hot=len(canonical(events.plain((current,self.admission,self._work))));meter.io(meter.hot,'residence')
            ref,count=self.archive.prepare(None,source,[],meter)
            self._head=Head(ref,current,count,0)
        finally:
            self._work+=meter.work;self.last_cost=meter.report();self._last_model=weakref.ref(model)
        self._anchor=self._head
    def _new(self,source):
        return w.Model(source,profile=self.profile,opt_in=True,market=self.market) if self.profile==v.profiles.BALANCED else v.Model(source,profile=self.profile,opt_in=True,market=self.market)
    def _current(self,model):return Current(model.states,model.pools,model.orders if not self.market else (),model.intentions)
    def _validate(self,audit=False):
        if self._head is not self._anchor or self._head.reference.scope!=self.scope or digest((VERSION,events.plain(self.admission)))!=self.scope or self.profile!=self.admission.profile:raise ArchiveError('live head or admission identity changed')
        v.safety(perf_counter() if audit else self._started)
    @property
    def states(self):return self._head.current.states
    @property
    def pools(self):return self._head.current.pools
    @property
    def orders(self):return self._head.current.orders
    @property
    def intentions(self):return self._head.current.intentions
    @property
    def cumulative_work(self):return self._work
    def _meter(self,verification=False):
        hot=len(canonical(events.plain((self._head,self.admission,self._work,self.verification_work,self.last_cost))))
        meter=Meter(self.profile,self.profile.limits[4]-(self.verification_work if verification else self._work),self.archive.physical_bytes(),hot,self._head.index_rows)
        meter.index_bytes=(self.archive.folder(self._head.reference)/'index.json').stat().st_size
        meter._check();meter.io(hot,'residence')
        return meter
    def _allow(self,model,meter,started=None):
        # Every audit reconstruction and forward operation shares the SAME outer
        # operation/experiment remainder. No fresh experiment budget is granted.
        remainder=meter.limit-meter.work
        owner=model._owner
        owner._e6_record_reservation=meter.index_rows+len(self.states)+len(self.orders)+len(self.intentions)
        owner._record_count=MethodType(reserved_records,owner)
        model._work=self.profile.limits[4]-max(0,remainder)
        model._started=self._started if started is None else started
    def _rebuild(self,meter,started=None):
        chain,rows=self.archive.verify_index(self._head.reference,meter)
        source=self.archive.source(chain,meter);model=self._new(source);model._started=self._started if started is None else started
        if model.admission!=self.admission:raise ArchiveError('cold replay experiment identity')
        meter.engine(model.creation_cost,'reconstruction',model._owner._record_count(model._owner._head))
        for ref,body in chain[1:]:
            payload=self.archive.payload(ref,body,meter,chain[0][1],chain[0][0])
            self._allow(model,meter,started);result=(w.apply if self.profile==v.profiles.BALANCED else v.apply)(model,payload.command,payload.tape)
            meter.engine(result.cost,'reconstruction',model._owner._record_count(model._owner._head))
            if result.status in ('blocked','rejected','unavailable') or replace(result,cost=())!=payload.result:raise ArchiveError('semantic cold replay mismatch: '+result.reason)
        if self._current(model)!=self._head.current:raise ArchiveError('current state differs from archived replay')
        return model,rows
    def apply(self,command,tape,*,fault=None):
        self._validate();meter=self._meter();model=None;prior=self._head
        try:
            model,rows=self._rebuild(meter)
            proposals=len(getattr(model,'proposals',()));revisions=len(getattr(model,'revisions',()))
            self._allow(model,meter)
            result=(w.apply if self.profile==v.profiles.BALANCED else v.apply)(model,command,tape)
            meter.engine(result.cost,'forward',model._owner._record_count(model._owner._head))
            if result.status in ('blocked','rejected','unavailable'):return replace(result,cost=tuple(sorted((k,meter.report()[k]) for k in ('work','entries','evidence_bytes','evidence_references'))))
            payload=Payload(command,tape,replace(result,cost=()),tuple(getattr(model,'proposals',()))[proposals:],tuple(getattr(model,'revisions',()))[revisions:],self._current(model).orders)
            ref,count=self.archive.prepare(prior.reference,payload,rows,meter,fault=fault)
            current=self._current(model)
            candidate_size=len(canonical(events.plain((current,self.admission,ref))))
            meter.hot+=candidate_size;meter.io(candidate_size,'residence')
            v.safety(self._started)
            self._head=Head(ref,current,count,prior.payloads+1);self._anchor=self._head
            return replace(result,cost=tuple(sorted((k,meter.report()[k]) for k in ('work','entries','evidence_bytes','evidence_references'))))
        finally:
            self._work+=meter.work;self.last_cost=meter.report()
            if model is not None:self._last_model=weakref.ref(model)
    def audit(self):
        self._validate(audit=True);meter=self._meter(True);started=perf_counter()
        try:
            started=perf_counter();model,rows=self._rebuild(meter,started)
            # Full existing semantic/evidence audit, not O(delta).
            budget=model._owner._budget();model._owner._resident(budget,model._owner._head)
            if model._owner._integrity(budget,model._owner._head)!=model._owner._seal:raise ArchiveError('cold retained B evidence mismatch')
            meter.engine(v.c._cost(budget),'audit',model._owner._record_count(model._owner._head))
            v.safety(started)
            return dict(verified=True,states=model.states,pools=model.pools,work=meter.work,cost=meter.report(),indices=len(rows))
        finally:
            self.verification_work+=meter.work
            v.safety(started)
    def lookup(self,category,key):
        self._validate(audit=True);meter=self._meter(True);started=perf_counter()
        try:
            chain,rows=self.archive.verify_index(self._head.reference,meter)
            row=next((r for r in rows if r[:2]==[category,key]),None)
            if row is None:raise ArchiveError('nonexistent authenticated reference')
            ref,body=chain[row[2]]
            if category=='segments':return self.archive.blob(ref,body['payload'],meter)
            if category=='references':
                descriptor=body['datasets'][row[3][7:]] if row[3].startswith('source:') else body['payload']
                chunk=descriptor['chunks'][row[4]]
                return self.archive._read(self.archive.folder(ref)/chunk['name'],chunk['bytes'],chunk['sha256'],meter,SEGMENT)
            payload=self.archive.payload(ref,body,meter,chain[0][1],chain[0][0])
            value=payload.command if row[3]=='command' else getattr(payload,row[3])[row[4]] if row[3] in ('orders','proposals','revisions') else getattr(payload.result,row[3])[row[4]]
            return value
        finally:
            self.verification_work+=meter.work
            v.safety(started)
    def admit(self,command,tape):return self.apply(command,tape)
    def evaluate(self,command,tape):return self.apply(command,tape)
    def control(self,command,tape):return self.apply(command,tape)
    def operate(self,command,tape):return self.apply(command,tape)


    def index(self):
        self._validate(audit=True);meter=self._meter(True);started=perf_counter()
        try:
            _,rows=self.archive.verify_index(self._head.reference,meter)
            return tuple(tuple(row) for row in rows)
        finally:
            self.verification_work+=meter.work
            v.safety(started)

    def collect(self,field):
        if field not in ('proposals','revisions'):raise ValueError('closed evidence collection')
        self._validate(audit=True);meter=self._meter(True);started=perf_counter()
        try:
            chain,_=self.archive.verify_index(self._head.reference,meter);result=[]
            for ref,body in chain[1:]:
                payload=self.archive.payload(ref,body,meter,chain[0][1],chain[0][0]);result.extend(getattr(payload,field))
            return tuple(result)
        finally:
            self.verification_work+=meter.work
            v.safety(started)

    @property
    def proposals(self):return self.collect('proposals')
    @property
    def revisions(self):return self.collect('revisions')



def audit_archive(directory,anchor,*,profile,market=False,opt_in=False):
    """Standalone full replay with an external anchor; returns no runnable session.

    This reads archived evidence after the live Session is gone. It does NOT
    restore an operational ledger or grant permission to resume an experiment.
    """
    if opt_in is not True or type(anchor) is not Reference:raise ValueError('trusted archive reference and opt-in required')
    profile=v.profiles.admit(profile);started=perf_counter();v.safety(started)
    archive=Archive.open(directory,anchor.scope,opt_in=True)
    meter=Meter(profile,profile.limits[4],archive.physical_bytes(),0,0)
    chain,rows=archive.verify_index(anchor,meter);source=archive.source(chain,meter)
    model=w.Model(source,profile=profile,opt_in=True,market=market) if profile==v.profiles.BALANCED else v.Model(source,profile=profile,opt_in=True,market=market)
    if digest((VERSION,events.plain(model.admission)))!=anchor.scope:raise ArchiveError('archive profile/source identity mismatch')
    meter.engine(model.creation_cost,'replay',model._owner._record_count(model._owner._head))
    for ref,body in chain[1:]:
        payload=archive.payload(ref,body,meter,chain[0][1],chain[0][0])
        model._started=started;model._work=profile.limits[4]-max(0,meter.limit-meter.work)
        result=(w.apply if profile==v.profiles.BALANCED else v.apply)(model,payload.command,payload.tape)
        meter.engine(result.cost,'replay',model._owner._record_count(model._owner._head))
        if replace(result,cost=())!=payload.result:raise ArchiveError('standalone semantic replay mismatch')
    budget=model._owner._budget();model._owner._resident(budget,model._owner._head)
    if model._owner._integrity(budget,model._owner._head)!=model._owner._seal:raise ArchiveError('standalone evidence audit')
    meter.engine(v.c._cost(budget),'audit',model._owner._record_count(model._owner._head));v.safety(started)
    return dict(verified=True,states=model.states,pools=model.pools,work=meter.work,cost=meter.report(),indices=len(rows),operational_resume=False)
