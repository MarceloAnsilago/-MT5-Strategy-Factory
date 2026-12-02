"""Opt-in native framing, evidence boundaries, and offline demo budget acceptance."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import test_traceability as fixtures
from test_native_history_financial import report,table
from strategy_factory.results_sfo09 import reanalyze_native_sfo09
from strategy_factory.research.experiment_native import project_demo_budget

class NativeTraceabilityTests(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.TraceabilityTests('test_requested_snapshots_are_not_effective_evidence');self.f.setUp()
        messages=[r['message'] for r in self.f.journal['records']]
        messages[0]=messages[0].replace(' (SYNTHETIC-DEMO)','')
        self.messages=messages
        self.terminal='CS\t0\t09:00:00.000\tTerminal\tMetaTrader 5 x64 build 6363 started for MetaQuotes Ltd.'

    def native(self,**kwargs):
        journal='\n'.join('CS\t0\t09:00:00.000\tCore 01\t2026.11.03 00:00:00 '+m for m in self.messages)
        return self.f.trace(journal=kwargs.pop('journal',journal),native_journal=kwargs.pop('native_journal',True),terminal_journal=kwargs.pop('terminal_journal',self.terminal),**kwargs)

    def test_frames_map_existing_native_fields_without_filling_missing_fields(self):
        result=self.native()
        for key in ('symbol','timeframe','expert','from_date','to_date','deposit','currency','leverage','model'):
            self.assertEqual(result['parameters'][key]['status'],'confirmed',key)
        self.assertTrue(result['readiness']['inputs'])
        self.assertEqual(result['inputs']['InpName']['confirmed'],'001')
        self.assertEqual(result['tester_settings']['terminal_build']['confirmed'],6363)
        self.assertEqual(result['tester_settings']['agent_build']['confirmed'],6230)
        self.assertTrue(result['tester_settings']['local_agent_observed']['confirmed'])
        self.assertFalse(result['tester_settings']['use_cloud']['confirmed'])
        for key in ('use_remote','use_local','optimization','visual'):
            self.assertIsNone(result['tester_settings'][key]['confirmed'])
        self.assertIsNone(result['parameters']['execution_delay']['confirmed'])
        self.assertIsNone(result['history']['content_sha256']['confirmed'])
        self.assertFalse(result['readiness']['cost_configuration'])

    def test_legacy_default_does_not_change_and_wrong_scope_cannot_confirm_build(self):
        old=self.native(native_journal=False)
        self.assertIsNone(old['tester_settings']['terminal_build']['confirmed'])
        wrong=self.native(journal_run_id='other-run')
        self.assertIsNone(wrong['tester_settings']['terminal_build']['confirmed'])
        self.assertFalse(wrong['readiness']['inputs'])

    def test_duplicate_inputs_and_multiple_builds_are_conflicts(self):
        self.messages.insert(2,'  InpFastPeriod=99')
        result=self.native(terminal_journal=self.terminal+'\n'+self.terminal.replace('6363','6361'))
        self.assertEqual(result['inputs']['InpFastPeriod']['status'],'conflicting')
        self.assertEqual(result['tester_settings']['terminal_build']['status'],'conflicting')
        self.assertEqual(result['classification'],'divergent')

    def test_source_spoof_or_multiple_input_blocks_do_not_confirm(self):
        result=self.native(terminal_journal=self.terminal.replace('Terminal','Tester'))
        self.assertIsNone(result['tester_settings']['terminal_build']['confirmed'])
        self.messages.append(self.messages[0])
        result=self.native()
        self.assertFalse(result['readiness']['inputs'])
        self.assertIsNone(result['tester_settings']['terminal_build']['confirmed'])

    def test_cost_amounts_require_matching_report_run_and_complete_native_history(self):
        html=table([['Inputs:','InpRunId='+self.f.run_id]])+report()
        result=self.native(report=html)
        self.assertEqual(result['costs']['commission_total']['confirmed'],0)
        self.assertEqual(result['costs']['swap_total']['confirmed'],0)
        self.assertIsNone(result['costs']['configuration_sha256']['confirmed'])
        self.assertIsNone(result['costs']['fees_total']['confirmed'])
        for text in (html.replace(self.f.run_id,'other'),html.replace('10002','broken')):
            result=self.native(report=text)
            self.assertIsNone(result['costs']['commission_total']['confirmed'])

    def test_sealed_reanalysis_refuses_synthetic_or_changed_snapshots(self):
        with patch('strategy_factory.results_sfo09.collect_sfo09',return_value={'evidence_kind':'synthetic'}):
            with self.assertRaisesRegex(ValueError,'validated_native'):reanalyze_native_sfo09('unused',package='unused',receipt='unused')
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp);(path/'profile.json').write_text('{}')
            with patch('strategy_factory.results_sfo09.collect_sfo09',return_value={'evidence_kind':'observed','capture_origin':True,'artifacts':{'profile.json':'a'*64}}):
                with self.assertRaisesRegex(ValueError,'changed_during_reanalysis'):reanalyze_native_sfo09(path,package='unused',receipt='unused')

class DemoBudgetTests(unittest.TestCase):
    def test_hundred_task_projection_keeps_worst_case_freshness_and_no_native_permission(self):
        plan=project_demo_budget(100)
        self.assertEqual(plan['tasks_per_proof_window'],4)
        self.assertEqual(plan['proof_windows'],25)
        self.assertEqual(plan['parallelism'],1)
        self.assertFalse(plan['native_execution_authorized'])
        self.assertEqual(plan['total_seconds'],21000)
        self.assertEqual(project_demo_budget(100,seconds_per_task=39.125/3)['proof_windows'],2)

    def test_boundary_and_invalid_budgets_rejected(self):
        self.assertEqual(project_demo_budget(1,seconds_per_task=840)['tasks_per_proof_window'],1)
        for kwargs in ({'seconds_per_task':841},{'seconds_per_task':float('nan')},{'refresh_seconds':True},{'proof_ttl_seconds':30}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):project_demo_budget(100,**kwargs)
        with self.assertRaises(ValueError):project_demo_budget(True)

if __name__=='__main__':unittest.main()
