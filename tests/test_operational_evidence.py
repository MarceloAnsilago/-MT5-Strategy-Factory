"""E.1 representation only: existing B facts, independent financial oracles."""
import unittest
from dataclasses import replace
from unittest.mock import patch
import probe_order_validity_capacity as old
from test_pending_incremental import setup, scenario, f, n
from strategy_factory import operational_evidence_v1 as e


def cancellation(**limits):
    captured = []
    def factory(*args, **kw):
        _, admission, tape, source, ins = setup(*args, **kw)
        model = e.Model(source, opt_in=True, **limits)
        captured.append(model)
        return model, admission, tape, source, ins
    with patch.object(old, 'setup', factory):
        result = old.probe()
    return captured[0], result


def compare_scenario(*args):
    historical, source, ins, ops, expected = scenario(*args)
    model = e.Model(source, opt_in=True)
    actual = []
    for command, tape in ops:
        result = model.admit(command, tape) if type(command) is n.d.Admission else model.evaluate(command, tape)
        assert replace(result, cost=()) == replace(expected[len(actual)], cost=())
        actual.append(result)
    assert historical.states == model.states and historical.pools == model.pools
    return model, source, ops, tuple(actual)


class OperationalEvidenceTests(unittest.TestCase):
    def test_historical_block_unchanged(self):
        result = old.probe()
        self.assertEqual((result['status'], result['cost']['evidence_bytes']), ('blocked', 1052835))
        self.assertTrue(result['prior_head_preserved'])

    def test_cancel_recovery_manual(self):
        model, result = cancellation()
        self.assertEqual(result['status'], 'completed_lower_bound')
        self.assertLessEqual(result['cost']['evidence_bytes'], 786432)
        self.assertEqual([(s.executed, s.cancelled, s.remaining) for s in model.states], [(0, 10, 0), (0, 10, 0)])
        self.assertTrue(all(not s.fills and s.execution == 'cancelled' for s in model.states))
        self.assertEqual(model.pools, ())
        for _, book in model._head.lifecycle_books:
            self.assertEqual([a.event.kind for a in book.audits][-3:], ['propose_cancel', 'cancel_started', 'cancel_confirmed'])

    def test_cancel_replay_full_material(self):
        left, a = cancellation()
        right, z = cancellation()
        self.assertEqual(a, z)
        self.assertEqual(left._material(left._head), right._material(right._head))
        self.assertEqual(left._seal, right._seal)
        self.assertEqual(left.segments(left._budget()), right.segments(right._budget()))

    def test_two_limit_equivalence_and_replay(self):
        model, source, ops, expected = compare_scenario('limit', 2, 'IOC')
        self.assertTrue(e.replay(source, ops, expected=expected, opt_in=True)['verified'])
        self.assertEqual(sum(p.consumed for p in model.pools), 15)

    def test_mixed_equivalence_and_replay(self):
        model, source, ops, expected = compare_scenario('stop', 1, 'FOK', True)
        self.assertTrue(e.replay(source, ops, expected=expected, opt_in=True)['verified'])

    def test_market_equivalence_and_replay(self):
        _, command, tape, source, _ = f.fixture(count=2, fill='IOC', priorities=(100, 99), q=lambda i:f.quote(i, ask_quantity='15'))
        legacy = n.MarketModel(source, opt_in=True).run(command, tape)
        model = e.MarketModel(source, opt_in=True)
        actual = model.run(command, tape)
        self.assertEqual(replace(actual, cost=()), replace(legacy, cost=()))
        self.assertTrue(e.replay(source, ((command, tape),), expected=(actual,), market=True, opt_in=True)['verified'])

    def test_segment_resolution_and_tampering(self):
        model, _ = cancellation()
        segments = model.segments(model._budget())
        for segment in segments:
            self.assertEqual(model.resolve(segment, model._budget()), model._head.records[segment.ordinal])
        for altered in (replace(segments[0], digest='0'*64), replace(segments[0], ordinal=99),
                        replace(segments[0], scope='foreign'), replace(segments[-1], previous='bad')):
            with self.assertRaises(ValueError):
                model.resolve(altered, model._budget())

    def test_stream_exact_canonical_and_traffic(self):
        value = {'x': 'ação'*3000, 'y': [1, True, None]}
        budget = n.events.Budget(0, 2000000)
        digest, size = e.stream(value, budget)
        self.assertEqual(digest, n.events.digest(value))
        self.assertEqual(size, len(n.events.encoded(value)))
        self.assertEqual(budget.work, 256+(size+15)//16)
        self.assertEqual(budget.entries, 64+(size+511)//512)
        self.assertEqual(budget.serialized_traffic, size)

    def test_opt_in_and_limits(self):
        _, _, _, source, _ = setup()
        with self.assertRaises(ValueError): e.Model(source)
        with self.assertRaises(ValueError): e.Model(source, opt_in=True, max_evidence_bytes=1048577)

    def test_atomic_injected_segment_failure(self):
        model, admission, tape, source, ins = setup()
        model = e.Model(source, opt_in=True)
        head, seal = model._head, model._seal
        original = model._segments
        def fail(candidate, budget):
            if candidate is not head:
                raise ValueError('candidate segment corruption')
            return original(candidate, budget)
        with patch.object(model, '_segments', side_effect=fail):
            result = model.admit(admission, tape)
        self.assertEqual(result.status, 'rejected')
        self.assertIs(model._head, head)
        self.assertEqual(model._seal, seal)

    def test_atomic_publication_capacity(self):
        model, admission, tape, source, ins = setup()
        model = e.Model(source, opt_in=True)
        head, seal = model._head, model._seal
        original = model._commit
        def fail(*args, **kwargs):
            raise n.events.EvaluationLimitError('candidate segment quota')
        with patch.object(model, '_commit', side_effect=fail):
            result = model.admit(admission, tape)
        self.assertEqual(result.status, 'blocked')
        self.assertIs(model._head, head)
        self.assertEqual(model._seal, seal)

    def test_replay_tampered_expected(self):
        _, source, ops, expected = compare_scenario('limit', 2, 'IOC')
        changed = expected[:-1] + (replace(expected[-1], identity='tampered'),)
        self.assertFalse(e.replay(source, ops, expected=changed, opt_in=True)['verified'])

    def test_causal_segment_prefix(self):
        _, admission, tape, source, ins = setup()
        model = e.Model(source, opt_in=True)
        self.assertEqual(model.admit(admission,tape).status,'admitted')
        prefix = model.segments(model._budget())
        from test_pending_orders import evaluate
        result, _, _ = evaluate(model,ins[0],tape.rows,1000)
        self.assertEqual(result.status,'waiting')
        self.assertEqual(model.segments(model._budget())[:len(prefix)],prefix)
        self.assertEqual(model.resolve(prefix[0],model._budget()),model._head.records[0])

    def test_foreign_source_reference_rejected(self):
        model, _ = cancellation()
        head, seal = model._head, model._seal
        book = model._head.lifecycle_books[0][1]
        original = book.reference
        book.reference = replace(original, experiment='foreign')
        with self.assertRaises(ValueError):
            model._integrity(model._budget(),head)
        book.reference = original
        self.assertEqual(model._integrity(model._budget(),head),seal)

    def test_retained_audit_alteration_rejected(self):
        model, _ = cancellation()
        book = model._head.lifecycle_books[0][1]
        head = book._head
        altered = replace(head.audits[0], event=replace(head.audits[0].event,reason='altered'))
        book._head = replace(head,audits=(altered,)+head.audits[1:])
        with self.assertRaises(ValueError):
            model._integrity(model._budget(),model._head)
        book._head = head

    def test_stream_capacity_blocks_during_traversal(self):
        budget = n.events.Budget(0,2000000,max_bytes=100)
        with self.assertRaises(n.events.EvaluationLimitError):
            e.stream({'proof':'a'*1000},budget)

    def test_actual_reduced_quota_preserves_old_head(self):
        _, admission, tape, source, ins = setup()
        model = e.Model(source,opt_in=True)
        self.assertEqual(model.admit(admission,tape).status,'admitted')
        head,seal=model._head,model._seal
        prefix=model.segments(model._budget())
        model._limits=(256,2000000,100000,100000)
        from test_pending_orders import evaluate
        result,_,_=evaluate(model,ins[0],tape.rows,1000)
        self.assertEqual(result.status,'blocked')
        self.assertIs(model._head,head)
        self.assertEqual(model._seal,seal)
        model._limits=(256,2000000,100000,1048576)
        self.assertEqual(model.segments(model._budget()),prefix)


if __name__ == '__main__': unittest.main()
