"""F.1: trusted semantic checkpoints and incremental transition certificates.

No files, operational restore, E.6 integration or global cache. A checkpoint is
issued only after producer validation AND B-based verification of the new delta.
Historical evidence is immutable typed data, not retained runtime instances.
"""
from copy import copy
from dataclasses import dataclass,replace
from hashlib import sha256
from time import perf_counter
from types import MethodType
import weakref
from . import operational_archive_v1 as codec_base

w=codec_base.w;v=w.v;b=w.b;c=w.c;d=w.d;n=w.n;e=w.e;events=w.events
VERSION='sf-semantic-checkpoint-1'

class CheckpointError(ValueError):pass

@dataclass(frozen=True)
class BookCore:
    owners: tuple
    states: tuple
    root: str
    seal: str
    policy: object
    fixture_name: str
    provenance: str

@dataclass(frozen=True)
class BookDelta:
    owners: tuple
    extensions: tuple
    audits: tuple

@dataclass(frozen=True)
class Core:
    owner_seal: str
    orders: tuple
    pools: tuple
    books: tuple
    policies: tuple
    proposals: tuple
    revisions: tuple
    replacements: tuple
    watermark: object
    prefix: object

@dataclass(frozen=True)
class Step:
    previous: str|None
    ordinal: int
    command: object
    tape_meta: object
    tape_length: int
    quotes: tuple
    record: object
    books: tuple
    core: Core
    identities: tuple

@dataclass(frozen=True)
class Checkpoint:
    version: str
    scope: str
    source: str
    profile_hash: str
    prefix: str
    ordinal: int
    index_root: str
    tape_root: str
    work: int
    verification_work: int
    attempts: int
    generation: int
    frontier: tuple
    @property
    def root(self):return events.digest(events.plain(self))

@dataclass(frozen=True)
class Anchor:
    scope: str
    checkpoint: str
    work: int
    attempts: int
    verification_work: int


class Budget(codec_base.Meter):
    def _check(self):
        super()._check()
        if self.records+5*self.index_rows+getattr(self,'history_records',0)>self.profile.limits[0]:raise events.EvaluationLimitError('F.1 combined historical records')
    def report(self):
        value=super().report();value['history_bytes']=value.pop('archive_bytes')
        value['records']+=getattr(self,'history_records',0)
        value['prefix_financial_replayed']=None if 'full_replay' in self.phases else 0
        return value


class Codec(codec_base.Codec):
    def __init__(self,cost,resolver=None):
        super().__init__(cost,resolver)
        for cls in (BookCore,BookDelta,Core,Step,Checkpoint,Anchor):self.types[cls.__module__+'.'+cls.__qualname__]=cls


def freeze(value,meter):
    cost=codec_base.codec_cost(meter);codec=Codec(cost)
    try:return codec_base.old._dump(codec.freeze(value),cost),codec.sources
    finally:meter.codec(cost)


def thaw(raw,meter,resolver):
    cost=codec_base.codec_cost(meter);codec=Codec(cost,resolver)
    try:return codec.thaw(codec_base.old._parse(raw,cost))
    finally:meter.codec(cost)


def fingerprint(value):return events.digest(events.plain(value))


def core(model):
    owner=model._owner;head=owner._head
    books=tuple(BookCore(ids,book.states,book.audit_root,book._seal,book._policy,
                         book._fixtures[0].name,book._fixtures[0].provenance) for ids,book in head.lifecycle_books)
    return Core(owner._seal,() if model.admission.market else model.orders,model.pools,books,
        *(getattr(head,name,()) for name in ('policies','proposals','revisions','replacements')),head.watermark,head.prefix)


def prefix(old,new,label):
    if len(new)<len(old) or new[:len(old)]!=old:raise CheckpointError('divergent '+label+' prefix')
    return new[len(old):]


def event_value(value):return getattr(value,'event',value)


def delta_verify(model,old_head,command,tape,result,meter):
    """Verify only newly appended operational records and B audits.

    Prefix evidence remains under a trusted certificate. B.Book.apply independently
    verifies each NEW audit; no historical financial event is reapplied here.
    Legacy producer integrity scans still run and remain charged separately.
    """
    owner=model._owner;head=owner._head
    record_delta=prefix(old_head.records,head.records,'operational')
    if not record_delta:
        if head!=old_head:raise CheckpointError('unpublished state changed')
        return (),(),0
    if len(record_delta)!=1 or getattr(record_delta[0],'command',getattr(record_delta[0],'request',None))!=command or record_delta[0].result!=replace(result,cost=()):raise CheckpointError('operational extension identity/result mismatch')
    if record_delta[0].prefix!=events.digest(events.plain(tape.prefix(head.watermark))):raise CheckpointError('quote prefix mismatch')
    for name in ('policies','proposals','revisions','replacements'):
        old=getattr(old_head,name,());new=getattr(head,name,())
        added=prefix(old,new,name)
        if added:
            permitted=(name=='policies' and type(command) in (w.Admission,w.Replacement) or
                name=='proposals' and type(command) is w.Command and command.kind=='revise_request' or
                name=='revisions' and type(command) is w.Command and command.kind=='revise_confirm' or
                name=='replacements' and type(command) is w.Replacement)
            if not permitted:raise CheckpointError('unexpected auxiliary semantic extension')
    for old in getattr(old_head,'orders',()):
        new=next((o for o in getattr(head,'orders',()) if o.identity==old.identity),None)
        if new is None or new.intent!=old.intent:raise CheckpointError('historical order omitted')
        if old.activation is not None and new.activation!=old.activation:raise CheckpointError('retroactive activation')
        if old.ticket!=new.ticket and not (type(command) is w.Command and command.kind=='revise_confirm' and command.intent==old.intent and new.ticket.priority==command.priority):raise CheckpointError('retroactive priority')
    previous_pools={p.identity:p for p in old_head.pools};new_pools={p.identity:p for p in head.pools}
    for identity,old in previous_pools.items():
        if identity not in new_pools or new_pools[identity].content!=old.content:raise CheckpointError('historical liquidity changed')
    for identity,new in new_pools.items():
        before=previous_pools[identity].consumed if identity in previous_pools else 0
        if new.consumed-before!=sum(x.quantity for x in result.consumptions if x.pool==identity):raise CheckpointError('liquidity delta conservation')
    old_books=dict(old_head.lifecycle_books);deltas=[];emitted=[];verified=0
    if not set(old_books).issubset({ids for ids,_ in head.lifecycle_books}):raise CheckpointError('historical financial book omitted')
    for ids,book in head.lifecycle_books:
        prior=old_books.get(ids)
        extensions=prefix(() if prior is None else prior.extensions,book.extensions,'B extension')
        audits=prefix(() if prior is None else prior.audits,book.audits,'B audit')
        if not extensions:
            if audits or prior is None or book._head!=prior._head:raise CheckpointError('unexplained B state mutation')
            continue
        if len(extensions)!=1 or len(audits)!=len(extensions[0].fixture.rows):raise CheckpointError('B delta audit coverage')
        ext=extensions[0];old_rows=() if prior is None else prior._fixtures[0].rows
        expected_old='' if prior is None else prior.audit_root
        if ext.reference!=owner.reference or ext.previous!=expected_old or ext.prefix!=events.digest(events.plain(old_rows)):
            raise CheckpointError('B extension root/source mismatch')
        full=b.fixture(ext.fixture.name,ext.fixture.provenance,old_rows+ext.fixture.rows)
        if book._fixtures!=(full,):raise CheckpointError('B manifest completeness')
        envelope=replace(ext,fixture=full)
        root=events.digest((n.VERSION,expected_old,events.plain(envelope)))
        sandbox=copy(book)
        sandbox._head=replace(prior._head,root=root) if prior else b._Head(owner._initial,root=root)
        inner=events.Budget(0,max(0,meter.limit-meter.work),200000,4194304)
        try:
            sandbox._seal=sandbox._integrity(sandbox._head,inner)
            for audit,event in zip(audits,ext.fixture.rows):
                sandbox._limits=(1024,max(1,meter.limit-meter.work-inner.work),200000,4194304)
                checked=sandbox.apply(event,at=audit.delivered_at)
                c._charge(inner,checked.audit)
                cost=dict(checked.cost)
                inner.charge(cost.get('work',0),cost.get('entries',0),cost.get('evidence_bytes',0))
                inner.references+=cost.get('evidence_references',0)
                if checked.status!='applied' or checked.audit!=audit:raise CheckpointError('new B semantic audit mismatch')
                emitted.append(event);verified+=1
            if sandbox.states!=book.states or sandbox.audit_root!=book.audit_root:raise CheckpointError('B candidate state mismatch')
        finally:meter.engine(c._cost(inner),'incremental_B',owner._record_count(head))
        deltas.append(BookDelta(ids,extensions,audits))
    if tuple(event_value(x) for x in result.events)!=tuple(emitted):raise CheckpointError('emitted event delta mismatch')
    allstates={s.intent:s for ids,book in head.lifecycle_books for s in book.states if s.intent in ids}
    if len({s.intent for s in result.states})!=len(result.states) or any(allstates.get(s.intent)!=s for s in result.states):raise CheckpointError('result state differs from B')
    if not {event.intent for event in emitted}.issubset({s.intent for s in result.states}):raise CheckpointError('changed financial state omitted')
    activated={event.intent for event in emitted if event.kind=='activated'}
    if any(event.kind=='fill' and event.intent in activated for event in emitted):raise CheckpointError('activation and fill share extension')
    for activation in getattr(result,'activations',()):
        order=next(o for o in head.orders if o.intent==activation.intent)
        if order.activation!=activation or result.observation is None or activation.observation!=result.observation.identity:raise CheckpointError('activation proof mismatch')
    return tuple(record_delta),tuple(deltas),verified


def identity_delta(command,result,record):
    if not record:return ()
    values=[('commands',command.key,fingerprint(command))]
    if result.observation:values.append(('observations',result.observation.observation_id,result.observation.identity))
    for raw in result.events:
        event=event_value(raw);values.append(('events',event.event_id,fingerprint(event)))
        if event.fill_id:values.append(('fills',event.fill_id,fingerprint(event)))
        if event.kind in ('propose_send','propose_cancel') and event.request:values.append(('requests',event.request,fingerprint(event)))
    for name in ('activations','consumptions'):
        for value in getattr(result,name,()):values.append((name,value.identity,fingerprint(value)))
    return tuple(values)


class Store:
    """Per-experiment immutable typed arena plus locally issued semantic certificates."""
    def __init__(self,admission):
        self.admission=admission;self.scope=fingerprint((VERSION,admission))
        self.nodes={};self.datasets={};self.receipts={};self.index={};self.quote_ids=()
        self.work=0;self.verification_work=0;self.attempts=0;self.generation=0;self.current=None
    @property
    def bytes(self):return sum(len(raw) for _,raw in self.nodes.values())+sum(len(codec_base.canonical(events.plain(cp))) for cp in self.receipts.values())
    def index_root(self):return fingerprint(tuple(sorted(self.index.items())))
    def anchor(self):return Anchor(self.scope,self.current.root,self.work,self.attempts,self.verification_work)
    def put(self,kind,raw,meter):
        meter.io(len(raw),'checkpoint_data')
        key=fingerprint((VERSION,self.scope,kind,sha256(raw).hexdigest()))
        if key not in self.nodes:self.nodes[key]=(kind,raw)
        meter.archive=self.bytes;meter._check();return key
    def raw(self,key,meter):
        if key not in self.nodes:raise CheckpointError('missing checkpoint reference')
        kind,raw=self.nodes[key];meter.io(len(raw),'materialization')
        if fingerprint((VERSION,self.scope,kind,sha256(raw).hexdigest()))!=key:raise CheckpointError('altered checkpoint evidence')
        return raw
    def decode(self,key,meter):
        return thaw(self.raw(key,meter),meter,lambda identity:self.raw(self.datasets[identity],meter))
    def chain(self,checkpoint,meter):
        chain=[];key=checkpoint.prefix
        while key is not None:
            step=self.decode(key,meter)
            if type(step) is not Step:raise CheckpointError('typed semantic prefix required')
            meter.hot+=len(self.nodes[key][1]);meter.io(len(self.nodes[key][1]),'semantic_residence')
            chain.append(step);key=step.previous
        chain.reverse()
        if tuple(s.ordinal for s in chain)!=tuple(range(checkpoint.ordinal+1)):raise CheckpointError('checkpoint ordinal chain')
        return chain
    def trusted(self,checkpoint,anchor):
        if type(checkpoint) is not Checkpoint or checkpoint.version!=VERSION or checkpoint.scope!=self.scope:raise CheckpointError('foreign checkpoint')
        if self.receipts.get(checkpoint.root)!=checkpoint:raise CheckpointError('checkpoint not produced by validated path')
        if self.current!=checkpoint or anchor!=self.anchor():raise CheckpointError('obsolete checkpoint or ledger anchor')
        if checkpoint.source!=self.source or checkpoint.profile_hash!=self.admission.profile_hash:raise CheckpointError('checkpoint source/profile mismatch')
        if checkpoint.index_root!=self.index_root() or checkpoint.tape_root!=fingerprint(self.quote_ids):raise CheckpointError('omitted/divergent historical identities')
        if checkpoint.work>self.work or checkpoint.verification_work>self.verification_work or checkpoint.attempts>self.attempts:raise CheckpointError('checkpoint counter mismatch')


def attach_book(model,descriptor,extensions,audits,core_value):
    owner=model._owner;book=e.Bridge.__new__(e.Bridge)
    book._source,book._intent_book=owner._source,owner._a
    book._intents=owner._intents;book._intent_ids=tuple(i.identity for i in owner._intents)
    book.reference=owner.reference;book.extensions=tuple(extensions);book._policy=descriptor.policy
    rows=tuple(event for ext in extensions for event in ext.fixture.rows)
    fixture=b.fixture(descriptor.fixture_name,descriptor.provenance,rows)
    book._fixtures=(fixture,);book._fixture_ids=(fixture.identity,)
    book._head=b._Head(descriptor.states,tuple(audits),descriptor.root)
    book._limits=owner._limits;book._seal=descriptor.seal;book._resource_profile=model.profile
    book._validate_limits=MethodType(v._bridge_validate,book);book._budget=MethodType(v._bridge_budget,book)
    log=tuple(r for r in core_value.revisions if any(s.intent==r.intent for s in descriptor.states))
    if log:
        book._revision_log=log
        for name,fn in (('_resident',w.revisions.resident),('_evolve',w.revisions.evolve),('_invariants',w.revisions.invariants),('_integrity',w.revisions.integrity)):setattr(book,name,MethodType(fn,book))
    return descriptor.owners,book


class Session:
    def __init__(self,source,*,profile,opt_in=False,market=False):
        if opt_in is not True or profile!=v.profiles.BALANCED:raise ValueError('explicit F.1 balanced opt-in required')
        self.profile=v.profiles.admit(profile);self.started=perf_counter();v.safety(self.started)
        model=w.Model(source,profile=profile,opt_in=True,market=market)
        self.store=Store(model.admission);self.store.started=self.started;self.admission=model.admission
        meter=self._meter();meter.engine(model.creation_cost,'creation',model._owner._record_count(model._owner._head))
        try:
            raw,sources=freeze(source,meter);self.store.source=self.store.put('source',raw,meter)
            for identity,value in sources.items():self.store.datasets[identity]=self.store.put('dataset',value,meter)
            initial=Step(None,0,None,None,0,(),None,(),core(model),())
            raw,_=freeze(initial,meter);node=self.store.put('genesis',raw,meter)
            self._issue(node,initial,{},meter)
        finally:self.store.work+=meter.work;self.last_cost=meter.report();self._last_model=weakref.ref(model)
    def _meter(self,verification=False):
        v.profiles.admit(self.profile)
        if self.profile!=v.profiles.BALANCED:raise CheckpointError('divergent checkpoint profile')
        store=getattr(self,'store',None);work=store.work+store.verification_work if store else 0
        meter=Budget(self.profile,self.profile.limits[4]-work,store.bytes if store else 0,0,len(store.index) if store else 0)
        if store:meter.history_records=len(store.nodes)+len(store.receipts)
        if store:meter.index_bytes=len(codec_base.canonical(tuple(sorted(store.index.items()))))
        return meter
    @property
    def checkpoint(self):return self.store.current
    @property
    def anchor(self):return self.store.anchor()
    @property
    def cumulative_work(self):return self.store.work+self.store.verification_work
    def _check(self):
        if self.profile!=self.admission.profile or self.admission!=self.store.admission:raise CheckpointError('source/profile admission changed')
        self.store.trusted(self.checkpoint,self.anchor);v.safety(self.started)
    def _issue(self,node,step,index,meter):
        # Two 8 KiB control envelopes cover seal/ledger publication, with original
        # serialization coefficients; avoids an uncharged self-referential counter.
        index_raw=codec_base.canonical(tuple(sorted(index.items())))
        meter.index_bytes=max(meter.index_bytes,len(index_raw));meter.io(len(index_raw),'incremental_index')
        meter.scratch=max(meter.scratch,16384);meter.codec_entries=max(meter.codec_entries,160)
        meter.charge(1536,'checkpoint_seal')
        cp=Checkpoint(VERSION,self.store.scope,self.store.source,self.admission.profile_hash,node,step.ordinal,
            fingerprint(tuple(sorted(index.items()))),fingerprint(self.store.quote_ids+tuple(q.identity for q in step.quotes)),self.store.work+meter.work,self.store.verification_work,
            self.store.attempts,self.store.generation+1,(step.core.watermark,step.core.prefix))
        if len(codec_base.canonical(events.plain(cp)))>8192:raise CheckpointError('checkpoint control envelope')
        meter.history_records=len(self.store.nodes)+len(self.store.receipts)+1
        meter.archive=self.store.bytes+len(codec_base.canonical(events.plain(cp)));meter.index_rows=len(index);meter._check()
        self.store.receipts[cp.root]=cp;self.store.current=cp;self.store.index=index;self.store.generation+=1
    @classmethod
    def resume(cls,store,checkpoint,*,trusted_anchor,opt_in=False):
        if opt_in is not True:raise ValueError('explicit checkpoint continuation required')
        store.trusted(checkpoint,trusted_anchor)
        result=cls.__new__(cls);result.profile=store.admission.profile;result.store=store;result.admission=store.admission
        result.started=store.started;meter=result._meter()
        try:
            step=store.decode(checkpoint.prefix,meter)
            if (step.core.watermark,step.core.prefix)!=checkpoint.frontier:raise CheckpointError('inconsistent causal checkpoint state')
            if checkpoint.ordinal!=step.ordinal:raise CheckpointError('checkpoint prefix mismatch')
            v.safety(result.started)
        finally:store.work+=meter.work;result.last_cost=meter.report()
        return result
    def _allow(self,model,meter):
        model._work=self.profile.limits[4]-max(0,meter.limit-meter.work)
        model._started=self.started
    def _materialize(self,meter):
        source=self.store.decode(self.store.source,meter)
        model=w.Model(source,profile=self.profile,opt_in=True,market=self.admission.market)
        if model.admission!=self.admission:raise CheckpointError('materialized source/profile identity mismatch')
        meter.engine(model.creation_cost,'materialization_source',model._owner._record_count(model._owner._head))
        chain=self.store.chain(self.checkpoint,meter);current=chain[-1].core
        records=tuple(s.record for s in chain if s.record is not None)
        histories={}
        for step in chain:
            for delta in step.books:
                ex,au=histories.setdefault(delta.owners,([],[]));ex.extend(delta.extensions);au.extend(delta.audits)
        books=tuple(attach_book(model,desc,*histories[desc.owners],current) for desc in current.books)
        if self.admission.market:head=c._Head(records,current.pools,books,current.watermark,current.prefix)
        else:head=w.Head(records,current.pools,books,current.watermark,current.prefix,current.orders,current.policies,current.proposals,current.revisions,current.replacements)
        model._owner._head=head;model._owner._seal=current.owner_seal;model._anchor=(head,current.owner_seal)
        self._allow(model,meter)
        return model,chain
    def apply(self,command,tape,*,expected_checkpoint=None,fault=None):
        self._check()
        if expected_checkpoint is not None and expected_checkpoint!=self.checkpoint.root:raise CheckpointError('duplicate or stale extension anchor')
        meter=self._meter();self.store.attempts+=1;model=None;prior=self.checkpoint
        try:
            model,chain=self._materialize(meter);old=model._owner._head
            oldbookheads=tuple((book,book._head,book._seal,book.extensions,book._fixtures) for _,book in old.lifecycle_books)
            self._allow(model,meter);result=w.apply(model,command,tape)
            meter.engine(result.cost,'forward',model._owner._record_count(model._owner._head))
            if result.status in ('blocked','rejected','unavailable'):return result
            for book,head,seal,extensions,fixtures in oldbookheads:
                if book._head is not head or book._seal!=seal or book.extensions!=extensions or book._fixtures!=fixtures:raise CheckpointError('mutated trusted prefix book')
            record,bookdelta,count=delta_verify(model,old,command,tape,result,meter)
            if not record:return result
            ids=identity_delta(command,result,record)
            index=dict(self.store.index)
            for category,key,proof in ids:
                if (category,key) in index and (category!='observations' or index[category,key]!=proof):raise CheckpointError('duplicated or divergent historical semantic identity')
                index[category,key]=proof
            rowids=tuple(q.identity for q in tape.rows)
            if len(rowids)<len(self.store.quote_ids):
                if rowids!=self.store.quote_ids[:len(rowids)]:raise CheckpointError('divergent quote prefix')
                quotes=()
            else:
                if rowids[:len(self.store.quote_ids)]!=self.store.quote_ids:raise CheckpointError('divergent quote prefix')
                quotes=tape.rows[len(self.store.quote_ids):]
            meta=tuple((field.name,getattr(tape,field.name)) for field in codec_base.fields(tape) if field.name!='rows')
            step=Step(prior.prefix,prior.ordinal+1,command,meta,len(tape.rows),tuple(quotes),record[0],bookdelta,core(model),ids)
            raw,sources=freeze(step,meter)
            if sources:raise CheckpointError('new source in checkpoint extension')
            node=self.store.put('extension',raw,meter)
            # Read-back of the complete new typed leaf before issuing a semantic certificate.
            checked=self.store.decode(node,meter)
            if checked!=step:raise CheckpointError('semantic checkpoint read-back mismatch')
            if fault=='publish':raise RuntimeError('injected checkpoint publication failure')
            v.safety(self.started)
            self._issue(node,step,index,meter)
            self.store.quote_ids=self.store.quote_ids+tuple(q.identity for q in quotes)
            self.last_verified_delta=count
            return result
        finally:
            self.store.work+=meter.work;self.last_cost=meter.report()
            if model is not None:self._last_model=weakref.ref(model)
    def _core(self):
        self.store.trusted(self.checkpoint,self.anchor);meter=self._meter(True)
        try:return self.store.decode(self.checkpoint.prefix,meter).core
        finally:self.store.verification_work+=meter.work
    @property
    def states(self):return tuple(s for book in self._core().books for s in book.states if s.intent in book.owners)
    @property
    def pools(self):return self._core().pools
    @property
    def orders(self):return self._core().orders
    @property
    def proposals(self):return self._core().proposals
    @property
    def revisions(self):return self._core().revisions
    def audit(self):
        self.store.trusted(self.checkpoint,self.anchor);meter=self._meter(True);started=perf_counter()
        try:
            source=self.store.decode(self.store.source,meter);chain=self.store.chain(self.checkpoint,meter)
            model=w.Model(source,profile=self.profile,opt_in=True,market=self.admission.market)
            if model.admission!=self.admission:raise CheckpointError('independent replay admission mismatch')
            meter.engine(model.creation_cost,'full_replay',model._owner._record_count(model._owner._head))
            quotes=()
            for step in chain[1:]:
                quotes+=step.quotes;tape=c.Tape(**dict(step.tape_meta),rows=quotes[:step.tape_length])
                model._started=started;model._work=self.profile.limits[4]-max(0,meter.limit-meter.work)
                result=w.apply(model,step.command,tape)
                meter.engine(result.cost,'full_replay',model._owner._record_count(model._owner._head))
                if replace(result,cost=())!=step.record.result:raise CheckpointError('independent full replay mismatch')
            if core(model)!=chain[-1].core:raise CheckpointError('independent checkpoint state mismatch')
            v.safety(started)
            return dict(verified=True,work=meter.work,cost=meter.report(),states=model.states,pools=model.pools)
        finally:self.store.verification_work+=meter.work
    def admit(self,command,tape):return self.apply(command,tape)
    def evaluate(self,command,tape):return self.apply(command,tape)
    def control(self,command,tape):return self.apply(command,tape)
    def operate(self,command,tape):return self.apply(command,tape)
