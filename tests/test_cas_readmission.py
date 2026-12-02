"""Successor readmission: prepared package and full CAS contract, no native calls."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import test_compile_producer as fixtures
from strategy_factory.cas_native_readmission import (complete_preflight,check_preflight,
    validate_predecessor,runtime,ARTIFACTS,TRUST,PREDECESSOR,PREFLIGHT,DOMAIN)
from strategy_factory.analysis import read_artifact


class ReadmissionTests(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.ProducerTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.produced=self.f.produce()
        self.receipt=Path(self.produced['receipt'])

    def preflight(self,**kwargs):
        options=dict(temporary_root=self.f.root/'preflight',policy=self.f.backend.policy,
                     live_editor=self.f.backend.editor,live_include=self.f.backend.include_root)
        options.update(kwargs)
        return complete_preflight(self.f.package,self.receipt,self.produced['capture'],**options)

    def test_complete_preflight_before_authority_with_real_preparer_contract(self):
        with patch('subprocess.Popen',side_effect=AssertionError('native')),patch('subprocess.run',side_effect=AssertionError('native')):
            result=self.preflight()
        self.assertTrue(result['passed']);self.assertEqual(result['cas_inputs'],8)
        self.assertFalse(result['native_authority_initialized'])
        self.assertFalse(result['native_invocation_authorized'])
        check_preflight(result,self.f.package)

    def test_input_spec_directory_without_manifest_fails_before_any_authority(self):
        inputs=self.f.root/'inputs_only';inputs.mkdir()
        (inputs/'spec.json').write_text('{}')
        with self.assertRaises(ValueError):
            complete_preflight(inputs,self.receipt,self.produced['capture'],temporary_root=self.f.root/'unused')
        self.assertFalse((self.f.root/'unused').exists())

    def test_header_or_editor_drift_is_rejected(self):
        for path in (self.f.backend.editor,self.f.backend.include_root/'Trade/Trade.mqh'):
            before=path.read_bytes();path.write_bytes(before+b'DRIFT')
            with self.assertRaises(PermissionError):self.preflight()
            path.write_bytes(before)

    def test_preflight_anchor_change_or_path_substitution_is_rejected(self):
        report=self.preflight()
        with self.assertRaises(PermissionError):check_preflight(dict(report,package='other'),self.f.package)
        with self.assertRaises(PermissionError):check_preflight(dict(report,passed=False),self.f.package)
        self.f.backend.editor.write_bytes(b'TAMPER')
        with self.assertRaises(PermissionError):check_preflight(report,self.f.package)

    def predecessor(self,*,row=False):
        old=self.f.root/'old';trust=self.f.root/'old_trust';old.mkdir();trust.mkdir()
        result=dict(domain='sf-o11-3b-cas-canary-1',completed=False,native_compilations=0,backtests=0)
        (old/'execution_result.json').write_text(json.dumps(result))
        with sqlite3.connect(trust/'ledger.sqlite') as db:
            for name in ('pilot','cas_canary','events'):db.execute('CREATE TABLE '+name+'(id INTEGER)')
            if row:db.execute('INSERT INTO pilot VALUES(1)')
        (trust/'key.dpapi').write_bytes(b'SYNTHETIC ENCRYPTED KEY')
        files={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for folder in (old,trust) for p in folder.iterdir()}
        record=dict(previous_operation=result['domain'],previous_result_sha256=files[str(old/'execution_result.json')],
            files=files,native_compilations=0,backtests=0,counts=dict(pilot=0,cas_canary=0,events=0))
        return record,(old,trust)

    def test_predecessor_key_markers_and_database_preserved_read_only(self):
        record,roots=self.predecessor();before=deepcopy(record['files'])
        validate_predecessor(record,roots=roots)
        self.assertEqual(before,{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before})

    def test_previous_reservation_or_consumption_cannot_be_reset_for_successor(self):
        record,roots=self.predecessor(row=True)
        with self.assertRaises(PermissionError):validate_predecessor(record,roots=roots)
        with sqlite3.connect(roots[1]/'ledger.sqlite') as db:self.assertEqual(db.execute('SELECT count(*) FROM pilot').fetchone()[0],1)

    def test_previous_key_or_inventory_tamper_rejected(self):
        record,roots=self.predecessor();(roots[1]/'key.dpapi').write_bytes(b'changed')
        with self.assertRaises(PermissionError):validate_predecessor(record,roots=roots)

    def test_successor_domain_and_mac_scope_bind_to_predecessor(self):
        runner,Bridge=runtime()
        bridge=Bridge(self.f.root/'successor_output',trust_root=self.f.root/'successor_trust')
        self.addCleanup(bridge.close)
        scope=bridge.core.code_scope()
        self.assertEqual(scope['domain'],DOMAIN)
        self.assertEqual(len(scope['predecessor_sha256']),64)
        self.assertEqual(scope['preflight_sha256'],hashlib.sha256(PREFLIGHT.read_bytes()).hexdigest())
        self.assertNotEqual(runner.TRUST,Path('C:/Users/User/AppData/Local/MT5StrategyFactory/SFO11CASCanaryV1'))

    def test_bad_preflight_cannot_call_authority_initializer(self):
        runner,Bridge=runtime()
        bridge=Bridge(self.f.root/'successor_output',trust_root=self.f.root/'successor_trust')
        self.addCleanup(bridge.close)
        original=read_artifact
        def altered(path):
            if Path(path)==PREFLIGHT:return dict(passed=False)
            return original(path)
        parent=Bridge.__mro__[1]
        with patch('strategy_factory.cas_native_readmission.read_artifact',side_effect=altered),patch.object(parent,'create_trust') as initialize:
            with self.assertRaises(PermissionError):bridge.create_trust(test_key=b'n'*32)
            initialize.assert_not_called()
        self.assertFalse(bridge.trust_root.exists())


if __name__=='__main__':unittest.main()
