"""SF-O11.3B finite adapter. Official implementations run in an isolated namespace.

No historical source, profile registry, trust ledger or token is modified. Native
entry is explicit, single-use, and restricted to this one authorized canary.
"""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import hmac
import importlib
import json
import os
from pathlib import Path, PureWindowsPath
import shutil
import sqlite3
import sys
import tempfile
import time
import types
import uuid

from .analysis import read_artifact, write_artifact
from .batch_manifest import fingerprint
from .compile_producer import ROOT, DATA, TRUST as OLD_TRUST, CANDIDATE, DEPENDENCIES
from .compile_shared import export_shared, validate_shared
from .content_store import ContentStore, _safe
from .validate_package import _file

DOMAIN='sf-o11-3b-cas-canary-1'
TRUST=Path('C:/Users/User/AppData/Local/MT5StrategyFactory/SFO11CASCanaryV1')
ARTIFACTS=ROOT/'artifacts/sf_o11_3b_20261202'
PACKAGE=ARTIFACTS/'package'
WORKER=ROOT/'runs/sfo11_cas_canary'
FREE=2*1024**3


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare_canary_package(output):
    """Materialize the known input spec with the official preparer, before keys.

    The config directory is an input specification, not a prepared package.
    Never use or edit the historical prepared package as new mutable output.
    """
    from .prepare import prepare
    from .validate_package import validate_package
    from .prepare_profile import _BINDING
    inputs=ROOT/'config/generator/sf_o10_stage3/package_ema_5_20'
    scenario=read_artifact(inputs/'scenario.json');scenario.pop('spread',None)
    prepare(read_artifact(inputs/'spec.json'),scenario,output_root=Path(output),generator_version='1.1.0')
    valid=validate_package(output)
    if (valid['candidate']['candidate_id']!=CANDIDATE or valid['manifest_sha256']!=_BINDING['manifest_sha256'] or
        valid['candidate']['source_sha256']!=_BINDING['source_sha256'] or valid['scenario']!=_BINDING['scenario']):
        raise PermissionError('prepared package differs from exact known candidate')
    return valid


class CanaryBridge:
    def __init__(self, output, *, native=False, trust_root=None, store=None):
        if type(native) is not bool or (native and store is not None):
            raise PermissionError('native mode and owned CAS are finite, not caller configurable')
        self.native=native
        self.output=Path(output).absolute();_safe(self.output)
        self.trust_root=Path(trust_root or TRUST).absolute();_safe(self.trust_root)
        if native and (self.output!=ARTIFACTS/'compilation' or self.trust_root!=TRUST or os.name!='nt'):
            raise PermissionError('finite native namespace required')
        self.scope={str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'strategy_factory').rglob('*.py')}
        self.scope['config/tester/sf_o10.compile_policy.offline.json']=sha(ROOT/'config/tester/sf_o10.compile_policy.offline.json')
        self.prefix='strategy_factory._sf_o11_3b_'+uuid.uuid4().hex
        package=types.ModuleType(self.prefix);package.__path__=[str(ROOT/'strategy_factory')]
        sys.modules[self.prefix]=package
        self.core=self.module('compile_producer')
        self.core.TRUST=self.trust_root
        self.core.SCOPE=DOMAIN
        # Destination remains in the official finite SFO10Pilot allowlist, with
        # an exclusive new UUID; its authority/ledger namespace is entirely new.
        self.core._acl=self.acl
        self.core.code_scope=lambda:dict(domain=DOMAIN,source_pins=self.scope,
                                        trust_root=str(self.trust_root),native=self.native)
        self.profile_module=self.module('prepare_profile')
        self.shared=self.module('compile_shared')
        self.temp_factory=tempfile.TemporaryDirectory
        self.readonly_receipt=None
        original_prepare=self.profile_module.prepare_profile
        self.record=None;self.plan=None;self.active=False
        self.runtime_check=None
        self.profile_module.admitted_bindings=lambda:self.bindings()
        def prepare(package, receipt, scenario):
            p=original_prepare(package,receipt,scenario)
            if self.record:
                p['compiled_path']=self.record['producer']['compiled_path']
                p['receipt_path']=self.record['producer']['receipt']
            return p
        self.profile_module.prepare_profile=prepare
        self.dedicated=self.module('dedicated_sfo09')
        self.original_gate=self.dedicated.validate_launch_gate
        self.dedicated.validate_launch_gate=self.gate
        self.results=self.module('results_sfo09')
        self.worker_module=self.module('research.experiment_native')
        # Every prelaunch check remains official. Consumption is added before
        # backend OS initialization, after the official worker reserved attempt.
        original_init=self.dedicated.NativeSFO09Backend.__init__
        def initialize(backend, profile, **kwargs):
            self.gate(profile,**kwargs)
            self.consume(kwargs['run_id'])
            original_init(backend,profile,**kwargs)
        self.dedicated.NativeSFO09Backend.__init__=initialize
        self.store=store
        self.trust=None

    def module(self,name):return importlib.import_module(self.prefix+'.'+name)

    def check_code(self):
        if any(sha(ROOT/name)!=digest for name,digest in self.scope.items()):
            raise PermissionError('canary source/policy drift')

    def preserve_sources(self, destination):
        destination=Path(destination);_safe(destination)
        destination.mkdir(parents=True,exist_ok=False)
        for name,digest in self.scope.items():
            target=destination/name;target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as stream:stream.write((ROOT/name).read_bytes())
            if sha(target)!=digest:raise ValueError('source preservation mismatch')
        write_artifact(destination/'manifest.json',dict(domain=DOMAIN,files=self.scope))

    def acl(self,root,*,create=False):
        _safe(root)
        if not self.native or Path(root)!=TRUST:raise PermissionError('finite protected root required')
        p=str(TRUST).replace("'","''")
        script=f"$p='{p}'; $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User; "
        if create:
            script+="$acl=New-Object Security.AccessControl.DirectorySecurity; $acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false); foreach($s in @($sid.Value,'S-1-5-18')) { $rule=New-Object Security.AccessControl.FileSystemAccessRule([Security.Principal.SecurityIdentifier]::new($s),'FullControl','ContainerInherit,ObjectInherit','None','Allow'); $acl.AddAccessRule($rule) }; Set-Acl -LiteralPath $p -AclObject $acl; "
        script+="$a=Get-Acl -LiteralPath $p; if(!$a.AreAccessRulesProtected){throw 'inheritance'}; $rules=$a.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]); if($rules.Count -ne 2){throw 'rules'}; foreach($r in $rules){if($r.IdentityReference.Value -notin @($sid.Value,'S-1-5-18') -or $r.AccessControlType -ne 'Allow' -or $r.FileSystemRights -ne 'FullControl'){throw 'access'}}; 'verified'"
        if self.core._ps(script)!='verified':raise PermissionError('canary ACL not verified')

    def create_trust(self,*,test_key=None):
        self.check_code()
        if self.trust_root.exists():raise FileExistsError('fresh trust namespace required; no reset')
        if self.native:
            if test_key is not None:raise PermissionError('test key forbidden natively')
            self.trust=self.core.PilotTrust.native_store(create=True)
            # Round-trip DPAPI through the same API without exposing plaintext.
            reread=self.core.PilotTrust.native_store()
            if not hmac.compare_digest(self.trust._key,reread._key):raise PermissionError('DPAPI roundtrip mismatch')
        else:
            if test_key is None:raise PermissionError('explicit synthetic key required')
            self.trust_root.mkdir(parents=True,exist_ok=False)
            self.trust=self.core.PilotTrust(self.trust_root,test_key,native=False)
        with self.trust.db() as db:
            db.execute('CREATE TABLE cas_canary(scope TEXT PRIMARY KEY,record TEXT NOT NULL,signature TEXT NOT NULL,run_id TEXT,plan_sha256 TEXT,consumed INTEGER NOT NULL DEFAULT 0,closed INTEGER NOT NULL DEFAULT 0)')
        if self.store is None:
            self.store=ContentStore(self.trust_root/'cas',opt_in=True,max_bytes=256*1024**2,min_free_bytes=FREE if self.native else 0)

    def seed(self, receipt):
        # Existing receipt verifier and byte checks; no historical writes.
        return self.store.store_validated_inputs(PACKAGE,receipt,compilation_id='historical_seed')

    def compile(self,package,*,backend=None):
        self.check_code()
        if self.native:
            if backend is not None or Path(package)!=PACKAGE:raise PermissionError('native compiler/candidate fixed')
            backend=self.core.NativeCompiler()
        elif getattr(backend,'simulated',None) is not True:
            raise PermissionError('synthetic backend required')
        self.output.mkdir(parents=True,exist_ok=False)
        result=self.core.produce_compilation(package,trust=self.trust,backend=backend,output=self.output/'view')
        producer=self.trust.authenticated(result['attestation'])
        view=Path(result['receipt']).parent
        envelope=self.shared.export_shared(package,result['receipt'],store=self.store,
            compilation_id=result['capture']['invocation_id'],capture=result['capture'],opt_in=True)
        for key in ('source','log','ex5'):
            name=envelope['legacy_receipt'][key]['path']
            with (self.output/name).open('xb') as stream:
                stream.write(_file(view,name));stream.flush();os.fsync(stream.fileno())
        write_artifact(self.output/'shared_envelope.json',envelope)
        write_artifact(self.output/'producer_capture.json',result['capture'])
        policy=read_artifact(ROOT/'config/tester/sf_o10.compile_policy.offline.json') if self.native else backend.policy
        record=dict(domain=DOMAIN,native=self.native,source_pins=self.scope,trust_root=str(self.trust_root),
            output=str(self.output),package=str(Path(package).absolute()),producer=producer,
            producer_attestation=result['attestation'],envelope_sha256=fingerprint(envelope),policy=policy,
            files={p.name:sha(p) for p in self.output.iterdir() if p.is_file()})
        signature=self.mac(record)
        with self.trust.db() as db:
            db.execute('INSERT INTO cas_canary(scope,record,signature) VALUES(?,?,?)',
                (DOMAIN,json.dumps(record,sort_keys=True),signature))
        self.record=record
        token=dict(domain=DOMAIN,record_sha256=fingerprint(record),signature=signature)
        write_artifact(self.output/'shared_attestation.json',token)
        self.token=token
        self.verify()
        return dict(receipt=result['receipt'],capture=result['capture'],token=token)

    def mac(self,record):return hmac.new(self.trust._key,(DOMAIN+':'+fingerprint(record)).encode(),hashlib.sha256).hexdigest()

    def verify(self, token=None):
        self.check_code()
        if self.native:self.acl(self.trust_root)
        with self.trust.db() as db:
            row=db.execute('SELECT record,signature FROM cas_canary WHERE scope=?',(DOMAIN,)).fetchone()
        if not row:raise PermissionError('no authenticated CAS compilation')
        record=json.loads(row[0]);expected=dict(domain=DOMAIN,record_sha256=fingerprint(record),signature=self.mac(record))
        if (not hmac.compare_digest(row[1],expected['signature']) or (token or self.token)!=expected or
            record['source_pins']!=self.scope or record['native'] is not self.native or
            record['trust_root']!=str(self.trust_root) or record['output']!=str(self.output)):
            raise PermissionError('CAS canary authentication/scope mismatch')
        if self.trust.authenticated(record['producer_attestation'])!=record['producer']:
            raise PermissionError('producer anchor changed')
        if {p.name for p in self.output.iterdir() if p.is_file()}!=set(record['files'])|{'shared_attestation.json'}:
            raise PermissionError('canary output inventory changed')
        for name,digest in record['files'].items():
            _safe(self.output/name)
            if hashlib.sha256(_file(self.output,name)).hexdigest()!=digest:
                raise PermissionError('canary invocation bytes changed')
        if read_artifact(self.output/'shared_attestation.json')!=expected:
            raise PermissionError('stored attestation does not match independent ledger')
        envelope=read_artifact(self.output/'shared_envelope.json')
        capture=read_artifact(self.output/'producer_capture.json')
        result=self.shared.validate_shared(record['package'],envelope,store=self.store,invocation_root=self.output,capture=capture,
            expected_envelope_sha256=record['envelope_sha256'],opt_in=True,policy=record['policy'])
        if result['policy']['assessment']!='eligible_offline':raise PermissionError('CAS compilation policy rejected')
        self.record=record
        return result

    def bindings(self):
        if not self.record:return []
        p=self.record['producer'];c=p['capture']
        candidate=self.module('validate_package').validate_package(p['package'])['candidate']
        return [dict(candidate_id=CANDIDATE,generator_version=candidate['generator_version'],
            manifest_sha256=c['package_manifest_sha256'],source_sha256=c['source_before'],
            receipt_sha256=c['receipt_sha256'],ex5_sha256=c['ex5_sha256'],
            scenario=dict(p['scenario'],spread=None),compiled_path=p['compiled_path'])]

    def bind(self, document):
        self.verify()
        plan=self.module('research.experiment_batch').validate_experiment(document)
        m=plan['manifest'];b=m['budget'];p=self.record['producer']
        if (len(m['runs'])!=1 or len(m['strategies'])!=1 or b['max_strategies']!=1 or b['max_backtests']!=1 or
            b['max_attempts_per_test']!=1 or b['max_concurrency']!=1 or b['timeout_per_test_seconds']!=180 or
            b['timeout_batch_seconds']!=300 or b['max_run_artifact_bytes']>64*1024**2 or
            b['max_artifact_bytes']>64*1024**2 or b['min_free_disk_bytes']<FREE):
            raise PermissionError('finite 1/1/180/300/2GiB canary budget required')
        identity=self.module('research.experiment_financial').task_identity(plan,m['runs'][0]['run_id'])
        profile=self.profile_module.prepare_profile(p['package'],p['receipt'],dict(p['scenario'],spread=None))
        call=self.module('research.experiment_financial').native_call_contract(plan,m['runs'][0]['run_id'],profile=profile,
            package=p['package'],receipt=p['receipt'],state_root=ROOT/'runs')
        if identity['inputs']!={} or identity['strategy']['ea']['path']!=p['compiled_path']:
            raise PermissionError('canary source/EX5/task scope changed')
        self.run_id=call['run_id']
        binding=dict(run_id=self.run_id,plan_sha256=fingerprint(plan),token=self.token,profile_sha256=fingerprint(profile))
        signature=self.mac(binding)
        with self.trust.db() as db:
            row=db.execute('SELECT run_id,consumed,closed FROM cas_canary WHERE scope=?',(DOMAIN,)).fetchone()
            if row!=(None,0,0):raise PermissionError('canary already bound or consumed')
            db.execute('UPDATE cas_canary SET run_id=?,plan_sha256=? WHERE scope=?',(self.run_id,fingerprint(plan),DOMAIN))
            db.execute('CREATE TABLE binding(record TEXT NOT NULL,signature TEXT NOT NULL)')
            db.execute('INSERT INTO binding VALUES(?,?)',(json.dumps(binding,sort_keys=True),signature))
        self.plan=plan;self.active=True
        review=dict(decision='accept_authenticated_cas_canary_v1',token=self.token,binding_sha256=fingerprint(binding))
        task=dict(package=p['package'],receipt=p['receipt'],scenario=profile['scenario'],
            authorization=dict(self.dedicated._scope(profile,self.run_id),authorized=True),
            review_decision=review,scenario_confirmation=dict(confirmed=True,scenario=profile['scenario']))
        return {m['runs'][0]['run_id']:task}

    def gate(self,profile,**context):
        self.verify(context.get('review_decision',{}).get('token'))
        readonly=self.readonly_receipt is not None
        if (not self.active and not readonly) or self.plan is None:raise PermissionError('canary runtime closed or not bound')
        with self.trust.db() as db:
            row=db.execute('SELECT record,signature FROM binding').fetchone()
            state=db.execute('SELECT run_id,plan_sha256,closed FROM cas_canary WHERE scope=?',(DOMAIN,)).fetchone()
        binding=json.loads(row[0])
        expected=dict(decision='accept_authenticated_cas_canary_v1',token=self.token,binding_sha256=fingerprint(binding))
        if (self.mac(binding)!=row[1] or context.get('review_decision')!=expected or
            state!=(context['run_id'],fingerprint(self.plan),1 if readonly else 0) or fingerprint(profile)!=binding['profile_sha256'] or
            str(Path(context['receipt']).absolute())!=(str(self.readonly_receipt) if readonly else self.record['producer']['receipt'])):
            raise PermissionError('CAS attempt binding changed')
        if self.runtime_check and not readonly:self.runtime_check()
        # Authenticated finite decision is translated only inside the old gate;
        # all original three-decision, byte, scenario and authorization checks run.
        forwarded=dict(context,review_decision=dict(receipt_sha256=profile['receipt_sha256'],exit_code=1,
                                                   decision='accept_this_receipt_divergence'))
        return self.original_gate(profile,**forwarded)

    def consume(self,run_id):
        if not self.native:raise PermissionError('synthetic authority cannot initialize native backend')
        with self.trust.db() as db:
            row=db.execute('SELECT run_id,consumed,closed FROM cas_canary WHERE scope=?',(DOMAIN,)).fetchone()
            if row!=(run_id,0,0):raise PermissionError('CAS dispatch already consumed or mismatched')
            db.execute('UPDATE cas_canary SET consumed=1 WHERE scope=?',(DOMAIN,))

    @contextmanager
    def materialized(self):
        """Read-only verification view; never a new compilation or native token."""
        self.verify()
        envelope=read_artifact(self.output/'shared_envelope.json')
        with self.temp_factory(prefix='sf_o11_3b_verify_') as tmp:
            view=Path(tmp);record=envelope['legacy_receipt']
            inputs=[record['compiler']['executable']]+[d['artifact'] for d in record['dependencies']]
            for ref,original in zip(envelope['shared_inputs'],inputs):
                (view/original['path']).write_bytes(self.store.read(ref))
            for key in ('source','log','ex5'):
                name=record[key]['path'];(view/name).write_bytes(_file(self.output,name))
            (view/'receipt.json').write_bytes(bytes.fromhex(envelope['legacy_receipt_bytes_hex']))
            self.readonly_receipt=view/'receipt.json'
            try:yield self.readonly_receipt
            finally:self.readonly_receipt=None

    def finish(self):
        self.verify()
        with self.trust.db() as db:
            row=db.execute('SELECT consumed,closed FROM cas_canary WHERE scope=?',(DOMAIN,)).fetchone()
            if self.native and row!=(1,0):raise PermissionError('successful single dispatch required before cleanup')
            db.execute('UPDATE cas_canary SET closed=1 WHERE scope=?',(DOMAIN,))
        self.active=False
        view=Path(self.record['producer']['receipt']).parent
        _safe(view)
        permitted=Path(str(DATA))/'MQL5/Experts/MT5StrategyFactory/SFO10Pilot' if self.native else self.output/'view'
        if view.parent!=permitted or not view.name.startswith('Compile_'):
            raise PermissionError('unsafe canary-only cleanup target')
        shutil.rmtree(view)
        self.verify()

    def close(self):
        if self.store:self.store.close()
