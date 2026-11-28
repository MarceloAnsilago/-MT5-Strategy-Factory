"""Synthetic journals and static MQL contracts, never native behavior/parity."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from strategy_factory.analysis import read_artifact, read_text_artifact
from strategy_factory.generator import render, audit_source, TELEMETRY_VERSION
from strategy_factory.prepare import prepare, main as prepare_cli
from strategy_factory.telemetry import read_telemetry, render_run_set, validate_run_set
from strategy_factory.validate_package import validate_package

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / 'MQL5/Experts/MT5StrategyFactory/Generated/g1_ff2190c4549a31aa/spec.json'
SCENARIO = ROOT / 'config/generator/offline_scenario.example.json'
RUN = 'local_' + 'a' * 32
META = render(read_artifact(SPEC), version=TELEMETRY_VERSION)[2]
IDENTITY = f"candidate={META['candidate_id']} run={RUN} spec={META['spec_sha256']}"


def journal(orders=(), *, trades='0', deals='0', rejected=0, errors=0, halted=0):
    lines = ['SFO09 INIT ' + IDENTITY]
    for action, sent, code, confirmed in orders:
        lines.append(f'SFO09 ORDER {IDENTITY} action={action} sent={sent} retcode={code} deal=1 order=2 confirmed={confirmed}')
    if halted:
        lines.append('SFO09 HALT ' + IDENTITY)
    for key, value in (('net_profit', '-2.82'), ('trades', trades), ('deals', deals)):
        lines.append(f'SFO09 STAT {IDENTITY} name={key} value={value}')
    buys = sum(o[0] == 'buy' and o[3] for o in orders)
    sells = sum(o[0] == 'sell' and o[3] for o in orders)
    close_requests = sum(o[0] == 'close' for o in orders)
    closes = sum(o[0] == 'close' and o[3] for o in orders)
    lines.append(f'SFO09 END {IDENTITY} requests={len(orders)} rejected={rejected} errors={errors} buys={buys} sells={sells} close_requests={close_requests} closes={closes} halted={halted}')
    return '\n'.join(lines)


def read(text):
    return read_telemetry(text, run_id=RUN, candidate_id=META['candidate_id'], spec_sha256=META['spec_sha256'])


class GeneratedTelemetryTests(unittest.TestCase):
    def test_legacy_prepared_package_matches_frozen_stage1_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'old'
            prepare(read_artifact(SPEC), read_artifact(SCENARIO), output_root=root)
            before = {p.name: p.read_bytes() for p in root.iterdir()}
            result = validate_package(root)
            self.assertEqual(result['manifest_sha256'], 'dfe7f56228eec9016ae1c8ccec80d5599630518b5b7db414bbdf07c6fdaae67b')
            self.assertEqual(result['candidate']['source_sha256'], '4741ade1f856db724c591de8817fdc4ebb739a159f554658f4d11be52a8d0b8f')
            self.assertEqual(before, {p.name: p.read_bytes() for p in root.iterdir()})

    def test_new_cli_package_validates_without_post_preparation_edit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'new'
            with redirect_stdout(io.StringIO()):
                prepare_cli(['--spec', str(SPEC), '--scenario', str(SCENARIO), '--output', str(root),
                             '--generator-version', TELEMETRY_VERSION])
            before = {p.name: p.read_bytes() for p in root.iterdir()}
            result = validate_package(root)
            self.assertEqual(result['candidate']['generator_version'], TELEMETRY_VERSION)
            self.assertEqual(result['native_admission'], 'blocked')
            self.assertEqual(before, {p.name: p.read_bytes() for p in root.iterdir()})
            self.assertNotIn('InpRunId', read_artifact(root / 'scenario.json'))

    def test_versions_are_distinct_and_legacy_default_stable(self):
        spec = read_artifact(SPEC)
        old = render(spec)
        new = render(spec, version=TELEMETRY_VERSION)
        self.assertEqual(old, render(spec, version='1.0.0'))
        self.assertNotEqual(old[2]['source_sha256'], new[2]['source_sha256'])
        self.assertNotEqual(old[2]['template_sha256'], new[2]['template_sha256'])
        self.assertEqual(old[2]['spec_sha256'], new[2]['spec_sha256'])
        self.assertNotIn('input ', old[1])

    def test_controlled_input_only_and_guards_before_requests(self):
        source = render(read_artifact(SPEC), version=TELEMETRY_VERSION)[1]
        self.assertTrue(audit_source(source, version=TELEMETRY_VERSION))
        for extra in ('input int Other=0;', 'input\tint Other=0;', 'sinput int Other=0;'):
            with self.assertRaises(ValueError):
                audit_source(source + '\n' + extra, version=TELEMETRY_VERSION)
        with self.assertRaises(ValueError):
            audit_source(source.replace('input string InpRunId="";', ''), version=TELEMETRY_VERSION)
        self.assertIn('StringLen(InpRunId)!=38', source)
        self.assertIn('StringSubstr(InpRunId,0,6)!="local_"', source)
        self.assertIn("c>='a' && c<='f'", source)
        self.assertIn('!MQLInfoInteger(MQL_OPTIMIZATION) && ValidRunId()', source)
        init = source.split('int OnInit()')[1].split('bool ClosedBuffer')[0]
        self.assertLess(init.index('if(!TesterOnly())'), init.index('g_trade.SetExpertMagicNumber'))
        for block, sender in ((source.split('void Enter(')[1].split('void OnTick()')[0], 'g_trade.Buy('),
                              (source.split('bool CloseOwned(')[1].split('void Enter(')[0], 'g_trade.PositionClose(')):
            self.assertLess(block.index('if(!TesterOnly()'), block.index(sender))
            self.assertLess(block.index('g_requests++'), block.index(sender))
        cleanup = source.split('void OnDeinit(')[1].split('double Statistic(')[0]
        self.assertNotIn('g_trade.', cleanup)
        self.assertNotIn('SFO09 END', cleanup)
        self.assertIn('Statistic(STAT_TRADES)', source)
        self.assertIn('Statistic(STAT_DEALS)', source)

    def test_set_roundtrip_with_existing_text_reader(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'attempt.set'
            path.write_bytes(render_run_set(RUN))
            self.assertEqual(validate_run_set(read_text_artifact(path), run_id=RUN), RUN)

    def test_set_invalid_id_and_extra_inputs_rejected(self):
        for rid in ('', 'local_' + 'A' * 32, RUN + '\n', 'local_abc', 'remote_' + 'a' * 32):
            with self.subTest(rid=rid), self.assertRaises(ValueError):
                render_run_set(rid)
        for text in ('InpRunId=wrong\n', render_run_set(RUN).decode() + 'Other=1\n',
                     'InpRunId=' + RUN + '||x\n', render_run_set(RUN).decode() * 2):
            with self.assertRaises(ValueError):
                validate_run_set(text, run_id=RUN)

    def test_zero_operations_requires_complete_statistics(self):
        result = read(journal())
        self.assertTrue(result['zero_operations_proven'])
        self.assertTrue(result['zero_ea_requests_proven'])
        self.assertEqual(result['counts']['requests'], 0)
        self.assertFalse(result['native_execution_approved'])
        missing = read(journal(trades='UNAVAILABLE', deals='UNAVAILABLE'))
        self.assertFalse(missing['zero_operations_proven'])
        self.assertIsNone(missing['trades'])
        with self.assertRaises(ValueError):
            read('')

    def test_ea_closes_are_not_tester_deals_or_final_liquidations(self):
        result = read(journal([('buy', 1, 10009, 1), ('close', 1, 10009, 1), ('sell', 1, 10009, 1)], trades='2', deals='4'))
        self.assertEqual(result['counts']['requests'], 3)
        self.assertEqual(result['counts']['close_requests'], 1)
        self.assertEqual(result['counts']['closes'], 1)
        self.assertEqual(result['deals'], 4)
        self.assertIsNone(result['tester_final_liquidations'])

    def test_rejection_partial_and_state_error_are_distinct(self):
        for code in (10006, 10010):
            result = read(journal([('close', 1, code, 0)], rejected=1, halted=1))
            self.assertEqual(result['counts']['close_requests'], 1)
            self.assertEqual(result['counts']['closes'], 0)
        result = read(journal([('buy', 1, 10009, 0)], errors=1, halted=1))
        self.assertEqual(result['counts']['errors'], 1)
        self.assertEqual(result['counts']['rejected'], 0)

    def test_divergent_identity(self):
        for old, new in ((RUN, 'local_' + 'b' * 32), (META['candidate_id'], 'other'),
                         (META['spec_sha256'], 'f' * 64)):
            with self.assertRaisesRegex(ValueError, 'identity mismatch'):
                read(journal().replace(old, new))

    def test_missing_or_duplicate_end_and_init(self):
        text = journal()
        for changed in ('\n'.join(text.splitlines()[:-1]), text + '\n' + text.splitlines()[-1],
                        text + '\n' + text.splitlines()[0], '\n'.join(text.splitlines()[1:])):
            with self.assertRaises(ValueError):
                read(changed)

    def test_malformed_duplicate_statistics_and_count_mismatch(self):
        text = journal()
        for changed in (text.replace('requests=0', 'requests=1'), text.replace('name=trades value=0', 'name=trades value=-1'),
                        text.replace('SFO09 END', text.splitlines()[1] + '\nSFO09 END'),
                        text.replace('name=deals', 'name=unknown')):
            with self.assertRaises(ValueError):
                read(changed)

    def test_prefixed_journal_lines_and_foreign_sfo08_lines(self):
        text = '\n'.join('Core 01\t' + line for line in journal().splitlines())
        self.assertTrue(read(text + '\nSFO08 ignored by separate reader')['zero_operations_proven'])

    def test_rehashed_new_source_cannot_add_an_input(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'prepared'
            manifest = prepare(read_artifact(SPEC), read_artifact(SCENARIO), output_root=root, generator_version=TELEMETRY_VERSION)
            source = root / manifest['candidate']['source_file']
            source.write_bytes(source.read_bytes() + b'\ninput int Other=0;\n')
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            manifest['candidate']['source_sha256'] = digest
            manifest['artifact_sha256'][source.name] = digest
            (root / 'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'deterministic source mismatch'):
                validate_package(root)
