"""G successor: typed position projection committed through the frozen F.3 unit.

G heads are immutable source envelopes referenced by the F.3 committed locator
map. No second database, post-commit side effect or historical runtime patch.
"""
from dataclasses import replace
import json
from . import account_reconciliation_v1 as g

t=g.t;a=g.a
MARKER='sf-account-reconciliation-head-1'
APPLICATION_ID=0x53464731

class Codec(t.Codec):
    def __init__(self,cost):
        super().__init__(cost)
        for cls in (g.Account,g.Ratio,g.Route,g.Leg,g.Position,g.Deal,g.Order,g.Diagnostic,g.Projection):
            self.types[cls.__module__+'.'+cls.__qualname__]=cls

def encode(value,meter):
    cost=a.z.codec_cost(meter);codec=Codec(cost)
    try:
        raw=a.z.old._dump(codec.freeze(value),cost)
        if codec.sources:raise g.Error('G cannot introduce financial sources')
        return raw
    finally:meter.codec(cost)

def decode(raw,meter):
    cost=a.z.codec_cost(meter);codec=Codec(cost)
    try:return codec.thaw(a.z.old._parse(raw,cost))
    finally:meter.codec(cost)

class Inner(t.Inner):
    def _meter(self,verification=False):
        meter=super()._meter(verification);owner=getattr(self,'_transaction',None)
        if owner is not None and owner._projection is not None:g.charge_projection(meter,owner._projection)
        return meter
    def apply(self,command,tape,**kw):
        if self._transaction.reconciliation_required:raise g.Error('unresolved reconciliation blocks new financial effects','reconciliation_required')
        if type(command) is not tuple or len(command)!=3 or command[0]!=g.VERSION:raise g.Error('G versioned operation wrapper required')
        _,financial,routes=command
        result=super().apply(financial,tape,**kw)
        self._transaction._pending_routes=tuple(g.Route(*route) for route in routes)
        return result
    def audit_view(self,value):
        if type(value) is tuple and len(value)==2 and value[0] in ('G-reconcile','G-independent-audit'):
            owner=self._transaction;meter=self._meter(True)
            try:
                if value[0]=='G-independent-audit':
                    projection=owner._derive(meter,independent=True)
                    if projection!=owner._projection:raise g.Error('independent G replay differs from committed projection')
                    return dict(verified=True,conclusive=not owner.reconciliation_required,projection=projection.root,checkpoint=self.checkpoint.root)
                report=g.Report.from_wire(value[1]);diagnostics=g.compare(owner._projection,report,meter)
                if not diagnostics and owner.reconciliation_required:
                    diagnostics=(g.Diagnostic('unresolved_prior_reconciliation',owner._projection.root,'new matching report cannot silently resolve earlier external divergence'),)
                if diagnostics:owner._inconclusive=True
                meter.io(len(a.z.canonical(a.events.plain(report))),'G_reconciliation_report')
                return dict(conclusive=not diagnostics,projection=owner._projection.root,
                            diagnostics=tuple((d.code,d.identity,d.detail,d.severity) for d in diagnostics))
            finally:self.store.verification_work+=meter.work;self.store.release()
        return super().audit_view(value)

class Session(t.Session):
    @staticmethod
    def _namespace(experiment,account):
        g.ident(experiment)
        if type(account) is not g.Account:raise g.Error('typed experimental account required')
        account.__post_init__()
        return json.dumps(('G1',experiment,account.name,account.model,account.revision),ensure_ascii=True,separators=(',',':'))
    @classmethod
    def _handle(cls,directory,experiment,profile,resources,opt_in,read_only=False):
        obj=super()._handle(directory,experiment,profile,resources,opt_in,read_only)
        try:marker,label,name,model,revision=json.loads(experiment)
        except (ValueError,TypeError):raise g.Error('explicit versioned G namespace required')
        if marker!='G1':raise g.Error('incompatible G namespace')
        obj.account=g.Account(name,model,'explicit_targets',revision);obj.label=label
        obj._projection=None;obj._routes=();obj._pending_routes=();obj._g_checkpoint=None;obj._inconclusive=False
        return obj
    @classmethod
    def create(cls,source,directory,*,experiment,account,**kw):
        return super().create(source,directory,experiment=cls._namespace(experiment,account),**kw)
    @classmethod
    def open(cls,directory,*,experiment,account,**kw):
        return super().open(directory,experiment=cls._namespace(experiment,account),**kw)
    def _attach(self):
        super()._attach();self._inner.__class__=Inner
    def _connect(self):
        # Same F.3 transactional protocol, with a distinct application/version
        # identity so an old F.3 writer cannot publish a head without its G unit.
        lease=None;db=None
        try:
            if not self.read_only:
                lease=(self.root/'.writer.lock').open('r+b');t.msvcrt.locking(lease.fileno(),t.msvcrt.LK_NBLCK,1)
            db=t.sqlite3.connect((self.root/'authority.sqlite').as_uri()+'?mode='+('ro' if self.read_only else 'rw'),uri=True,timeout=0,isolation_level=None,factory=t.Connection)
            db.lease=lease;t.physical(self.root)
            db.execute('PRAGMA cache_size=-64');db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA foreign_keys=ON')
            if db.execute('PRAGMA application_id').fetchone()[0]!=APPLICATION_ID or db.execute('PRAGMA user_version').fetchone()[0]!=1:raise g.Error('incompatible G transaction format')
            if dict(db.execute("SELECT name,sql FROM sqlite_master WHERE type='table'"))!=t.SCHEMA or db.execute("SELECT count(*) FROM sqlite_master WHERE type IN ('trigger','view')").fetchone()[0]:raise g.Error('incompatible G schema')
            if db.execute('PRAGMA journal_mode').fetchone()[0]!='delete' or db.execute('PRAGMA quick_check').fetchone()!=('ok',):raise g.Error('G SQLite integrity/journal mismatch')
            if db.execute('SELECT * FROM meta').fetchall()!=[(g.VERSION,self.experiment,a.q.fingerprint(self.profile))]:raise g.Error('G account/experiment/profile divergence')
            return db
        except BaseException:
            if db is not None:db.close()
            elif lease is not None:lease.close()
            raise
    def _load(self,db):
        self._projection=None;self._routes=();self._pending_routes=()
        result=super()._load(db);s=self._inner;meter=s._meter()
        try:
            key=s.store.datasets.get(MARKER)
            if key is None:raise g.Error('no G head; no implicit F.3 migration/adoption')
            value=decode(s.store.raw(key,meter),meter)
            if type(value) is not tuple or len(value)!=5:raise g.Error('G durable head schema')
            version,account,checkpoint,routes,projection=value
            if version!=g.VERSION or account!=self.account or checkpoint!=self.checkpoint.root or type(projection) is not g.Projection or projection.account!=account:
                raise g.Error('G account/model/revision/checkpoint binding mismatch')
            self._routes=routes;self._projection=projection;self._g_checkpoint=checkpoint
            g.charge_projection(meter,projection)
            self._inconclusive=False
            for raw, in db.execute('SELECT result FROM requests ORDER BY revision'):
                result=t.decode(raw,meter)
                if type(result) is dict and result.get('conclusive') is False:self._inconclusive=True
        finally:
            self._last_load_work+=meter.work;self.last_G_load_cost=meter.report();s.store.release()
        if self._last_load_work>t.RESERVE:raise g.Error('combined G/F.3 load exceeds individual budget')
        return result
    def _derive(self,meter,*,independent=False):
        s=self._inner;source=s.store.decode(s.store.source,meter)
        if independent:
            model=a.w.Model(source,profile=self.profile,opt_in=True,market=s.admission.market)
            meter.engine(model.creation_cost,'G_independent_genesis',model._owner._record_count(model._owner._head))
            if model.admission!=s.admission:raise g.Error('G independent source admission differs')
        else:model,_,_,_=s._assemble(meter)
        audits=[];quotes=();last=None
        for step in s.store.chain(s.checkpoint,meter):
            if independent:
                quotes+=step.quotes
                if step.ordinal:
                    tape=a.q.c.Tape(**dict(step.tape_meta),rows=quotes[:step.tape_length])
                    s._allow(model,meter);result=a.w.apply(model,step.command,tape)
                    meter.engine(result.cost,'G_independent_financial_replay',model._owner._record_count(model._owner._head))
                    if replace(result,cost=())!=step.record.result:raise g.Error('G independent financial result mismatch')
                if a.q.core(model)!=step.core:raise g.Error('G independent Core mismatch')
            new={(audit.event.source,audit.event.event_id):audit for delta in step.books for audit in delta.audits}
            # Use producer's declared causal event sequence, never timestamp or ID sorting.
            if step.record is not None:
                for event in step.record.result.events:
                    event=a.q.event_value(event)
                    audit=new.pop((event.source,event.event_id),None)
                    if audit is not None:audits.append(audit)
            if new:raise g.Error('B audits missing from producer causal event stream')
            last=step
        states=tuple(state for book in last.core.books for state in book.states if state.intent in book.owners)
        return g._project(self.account,model.intentions,states,tuple(audits),self._routes,meter)
    def _verify(self):
        super()._verify();s=self._inner;meter=s._meter()
        try:
            derived=self._derive(meter)
            if derived!=self._projection:raise g.Error('persisted G state diverges from source-backed derived state')
        finally:s.store.work+=meter.work;self.last_G_verification_cost=meter.report();s.store.release()
    def _save(self,db,request):
        self._guard();s=self._inner
        if self.revision==0:
            db.execute('PRAGMA application_id='+str(APPLICATION_ID))
            db.execute('UPDATE meta SET version=?',(g.VERSION,))
        if self._g_checkpoint!=self.checkpoint.root or self._pending_routes or self._projection is None:
            if request is not None and request[0]!='operational':raise g.Error('audit cannot publish position effects')
            meter=s._meter()
            try:
                routes={(r.source,r.deal):r for r in self._routes}
                for route in self._pending_routes:
                    key=(route.source,route.deal)
                    if key in routes and routes[key]!=route:raise g.Error('consumed routing identity reused divergently')
                    routes[key]=route
                self._routes=tuple(routes.values())
                projection=self._derive(meter)
                if self._projection is not None and projection.deals[:len(self._projection.deals)]!=self._projection.deals:raise g.Error('confirmed G deal prefix changed')
                raw=encode((g.VERSION,self.account,self.checkpoint.root,self._routes,projection),meter)
                key=s.store.put('source',raw,meter)
                if decode(s.store.raw(key,meter),meter)[-1]!=projection:raise g.Error('G typed read-back mismatch')
                s.store.datasets[MARKER]=key
                self._projection=projection;self._g_checkpoint=self.checkpoint.root;self._pending_routes=()
            finally:self.op_extra+=meter.work;self.last_G_cost=meter.report();s.store.release()
        return super()._save(db,request)
    def apply(self,command,tape,*,request_id,expected_checkpoint,routes=(),fault=None):
        if type(routes) is not tuple or any(type(route) is not g.Route for route in routes):raise g.Error('explicit tuple of typed deal routes required')
        wrapped=(g.VERSION,command,tuple(route.wire() for route in routes))
        return super().apply(wrapped,tape,request_id=request_id,expected_checkpoint=expected_checkpoint,fault=fault)
    def reconcile(self,reported,*,request_id):
        if type(reported) is not g.Report:raise g.Error('typed complete report required')
        result=self._run('audit_view',request_id,('G-reconcile',reported.wire()),self.checkpoint.root,None)
        return tuple(g.Diagnostic(*row) for row in result['diagnostics'])
    def audit_reconciliation(self,*,request_id):
        return self._run('audit_view',request_id,('G-independent-audit',None),self.checkpoint.root,None)
    @property
    def projection(self):
        if self.closed:raise g.Error('uncertain/closed handle; reopen before using G state')
        return self._projection
    @property
    def reconciliation_required(self):
        return self._inconclusive or (self._projection is not None and any(d.severity!='info' for d in self._projection.diagnostics))
