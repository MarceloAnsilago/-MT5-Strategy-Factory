"""Explicit, finite SF-O11.3B orchestration; no import-time native operation."""
from contextlib import contextmanager
from datetime import datetime
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import types

from .analysis import read_artifact, write_artifact, compare_runs
from .batch_manifest import fingerprint
from .cas_native_canary import CanaryBridge,ARTIFACTS,TRUST,PACKAGE,WORKER,ROOT,DATA,FREE,DOMAIN,prepare_canary_package
from .content_store import _safe
from .content_store_benchmark import allocated_bytes


class Budget:
    def __init__(self):self.started=time.monotonic();self.phase=None;self.records=[]
    def check(self):
        elapsed=time.monotonic()-self.started
        if elapsed>900:raise TimeoutError('global 900 second canary budget')
        if self.phase and time.monotonic()-self.phase[1]>self.phase[2]:
            raise TimeoutError('phase budget: '+self.phase[0])
    @contextmanager
    def stage(self,name,seconds):
        self.phase=(name,time.monotonic(),seconds);self.check()
        try:yield
        finally:
            self.records.append(dict(name=name,limit_seconds=seconds,elapsed_seconds=time.monotonic()-self.phase[1]))
            self.check();self.phase=None


def files(roots):
    result={}
    for root in roots:
        root=Path(root);_safe(root)
        if not root.exists():continue
        for path in ([root] if root.is_file() else root.rglob('*')):
            _safe(path)
            if path.is_file():
                if path.stat().st_nlink!=1:raise ValueError('linked canary storage')
                result[str(path)]=(path.stat().st_size,allocated_bytes(path))
    return result


class Storage:
    def __init__(self,budget,roots,baseline):
        self.budget=budget;self.roots=roots;self.baseline=baseline;self.samples=[]
    def track_run(self,run_id):
        import re
        if not isinstance(run_id,str) or not re.fullmatch(r"local_[0-9a-f]{26}",run_id):
            raise ValueError("invalid tracked run identity")
        self.roots.extend([ROOT/"runs"/run_id, ROOT/"runs/receipts"/(run_id+".json")])

    def checkpoint(self,name):
        self.budget.check()
        current=files(self.roots)
        logical=sum(max(0,size-self.baseline.get(path,(0,0))[0]) for path,(size,physical) in current.items())
        physical=sum(max(0,physical-self.baseline.get(path,(0,0))[1]) for path,(size,physical) in current.items())
        if max(logical,physical)>512*1024**2:raise ValueError('512 MiB new stream budget')
        if shutil.disk_usage(ROOT).free<FREE:raise ValueError('2 GiB free reserve')
        self.samples.append(dict(name=name,new_logical_bytes=logical,new_allocated_bytes=physical))
        return self.samples[-1]


class ObservedTemporary:
    def __init__(self,root,storage,*,prefix='tmp',**kwargs):
        self.root=Path(root).resolve();self.storage=storage
        self.path=Path(tempfile.mkdtemp(prefix=prefix,dir=self.root)).resolve()
    def __enter__(self):return str(self.path)
    def __exit__(self,kind,value,tb):
        self.storage.checkpoint('verification_view_before_close')
        if kind is None:
            _safe(self.path)
            if self.path.parent!=self.root:raise ValueError('unsafe verification cleanup')
            shutil.rmtree(self.path)
        return False


def proof_age(backend):
    # Authentication remains the existing backend's responsibility. Extract only
    # its already-verified timestamp to budget the forthcoming timeout + margin.
    if not backend._demo():raise PermissionError('fresh verified demo required')
    login,server=backend._identity()
    logs=sorted((backend.data/'logs').glob('20*.log'),key=lambda p:p.stat().st_mtime)
    from .local_process import read_text
    lines=read_text(logs[-1]).splitlines()
    matches=[line for line in lines if "'"+login+"'" in line and 'authorized on MetaQuotes-Demo' in line]
    timestamp=datetime.strptime(logs[-1].stem+' '+matches[-1].split('\t',4)[2],'%Y%m%d %H:%M:%S.%f').timestamp()
    age=time.time()-timestamp
    if not 0<=age or age+300+60>900:raise PermissionError('demo TTL lacks worker 300+60 headroom')
    return age


def refresh_demo(bridge,output,budget):
    b=bridge.module('local_process').NativeLocalBackend(authorized=True,profile=bridge.module('local_profiles').SF_O08)
    if b._busy():raise PermissionError('dedicated terminal already active')
    identity=b._identity()
    if not identity[0].isdigit() or identity[0]=='0' or identity[1].casefold()!='metaquotes-demo':
        raise PermissionError('configured identity is not the dedicated demo')
    ini=output/'demo_startup.ini'
    with ini.open('x') as stream:
        stream.write('[Experts]\nEnabled=0\nAllowLiveTrading=0\nAllowDllImport=0\n[StartUp]\nSymbol=EURUSD\nPeriod=M5\nScript=\nExpert=\n')
    start=time.monotonic();startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    proc=subprocess.Popen([str(b.executable),'/config:'+str(ini)],cwd=b.installation,
        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,startupinfo=startup)
    normal=False
    try:
        while time.monotonic()-start<10 and proc.poll() is None:
            budget.check();time.sleep(.5)
    finally:
        try:
            if proc.poll() is None:
                cmd=f"$p=Get-Process -Id {proc.pid}; if($p.Path -ne 'C:\\estrategia\\infra\\mt5-factory\\terminal64.exe'){{throw 'identity'}}; $p.CloseMainWindow()"
                closed=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],
                    capture_output=True,text=True,timeout=15,creationflags=subprocess.CREATE_NO_WINDOW)
                normal=closed.returncode==0 and closed.stdout.strip()=='True'
                try:proc.wait(timeout=30)
                except subprocess.TimeoutExpired:raise TimeoutError('demo close timed out; no process kill or retry')
        finally:
            write_artifact(output/'demo_refresh_process.json',dict(purpose='demo_refresh_only',
                pid=proc.pid,EA_disabled=True,tester_started=False,normal_close_requested=normal,
                exit_code=proc.poll(),elapsed_seconds=time.monotonic()-start))
    age=proof_age(b)
    record=dict(purpose='demo_refresh_only',EA_disabled=True,tester_started=False,
        normal_close_requested=normal,exit_code=proc.poll(),busy_final=b._busy(),
        demo_identity_verified=True,proof_age_seconds=age,ttl_seconds=900,safety_margin_seconds=60,
        reserved_worker_envelope_seconds=300,
        elapsed_seconds=time.monotonic()-start)
    write_artifact(output/'demo_refresh.json',record)
    if record['exit_code']!=0 or record['busy_final']:raise PermissionError('demo refresh not quiescent')
    return b


def run():
    # Native entry is reachable only from the explicit CLI flag below.
    approval=read_artifact(ARTIFACTS/'preparation/offline_tests.json')
    bridge=CanaryBridge(ARTIFACTS/'compilation',native=True)
    if approval.get('passed') is not True or approval.get('source_pins')!=bridge.scope:
        raise PermissionError('offline acceptance absent or source drift; no native operation')
    if TRUST.exists() or WORKER.exists():raise FileExistsError('fresh finite namespace required, never reset')
    budget=Budget();result=dict(domain=DOMAIN,completed=False,native_compilations=0,backtests=0)
    storage=None
    try:
        with budget.stage('preflight_and_preparation',120):
            prepared=prepare_canary_package(PACKAGE)
            write_artifact(ARTIFACTS/'prepared_package.json',prepared)
            bridge.preserve_sources(ARTIFACTS/'verifiers')
            # Read-only native environment inspection before creating trust or
            # invoking MetaEditor. No terminal is opened at this stage.
            _safe(bridge.core.EDITOR)
            inspector=bridge.core.NativeCompiler();identity=inspector.inspect()
            base=bridge.module('local_process').NativeLocalBackend(authorized=True,profile=bridge.module('local_profiles').SF_O08)
            account=base._identity()
            if base._busy() or not account[0].isdigit() or account[0]=='0' or account[1].casefold()!='metaquotes-demo':
                raise PermissionError('dedicated demo configuration/process state invalid')
            native_limits=bridge.module('local_tester')
            if hashlib.sha256(base.executable.read_bytes()).hexdigest()!=native_limits.EXE_SHA256:
                raise PermissionError('dedicated terminal executable drift')
            build=int(base._powershell("(Get-Item -LiteralPath 'C:\\estrategia\\infra\\mt5-factory\\terminal64.exe').VersionInfo.FilePrivatePart"))
            if build!=native_limits.BUILD:raise PermissionError('dedicated terminal build drift')
            if any((base.data/'MQL5/Services').rglob('*.ex5')):raise PermissionError('startup services present')
            lock=bridge.module('local_tester').InstallationLock(bridge.core.LOCK)
            if bridge.core.LOCK.exists() or not lock.enter_guard():raise PermissionError('operational reservation busy')
            lock.close()
            agent=Path('C:/Users/User/AppData/Roaming/MetaQuotes/Tester')/DATA.name
            roots=[ARTIFACTS,TRUST,WORKER,Path(str(DATA)),agent]
            roots.append(ROOT/'infra/mt5-factory')
            baseline=files([Path(str(DATA)),agent,ROOT/'infra/mt5-factory'])
            storage=Storage(budget,roots,baseline)
            storage.roots.append(ROOT/"runs/receipts")
            storage.baseline.update(files([ROOT/"runs/receipts"]))
            bridge.create_trust()
            temporary=ARTIFACTS/'transient';temporary.mkdir()
            factory=lambda **kwargs:ObservedTemporary(temporary,storage,**kwargs)
            bridge.shared.tempfile=types.SimpleNamespace(TemporaryDirectory=factory)
            bridge.temp_factory=factory
            anchors=read_artifact(ROOT/'docs/SF_O11_STORAGE_VALIDATION.json')['historical_hashes']
            for path,digest in anchors.items():
                _safe(Path(path))
                if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:
                    raise PermissionError('historical evidence changed before native compilation')
            write_artifact(ARTIFACTS/'historical_before.json',dict(files=anchors))
            seed=next(Path(p).parent/'receipt.json' for p in anchors if 'SFO10Pilot' in p and p.endswith('compiler.snapshot'))
            bridge.seed(seed)
            bootstrap=bridge.store.reconcile()
            write_artifact(ARTIFACTS/'bootstrap.json',bootstrap)
            storage.checkpoint('after_bootstrap')
        with budget.stage('compilation',60):
            original_invoke=bridge.core.NativeCompiler.invoke
            def invoke(compiler,directory,source,timeout):
                budget.check()
                remaining=min(timeout,60-(time.monotonic()-budget.phase[1]))
                if remaining<=0:raise TimeoutError('compilation envelope exhausted before invocation')
                result['compilation_intent']=True
                try:return original_invoke(compiler,directory,source,remaining)
                finally:result['native_compilations']=int(hasattr(compiler,'process'))
            bridge.core.NativeCompiler.invoke=invoke
            compiled=bridge.compile(PACKAGE)
            write_artifact(ARTIFACTS/'compilation_result.json',dict(receipt=compiled['receipt'],capture=compiled['capture']))
            storage.checkpoint('after_compilation_with_transient_snapshots')
        with budget.stage('binding_and_worker_plan',120-budget.records[0]['elapsed_seconds']):
            plan=read_artifact(ROOT/'config/batches/sf_o10.final_canary.json')
            m=plan['manifest'];p=bridge.record['producer'];c=p['capture']
            m['batch_id']='sfo11-cas-native-canary';m['budget']['min_free_disk_bytes']=FREE
            m['runs'][0]['run_id']='ema-5-20-cas-canary'
            plan['bindings'][0]['run_id']=m['runs'][0]['run_id']
            m['strategies'][0]['ea'].update(path=p['compiled_path'],compiled_sha256=c['ex5_sha256'])
            plan['bindings'][0]['receipt_sha256']=c['receipt_sha256']
            tasks=bridge.bind(plan)
            storage.track_run(bridge.run_id)
            write_artifact(ARTIFACTS/'plan.json',plan);write_artifact(ARTIFACTS/'tasks.json',tasks)
            worker=bridge.worker_module.NativeExperimentWorker(WORKER)
            worker.plan(plan)
        with budget.stage('demo_renewal',60):
            demo=refresh_demo(bridge,ARTIFACTS,budget)
        def runtime_check():
            budget.check();proof_age(demo);inspector.inspect()
            for item in bridge.record['producer']['capture']['dependencies_after']:
                live=Path(str(DATA))/'MQL5/Include'/item['name'];_safe(live)
                if hashlib.sha256(live.read_bytes()).hexdigest()!=item['artifact']['sha256']:
                    raise PermissionError('live dependency drift before dispatch')
        bridge.runtime_check=runtime_check
        original_launch=bridge.dedicated.NativeSFO09Backend.launch
        def launch(backend,*args,**kwargs):
            result['backtest_intent']=True
            try:return original_launch(backend,*args,**kwargs)
            finally:result['backtests']=int(hasattr(backend,'process'))
        bridge.dedicated.NativeSFO09Backend.launch=launch
        with budget.stage('worker',300):
            runtime_check()
            state=worker.execute(m['batch_id'],tasks)
            write_artifact(ARTIFACTS/'worker_state.json',state)
            if state['status']!='completed':raise ValueError('official worker did not complete')
            run=ROOT/'runs'/bridge.run_id
            collected=bridge.results.collect_sfo09(run,package=PACKAGE,receipt=p['receipt'])
            write_artifact(ARTIFACTS/'collection.json',collected)
            summary=bridge.results.reanalyze_native_sfo09(run,package=PACKAGE,receipt=p['receipt'])
            write_artifact(ARTIFACTS/'summary.json',summary)
            storage.checkpoint('worker_complete_before_view_cleanup')
        with budget.stage('validation',120):
            inspector.inspect()
            if bridge.core.LOCK.exists():raise PermissionError('operational reservation still present')
            bridge.finish()
            with bridge.materialized() as receipt:
                post=bridge.results.collect_sfo09(run,package=PACKAGE,receipt=receipt)
                if post!=collected:raise ValueError('sealed capture changed after transient view closed')
            after=bridge.store.reconcile()
            write_artifact(ARTIFACTS/'cas_after.json',after)
            final_storage=storage.checkpoint('persistent_after_view_closed')
            with bridge.trust.db() as db:
                consumption=db.execute('SELECT consumed,closed,run_id FROM cas_canary').fetchone()
            if consumption!=(1,1,bridge.run_id):raise PermissionError('single consumption/closure not established')
            reference=read_artifact(ROOT/'artifacts/sf_o10_final_canary_20261202/summary.json')
            comparison=compare_runs([reference,summary])
            write_artifact(ARTIFACTS/'comparison.json',comparison)
            for path,digest in anchors.items():
                if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:
                    raise PermissionError('historical evidence changed during canary')
            result.update(completed=True,run_id=bridge.run_id,worker_status=state['status'],
                consumed=consumption[0],closed=consumption[1],original_compiler_exit_code=c['exit_code'],
                envelope_verified_after_view_closed=True,no_persistent_local_snapshots=not any(bridge.output.glob('*.snapshot')),
                bootstrap_logical_bytes=bootstrap['logical_bytes'],cas_increment_logical_bytes=after['logical_bytes']-bootstrap['logical_bytes'],
                persistent_storage=final_storage,dedicated_processes_active=False,operational_reservations_pending=False)
            result['historical_files_unchanged']=len(anchors)
    except BaseException as error:
        result.update(error_type=type(error).__name__,error=str(error))
        # No retries, process termination, reset or cleanup after failure.
    finally:
        result.update(phases=budget.records,global_seconds=time.monotonic()-budget.started,
            storage_samples=storage.samples if storage else [])
        write_artifact(ARTIFACTS/'execution_result.json',result)
        bridge.close()
    print(json.dumps({k:result.get(k) for k in ('completed','error_type','error','run_id','global_seconds')}),flush=True)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute-user-authorized-sf-o11-3b',action='store_true')
    args=parser.parse_args()
    if not args.execute_user_authorized_sf_o11_3b:parser.error('explicit finite user-authorized entry required')
    if not run()['completed']:raise SystemExit(2)


if __name__=='__main__':main()

