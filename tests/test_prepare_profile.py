"""Offline preparation and simulated telemetry; machine artifacts never required."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from strategy_factory import prepare_profile as module
from strategy_factory.compile_capture import capture_compilation, SimulatedCompilerBackend
from strategy_factory.local_profiles import checked_profile, HOMOLOGATION_001, SF_O08
from strategy_factory.prepare import prepare
from strategy_factory.telemetry import validate_run_set

RUN = 'local_' + 'a' * 32


class ReviewCompiler(SimulatedCompilerBackend):
    def invoke(self, directory, **kwargs):
        result = super().invoke(directory, **kwargs)
        result['exit_code'] = 1
        return result


class JournalBackend:
    simulated = True

    def __init__(self):
        self.calls = 0

    def invoke(self, *, inputs_set, run_id, profile):
        self.calls += 1
        validate_run_set(inputs_set.decode('ascii'), run_id=run_id)
        self.inputs = inputs_set
        record = json.loads(profile)
        candidate = record['candidate']
        identity = f"candidate={candidate['candidate_id']} run={run_id} spec={candidate['spec_sha256']}"
        lines = ['SFO09 INIT ' + identity]
        for index, action in enumerate(('buy', 'close', 'sell', 'close'), 1):
            lines.append(f'SFO09 ORDER {identity} action={action} sent=1 retcode=10009 deal={index} order={index} confirmed=1')
        for name, value in (('trades', 2), ('deals', 4), ('net_profit', -2.82)):
            lines.append(f'SFO09 STAT {identity} name={name} value={value}')
        lines.append(f'SFO09 END {identity} requests=4 rejected=0 errors=0 buys=1 sells=1 close_requests=2 closes=2 halted=0')
        return dict(inputs_set=inputs_set.decode('ascii'), journal='\n'.join(lines))


class OfflineProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.scenario = deepcopy(module._BINDING['scenario'])
        self.scenario.pop('spread')
        rule = lambda direction: dict(kind='ma_cross', fast=5, slow=20, method='EMA', direction=direction)
        self.spec = dict(schema_version='1.0', symbol='EURUSD', timeframe='M5',
            entries=dict(long=[rule('above')], short=[rule('below')]),
            exits=dict(long=[rule('below')], short=[rule('above')]),
            risk=dict(volume_mode='minimum', sl_percent=1, tp_percent=1, max_spread_points=50,
                      max_entries=100, max_holding_bars=12, deviation_points=10))
        self.package = self.root / 'package'
        prepare(self.spec, self.scenario, output_root=self.package, generator_version='1.1.0')
        self.capture = self.root / 'capture'
        compiled = capture_compilation(self.package, self.capture, backend=ReviewCompiler())
        self.receipt = self.capture / 'receipt.json'
        self.binding = dict(module._BINDING, receipt_sha256=compiled['receipt_sha256'],
                            ex5_sha256=compiled['ex5']['sha256'])
        # Only fixture receipt/binary hashes replace the production pins in tests.
        self.patch = patch.object(module, '_BINDING', self.binding)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def prepare(self, **kwargs):
        return module.prepare_profile(kwargs.get('package', self.package),
                                      kwargs.get('receipt', self.receipt), kwargs.get('scenario', self.scenario))

    def simulate(self, profile, backend):
        return module.simulate_profile(profile, package=self.package, receipt=self.receipt,
            scenario=self.scenario, run_id=RUN, backend=backend)

    def test_single_preparation_preserves_review_and_artifact_bindings(self):
        before = {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        profile = self.prepare()
        self.assertEqual(profile['compilation_status'], 'review_required')
        self.assertEqual(profile['compilation_exit_code'], 1)
        self.assertFalse(profile['divergence_accepted'])
        self.assertEqual(profile['review_scope_receipt_sha256'], self.binding['receipt_sha256'])
        self.assertEqual(profile['native_admission'], 'blocked')
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_simulated_set_roundtrip_and_telemetry_selector(self):
        backend = JournalBackend()
        with patch('subprocess.Popen', side_effect=AssertionError('native')):
            result = self.simulate(self.prepare(), backend)
        self.assertEqual(backend.calls, 1)
        self.assertEqual(backend.inputs, ('InpRunId=' + RUN + '\n').encode())
        self.assertEqual(result['evaluator'], 'sfo09_telemetry_1_1')
        self.assertEqual(result['telemetry']['counts']['requests'], 4)
        self.assertEqual(result['telemetry']['trades'], 2)
        self.assertEqual(result['compilation_status'], 'review_required')
        self.assertFalse(result['native_execution_authorized'])

    def test_swapped_package_rejected(self):
        other = self.root / 'other'
        prepare(self.spec, dict(self.scenario, deposit=20000), output_root=other, generator_version='1.1.0')
        with self.assertRaises(ValueError):
            self.prepare(package=other)

    def test_swapped_binary_rejected_even_if_receipt_rehashed(self):
        record = json.loads(self.receipt.read_text())
        binary = self.capture / record['ex5']['path']
        binary.write_bytes(b'substituted binary')
        with self.assertRaises(ValueError):
            self.prepare()
        import hashlib
        record['ex5']['sha256'] = hashlib.sha256(binary.read_bytes()).hexdigest()
        self.receipt.write_text(json.dumps(record), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'not pinned'):
            self.prepare()

    def test_swapped_requested_scenario_rejected(self):
        for key, value in (('symbol', 'GBPUSD'), ('timeframe', 'H1'), ('deposit', 20000),
                           ('to_date', '2023-11-03'), ('model', 'every tick')):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.prepare(scenario=dict(self.scenario, **{key: value}))

    def test_modified_profile_and_non_simulated_backend_rejected(self):
        profile = self.prepare()
        profile['native_admission'] = 'allowed'
        backend = JournalBackend()
        with self.assertRaises(ValueError):
            self.simulate(profile, backend)
        backend.simulated = False
        with self.assertRaises(ValueError):
            self.simulate(self.prepare(), backend)
        self.assertEqual(backend.calls, 0)

    def test_transport_and_journal_identity_mismatch_rejected(self):
        backend = JournalBackend()
        original = backend.invoke
        def altered_set(**kwargs):
            captured = original(**kwargs)
            captured['inputs_set'] = 'InpRunId=wrong\n'
            return captured
        backend.invoke = altered_set
        with self.assertRaises(ValueError):
            self.simulate(self.prepare(), backend)
        def altered_journal(**kwargs):
            captured = original(**kwargs)
            captured['journal'] = captured['journal'].replace(RUN, 'local_' + 'b' * 32)
            return captured
        backend.invoke = altered_journal
        with self.assertRaises(ValueError):
            self.simulate(self.prepare(), backend)

    def test_no_native_allowlist_change(self):
        self.assertIs(checked_profile(HOMOLOGATION_001), HOMOLOGATION_001)
        self.assertIs(checked_profile(SF_O08), SF_O08)
        with self.assertRaisesRegex(ValueError, 'unreviewed_execution_profile'):
            checked_profile(self.prepare())

    def test_acceptance_cannot_be_applied_to_another_receipt(self):
        record = json.loads(self.receipt.read_text())
        record['compiler']['version'] = 'different declaration'
        self.receipt.write_text(json.dumps(record), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'not pinned'):
            self.prepare()
