"""Independent financial assertions for the E stop gate, not E acceptance."""
import unittest
from probe_order_validity_capacity import probe


class ValidityCapacityGate(unittest.TestCase):
    def test_activated_stop_limit_cancel_has_no_partial_publication(self):
        result = probe()
        self.assertEqual(result['status'], 'blocked')
        self.assertEqual(result['reason'], 'combined evidence bytes')
        self.assertEqual(result['stage'], 'joint_publication')
        self.assertTrue(result['prior_head_preserved'])
        self.assertEqual(result['prior_states'], result['retained_states'])
        for state in result['retained_states']:
            self.assertEqual(state['execution'], 'activated')
            self.assertEqual(state['executed'], '0')
            self.assertEqual(state['remaining'], '10')
            self.assertEqual(state['fills'], [])
        for state in result['candidate_states']:
            self.assertEqual(state['execution'], 'cancelled')
            self.assertEqual(state['cancelled'], '10')
            self.assertEqual(state['remaining'], '0')
        self.assertGreater(result['cost']['evidence_bytes'], 1048576)
        self.assertLess(result['cost']['entries'], 100000)

    def test_probe_reconstruction_is_deterministic(self):
        self.assertEqual(probe(), probe())


if __name__ == '__main__':
    unittest.main()
