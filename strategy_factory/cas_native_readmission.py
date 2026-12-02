"""Explicit SF-O11.3B.1 successor; predecessor remains read-only, never reset."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sqlite3
from contextlib import closing
import sys
import tempfile
import types
import uuid

from .analysis import read_artifact, write_artifact
from .batch_manifest import fingerprint
from .compile_producer import ROOT, DATA, EDITOR
from .content_store import ContentStore, _safe
from .compile_shared import export_shared, validate_shared
from .compile_receipt import validate_compile_receipt
from .validate_package import _file, validate_package
from .prepare_profile import _BINDING

DOMAIN='sf-o11-3b-1-cas-successor-1'
ARTIFACTS=ROOT/'artifacts/sf_o11_3b_1_20261202'
TRUST=Path('C:/Users/User/AppData/Local/MT5StrategyFactory/SFO11CASCanarySuccessorV1')
PACKAGE=ARTIFACTS/'package'
WORKER=ROOT/'runs/sfo11_cas_successor'
PREVIOUS=ROOT/'artifacts/sf_o11_3b_20261202'
PREVIOUS_TRUST=Path('C:/Users/User/AppData/Local/MT5StrategyFactory/SFO11CASCanaryV1')
PREDECESSOR=ARTIFACTS/'preparation/predecessor.json'
PREFLIGHT=ARTIFACTS/'preparation/complete_preflight.json'


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def operational_paths():
    paths=(ARTIFACTS,TRUST,WORKER,PACKAGE,ARTIFACTS/'compilation',
        Path(str(DATA))/'MQL5/Experts/MT5StrategyFactory/SFO10Pilot',
        Path(str(DATA))/'MQL5/Profiles/Tester',ROOT/'runs',ROOT/'infra/mt5-factory/terminal64.exe')
    for path in paths:
        _safe(path)
        if path.is_file() and path.stat().st_nlink!=1:raise PermissionError('linked operational path')
    return [str(path) for path in paths]


def validate_predecessor(record, *, roots=None):
    roots=roots or (PREVIOUS,PREVIOUS_TRUST)
    actual=set()
    for root in roots:
        _safe(Path(root))
        for path in Path(root).rglob('*'):
            _safe(path)
            if path.is_file():
                if path.stat().st_nlink!=1:raise PermissionError('linked predecessor artifact')
                actual.add(str(path))
    if actual!=set(record['files']):raise PermissionError('predecessor inventory changed')
    for path,expected in record['files'].items():
        if digest(path)!=expected:raise PermissionError('predecessor bytes changed')
    previous=read_artifact(Path(roots[0])/'execution_result.json')
    if (record.get('previous_operation')!='sf-o11-3b-cas-canary-1' or
        record.get('previous_result_sha256')!=digest(Path(roots[0])/'execution_result.json') or
        previous.get('domain')!='sf-o11-3b-cas-canary-1' or previous.get('completed') is not False or
        previous.get('native_compilations')!=0 or previous.get('backtests')!=0 or
        record['native_compilations']!=0 or record['backtests']!=0):
        raise PermissionError('predecessor was not an unexecuted preparation')
    with closing(sqlite3.connect((Path(roots[1])/'ledger.sqlite').as_uri()+'?mode=ro',uri=True)) as db:
        counts={name:db.execute('SELECT count(*) FROM '+name).fetchone()[0] for name in ('pilot','cas_canary','events')}
    if counts!=dict(pilot=0,cas_canary=0,events=0) or counts!=record['counts']:
        raise PermissionError('predecessor reservation, issuance or consumption is not zero')
    return fingerprint(record)


def check_preflight(report, package):
    if report.get('passed') is not True or report.get('mode')!='offline_cas_compatibility_only':
        raise PermissionError('complete offline preflight required before authority')
    if str(Path(package).absolute())!=report['package']:
        raise PermissionError('prepared package path changed')
    for path,expected in report['input_hashes'].items():
        _safe(Path(path))
        if Path(path).stat().st_nlink!=1 or digest(path)!=expected:
            raise PermissionError('preflight bytes/path changed')
    for path in report.get('safe_paths',[]):_safe(Path(path))
    valid=validate_package(package)
    if valid['manifest_sha256']!=report['manifest_sha256'] or valid['manifest_sha256']!=_BINDING['manifest_sha256']:
        raise PermissionError('known package identity changed')
    return valid


def complete_preflight(package, receipt, capture, *, temporary_root, policy=None,
                       live_editor=None, live_include=None):
    """Full package/path/CAS-envelope exercise, without creating an authority.

    Historical evidence is used only to exercise serialization/verification;
    it never grants a new invocation or consumes its historical authorization.
    """
    package=Path(package).absolute();receipt=Path(receipt).absolute()
    _safe(package);_safe(receipt)
    valid=validate_package(package)
    if (not (package/'manifest.json').is_file() or valid['manifest_sha256']!=_BINDING['manifest_sha256'] or
        valid['candidate']['candidate_id']!=_BINDING['candidate_id'] or
        valid['candidate']['source_sha256']!=_BINDING['source_sha256'] or valid['scenario']!=_BINDING['scenario']):
        raise PermissionError('complete known EMA 5/20 package required')
    validated=validate_compile_receipt(package,receipt)
    raw=read_artifact(receipt)
    refs=[raw['source'],raw['compiler']['executable'],raw['log'],raw['ex5']]+[d['artifact'] for d in raw['dependencies']]
    # Package metadata names come from the existing preparer contract.
    manifest=read_artifact(package/'manifest.json')
    paths=[package/'manifest.json',package/manifest['specification_file'],package/manifest['scenario_file'],package/valid['candidate']['source_file']]
    paths+=[receipt]+[receipt.parent/ref['path'] for ref in refs]
    for ref in refs:
        path=receipt.parent/ref['path'];_safe(path)
        if hashlib.sha256(_file(path.parent,path.name)).hexdigest()!=ref['sha256']:
            raise PermissionError('seed snapshot/output bytes changed')
    if live_editor:
        path=Path(live_editor);_safe(path)
        if digest(path)!=raw['compiler']['executable']['sha256']:raise PermissionError('live compiler differs from seed')
        paths.append(path)
    if live_include:
        for item in raw['dependencies']:
            path=Path(live_include)/item['name'];_safe(path)
            if digest(path)!=item['artifact']['sha256']:raise PermissionError('live dependency differs from seed')
            paths.append(path)
    temporary_root=Path(temporary_root);_safe(temporary_root);temporary_root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='successor_preflight_',dir=temporary_root) as temp:
        store=ContentStore(Path(temp)/'cas',opt_in=True,max_bytes=256*1024**2,min_free_bytes=0)
        try:
            envelope=export_shared(package,receipt,store=store,compilation_id='preflight_compatibility_only',capture=capture,opt_in=True)
            verdict=validate_shared(package,envelope,store=store,invocation_root=receipt.parent,capture=capture,
                expected_envelope_sha256=fingerprint(envelope),policy=policy,opt_in=True)
            if verdict['policy']['assessment']!='eligible_offline' or verdict['native_execution_authorized'] is not False:
                raise PermissionError('CAS contract compatibility failed')
            audit=store.reconcile()
        finally:store.close()
    return dict(schema_version='sf-o11-3b-1-preflight-1',mode='offline_cas_compatibility_only',passed=True,
        package=str(package),manifest_sha256=valid['manifest_sha256'],source_sha256=valid['candidate']['source_sha256'],
        candidate_id=valid['candidate']['candidate_id'],scenario=valid['scenario'],input_hashes={str(p):digest(p) for p in paths},
        envelope_sha256=fingerprint(envelope),cas_inputs=len(envelope['shared_inputs']),cas_audit=audit,
        native_authority_initialized=False,native_invocation_authorized=False)


def runtime():
    """Use existing adapter/orchestrator in private globals, not a copied worker."""
    name='strategy_factory._sf_o11_readmission_'+uuid.uuid4().hex
    package=types.ModuleType(name);package.__path__=[str(ROOT/'strategy_factory')];sys.modules[name]=package
    base=importlib.import_module(name+'.cas_native_canary')
    for key,value in dict(DOMAIN=DOMAIN,ARTIFACTS=ARTIFACTS,TRUST=TRUST,PACKAGE=PACKAGE,WORKER=WORKER).items():setattr(base,key,value)
    runner=importlib.import_module(name+'.run_cas_native_canary')
    operational_paths()
    predecessor=read_artifact(PREDECESSOR);predecessor_hash=validate_predecessor(predecessor)
    preflight_hash=digest(PREFLIGHT)
    acceptance_path=ARTIFACTS/'preparation/offline_tests.json'
    acceptance_hash=digest(acceptance_path) if acceptance_path.exists() else None
    class SuccessorBridge(base.CanaryBridge):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            scope=self.core.code_scope
            self.core.code_scope=lambda:dict(scope(),predecessor_sha256=predecessor_hash,
                predecessor_operation=predecessor['previous_operation'],preflight_sha256=preflight_hash,
                acceptance_sha256=acceptance_hash)
        def check_code(self):
            super().check_code()
            operational_paths()
            if fingerprint(read_artifact(PREDECESSOR))!=predecessor_hash:
                raise PermissionError('predecessor anchor changed')
            validate_predecessor(predecessor)
        def create_trust(self,**kwargs):
            self.check_code()
            check_preflight(read_artifact(PREFLIGHT),PACKAGE)
            return super().create_trust(**kwargs)
    runner.CanaryBridge=SuccessorBridge
    def prepared_existing(path):return check_preflight(read_artifact(PREFLIGHT),path)
    runner.prepare_canary_package=prepared_existing
    return runner,SuccessorBridge


def prepare_offline():
    from .cas_native_canary import prepare_canary_package
    validate_predecessor(read_artifact(PREDECESSOR))
    if TRUST.exists() or WORKER.exists():raise FileExistsError('successor authority/worker must not exist')
    prepare_canary_package(PACKAGE)
    anchors=read_artifact(ROOT/'docs/SF_O11_STORAGE_VALIDATION.json')['historical_hashes']
    if any(digest(p)!=expected for p,expected in anchors.items()):raise PermissionError('historical evidence changed')
    receipt=next(Path(p).parent/'receipt.json' for p in anchors if 'SFO10Pilot' in p and p.endswith('compiler.snapshot'))
    capture=read_artifact(receipt.parent/'producer_capture.json')
    report=complete_preflight(PACKAGE,receipt,capture,temporary_root=ARTIFACTS/'preflight_transient',
        live_editor=EDITOR,live_include=Path(str(DATA))/'MQL5/Include')
    report['safe_paths']=[str(p) for p in (ARTIFACTS,TRUST,WORKER,PACKAGE,ARTIFACTS/'compilation',
        Path(str(DATA))/'MQL5/Experts/MT5StrategyFactory/SFO10Pilot',
        Path(str(DATA))/'MQL5/Profiles/Tester',ROOT/'runs',ROOT/'infra/mt5-factory/terminal64.exe')]
    for path in report['safe_paths']:_safe(Path(path))
    write_artifact(PREFLIGHT,report)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-offline',action='store_true')
    parser.add_argument('--execute-user-authorized-sf-o11-3b-1',action='store_true')
    args=parser.parse_args()
    if args.prepare_offline and not args.execute_user_authorized_sf_o11_3b_1:
        report=prepare_offline();print(json.dumps(dict(passed=report['passed'],candidate_id=report['candidate_id'],cas_inputs=report['cas_inputs'])))
    elif args.execute_user_authorized_sf_o11_3b_1 and not args.prepare_offline:
        runner,bridge=runtime()
        acceptance=read_artifact(ARTIFACTS/'preparation/offline_tests.json')
        if acceptance.get('predecessor_sha256')!=fingerprint(read_artifact(PREDECESSOR)) or acceptance.get('preflight_sha256')!=digest(PREFLIGHT):
            raise PermissionError('successor acceptance link changed')
        if not runner.run()['completed']:raise SystemExit(2)
    else:parser.error('choose one explicit offline or user-authorized successor entry')


if __name__=='__main__':main()
