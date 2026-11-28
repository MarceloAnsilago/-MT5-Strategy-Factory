"""Import run-bound SFO09 telemetry 1.1.0 offline, without historical reanalysis."""
import argparse
from pathlib import Path
import sqlite3

from .analysis import summarize_run
from .generator import canonical
from .local_tester import report_context_matches
from .prepare_profile import prepare_profile
from .reports import analyze_report, TableCells
from .results import persist, sha
from .telemetry import read_telemetry, validate_run_id, validate_run_set
from .validate_package import _file, _json, _object


def _text(data):
    return data.decode('utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')


def collect_sfo09(run, *, package, receipt):
    """Verify content links before persistence. Hashes are not native attestation."""
    run = Path(run)
    rid = validate_run_id(run.name)
    raw_manifest = _file(run, 'attempt.json')
    manifest = _json(raw_manifest)
    _object(manifest, {'schema_version', 'artifact_type', 'run_id', 'evidence_kind',
                       'package_manifest_sha256', 'receipt_sha256', 'ex5_sha256',
                       'candidate_id', 'spec_sha256', 'artifact_sha256'}, 'attempt')
    if (manifest['schema_version'] != '1.0' or manifest['artifact_type'] != 'sfo09_attempt' or
            manifest['run_id'] != rid or manifest['evidence_kind'] not in ('synthetic', 'observed')):
        raise ValueError('invalid SFO09 attempt identity/type')
    report_name = rid + '.htm'
    names = {'inputs.set', 'tester.journal.txt', 'request.json', 'result.json', report_name}
    _object(manifest['artifact_sha256'], names, 'attempt artifact hashes')
    snapshots = {}
    for name, digest in manifest['artifact_sha256'].items():
        raw = _file(run, name)
        if sha(raw) != digest:
            raise ValueError('attempt artifact hash mismatch: ' + name)
        snapshots[name] = raw
    scenario = _json(snapshots['request.json'])
    profile = prepare_profile(package, receipt, scenario)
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
        run_id=rid, execution=result, inputs_set=inputs, journal=journal, journal_run_id=rid,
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
        reanalysis=None, historical_references={})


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
