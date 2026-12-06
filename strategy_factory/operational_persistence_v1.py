"""sf-operational-persistence-1: SQLite atomic heads and source-backed C replay.

The database contains complete admitted mathematical inputs and typed evaluations,
not just evidence hashes. No pickle, payload-directed imports, CAS changes or
financial execution. A live session is obtained only by semantic reconstruction.
"""
from contextlib import contextmanager
from copy import copy
from dataclasses import dataclass,fields,is_dataclass,replace
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import json,math,sqlite3
from . import operational_transitions_v1 as transitions
from .evidence_segments_v1 import trusted_types
from .research.causal_dataset import CausalDataset,timestamp
from .research.calendar_series import CalendarDataset
from .research.volume_dataset import VolumeDataset
from .research.trading_calendar import TradingCalendar

memory=transitions.memory;events=memory.events
VERSION='sf-operational-persistence-1'
APPLICATION_ID=0x53464F37
MAX_DB_BYTES=4*1048576
MAX_NAMESPACES=16
MAX_COMMITS=128
MAX_SOURCES=256
CONTRACTS=(VERSION,events.VERSION,memory.VERSION,memory.MATH_VERSION,transitions.VERSION,'sf-library-8','sf-types-9')
TABLES={'op_meta','op_namespaces','op_commits','op_sources'}
SCHEMA={
    'op_meta':'CREATE TABLE op_meta(version TEXT NOT NULL)',
    'op_namespaces':'CREATE TABLE op_namespaces(ns TEXT PRIMARY KEY,config BLOB NOT NULL,config_sha TEXT NOT NULL,initial TEXT NOT NULL,head TEXT NOT NULL,seq INTEGER NOT NULL,snapshot BLOB NOT NULL,snapshot_sha TEXT NOT NULL,integrity TEXT NOT NULL)',
    'op_sources':'CREATE TABLE op_sources(ns TEXT NOT NULL,id TEXT NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(ns,id),FOREIGN KEY(ns) REFERENCES op_namespaces(ns))',
    'op_commits':'CREATE TABLE op_commits(ns TEXT NOT NULL,seq INTEGER NOT NULL,request_id TEXT NOT NULL,identity TEXT NOT NULL,previous TEXT NOT NULL,head TEXT NOT NULL,decision BLOB NOT NULL,decision_sha TEXT NOT NULL,snapshot_sha TEXT NOT NULL,transition_id TEXT NOT NULL,integrity TEXT NOT NULL,PRIMARY KEY(ns,seq),UNIQUE(ns,request_id),FOREIGN KEY(ns) REFERENCES op_namespaces(ns))',
}


class PersistenceError(ValueError):
    def __init__(self,status,reason):self.status=status;super().__init__(reason)


class Cost:
    """One cumulative work budget; retained archive plus working canonical peaks."""
    def __init__(self,limits,engine=None):
        self.records,self.limit,self.max_entries,self.max_bytes=limits
        self.work=0;self.entries=2048;self.engine_entries=0;self.peak_entries=2048
        self.stored=0;self.transient=0;self.buffer=0;self.proofs=0;self.peak_bytes=0
        self.processed_bytes=0;self.references=0;self.phases={};self.phase='opening'
        if engine:self.engine(engine)

    def _check(self):
        self.peak_entries=max(self.peak_entries,self.entries+self.engine_entries)
        self.peak_bytes=max(self.peak_bytes,self.stored+self.transient+self.buffer+self.proofs)
        if self.work>self.limit:raise PersistenceError('blocked','combined persistence work limit')
        if self.peak_entries>self.max_entries:raise PersistenceError('blocked','combined persistence memory limit')
        if self.peak_bytes>self.max_bytes:raise PersistenceError('blocked','combined persistence canonical/storage limit')
        if self.references>4096:raise PersistenceError('blocked','combined persistence reference limit')

    def charge(self,work=0,entries=0,bytes_=0):
        self.work+=work;self.entries+=entries;self.transient+=bytes_
        self.phases[self.phase]=self.phases.get(self.phase,0)+work;self._check()

    def hold(self,n):self.buffer=max(self.buffer,n);self._check()
    def storage(self,n):self.stored=n;self._check()
    def engine(self,engine):
        self.engine_entries=64*(len(engine.records)+len(engine.events)+len(engine.signals)+len(engine.receipts)+2)
        self._check()

    def absorb(self,cost):
        self.proofs=max(self.proofs,cost.get('evidence_bytes',0))
        self.references=max(self.references,cost.get('evidence_references',0))
        self.peak_entries=max(self.peak_entries,self.entries+self.engine_entries+cost.get('entries',0))
        self.charge(cost.get('work',0))

    def remaining(self):
        self._check()
        result=(self.records,self.limit-self.work,self.max_entries-self.entries-self.engine_entries,
                self.max_bytes-self.stored-self.transient-self.buffer)
        if min(result)<1:raise PersistenceError('blocked','no combined resources remaining')
        return result

    def report(self):
        return dict(work=self.work,modeled_peak_entries=self.peak_entries,canonical_peak_bytes=self.peak_bytes,
                    processed_bytes=self.processed_bytes,storage_bytes=self.stored,reference_peak=self.references,
                    phase_work=dict(self.phases))


def _hash(raw):return sha256(raw).hexdigest()


def _dump(value,cost):
    try:raw=events.encoded(value)
    except (ValueError,TypeError,events.EvaluationLimitError) as exc:raise PersistenceError('blocked' if isinstance(exc,events.EvaluationLimitError) else 'rejected',str(exc)) from exc
    cost.processed_bytes+=len(raw);cost.hold(len(raw));cost.charge(1+len(raw)//64)
    return raw


def _parse(raw,cost):
    if type(raw) is not bytes or len(raw)>cost.max_bytes:raise PersistenceError('blocked','bounded database payload required')
    if raw.startswith(b'\xef\xbb\xbf'):raise PersistenceError('rejected','noncanonical UTF-8 payload')
    # Bound object/depth expansion before json.loads, ignoring quoted punctuation.
    quoted=escaped=False;depth=items=0
    for c in raw:
        if quoted:
            if escaped:escaped=False
            elif c==92:escaped=True
            elif c==34:quoted=False
        elif c==34:quoted=True;items+=1
        elif c in (91,123):depth+=1;items+=1
        elif c in (93,125):depth-=1
        elif c in (44,58):items+=1
        if depth>64 or items*2+cost.entries+cost.engine_entries>cost.max_entries:
            raise PersistenceError('blocked','JSON structure expansion bound')
    cost.processed_bytes+=len(raw);cost.hold(len(raw));cost.charge(1+len(raw)//64,items*2)
    def pairs(values):
        result={}
        for key,value in values:
            if key in result:raise PersistenceError('rejected','duplicate JSON key')
            result[key]=value
        return result
    try:return json.loads(raw.decode('utf8'),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
    except (ValueError,UnicodeError,RecursionError) as exc:raise PersistenceError('rejected','invalid stored JSON') from exc


def _types():
    result=dict(trusted_types())
    classes=(events.Consumer,events.Request,memory.Capture,memory.Observation,memory.Literal,memory.Op,
        transitions.Definition,transitions.Rule,transitions.Slot,transitions.Parameter,transitions.Current,
        transitions.Truth,transitions.BooleanInput,transitions.Predicate,transitions.Logic,transitions.After,
        transitions.Input,transitions.Decision)
    for cls in classes:result[cls.__module__+'.'+cls.__qualname__]=cls
    return result


class Codec:
    def __init__(self,cost,resolver=None):
        self.cost=cost;self.resolver=resolver;self.sources={};self.datasets={};self.types=_types()

    def touch(self,depth):
        if depth>48:raise PersistenceError('blocked','typed payload depth limit')
        self.cost.charge(1,4)

    def freeze(self,value,depth=0):
        self.touch(depth)
        if type(value) in (CalendarDataset,VolumeDataset):
            payload=self.pack_source(value);raw=_dump(payload,self.cost);identity=_hash(raw)
            if identity not in self.sources:
                if len(self.sources)>=MAX_SOURCES:raise PersistenceError('blocked','source count limit')
                self.sources[identity]=raw
            return ['source',identity]
        if type(value) is events.Evaluation:
            value=replace(value,snapshot=replace(value.snapshot,selection_metrics={}))
        if is_dataclass(value):
            label=type(value).__module__+'.'+type(value).__qualname__
            if self.types.get(label) is not type(value):raise PersistenceError('rejected','unsupported persistent record class')
            return ['record',label,[[f.name,self.freeze(getattr(value,f.name),depth+1)] for f in fields(value)]]
        if type(value) is dict:
            if any(type(k) is not str for k in value):raise PersistenceError('rejected','string dictionary keys required')
            return ['dict',[[k,self.freeze(v,depth+1)] for k,v in sorted(value.items())]]
        if type(value) in (list,tuple):return ['tuple' if type(value) is tuple else 'list',[self.freeze(v,depth+1) for v in value]]
        if type(value) is Decimal:return ['decimal',str(value)]
        if type(value) is datetime:return ['instant',value.isoformat()]
        if value is None or type(value) in (str,int,float,bool):
            if type(value) is str and len(value.encode('utf8'))>8192:raise PersistenceError('blocked','typed string limit')
            if type(value) is int and value.bit_length()>256:raise PersistenceError('blocked','typed integer limit')
            if type(value) is float and not math.isfinite(value):raise PersistenceError('rejected','nonfinite persistent value')
            return ['atom',value]
        raise PersistenceError('rejected','unsupported persistent payload')

    def thaw(self,node,depth=0):
        self.touch(depth)
        if type(node) is not list or len(node) not in (2,3):raise PersistenceError('rejected','typed payload schema')
        tag=node[0]
        if tag=='source' and len(node)==2:
            identity=node[1]
            if identity not in self.datasets:
                if self.resolver is None:raise PersistenceError('unavailable','source resolver absent')
                raw=self.resolver(identity)
                if _hash(raw)!=identity:raise PersistenceError('rejected','source integrity mismatch')
                self.datasets[identity]=self.unpack_source(_parse(raw,self.cost))
            return self.datasets[identity]
        if tag=='atom' and len(node)==2:
            value=node[1]
            if value is not None and type(value) not in (str,int,float,bool):raise PersistenceError('rejected','invalid primitive')
            if type(value) is str and len(value.encode('utf8'))>8192:raise PersistenceError('blocked','typed string limit')
            if type(value) is int and value.bit_length()>256:raise PersistenceError('blocked','typed integer limit')
            if type(value) is float and not math.isfinite(value):raise PersistenceError('rejected','nonfinite stored value')
            return value
        if tag=='decimal' and len(node)==2:return memory.numbers.number(node[1])
        if tag=='instant' and len(node)==2:return timestamp(node[1])
        if tag in ('tuple','list') and len(node)==2:
            values=[self.thaw(v,depth+1) for v in node[1]]
            return tuple(values) if tag=='tuple' else values
        if tag=='dict' and len(node)==2:
            values={}
            for k,v in node[1]:
                if type(k) is not str or k in values:raise PersistenceError('rejected','invalid typed dictionary')
                values[k]=self.thaw(v,depth+1)
            return values
        if tag=='record' and len(node)==3:
            cls=self.types.get(node[1])
            if cls is None:raise PersistenceError('rejected','untrusted stored class')
            if [p[0] for p in node[2]]!=[f.name for f in fields(cls)]:raise PersistenceError('rejected','record field/version mismatch')
            return cls(**{k:self.thaw(v,depth+1) for k,v in node[2]})
        raise PersistenceError('rejected','unknown typed payload tag')

    def pack_source(self,ds):
        if type(ds.source) is not CausalDataset:raise PersistenceError('rejected','integral audited source required')
        self.cost.charge(len(ds._bars),4*len(ds._bars))
        audit=ds.source.audit
        if audit['errors'] or len(audit['records'])!=len(ds._bars):raise PersistenceError('rejected','incomplete original audited source')
        source=CausalDataset(dict(ok=True,symbol=ds.symbol,period=ds.period,history=audit['records']),
            timezone_label=audit['timezone'],availability='synthetic_nominal_close')
        if source._bars!=ds._bars or ds.source._bars!=ds._bars:raise PersistenceError('rejected','original source/operational data mismatch')
        volume=[]
        for identity,metadata in sorted(getattr(ds,'volume_manifests',{}).items()):
            rows=[dict(time=at.isoformat(),state=s,value=str(v) if v is not None else None)
                  for at,(s,v) in ds.volume_records[identity].items()]
            self.cost.charge(len(rows),4*len(rows));volume.append(dict(metadata=dict(metadata),rows=rows))
        return dict(version='sf-operational-source-1',symbol=ds.symbol,period=ds.period,
            original_audit=audit,source_manifest=ds.source.source_manifest,calendar=ds.calendar.document,
            coverage_from=ds.first.isoformat(),coverage_until=ds.until.isoformat(),volume=volume)

    def unpack_source(self,payload):
        if set(payload)!={'version','symbol','period','original_audit','source_manifest','calendar','coverage_from','coverage_until','volume'} or payload['version']!='sf-operational-source-1':
            raise PersistenceError('rejected','source version/schema mismatch')
        audit=payload['original_audit'];rows=audit['records'];self.cost.charge(len(rows),4*len(rows))
        if audit['errors'] or len(rows)!=audit['valid_rows'] or audit['symbol']!=payload['symbol'] or audit['timeframe']!=payload['period']:
            raise PersistenceError('rejected','original source audit inconsistent')
        source=CausalDataset(dict(ok=True,symbol=payload['symbol'],period=payload['period'],history=rows),
            timezone_label=audit['timezone'],availability='synthetic_nominal_close')
        if source.audit['records']!=rows:raise PersistenceError('rejected','original source rows inconsistent')
        source.source_manifest=payload['source_manifest']
        calendar=TradingCalendar(payload['calendar']);self.cost.charge(32*len(calendar.intervals),4*len(calendar.intervals))
        ds=CalendarDataset(source,calendar,coverage_from=payload['coverage_from'],coverage_until=payload['coverage_until'])
        if payload['volume']:
            for item in payload['volume']:self.cost.charge(len(item['rows']),4*len(item['rows']))
            ds=VolumeDataset(ds,dict(version='sf-volume-dataset-1',classification='synthetic_only',sources=payload['volume']))
        return ds


def _snapshot(engine):
    book=engine._head.book
    return events.plain(dict(state=engine.state,records=engine.records,signals=engine.signals,consumed=engine.events,
        receipts=engine.receipts,seen=engine._head.seen,prefixes=sorted(book._ledger._prefixes.items()),
        watermarks=sorted(book._ledger._watermarks.items())))


def _genesis(engine):return events.digest((VERSION,engine.state.namespace,engine.state.identity))


def _head(ns,seq,previous,request_identity,snapshot_sha,transition):
    return events.digest((VERSION,ns,seq,previous,request_identity,snapshot_sha,transition))


def _integrity(previous,ns,seq,request_id,identity,old,new,decision_sha,snapshot_sha,transition):
    return events.digest((VERSION,previous,ns,seq,request_id,identity,old,new,decision_sha,snapshot_sha,transition))


@dataclass(frozen=True)
class StructuralView:
    namespace:str
    head:str
    sequence:int
    integrity:str
    snapshot_sha256:str
    semantically_verified:bool=False


@dataclass(frozen=True)
class Publication:
    status:str
    durable:bool
    head:str
    sequence:int
    transition_identity:str|None
    operation_head:str|None=None
    reason:str=''


@dataclass(frozen=True)
class _Live:
    engine:object
    head:str
    sequence:int
    snapshot_sha:str
    integrity:str


class Store:
    def __init__(self,path,*,opt_in=False,max_records=256,max_work=2000000,max_entries=100000,max_evidence_bytes=1048576):
        if opt_in is not True:raise ValueError('explicit operational persistence opt-in required')
        memory.Memory(opt_in=True,max_records=max_records,max_work=max_work,max_entries=max_entries,max_evidence_bytes=max_evidence_bytes)
        self.path=Path(path).resolve();self._limits=(max_records,max_work,max_entries,max_evidence_bytes);self.last_cost={}

    @property
    def limits(self):return self._limits

    def _checkpoint(self,point):
        """Private fault-injection seam; no callback supplied in persisted data."""

    def _connection(self,create=False):
        if self.path.exists() and self.path.stat().st_size>MAX_DB_BYTES:raise PersistenceError('blocked','database physical size limit')
        fresh=not self.path.exists()
        if fresh and not create:raise PersistenceError('unavailable','database absent')
        if fresh:self.path.parent.mkdir(parents=True,exist_ok=True)
        db=sqlite3.connect(self.path.as_uri()+('?mode=rwc' if create else '?mode=rw'),uri=True,timeout=0,isolation_level=None)
        try:
            db.execute('PRAGMA cache_size=-1024');db.execute('PRAGMA foreign_keys=ON');db.execute('PRAGMA trusted_schema=OFF')
            if fresh:
                db.execute('PRAGMA journal_mode=DELETE');db.execute('PRAGMA synchronous=FULL');db.execute('BEGIN IMMEDIATE')
                db.execute('PRAGMA application_id='+str(APPLICATION_ID));db.execute('PRAGMA user_version=1')
                for sql in SCHEMA.values():db.execute(sql)
                db.execute('INSERT INTO op_meta VALUES(?)',(VERSION,))
                db.commit()
            else:
                tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if tables!=TABLES or db.execute('PRAGMA application_id').fetchone()[0]!=APPLICATION_ID or db.execute('PRAGMA user_version').fetchone()[0]!=1:
                    raise PersistenceError('rejected','database schema/application mismatch')
                objects=db.execute("SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
                if {(kind,name) for kind,name,_ in objects}!={('table',name) for name in TABLES} or any(sql!=SCHEMA[name] for _,name,sql in objects):
                    raise PersistenceError('rejected','unsupported schema/trigger modification')
                if db.execute('SELECT version FROM op_meta').fetchall()!=[(VERSION,)]:raise PersistenceError('rejected','persistent contract version mismatch')
                if db.execute('PRAGMA journal_mode').fetchone()[0]!='delete':raise PersistenceError('rejected','unsupported journal mode')
                db.execute('PRAGMA synchronous=FULL')
            return db
        except BaseException:db.close();raise

    @contextmanager
    def _db(self,create=False,write=False):
        db=None
        try:
            db=self._connection(create);db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            yield db
        except sqlite3.OperationalError as exc:
            raise PersistenceError('conflict' if 'locked' in str(exc).lower() else 'rejected',str(exc)) from exc
        except sqlite3.DatabaseError as exc:raise PersistenceError('rejected','SQLite integrity failure') from exc
        finally:
            if db is not None:
                if db.in_transaction:db.rollback()
                db.close()

    def _storage(self,db,cost):
        total=0;rows=0
        if db.execute('SELECT count(*) FROM op_namespaces').fetchone()[0]>MAX_NAMESPACES:
            raise PersistenceError('blocked','database namespace count limit')
        for table in ('op_meta','op_namespaces','op_sources','op_commits'):
            columns=[r[1] for r in db.execute('PRAGMA table_info('+table+')')]
            expression='+'.join('coalesce(length('+c+'),0)' for c in columns)
            size,count=db.execute('SELECT coalesce(sum('+expression+'),0),count(*) FROM '+table).fetchone()
            total+=size;rows+=count
        if rows>4096:raise PersistenceError('blocked','database row limit')
        if db.execute('PRAGMA page_count').fetchone()[0]*db.execute('PRAGMA page_size').fetchone()[0]>MAX_DB_BYTES:
            raise PersistenceError('blocked','database page storage limit')
        cost.storage(total);cost.references=rows;cost.charge(64+rows)
        return total

    def _scope(self,definition,consumer):return transitions.Engine(definition,consumer,opt_in=True)._initial.namespace

    def _scan(self,db,ns,cost):
        cost.phase='integrity';self._storage(db,cost)
        if db.execute('PRAGMA quick_check').fetchall()!=[('ok',)]:raise PersistenceError('rejected','SQLite page integrity failure')
        row=db.execute('SELECT config,config_sha,initial,head,seq,snapshot,snapshot_sha,integrity FROM op_namespaces WHERE ns=?',(ns,)).fetchone()
        if row is None:raise PersistenceError('unavailable','operational namespace absent')
        config,config_sha,initial,head,seq,snapshot,snapshot_sha,integrity=row
        if not 0<=seq<=MAX_COMMITS:raise PersistenceError('blocked','operational history bound')
        if _hash(config)!=config_sha or _hash(snapshot)!=snapshot_sha:raise PersistenceError('rejected','head/config snapshot integrity mismatch')
        decoded=Codec(cost).thaw(_parse(config,cost))
        if type(decoded) is not tuple or len(decoded)!=3:raise PersistenceError('rejected','namespace configuration schema')
        versions,definition,consumer=decoded
        if versions!=CONTRACTS or type(definition) is not transitions.Definition or type(consumer) is not events.Consumer:
            raise PersistenceError('rejected','operational contract versions mismatch')
        bootstrap=transitions.Engine(definition,consumer,opt_in=True)
        if bootstrap.state.namespace!=ns or _genesis(bootstrap)!=initial:raise PersistenceError('rejected','namespace/genesis binding mismatch')
        state=_parse(snapshot,cost)
        if set(state)!={'state','records','signals','consumed','receipts','seen','prefixes','watermarks'} or state['state']['namespace']!=ns or state['state']['generation']!=seq:
            raise PersistenceError('rejected','structural state/namespace/order mismatch')
        if len(state['receipts'])!=seq:raise PersistenceError('rejected','structural transition count mismatch')
        if state['state']['version']!=transitions.VERSION or state['state']['definition']!=definition.identity or state['state']['phase'] not in definition.states:
            raise PersistenceError('rejected','state version/definition mismatch')
        if seq==0 and snapshot_sha!=_hash(_dump(_snapshot(bootstrap),cost)):raise PersistenceError('rejected','initial snapshot mismatch')
        source_ids=set()
        for identity,payload in db.execute('SELECT id,payload FROM op_sources WHERE ns=?',(ns,)):
            if len(source_ids)>=MAX_SOURCES:raise PersistenceError('blocked','source archive bound')
            if _hash(payload)!=identity:raise PersistenceError('rejected','source archive integrity mismatch')
            _parse(payload,cost);source_ids.add(identity)
        previous=initial;chain=events.digest((VERSION,config_sha,initial));count=0;request_ids=set()
        referenced=set()
        def refs(node,depth=0):
            if depth>48:raise PersistenceError('blocked','decision source reference depth')
            if type(node) is list:
                if len(node)==2 and node[0]=='source' and type(node[1]) is str:
                    if node[1] not in source_ids:raise PersistenceError('unavailable','referenced source missing')
                    referenced.add(node[1])
                else:
                    for child in node:refs(child,depth+1)
        for record in db.execute('SELECT seq,request_id,identity,previous,head,decision,decision_sha,snapshot_sha,transition_id,integrity FROM op_commits WHERE ns=? ORDER BY seq',(ns,)):
            index,request_id,identity,old,new,decision,decision_sha,post_sha,transition,check=record;count+=1
            if index!=count or old!=previous or request_id in request_ids:raise PersistenceError('rejected','reordered/duplicate operational history')
            request_ids.add(request_id)
            if _hash(decision)!=decision_sha or _head(ns,index,old,identity,post_sha,transition)!=new:raise PersistenceError('rejected','commit identity mismatch')
            expected=_integrity(chain,ns,index,request_id,identity,old,new,decision_sha,post_sha,transition)
            if expected!=check:raise PersistenceError('rejected','commit chain integrity mismatch')
            refs(_parse(decision,cost));chain=check;previous=new
        if count!=seq or head!=previous or integrity!=chain:raise PersistenceError('rejected','incomplete operational head')
        if referenced!=source_ids:raise PersistenceError('rejected','uncommitted/orphan evidence source')
        if seq:
            last=db.execute('SELECT snapshot_sha FROM op_commits WHERE ns=? AND seq=?',(ns,seq)).fetchone()[0]
            if snapshot_sha!=last:raise PersistenceError('rejected','head points to incomplete state')
        return StructuralView(ns,head,seq,integrity,snapshot_sha),decoded,initial

    def inspect(self,definition,consumer,*,expected_head=None):
        cost=Cost(self.limits)
        try:
            self._checkpoint('opening')
            with self._db() as db:
                result,_,_=self._scan(db,self._scope(definition,consumer),cost)
                if expected_head is not None and result.head!=expected_head:raise PersistenceError('conflict','expected durable head mismatch')
                return result
        except PersistenceError:raise
        except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError) as exc:
            raise PersistenceError('rejected','invalid persistent structure: '+str(exc)) from exc
        finally:self.last_cost=cost.report()

    def create(self,definition,consumer):
        cost=Cost(self.limits);engine=transitions.Engine(definition,consumer,opt_in=True)
        try:
            config=_dump(Codec(cost).freeze((CONTRACTS,definition,consumer)),cost);snapshot=_dump(_snapshot(engine),cost)
            head=_genesis(engine);check=events.digest((VERSION,_hash(config),head))
            with self._db(create=True,write=True) as db:
                if db.execute('SELECT count(*) FROM op_namespaces').fetchone()[0]>=MAX_NAMESPACES:raise PersistenceError('blocked','namespace count limit')
                if db.execute('SELECT 1 FROM op_namespaces WHERE ns=?',(engine.state.namespace,)).fetchone():raise PersistenceError('conflict','namespace already exists; restore required')
                db.execute('INSERT INTO op_namespaces VALUES(?,?,?,?,?,?,?,?,?)',(engine.state.namespace,config,_hash(config),head,head,0,snapshot,_hash(snapshot),check))
                self._storage(db,cost);db.commit()
            return Session(self,_Live(engine,head,0,_hash(snapshot),check))
        finally:self.last_cost=cost.report()

    def restore(self,definition,consumer,*,expected_head=None):
        cost=Cost(self.limits)
        try:
            self._checkpoint('opening')
            with self._db() as db:
                view,config,initial=self._scan(db,self._scope(definition,consumer),cost)
                if expected_head is not None and view.head!=expected_head:raise PersistenceError('conflict','expected durable head mismatch')
                cost.phase='structural';codec=Codec(cost,lambda identity:self._source(db,view.namespace,identity))
                versions,stored_definition,stored_consumer=config
                if versions!=CONTRACTS or stored_definition.identity!=definition.identity or stored_consumer!=consumer:
                    raise PersistenceError('rejected','contract/definition/consumer revision mismatch')
                engine=transitions.Engine(stored_definition,stored_consumer,opt_in=True)
                if _genesis(engine)!=initial:raise PersistenceError('rejected','initial state identity mismatch')
                self._checkpoint('restoring');cost.phase='semantic_replay'
                for index,identity,body,post_sha,transition in db.execute('SELECT seq,identity,decision,snapshot_sha,transition_id FROM op_commits WHERE ns=? ORDER BY seq',(view.namespace,)):
                    decision=codec.thaw(_parse(body,cost));signature=_signature(decision,cost)
                    if signature!=identity:raise PersistenceError('rejected','causal request identity mismatch')
                    engine._limits=cost.remaining();new,outcome=engine._prepare(engine._head,decision)
                    cost.absorb(dict(outcome.cost))
                    if outcome.status!='applied':raise PersistenceError(outcome.status if outcome.status in ('blocked','unavailable') else 'rejected','semantic transition replay failed: '+outcome.reason)
                    engine._head=new;cost.engine(engine)
                    if outcome.receipt.identity!=transition or _hash(_dump(_snapshot(engine),cost))!=post_sha:
                        raise PersistenceError('rejected','semantic state/memory/consumption mismatch')
                cost.phase='semantic_integrity';engine._limits=cost.remaining()
                try:engine.verify_receipts()
                except events.EvaluationLimitError as exc:raise PersistenceError('blocked',str(exc)) from exc
                finally:cost.absorb(engine.last_cost)
                if _hash(_dump(_snapshot(engine),cost))!=view.snapshot_sha256:raise PersistenceError('rejected','semantic head mismatch')
                _reset_limits(engine,self.limits)
                return Session(self,_Live(engine,view.head,view.sequence,view.snapshot_sha256,view.integrity))
        except PersistenceError:raise
        except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError) as exc:raise PersistenceError('rejected','invalid persistent reconstruction: '+str(exc)) from exc
        finally:self.last_cost=cost.report()

    @staticmethod
    def _source(db,ns,identity):
        row=db.execute('SELECT payload FROM op_sources WHERE ns=? AND id=?',(ns,identity)).fetchone()
        if row is None:raise PersistenceError('unavailable','original evidence source unavailable')
        return row[0]


def _reset_limits(engine,limits):
    engine._limits=limits
    book=engine._head.book
    book.max_records,book.max_work,book.max_entries,book.max_evidence_bytes=limits
    book._ledger.max_records,book._ledger.max_work,book._ledger.max_entries,book._ledger.max_evidence_bytes=limits


def _signature(decision,cost,validator=None):
    if type(decision) is not transitions.Decision or type(decision.inputs) is not tuple or not 1<=len(decision.inputs)<=transitions.MAX_INPUTS:
        raise PersistenceError('rejected','typed bounded operational decision required')
    def request(req):
        if type(req) is not events.Request or type(req.evaluation) is not events.Evaluation:raise PersistenceError('rejected','complete integral evaluation required')
        ds=validator._dataset(req.dataset,req.decision,cost) if validator else req.dataset
        prefix=events.history_digest(ds,req.decision,cost)
        return dict(envelope=req.envelope,consumer=events.plain(req.consumer),mode=req.mode,decision=memory.stamp(req.decision),
                    evaluation=events.digest(events.semantic(req.evaluation)),source_prefix=prefix,instrument=ds.symbol,period=ds.period,
                    calendar=ds.calendar.identity,coverage_from=ds.first.isoformat())
    data=[]
    for inp in sorted(decision.inputs,key=lambda i:i.name):
        data.append(dict(name=inp.name,kind=inp.kind,request=request(inp.capture.request),
                         observations=sorted((o.name,request(o.request)) for o in inp.capture.observations)))
    return _hash(_dump(dict(at=memory.stamp(decision.at),inputs=data),cost))


class Session:
    def __init__(self,store,live):self.store=store;self._live=live;self._valid=True;self.last_cost={}
    def _require(self):
        if not self._valid:raise PersistenceError('unavailable','session requires verified restoration')
    @property
    def state(self):self._require();return self._live.engine.state
    @property
    def head(self):self._require();return self._live.head
    @property
    def sequence(self):self._require();return self._live.sequence
    @property
    def records(self):self._require();return self._live.engine.records
    @property
    def events(self):self._require();return self._live.engine.events
    @property
    def receipts(self):self._require();return self._live.engine.receipts
    @property
    def signals(self):self._require();return self._live.engine.signals

    def publish(self,decision,request_id,*,expected_head):
        self._require();events.identifier(request_id);live=self._live;cost=Cost(self.store.limits,live.engine);committed=False;commit_attempted=False
        try:
            self.store._checkpoint('before_begin')
            with self.store._db(write=True) as db:
                view,_,_=self.store._scan(db,live.engine.state.namespace,cost)
                if (view.head,view.sequence,view.snapshot_sha256,view.integrity)!=(live.head,live.sequence,live.snapshot_sha,live.integrity):
                    raise PersistenceError('conflict','stale session/head; verified restore required')
                cost.phase='preparation';identity=_signature(decision,cost)
                prior=db.execute('SELECT identity,transition_id,head FROM op_commits WHERE ns=? AND request_id=?',(view.namespace,request_id)).fetchone()
                if prior:
                    checked=_signature(decision,cost,live.engine._head.book)
                    if checked!=identity or identity!=prior[0]:raise PersistenceError('rejected','request ID reused with different evidence')
                    return Publication('already_committed',True,view.head,view.sequence,prior[1],prior[2])
                if expected_head!=view.head:raise PersistenceError('conflict','stale expected durable head')
                candidate=copy(live.engine);candidate.last_cost={};candidate._limits=cost.remaining()
                new,outcome=candidate._prepare(candidate._head,decision);cost.absorb(dict(outcome.cost))
                if outcome.status!='applied':return Publication(outcome.status,False,view.head,view.sequence,None,reason=outcome.reason)
                candidate._head=new;cost.engine(candidate);_reset_limits(candidate,self.store.limits)
                codec=Codec(cost);body=_dump(codec.freeze(decision),cost);snapshot=_dump(_snapshot(candidate),cost)
                cost.hold(len(body)+len(snapshot)+sum(map(len,codec.sources.values())))
                post_sha=_hash(snapshot);seq=view.sequence+1
                if seq>MAX_COMMITS:raise PersistenceError('blocked','durable transition count limit')
                transition=outcome.receipt.identity;head=_head(view.namespace,seq,view.head,identity,post_sha,transition)
                check=_integrity(view.integrity,view.namespace,seq,request_id,identity,view.head,head,_hash(body),post_sha,transition)
                self.store._checkpoint('prepared');cost.phase='writing'
                for source_id,payload in codec.sources.items():
                    existing=db.execute('SELECT payload FROM op_sources WHERE ns=? AND id=?',(view.namespace,source_id)).fetchone()
                    if existing and existing[0]!=payload:raise PersistenceError('rejected','source archive identity collision')
                    db.execute('INSERT OR IGNORE INTO op_sources VALUES(?,?,?)',(view.namespace,source_id,payload))
                if db.execute('SELECT count(*) FROM op_sources WHERE ns=?',(view.namespace,)).fetchone()[0]>MAX_SOURCES:raise PersistenceError('blocked','source archive count limit')
                db.execute('INSERT INTO op_commits VALUES(?,?,?,?,?,?,?,?,?,?,?)',(view.namespace,seq,request_id,identity,view.head,head,body,_hash(body),post_sha,transition,check))
                db.execute('UPDATE op_namespaces SET head=?,seq=?,snapshot=?,snapshot_sha=?,integrity=? WHERE ns=? AND head=?',
                           (head,seq,snapshot,post_sha,check,view.namespace,view.head))
                self.store._checkpoint('written');self.store._storage(db,cost);cost.charge(128+len(body)//64+len(snapshot)//64)
                self.store._checkpoint('before_commit');commit_attempted=True;db.commit();committed=True
                self._live=_Live(candidate,head,seq,post_sha,check)
                self.store._checkpoint('after_commit')
                return Publication('committed',True,head,seq,transition,head)
        except PersistenceError as exc:
            if commit_attempted:
                self._valid=False
                raise PersistenceError('uncertain','commit acknowledgement requires verified restoration') from exc
            raise
        except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,InterruptedError) as exc:
            if commit_attempted:self._valid=False
            raise PersistenceError('uncertain' if commit_attempted else 'rejected',str(exc)) from exc
        finally:
            self.last_cost=cost.report();self.store.last_cost=self.last_cost
