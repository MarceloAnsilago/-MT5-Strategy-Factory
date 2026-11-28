"""Restricted launch boundary tested with temporary simulated installation state."""
from copy import deepcopy
import json
from pathlib import Path
import time
import unittest
from unittest.mock import patch

from strategy_factory.capture_sfo09 import SyntheticAttemptBackend, finalize_attempt
from strategy_factory.dedicated_sfo09 import (RestrictedSFO09Executor, NativeSFO09Backend,
    _scope, runtime_profile, _is_dedicated_capture, _verify_launch_inputs)
from strategy_factory.local_tester import DATA, INSTALLATION, BUILD, EXE_SHA256
from strategy_factory.results import sha, persist
from strategy_factory.results_sfo09 import collect_sfo09
import test_prepare_profile as fixtures


class SimulatedDedicatedBackend:
    simulated = True

    def __init__(self, root, profile, mode='valid'):
        self.lock_path = root/'simulated.lock'
        self.profile = profile
        self.mode = mode
        self.calls = 0

    def inspect(self):
        return dict(installation=str(INSTALLATION),data=str(DATA),origin_matches=True,busy=False,
                    demo_verified=True,startup_safe=True,ea_exists=True,build=BUILD,exe_sha256=EXE_SHA256,
                    ea_sha256=self.profile['ex5']['sha256'],source_sha256=self.profile['source_sha256'])

    def launch(self, directory, *, timeout, context, guard=None):
        assert guard is not None and guard.stream is not None
        _verify_launch_inputs(directory,self.profile)
        self.calls += 1
        self.directory = directory
        if self.mode == 'interrupt':
            raise InterruptedError('synthetic launch interruption')

    def collect(self, directory):
        rid = directory.name
        profile = self.profile
        data = SyntheticAttemptBackend().invoke(inputs_set=(directory/'inputs.set').read_bytes(),
            run_id=rid,profile=json.dumps(profile))
        runtime = runtime_profile(profile)
        terminal = f'{DATA}\n{rid}\\tester.ini\nbuild {BUILD} started'
        start = (f"EURUSD,M5: testing of Experts\\{runtime.expert.relative_to(DATA/'MQL5/Experts')} "
                 'from 2023.11.01 00:00 to 2023.11.02 00:00 started')
        tester = '\n'.join(['automatic testing started',start,'1 minutes OHLC ticks generating',
            'cloud network mode is off',data['journal'],'automatic testing finished','Test passed'])
        report = data['report']
        if self.mode == 'wrong_report':
            report = report.decode('utf-16').replace(rid,'local_'+'f'*32).encode('utf-16')
        if self.mode == 'incomplete_report':
            report = report.decode('utf-16').replace('Total Deals:','Unknown:').encode('utf-16')
        if self.mode == 'missing_report':
            report = None
        return dict(terminal=terminal,tester=tester,report=report,quiescent=True,
            report_fresh=self.mode != 'reused_report', evidence_kind='observed',
            raw_journal_chunks=[dict(source='logs/fixture.log',offset=100,data=terminal.encode('utf-16')),
                dict(source='Tester/logs/fixture.log',offset=200,data=tester.encode('utf-16'))])


class RestrictedDedicatedTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.OfflineProfileTests('test_no_native_allowlist_change')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.profile = self.fixture.prepare()
        self.root = self.fixture.root/'attempts'
        self.root.mkdir()
        self.backend = SimulatedDedicatedBackend(self.root,self.profile)
        self.rid = 'local_'+'e'*32
        self.auth = dict(_scope(self.profile,self.rid),authorized=True)
        self.review = dict(receipt_sha256=self.profile['receipt_sha256'],exit_code=1,
                           decision='accept_this_receipt_divergence')
        self.confirmation = dict(confirmed=True,scenario=self.profile['scenario'])

    def run_case(self, **changes):
        args = dict(package=self.fixture.package,receipt=self.fixture.receipt,scenario=self.fixture.scenario,
            run_id=self.rid,state_root=self.root,authorization=self.auth,review_decision=self.review,
            scenario_confirmation=self.confirmation)
        args.update(changes)
        profile = args.pop('profile',self.profile)
        return RestrictedSFO09Executor(self.backend).run_restricted(profile,**args)

    def test_no_authorization_no_inspection_or_launch(self):
        with patch.object(self.backend,'inspect',side_effect=AssertionError('inspection')):
            with self.assertRaisesRegex(PermissionError,'authorization_required'):
                self.run_case(authorization=None)
        self.assertEqual(self.backend.calls,0)

    def test_original_receipt_pending_review_is_blocked(self):
        with self.assertRaisesRegex(PermissionError,'pending_explicit_review'):
            self.run_case(review_decision=None)
        self.assertEqual(self.backend.calls,0)
        self.assertEqual(self.profile['compilation_status'],'review_required')
        self.assertFalse(self.profile['divergence_accepted'])

    def test_review_cannot_accept_different_receipt(self):
        with self.assertRaises(PermissionError):
            self.run_case(review_decision=dict(self.review,receipt_sha256='f'*64))
        self.assertEqual(self.backend.calls,0)

    def test_unconfirmed_or_changed_scenario_is_blocked(self):
        with self.assertRaises(PermissionError):
            self.run_case(scenario_confirmation=None)
        with self.assertRaises(ValueError):
            self.run_case(scenario=dict(self.fixture.scenario,deposit=9999))
        self.assertEqual(self.backend.calls,0)

    def test_profile_and_binary_swaps_are_blocked(self):
        profile = deepcopy(self.profile)
        profile['ex5']['sha256'] = 'f'*64
        with self.assertRaises(ValueError):
            self.run_case(profile=profile)
        Path(self.profile['compiled_path']).write_bytes(b'synthetic swapped binary')
        with self.assertRaises(ValueError):
            self.run_case()
        self.assertEqual(self.backend.calls,0)

    def test_retained_reservation_is_simulated_only_and_never_released(self):
        self.backend.lock_path.write_bytes(b'retained simulated reservation')
        with self.assertRaisesRegex(PermissionError,'reservation_retained'):
            self.run_case()
        self.assertEqual(self.backend.lock_path.read_bytes(),b'retained simulated reservation')
        self.assertEqual(self.backend.calls,0)

    def test_simulation_refuses_operational_lock_path_without_opening_it(self):
        self.backend.lock_path = Path('C:/estrategia/runs/.sf_local_tester.lock')
        with patch('strategy_factory.dedicated_sfo09.InstallationLock',side_effect=AssertionError('reservation access')):
            with self.assertRaisesRegex(ValueError,'must_not_access_operational'):
                self.run_case()
        self.assertEqual(self.backend.calls,0)

    def test_simulated_dedicated_capture_inputs_ranges_and_catalog(self):
        with patch('subprocess.Popen',side_effect=AssertionError('native')):
            directory = self.run_case()
        record = collect_sfo09(directory,package=self.fixture.package,receipt=self.fixture.receipt)
        self.assertEqual(self.backend.calls,1)
        self.assertEqual(record['evidence_kind'],'synthetic')
        self.assertEqual(record['compilation_status'],'review_required')
        self.assertFalse(record['divergence_accepted'])
        self.assertEqual(record['report']['metrics']['deals'],4)
        hashes = json.loads((directory/'source_hashes.json').read_text())
        for interval in hashes['journal_ranges']:
            self.assertEqual(sha((directory/interval['artifact']).read_bytes()),interval['sha256'])
        self.assertIn('sf_o09_'+self.rid[6:]+'.set',(directory/'tester.ini').read_text())
        self.assertFalse(self.backend.lock_path.exists())
        db = self.root/'catalog.sqlite'
        self.assertEqual(persist(db,record)['status'],'imported')
        self.assertEqual(persist(db,record)['status'],'already_imported')

    def test_reused_wrong_missing_or_incomplete_report_keeps_partial_capture(self):
        for index,mode in enumerate(('reused_report','wrong_report','incomplete_report','missing_report')):
            self.backend = SimulatedDedicatedBackend(self.root,self.profile,mode)
            self.backend.lock_path = self.root/(mode+'.lock')
            self.rid = 'local_'+str(index)*32
            self.auth = dict(_scope(self.profile,self.rid),authorized=True)
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.run_case()
            directory = self.root/self.rid
            self.assertTrue((directory/'tester.journal.txt').exists())
            self.assertFalse((directory/'attempt.json').exists())
            self.assertEqual(self.backend.calls,1)
            self.assertTrue(self.backend.lock_path.exists())

    def test_changed_ini_after_preflight_is_blocked(self):
        original = self.backend.inspect
        def inspect():
            path = self.root/self.rid/'tester.ini'
            path.write_text('changed synthetic INI',encoding='utf-8')
            return original()
        self.backend.inspect = inspect
        with self.assertRaisesRegex(ValueError,'inputs_changed'):
            self.run_case()
        self.assertEqual(self.backend.calls,0)

    def test_redirected_input_is_rejected_before_backend_launch(self):
        original = Path.is_symlink
        with patch.object(Path,'is_symlink',lambda path:path.name=='inputs.set' or original(path)):
            with self.assertRaisesRegex(ValueError,'redirected package path'):
                self.run_case()
        self.assertEqual(self.backend.calls,0)

    def test_flag_change_cannot_promote_synthetic_capture_to_observed(self):
        directory = self.run_case()
        manifest = json.loads((directory/'attempt.json').read_text())
        manifest['evidence_kind'] = 'observed'
        (directory/'attempt.json').write_text(json.dumps(manifest),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'dedicated capture origin'):
            collect_sfo09(directory,package=self.fixture.package,receipt=self.fixture.receipt)
        self.assertFalse(_is_dedicated_capture(dict(evidence_kind='observed')))
        with self.assertRaises(PermissionError):
            finalize_attempt(directory,self.profile,package=self.fixture.package,
                receipt=self.fixture.receipt,evidence_kind='observed',dedicated=True,
                native_capture=dict(evidence_kind='observed'))

    def test_fake_non_simulated_backend_cannot_issue_observed(self):
        self.backend.simulated = False
        with self.assertRaisesRegex(PermissionError,'dedicated_backend_required'):
            self.run_case()
        self.assertEqual(self.backend.calls,0)

    def test_native_constructor_is_blocked_before_any_windows_access(self):
        with patch.object(NativeSFO09Backend,'_initialize',side_effect=AssertionError('Windows access')) as initialize:
            with self.assertRaises(PermissionError):
                NativeSFO09Backend(self.profile,package=self.fixture.package,receipt=self.fixture.receipt,
                    scenario=self.fixture.scenario,run_id=self.rid)
            initialize.assert_not_called()

    def test_native_instance_cannot_switch_approved_run_scope(self):
        backend = NativeSFO09Backend.__new__(NativeSFO09Backend)
        backend._authorized = True
        backend._binding = self.profile
        backend._approved_run_id = 'local_'+'a'*32
        backend._launch_count = 0
        context = dict(package=self.fixture.package,receipt=self.fixture.receipt,scenario=self.fixture.scenario,
            run_id=self.rid,authorization=self.auth,review_decision=self.review,scenario_confirmation=self.confirmation)
        with patch.object(backend,'inspect',side_effect=AssertionError('Windows access')):
            with self.assertRaisesRegex(PermissionError,'one_specific_native_attempt'):
                backend.launch(self.root/self.rid,timeout=1,context=context)

    def test_native_launch_also_requires_held_installation_guard(self):
        backend = NativeSFO09Backend.__new__(NativeSFO09Backend)
        backend._authorized = True
        backend._binding = self.profile
        backend._approved_run_id = self.rid
        backend._launch_count = 0
        context = dict(package=self.fixture.package,receipt=self.fixture.receipt,scenario=self.fixture.scenario,
            run_id=self.rid,authorization=self.auth,review_decision=self.review,scenario_confirmation=self.confirmation)
        with patch.object(backend,'inspect',side_effect=AssertionError('Windows access')):
            with self.assertRaisesRegex(PermissionError,'installation_guard_required'):
                backend.launch(self.root/self.rid,timeout=1,context=context)

    def test_native_binding_refuses_relocated_binary_before_windows_initialization(self):
        with patch.object(NativeSFO09Backend,'_initialize',side_effect=AssertionError('Windows access')) as initialize:
            with self.assertRaisesRegex(ValueError,'exact_reviewed_destination'):
                NativeSFO09Backend(self.profile,package=self.fixture.package,receipt=self.fixture.receipt,
                    scenario=self.fixture.scenario,run_id=self.rid,authorization=self.auth,
                    review_decision=self.review,scenario_confirmation=self.confirmation)
            initialize.assert_not_called()

    def test_dedicated_envelope_is_issued_only_by_backend_collection_and_checks_exit(self):
        # Low-level Windows collection is replaced; only temporary report bytes are read.
        from strategy_factory.local_process import NativeLocalBackend
        from unittest.mock import Mock
        data = self.root/'mocked_data'
        data.mkdir()
        raw = b'SYNTHETIC report bytes for envelope contract'
        (data/(self.rid+'.htm')).write_bytes(raw)
        backend = NativeSFO09Backend.__new__(NativeSFO09Backend)
        backend.data = data
        backend._launch_context = self.rid
        backend._launched_directory = self.root/self.rid
        backend._launch_count = 1
        backend._launch_started = time.time()-1
        backend.process = Mock(pid=123)
        backend.process.poll.return_value = 0
        captured = dict(terminal='',tester='',report=None,raw_report=raw,
            raw_hashes={'report':sha(raw)},quiescent=True,raw_journal_chunks=[])
        with patch.object(NativeLocalBackend,'collect',side_effect=lambda *args,**kwargs:deepcopy(captured)):
            result = backend.collect(self.root/self.rid)
            self.assertTrue(_is_dedicated_capture(result))
            self.assertEqual(result._run_id,self.rid)
            self.assertTrue(result['report_fresh'])
            backend.process.poll.return_value = None
            self.assertFalse(backend.collect(self.root/self.rid)['quiescent'])

    def test_observed_completion_contract_with_all_windows_boundaries_mocked(self):
        # Exercise the real adapter/envelope/finalizer, replacing only Windows I/O
        # and fixed state paths. This fixture is not evidence of a native run.
        from strategy_factory.local_process import NativeLocalBackend, require_fresh_report
        from unittest.mock import Mock
        producer = SimulatedDedicatedBackend(self.root,self.profile)
        native = NativeSFO09Backend.__new__(NativeSFO09Backend)
        native._binding = self.profile
        native.profile = runtime_profile(self.profile)
        native._authorized = True
        native._approved_run_id = self.rid
        native._launch_count = 0
        native.lock_path = self.root/'mocked_native.lock'
        native.data = self.root/'mocked_data'
        (native.data/'MQL5/Profiles/Tester').mkdir(parents=True)
        native.installation = self.root/'mocked_installation'
        native.installation.mkdir()
        native.inspect = Mock(side_effect=producer.inspect)
        native.process = Mock(pid=321)
        native.process.poll.return_value = 0
        raw = {}
        def launch_prepared(instance, directory, *, timeout, stage):
            require_fresh_report(instance.data/(self.rid+'.htm'),instance.installation/(self.rid+'.htm'))
            stage()
            captured = producer.collect(directory)
            (instance.data/(self.rid+'.htm')).write_bytes(captured['report'])
            raw.update(captured,raw_report=captured['report'],raw_hashes={'report':sha(captured['report'])})
        with patch('strategy_factory.dedicated_sfo09._NATIVE_STATE_ROOT',self.root), \
             patch.object(NativeLocalBackend,'lock_path',native.lock_path), \
             patch.object(NativeLocalBackend,'_launch_prepared',new=launch_prepared), \
             patch.object(NativeLocalBackend,'collect',side_effect=lambda *a,**kw:deepcopy(raw)), \
             patch('subprocess.Popen',side_effect=AssertionError('native process')):
            # Keep a separate simulated data producer; no native launch or collect I/O.
            directory = RestrictedSFO09Executor(native).run_restricted(self.profile,
                package=self.fixture.package,receipt=self.fixture.receipt,scenario=self.fixture.scenario,
                run_id=self.rid,state_root=self.root,authorization=self.auth,review_decision=self.review,
                scenario_confirmation=self.confirmation)
            record = collect_sfo09(directory,package=self.fixture.package,receipt=self.fixture.receipt)
        self.assertEqual(record['evidence_kind'],'observed')
        self.assertEqual(record['compilation_status'],'review_required')
        self.assertFalse(record['divergence_accepted'])
        self.assertTrue((self.root/'receipts'/(self.rid+'.sfo09.json')).exists())

    def test_package_swap_is_blocked_before_launch(self):
        other = self.fixture.root/'other_package'
        from strategy_factory.prepare import prepare
        prepare(self.fixture.spec,dict(self.fixture.scenario,deposit=20000),
                output_root=other,generator_version='1.1.0')
        with self.assertRaises(ValueError):
            self.run_case(package=other)
        self.assertEqual(self.backend.calls,0)

    def test_interruption_retains_reservation_and_available_capture_without_manifest(self):
        self.backend.mode = 'interrupt'
        with self.assertRaises(InterruptedError):
            self.run_case()
        directory = self.root/self.rid
        self.assertEqual(self.backend.calls,1)
        self.assertTrue(self.backend.lock_path.exists())
        self.assertTrue((directory/'tester.journal.txt').exists())
        self.assertFalse((directory/'attempt.json').exists())

    def test_forged_origin_without_independent_receipt_cannot_promote_synthetic(self):
        directory = self.run_case()
        origin = json.loads((directory/'capture_origin.json').read_text())
        origin.update(producer='NativeSFO09Backend',evidence_kind='observed')
        (directory/'capture_origin.json').write_text(json.dumps(origin),encoding='utf-8')
        manifest = json.loads((directory/'attempt.json').read_text())
        manifest['evidence_kind'] = 'observed'
        manifest['artifact_sha256']['capture_origin.json'] = sha((directory/'capture_origin.json').read_bytes())
        marker = dict(run_id=self.rid,producer='NativeSFO09Backend',invocation_limit=1,consumed=True,
                      launch_inputs_sha256=origin['launch_inputs_sha256'])
        (directory/'backend_launch.json').write_text(json.dumps(marker),encoding='utf-8')
        manifest['artifact_sha256']['backend_launch.json'] = sha((directory/'backend_launch.json').read_bytes())
        (directory/'attempt.json').write_text(json.dumps(manifest),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'independent dedicated capture receipt mismatch'):
            collect_sfo09(directory,package=self.fixture.package,receipt=self.fixture.receipt)

    def test_interval_bytes_cannot_be_swapped_even_with_manifest_rehashed(self):
        directory = self.run_case()
        chunk = directory/'journal_range_001.bin'
        chunk.write_bytes(b'swapped interval')
        manifest = json.loads((directory/'attempt.json').read_text())
        manifest['artifact_sha256'][chunk.name] = sha(chunk.read_bytes())
        (directory/'attempt.json').write_text(json.dumps(manifest),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'interval integrity'):
            collect_sfo09(directory,package=self.fixture.package,receipt=self.fixture.receipt)
