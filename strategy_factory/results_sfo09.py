"""Import run-bound SFO09 telemetry 1.1.0 offline, without historical reanalysis."""
import argparse
from pathlib import Path, PureWindowsPath
import sqlite3
import re

from .analysis import summarize_run
from .generator import canonical
from .local_tester import report_context_matches
from .prepare_profile import prepare_profile
from .reports import analyze_report, TableCells
from .results import persist, sha
from .telemetry import read_telemetry, validate_run_id, validate_run_set
from .validate_package import _file, _json, _object


OPTIONAL_ARTIFACTS = {'tester.ini', 'terminal.journal.txt', 'source_hashes.json',
                      'report.json', 'profile.json', 'invocation.json', 'evaluation.json',
                      'capture_origin.json', 'launch_inputs.json', 'execution_before.json','execution_after.json',
                      'backend_launch.json'}


def render_attempt_ini(profile, run_id):
    """Offline simulation INI; does not admit a profile or launch a terminal."""
    validate_run_id(run_id)
    s = profile['scenario']
    settings = dict(Expert=profile['compiled_path'], ExpertParameters='inputs.set',
        Symbol=s['symbol'], Period=s['timeframe'], FromDate=s['from_date'].replace('-', '.'),
        ToDate=s['to_date'].replace('-', '.'), Model={'m1 ohlc': 1}[s['model']],
        Deposit=s['deposit'], Currency=s['currency'], Leverage=f"1:{s['leverage']}",
        ExecutionMode=s['execution_delay'], Optimization=0, ForwardMode=0, UseLocal=1,
        UseRemote=0, UseCloud=0, Visual=0, Report=run_id+'.htm', ReplaceReport=0, ShutdownTerminal=1)
    return ('; synthetic offline capture configuration\n[Experts]\nAllowLiveTrading=0\nAllowDllImport=0\nEnabled=0\n'
            '[Tester]\n' + ''.join(f'{key}={value}\n' for key,value in settings.items()))


def _text(data):
    return data.decode('utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')


def collect_sfo09(run, *, package, receipt):
    """Verify content links before persistence. Hashes are not native attestation."""
    return _collect_sfo09(run, package=package, receipt=receipt, manifest_name='attempt.json')


def reanalyze_native_sfo09(run, *, package, receipt):
    """Read-only opt-in mapping; never change sealed originals or legacy imports."""
    record=collect_sfo09(run,package=package,receipt=receipt)
    if record['evidence_kind']!='observed' or not record.get('capture_origin'):
        raise ValueError('validated_native_capture_required')
    run=Path(run)
    def snapshot(name):
        raw=_file(run,name)
        if sha(raw)!=record['artifacts'].get(name):
            raise ValueError('native_snapshot_changed_during_reanalysis')
        return raw
    profile=_json(snapshot('profile.json'))
    before=_json(snapshot('execution_before.json'))
    result=_json(snapshot('result.json'))
    return summarize_run(_text(snapshot(run.name+'.htm')),
        parameters=dict(record['scenario'],expert=profile['compiled_path']),
        run_id=run.name,execution=result,inputs_set=_text(snapshot('inputs.set')),
        tester_ini=_text(snapshot('tester.ini')),journal=_text(snapshot('tester.journal.txt')),
        journal_run_id=run.name,native_reference={'statistics':record['telemetry']},
        reference_run_id=run.name,data_context={'terminal_build':before['build']},
        native_journal=True,terminal_journal=_text(snapshot('terminal.journal.txt')))


def _collect_sfo09(run, *, package, receipt, manifest_name):
    """Also validate a pending completion marker before capture publishes it."""
    run = Path(run)
    rid = validate_run_id(run.name)
    raw_manifest = _file(run, manifest_name)
    manifest = _json(raw_manifest)
    _object(manifest, {'schema_version', 'artifact_type', 'run_id', 'evidence_kind',
                       'package_manifest_sha256', 'receipt_sha256', 'ex5_sha256',
                       'candidate_id', 'spec_sha256', 'artifact_sha256'}, 'attempt')
    if (manifest['schema_version'] != '1.0' or manifest['artifact_type'] != 'sfo09_attempt' or
            manifest['run_id'] != rid or manifest['evidence_kind'] not in ('synthetic', 'observed')):
        raise ValueError('invalid SFO09 attempt identity/type')
    report_name = rid + '.htm'
    names = {'inputs.set', 'tester.journal.txt', 'request.json', 'result.json', report_name}
    hashes = manifest['artifact_sha256']
    if (not isinstance(hashes, dict) or not names <= set(hashes) or
            any(name not in names | OPTIONAL_ARTIFACTS and
                not re.fullmatch(r'journal_range_[0-9]{3}\.bin',name) for name in hashes)):
        raise ValueError('attempt artifact hashes missing or unexpected')
    snapshots = {}
    for name, digest in manifest['artifact_sha256'].items():
        raw = _file(run, name)
        if sha(raw) != digest:
            raise ValueError('attempt artifact hash mismatch: ' + name)
        snapshots[name] = raw
    scenario = _json(snapshots['request.json'])
    profile = prepare_profile(package, receipt, scenario)
    ini = _text(snapshots['tester.ini']) if 'tester.ini' in snapshots else None
    origin = _json(snapshots['capture_origin.json']) if 'capture_origin.json' in snapshots else None
    if manifest['evidence_kind'] == 'observed':
        if not origin or origin.get('producer') != 'NativeSFO09Backend' or origin.get('evidence_kind') != 'observed':
            raise ValueError('observed evidence requires dedicated capture origin')
        if 'backend_launch.json' not in snapshots:
            raise ValueError('dedicated backend launch marker missing')
        if _json(snapshots['backend_launch.json']) != dict(run_id=rid,producer='NativeSFO09Backend',
                invocation_limit=1,consumed=True,launch_inputs_sha256=origin.get('launch_inputs_sha256')):
            raise ValueError('dedicated backend launch marker mismatch')
        independent = _json(_file(run.parent/'receipts',rid+'.sfo09.json'))
        expected_receipt = dict(run_id=rid,evidence_kind='observed',producer='NativeSFO09Backend',
            attempt_sha256=sha(raw_manifest),capture_origin_sha256=sha(snapshots['capture_origin.json']))
        if independent != expected_receipt:
            raise ValueError('independent dedicated capture receipt mismatch')
        process = origin.get('process_result')
        if not isinstance(process,dict) or process.get('terminated') is not True or origin.get('report_fresh') is not True:
            raise ValueError('dedicated process/report completion unproven')
    if origin is not None:
        required = {'tester.ini','inputs.set','profile.json','launch_inputs.json','source_hashes.json',
                    'terminal.journal.txt','invocation.json','evaluation.json','execution_before.json','execution_after.json'}
        if not required <= set(snapshots) or origin.get('run_id') != rid or origin.get('evidence_kind') != manifest['evidence_kind']:
            raise ValueError('dedicated capture inputs/origin missing or divergent')
        if origin.get('launch_inputs_sha256') != sha(snapshots['launch_inputs.json']):
            raise ValueError('launch input snapshot hash mismatch')
        if _json(snapshots['launch_inputs.json']) != {name:sha(snapshots[name]) for name in ('tester.ini','inputs.set','profile.json','request.json')}:
            raise ValueError('launch inputs changed')
        source_hashes = _json(snapshots['source_hashes.json'])
        if (source_hashes.get('evidence_kind') != manifest['evidence_kind'] or
                source_hashes.get('raw_bytes') != {'terminal':sha(snapshots['terminal.journal.txt']),
                    'tester':sha(snapshots['tester.journal.txt']), 'report':sha(snapshots[report_name])}):
            raise ValueError('dedicated raw artifact hashes mismatch')
        ranges = source_hashes.get('journal_ranges')
        if not ranges:
            raise ValueError('dedicated journal intervals missing')
        decoded = {'logs': [], 'tester/logs': []}
        for item in ranges:
            data = snapshots.get(item['artifact'])
            if (data is None or type(item['offset']) is not int or item['offset'] < 0 or
                    type(item['length']) is not int or len(data) != item['length'] or sha(data) != item['sha256'] or
                    PureWindowsPath(item['source']).is_absolute() or '..' in PureWindowsPath(item['source']).parts):
                raise ValueError('journal interval integrity mismatch')
            parent = PureWindowsPath(item['source']).parent.as_posix().casefold()
            if parent in decoded:
                decoded[parent].append(data.decode('utf-16' if data.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-16le'))
        if ('\n'.join(decoded['logs']) != _text(snapshots['terminal.journal.txt']) or
                '\n'.join(decoded['tester/logs']) != _text(snapshots['tester.journal.txt'])):
            raise ValueError('archived journals do not match captured intervals')
        from .dedicated_sfo09 import render_restricted_ini, runtime_profile, validate_launch_gate
        if _json(snapshots['profile.json']) != profile:
            raise ValueError('dedicated captured profile mismatch')
        invocation = _json(snapshots['invocation.json'])
        if (invocation.get('run_id') != rid or invocation.get('consumed') is not True or
                invocation.get('invocation_limit') != 1 or
                invocation.get('simulation') is not (manifest['evidence_kind']=='synthetic')):
            raise ValueError('dedicated invocation scope mismatch')
        validate_launch_gate(profile,package=package,receipt=receipt,scenario=scenario,run_id=rid,
            authorization=invocation.get('authorization'),review_decision=invocation.get('review_decision'),
            scenario_confirmation=invocation.get('scenario_confirmation'))
        from .local_tester import _preflight_snapshot
        if any(_preflight_snapshot(_json(snapshots[name]),runtime_profile(profile)) is not None
               for name in ('execution_before.json','execution_after.json')):
            raise ValueError('dedicated execution identity mismatch')
        expected_ini = render_restricted_ini(profile,rid)
    else:
        expected_ini = render_attempt_ini(profile,rid)
    if ini is not None and ini != expected_ini:
        raise ValueError('attempt INI/profile/run mismatch')
    expected = dict(package_manifest_sha256=profile['package_manifest_sha256'],
                    receipt_sha256=profile['receipt_sha256'], ex5_sha256=profile['ex5']['sha256'],
                    candidate_id=profile['candidate']['candidate_id'],
                    spec_sha256=profile['candidate']['spec_sha256'])
    if any(manifest[key] != value for key, value in expected.items()):
        raise ValueError('attempt/profile binding mismatch')
    result = _json(snapshots['result.json'])
    _object(result, {'run_id', 'status', 'reason', 'evidence_kind'}, 'original result')
    if (result['run_id'] != rid or result['evidence_kind'] != manifest['evidence_kind'] or
            result['status'] not in ('completed', 'failed', 'inconclusive', 'simulated') or
            not isinstance(result['reason'], str) or not result['reason'].strip()):
        raise ValueError('original result identity/status mismatch')
    inputs = _text(snapshots['inputs.set'])
    validate_run_set(inputs, run_id=rid)
    journal = _text(snapshots['tester.journal.txt'])
    telemetry = read_telemetry(journal, run_id=rid, candidate_id=expected['candidate_id'],
                               spec_sha256=expected['spec_sha256'])
    html = _text(snapshots[report_name])
    if not report_context_matches(html, expert=Path(profile['candidate']['source_file']).stem,
            symbol=scenario['symbol'], timeframe=scenario['timeframe'],
            from_date=scenario['from_date'], to_date=scenario['to_date']):
        raise ValueError('report scenario/expert mismatch')
    cells = TableCells()
    cells.feed(html)
    run_inputs = [cell.strip() for row in cells.rows for cell in row if cell.strip().startswith('InpRunId=')]
    if run_inputs != ['InpRunId=' + rid]:
        raise ValueError('one matching report InpRunId required')
    parsed = analyze_report(html)
    # Require an actual report/statistic pair for the three telemetry metrics.
    for key in ('trades', 'deals', 'net_profit'):
        left, right = parsed['metrics'][key], telemetry['statistics'][key]
        if left is None or right is None or abs(left - right) > (0 if key != 'net_profit' else .0100000001):
            raise ValueError('report/telemetry metric missing or divergent: ' + key)
    summary = summarize_run(html, parameters=dict(scenario, expert=profile['compiled_path']),
        run_id=rid, execution=result, inputs_set=inputs, tester_ini=ini, journal=journal, journal_run_id=rid,
        native_reference={'statistics': telemetry['statistics']}, reference_run_id=rid,
        synthetic=manifest['evidence_kind'] == 'synthetic')
    if summary['reconciliation']['validation_status'] == 'divergent':
        raise ValueError('financial evidence diverges')
    artifacts = dict(manifest['artifact_sha256'], **{'attempt.json': sha(raw_manifest),
                     'native_report': manifest['artifact_sha256'][report_name]})
    return dict(run_id=rid, original_status=result['status'], original_reason=result['reason'],
        original_issues=[], reanalysis_status='not_performed', proposed_classification='not_assessed',
        financial_status=summary['reconciliation']['validation_status'],
        strategy_id=expected['candidate_id'], candidate_id=expected['candidate_id'],
        spec_sha256=expected['spec_sha256'], scenario=profile['scenario'],
        evidence_kind=manifest['evidence_kind'], package_manifest_sha256=expected['package_manifest_sha256'],
        compilation_receipt_sha256=expected['receipt_sha256'], ex5_sha256=expected['ex5_sha256'],
        compilation_exit_code=profile['compilation_exit_code'], compilation_status=profile['compilation_status'],
        divergence_accepted=False, native_admission='blocked', native_execution_approved=False,
        report=parsed, telemetry=telemetry['statistics'], journal_counts=telemetry['counts'],
        telemetry_assessment=telemetry, traceability=summary['traceability'],
        financial_checks=summary['reconciliation']['checks'], artifacts=artifacts,
        capture_origin=origin, reanalysis=None, historical_references={})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('run', 'package', 'receipt', 'database'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        record = collect_sfo09(args.run, package=args.package, receipt=args.receipt)
        result = persist(args.database, record)
    except (OSError, ValueError, TypeError, KeyError, OverflowError, sqlite3.Error) as error:
        parser.exit(2, f'SFO09 offline import failed: {error}\n')
    print(canonical(result))


if __name__ == '__main__':
    main()
