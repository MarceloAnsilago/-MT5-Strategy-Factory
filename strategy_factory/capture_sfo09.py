"""Synthetic SF-O09 capture to offline catalog. No native execution route."""
import argparse
from html import escape
import json
from pathlib import Path
import sqlite3
import tempfile
import uuid

from .analysis import read_artifact, write_artifact
from .generator import canonical
from .local_tester import LocalTesterExecutor
from .prepare import _destination, _write
from .prepare_profile import prepare_profile, simulate_profile
from .results import persist, sha
from .results_sfo09 import collect_sfo09, _collect_sfo09, render_attempt_ini, _text
from .telemetry import render_run_set, validate_run_set
from .validate_package import _unredirected, _file


def finalize_attempt(directory, profile, *, package, receipt, evidence_kind='synthetic',
                     dedicated=False, native_capture=None):
    """Publish completion only after collection validates all required evidence."""
    if evidence_kind != 'synthetic':
        from .dedicated_sfo09 import _is_dedicated_capture
        if (evidence_kind != 'observed' or not dedicated or not _is_dedicated_capture(native_capture) or
                getattr(native_capture, '_run_id', None) != directory.name or
                getattr(native_capture, '_directory', None) != directory):
            raise PermissionError('observed_requires_dedicated_backend_capture')
        origin = read_artifact(directory/'capture_origin.json')
        if (native_capture.get('quiescent') is not True or native_capture.get('report_fresh') is not True or
                native_capture.get('process_result',{}).get('terminated') is not True or
                origin.get('process_result') != native_capture['process_result'] or
                not isinstance(native_capture.get('report'),bytes) or
                _file(directory,directory.name+'.htm') != native_capture['report'] or
                _text(_file(directory,'tester.journal.txt')) != native_capture['tester'] or
                _text(_file(directory,'terminal.journal.txt')) != native_capture['terminal']):
            raise ValueError('dedicated_capture_does_not_match_archived_evidence')
    manifest = dict(schema_version='1.0', artifact_type='sfo09_attempt', run_id=directory.name,
        evidence_kind=evidence_kind, package_manifest_sha256=profile['package_manifest_sha256'],
        receipt_sha256=profile['receipt_sha256'], ex5_sha256=profile['ex5']['sha256'],
        candidate_id=profile['candidate']['candidate_id'], spec_sha256=profile['candidate']['spec_sha256'],
        artifact_sha256={p.name: sha(p.read_bytes()) for p in directory.iterdir() if p.is_file()})
    pending = directory / '.attempt.pending.json'
    write_artifact(pending, manifest)
    if dedicated:
        receipts = directory.parent/'receipts'
        _unredirected(receipts)
        receipts.mkdir(exist_ok=True)
        write_artifact(receipts/(directory.name+'.sfo09.json'),dict(run_id=directory.name,
            evidence_kind=evidence_kind, producer='NativeSFO09Backend' if evidence_kind=='observed' else 'simulated_dedicated_backend',
            attempt_sha256=sha(pending.read_bytes()),
            capture_origin_sha256=sha((directory/'capture_origin.json').read_bytes())))
    _collect_sfo09(directory, package=package, receipt=receipt, manifest_name=pending.name)
    pending.rename(directory / 'attempt.json')


class SyntheticAttemptBackend:
    """Fixed fixture values, not a market model or a backtest."""
    simulated = True

    def invoke(self, *, inputs_set, run_id, profile):
        validate_run_set(inputs_set.decode('ascii'), run_id=run_id)
        p = json.loads(profile)
        c, s = p['candidate'], p['scenario']
        identity = f"candidate={c['candidate_id']} run={run_id} spec={c['spec_sha256']}"
        lines = ['SFO09 INIT ' + identity]
        for index, action in enumerate(('buy', 'close', 'sell', 'close'), 1):
            lines.append(f'SFO09 ORDER {identity} action={action} sent=1 retcode=10009 deal={index} order={index} confirmed=1')
        for key,value in (('trades', 2), ('deals', 4), ('net_profit', -2.82)):
            lines.append(f'SFO09 STAT {identity} name={key} value={value}')
        lines.append(f'SFO09 END {identity} requests=4 rejected=0 errors=0 buys=1 sells=1 close_requests=2 closes=2 halted=0')
        journal = 'SYNTHETIC FIXTURE: no backtest was run\r\n' + '\r\n'.join(lines) + '\r\n'
        rows = [('Expert:', Path(c['source_file']).stem), ('Symbol:', s['symbol']),
                ('Period:', f"{s['timeframe']} ({s['from_date'].replace('-', '.')} - {s['to_date'].replace('-', '.')})"),
                ('Inputs:', 'InpRunId=' + run_id), ('Total Trades:', '2'),
                ('Total Deals:', '4'), ('Total Net Profit:', '-2.82')]
        html = '<html><body><p>SYNTHETIC FIXTURE</p><table>' + ''.join(
            '<tr><td>'+escape(key)+'</td><td>'+escape(value)+'</td></tr>' for key,value in rows) + '</table></body></html>'
        return dict(evidence_kind='synthetic', inputs_set=inputs_set.decode('ascii'),
                    journal=journal, tester=journal.encode('utf-16'),
                    terminal=b'SYNTHETIC FIXTURE: no terminal was launched\r\n', report=html.encode('utf-16'))


def capture_attempt(package, receipt, scenario, *, output_root, backend):
    """One simulated call, new local_<uuid> directory, completion marker last."""
    if getattr(backend, 'simulated', None) is not True:
        raise ValueError('only simulated backend allowed')
    profile = prepare_profile(package, receipt, scenario)
    root = Path(output_root).absolute()
    _unredirected(root)
    if not root.is_dir() or not root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve()):
        raise ValueError('synthetic output root must be an existing temporary directory')
    if root.resolve().is_relative_to(Path(package).resolve()):
        raise ValueError('capture must not modify package')
    rid = 'local_' + uuid.uuid4().hex
    directory = _destination(root / rid)
    directory.mkdir(exist_ok=False)
    calls = 0
    try:
        _write(directory / 'inputs.set', render_run_set(rid))
        _write(directory / 'tester.ini', render_attempt_ini(profile, rid).encode('utf-8'))
        write_artifact(directory / 'request.json', profile['scenario'])
        write_artifact(directory / 'profile.json', dict(profile, evidence_kind='synthetic'))
        write_artifact(directory / 'invocation.json', dict(run_id=rid, evidence_kind='synthetic',
            simulation=True, invocation_limit=1, consumed=True, native_admission='blocked'))

        def capture_raw(captured):
            LocalTesterExecutor._capture(directory, captured, preserve_raw=True)
            if captured.get('tester') is None:
                raise ValueError('required raw journal missing')
            if _text(captured['tester'] if isinstance(captured['tester'], bytes) else captured['tester'].encode()) != captured['journal']:
                raise ValueError('raw tester journal differs from evaluated journal')
            if captured.get('report') is None:
                raise ValueError('required raw report missing')

        calls = 1
        evaluated = simulate_profile(profile, package=package, receipt=receipt, scenario=scenario,
                                     run_id=rid, backend=backend, capture=capture_raw)
        write_artifact(directory / 'evaluation.json', dict(evaluated, evidence_kind='synthetic'))
        write_artifact(directory / 'result.json', dict(run_id=rid, status='simulated',
            reason='synthetic_capture_no_native_execution', evidence_kind='synthetic'))
        finalize_attempt(directory,profile,package=package,receipt=receipt)
        return directory
    except Exception as error:
        try:
            write_artifact(directory / 'capture_failure.json', dict(run_id=rid,
                evidence_kind='synthetic', invocation_count=calls, error_type=type(error).__name__,
                native_admission='blocked'))
        except OSError:
            pass
        raise


def capture_and_import(package, receipt, scenario, *, output_root, database, backend):
    database = Path(database).absolute()
    _unredirected(database)
    if not database.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve()):
        raise ValueError('synthetic catalog must be temporary')
    directory = capture_attempt(package, receipt, scenario, output_root=output_root, backend=backend)
    record = collect_sfo09(directory, package=package, receipt=receipt)
    imported = persist(database, record)
    return dict(imported, run_directory=str(directory), evidence_kind='synthetic',
                ex5_sha256=record['ex5_sha256'], compilation_status=record['compilation_status'],
                divergence_accepted=False, native_admission='blocked')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('package', 'receipt', 'scenario', 'output-root', 'database'):
        parser.add_argument('--'+name, required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = capture_and_import(args.package, args.receipt, read_artifact(args.scenario),
            output_root=args.output_root, database=args.database, backend=SyntheticAttemptBackend())
    except (OSError, ValueError, TypeError, KeyError, OverflowError, sqlite3.Error) as error:
        parser.exit(2, f'synthetic SF-O09 capture failed: {type(error).__name__}; partial evidence retained\n')
    print(canonical(result))


if __name__ == '__main__':
    main()
