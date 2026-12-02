"""Offline SF-O10 attribution and financial fixtures. No execution transport."""
from copy import deepcopy
from pathlib import PureWindowsPath

from ..analysis import compare_runs, summarize_run
from ..batch_manifest import exact, fingerprint
from ..reports import analyze_report
from .experiment_batch import validate_experiment


def _source(document):
    if 'content' in document:
        exact(document, {'run_id', 'content'}, 'scoped native HTML fixture')
        if not isinstance(document['content'], str):
            raise ValueError('HTML content must be text')
        return document['content']
    return document


def task_identity(document, run_id, attempt=1):
    plan = validate_experiment(document)
    if type(attempt) is not int or not 1 <= attempt <= plan['manifest']['budget']['max_attempts_per_test']:
        raise ValueError('invalid attempt')
    run = next((r for r in plan['manifest']['runs'] if r['run_id'] == run_id), None)
    if run is None:
        raise ValueError('unknown task')
    strategy = next(s for s in plan['manifest']['strategies'] if s['strategy_id'] == run['strategy_id'])
    binding = next(b for b in plan['bindings'] if b['run_id'] == run_id)
    return dict(batch_id=plan['manifest']['batch_id'], experiment_sha256=fingerprint(plan),
                attempt=attempt, binding=deepcopy(binding), strategy=deepcopy(strategy),
                parameters=deepcopy(run['parameters']), inputs=deepcopy(run['inputs']))


def consolidate_financial_fixtures(document, records, *, terminal_states=None):
    """Validate content-addressed synthetic captures; never certify observed money.

    Digests detect misattribution/mutation against caller-held capture receipts;
    they are not signatures and cannot attest runtime provenance. Native admission
    must use the existing sealed capture/collector, not this fixture-only API.
    """
    plan = validate_experiment(document)
    rows = {}; summaries = []; counts = dict(planned=len(plan['manifest']['runs']),
        completed=0, technical_failures=0, cancelled=0, inconclusive=0, pending=0,
        financially_comparable=0, fixture_eligible=0)
    for record in records:
        exact(record, {'identity', 'summary', 'report', 'reference', 'capture_sha256'}, 'fixture capture')
        identity = record['identity']; key = identity['binding']['run_id']
        if key in rows or identity != task_identity(plan, key, identity['attempt']):
            raise ValueError('duplicate or mismatched task identity')
        payload = {k: record[k] for k in ('identity', 'summary', 'report', 'reference')}
        if record['capture_sha256'] != fingerprint(payload):
            raise ValueError('capture receipt mismatch')
        summary = deepcopy(record['summary'])
        compare_runs([summary])  # Reuse schema/finite-number/trace validation.
        if (summary['run_id'] != key or summary.get('local_run_id') not in (None, key)
                or summary['evidence_kind'] not in ('synthetic', 'simulation')
                or summary['parameters'] != identity['parameters']
                or summary['strategy']['inputs'] != identity['inputs']
                or summary['strategy']['expert'] != PureWindowsPath(identity['strategy']['ea']['path']).name):
            raise ValueError('fixture result identity/scenario mismatch')
        trace = summary.get('traceability', {})
        expected_parameters = dict(identity['parameters'], expert=summary['strategy']['expert'])
        for field, cell in trace.get('parameters', {}).items():
            if cell.get('confirmed') is not None and cell['confirmed'] != expected_parameters.get(field):
                raise ValueError('effective scenario differs from task')
        if trace.get('readiness', {}).get('inputs') and {
                k: cell.get('confirmed') for k, cell in trace.get('inputs', {}).items()} != identity['inputs']:
            raise ValueError('effective inputs differ from task')
        for source in (record['report'], record['reference']):
            if not isinstance(source, dict) or source.get('run_id') != key:
                raise ValueError('report/reference scope mismatch')
        report_source = _source(record['report']); reference_source = _source(record['reference'])
        normalized = summarize_run(report_source, parameters=identity['parameters'], run_id=key,
            inputs=identity['inputs'], execution=summary['execution'], synthetic=True,
            native_reference=reference_source, reference_run_id=key)
        if (normalized['metrics'] != summary['metrics']
                or normalized['data_quality'] != summary['data_quality']
                or normalized['reconciliation'] != summary['reconciliation']):
            raise ValueError('summary differs from financial source reconciliation')
        reasons = []
        status = summary['execution']['status']
        if status != 'completed':
            reasons.append('execution_not_completed')
        if summary['data_quality']['classification'] != 'complete' or summary['reconciliation']['classification'] != 'verified':
            reasons.append('partial_or_unreconciled_evidence')
        # Reuse comparability checks even for a singleton, without ranking.
        probe = deepcopy(summary); probe['run_id'] = key + '-probe'; probe['local_run_id'] = None
        pair = compare_runs([summary, probe])['pairs'][0]
        if pair['classification'] != 'comparable':
            reasons.extend(pair['reasons'])
        if summary['evidence_kind'] == 'simulation':
            reasons.append('simulation')
        initial = summary['metrics']['initial_balance']['value']
        net = summary['metrics']['net_profit']['value']
        history = analyze_report(report_source).get('history', {})
        costs = history.get('all_record_costs') if history.get('status') == 'complete' else None
        rows[key] = dict(identity=identity, capture_sha256=record['capture_sha256'],
            execution_status=status, evidence_kind=summary['evidence_kind'],
            metrics=summary['metrics'], costs=costs, other_costs=None,
            return_percent=dict(value=100*net/initial if initial and net is not None else None,
                formula='100 * net_profit / initial_balance', classification='derived_fixture'),
            fixture_eligible=not reasons, financially_validated=False,
            restrictions=sorted(set(reasons + ['synthetic_not_real_financial_evidence'])))
        rows[key]['additional_metrics'] = analyze_report(report_source).get('additional_metrics', {})
        counts['completed' if status == 'completed' else 'technical_failures' if status == 'failed' else 'inconclusive'] += 1
        if status == 'completed' and reasons:
            counts['inconclusive'] += 1
        counts['fixture_eligible'] += int(not reasons)
        summaries.append(summary)
    terminal_states = terminal_states or {}
    known = {r['run_id'] for r in plan['manifest']['runs']}
    if set(terminal_states) - known or set(terminal_states) & set(rows):
        raise ValueError('unknown or conflicting terminal task state')
    for run in plan['manifest']['runs']:
        if run['run_id'] not in rows:
            state = terminal_states.get(run['run_id'], 'pending')
            bucket = {'pending':'pending', 'cancelled':'cancelled', 'failed':'technical_failures',
                      'inconclusive':'inconclusive'}.get(state)
            if bucket is None:
                raise ValueError('invalid terminal state without capture')
            counts[bucket] += 1
            rows[run['run_id']] = dict(execution_status=state, financially_validated=False,
                                     restrictions=['capture_unavailable'])
    comparison = compare_runs(summaries)
    for pair in comparison['pairs']:
        extra = ['different_effective_cost:' + k for k, v in
                 pair['traceability_comparison'].get('costs', {}).items()
                 if v['classification'] == 'different']
        if extra or any(not rows[k]['fixture_eligible'] for k in (pair['left'], pair['right'])):
            pair['classification'] = 'not_comparable'
            pair['reasons'] = sorted(set(pair['reasons'] + extra + ['fixture_restriction']))
            pair['delta_right_minus_left'] = {k: None for k in pair['delta_right_minus_left']}
    counts['fixture_comparable'] = len({key for pair in comparison['pairs']
        if pair['classification'] == 'comparable' for key in (pair['left'], pair['right'])})
    return dict(schema_version='sf-o10-financial-fixtures-1', counts=counts, tasks=rows,
                comparison=comparison, ranking=None, execution_enabled=False,
                attribution_scope='offline_content_addressed_assertions_only')


def native_request_preview(document):
    """Ordered call contracts only. Does not issue authorization or reserve/launch.

    Each call is still subject to run_restricted's existing launch gate, global
    installation lock, demo freshness, hash validation and sealed result capture.
    The SF-O09 fixed expert/candidate profile is NOT generalized here.
    """
    plan = validate_experiment(document)
    return [dict(identity=task_identity(plan, run['run_id']),
                 native_run_id='local_' + fingerprint(task_identity(plan, run['run_id']))[:32],
                 executor='RestrictedSFO09Executor.run_restricted',
                 artifact_namespace=f"{plan['manifest']['batch_id']}/runs/{run['run_id']}/attempt_1",
                 admission='blocked_pending_individual_profile_and_explicit_authorization',
                 timeout_seconds=min(600, plan['manifest']['budget']['timeout_per_test_seconds']),
                 stop_policy='stop_on_preflight_or_ambiguous_failure_no_automatic_retry',
                 required_controls=['validate_launch_gate', 'InstallationLock', 'demo_freshness',
                     'build_and_hash', 'artifact_integrity', 'individual_reservation',
                     'bounded_timeout', 'sealed_capture', 'no_automatic_retry'],
                 execution_enabled=False)
            for run in plan['manifest']['runs']]


def native_call_contract(document, run_id, *, profile, package, receipt, state_root,
                         attempt=1, authorization=None, review_decision=None,
                         scenario_confirmation=None):
    """Prepare arguments for the existing executor, without calling it.

    Paths and approvals are forwarded, never verified or minted here. The native
    executor must re-read bytes and enforce all its gates and reservation rules.
    No caller may treat successful argument preparation as native admission.
    """
    identity = task_identity(document, run_id, attempt)
    binding = identity['binding']; ea = identity['strategy']['ea']
    if ea['compiled_sha256'] is None or binding['receipt_sha256'] is None:
        raise ValueError('compiled package and receipt required for handoff contract')
    if profile.get('candidate', {}).get('manifest_inputs', {}) != identity['inputs']:
        raise ValueError('task inputs cannot be dropped or substituted during handoff')
    timeout = document['manifest']['budget']['timeout_per_test_seconds']
    if timeout > 600:
        raise ValueError('timeout exceeds existing dedicated executor contract')
    scenario = {k:v for k,v in profile.get('scenario', {}).items() if k != 'spread'}
    if (profile.get('candidate', {}).get('candidate_id') != binding['candidate_id']
            or profile.get('source_sha256') != ea['source_sha256']
            or profile.get('package_manifest_sha256') != binding['candidate_manifest_sha256']
            or profile.get('receipt_sha256') != binding['receipt_sha256']
            or profile.get('ex5', {}).get('sha256') != ea['compiled_sha256']
            or scenario != identity['parameters']):
        raise ValueError('native profile is not bound to task')
    return dict(profile=deepcopy(profile), package=package, receipt=receipt,
        scenario=deepcopy(profile['scenario']), run_id='local_' + fingerprint(identity)[:32],
        state_root=state_root, authorization=deepcopy(authorization),
        review_decision=deepcopy(review_decision), scenario_confirmation=deepcopy(scenario_confirmation),
        timeout=timeout)
