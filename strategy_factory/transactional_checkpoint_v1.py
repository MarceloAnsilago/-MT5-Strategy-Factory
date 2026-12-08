"""Opt-in F.3 durable publication around the unmodified F.2.1 authority.

SQLite is the publication authority. Immutable evidence files are prepared first;
only references in the committed state are admissible. No pickle or dynamic imports.
"""
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter,time
from hashlib import sha256
import json,os,sqlite3,uuid,msvcrt
from . import regularized_checkpoint_v1 as a

VERSION='sf-transactional-checkpoint-1'
APP_ID=0x53464633
LIMIT=a.EXPERIMENTAL
RESERVE=LIMIT.individual_work
# Publication codec, SQL traffic, metadata, journals and restored state coexist.
TAIL=250000
SCHEMA={
 'meta':'CREATE TABLE meta(version TEXT NOT NULL, experiment TEXT NOT NULL, profile TEXT NOT NULL)',
 'authority':'CREATE TABLE authority(id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, state BLOB NOT NULL, digest TEXT NOT NULL, op_extra INTEGER NOT NULL, audit_extra INTEGER NOT NULL, operational_total INTEGER NOT NULL, audit_total INTEGER NOT NULL)',
 'pending':'CREATE TABLE pending(id INTEGER PRIMARY KEY CHECK(id=1), token TEXT NOT NULL, lane TEXT NOT NULL, reserved INTEGER NOT NULL)',
 'requests':'CREATE TABLE requests(identity TEXT PRIMARY KEY, binding TEXT NOT NULL, previous TEXT NOT NULL, head TEXT NOT NULL, result BLOB NOT NULL, digest TEXT NOT NULL, revision INTEGER NOT NULL)',
}
FIELDS=('admission','resources','resources_hash','scope','locators','datasets','steps','quote_ids','certificate_refs','issued_roots',
 'work','verification_work','attempts','generation','certificates','orphans','current','certificate','index_rows','index_bytes',
 'audit_cursor','audit_work','audit_target','audit_receipts','audit_credit','record_head','history_floor','source')

class Error(ValueError):pass

@dataclass(frozen=True)
class Anchor:
    version:str
    experiment:str
    revision:int
    head:str
    proof_root:str
    checkpoint:str
    index_root:str
    operational_work:int
    audit_work:int
    combined_work:int
    profile:str
    state_digest:str

class Codec(a.q.Codec):
    def __init__(self,cost):
        super().__init__(cost)
        for cls in (type(LIMIT),a.RecordHead,a.old.Cursor):
            self.types[cls.__module__+'.'+cls.__qualname__]=cls

def encode(value,meter):
    cost=a.z.codec_cost(meter);codec=Codec(cost)
    try:
        raw=a.z.old._dump(codec.freeze(value),cost)
        if codec.sources:raise Error('transaction metadata cannot introduce mathematical sources')
        return raw
    finally:meter.codec(cost)

def decode(raw,meter):
    cost=a.z.codec_cost(meter);codec=Codec(cost)
    try:return codec.thaw(a.z.old._parse(raw,cost))
    finally:meter.codec(cost)

def digest(raw):return sha256(raw).hexdigest()

def trip(fault,point):
    if fault==point:os._exit(93)

class Archive(a.Archive):
    def physical_bytes(self):
        return physical(self.path.parent)
    def prepare_blob(self,sequence,kind,raw,meter,*,previous=None,extra=None,fault=None):
        a.writable(self)
        if len(raw)>a.z.INDIVIDUAL:raise Error('individual JSON 1 MiB')
        self.attempt+=1
        stage=self.path/('pending-'+str(sequence)+'-'+str(self.attempt));stage.mkdir()
        def write(name,value):
            meter.archive=self.physical_bytes()+len(value);meter._check();meter.io(len(value),'write')
            with (stage/name).open('xb') as stream:
                middle=len(value)//2
                stream.write(value[:middle]);stream.flush();os.fsync(stream.fileno())
                trip(getattr(self,'crash',None),'during_write')
                stream.write(value[middle:]);stream.flush();os.fsync(stream.fileno())
            meter.archive=self.physical_bytes();meter._check()
        chunks=[]
        for j,offset in enumerate(range(0,len(raw),a.z.SEGMENT)):
            part=raw[offset:offset+a.z.SEGMENT];name='payload-'+str(j).zfill(4)+'.seg';hashed=digest(part)
            write(name,part)
            chunks.append(dict(name=name,bytes=len(part),sha256=hashed,id=a.z.digest((a.z.VERSION,self.scope,sequence,name,hashed))))
        body=dict(version=a.old.VERSION,scope=self.scope,sequence=sequence,kind=kind,previous=previous,
                  payload=dict(bytes=len(raw),sha256=digest(raw),chunks=chunks),extra=extra,transaction=self.transaction)
        manifest=a.z.canonical(body);write('manifest.json',manifest)
        ref=a.z.Reference(self.scope,sequence,digest(manifest));target=self.folder(ref)
        if target.exists():raise Error('immutable evidence path exists; no orphan adoption')
        stage.rename(target)
        if self.blob(ref,self.manifest(ref,meter)['payload'],meter)!=raw:raise Error('sealed evidence read-back')
        trip(getattr(self,'crash',None),'after_seal')
        return ref

def request_root(db,meter=None):
    for raw,hashed in db.execute('SELECT result,digest FROM requests'):
        if len(raw)>a.z.INDIVIDUAL or digest(raw)!=hashed:raise Error('request result integrity')
        if meter is not None:meter.io(len(raw),'request_ledger_read')
    rows=tuple(db.execute('SELECT identity,binding,previous,head,digest,revision FROM requests ORDER BY identity'))
    if len(rows)>LIMIT.logical_records:raise Error('request ledger records limit')
    if meter is not None:meter.io(len(a.z.canonical(a.events.plain(rows))),'request_root')
    return a.q.fingerprint(rows)

def physical(root):
    total=0;count=0
    for path in root.rglob('*'):
        count+=1
        if count>4096:raise Error('physical archive references limit')
        if path.is_symlink():raise Error('symlink in transactional namespace')
        if path.is_file():total+=path.stat().st_size
        if total>LIMIT.combined_bytes:raise Error('physical archive bytes limit')
    return total

class Inner(a.Session):
    def _meter(self,verification=False):
        if not isinstance(self.store.archive,Archive):
            self.store.archive.__class__=Archive
            self.store.archive.transaction=uuid.uuid4().hex
        meter=super()._meter(verification)
        owner=getattr(self,'_transaction',None)
        if owner is not None:
            op,au=owner._totals()
            if getattr(owner,'_call_start',None) is not None:
                meter.limit=min(meter.limit,RESERVE-(op+au-owner._call_start))
            meter.limit=min(meter.limit,(LIMIT.audit_work-au if verification else LIMIT.operational_work-op),LIMIT.combined_work-op-au)
            meter.hot+=131072
            meter.metadata_records+=owner._request_count+8
            meter.history_records+=owner._request_count
            meter.archive_references+=owner._request_count*3+8
            meter._check()
        return meter
    def auditability(self,ordinal=None):
        result=super().auditability(ordinal)
        owner=getattr(self,'_transaction',None)
        if owner is not None:
            result['available']-=owner.audit_extra
            result['funded']=result['available']>=result['required']
        return result

class Connection(sqlite3.Connection):
    lease=None
    def close(self):
        try:super().close()
        finally:
            if self.lease is not None:self.lease.close();self.lease=None

class Session:
    """One experiment/directory, fail-fast single writer, explicit request identity."""
    def __init__(self,*args,**kw):raise Error('use create or open with explicit opt-in')
    @classmethod
    def _handle(cls,directory,experiment,profile,resources,opt_in,read_only=False):
        if hasattr(directory,'store'):raise Error('isolated directory required')
        if opt_in is not True or profile!=a.v.profiles.BALANCED or resources!=LIMIT:raise Error('explicit BALANCED/EXPERIMENTAL opt-in required')
        if type(experiment) is not str or not experiment or len(experiment)>128:raise Error('bounded experiment identity required')
        obj=object.__new__(cls);obj.root=Path(directory).resolve();obj.experiment=experiment
        obj.profile=profile;obj.read_only=read_only;obj.closed=False;obj._inner=None;obj.revision=None;obj._fault=None
        return obj
    def _guard(self):
        if self.closed:raise Error('session closed or uncertain; reopen required')
        if self.read_only:raise Error('read_only: mutation forbidden before effects')
    def _connect(self):
        mode='ro' if self.read_only else 'rw'
        try:
            lease=None
            if not self.read_only:
                lease=(self.root/'.writer.lock').open('r+b');msvcrt.locking(lease.fileno(),msvcrt.LK_NBLCK,1)
            db=sqlite3.connect((self.root/'authority.sqlite').as_uri()+'?mode='+mode,uri=True,timeout=0,isolation_level=None,factory=Connection)
            db.lease=lease
            physical(self.root)
            db.execute('PRAGMA cache_size=-64');db.execute('PRAGMA synchronous=FULL')
            db.execute('PRAGMA foreign_keys=ON')
            if db.execute('PRAGMA application_id').fetchone()[0]!=APP_ID or db.execute('PRAGMA user_version').fetchone()[0]!=1:raise Error('incompatible transaction format')
            actual=dict(db.execute("SELECT name,sql FROM sqlite_master WHERE type='table'"))
            if actual!=SCHEMA or db.execute("SELECT count(*) FROM sqlite_master WHERE type IN ('trigger','view')").fetchone()[0]:raise Error('incompatible schema')
            if db.execute('PRAGMA journal_mode').fetchone()[0]!='delete' or db.execute('PRAGMA quick_check').fetchone()!=('ok',):raise Error('SQLite integrity/journal mismatch')
            if db.execute('SELECT * FROM meta').fetchall()!=[(VERSION,self.experiment,a.q.fingerprint(self.profile))]:raise Error('experiment/profile/namespace mismatch')
            return db
        except Exception:
            if 'db' in locals():db.close()
            elif 'lease' in locals() and lease is not None:lease.close()
            raise
    @classmethod
    def create(cls,source,directory,*,experiment,profile,resources,opt_in=False,market=False):
        obj=cls._handle(directory,experiment,profile,resources,opt_in)
        obj.root.mkdir(parents=True,exist_ok=False)
        (obj.root/'.writer.lock').write_bytes(b'0')
        lease=(obj.root/'.writer.lock').open('r+b');msvcrt.locking(lease.fileno(),msvcrt.LK_NBLCK,1)
        db=sqlite3.connect(obj.root/'authority.sqlite',timeout=0,isolation_level=None,factory=Connection);db.lease=lease
        try:
            db.execute('PRAGMA journal_mode=DELETE');db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA cache_size=-64')
            db.execute('BEGIN IMMEDIATE')
            for sql in SCHEMA.values():db.execute(sql)
            db.execute('PRAGMA application_id='+str(APP_ID));db.execute('PRAGMA user_version=1')
            db.execute('INSERT INTO meta VALUES(?,?,?)',(VERSION,experiment,a.q.fingerprint(profile)))
            db.execute('INSERT INTO pending VALUES(1,?,?,?)',(uuid.uuid4().hex,'operational',RESERVE));db.execute('COMMIT')
            obj._inner=Inner(source,obj.root/'evidence',profile=profile,resources=resources,opt_in=True,market=market)
            obj._attach();obj.epoch=time()-(perf_counter()-obj._inner.started);obj.audit_epoch=None
            obj.op_extra=obj.audit_extra=0;obj.revision=0;obj._request_count=0;obj._request_root=a.q.fingerprint(())
            obj._inner._transaction=obj
            db.execute('BEGIN IMMEDIATE');obj._save(db,None);db.execute('DELETE FROM pending');db.execute('COMMIT')
            return obj
        finally:db.close()
    def _attach(self):
        arc=self._inner.store.archive;arc.__class__=Archive
        # Names of pending directories must never collide after an aborted attempt.
        arc.attempt=uuid.uuid4().int
        arc.crash=self._fault;arc.transaction=uuid.uuid4().hex
    def _bootstrap_meter(self):
        return a.Meter(self.profile,RESERVE,physical(self.root),131072,0,lane='operational',combined_remaining=LIMIT.combined_work)
    def _snapshot(self):
        return dict(version=VERSION,experiment=self.experiment,epoch=self.epoch,audit_epoch=self.audit_epoch,
                    request_root=self._request_root,store={key:getattr(self._inner.store,key) for key in FIELDS})
    def _load(self,db):
        row=db.execute('SELECT revision,state,digest,op_extra,audit_extra,operational_total,audit_total FROM authority WHERE id=1').fetchone()
        if row is None:raise Error('no committed genesis; creation interrupted; no orphan adoption')
        rev,raw,hashed,op,au,op_total,au_total=row
        if any(type(n) is not int or n<0 for n in (rev,op,au,op_total,au_total)) or rev<1:raise Error('nonnegative durable ledgers/revision required')
        if digest(raw)!=hashed:raise Error('transaction state digest mismatch')
        meter=self._bootstrap_meter();meter.io(physical(self.root),'transaction_integrity_scan');meter.io(len(raw),'transaction_read');value=decode(raw,meter)
        if set(value)!={'version','experiment','epoch','audit_epoch','request_root','store'} or value['version']!=VERSION or value['experiment']!=self.experiment or set(value['store'])!=set(FIELDS):raise Error('transaction state schema')
        s=object.__new__(Inner);store=object.__new__(a.Store)
        store.__dict__.update(value['store']);store._record_pin=store.record_head
        store._index=store._meter_active=store.fault=None
        store.archive=Archive.open(self.root/'evidence',store.scope,opt_in=True)
        store.archive.read_only=self.read_only
        self.epoch=value['epoch'];self.audit_epoch=value['audit_epoch']
        self._request_root=request_root(db,meter)
        if value['request_root']!=self._request_root:raise Error('request ledger root mismatch')
        s.store=store;s.admission=store.admission;s.profile=self.profile
        s.started=store.started=perf_counter()-max(0,time()-self.epoch)
        store.audit_started=None if self.audit_epoch is None else perf_counter()-max(0,time()-self.audit_epoch)
        if store.admission.profile!=self.profile or store.resources!=LIMIT:raise Error('profile/resources mismatch')
        self._inner=s;self.revision=rev;self.op_extra=op;self.audit_extra=au
        if self._totals()!=(op_total,au_total):raise Error('transaction ledger totals mismatch')
        self._request_count=db.execute('SELECT count(*) FROM requests').fetchone()[0]
        s._transaction=self
        store.orphans=max(store.orphans,len(self.orphans()['orphans']))
        store.history_floor=store.history_count()
        self._attach();self._last_load_work=meter.work
        return hashed
    def _totals(self):
        return (self._inner.store.work+self.op_extra,self._inner.store.verification_work+self.audit_extra)
    def _reserve(self,db,lane):
        self._guard()
        op,au=db.execute('SELECT operational_total,audit_total FROM authority WHERE id=1').fetchone()
        if op+au+RESERVE>LIMIT.combined_work or (op if lane=='operational' else au)+RESERVE>(LIMIT.operational_work if lane=='operational' else LIMIT.audit_work):raise Error('insufficient durable reservation; no budget reset')
        db.execute('INSERT INTO pending VALUES(1,?,?,?)',(uuid.uuid4().hex,lane,RESERVE))
    def _recover(self,db):
        self._guard()
        row=db.execute('SELECT lane,reserved FROM pending').fetchone()
        if row:
            if row[0] not in ('operational','audit') or row[1]!=RESERVE:raise Error('invalid interrupted reservation')
            column='op_extra' if row[0]=='operational' else 'audit_extra'
            total='operational_total' if row[0]=='operational' else 'audit_total'
            db.execute('UPDATE authority SET '+column+'='+column+'+?, '+total+'='+total+'+?',(row[1],row[1]))
            db.execute('DELETE FROM pending')
    def _save(self,db,request):
        self._guard()
        meter=self._inner._meter(request is not None and request[0]=='audit')
        # Includes current SQLite pages, rollback journal, all orphans and conservative
        # cache/SQL codec coexistence. SQL traffic work uses the same I/O coefficient.
        try:
            meter.archive=physical(self.root)
            self._request_root=request_root(db,meter)
            raw=encode(self._snapshot(),meter)
            meter.hot+=2*len(raw)
            meter.io(len(raw)*3+65536,'transaction_publication');meter._check()
            extra=meter.work
        finally:self._inner.store.release()
        lane='operational' if request is None else request[0]
        if lane=='operational':self.op_extra+=extra
        else:self.audit_extra+=extra
        op,au=self._totals()
        if op>LIMIT.operational_work or au>LIMIT.audit_work or op+au>LIMIT.combined_work:raise Error('durable cumulative budget')
        # op_extra/audit_extra are authoritative separate SQL columns, not recursively
        # embedded in the state being encoded.
        revision=self.revision+1;hashed=digest(raw)
        db.execute('INSERT OR REPLACE INTO authority VALUES(1,?,?,?,?,?,?,?)',(revision,raw,hashed,self.op_extra,self.audit_extra,op,au))
        self.revision=revision;self.last_persistence_cost=meter.report()
        self.last_persistence_cost.update(sqlite_synchronous='FULL',sqlite_journal='DELETE',sqlite_cache_bytes=65536,physical_bytes=physical(self.root))
        if physical(self.root)+2*len(raw)+131072>LIMIT.combined_bytes:raise Error('combined transaction physical/scratch budget')
        return hashed
    @classmethod
    def open(cls,directory,*,experiment,profile,resources,opt_in=False,trusted_anchor=None,fault=None,read_only=False):
        obj=cls._handle(directory,experiment,profile,resources,opt_in,read_only)
        obj._fault=fault;db=obj._connect()
        try:
            if read_only:
                db.execute('BEGIN');obj._load(db)
                if db.execute('SELECT count(*) FROM pending').fetchone()[0]:raise Error('read_only: recovery requires writer')
                obj._check_anchor(db,trusted_anchor);db.execute('ROLLBACK');return obj
            db.execute('BEGIN IMMEDIATE');obj._recover(db);obj._reserve(db,'operational');db.execute('COMMIT')
            trip(fault,'during_recovery')
            db.execute('BEGIN IMMEDIATE');obj._load(db);obj._check_anchor(db,trusted_anchor)
            obj._call_start=obj.cumulative_work
            obj.op_extra+=obj._last_load_work
            obj._verify()
            obj._save(db,None);db.execute('DELETE FROM pending');db.execute('COMMIT')
            return obj
        except BaseException:
            if db.in_transaction:db.execute('ROLLBACK')
            obj.closed=True;raise
        finally:db.close()
    def _verify(self):
        s=self._inner
        meter=s._meter()
        try:
            model,step,quotes,index=s._assemble(meter)
            if a.q.core(model)!=step.core or index.root(meter)!=s.checkpoint.index_root:raise Error('restored semantic/index mismatch')
            if s.store.audit_cursor is not None:s._trusted_cursor(s.store.audit_cursor)
            a.v.safety(s.started)
        finally:s.store.work+=meter.work;s.store.release()
    def _anchor(self,db):
        rev,raw,hashed,op,au,op_total,au_total=db.execute('SELECT * FROM authority WHERE id=1').fetchone()[1:]
        cp=self._inner.checkpoint;s=self._inner.store
        return Anchor(VERSION,self.experiment,rev,cp.prefix,s.certificate.root,cp.root,cp.index_root,
                      s.work+op,s.verification_work+au,s.work+op+s.verification_work+au,a.q.fingerprint(self.profile),hashed)
    def _check_anchor(self,db,anchor):
        if anchor is None:return
        actual=self._anchor(db)
        if type(anchor) is not Anchor or anchor!=actual:raise Error('independent anchor mismatch: rollback/divergence')
    @property
    def anchor(self):
        if self.closed:raise Error('closed/uncertain session; reopen before reading authority')
        db=self._connect()
        try:
            if db.execute('SELECT revision FROM authority').fetchone()[0]!=self.revision:raise Error('stale session')
            return self._anchor(db)
        finally:db.close()
    @property
    def checkpoint(self):return self._inner.checkpoint
    @property
    def cumulative_work(self):return sum(self._totals())
    def _run(self,kind,identity,value,expected_head,fault):
        self._guard()
        if type(identity) is not str or not identity or len(identity)>128:raise Error('bounded request identity required')
        self._fault=fault;trip(fault,'before_prepare');db=self._connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT count(*) FROM pending').fetchone()[0]:raise Error('interrupted/in-flight writer; reopen for recovery')
            old_revision=self.revision
            start_work=sum(db.execute('SELECT operational_total,audit_total FROM authority').fetchone())
            self._reserve(db,'operational' if kind=='apply' else 'audit');db.execute('COMMIT')
            db.execute('BEGIN IMMEDIATE');self._load(db);self._call_start=start_work
            if old_revision!=self.revision:raise Error('stale session/head conflict')
            lane='operational' if kind=='apply' else 'audit'
            if lane=='operational':self.op_extra+=self._last_load_work
            else:self.audit_extra+=self._last_load_work
            # Charge metadata binding before using any engine. Sources remain archive-bound.
            meter=self._inner._meter(lane=='audit')
            try:
                raw=encode((VERSION,self.experiment,kind,value,expected_head),meter)
                binding=digest(raw);meter.io(len(raw),'request_binding')
            finally:
                if lane=='operational':self.op_extra+=meter.work
                else:self.audit_extra+=meter.work
                self._inner.store.release()
            found=db.execute('SELECT binding,result,digest FROM requests WHERE identity=?',(identity,)).fetchone()
            if found:
                if found[0]!=binding:raise Error('request identity reused with divergent content/state')
                if digest(found[1])!=found[2]:raise Error('request result integrity')
                meter=self._inner._meter(lane=='audit')
                try:result=decode(found[1],meter)
                finally:
                    if lane=='operational':self.op_extra+=meter.work
                    else:self.audit_extra+=meter.work
                    self._inner.store.release()
            else:
                if expected_head!=self.checkpoint.root:raise Error('obsolete request/head conflict')
                # Reserve publication tail and include durable overhead in remaining lane.
                s=self._inner;original=s._meter
                def bounded(verification=False):
                    m=original(verification)
                    # global extras are cumulative; compute remaining separately.
                    used=sum(self._totals());lane_used=self._totals()[1 if verification else 0]
                    m.limit=min(m.limit,RESERVE-TAIL,LIMIT.combined_work-used,(LIMIT.audit_work if verification else LIMIT.operational_work)-lane_used)
                    m._check();return m
                s._meter=bounded
                try:
                    if kind=='apply':result=s.apply(*value,expected_checkpoint=expected_head)
                    elif kind=='begin_audit':result=s.begin_audit();self.audit_epoch=time()-(perf_counter()-s.store.audit_started)
                    elif kind=='advance_audit':result=s.advance_audit(value)
                    elif kind=='audit_view':result=s.audit_view(value)
                    elif kind=='view':result=(s.states,s.pools)
                    else:raise Error('unknown transaction kind')
                finally:del s._meter
                meter=s._meter(lane=='audit')
                try:result_raw=encode(result,meter)
                finally:
                    if lane=='operational':self.op_extra+=meter.work
                    else:self.audit_extra+=meter.work
                    s.store.release()
                db.execute('INSERT INTO requests VALUES(?,?,?,?,?,?,?)',(identity,binding,expected_head,self.checkpoint.root,result_raw,digest(result_raw),self.revision+1))
            trip(fault,'before_commit')
            self._save(db,(lane,))
            if self.cumulative_work-start_work>RESERVE:raise Error('whole transactional call exceeds 4M')
            trip(fault,'after_prepare')
            db.execute('DELETE FROM pending');db.execute('COMMIT');trip(fault,'after_commit');trip(fault,'before_response')
            self.last_transaction_work=self.cumulative_work-start_work
            self._call_start=None
            return result
        except BaseException:
            if db.in_transaction:db.execute('ROLLBACK')
            self.closed=True
            # Reservation remains durable for conservative recovery of all rejected,
            # interrupted or uncertain calls; no continued use of private candidate.
            raise
        finally:db.close()
    def apply(self,command,tape,*,request_id,expected_checkpoint,fault=None):
        return self._run('apply',request_id,(command,tape),expected_checkpoint,fault)
    def begin_audit(self,*,request_id):return self._run('begin_audit',request_id,None,self.checkpoint.root,None)
    def advance_audit(self,cursor,*,request_id):return self._run('advance_audit',request_id,cursor,self.checkpoint.root,None)
    def audit_view(self,cursor,*,request_id):return self._run('audit_view',request_id,cursor,self.checkpoint.root,None)
    def view(self,*,request_id):return self._run('view',request_id,None,self.checkpoint.root,None)
    def orphans(self):
        s=self._inner.store
        valid={s.archive.folder(ref).name for _,ref,_ in s.locators.values()}
        valid.update(s.archive.folder(ref).name for ref in s.certificate_refs)
        valid.update(s.archive.folder(ref).name for _,_,ref in s.audit_receipts)
        rows=[]
        for path in sorted((self.root/'evidence').iterdir()):
            if path.name not in valid:
                rows.append(dict(path=path.name,bytes=sum(p.stat().st_size for p in path.rglob('*') if p.is_file()),adopted=False))
        return dict(orphans=rows,physical_bytes=physical(self.root),policy='retain; never adopt or delete automatically')
    def close(self):self.closed=True
