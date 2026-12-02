"""Restricted SF-O09 launch/capture preparation. No native CLI or implicit approval."""
import time
from pathlib import Path, PureWindowsPath
import tempfile

from .analysis import read_artifact, write_artifact
from .local_process import NativeLocalBackend
from .local_profiles import ExecutionProfile
from .local_tester import (DATA, LocalTesterExecutor, InstallationLock, regular_path,
                          render_dedicated_ini, _preflight_snapshot, _evaluate_capture)
from .prepare import _destination, _write
from .prepare_profile import prepare_profile, native_expert
from .results import sha
from .results_sfo09 import _text
from .telemetry import read_telemetry, render_run_set, validate_run_id, validate_run_set
from .validate_package import _file, _json


NATIVE_EXPERT = DATA / 'MQL5/Experts/MT5StrategyFactory/SFO09/Compile_g1_7c8b8c987b584dbb_001/MT5SF_G_7c8b8c987b584dbb.ex5'
_NATIVE_STATE_ROOT = Path('C:/estrategia/runs')
_CAPTURE_SEAL = object()


class _DedicatedCapture(dict):
    pass


def _is_dedicated_capture(value):
    return type(value) is _DedicatedCapture and getattr(value, '_seal', None) is _CAPTURE_SEAL


def _scope(profile, run_id):
    return dict(run_id=run_id, candidate_id=profile['candidate']['candidate_id'],
                package_manifest_sha256=profile['package_manifest_sha256'],
                receipt_sha256=profile['receipt_sha256'], ex5_sha256=profile['ex5']['sha256'],
                scenario=profile['scenario'])


def validate_launch_gate(profile, *, package, receipt, scenario, run_id,
                         authorization=None, review_decision=None, scenario_confirmation=None):
    """Three separate explicit decisions; never rewrite original review_required."""
    validate_run_id(run_id)
    if not isinstance(authorization, dict) or authorization.get('authorized') is not True:
        raise PermissionError('specific_attempt_authorization_required')
    expected = prepare_profile(package, receipt, scenario)
    if profile != expected or authorization != dict(_scope(expected, run_id), authorized=True):
        raise ValueError('profile_artifacts_or_attempt_scope_changed')
    if review_decision != dict(receipt_sha256=expected['receipt_sha256'], exit_code=1,
                               decision='accept_this_receipt_divergence'):
        if isinstance(review_decision,dict) and review_decision.get('decision') in ('accept_authenticated_pilot_policy','accept_authenticated_successor_policy'):
            from .compile_successor import verify_review
            verify_review(expected,run_id,review_decision)
        else:
            raise PermissionError('compilation_receipt_still_pending_explicit_review')
    if scenario_confirmation != dict(confirmed=True, scenario=expected['scenario']):
        raise PermissionError('dedicated_scenario_confirmation_required')
    return expected


def runtime_profile(profile):
    return ExecutionProfile('restricted_sfo09_telemetry_1_1', native_expert(profile),
                            profile['source_sha256'], profile['ex5']['sha256'], True)


def render_restricted_ini(profile, run_id):
    from .tester import BacktestConfig
    return render_dedicated_ini(BacktestConfig(expert=str(native_expert(profile)), **profile['scenario']),
        run_id+'.htm', inputs_name='sf_o09_'+run_id[6:]+'.set')


def _verify_launch_inputs(directory, profile):
    saved = _json(_file(directory,'launch_inputs.json'))
    inputs = {name:_file(directory,name) for name in ('tester.ini','inputs.set','request.json','profile.json')}
    if saved != {name:sha(data) for name,data in inputs.items()}:
        raise ValueError('prepared_launch_inputs_changed')
    if _json(inputs['profile.json']) != profile or _json(inputs['request.json']) != profile['scenario']:
        raise ValueError('prepared_profile_changed')
    if inputs['tester.ini'] != render_restricted_ini(profile, directory.name).encode():
        raise ValueError('prepared_ini_changed')
    validate_run_set(inputs['inputs.set'].decode('ascii'), run_id=directory.name)


def _safe_snapshot(value):
    return {key:value.get(key) for key in ('installation','data','origin_matches','busy',
        'demo_verified','startup_safe','ea_exists','ea_sha256','source_sha256','build','exe_sha256')}


class NativeSFO09Backend(NativeLocalBackend):
    """Exact dedicated adapter. Construction already requires all three decisions.

    No Windows initialization occurs in offline tests. It reuses the dedicated
    inspection, launch/poll loop and journal interval collection, not a shell.
    """
    def __init__(self, profile, *, package, receipt, scenario, run_id,
                 authorization=None, review_decision=None, scenario_confirmation=None):
        self._binding = validate_launch_gate(profile, package=package, receipt=receipt,
            scenario=scenario, run_id=run_id, authorization=authorization,
            review_decision=review_decision, scenario_confirmation=scenario_confirmation)
        if PureWindowsPath(profile['compiled_path']) != native_expert(profile):
            raise ValueError('native_binary_outside_exact_reviewed_destination')
        self.profile = runtime_profile(profile)
        self._authorized = True
        self._initialize()
        self._launch_context = None
        self._launched_directory = None
        self._launch_count = 0
        self._approved_run_id = run_id

    def inspect(self):
        snapshot = super().inspect()
        editor_count = int(self._powershell(
            "@(Get-CimInstance Win32_Process -Filter \"name = 'metaeditor64.exe'\" | "
            "Where-Object { $_.ExecutablePath -eq 'C:\\estrategia\\infra\\mt5-factory\\MetaEditor64.exe' "
            "-or -not $_.ExecutablePath }).Count"))
        if editor_count:
            snapshot['busy'] = True
        return snapshot

    def launch(self, directory, *, timeout, context, guard=None):
        if getattr(self,'_authorized',False) is not True:
            raise PermissionError('native_backend_not_authorized')
        validate_launch_gate(self._binding, **context)
        if self._launch_count or directory.name != context['run_id'] or directory.name != self._approved_run_id:
            raise PermissionError('one_specific_native_attempt_only')
        if (type(guard) is not InstallationLock or guard.stream is None or
                guard.path != NativeLocalBackend.lock_path or
                guard.digest != sha(regular_path(guard.path).read_bytes()) or
                read_artifact(guard.path).get('run_id') != directory.name):
            raise PermissionError('installation_guard_required')
        if directory.parent != _NATIVE_STATE_ROOT:
            raise ValueError('native_output_directory_not_allowed')
        _verify_launch_inputs(directory, self._binding)
        if _preflight_snapshot(self.inspect(), self.profile) is not None:
            raise PermissionError('prelaunch_identity_changed')
        write_artifact(directory/'backend_launch.json',dict(run_id=directory.name,
            producer='NativeSFO09Backend',invocation_limit=1,consumed=True,
            launch_inputs_sha256=sha((directory/'launch_inputs.json').read_bytes())))
        def stage():
            content = _file(directory,'inputs.set')
            validate_run_set(content.decode('ascii'), run_id=directory.name)
            destination = regular_path(self.data/'MQL5/Profiles/Tester'/('sf_o09_'+directory.name[6:]+'.set'))
            with destination.open('xb') as stream:
                stream.write(content)
        self._launch_count = 1
        self._launch_context = directory.name
        self._launched_directory = directory
        self._launch_started = time.time()
        return self._launch_prepared(directory, timeout=timeout, stage=stage)

    def collect(self, directory):
        if (self._launch_count != 1 or self._launch_context != directory.name or
                getattr(self,'_launched_directory',None) != directory):
            raise PermissionError('no_bound_native_launch')
        captured = super().collect(directory, preserve_raw=True)
        exit_code = self.process.poll()
        captured['quiescent'] = captured['quiescent'] and exit_code is not None
        captured['process_result'] = dict(pid=self.process.pid, exit_code=exit_code,
            terminated=exit_code is not None, started_at_epoch=self._launch_started,
            captured_at_epoch=time.time())
        raw_report = captured.pop('raw_report')
        report = regular_path(self.data/(directory.name+'.htm'))
        captured['report_fresh'] = (raw_report is not None and report.stat().st_mtime >= self._launch_started)
        if raw_report is not None and sha(raw_report) != captured['raw_hashes'].get('report'):
            raise ValueError('report_changed_during_collection')
        captured['report'] = raw_report
        captured['evidence_kind'] = 'observed'
        value = _DedicatedCapture(captured)
        value._seal = _CAPTURE_SEAL
        value._run_id = directory.name
        value._directory = directory
        return value


class RestrictedSFO09Executor(LocalTesterExecutor):
    """Separate closed path; legacy run()/allowlist remain unchanged."""
    def run_restricted(self, profile, *, package, receipt, scenario, run_id, state_root,
                       authorization=None, review_decision=None, scenario_confirmation=None, timeout=120):
        context = dict(package=package, receipt=receipt, scenario=scenario, run_id=run_id,
                       authorization=authorization, review_decision=review_decision,
                       scenario_confirmation=scenario_confirmation)
        profile = validate_launch_gate(profile, **context)
        simulated = self.backend.simulated is True
        if not simulated and type(self.backend) is not NativeSFO09Backend:
            raise PermissionError('dedicated_backend_required_for_observed_capture')
        if type(timeout) not in (int,float) or not 0 < timeout <= 600:
            raise ValueError('invalid_timeout')
        root = regular_path(state_root)
        lock_path = Path(self.backend.lock_path).absolute()
        if simulated:
            temporary = Path(tempfile.gettempdir()).resolve()
            if not lock_path.is_relative_to(temporary) or not root.resolve().is_relative_to(temporary) or not lock_path.resolve().is_relative_to(temporary):
                raise ValueError('simulation_must_not_access_operational_reservation')
        elif root != _NATIVE_STATE_ROOT or lock_path != NativeLocalBackend.lock_path:
            raise ValueError('native_state_or_reservation_not_dedicated')
        directory = _destination(root/run_id)
        directory.mkdir()
        lock = InstallationLock(lock_path)
        acquired = launched = completed = False
        try:
            _write(directory/'inputs.set', render_run_set(run_id))
            _write(directory/'tester.ini', render_restricted_ini(profile,run_id).encode())
            write_artifact(directory/'profile.json', profile)
            write_artifact(directory/'request.json', profile['scenario'])
            write_artifact(directory/'launch_inputs.json', {name: sha((directory/name).read_bytes())
                for name in ('tester.ini','inputs.set','request.json','profile.json')})
            acquired = lock.acquire(directory, input_names=('request.json','tester.ini','profile.json','inputs.set'))
            if not acquired:
                raise PermissionError('installation_reservation_retained_or_busy')
            _verify_launch_inputs(directory,profile)
            before = self.backend.inspect()
            write_artifact(directory/'execution_before.json',_safe_snapshot(before))
            if _preflight_snapshot(before,runtime_profile(profile)) is not None:
                raise PermissionError('dedicated_preflight_failed')
            write_artifact(directory/'invocation.json', dict(run_id=run_id, simulation=simulated,
                evidence_kind='synthetic' if simulated else 'capture_pending', invocation_limit=1, consumed=True,
                authorization=authorization, review_decision=review_decision, scenario_confirmation=scenario_confirmation))
            # Final gate under the installation guard, immediately before backend launch.
            validate_launch_gate(profile,**context)
            _verify_launch_inputs(directory,profile)
            launched = True
            self.backend.launch(directory,timeout=timeout,context=context,guard=lock)
            captured = self.backend.collect(directory)
            observed = not simulated and _is_dedicated_capture(captured)
            if not simulated and not observed:
                raise PermissionError('native_capture_provenance_missing')
            if simulated:
                captured = dict(captured,evidence_kind='synthetic')
            kind = 'observed' if observed else 'synthetic'
            self._capture(directory,captured,preserve_raw=True)
            if captured.get('report_fresh') is not True or not captured.get('raw_journal_chunks'):
                raise ValueError('fresh_report_and_journal_intervals_required')
            from .tester import BacktestConfig
            config = BacktestConfig(expert=str(native_expert(profile)),**profile['scenario'])
            report = _text(captured['report']) if isinstance(captured['report'],bytes) else captured['report']
            after = self.backend.inspect()
            write_artifact(directory/'execution_after.json',_safe_snapshot(after))
            outcome = _evaluate_capture(config,run_id,captured['terminal'],captured['tester'],report,
                final_snapshot=after,quiescent=captured['quiescent'],profile=runtime_profile(profile),
                telemetry_evaluator=lambda journal: read_telemetry(journal,run_id=run_id,
                    candidate_id=profile['candidate']['candidate_id'],spec_sha256=profile['candidate']['spec_sha256']))
            write_artifact(directory/'evaluation.json',dict(outcome,evidence_kind=kind))
            if outcome['status'] != 'completed':
                raise ValueError(outcome['reason'])
            write_artifact(directory/'result.json', dict(run_id=run_id,status='simulated' if simulated else 'completed',
                reason=outcome['reason'],evidence_kind=kind))
            write_artifact(directory/'capture_origin.json',dict(run_id=run_id,evidence_kind=kind,
                producer='NativeSFO09Backend' if observed else 'simulated_dedicated_backend',
                launch_inputs_sha256=sha((directory/'launch_inputs.json').read_bytes()),
                process_result=captured.get('process_result'), report_fresh=True))
            from .capture_sfo09 import finalize_attempt
            finalize_attempt(directory,profile,package=package,receipt=receipt,evidence_kind=kind,
                             dedicated=True,native_capture=captured if observed else None)
            completed = True
            return directory
        except Exception as error:
            if launched and not (directory/'source_hashes.json').exists():
                try:
                    partial = self.backend.collect(directory)
                    if simulated:
                        partial = dict(partial,evidence_kind='synthetic')
                    if simulated or _is_dedicated_capture(partial):
                        self._capture(directory,partial,preserve_raw=True)
                except Exception:
                    pass
            write_artifact(directory/'capture_failure.json',dict(run_id=run_id,simulation=simulated,
                invocation_count=int(launched),error_type=type(error).__name__,
                lock_retained=bool(launched) if acquired else None,
                reservation_state='retained_after_launch' if acquired and launched else
                    ('released_without_launch' if acquired else 'not_acquired_or_busy')))
            raise
        finally:
            try:
                if acquired and (completed or not launched):
                    lock.release()
            finally:
                lock.close()
