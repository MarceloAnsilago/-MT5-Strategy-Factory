import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from strategy_factory.run_cas_native_canary import Storage, files

class StorageTests(unittest.TestCase):
    def test_external_run_and_receipt_are_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);rid='local_'+'a'*26
            with patch('strategy_factory.run_cas_native_canary.ROOT',root):
                storage=Storage(None,[],{})
                # Actual IDs are total length 32 (local_ plus 26 hex).
                with self.assertRaises(ValueError):storage.track_run('../escape')
                storage.track_run(rid)
                for target in storage.roots:
                    if target.suffix:
                        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b'123')
                    else:
                        target.mkdir(parents=True);(target/'capture').write_bytes(b'12345')
                self.assertEqual(sum(v[0] for v in files(storage.roots).values()),8)

