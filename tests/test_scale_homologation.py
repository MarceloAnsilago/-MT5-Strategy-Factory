"""Qualification reporting must not turn partial execution into approval."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from decimal import Decimal
import unittest
import measure_scale_homologation as m


class Qualification(unittest.TestCase):
    def test_all_scale_documents_compile_with_dataset_provenance(self):
        _,_,docs=m.documents(2000)
        for name,doc in docs.items():
            with self.subTest(name=name):m.lib.compile_graph(m.lib.request(doc,profile='composition_offline'))

    def test_static_bound_matches_actual_dense_source_arrays(self):
        for n in (24,600):
            ds,_,_=m.fixture(n)
            self.assertEqual(m.static_bound(n)['lower_bound_entries'],2*len(ds._bars)+1)
        self.assertEqual(m.static_bound(10000)['status'],'static_blocked')
        self.assertEqual(m.static_bound(5000)['status'],'not_proven_blocked')

    def test_equal_numeric_value_does_not_hide_type_difference(self):
        a=SimpleNamespace(status='available',type='scalar',value=Decimal(1))
        b=SimpleNamespace(status='available',type='scalar',value=1)
        with self.assertRaises(AssertionError):m.exact(a,b)

    def test_equal_root_does_not_hide_changed_evidence(self):
        attrs={name:() for name in m.integral.PROOF_FIELDS}
        a=SimpleNamespace(status='available',type='scalar',value=Decimal(1),snapshot=SimpleNamespace(**attrs))
        attrs[m.integral.PROOF_FIELDS[-1]]=('changed',)
        b=SimpleNamespace(status='available',type='scalar',value=Decimal(1),snapshot=SimpleNamespace(**attrs))
        with self.assertRaises(AssertionError):m.exact(a,b)

    def test_failed_verification_never_qualifies_or_replays(self):
        ds,at,meta=m.fixture(24);doc=m.performance_docs(ds,meta)['simple']
        with TemporaryDirectory() as tmp,patch.object(m.g3,'verify',side_effect=m.EvidenceError('work limit')),patch.object(m.g3,'replay') as replay:
            row,result=m.sample(doc,ds,at,'g3',Path(tmp))
            self.assertIsNone(result);self.assertEqual(row['status'],'observed_blocked')
            self.assertEqual(row['phase'],'verification');replay.assert_not_called()

    def test_incomplete_repetitions_rejected(self):
        row=dict(scenario='simple',runtime='g3',instrumentation='untraced',phase='complete')
        with self.assertRaises(AssertionError):m.summarize([row,row])

    def test_historical_cells_keep_resolvable_anchors(self):
        rows=m.historical();self.assertTrue(rows)
        for row in rows:self.assertEqual(row['source_sha256_lf'],m.sha(row['source']))


if __name__=='__main__':unittest.main()
