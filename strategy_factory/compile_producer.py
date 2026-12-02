"""One compilation pilot: trusted local producer and independent authenticated ledger.

Candidate input is data validated by the generator, never host Python. The trusted
Windows user, reviewed producer, Windows/DPAPI and MetaEditor are the trust base.
Same-user arbitrary code execution, admin/kernel compromise and compiler exploits
are outside this local model. No generic production admission is provided.
"""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import time
import uuid

from .analysis import read_artifact, write_artifact
from .batch_manifest import fingerprint
from .compile_capture import _reference
from .compile_policy import assess_code1
from .compile_receipt import validate_compile_receipt
from .local_tester import DATA, InstallationLock
from .local_process import read_text
from .validate_package import validate_package, _file, _unredirected

ROOT=Path(__file__).resolve().parents[1]
SCOPE='sf-o10-authenticated-producer-pilot-1'
CANDIDATE='g1_7c8b8c987b584dbb'
QUARANTINE=Path(str(DATA))/'MQL5/Experts/MT5StrategyFactory/SFO10Pilot'
TRUST=Path('C:/Users/User/AppData/Local/MT5StrategyFactory/CompilePilotTrustV1')
EDITOR=ROOT/'infra/mt5-factory/MetaEditor64.exe'
LOCK=ROOT/'runs/.sf_local_tester.lock'
DEPENDENCIES=('Trade/Trade.mqh','Object.mqh','StdLibErr.mqh','Trade/OrderInfo.mqh',
              'Trade/HistoryOrderInfo.mqh','Trade/PositionInfo.mqh','Trade/DealInfo.mqh')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def code_scope():
    return dict(policy_version='sf-o10-code1-offline-1',
        policy_sha256=fingerprint(read_artifact(ROOT/'config/tester/sf_o10.compile_policy.offline.json')),
        policy_code_sha256=sha(ROOT/'strategy_factory/compile_policy.py'),
        producer_code_sha256=sha(Path(__file__)))


def _ps(command):
    r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],
        capture_output=True,text=True,timeout=15,creationflags=subprocess.CREATE_NO_WINDOW)
    if r.returncode:raise PermissionError('trusted_windows_operation_failed')
    return r.stdout.strip()


def _acl(root, *, create=False):
    _unredirected(root)
    # The native root is constant, never supplied by candidate input.
    if root!=TRUST:raise PermissionError('unreviewed_trust_root')
    script="$p='C:\\Users\\User\\AppData\\Local\\MT5StrategyFactory\\CompilePilotTrustV1'; $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User; "
    if create:
        script+="$acl=New-Object Security.AccessControl.DirectorySecurity; $acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false); foreach($s in @($sid.Value,'S-1-5-18')) { $rule=New-Object Security.AccessControl.FileSystemAccessRule([Security.Principal.SecurityIdentifier]::new($s),'FullControl','ContainerInherit,ObjectInherit','None','Allow'); $acl.AddAccessRule($rule) }; Set-Acl -LiteralPath $p -AclObject $acl; "
    script+="$a=Get-Acl -LiteralPath $p; if(!$a.AreAccessRulesProtected){throw 'inheritance'}; $rules=$a.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]); if($rules.Count -ne 2){throw 'rules'}; foreach($r in $rules){if($r.IdentityReference.Value -notin @($sid.Value,'S-1-5-18') -or $r.AccessControlType -ne 'Allow' -or $r.FileSystemRights -ne 'FullControl'){throw 'access'}}; 'verified'"
    if _ps(script)!='verified':raise PermissionError('trust_acl_not_verified')


def _dpapi(data, *, decrypt=False):
    class Blob(ctypes.Structure):
        _fields_=[('size',wintypes.DWORD),('data',ctypes.POINTER(ctypes.c_ubyte))]
    buf=(ctypes.c_ubyte*len(data)).from_buffer_copy(data);source=Blob(len(data),buf);result=Blob()
    api=ctypes.WinDLL('Crypt32',use_last_error=True)
    name='CryptUnprotectData' if decrypt else 'CryptProtectData'
    fn=getattr(api,name)
    fn.argtypes=[ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(Blob)]
    fn.restype=wintypes.BOOL
    if not fn(ctypes.byref(source),None,None,None,None,1,ctypes.byref(result)):
        raise PermissionError('dpapi_operation_failed')
    try:return ctypes.string_at(result.data,result.size)
    finally:
        ctypes.memset(buf,0,len(data));ctypes.memset(result.data,0,result.size)
        free=ctypes.WinDLL('Kernel32').LocalFree;free.argtypes=[ctypes.c_void_p];free.restype=ctypes.c_void_p
        free(result.data)


class PilotTrust:
    def __init__(self,root,key,*,native=False):
        self.root=Path(root);self._key=key;self.native=native
        _unredirected(self.root)
        with self.db() as db:
            db.execute('CREATE TABLE IF NOT EXISTS pilot(scope TEXT PRIMARY KEY,state TEXT NOT NULL,nonce TEXT NOT NULL,payload TEXT,signature TEXT,run_id TEXT,experiment TEXT,dispatched INTEGER NOT NULL DEFAULT 0)')
            db.execute('CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,scope TEXT,action TEXT,time_ns INTEGER)')

    @classmethod
    def native_store(cls,*,create=False):
        if os.name!='nt':raise PermissionError('windows_trust_required')
        if create:
            TRUST.mkdir(parents=True,exist_ok=False);_acl(TRUST,create=True)
            key=secrets.token_bytes(32)
            with (TRUST/'key.dpapi').open('xb') as f:f.write(_dpapi(key))
        _acl(TRUST)
        _unredirected(TRUST/'key.dpapi')
        key=_dpapi(_file(TRUST,'key.dpapi'),decrypt=True)
        if len(key)!=32:raise PermissionError('invalid_trust_key')
        return cls(TRUST,key,native=True)

    @contextmanager
    def db(self):
        _unredirected(self.root/'ledger.sqlite')
        if (self.root/'ledger.sqlite').exists() and (self.root/'ledger.sqlite').stat().st_nlink!=1:
            raise PermissionError('hardlinked_trust_ledger')
        db=sqlite3.connect(self.root/'ledger.sqlite',timeout=5)
        try:
            db.execute('PRAGMA synchronous=FULL');db.execute('BEGIN IMMEDIATE')
            yield db;db.commit()
        except BaseException:db.rollback();raise
        finally:db.close()

    def reserve(self,intent):
        with self.db() as db:
            # One fixed pilot scope, durable before a process can start.
            db.execute('INSERT INTO pilot(scope,state,nonce,payload) VALUES(?,?,?,?)',
                (SCOPE,'reserved',intent['invocation_id'],json.dumps(intent,sort_keys=True)))
            db.execute('INSERT INTO events(scope,action,time_ns) VALUES(?,?,?)',(SCOPE,'compile_reserved',time.time_ns()))

    def publish(self,payload):
        with self.db() as db:
            row=db.execute('SELECT state,nonce,payload FROM pilot WHERE scope=?',(SCOPE,)).fetchone()
            if not row or row[:2]!=('reserved',payload['capture']['invocation_id']):raise PermissionError('producer_reservation_mismatch')
            intent=json.loads(row[2])
            if (intent['candidate_id']!=payload['capture']['candidate_id'] or
                    intent['package_manifest_sha256']!=payload['capture']['package_manifest_sha256'] or
                    intent['code_scope']!=payload['code_scope']):
                raise PermissionError('producer_intent_scope_changed')
            signature=hmac.new(self._key,fingerprint(payload).encode(),hashlib.sha256).hexdigest()
            db.execute('UPDATE pilot SET state=?,payload=?,signature=? WHERE scope=?',('issued',json.dumps(payload,sort_keys=True),signature,SCOPE))
            db.execute('INSERT INTO events(scope,action,time_ns) VALUES(?,?,?)',(SCOPE,'authenticated_capture_issued',time.time_ns()))
        return dict(scope=SCOPE,payload_sha256=fingerprint(payload),signature=signature)

    def authenticated(self,attestation):
        with self.db() as db:
            row=db.execute('SELECT state,payload,signature FROM pilot WHERE scope=?',(SCOPE,)).fetchone()
        if not row or row[0]!='issued':raise PermissionError('no_issued_producer_capture')
        payload=json.loads(row[1]);expected=hmac.new(self._key,fingerprint(payload).encode(),hashlib.sha256).hexdigest()
        if (not hmac.compare_digest(expected,row[2]) or attestation!=dict(scope=SCOPE,payload_sha256=fingerprint(payload),signature=expected)):
            raise PermissionError('producer_authentication_failed')
        if payload['native'] is not self.native or payload['code_scope']!=code_scope():raise PermissionError('producer_policy_scope_changed')
        return payload

    def bind(self,attestation,document):
        from .research.experiment_batch import validate_experiment
        from .research.experiment_financial import task_identity
        p=self.authenticated(attestation);plan=validate_experiment(document);m=plan['manifest']
        if len(m['runs'])!=1 or m['budget']['max_backtests']!=1 or m['budget']['max_attempts_per_test']!=1:
            raise PermissionError('pilot_single_backtest_only')
        identity=task_identity(plan,m['runs'][0]['run_id']);binding=identity['binding']
        if (binding['receipt_sha256']!=p['capture']['receipt_sha256'] or binding['candidate_id']!=CANDIDATE or
                identity['parameters']!=p['scenario'] or binding['candidate_manifest_sha256']!=p['capture']['package_manifest_sha256'] or
                identity['strategy']['ea']['compiled_sha256']!=p['capture']['ex5_sha256']):
            raise PermissionError('pilot_task_scope_mismatch')
        rid='local_'+fingerprint(identity)[:32]
        with self.db() as db:
            if db.execute('SELECT run_id FROM pilot WHERE scope=?',(SCOPE,)).fetchone()[0] is not None:
                raise PermissionError('pilot_already_bound_no_replay')
            db.execute('UPDATE pilot SET run_id=?,experiment=? WHERE scope=?',(rid,fingerprint(plan),SCOPE))
        return rid

    def check_run(self,attestation,profile,run_id,*,consume=False):
        p=self.authenticated(attestation)
        if not self.native:raise PermissionError('synthetic_trust_cannot_admit_native')
        if (profile['receipt_sha256']!=p['capture']['receipt_sha256'] or profile['candidate']['candidate_id']!=CANDIDATE or
                profile['ex5']['sha256']!=p['capture']['ex5_sha256'] or profile['compiled_path']!=p['compiled_path'] or
                profile['package_manifest_sha256']!=p['capture']['package_manifest_sha256'] or
                profile['source_sha256']!=p['capture']['source_before'] or
                {k:v for k,v in profile['scenario'].items() if k!='spread'}!=p['scenario']):
            raise PermissionError('pilot_profile_changed')
        # Recompute byte validation + offline assessment. No mutable policy verdict is trusted.
        verdict=assess_code1(p['package'],p['receipt'],p['capture'],expected_capture_sha256=fingerprint(p['capture']),opt_in=True)
        if verdict['assessment']!='eligible_offline':raise PermissionError('authenticated_policy_rejected')
        with self.db() as db:
            row=db.execute('SELECT run_id,dispatched FROM pilot WHERE scope=?',(SCOPE,)).fetchone()
            if row[0]!=run_id:raise PermissionError('pilot_run_scope_changed')
            if consume:
                if row[1]:raise PermissionError('pilot_dispatch_already_consumed')
                db.execute('UPDATE pilot SET dispatched=1 WHERE scope=?',(SCOPE,))
                db.execute('INSERT INTO events(scope,action,time_ns) VALUES(?,?,?)',(SCOPE,'backtest_dispatch_consumed',time.time_ns()))
        return verdict


class NativeCompiler:
    simulated=False
    def inspect(self):
        expected=read_artifact(ROOT/'config/tester/sf_o10.compile_policy.offline.json')['approved_compilers'][0]
        if sha(EDITOR)!=expected['sha256']:raise PermissionError('compiler_hash_divergence')
        result=_ps("$p='C:\\estrategia\\infra\\mt5-factory\\MetaEditor64.exe'; [pscustomobject]@{version=(Get-Item -LiteralPath $p).VersionInfo.FileVersion; signature=(Get-AuthenticodeSignature -LiteralPath $p).Status.ToString(); busy=@(Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^(terminal64|metaeditor64|metatester64)\.exe$' -and (!$_.ExecutablePath -or $_.ExecutablePath -like 'C:\\estrategia\\infra\\mt5-factory\\*') }).Count} | ConvertTo-Json -Compress")
        r=json.loads(result)
        if r['signature']!='Valid' or r['version']!='5.0.0.6363' or r['busy']:
            raise PermissionError('compiler_identity_or_process_state_not_verified')
        if read_text(Path(str(DATA))/'origin.txt').strip().casefold()!=str(ROOT/'infra/mt5-factory').casefold():
            raise PermissionError('compiler_data_origin_changed')
        import tomllib,configparser
        if any(x['enabled'] for x in __import__('tomllib').loads((ROOT/'.codex/config.toml').read_text())['mcp_servers'].values()):raise PermissionError('MCP_enabled')
        c=configparser.ConfigParser(interpolation=None);c.read_string(read_text(Path(str(DATA))/'config/assistant.ini'))
        if any(c.get(s,'Enable')!='0' for s in ('MCP.MetaTrader','MCP.MetaEditor')):raise PermissionError('MCP_enabled')
        return expected

    def invoke(self,directory,source,timeout):
        self.process=subprocess.Popen([str(EDITOR),'/compile:'+str(source),'/log:'+str(directory/'compile.log')],
            creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return self.process.wait(timeout=timeout)


def produce_compilation(package, *, trust, backend, output=None):
    """Trusted producer constructs evidence; never signs caller-supplied capture claims."""
    native=type(backend) is NativeCompiler
    if not native and getattr(backend,'simulated',None) is not True:raise PermissionError('unreviewed_compiler_backend')
    if native and (type(trust) is not PilotTrust or not trust.native or trust.root!=TRUST):raise PermissionError('native_trust_store_required')
    valid=validate_package(package)
    if valid['candidate']['candidate_id']!=CANDIDATE:raise PermissionError('pilot_candidate_only')
    scenario={k:v for k,v in valid['scenario'].items() if k!='spread'}
    from .prepare_profile import _BINDING
    if scenario!={k:v for k,v in _BINDING['scenario'].items() if k!='spread'}:raise PermissionError('pilot_scenario_only')
    guard=InstallationLock(LOCK) if native else None
    if guard and (not guard.enter_guard() or LOCK.exists()):
        guard.close();raise PermissionError('dedicated_installation_reserved_or_busy')
    try:
        compiler=backend.inspect()
        invocation=uuid.uuid4().hex
        directory=QUARANTINE/('Compile_'+invocation) if native else Path(output)/('Compile_'+invocation)
        _unredirected(directory)
        trust.reserve(dict(invocation_id=invocation,candidate_id=CANDIDATE,package_manifest_sha256=valid['manifest_sha256'],code_scope=code_scope()))
        directory.mkdir(parents=True,exist_ok=False)
        if shutil.disk_usage(directory).free < 1024**3:raise PermissionError('compile_disk_budget')
        source=directory/valid['candidate']['source_file'];source.write_bytes(_file(Path(package),source.name))
        include=Path(str(DATA))/'MQL5/Include' if native else backend.include_root
        editor=EDITOR if native else backend.editor
        (directory/'compiler.snapshot').write_bytes(editor.read_bytes())
        dependencies=[]
        for i,name in enumerate(DEPENDENCIES):
            path=directory/f'dependency_{i:02}.snapshot';path.write_bytes((include/name).read_bytes())
            dependencies.append(dict(name=name,artifact=_reference(directory,path.name)))
        before_source=sha(source);before_compiler=sha(editor)
        if before_source!=valid['candidate']['source_sha256'] or before_compiler!=compiler['sha256']:raise ValueError('staged_inputs_changed')
        if (directory/'compile.log').exists() or source.with_suffix('.ex5').exists():raise ValueError('old_output_present')
        started=time.time_ns();code=backend.invoke(directory,source,60)
        after=backend.inspect()
        if compiler!=after or sha(editor)!=before_compiler or sha(source)!=before_source:raise ValueError('compiler_or_source_changed')
        for item in dependencies:
            if sha(include/item['name'])!=item['artifact']['sha256']:raise ValueError('dependency_changed')
        if validate_package(package)!=valid:raise ValueError('package_changed')
        log=directory/'compile.log';ex5=source.with_suffix('.ex5')
        if (any(p.stat().st_size>32*1024**2 for p in (log,ex5)) or
                sum(p.stat().st_size for p in directory.iterdir() if p.is_file())>128*1024**2):
            raise ValueError('compile_artifact_budget')
        receipt=dict(schema_version='1.0',artifact_type='offline_compilation_receipt',package_manifest_sha256=valid['manifest_sha256'],candidate=valid['candidate'],expected_source_path=str(source),source=_reference(directory,source.name),compiler=dict(name=compiler['name'],version=compiler['version'],executable=_reference(directory,'compiler.snapshot')),dependencies=dependencies,exit_code=code,log=_reference(directory,log.name),ex5=_reference(directory,ex5.name))
        write_artifact(directory/'receipt.json',receipt)
        v=validate_compile_receipt(package,directory/'receipt.json')
        capture=dict(schema_version='compilation-invocation-1',invocation_id=invocation,evidence_kind='observed' if native else 'synthetic',receipt_sha256=v['receipt_sha256'],candidate_id=CANDIDATE,package_manifest_sha256=valid['manifest_sha256'],expected_source_path=str(source),compiler=compiler,source_before=before_source,source_after=sha(source),dependencies_before=dependencies,dependencies_after=dependencies,compiler_before=before_compiler,compiler_after=sha(editor),log_sha256=sha(log),ex5_sha256=sha(ex5),exit_code=code,launch_count=1,directory_created_exclusively=True,log_absent_before=True,ex5_absent_before=True,process_terminated=True,timed_out=False,started_ns=started,finished_ns=time.time_ns(),ex5_mtime_ns=ex5.stat().st_mtime_ns,log_mtime_ns=log.stat().st_mtime_ns,include_root=str(include),timeout_seconds=60,log_complete=True,log_size_bytes=log.stat().st_size)
        verdict=assess_code1(package,directory/'receipt.json',capture,expected_capture_sha256=fingerprint(capture),opt_in=True,policy=None if native else backend.policy)
        if verdict['assessment']!='eligible_offline':raise ValueError('producer_output_rejected_by_policy:'+','.join(verdict['reasons']))
        payload=dict(scope=SCOPE,native=native,code_scope=code_scope(),package=str(Path(package).absolute()),receipt=str(directory/'receipt.json'),compiled_path=str(ex5),scenario=scenario,capture=capture,assessment=verdict,
            process_result=dict(pid=backend.process.pid if native else None,exit_code=code,terminated=True,
                command_sha256=fingerprint([str(editor),'/compile:'+str(source),'/log:'+str(log)])))
        attestation=trust.publish(payload)
        write_artifact(directory/'producer_capture.json',capture);write_artifact(directory/'producer_attestation.json',attestation)
        return dict(receipt=str(directory/'receipt.json'),capture=capture,attestation=attestation,assessment=verdict)
    except BaseException as error:
        with trust.db() as db:
            # Never clear consumption or automatically recover a failed compile.
            db.execute('INSERT INTO events(scope,action,time_ns) VALUES(?,?,?)',
                (SCOPE,'producer_stopped_'+type(error).__name__,time.time_ns()))
        raise
    finally:
        if guard:guard.close()


def verify_pilot_review(profile,run_id,decision,*,consume=False):
    if set(decision)!={'decision','attestation'} or decision['decision']!='accept_authenticated_pilot_policy':
        raise PermissionError('invalid_pilot_policy_decision')
    return PilotTrust.native_store().check_run(decision['attestation'],profile,run_id,consume=consume)
