"""Opt-in offline scale planning over the existing sequential controller."""
import math

from ..batch_control import BatchController
from ..batch_manifest import validate_manifest, fingerprint
from ..analysis import compare_runs, SCENARIO_FIELDS
from .experiment_native import project_demo_budget

TIERS = {'pilot': (32, 128), 'expanded': (100, 400), 'large': (1000, 4000)}


class OfflineScaleController(BatchController):
    """Uses the original ledger, reservations, cancellation and simulation worker.

    No executor, native decision or alternative scheduling algorithm is supplied.
    """
    def __init__(self, root, *, tier='pilot', opt_in=False, **kwargs):
        if opt_in is not True or tier not in TIERS:
            raise PermissionError('explicit offline scale tier required')
        # Reuse the offline controller's root and historical-ledger safeguards.
        from .experiment_batch import ExperimentBatchController
        self._offline = ExperimentBatchController(root, **kwargs)
        self.root = self._offline.root
        self.free_bytes = self._offline.free_bytes
        self.tier = tier

    def plan(self, document):
        manifest = validate_manifest(document)
        candidates, tasks = TIERS[self.tier]
        budget = manifest['budget']
        if (len(manifest['strategies']) > candidates or budget['max_strategies'] > candidates or
            len(manifest['runs']) > tasks or budget['max_backtests'] > tasks or
            budget['max_attempts_per_test'] > 3):
            raise ValueError('offline scale tier/attempt ceiling exceeded')
        state = super().plan(manifest)
        return dict(state, offline_scale_tier=self.tier, native_execution_authorized=False)

    def execute(self, *args, **kwargs):
        raise PermissionError('offline scale cannot execute native work')

    def _write(self, manifest, relative, value, run_directory=None):
        from pathlib import Path
        super()._write(manifest,relative,value,run_directory)
        if Path(relative).name == 'run_summary.json':
            key=Path(relative).parts[1]
            with self._db() as db:
                _,state=self._load(db,manifest['batch_id'])
                state['runs'][key]['attempts'][-1]['summary_sha256']=fingerprint(value)
                self._save(db,manifest['batch_id'],state)

    def consolidate(self, batch_id, *, max_pairs=100):
        from ..batch_control import BatchBlocked
        from ..content_store import _safe
        from ..validate_package import _file, _json
        with self._worker(batch_id), self._db() as db:
            manifest,state=self._load(db,batch_id)
            if state['status'] in ('simulating','cancel_requested','executing'):
                raise BatchBlocked('active scale batch cannot be consolidated')
            summaries=[]
            tasks=[]
            for run in manifest['runs']:
                key=run['run_id'];task=state['runs'][key]
                tasks.append(dict(run_id=key,status=task['status'],attempts=len(task['attempts'])))
                if task['attempts'] and task['status'] in ('simulated','failed'):
                    attempt=task['attempts'][-1]
                    folder=self.root/batch_id/'runs'/key/('attempt_'+str(attempt['attempt']))
                    _safe(folder)
                    summary=_json(_file(folder,'run_summary.json'))
                    if fingerprint(summary)!=attempt.get('summary_sha256') or summary.get('evidence_kind')!='simulation':
                        raise BatchBlocked('scale summary integrity changed')
                    summaries.append(summary)
            return dict(schema_version='sf-scale-consolidation-1',batch_id=batch_id,
                manifest_sha256=fingerprint(manifest),tasks=tasks,
                comparison=compare_grouped(summaries,max_pairs=max_pairs,opt_in=True),
                simulation_only=True,native_execution_authorized=False)


def plan_demo_refresh(durations, *, proof_age_seconds=0, safety_seconds=60,
                      refresh_seconds=60):
    """Simulate renewals BEFORE tasks. TTL remains exactly 900 seconds.

    Durations include all attempt, guard and capture budgets; no actual proof is
    issued. Real identity/freshness must still pass each existing native gate.
    """
    durations = list(durations)
    if not durations or len(durations) > 10000:
        raise ValueError('invalid demo task count')
    values = durations + [proof_age_seconds, safety_seconds, refresh_seconds]
    if any(type(x) not in (int,float) or not math.isfinite(x) or x < 0 for x in values):
        raise ValueError('invalid demo duration')
    if not 0 < safety_seconds < 900 or refresh_seconds <= 0:
        raise ValueError('invalid demo renewal budget')
    for seconds in durations:
        project_demo_budget(1, seconds_per_task=seconds, proof_ttl_seconds=900,
                            safety_seconds=safety_seconds, refresh_seconds=refresh_seconds)
    age = proof_age_seconds
    elapsed = 0
    steps = []
    for index, seconds in enumerate(durations):
        renew = age + seconds + safety_seconds >= 900
        if renew:
            elapsed += refresh_seconds
            age = 0  # simulated new authentication timestamp AFTER refresh completes
        steps.append(dict(task_index=index, renew_before=renew, proof_age_at_start=age,
                          start_seconds=elapsed, budget_seconds=seconds,
                          proof_age_at_end=age+seconds))
        age += seconds
        elapsed += seconds
    return dict(schema_version='sf-demo-renewal-plan-1', mode='offline_simulation',
                proof_ttl_seconds=900, steps=steps, total_seconds=elapsed,
                renewals=sum(s['renew_before'] for s in steps), parallelism=1,
                identity_verified=False, native_execution_authorized=False)


def plan_operational_budget(document, *, proof_age_seconds=900, overhead_seconds=15,
                            refresh_seconds=60, safety_seconds=60):
    """Worst-case sequential attempt/renewal envelope, not runtime admission."""
    manifest=validate_manifest(document)
    budget=manifest['budget']
    if type(overhead_seconds) not in (int,float) or not math.isfinite(overhead_seconds) or overhead_seconds<0:
        raise ValueError('invalid operational overhead')
    attempts=len(manifest['runs'])*budget['max_attempts_per_test']
    plan=plan_demo_refresh([budget['timeout_per_test_seconds']+overhead_seconds]*attempts,
        proof_age_seconds=proof_age_seconds,refresh_seconds=refresh_seconds,safety_seconds=safety_seconds)
    required=plan['total_seconds']
    if not math.isfinite(required) or required>budget['timeout_batch_seconds']:
        raise ValueError('batch lacks control and demo-renewal time headroom')
    return dict(schema_version='sf-operational-budget-1',manifest_sha256=fingerprint(manifest),
        attempts_reserved=attempts,required_seconds=required,
        batch_seconds=budget['timeout_batch_seconds'],headroom_seconds=budget['timeout_batch_seconds']-required,
        artifact_bytes_limit=budget['max_artifact_bytes'],demo_plan=plan,
        native_execution_authorized=False)


def compare_grouped(summaries, *, max_pairs=100, opt_in=False):
    """Group requested contexts, evaluate only a bounded deterministic pair set.

    Groups are routing hints, never proof of comparability. Each selected pair is
    evaluated by the original conservative comparator with all its exclusions.
    Unselected pairs remain explicitly unevaluated, with full input fingerprints.
    """
    if opt_in is not True:
        raise PermissionError('bounded comparison requires opt-in')
    if type(max_pairs) is not int or not 0 <= max_pairs <= 10000:
        raise ValueError('invalid pair output budget')
    items = list(summaries)
    seen = set()
    groups = {}
    identities = []
    for item in items:
        compare_runs([item])  # reuse all historical validation, no pair generation
        key = item.get('run_id') or item.get('local_run_id')
        if key in seen:
            raise ValueError('duplicate summary identity')
        seen.add(key)
        digest = fingerprint(item)
        identities.append(dict(run_id=key, summary_sha256=digest))
        group = fingerprint(dict(parameters={k:item['parameters'][k] for k in SCENARIO_FIELDS}, context=item['data_context'],
                                 evidence_kind=item['evidence_kind']))
        groups.setdefault(group, []).append(item)
    pairs = []
    reports = []
    for group, members in sorted(groups.items()):
        members.sort(key=lambda s: s.get('run_id') or s.get('local_run_id'))
        total = len(members)*(len(members)-1)//2
        evaluated = 0
        for i, left in enumerate(members):
            if len(pairs) >= max_pairs:
                break
            for j in range(i+1, len(members)):
                if len(pairs) >= max_pairs:
                    break
                right = members[j]
                pair = compare_runs([left,right])['pairs'][0]
                pairs.append(dict(pair, context_group=group))
                evaluated += 1
        reports.append(dict(context_group=group, run_ids=[s.get('run_id') or s.get('local_run_id') for s in members],
                            possible_pairs=total, evaluated_pairs=evaluated,
                            unevaluated_pairs=total-evaluated))
    within = sum(g['possible_pairs'] for g in reports)
    all_pairs = len(items)*(len(items)-1)//2
    return dict(schema_version='sf-bounded-comparison-1', artifact_type='bounded_run_comparison',
                inputs=sorted(identities,key=lambda r:r['run_id']), groups=reports, pairs=pairs,
                total_possible_pairs=all_pairs, cross_context_pairs_not_evaluated=all_pairs-within,
                unevaluated_pairs=all_pairs-len(pairs), ranking=None,
                warnings=['group_membership_does_not_prove_comparability',
                          'unevaluated_pairs_have_no_classification_or_delta'],
                native_execution_authorized=False)
