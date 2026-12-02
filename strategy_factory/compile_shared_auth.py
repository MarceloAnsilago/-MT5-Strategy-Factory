"""Offline authenticated CAS bridge over the unchanged pilot producer.

Native authority is deliberately refused. Existing PilotTrust provides the MAC
key and FULL SQLite transactions; no native ledger/schema is modified here.
"""
import hashlib
import hmac
import json
import os
import shutil
from contextlib import contextmanager
from pathlib import Path
import tempfile

from .analysis import write_artifact
from .batch_manifest import fingerprint, identifier
from .compile_producer import PilotTrust, produce_compilation, CANDIDATE, code_scope
from .compile_shared import export_shared, validate_shared
from .content_store import _safe
from .validate_package import _file, validate_package

DOMAIN='sf-o11-authenticated-cas-offline-1'


@contextmanager
def _producer_view(parent):
    """Remove only our new verified-success view; failures retain full evidence."""
    parent=parent.resolve()
    path=Path(tempfile.mkdtemp(prefix='.sf_shared_producer_',dir=parent)).resolve()
    try:
        yield path
    except BaseException:
        raise
    else:
        _safe(path)
        if path.parent!=parent or not path.name.startswith('.sf_shared_producer_'):
            raise ValueError('unsafe transient producer cleanup target')
        shutil.rmtree(path)


def shared_code_scope():
    root=Path(__file__).resolve().parent
    return dict(legacy=code_scope(), shared={name:hashlib.sha256((root/name).read_bytes()).hexdigest()
        for name in ('compile_shared_auth.py','compile_shared.py','content_store.py','content_index.py')})


class SharedEnvelopeLedger:
    def __init__(self, trust, *, opt_in=False):
        if opt_in is not True or type(trust) is not PilotTrust or trust.native:
            raise PermissionError('offline synthetic trust only; native bridge not activated')
        self.trust=trust
        root=trust.root/'shared_cas_offline'
        _safe(root)
        root.mkdir(exist_ok=True)
        # Same reviewed key/transaction implementation, separate new namespace.
        self.ledger=PilotTrust(root,trust._key,native=False)
        with self.ledger.db() as db:
            db.execute('CREATE TABLE IF NOT EXISTS shared(scope TEXT PRIMARY KEY,state TEXT NOT NULL,record TEXT NOT NULL,signature TEXT,run_id TEXT)')

    def reserve(self, intent):
        with self.ledger.db() as db:
            db.execute('INSERT INTO shared(scope,state,record) VALUES(?,?,?)',
                       (DOMAIN,'reserved',json.dumps(intent,sort_keys=True)))

    def _mac(self, record):
        return hmac.new(self.trust._key,(DOMAIN+':'+fingerprint(record)).encode(),hashlib.sha256).hexdigest()

    def _issue(self, record):
        # The bridge constructs record after the unchanged producer authenticated
        # its own invocation. Caller-side envelope flags alone are insufficient.
        producer=self.trust.authenticated(record['producer_attestation'])
        if producer!=record['producer_payload']:
            raise PermissionError('producer payload changed')
        signature=self._mac(record)
        with self.ledger.db() as db:
            row=db.execute('SELECT state,record FROM shared WHERE scope=?',(DOMAIN,)).fetchone()
            if not row or row[0]!='reserved' or json.loads(row[1])!=record['intent']:
                raise PermissionError('shared reservation changed or already issued')
            db.execute('UPDATE shared SET state=?,record=?,signature=? WHERE scope=?',
                       ('issued',json.dumps(record,sort_keys=True),signature,DOMAIN))
        return dict(scope=DOMAIN,record_sha256=fingerprint(record),signature=signature)

    def authenticated(self, attestation):
        with self.ledger.db() as db:
            row=db.execute('SELECT state,record,signature FROM shared WHERE scope=?',(DOMAIN,)).fetchone()
        if not row or row[0] not in ('issued','consumed'):
            raise PermissionError('no issued authenticated CAS envelope')
        record=json.loads(row[1]);signature=self._mac(record)
        expected=dict(scope=DOMAIN,record_sha256=fingerprint(record),signature=signature)
        if not hmac.compare_digest(row[2],signature) or attestation!=expected:
            raise PermissionError('CAS envelope authentication failed')
        if record['code_scope']!=shared_code_scope():
            raise PermissionError('CAS authenticated verifier scope changed')
        if record['intent']['trust_root']!=str(self.trust.root.resolve()):
            raise PermissionError('CAS issuer namespace changed; cross-ledger replay refused')
        if self.trust.authenticated(record['producer_attestation'])!=record['producer_payload']:
            raise PermissionError('original producer binding changed')
        return record

    def consume_offline(self, attestation, *, run_id, package, store):
        """Mock handoff only. No decision accepted by the native worker is emitted."""
        identifier(run_id)
        record=self.authenticated(attestation)
        verify_authenticated_shared(package,record['intent']['output'],store=store,
            trust=self.trust,attestation=attestation,opt_in=True)
        with self.ledger.db() as db:
            state=db.execute('SELECT state FROM shared WHERE scope=?',(DOMAIN,)).fetchone()[0]
            if state!='issued':raise PermissionError('CAS handoff already consumed')
            db.execute('UPDATE shared SET state=?,run_id=? WHERE scope=?',('consumed',run_id,DOMAIN))
        return dict(mode='offline_mock_handoff',run_id=run_id,native_execution_authorized=False)


def produce_authenticated_shared(package, output, *, store, trust, backend, opt_in=False):
    """One new synthetic compile, ephemeral v1 view, durable CAS/minimal bundle.

    No historical file is removed. Temporary producer snapshots live only inside
    this call's context; all immutable bytes persist in verified CAS objects.
    """
    if opt_in is not True or trust.native or getattr(backend,'simulated',None) is not True:
        raise PermissionError('only explicitly simulated authenticated CAS production allowed')
    ledger=SharedEnvelopeLedger(trust,opt_in=True)
    valid=validate_package(package)
    if valid['candidate']['candidate_id']!=CANDIDATE:
        raise PermissionError('known pilot candidate only')
    output=Path(output).absolute();_safe(output)
    output=output.resolve()
    package=Path(package).absolute();_safe(package);package=package.resolve()
    store_root=store.root.resolve();trust_root=trust.root.resolve()
    if (output.exists() or output.is_relative_to(package) or package.is_relative_to(output) or
        output.is_relative_to(store_root) or store_root.is_relative_to(output) or
        output.is_relative_to(trust_root) or trust_root.is_relative_to(output)):
        raise ValueError('new separate output namespace required')
    intent=dict(candidate_id=CANDIDATE,package_manifest_sha256=valid['manifest_sha256'],
                output=str(output),store_root=str(store.root),trust_root=str(trust_root),code_scope=shared_code_scope())
    ledger.reserve(intent)  # durable before any invocation; ambiguity never reset
    output.mkdir(parents=True,exist_ok=False)
    with _producer_view(output.parent) as temporary:
        result=produce_compilation(package,trust=trust,backend=backend,output=Path(temporary)/'quarantine')
        producer=trust.authenticated(result['attestation'])
        capture=result['capture']
        invocation=capture['invocation_id']
        envelope=export_shared(package,result['receipt'],store=store,
            compilation_id=invocation,capture=capture,opt_in=True)
        source=Path(result['receipt']).parent
        record=envelope['legacy_receipt']
        for key in ('source','log','ex5'):
            name=record[key]['path'];raw=_file(source,name)
            with (output/name).open('xb') as stream:
                stream.write(raw);stream.flush();os.fsync(stream.fileno())
        verdict=validate_shared(package,envelope,store=store,invocation_root=output,
            capture=capture,expected_envelope_sha256=fingerprint(envelope),opt_in=True,policy=backend.policy)
        if verdict['policy']['assessment']!='eligible_offline':
            raise PermissionError('shared bridge rejected by existing policy')
        write_artifact(output/'shared_envelope.json',envelope)
        write_artifact(output/'producer_capture.json',capture)
        payload=dict(intent=intent,code_scope=shared_code_scope(),producer_attestation=result['attestation'],
            producer_payload=producer,envelope_sha256=fingerprint(envelope),capture_sha256=fingerprint(capture),
            policy=backend.policy,policy_sha256=fingerprint(backend.policy),
            files={p.name:hashlib.sha256(_file(output,p.name)).hexdigest() for p in output.iterdir()},
            native_execution_authorized=False)
        attestation=ledger._issue(payload)
        write_artifact(output/'shared_attestation.json',attestation)
        # Independent readback must succeed before the only complete local
        # producer view can be removed. Failure keeps that view intact.
        verify_authenticated_shared(package,output,store=store,trust=trust,
            attestation=attestation,opt_in=True)
    return dict(output=str(output),attestation=attestation,invocation_id=invocation,
                native_execution_authorized=False)


def verify_authenticated_shared(package, output, *, store, trust, attestation, opt_in=False):
    ledger=SharedEnvelopeLedger(trust,opt_in=opt_in)
    record=ledger.authenticated(attestation)
    output=Path(output).absolute();_safe(output);output=output.resolve()
    if record['intent']['output']!=str(output) or record['intent']['store_root']!=str(store.root):
        raise PermissionError('authenticated CAS namespace changed')
    if validate_package(package)['manifest_sha256']!=record['intent']['package_manifest_sha256']:
        raise PermissionError('authenticated candidate/package changed')
    if {p.name for p in output.iterdir()}!=set(record['files'])|{'shared_attestation.json'}:
        raise PermissionError('unexpected or missing authenticated invocation files')
    for name,digest in record['files'].items():
        if hashlib.sha256(_file(output,name)).hexdigest()!=digest:
            raise PermissionError('authenticated invocation bytes changed')
    if json.loads(_file(output,'shared_attestation.json'))!=attestation:
        raise PermissionError('stored CAS attestation differs from caller-held anchor')
    envelope=json.loads(_file(output,'shared_envelope.json'))
    capture=json.loads(_file(output,'producer_capture.json'))
    result=validate_shared(package,envelope,store=store,invocation_root=output,capture=capture,
        expected_envelope_sha256=record['envelope_sha256'],opt_in=True,policy=record['policy'])
    if result['policy']['assessment']!='eligible_offline':
        raise PermissionError('authenticated shared policy no longer eligible')
    return dict(result, envelope_authenticated=True,authentication_domain=DOMAIN,
                native_execution_authorized=False)
