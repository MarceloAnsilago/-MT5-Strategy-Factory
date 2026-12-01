"""Import preserved SF-O08 evidence into an explicit, separate offline SQLite catalog."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

from .analysis import read_artifact, read_text_artifact, summarize_run
from .generator import canonical
from .homologation_002 import assess_evidence, specification, SPEC_SHA256
from .local_tester import verify_run_artifacts
from .reports import analyze_report
from .tester import BacktestConfig


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, expected):
    data = Path(path).read_bytes()
    if sha(data) != expected:
        raise ValueError('hash mismatch: ' + str(path))
    return data


def collect(run, audit, report):
    """Validate required links and published hashes before opening any database.

    report is an explicit read-only HTML snapshot; never discover terminal paths.
    Lock and raw terminal logs are historical references, never opened here.
    """
    run, audit, report = Path(run), Path(audit), Path(report)
    hashes = read_artifact(audit / 'audit_sha256.json')
    checked(audit / 'reanalysis.json', hashes['reanalysis.json'])
    reanalysis = read_artifact(audit / 'reanalysis.json')
    receipt = verify_run_artifacts(run)
    rid = run.name
    if reanalysis['run_id'] != rid or receipt != reanalysis['receipt_verification']:
        raise ValueError('reanalysis identity/receipt mismatch')
    published = reanalysis['original_file_sha256']
    root = run.parent.parent
    artifacts = {}
    # Require the audit to bind every local artifact and the independent receipt.
    local = [run / 'artifact_sha256.json', *[run / n for n in read_artifact(run / 'artifact_sha256.json')],
             run.parent / 'receipts' / (rid + '.json')]
    for path in local:
        key = str(path.resolve().relative_to(root.resolve())).replace('/', '\\')
        checked(path, published[key])
        artifacts[key] = published[key]
    checked(report, reanalysis['native_report_sha256'])
    source_hashes = read_artifact(run / 'source_hashes.json')
    if source_hashes['raw_bytes']['report'] != reanalysis['native_report_sha256']:
        raise ValueError('report hash link missing')
    html = read_text_artifact(report).replace('\r\n', '\n')
    if sha(html.encode('utf-8')) != source_hashes['decoded_text_utf8']['report']:
        raise ValueError('decoded report hash mismatch')
    artifacts['native_report'] = reanalysis['native_report_sha256']
    artifacts['reanalysis'] = hashes['reanalysis.json']
    request = read_artifact(run / 'request.json')
    config = BacktestConfig(**request)
    journal = read_text_artifact(run / 'tester.journal.txt')
    # This importer reproduces a hash-pinned SF-O08 historical analysis exactly.
    # New parser mappings must not silently reinterpret that preserved record.
    assessment = assess_evidence(html, journal, run_id=rid, config=config, legacy_report=True)
    parsed = analyze_report(html, legacy=True)
    if assessment != reanalysis['assessment'] or parsed != reanalysis['report']:
        raise ValueError('preserved reanalysis differs from current evaluation')
    result = read_artifact(run / 'result.json')
    if result['run_id'] != rid or result['status'] != receipt['status'] or result['status'] != reanalysis['original_status']:
        raise ValueError('original identity/status mismatch')
    sets = [p for p in local if p.suffix == '.set']
    if len(sets) != 1:
        raise ValueError('one bound inputs set required')
    summary = summarize_run(html, parameters=request, run_id=rid, execution=result,
        journal=journal, journal_run_id=rid, tester_ini=read_text_artifact(run / 'tester.ini'),
        inputs_set=read_text_artifact(sets[0]),
        native_reference={'statistics': assessment['telemetry']}, reference_run_id=rid,
        legacy_report=True)
    # Keep report availability at the import boundary: summary may select references.
    return dict(run_id=rid, original_status=result['status'], original_reason=result['reason'],
        original_issues=result['assessment']['issues'], reanalysis_status=assessment['status'],
        proposed_classification=reanalysis['proposed_classification'],
        financial_status=summary['reconciliation']['validation_status'],
        candidate_id=None, strategy_id=assessment['strategy_id'], spec_sha256=SPEC_SHA256,
        specification=specification(), scenario=summary['parameters'],
        report=parsed, telemetry=assessment['telemetry'], journal_counts=assessment['order_outcomes'],
        traceability=summary['traceability'], financial_checks=summary['reconciliation']['checks'],
        artifacts=artifacts, historical_references={'journal_ranges': reanalysis['journal_ranges'],
        'native_report_sha256': reanalysis['native_report_sha256']})


SCHEMA = (
    'CREATE TABLE IF NOT EXISTS offline_attempts (run_id TEXT PRIMARY KEY, evidence_sha256 TEXT NOT NULL, original_status TEXT NOT NULL, original_reason TEXT NOT NULL, reanalysis_status TEXT NOT NULL, proposed_classification TEXT NOT NULL, financial_status TEXT NOT NULL, strategy_id TEXT NOT NULL, candidate_id TEXT, spec_sha256 TEXT NOT NULL, payload_json TEXT NOT NULL)',
    'CREATE TABLE IF NOT EXISTS offline_metrics (run_id TEXT NOT NULL REFERENCES offline_attempts(run_id), source TEXT NOT NULL, name TEXT NOT NULL, value REAL, availability TEXT NOT NULL, artifact_sha256 TEXT NOT NULL, PRIMARY KEY(run_id,source,name))',
)


def persist(database, record):
    """One transaction, identity keyed by attempt, never by strategy/scenario."""
    database = Path(database)
    if database.name.lower() == 'candidate_registry.sqlite':
        raise ValueError('generator registry is not an offline results catalog')
    encoded = canonical(record)
    fingerprint = sha(encoded.encode())
    with closing(sqlite3.connect(database)) as db, db:
        db.execute('PRAGMA foreign_keys=ON')
        # Reject foreign catalogs, including a renamed generator registry.
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if tables - {'offline_attempts', 'offline_metrics'}:
            raise ValueError('database contains unrelated catalog tables')
        db.execute('BEGIN IMMEDIATE')
        for sql in SCHEMA:
            db.execute(sql)
        old = db.execute('SELECT evidence_sha256 FROM offline_attempts WHERE run_id=?', (record['run_id'],)).fetchone()
        if old:
            if old[0] != fingerprint:
                raise ValueError('attempt evidence conflict')
            return {'status': 'already_imported', 'run_id': record['run_id']}
        fields = ('run_id', 'original_status', 'original_reason', 'reanalysis_status',
                  'proposed_classification', 'financial_status', 'strategy_id', 'candidate_id', 'spec_sha256')
        db.execute('INSERT INTO offline_attempts VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                   (record['run_id'], fingerprint, *[record[k] for k in fields[1:]], encoded))
        for source, metrics, artifact in (
            ('report', record['report']['metrics'], 'native_report'),
            ('telemetry', record['telemetry'], 'tester.journal.txt'),
            ('journal_counts', record['journal_counts'], 'tester.journal.txt')):
            origin = record['artifacts'].get(artifact) or next(v for k,v in record['artifacts'].items() if k.endswith('\\'+artifact))
            for name, value in metrics.items():
                availability = record['report']['availability'][name] if source == 'report' else ('available' if value is not None else 'unavailable')
                db.execute('INSERT INTO offline_metrics VALUES (?,?,?,?,?,?)',
                    (record['run_id'], source, name, value, availability, origin))
    return {'status': 'imported', 'run_id': record['run_id']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('run', 'audit', 'report', 'database'):
        parser.add_argument('--'+name, required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        record = collect(args.run, args.audit, args.report)
        result = persist(args.database, record)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        parser.exit(2, f'offline import failed: {error}\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
