"""Adversarial coverage of the exact authorized documentary exception."""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import subprocess
import unittest
from historical_document_boundary import DOCUMENT,REVISION,SHA256_LF,ROOT,exclude_authorized_document
import test_selections as selections
import test_factory_integration as integration


class DocumentaryBoundary(unittest.TestCase):
    def guards(self):
        return (selections.SelectionAcceptance('test_CF_frozen_contracts'),
                integration.EvidenceDiagnostics('test_no_native_runtime_changes'))

    def test_exact_approved_document_only(self):
        self.assertEqual(sha256((ROOT/DOCUMENT).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),SHA256_LF)
        self.assertEqual(exclude_authorized_document([DOCUMENT,'docs/unapproved.md']),['docs/unapproved.md'])
        parent=subprocess.check_output(['git','show',REVISION+'^:'+DOCUMENT],cwd=ROOT).replace(b'\r\n',b'\n')
        current=(ROOT/DOCUMENT).read_bytes().replace(b'\r\n',b'\n')
        self.assertTrue(current.startswith(parent));self.assertNotEqual(current,parent)

    def test_unauthorized_document_append_detected_by_both_guards(self):
        original=Path.read_bytes
        def tampered(path):
            raw=original(path)
            return raw+b'\nUnauthorized future change\n' if path==ROOT/DOCUMENT else raw
        for guard in self.guards():
            with self.subTest(guard=guard.id()),patch.object(Path,'read_bytes',tampered):
                with self.assertRaisesRegex(AssertionError,'unauthorized RESEARCH_STATUS'):
                    getattr(guard,guard._testMethodName)()

    def test_document_deletion_is_not_exempt(self):
        original=Path.read_bytes
        def missing(path):
            if path==ROOT/DOCUMENT:raise FileNotFoundError(path)
            return original(path)
        with patch.object(Path,'read_bytes',missing):
            with self.assertRaises(FileNotFoundError):exclude_authorized_document([DOCUMENT])

    def test_other_document_and_runtime_changes_still_rejected(self):
        original=subprocess.check_output
        for guard in self.guards():
            for path in ('docs/unapproved.md','strategy_factory/library_executor_v8.py'):
                def altered(command,*args,**kwargs):
                    if command[:2]==['git','diff']:return path+'\n'
                    return original(command,*args,**kwargs)
                with self.subTest(guard=guard.id(),path=path),patch.object(subprocess,'check_output',altered):
                    with self.assertRaises(AssertionError):getattr(guard,guard._testMethodName)()

    def test_selection_test_future_edit_still_rejected(self):
        # This tests the dependent AST/hash guard without changing the workspace.
        original=Path.read_bytes
        def tampered(path):
            raw=original(path)
            return raw+b'\n# Unapproved future test edit\n' if path==ROOT/'tests/test_selections.py' else raw
        with patch.object(Path,'read_bytes',tampered):
            with self.assertRaises(AssertionError):
                integration.IntegratedCausality('test_test_correction_only_one_method').test_test_correction_only_one_method()


if __name__=='__main__':unittest.main()
