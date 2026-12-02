"""One scoped native experiment using the existing ledger and dedicated executor."""
from copy import deepcopy
from pathlib import Path
import time
import math

from ..analysis import read_artifact
from ..batch_control import BatchController, BatchBlocked
from ..batch_manifest import fingerprint
from ..dedicated_sfo09 import NativeSFO09Backend, RestrictedSFO09Executor, validate_launch_gate
from ..prepare_profile import prepare_profile
from ..results_sfo09 import collect_sfo09
from .experiment_batch import validate_experiment
from .experiment_financial import native_call_contract, task_identity


def project_demo_budget(task_count, *, seconds_per_task=195, proof_ttl_seconds=900,
                        safety_seconds=60, refresh_seconds=60):
    """Offline capacity arithmetic, not a scheduler, lease or native permission.

    seconds_per_task must include launch, guard, timeout and capture allowances.
    Observed averages are useful for cost estimates, never safety admission.
    """
    if type(task_count) is not int or not 1 <= task_count <= 10000:
        raise ValueError('invalid projected task count')
    for value in (seconds_per_task,proof_ttl_seconds,safety_seconds,refresh_seconds):
        if type(value) not in (int,float) or not math.isfinite(value) or value <= 0:
            raise ValueError('invalid demo budget duration')
    capacity=math.floor((proof_ttl_seconds-safety_seconds)/seconds_per_task)
    if capacity < 1:
        raise ValueError('no task fits the proof validity envelope')
    windows=math.ceil(task_count/capacity)
    return dict(mode='offline_projection',task_count=task_count,tasks_per_proof_window=capacity,
        proof_windows=windows,task_seconds=task_count*seconds_per_task,
        renewal_seconds=windows*refresh_seconds,
        total_seconds=task_count*seconds_per_task+windows*refresh_seconds,
        parallelism=1,native_execution_authorized=False,
        limitations=['duration_inputs_are_assumptions_not_runtime_admission',
                     'existing_per_attempt_demo_identity_and_freshness_gates_remain_required'])


class NativeExperimentWorker(BatchController):
    """Sequential, no retry or reservation recovery; defaults remain offline elsewhere."""
    def simulate(self, *args, **kwargs):
        raise PermissionError('native worker does not simulate')

    def plan(self, document):
        plan = validate_experiment(document)
        b = plan['manifest']['budget']
        if (len(plan['manifest']['runs']) > 3 or b['max_backtests'] > 3 or
                b['max_attempts_per_test'] != 1 or b['timeout_per_test_seconds'] > 180 or
                b['timeout_batch_seconds'] > 540):
            raise ValueError('SF-O10 first native batch limits exceeded')
        if b['timeout_batch_seconds'] <= b['timeout_per_test_seconds']:
            raise ValueError('native_batch_requires_control_time_headroom')
        key = plan['manifest']['batch_id']
        with self._worker(key):
            state = self._plan(plan['manifest'])
            target = self.root/key/'experiment.json'
            if target.exists():
                if read_artifact(target) != plan:
                    raise BatchBlocked('native experiment changed')
            else:
                self._write(plan['manifest'], Path('experiment.json'), plan)
            with self._db() as db:
                _, state = self._load(db,key)
                previous = state.get('experiment_sha256')
                if previous is not None and previous != fingerprint(plan):
                    raise BatchBlocked('native experiment changed')
                state.update(experiment_sha256=fingerprint(plan), mode='native', live_execution_enabled=True)
                self._save(db,key,state)
        return state

    def _native_plan(self, db, key):
        manifest, state = self._load(db,key)
        plan = validate_experiment(read_artifact(self.root/key/'experiment.json'))
        if (plan['manifest'] != manifest or state.get('mode') != 'native' or
                fingerprint(plan) != state.get('experiment_sha256')):
            raise BatchBlocked('native task bindings changed')
        return plan,state

    def execute(self, batch_id, tasks):
        """Tasks carry external decisions; this worker never generates approvals."""
        with self._worker(batch_id):
            with self._db() as db:
                plan,state = self._native_plan(db,batch_id)
                if state['status'] != 'planned' or any(r['attempts'] for r in state['runs'].values()):
                    raise BatchBlocked('native batch already consumed or stopped; no replay')
                if set(tasks) != set(state['runs']):
                    raise ValueError('one exact handoff per task required')
            # Validate ALL profiles/decisions before dispatching the first task.
            calls = {}
            for run in plan['manifest']['runs']:
                key = run['run_id']; supplied = tasks[key]
                profile = prepare_profile(supplied['package'],supplied['receipt'],supplied['scenario'])
                call = native_call_contract(plan,key,profile=profile,
                    package=supplied['package'],receipt=supplied['receipt'],state_root=Path('C:/estrategia/runs'),
                    authorization=supplied.get('authorization'),review_decision=supplied.get('review_decision'),
                    scenario_confirmation=supplied.get('scenario_confirmation'))
                validate_launch_gate(**{k:v for k,v in call.items() if k not in ('timeout','state_root')})
                calls[key] = call
            started = time.monotonic(); budget = plan['manifest']['budget']
            with self._db() as db:
                _,state = self._native_plan(db,batch_id)
                state['status'] = 'executing'; self._save(db,batch_id,state)
            active = None
            try:
                for run in plan['manifest']['runs']:
                    key = run['run_id']; call = calls[key]
                    with self._db() as db:
                        _,state = self._native_plan(db,batch_id)
                        if state['cancel_requested']:
                            raise BatchBlocked('native batch cancelled')
                        if time.monotonic()-started+call['timeout'] > budget['timeout_batch_seconds']:
                            raise BatchBlocked('native batch timeout envelope exhausted')
                        captured_bytes = sum(a.get('capture_bytes',0) for r in state['runs'].values() for a in r['attempts'])
                        if self.free_bytes() < budget['min_free_disk_bytes'] or self._usage(batch_id)+captured_bytes >= budget['max_artifact_bytes']:
                            raise BatchBlocked('native artifact or disk quota')
                        task = state['runs'][key]
                        if task['attempts']:
                            raise BatchBlocked('native task already consumed')
                        # Durable reservation of dispatch before construction/OS interaction.
                        task['status']='executing'
                        task['attempts'].append(dict(attempt=1,status='executing',native_run_id=call['run_id'],
                            identity=task_identity(plan,key),simulation_only=False))
                        self._save(db,batch_id,state); active=key
                    if (call.get('review_decision') or {}).get('decision') in ('accept_authenticated_pilot_policy','accept_authenticated_successor_policy'):
                        from ..compile_successor import verify_review
                        verify_review(call['profile'],call['run_id'],call['review_decision'],consume=True)
                    backend = NativeSFO09Backend(**{k:v for k,v in call.items() if k not in ('timeout','state_root')})
                    directory = RestrictedSFO09Executor(backend).run_restricted(**call)
                    record = collect_sfo09(directory,package=call['package'],receipt=call['receipt'])
                    if (record['evidence_kind'] != 'observed' or record['original_status'] != 'completed' or
                            record['run_id'] != call['run_id'] or
                            record['candidate_id'] != run['strategy_id'] or
                            record['compilation_receipt_sha256'] != call['profile']['receipt_sha256']):
                        raise ValueError('sealed native capture task association mismatch')
                    size = sum(p.stat().st_size for p in directory.iterdir() if p.is_file())
                    if size > budget['max_run_artifact_bytes']:
                        raise BatchBlocked('native capture quota exceeded; capture preserved')
                    if self._usage(batch_id)+captured_bytes+size > budget['max_artifact_bytes']:
                        raise BatchBlocked('native batch capture quota exceeded; capture preserved')
                    relative=Path('runs')/key/'attempt_1'
                    result=dict(identity=task_identity(plan,key),native_run_id=call['run_id'],
                        attempt_sha256=record['artifacts']['attempt.json'],capture=record)
                    self._write(plan['manifest'],relative/'native_result.json',result,relative)
                    with self._db() as db:
                        _,state=self._native_plan(db,batch_id)
                        task=state['runs'][key]; task['status']='completed'
                        task['attempts'][-1].update(status='completed',result_sha256=fingerprint(result),capture_bytes=size)
                        self._save(db,batch_id,state); active=None
                with self._db() as db:
                    _,state=self._native_plan(db,batch_id)
                    state['status']='completed';self._save(db,batch_id,state)
                return deepcopy(state)
            except BaseException as error:
                with self._db() as db:
                    _,state=self._native_plan(db,batch_id)
                    if active is not None:
                        task=state['runs'][active];task['status']='interrupted'
                        task['attempts'][-1]['status']='interrupted'
                        task['requires_reconciliation']=True
                    state.update(status='interrupted' if active else 'blocked',error_type=type(error).__name__)
                    self._save(db,batch_id,state)
                raise
