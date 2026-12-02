"""One explicitly authorized successor. Original compile and pilot ledgers are read-only.

Uses the existing Windows trust key, policy, worker and executor. New binding and
single consumption are stored separately, never resetting the predecessor.
"""
from contextlib import contextmanager
import hashlib
import hmac
import json
from pathlib import Path
import sqlite3
import time

from .analysis import read_artifact
from .batch_manifest import fingerprint
from .compile_producer import PilotTrust,SCOPE,CANDIDATE,ROOT,TRUST
from .research.experiment_batch import validate_experiment
from .research.experiment_financial import task_identity
from .validate_package import _unredirected

SUCCESSOR='sf-o10-final-canary-successor-1'
PREDECESSOR_ROOT=ROOT/'runs/sfo10_authenticated_pilot'
PREDECESSOR_BATCH='sfo10-authenticated-producer-pilot'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verifier_scope():
    return {name:sha(ROOT/name) for name in ('strategy_factory/compile_successor.py',
        'strategy_factory/dedicated_sfo09.py','strategy_factory/research/experiment_native.py')}


class SuccessorAdmission:
    def __init__(self,trust):
        self.trust=trust
        if trust.native and trust.root!=TRUST:raise PermissionError('unreviewed_successor_trust_root')
        with self.db() as db:
            db.execute('CREATE TABLE IF NOT EXISTS successor(scope TEXT PRIMARY KEY,record TEXT NOT NULL,signature TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS consumption(compile_scope TEXT PRIMARY KEY,run_id TEXT NOT NULL,time_ns INTEGER NOT NULL)')

    @contextmanager
    def db(self):
        path=self.trust.root/'successor.sqlite';_unredirected(path)
        if path.exists() and path.stat().st_nlink!=1:raise PermissionError('hardlinked_successor_ledger')
        db=sqlite3.connect(path,timeout=5)
        try:
            db.execute('PRAGMA synchronous=FULL');db.execute('BEGIN IMMEDIATE')
            yield db;db.commit()
        except BaseException:db.rollback();raise
        finally:db.close()

    def _old_binding(self):
        # Never acquire a write transaction on the original trust ledger here.
        uri=(self.trust.root/'ledger.sqlite').resolve().as_uri()+'?mode=ro'
        with sqlite3.connect(uri,uri=True) as db:
            row=db.execute('SELECT state,run_id,experiment,dispatched FROM pilot WHERE scope=?',(SCOPE,)).fetchone()
        if not row or row[0]!='issued' or row[3]!=0:raise PermissionError('predecessor_dispatch_not_zero')
        return dict(state=row[0],run_id=row[1],experiment_sha256=row[2],dispatched=row[3])

    def _predecessor(self,root):
        root=Path(root);_unredirected(root)
        if self.trust.native and root!=PREDECESSOR_ROOT:raise PermissionError('unreviewed_predecessor_root')
        plan=validate_experiment(read_artifact(root/PREDECESSOR_BATCH/'experiment.json'))
        manifest=read_artifact(root/PREDECESSOR_BATCH/'manifest.json')
        uri=(root/'control.sqlite').resolve().as_uri()+'?mode=ro'
        with sqlite3.connect(uri,uri=True) as db:
            row=db.execute('SELECT manifest,digest,state FROM batches WHERE id=?',(PREDECESSOR_BATCH,)).fetchone()
        if not row:raise PermissionError('predecessor_missing')
        state=json.loads(row[2]);old=self._old_binding()
        if (json.loads(row[0])!=manifest or plan['manifest']!=manifest or row[1]!=fingerprint(manifest) or
                fingerprint(plan)!=state.get('experiment_sha256') or old['experiment_sha256']!=fingerprint(plan) or
                state['status']!='blocked' or len(state['runs'])!=1 or
                any(r['attempts'] or r['status']!='pending' for r in state['runs'].values())):
            raise PermissionError('predecessor_not_proven_unconsumed_blocked')
        identity=task_identity(plan,plan['manifest']['runs'][0]['run_id'])
        if old['run_id']!='local_'+fingerprint(identity)[:32]:raise PermissionError('predecessor_run_binding_changed')
        files=[root/'control.sqlite',root/PREDECESSOR_BATCH/'manifest.json',root/PREDECESSOR_BATCH/'experiment.json',self.trust.root/'ledger.sqlite']
        return dict(root=str(root),old_binding=old,files={str(p):sha(p) for p in files})

    def bind(self,attestation,document,*,predecessor_root=PREDECESSOR_ROOT):
        payload=self.trust.authenticated(attestation)
        plan=validate_experiment(document);m=plan['manifest'];b=m['budget']
        if (len(m['runs'])!=1 or len(m['strategies'])!=1 or b['max_backtests']!=1 or b['max_attempts_per_test']!=1 or
                b['max_concurrency']!=1 or b['max_strategies']!=1 or b['timeout_per_test_seconds']!=180 or
                b['timeout_batch_seconds']!=300 or b['max_run_artifact_bytes']>64*1024**2 or
                b['max_artifact_bytes']>64*1024**2 or b['min_free_disk_bytes']<1024**3):
            raise PermissionError('successor_requires_exact_180_300_single_task_budget')
        identity=task_identity(plan,m['runs'][0]['run_id']);binding=identity['binding'];ea=identity['strategy']['ea'];capture=payload['capture']
        if (binding['candidate_id']!=CANDIDATE or binding['receipt_sha256']!=capture['receipt_sha256'] or
                binding['candidate_manifest_sha256']!=capture['package_manifest_sha256'] or
                ea['compiled_sha256']!=capture['ex5_sha256'] or ea['source_sha256']!=capture['source_before'] or
                ea['path']!=payload['compiled_path'] or identity['parameters']!=payload['scenario'] or identity['inputs']!={}):
            raise PermissionError('successor_compilation_or_scenario_changed')
        rid='local_'+fingerprint(identity)[:32]
        with self.db() as db:
            predecessor=self._predecessor(predecessor_root)
            if rid==predecessor['old_binding']['run_id']:raise PermissionError('successor_requires_new_run_id')
            if db.execute('SELECT 1 FROM consumption WHERE compile_scope=?',(SCOPE,)).fetchone():raise PermissionError('compilation_dispatch_already_consumed')
            record=dict(scope=SUCCESSOR,compile_scope=SCOPE,attestation=attestation,
                predecessor=predecessor,run_id=rid,experiment_sha256=fingerprint(plan),
                document=plan,verifier_scope=verifier_scope(),control_and_close_headroom_seconds=120,
                native=self.trust.native,authorization='Explicit user SF-O10 canario final; one successor, zero compilation, one backtest, no retry')
            signature=hmac.new(self.trust._key,fingerprint(record).encode(),hashlib.sha256).hexdigest()
            db.execute('INSERT INTO successor VALUES(?,?,?)',(SUCCESSOR,json.dumps(record,sort_keys=True),signature))
        return dict(decision='accept_authenticated_successor_policy',attestation=attestation,successor_sha256=fingerprint(record)),rid

    def _verified(self,db,decision,run_id):
        if set(decision)!={'decision','attestation','successor_sha256'} or decision['decision']!='accept_authenticated_successor_policy':
            raise PermissionError('invalid_successor_decision')
        row=db.execute('SELECT record,signature FROM successor WHERE scope=?',(SUCCESSOR,)).fetchone()
        if not row:raise PermissionError('successor_binding_missing')
        record=json.loads(row[0]);signature=hmac.new(self.trust._key,fingerprint(record).encode(),hashlib.sha256).hexdigest()
        if (not hmac.compare_digest(signature,row[1]) or decision['successor_sha256']!=fingerprint(record) or
                decision['attestation']!=record['attestation'] or record['run_id']!=run_id or
                record['verifier_scope']!=verifier_scope() or record['native'] is not self.trust.native):
            raise PermissionError('successor_authentication_or_scope_changed')
        current=self._predecessor(record['predecessor']['root'])
        if current!=record['predecessor']:raise PermissionError('predecessor_evidence_changed')
        return record

    def check(self,profile,run_id,decision,*,consume=False):
        # Original compile authentication, byte hashes, pinned policy identity and
        # original unused run binding are revalidated using the approved verifier.
        with self.db() as db:
            record=self._verified(db,decision,run_id)
        verdict=self.trust.check_run(decision['attestation'],profile,
            record['predecessor']['old_binding']['run_id'],consume=False)
        with self.db() as db:
            self._verified(db,decision,run_id)
            row=db.execute('SELECT run_id FROM consumption WHERE compile_scope=?',(SCOPE,)).fetchone()
            if row and row[0]!=run_id:raise PermissionError('other_dispatch_already_consumed')
            if consume:
                if row:raise PermissionError('successor_dispatch_already_consumed')
                db.execute('INSERT INTO consumption VALUES(?,?,?)',(SCOPE,run_id,time.time_ns()))
        return verdict

    def check_original(self,profile,run_id,decision,*,consume=False):
        # Serialize legacy consumption and successor creation on the same new DB.
        # Once readmitted, the old token is unusable even in a fresh worker root.
        with self.db() as db:
            if db.execute('SELECT 1 FROM successor WHERE scope=?',(SUCCESSOR,)).fetchone():
                raise PermissionError('predecessor_superseded_no_dispatch')
            return self.trust.check_run(decision['attestation'],profile,run_id,consume=consume)


def verify_review(profile,run_id,decision,*,consume=False):
    admission=SuccessorAdmission(PilotTrust.native_store())
    if decision.get('decision')=='accept_authenticated_successor_policy':
        return admission.check(profile,run_id,decision,consume=consume)
    if set(decision)=={'decision','attestation'} and decision['decision']=='accept_authenticated_pilot_policy':
        return admission.check_original(profile,run_id,decision,consume=consume)
    raise PermissionError('invalid_authenticated_decision')
