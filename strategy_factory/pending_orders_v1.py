"""O12.8D: bounded, opt-in synthetic pending orders, never broker execution.

Financial states/transitions are exclusively lifecycle B. Each changed bridge is
rebuilt from A and its complete producer manifest; no B financial state is patched.
The rematerialized audit root is certified against the previous D context, not
presented as an unchanged B manifest. All reconstruction costs remain charged.
"""
from dataclasses import dataclass, replace
from datetime import timedelta
from decimal import Decimal, Context, localcontext
from . import market_simulation_v1 as c

b = c.lifecycle
events, memory, intents = c.events, c.memory, c.intents
VERSION = 'sf-pending-orders-1'
BRIDGE_VERSION = 'sf-pending-lifecycle-projection-1'


@dataclass(frozen=True)
class Policy:
    execution: c.Policy
    admission: str
    stop_limit_relation: str
    activation_fill: str
    validity: str
    version: str = VERSION

    def __post_init__(self):
        if type(self.execution) is not c.Policy:
            raise ValueError('explicit C execution policy required')
        self.execution.__post_init__()
        if (self.version, self.admission, self.stop_limit_relation,
                self.activation_fill, self.validity) != (
                VERSION, 'reject_marketable', 'pullback', 'next_observation', 'gtc_only'):
            raise ValueError('explicit supported pending policies required')


@dataclass(frozen=True)
class Admission:
    key: str
    at: str
    sequence: int | None
    sequence_domain: str
    tickets: tuple
    policy: Policy


@dataclass(frozen=True)
class Evaluation:
    key: str
    as_of: str
    observation_id: str


@dataclass(frozen=True)
class Activation:
    identity: str
    intent: str
    observation: str
    occurred_at: str
    available_at: str
    limit_phase: str | None
    stop: object
    limit: object


@dataclass(frozen=True)
class Order:
    identity: str
    intent: str
    admission: str
    ticket: c.Ticket
    policy: Policy
    at: str
    sequence: int | None
    sequence_domain: str
    activation: Activation | None = None
    last_observation: c.Observation | None = None
    attempted: bool = False


@dataclass(frozen=True)
class Result:
    status: str
    reason: str
    identity: str = ''
    causal_context: str = ''
    observation: c.Observation | None = None
    activations: tuple = ()
    events: tuple = ()
    states: tuple = ()
    prices: tuple = ()
    consumptions: tuple = ()
    bridge_roots: tuple = ()
    cost: tuple = ()
    origin: str = 'pending_model_simulation'
    producer: str = VERSION


@dataclass(frozen=True)
class _Record:
    command: object
    prefix: str
    result: Result


@dataclass(frozen=True)
class _Head:
    records: tuple = ()
    pools: tuple = ()
    lifecycle_books: tuple = ()
    watermark: str | None = None
    prefix: str | None = None
    orders: tuple = ()


class Model(c.Model):
    """One sequential volatile experiment; market tickets may share its pools."""

    def __init__(self, source, *, opt_in=False, **limits):
        super().__init__(source, opt_in=opt_in, **limits)
        self._head = _Head()
        budget = self._budget()
        self._resident(budget, self._head)
        self._seal = self._integrity(budget, self._head)
        # The additional empty-head seal has a real combined construction cost.
        initial = dict(self.creation_cost)
        budget.charge(initial['work'], initial['entries'], initial['evidence_bytes'])
        budget.references += initial['evidence_references']
        if budget.references > 4096:
            raise b.LifecycleError('blocked', 'combined creation references', c._cost(budget))
        self.creation_cost = c._cost(budget)

    def _material(self, head):
        return (VERSION, super()._material(head), getattr(head, 'orders', ()))

    def _record_count(self, head):
        return super()._record_count(head) + len(getattr(head, 'orders', ())) + sum(
            len(r.result.activations) for r in head.records)

    @property
    def orders(self):
        return self._head.orders

    def _context(self, budget):
        value = (VERSION, self._head.records, self.pools, self.orders,
                 self._head.watermark, self._head.prefix,
                 tuple((ids, book.audit_root) for ids, book in self._head.lifecycle_books))
        c._charge(budget, value)
        return events.digest(events.plain(value))

    def _price_quote(self, o, i):
        # Reuse C's price, metadata and liquidity validation, without making
        # liquidity availability a precondition for observing a trigger.
        c._observation_schema(o)
        if o != c.observation(o):
            raise ValueError('altered observation evidence')
        if o.origin != 'synthetic':
            raise ValueError('synthetic quotes only')
        if o.market_open is not True or o.continuous is not True:
            raise c._Outcome('unavailable', 'market or continuity unavailable')
        probe = replace(o, bid_quantity=Decimal(0), ask_quantity=Decimal(0),
                        bid_liquidity='validation-only', ask_liquidity='validation-only')
        base, *_ = super()._quote(probe, i)
        for q in (o.bid_quantity, o.ask_quantity):
            if q is not None:
                with localcontext(Context(prec=160)):
                    if q < 0 or q % i.metadata.step:
                        raise ValueError('invalid liquidity quantity')
        return base

    @staticmethod
    def _condition(i, base, role):
        level = dict(i.prices)[role].normalized
        if role == 'activation':
            return base >= level if i.side == 'buy' else base <= level
        return base <= level if i.side == 'buy' else base >= level

    def _check_tape(self, tape, at, budget):
        if type(tape) is not c.Tape or type(tape.rows) is not tuple or len(tape.rows) > 128:
            raise ValueError('bounded original C tape required')
        budget.charge(1024 * len(tape.rows), 64 * len(tape.rows))
        budget.references += len(tape.rows)
        tape.__post_init__()
        c._charge(budget, tape)
        if (tape.provider, tape.dataset, tape.revision) != (
                self._source.metadata[0].provider, self._source.consumer.dataset,
                self._source.consumer.revision):
            raise ValueError('tape source mismatch')
        if not memory.stamp(tape.coverage_from) <= at <= memory.stamp(tape.coverage_until):
            raise c._Outcome('unavailable', 'insufficient coverage')
        rows = tape.prefix(at)[-1]
        if len(rows) + self._record_count(self._head) > self._limits[0] or budget.references > 4096:
            raise events.EvaluationLimitError('combined tape records/references')
        for left, right in zip(rows, rows[1:]):
            if (memory.stamp(right.observed_at) < memory.stamp(left.observed_at) or
                    memory.stamp(right.available_at) < memory.stamp(left.available_at)):
                raise c._Outcome('blocked', 'out-of-order observations')
            if memory.stamp(right.observed_at) == memory.stamp(left.observed_at):
                if (left.sequence is None or right.sequence is None or
                        left.sequence_domain != right.sequence_domain or right.sequence <= left.sequence):
                    raise c._Outcome('blocked', 'simultaneous observations lack causal order')
        return rows, events.digest(events.plain(tape.prefix(at)))

    def _event(self, i, order, kind, n, at, execution, *, quantity=None, price=None, reason=None):
        cancel = kind in ('propose_cancel', 'cancel_confirmed')
        identity = events.digest((VERSION, execution, order.identity, kind, n))
        request = 'local:' + events.digest((order.admission, i.identity, 'cancel' if cancel else 'request'))
        attempt = 'local:' + events.digest((order.admission, i.identity, 'cancel-attempt' if cancel else 'attempt'))
        return b.Event(identity, i.identity, b.order_identity(i), i.consumer.strategy, i.consumer.instance,
            i.instrument, i.metadata.identity, kind, at, at, n, request=request, attempt=attempt,
            venue_order=None if kind in ('propose_send', 'request_started', 'ack') else
                'synthetic:' + events.digest((order.admission, i.identity, 'venue')),
            fill_id='synthetic:' + events.digest((execution, i.identity, 'fill')) if kind == 'fill' else None,
            quantity=quantity, unit=i.quantity.unit if quantity is not None else None, price=price, reason=reason)

    def _bridge_pending(self, owners, prior, rows, execution, budget):
        """Rematerialize B with unchanged prior event bytes plus this batch.

        B's initial root binds the full manifest. Its new root can therefore differ
        even for replayed old events. D certifies both old and new roots explicitly.
        """
        old = () if prior is None else tuple(a.event for a in prior.audits)
        name = 'pending:' + execution if prior is None else prior._fixtures[0].name
        provenance = VERSION + ':' + execution if prior is None else prior._fixtures[0].provenance
        # B binds venue identity to its producer source. Keep that source and all
        # prior event bytes stable while extending its rematerialized manifest.
        fx = b.fixture(name, provenance, old + tuple(rows))
        fixtures = (fx,)
        if len(fx.rows) > 128:
            raise events.EvaluationLimitError('bounded pending manifests')
        reserve = self._limits[0] - self._record_count(self._head) - len(rows) * 2 - len(owners)
        if reserve < 1:
            raise events.EvaluationLimitError('combined pending bridge records')
        limits = dict(max_records=reserve, max_work=budget.limit-budget.work,
            max_entries=budget.max_entries-budget.entries, max_evidence_bytes=budget.max_bytes-budget.bytes)
        if min(limits.values()) < 1:
            raise events.EvaluationLimitError('pending bridge reservation')
        book = b.Book(self._source, fixtures,
            b.Policy('contiguous_sequence', 'quarantine', 'quarantine', 'block', 'half_even'),
            opt_in=True, **limits)
        self._add(budget, book.creation_cost)
        for event in fx.rows:
            book._limits = (reserve, budget.limit-budget.work, budget.max_entries-budget.entries,
                            budget.max_bytes-budget.bytes+getattr(budget, 'bridge_peak', 0))
            if min(book._limits) < 1:
                raise events.EvaluationLimitError('combined pending transition reservation')
            result = book.apply(event, at=event.available_at)
            self._add(budget, result.cost)
            if result.status == 'blocked':
                raise events.EvaluationLimitError(result.reason)
            if result.status != 'applied':
                raise ValueError('pending B projection: ' + result.reason)
        if prior and any(book.state(i) != prior.state(i) for i in owners
                         if not any(e.intent == i for e in rows)):
            raise ValueError('unaffected B state changed')
        return book, fx.rows[len(old):], (None if prior is None else prior.audit_root, book.audit_root, fx.identity)

    def _commit(self, command, prefix, at, result, orders, pools, books, budget):
        head = _Head(self._head.records + (_Record(command, prefix, result),), pools, books, at, prefix, orders)
        self._resident(budget, head)
        seal = self._integrity(budget, head)
        self._head, self._seal = head, seal
        return replace(result, cost=c._cost(budget))

    def admit(self, admission, tape):
        return self._run(admission, tape, admission=True)

    def evaluate(self, evaluation, tape):
        return self._run(evaluation, tape, admission=False)

    def run(self, request, tape):
        raise ValueError('D uses explicit admit/evaluate; C.run contract is not substituted')

    def _run(self, command, tape, *, admission):
        budget = None
        try:
            budget = self._budget()
            self._resident(budget, self._head)
            if self._integrity(budget, self._head) != self._seal:
                raise ValueError('retained pending integrity mismatch')
            if type(command) is not (Admission if admission else Evaluation):
                raise ValueError('typed pending command required')
            events.identifier(command.key)
            at = memory.stamp(command.at if admission else command.as_of)
            rows, prefix = self._check_tape(tape, at, budget)
            previous = next((r for r in self._head.records if r.command.key == command.key), None)
            if previous:
                if previous.command != command or previous.prefix != prefix:
                    raise ValueError('command identity reused with divergent content')
                return replace(previous.result, status='idempotent', cost=c._cost(budget))
            if self._head.watermark:
                if at < self._head.watermark:
                    raise ValueError('causal delivery moved backwards')
                if events.digest(events.plain(tape.prefix(self._head.watermark))) != self._head.prefix:
                    raise ValueError('previous causal quote prefix changed')
            c._charge(budget, (command, tape.prefix(at)))
            context = self._context(budget)
            execution = events.digest((VERSION, events.plain(command), prefix, context))
            if admission:
                return self._admit(command, rows, prefix, at, context, execution, budget)
            return self._evaluate(command, rows, prefix, at, context, execution, budget)
        except c._Outcome as exc:
            return Result(exc.status, exc.reason, cost=c._cost(budget))
        except b.LifecycleError as exc:
            if budget is not None:
                try:
                    self._add(budget, exc.cost)
                except events.EvaluationLimitError:
                    return Result('blocked', 'combined failed pending bridge', cost=c._cost(budget))
            return Result(exc.status, exc.reason, cost=c._cost(budget))
        except events.EvaluationLimitError as exc:
            return Result('blocked', str(exc), cost=c._cost(budget))
        except (ValueError, TypeError, KeyError, AttributeError, memory.DecimalException) as exc:
            return Result('rejected', str(exc), cost=c._cost(budget))
        finally:
            self.last_cost = dict(c._cost(budget))

    def _admit(self, request, rows, prefix, at, context, execution, budget):
        if type(request.policy) is not Policy:
            raise ValueError('explicit pending policy required')
        request.policy.__post_init__()
        events.identifier(request.sequence_domain)
        if request.sequence is not None and (type(request.sequence) is not int or not 0 <= request.sequence <= 100000):
            raise ValueError('bounded admission sequence')
        if (type(request.tickets) is not tuple or not 1 <= len(request.tickets) <= 4 or
                any(type(t) is not c.Ticket for t in request.tickets) or
                len({t.intent for t in request.tickets}) != len(request.tickets)):
            raise ValueError('bounded unique pending tickets required')
        if not rows:
            raise c._Outcome('unavailable', 'admission quote missing')
        o = rows[-1]
        if memory.stamp(o.available_at) != at:
            raise c._Outcome('unavailable', 'admission requires quote delivered now')
        if memory.stamp(o.observed_at) == at and (request.sequence is None or o.sequence is None or
                o.sequence_domain != request.sequence_domain or o.sequence >= request.sequence):
            raise c._Outcome('blocked', 'admission quote must precede request in declared sequence')
        selected, orders, event_rows = [], list(self.orders), []
        for ticket in request.tickets:
            i = next((i for i in self.intentions if i.identity == ticket.intent), None)
            if i is None or any(x.intent == ticket.intent for x in orders):
                raise ValueError('unlinked or already admitted intention')
            if ticket.fill_policy not in ('FOK', 'IOC'):
                raise ValueError('RETURN and unknown fill policies unsupported')
            if ticket.priority is not None and (type(ticket.priority) is not int or not 0 <= ticket.priority <= 255):
                raise ValueError('bounded explicit priority required')
            if i.validity.kind != 'gtc':
                raise ValueError('unsupported validity; E not implemented')
            if at < i.issued_at:
                raise ValueError('admission before intention')
            age = (memory.timestamp(at)-memory.timestamp(o.observed_at)).total_seconds()*1000
            if age > request.policy.execution.max_age_ms:
                raise c._Outcome('unavailable', 'stale admission quote')
            base = self._price_quote(o, i)
            role = 'limit' if i.order_type == 'limit' else 'activation'
            if i.order_type != 'market' and self._condition(i, base, role):
                raise ValueError('already marketable at admission; synthetic reject_marketable policy')
            if i.order_type == 'stop_limit':
                stop, limit = (dict(i.prices)[x].normalized for x in ('activation', 'limit'))
                if (i.side == 'buy' and limit > stop) or (i.side == 'sell' and limit < stop):
                    raise ValueError('stop-limit violates explicit pullback relation')
            order = Order(events.digest((VERSION, 'order', execution, i.identity)), i.identity,
                execution, ticket, request.policy, at, request.sequence, request.sequence_domain)
            orders.append(order)
            selected.append(i.identity)
            kinds = ('propose_send', 'request_started', 'ack', 'accepted')
            if i.order_type != 'market':
                kinds += ('pending',)
            event_rows.extend(self._event(i, order, kind, n, at, execution) for n, kind in enumerate(kinds, 1))
        book, produced, roots = self._bridge_pending(tuple(selected), None, event_rows, execution, budget)
        result = Result('admitted', 'synthetic acceptance only; no trigger evaluated', execution, context,
            o, events=produced, states=tuple(book.state(i) for i in selected), bridge_roots=(roots,))
        return self._commit(request, prefix, at, result, tuple(orders), self.pools,
            self._head.lifecycle_books + ((tuple(selected), book),), budget)

    @staticmethod
    def _after(o, at, sequence, domain):
        observed = memory.stamp(o.observed_at)
        if observed < at:
            return False
        if observed == at:
            if sequence is None or o.sequence is None or o.sequence_domain != domain:
                raise c._Outcome('blocked', 'same timestamp without verified later sequence')
            return o.sequence > sequence
        return True

    def _evaluate(self, evaluation, rows, prefix, at, context, execution, budget):
        events.identifier(evaluation.observation_id)
        o = next((o for o in rows if o.observation_id == evaluation.observation_id), None)
        if o is None:
            raise c._Outcome('unavailable', 'requested observation not available')
        if memory.stamp(o.available_at) != at:
            raise c._Outcome('unavailable', 'evaluation must occur at observation delivery')
        prior_observation = next((r for r in self._head.records if isinstance(r.command, Evaluation)
            and r.result.observation and r.result.observation.observation_id == o.observation_id), None)
        if prior_observation:
            if prior_observation.result.observation != o:
                raise ValueError('observation identity has divergent content')
            return replace(prior_observation.result, status='duplicate', cost=c._cost(budget))
        orders = list(self.orders)
        plans, activations, prices, consumed = [], [], [], []
        pending_rows = {}
        eligible_orders = [x for x in orders if not x.attempted]
        if not eligible_orders:
            raise c._Outcome('unavailable', 'no active admitted order')
        # Explicit priority is required only for orders eligible for execution
        # together; no lexical intent/order identity determines financial priority.
        candidates = []
        reasons = []
        for order in eligible_orders:
            i = next(i for i in self.intentions if i.identity == order.intent)
            # Initial admission latency also applies to the activated execution
            # phase. Availability of the trigger, not its earlier occurrence,
            # starts that second interval.
            anchor = order.activation.available_at if order.activation else order.at
            eligible = (memory.timestamp(anchor) + timedelta(milliseconds=order.policy.execution.latency_ms)).isoformat()
            if not self._after(o, eligible, order.sequence, order.sequence_domain):
                continue
            possible = [row for row in rows if self._after(row, eligible, order.sequence, order.sequence_domain)]
            if order.last_observation:
                last = order.last_observation
                possible = [row for row in possible if row.identity != last.identity and
                    self._after(row, memory.stamp(last.observed_at), last.sequence, last.sequence_domain)]
            if not possible or possible[0] != o:
                raise c._Outcome('unavailable', 'missed next observation; no retrospective selection')
            age = (memory.timestamp(at)-memory.timestamp(o.observed_at)).total_seconds()*1000
            if age > order.policy.execution.max_age_ms:
                raise c._Outcome('unavailable', 'stale pending observation')
            base = self._price_quote(o, i)
            current = next(s for s in self.states if s.intent == i.identity)
            new_rows = []
            changed = replace(order, last_observation=o)
            if i.order_type in ('stop', 'stop_limit') and order.activation is None:
                if self._condition(i, base, 'activation'):
                    phase = events.digest((VERSION, 'limit-phase', order.identity, execution)) if i.order_type == 'stop_limit' else None
                    activation = Activation(events.digest((VERSION, 'activation', order.identity, execution)),
                        i.identity, o.identity, o.observed_at, o.available_at, phase,
                        dict(i.prices)['activation'], dict(i.prices).get('limit'))
                    activations.append(activation)
                    changed = replace(changed, activation=activation)
                    new_rows.append(self._event(i, order, 'activated', current.last_sequence+1, at, execution))
                # Both Stop and Stop Limit always wait for a later observation.
                # Activation and fill never share an observation in this version.
                reasons.append('activated' if new_rows else 'waiting_condition')
            else:
                is_limit = i.order_type in ('limit', 'stop_limit')
                if not is_limit or self._condition(i, base, 'limit'):
                    candidates.append((changed, i, current))
                else:
                    reasons.append('waiting_condition')
            orders[orders.index(order)] = changed
            if new_rows:
                pending_rows[i.identity] = new_rows
        pools = self.pools
        groups = {}
        for order, i, state in candidates:
            try:
                base, capacity, pool, content = super()._quote(o, i)
            except c._Outcome as exc:
                reasons.append('unavailable_liquidity')
                continue
            groups.setdefault(pool, []).append((order, i, state, base, capacity, content))
        for pool, group in sorted(groups.items()):
            if len(group) > 1:
                priorities = [x[0].ticket.priority for x in group]
                if (any(x[0].policy.execution.competition != 'unique_priority' for x in group) or
                        None in priorities or len(set(priorities)) != len(priorities)):
                    raise c._Outcome('blocked', 'competing orders require unique explicit priorities')
                group.sort(key=lambda x: -x[0].ticket.priority)
            for order, i, state, base, capacity, content in group:
                previous = next((p for p in pools if p.identity == pool), None)
                if previous and previous.content != content:
                    raise ValueError('liquidity identity reused with divergent content')
                used = previous.consumed if previous else Decimal(0)
                with localcontext(Context(prec=160)):
                    slip = Decimal(order.policy.execution.slippage_ticks) * i.metadata.tick_size
                    slip = slip if i.side == 'buy' else -slip
                    effective = base + slip
                    quantity = min(state.remaining, capacity-used)
                    spread = o.ask-o.bid if o.ask is not None and o.bid is not None else None
                    points = spread/i.metadata.point_size if spread is not None else None
                    ticks = spread/i.metadata.tick_size if spread is not None else None
                intents.normalize(effective, i.metadata, 'price', 'reject')
                price = c.Price(dict(i.prices).get('reference'), o.bid, o.ask, spread, points, ticks,
                                base, slip, effective, o.identity)
                prices.append((i.identity, price))
                if i.order_type in ('limit', 'stop_limit'):
                    limit = dict(i.prices)['limit'].normalized
                    if (i.side == 'buy' and effective > limit) or (i.side == 'sell' and effective < limit):
                        reasons.append('limit_price_incompatible_slippage')
                        continue
                new_rows = []
                sequence = state.last_sequence
                def event(kind, **kw):
                    return self._event(i, order, kind, sequence+len(new_rows)+1, at, execution, **kw)
                if order.ticket.fill_policy == 'FOK' and quantity < state.remaining:
                    new_rows.append(event('order_rejected', reason='synthetic FOK insufficient liquidity'))
                else:
                    if quantity > 0:
                        new_rows.append(event('fill', quantity=quantity, price=effective))
                        consumption = c.Consumption(events.digest((VERSION, execution, pool, order.identity)),
                            pool, i.identity, o.identity, quantity, o.unit)
                        consumed.append(consumption)
                        with localcontext(Context(prec=160)):
                            total = used+quantity
                        pools = tuple(p for p in pools if p.identity != pool) + (c.Pool(pool, content, capacity, total),)
                    if quantity < state.remaining:
                        new_rows.append(event('propose_cancel'))
                        with localcontext(Context(prec=160)):
                            remainder = state.remaining-quantity
                        new_rows.append(event('cancel_confirmed', quantity=remainder))
                if previous is None and not any(p.identity == pool for p in pools):
                    pools += (c.Pool(pool, content, capacity, used),)
                pending_rows[i.identity] = new_rows
                orders[orders.index(order)] = replace(order, attempted=True)
                plans.append(i.identity)
        books, produced, roots = [], [], []
        for owners, prior in self._head.lifecycle_books:
            event_rows = tuple(e for i in owners for e in pending_rows.get(i, ()))
            if event_rows:
                book, emitted, root = self._bridge_pending(owners, prior, event_rows, execution, budget)
                books.append((owners, book))
                produced.extend(emitted)
                roots.append(root)
            else:
                books.append((owners, prior))
        if plans:
            status = 'evaluated'
        elif activations:
            status = 'activated'
        elif 'unavailable_liquidity' in reasons:
            status = 'waiting_liquidity'
        else:
            status = 'waiting'
        states = tuple(next(book.state(i.identity) for ids, book in books if i.identity in ids)
                       for i in self.intentions if any(i.identity in ids for ids, _ in books))
        result = Result(status, ','.join(reasons) or 'causal execution attempt', execution, context, o,
            tuple(activations), tuple(produced), states, tuple(prices), tuple(consumed), tuple(roots))
        return self._commit(evaluation, prefix, at, result, tuple(orders), tuple(sorted(pools, key=lambda p:p.identity)),
                            tuple(books), budget)


def replay(source, operations, *, expected, opt_in=False, **limits):
    if opt_in is not True:
        raise ValueError('explicit pending replay opt-in required')
    if type(operations) is not tuple or not 1 <= len(operations) <= 8 or type(expected) is not tuple:
        raise ValueError('bounded pending replay inputs required')
    model, results, used = None, [], 0
    maximum = limits.get('max_work', 2000000)
    try:
        model = Model(source, opt_in=True, **limits)
        used = dict(model.creation_cost)['work']
        for command, tape in operations:
            if maximum-used < 1:
                raise events.EvaluationLimitError('combined pending replay work')
            model._limits = (model._limits[0], maximum-used, model._limits[2], model._limits[3])
            result = model.admit(command, tape) if type(command) is Admission else model.evaluate(command, tape)
            results.append(result)
            used += dict(result.cost)['work']
            if result.status == 'blocked':
                raise events.EvaluationLimitError(result.reason)
        if tuple(replace(r, cost=()) for r in results) != tuple(replace(r, cost=()) for r in expected):
            raise ValueError('pending replay divergence')
        return dict(verified=True, work=used, results=tuple(results), states=model.states, pools=model.pools)
    except (ValueError, TypeError, events.EvaluationLimitError, b.LifecycleError) as exc:
        return dict(verified=False, work=used, reason=str(exc), results=tuple(results))
