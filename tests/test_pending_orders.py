"""Independent manual price/time/quantity oracles for O12.8D synthetic policy."""
import unittest
from dataclasses import replace
from decimal import Decimal, Context, localcontext
import test_market_simulation as f
import test_order_intents as a
from strategy_factory import pending_orders_v1 as d


def source(kind='stop', side='buy', count=1, *, validity=None, expressions=None, definition=None,
           req=None, observations=(), price_policy='reject'):
    book, decision, md = a.fixture(definition=definition, req=req)
    if observations:
        decision = replace(decision, inputs=(replace(decision.inputs[0], capture=a.m.Capture(req, observations)),))
    activation = '13' if side == 'buy' else '9'
    limit = '9' if kind == 'limit' and side == 'buy' else '13' if kind == 'limit' else '11'
    roles = () if kind == 'market' else ('limit',) if kind == 'limit' else ('activation', 'limit') if kind == 'stop_limit' else ('activation',)
    prices = expressions or tuple((role, a.m.Literal(activation if role == 'activation' else limit, 'price', 'PETR4')) for role in roles)
    specs = tuple(a.spec(md, key='pending-'+str(n), order_type=kind, side=side, prices=prices, price_policy=price_policy,
                         validity=validity or a.o.Validity('gtc')) for n in range(count))
    result = book.publish(decision, specs)
    assert result.status == 'created', result.reason
    return d.b.IntentSource(book._engine.definition, book._engine.consumer, (md,), ((decision, specs),)), result.intents


def policy(**kw):
    execution = kw.pop('execution', f.policy())
    return replace(d.Policy(execution, 'reject_marketable', 'pullback', 'next_observation', 'gtc_only'), **kw)


def fixture(kind='stop', side='buy', count=1, *, fill='FOK', p=None, limits=None, src=None):
    src, ins = src or source(kind, side, count)
    model = d.Model(src, opt_in=True, **(limits or {}))
    command = d.Admission('admission', f.instant(ins[0], 0), 3, 'test-sequence',
        tuple(f.c.Ticket(i.identity, fill, n) for n, i in enumerate(ins)), p or policy())
    q0 = f.quote(ins[0], 0)
    tape = f.tape(ins[0], (q0,), until=0)
    return model, command, tape, src, ins


def quote(i, ms, **kw):
    return f.quote(i, ms, **dict(dict(ask_liquidity='ask-'+str(ms), bid_liquidity='bid-'+str(ms)), **kw))


def evaluate(model, i, prior_rows, ms, **kw):
    o = quote(i, ms, **kw)
    tape = f.tape(i, tuple(prior_rows)+(o,), until=ms)
    command = d.Evaluation('evaluate-'+str(ms), f.instant(i, ms), o.observation_id)
    return model.evaluate(command, tape), command, tape


class PendingAcceptance(unittest.TestCase):
    def admitted(self, *args, **kw):
        m, command, tape, src, ins = fixture(*args, **kw)
        result = m.admit(command, tape)
        self.assertEqual(result.status, 'admitted', result.reason)
        self.assertEqual(result.states[0].executed, 0)
        return m, command, tape, src, ins

    def test_A_buy_stop_waiting(self):
        m, _, t, _, ins = self.admitted()
        x, _, _ = evaluate(m, ins[0], t.rows, 1000)
        self.assertEqual(x.status, 'waiting'); self.assertFalse(x.events)

    def test_B_buy_stop_activated(self):
        m, _, t, _, ins = self.admitted()
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, ask='13', bid='12.95')
        self.assertEqual(x.status, 'activated'); self.assertEqual(x.states[0].execution, 'activated')
        self.assertEqual(len(x.activations), 1)

    def test_C_sell_stop_waiting(self):
        m, _, t, _, ins = self.admitted(side='sell')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000)
        self.assertEqual(x.status, 'waiting'); self.assertFalse(x.activations)

    def test_D_sell_stop_activated(self):
        m, _, t, _, ins = self.admitted(side='sell')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='9', ask='9.05')
        self.assertEqual(x.status, 'activated'); self.assertEqual(x.states[0].executed, 0)

    def test_E_buy_limit(self):
        m, _, t, _, ins = self.admitted('limit')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='8.95', ask='9')
        self.assertEqual(x.status, 'evaluated', x.reason); self.assertEqual(x.states[0].average_price, 9)

    def test_F_sell_limit(self):
        m, _, t, _, ins = self.admitted('limit', 'sell')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='13', ask='13.05')
        self.assertEqual(x.status, 'evaluated', x.reason); self.assertEqual(x.states[0].average_price, 13)

    def test_G_buy_limit_never_above(self):
        m, _, t, _, ins = self.admitted('limit')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='9', ask='9.05')
        self.assertEqual(x.status, 'waiting'); self.assertEqual(m.states[0].executed, 0)

    def test_H_sell_limit_never_below(self):
        m, _, t, _, ins = self.admitted('limit', 'sell')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='12.95', ask='13')
        self.assertEqual(x.status, 'waiting'); self.assertEqual(m.states[0].executed, 0)

    def test_I_buy_stop_limit_activation(self):
        m, _, t, _, ins = self.admitted('stop_limit')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='13.95', ask='14')
        self.assertEqual(x.status, 'activated'); self.assertTrue(x.activations[0].limit_phase)
        self.assertFalse(x.consumptions); self.assertEqual(x.states[0].executed, 0)

    def test_J_sell_stop_limit_activation(self):
        m, _, t, _, ins = self.admitted('stop_limit', 'sell')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='8', ask='8.05')
        self.assertEqual(x.status, 'activated'); self.assertTrue(x.activations[0].limit_phase)
        self.assertEqual(x.states[0].executed, 0)

    def test_K_later_limit_phase_both_sides(self):
        for side in ('buy', 'sell'):
            m, _, t, _, ins = self.admitted('stop_limit', side)
            trigger = dict(bid='12.95', ask='13') if side == 'buy' else dict(bid='9', ask='9.05')
            x, _, t1 = evaluate(m, ins[0], t.rows, 1000, **trigger)
            y, _, _ = evaluate(m, ins[0], t1.rows, 2000, bid='10.95' if side == 'buy' else '11', ask='11' if side == 'buy' else '11.05')
            self.assertEqual(y.status, 'evaluated', y.reason); self.assertEqual(y.states[0].average_price, 11)
            self.assertEqual(y.states[0].executed, 10); self.assertFalse(y.activations)
            self.assertEqual(m.orders[0].activation, x.activations[0])

    def test_L_buy_stop_gap_observed_execution(self):
        m, _, t, _, ins = self.admitted()
        x, _, t1 = evaluate(m, ins[0], t.rows, 1000, bid='14.95', ask='15')
        y, _, _ = evaluate(m, ins[0], t1.rows, 2000, bid='15.95', ask='16')
        self.assertEqual(y.status, 'evaluated', y.reason); self.assertEqual(y.states[0].average_price, 16)
        self.assertEqual(x.activations[0].stop.normalized, 13)

    def test_M_sell_stop_gap_observed_execution(self):
        m, _, t, _, ins = self.admitted(side='sell')
        _, _, t1 = evaluate(m, ins[0], t.rows, 1000, bid='8', ask='8.05')
        y, _, _ = evaluate(m, ins[0], t1.rows, 2000, bid='7', ask='7.05')
        self.assertEqual(y.states[0].average_price, 7); self.assertEqual(y.status, 'evaluated', y.reason)

    def test_N_buy_limit_gap_improvement(self):
        m, _, t, _, ins = self.admitted('limit')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='7.95', ask='8')
        self.assertEqual(x.states[0].average_price, 8); self.assertEqual(x.status, 'evaluated', x.reason)

    def test_O_sell_limit_gap_improvement(self):
        m, _, t, _, ins = self.admitted('limit', 'sell')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='14', ask='14.05')
        self.assertEqual(x.states[0].average_price, 14); self.assertEqual(x.status, 'evaluated', x.reason)

    def test_P_stop_limit_gap_no_executable_limit(self):
        m, _, t, _, ins = self.admitted('stop_limit')
        _, _, t1 = evaluate(m, ins[0], t.rows, 1000, bid='14.95', ask='15')
        x, _, _ = evaluate(m, ins[0], t1.rows, 2000, bid='15.95', ask='16')
        self.assertEqual(x.status, 'waiting'); self.assertEqual(x.states[0].execution, 'activated')
        self.assertFalse(x.consumptions)

    def test_Q_activation_never_fill_same_observation(self):
        self.test_I_buy_stop_limit_activation()

    def test_R_pre_admission_quote_not_used(self):
        m, _, t, _, ins = self.admitted()
        o = quote(ins[0], 1000, observed_at=f.instant(ins[0], -100), bid='13', ask='13.05')
        command = d.Evaluation('old', o.available_at, o.observation_id)
        # Occurrence regresses relative to the retained admission observation.
        x = m.evaluate(command, f.tape(ins[0], t.rows+(o,)))
        self.assertEqual(x.status, 'blocked'); self.assertEqual(m.states[0].execution, 'pending')

    def test_S_simultaneous_without_sequence(self):
        m, _, t, _, ins = self.admitted()
        o = quote(ins[0], 0, sequence=None)
        x = m.evaluate(d.Evaluation('simultaneous', o.available_at, o.observation_id), f.tape(ins[0], (o,), until=0))
        self.assertIn(x.status, ('rejected', 'blocked')); self.assertEqual(m.states[0].execution, 'pending')

    def test_T_duplicate_observation(self):
        m, _, t, _, ins = self.admitted()
        x, command, tape = evaluate(m, ins[0], t.rows, 1000, bid='12.95', ask='13')
        head = m._head
        self.assertEqual(m.evaluate(command, tape).status, 'idempotent')
        self.assertEqual(m.evaluate(replace(command, key='new-envelope'), tape).status, 'duplicate')
        self.assertIs(m._head, head); self.assertEqual(len(m.orders[0].activation.identity), 64)

    def test_U_divergent_command_identity(self):
        m, command, t, _, _ = self.admitted()
        head = m._head
        x = m.admit(replace(command, sequence=4), t)
        self.assertEqual(x.status, 'rejected'); self.assertIs(m._head, head)

    def test_V_missing_invalid_quote(self):
        for kw, expected in [(dict(ask=None), 'unavailable'), (dict(ask='-1'), 'rejected'), (dict(bid='12', ask='11'), 'rejected')]:
            m, _, t, _, ins = self.admitted()
            head = m._head
            x, _, _ = evaluate(m, ins[0], t.rows, 1000, **kw)
            self.assertEqual(x.status, expected, x.reason); self.assertIs(m._head, head)

    def test_W_last_not_substituted(self):
        m, _, t, _, ins = self.admitted()
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid=None, ask=None, last='14')
        self.assertEqual(x.status, 'unavailable'); self.assertFalse(x.activations)

    def test_X_known_zero_liquidity(self):
        m, _, t, _, ins = self.admitted('limit', fill='IOC')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='8.95', ask='9', ask_quantity='0')
        self.assertEqual(x.status, 'evaluated', x.reason); self.assertEqual(x.states[0].cancelled, 10)
        self.assertFalse(x.consumptions)

    def test_Y_unknown_liquidity(self):
        m, _, t, _, ins = self.admitted('limit')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='8.95', ask='9', ask_quantity=None)
        self.assertEqual(x.status, 'waiting_liquidity'); self.assertEqual(x.states[0].execution, 'pending')

    def test_Z_partial(self):
        m, _, t, _, ins = self.admitted('limit', fill='IOC')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='8.95', ask='9', ask_quantity='4')
        self.assertEqual(x.status, 'evaluated', x.reason)
        self.assertEqual((x.states[0].executed, x.states[0].cancelled), (4, 6))
        self.assertEqual(x.events[-2].kind, 'propose_cancel'); self.assertEqual(x.states[0].fills[0].quantity, 4)

    def test_AA_fok_insufficient(self):
        m, _, t, _, ins = self.admitted('limit')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='8.95', ask='9', ask_quantity='4')
        self.assertEqual(x.status, 'evaluated', x.reason); self.assertEqual(x.states[0].execution, 'rejected')
        self.assertFalse(x.consumptions)

    def test_AB_ioc_remainder(self):
        self.test_Z_partial()

    def test_AC_shared_liquidity_capacity_atomic(self):
        m, command, t, _, ins = fixture('limit', count=2, fill='IOC')
        x = m.admit(command, t)
        self.assertEqual(x.status, 'admitted', x.reason)
        head = m._head
        y, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='8.95', ask='9', ask_quantity='15')
        # A small competing IOC batch is expected to expose the inherited
        # capacity barrier, rather than obtain a new quota or partial commit.
        self.assertEqual(y.status, 'blocked', y.reason); self.assertIs(m._head, head)
        self.assertFalse(m.pools); self.assertTrue(all(s.executed == 0 for s in m.states))

    def test_AD_ambiguous_priority(self):
        m, command, t, _, ins = fixture('limit', count=2)
        command = replace(command, tickets=tuple(replace(x, priority=None) for x in command.tickets))
        self.assertEqual(m.admit(command, t).status, 'admitted')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='8.95', ask='9')
        self.assertEqual(x.status, 'blocked'); self.assertIn('priorities', x.reason)

    def test_AE_frozen_high(self):
        src = source(expressions=(('activation', a.t.Slot('signal', 'SignalHigh')),))
        m, _, _, _, ins = self.admitted(src=src)
        self.assertEqual(dict(ins[0].prices)['activation'].original, 13)
        self.assertTrue(ins[0].evidence)

    def test_AF_frozen_low(self):
        src = source(side='sell', expressions=(('activation', a.t.Slot('signal', 'SignalLow')),))
        m, command, _, _, ins = fixture(src=src)
        q = f.quote(ins[0], 0, bid='11', ask='11.05')
        self.assertEqual(m.admit(command, f.tape(ins[0], (q,), until=0)).status, 'admitted')
        self.assertEqual(dict(ins[0].prices)['activation'].original, Decimal('10.5'))

    def test_AG_percentage(self):
        expr = a.m.Op('mul', (a.t.Slot('signal', 'SignalHigh'), a.m.Literal('1.1', 'scalar')))
        _, _, _, _, ins = self.admitted(src=source(expressions=(('activation', expr),)))
        self.assertEqual(dict(ins[0].prices)['activation'].original, Decimal('14.3'))

    def test_AH_indicator_distance(self):
        import selection_fixtures as sf
        import test_operational_memory as mf
        req = a.f.cross()
        observed = mf.observation(req, sf.c.series('value'), nodes=sf.indicator('EMA', 2))
        expr = a.m.Op('sub', (a.t.Slot('signal', 'HistoricalMean'), a.m.Literal('.5', 'distance', 'PETR4')))
        src = source('limit', req=req, observations=(a.m.Observation('HistoricalMean', observed),),
                     expressions=(('limit', expr),), price_policy='nearest_half_up')
        _, _, _, _, ins = self.admitted(src=src)
        self.assertEqual(dict(ins[0].prices)['limit'].normalized, Decimal('9.95'))
        self.assertGreaterEqual(len(ins[0].evidence), 2)

    def test_minimum_reduced_percent(self):
        expr = a.m.Op('mul', (a.t.Slot('signal', 'SignalLow'), a.m.Literal('.8', 'scalar')))
        _, _, _, _, ins = self.admitted(src=source(side='sell', expressions=(('activation', expr),)))
        self.assertEqual(dict(ins[0].prices)['activation'].original, Decimal('8.4'))

    def test_historical_amplitude(self):
        expr = a.m.Op('add', (a.t.Slot('signal', 'SignalHigh'), a.t.Slot('signal', 'SignalRange')))
        _, _, _, _, ins = self.admitted(src=source(expressions=(('activation', expr),)))
        self.assertEqual(dict(ins[0].prices)['activation'].original, Decimal('15.5'))

    def test_verified_structural_level(self):
        import structural_fixtures as sf
        import test_operational_memory as mf
        req = a.f.cross()
        observed = mf.observation(req, sf.nth(side='low', l=1, r=1, lookback=1))
        src = source('limit', req=req, observations=(a.m.Observation('StructuralLevel', observed),),
                     expressions=(('limit', a.t.Slot('signal', 'StructuralLevel')),))
        m, _, _, _, ins = self.admitted(src=src)
        self.assertEqual(dict(ins[0].prices)['limit'].original, Decimal('8.5'))
        self.assertGreaterEqual(len(ins[0].evidence), 2)

    def test_old_retry_after_later_delivery(self):
        m, admission, t, _, ins = self.admitted()
        _, _, _ = evaluate(m, ins[0], t.rows, 1000)
        head = m._head
        self.assertEqual(m.admit(admission, t).status, 'idempotent')
        self.assertIs(m._head, head)

    def test_AI_metadata_incompatible(self):
        m, _, t, _, ins = self.admitted()
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, metadata='wrong')
        self.assertEqual(x.status, 'rejected'); self.assertEqual(m.states[0].execution, 'pending')

    def test_AJ_tampered_evidence(self):
        m, _, t, _, ins = self.admitted()
        o = replace(quote(ins[0], 1000), evidence='tampered')
        tape = f.tape(ins[0], t.rows)
        object.__setattr__(tape, 'rows', t.rows+(o,))
        object.__setattr__(tape, 'coverage_until', o.available_at)
        x = m.evaluate(d.Evaluation('bad', o.available_at, o.observation_id), tape)
        self.assertEqual(x.status, 'rejected')

    def test_AK_late_capacity_failure_atomic(self):
        m, _, t, _, ins = self.admitted()
        head = m._head
        m._limits = (256, 10000, 100000, 1048576)
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='12.95', ask='13')
        self.assertEqual(x.status, 'blocked'); self.assertIs(m._head, head)
        self.assertIsNone(m.orders[0].activation)

    def test_AL_combined_limits(self):
        for position, ceiling in enumerate((20, 10000, 10000, 100000)):
            m, _, t, _, ins = self.admitted()
            m._limits = tuple(ceiling if j == position else v for j, v in enumerate(m._limits))
            head = m._head
            x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='12.95', ask='13')
            self.assertEqual(x.status, 'blocked', x.reason); self.assertIs(m._head, head)

    def test_AM_replay(self):
        m, command, t, src, ins = fixture()
        admitted = m.admit(command, t)
        x, ev, t1 = evaluate(m, ins[0], t.rows, 1000, bid='12.95', ask='13')
        y, ev2, t2 = evaluate(m, ins[0], t1.rows, 2000, bid='13.95', ask='14')
        replay = d.replay(src, ((command, t), (ev, t1), (ev2, t2)), expected=(admitted, x, y), opt_in=True)
        self.assertTrue(replay['verified'], replay.get('reason')); self.assertEqual(replay['states'], m.states)

    def test_AN_future_prefix_invariance(self):
        first, command, t, src, ins = fixture()
        second = d.Model(src, opt_in=True)
        future = quote(ins[0], 1000, bid='12.95', ask='13')
        one = first.admit(command, t)
        two = second.admit(command, f.tape(ins[0], t.rows+(future,)))
        self.assertEqual(replace(one, cost=()), replace(two, cost=()))

    def test_AO_no_ohlc_trajectory(self):
        with self.assertRaises(ValueError):
            quote(fixture()[4][0], 1000, kind='ohlc')

    def test_AP_no_financial_execution(self):
        m, _, _, _, ins = self.admitted()
        self.assertIsNone(ins[0].effective_execution_price)
        self.assertEqual(m.states[0].executed, 0)
        self.assertEqual(d.VERSION, 'sf-pending-orders-1')

    def test_AQ_unsupported_validity(self):
        src = source(validity=a.o.Validity('until', until='2027-01-01T00:00:00Z'))
        m, command, t, _, _ = fixture(src=src)
        x = m.admit(command, t)
        self.assertEqual(x.status, 'rejected'); self.assertIn('validity', x.reason)
        self.assertFalse(m.orders)

    def test_AR_prior_causal_context_bound(self):
        m, command, t, src, ins = fixture()
        m.admit(command, t)
        other = d.Model(src, opt_in=True); other.admit(command, t)
        _, _, t1 = evaluate(m, ins[0], t.rows, 1000)
        # Both evaluate the same terminal observation, but only one has admitted
        # the intervening monitoring result. A missed quote cannot be skipped.
        x, _, _ = evaluate(m, ins[0], t1.rows, 2000, bid='12.95', ask='13')
        y, _, _ = evaluate(other, ins[0], t1.rows, 2000, bid='12.95', ask='13')
        self.assertEqual(x.status, 'activated'); self.assertEqual(y.status, 'unavailable')

    def test_identity_changes_with_prior_monitoring_context(self):
        m, admission, t, src, ins = self.admitted()
        other = d.Model(src, opt_in=True); other.admit(admission, t)
        _, command, t1 = evaluate(m, ins[0], t.rows, 1000)
        self.assertEqual(other.evaluate(replace(command, key='other-monitoring-context'), t1).status, 'waiting')
        x, final, t2 = evaluate(m, ins[0], t1.rows, 2000, bid='12.95', ask='13')
        y = other.evaluate(final, t2)
        self.assertEqual(y.status, 'activated'); self.assertNotEqual(x.causal_context, y.causal_context)
        self.assertNotEqual(x.identity, y.identity); self.assertNotEqual(x.activations[0].identity, y.activations[0].identity)

    def test_latency_after_activation(self):
        p = policy(execution=f.policy(latency_ms=500))
        m, _, t, _, ins = self.admitted(p=p)
        x, _, t1 = evaluate(m, ins[0], t.rows, 1000, bid='12.95', ask='13')
        self.assertEqual(x.status, 'activated')
        y, _, t2 = evaluate(m, ins[0], t1.rows, 1200, bid='13.95', ask='14')
        self.assertEqual(y.status, 'waiting'); self.assertEqual(m.states[0].executed, 0)
        z, _, _ = evaluate(m, ins[0], t2.rows, 2000, bid='14.95', ask='15')
        self.assertEqual(z.status, 'evaluated', z.reason); self.assertEqual(z.states[0].average_price, 15)

    def test_namespace_isolation(self):
        req = a.f.cross()
        ids = []
        for name in ('one', 'two'):
            changed = replace(req, consumer=replace(req.consumer, instance=name))
            m, _, _, _, _ = self.admitted(src=source(req=changed))
            ids.append(m.orders[0].identity)
        self.assertNotEqual(*ids)

    def test_already_marketable_rejected(self):
        for kind in ('stop', 'limit', 'stop_limit'):
            m, command, t, _, ins = fixture(kind)
            q = f.quote(ins[0], 0, bid='13', ask='13.05') if kind != 'limit' else f.quote(ins[0], 0, bid='8', ask='8.05')
            self.assertEqual(m.admit(command, f.tape(ins[0], (q,), until=0)).status, 'rejected')

    def test_stop_limit_relation_explicit(self):
        expr = (('activation', a.m.Literal(13, 'price', 'PETR4')), ('limit', a.m.Literal(14, 'price', 'PETR4')))
        m, command, t, _, _ = fixture(src=source('stop_limit', expressions=expr))
        self.assertEqual(m.admit(command, t).status, 'rejected')

    def test_limit_slippage_incompatible_waits(self):
        p = policy(execution=f.policy(slippage='adverse_ticks', slippage_ticks=1))
        m, _, t, _, ins = self.admitted('limit', p=p)
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='8.95', ask='9')
        self.assertEqual(x.status, 'waiting'); self.assertFalse(x.events)
        self.assertIn('incompatible', x.reason); self.assertEqual(m.states[0].remaining, 10)

    def test_missing_liquidity_does_not_prevent_activation(self):
        m, _, t, _, ins = self.admitted()
        x, _, _ = evaluate(m, ins[0], t.rows, 1000, bid='12.95', ask='13', ask_quantity=None)
        self.assertEqual(x.status, 'activated'); self.assertFalse(x.consumptions)

    def test_reject_return_and_opt_in(self):
        src, _ = source()
        with self.assertRaises(ValueError): d.Model(src)
        m, command, t, _, _ = fixture(fill='RETURN')
        self.assertEqual(m.admit(command, t).status, 'rejected')

    def test_replay_divergence_rejected(self):
        m, command, t, src, _ = fixture()
        result = m.admit(command, t)
        replay = d.replay(src, ((command, t),), expected=(replace(result, identity='wrong'),), opt_in=True)
        self.assertFalse(replay['verified'])

    def test_retained_integrity_tampering(self):
        m, _, t, _, ins = self.admitted()
        object.__setattr__(m.orders[0], 'at', '2020-01-01T00:00:00Z')
        x, _, _ = evaluate(m, ins[0], t.rows, 1000)
        self.assertEqual(x.status, 'rejected'); self.assertIn('integrity', x.reason)

    def test_decimal_context_independent(self):
        m, command, t, src, _ = fixture()
        result = m.admit(command, t)
        with localcontext(Context(prec=6)):
            other = d.Model(src, opt_in=True)
            actual = other.admit(command, t)
        self.assertEqual(replace(result, cost=()), replace(actual, cost=()))


if __name__ == '__main__':
    unittest.main()
