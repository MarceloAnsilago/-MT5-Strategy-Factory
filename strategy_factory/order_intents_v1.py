"""Experimental, opt-in local order intentions. No submission or financial effects.

Composes the frozen C preparation boundary and B typed arithmetic. The only
publication is an immutable head containing both the C head and the intentions.
"""
from dataclasses import dataclass, replace
from copy import copy
from decimal import Decimal, Context, localcontext, ROUND_FLOOR, ROUND_CEILING, ROUND_HALF_UP
from . import operational_transitions_v1 as transitions

memory = transitions.memory
events = transitions.events
VERSION = 'sf-order-intents-1'
METADATA_VERSION = 'sf-instrument-metadata-1'
UNITS = ('units', 'lots', 'shares', 'contracts')
POLICIES = ('reject', 'floor', 'ceil', 'nearest_half_up')
ORDER_TYPES = ('market', 'stop', 'limit', 'stop_limit')
PENDING = ('bid_ask', 'minimum_stop_distance', 'margin', 'current_market_rules',
           'venue_order_type_support', 'venue_validity_support')


def decimal(value):
    # No binary float conversion; bound coefficients/exponents before arithmetic.
    if type(value) not in (str, int, Decimal) or len(str(value)) > 96:
        raise ValueError('bounded explicit decimal required')
    d = Decimal(value)
    if not d.is_finite() or len(d.as_tuple().digits) > 34 or abs(d.as_tuple().exponent) > 34:
        raise ValueError('finite bounded decimal required')
    return d


@dataclass(frozen=True)
class Instrument:
    instrument: str
    market: str
    provider: str
    revision: str
    currency: str
    point_size: Decimal
    tick_size: Decimal
    digits: int
    contract_size: Decimal
    quantity_unit: str
    minimum: Decimal
    maximum: Decimal
    step: Decimal
    origin: str
    source: str
    available_at: str
    source_reference: str
    version: str = METADATA_VERSION

    def __post_init__(self):
        for v in (self.instrument, self.market, self.provider, self.revision, self.currency,
                  self.source, self.source_reference): events.identifier(v)
        if self.version != METADATA_VERSION or self.origin not in ('synthetic', 'observed', 'authenticated'):
            raise ValueError('metadata version/origin')
        if self.quantity_unit not in UNITS or type(self.digits) is not int or not 0 <= self.digits <= 18:
            raise ValueError('explicit quantity unit/decimal precision required')
        for name in ('point_size', 'tick_size', 'contract_size', 'minimum', 'maximum', 'step'):
            value = decimal(getattr(self, name))
            if value <= 0: raise ValueError('positive metadata required')
            object.__setattr__(self, name, value)
        if self.minimum > self.maximum: raise ValueError('quantity bounds')
        with localcontext(Context(prec=160)):
            if self.tick_size % Decimal(1).scaleb(-self.digits): raise ValueError('tick incompatible with precision')
        object.__setattr__(self, 'available_at', memory.stamp(self.available_at))

    @property
    def identity(self): return events.digest(events.plain(self))


@dataclass(frozen=True)
class Normalized:
    original: Decimal
    normalized: Decimal
    policy: str
    difference: Decimal
    metadata: str
    unit: str


def normalize(value, metadata, unit, policy):
    if type(metadata) is not Instrument or policy not in POLICIES:
        raise ValueError('metadata and explicit normalization policy required')
    value = decimal(value)
    if value <= 0: raise ValueError('positive requested value required')
    if unit == 'price':
        step, origin, minimum, maximum = metadata.tick_size, Decimal(0), Decimal(0), None
    elif unit == metadata.quantity_unit:
        step, origin, minimum, maximum = metadata.step, metadata.minimum, metadata.minimum, metadata.maximum
        if not minimum <= value <= maximum: raise ValueError('requested quantity outside bounds')
    else: raise ValueError('incompatible unit; conversion is never implicit')
    with localcontext(Context(prec=160)):
        ratio = (value - origin) / step
        if policy == 'reject':
            if (value - origin) % step: raise ValueError('off grid')
            result = value
        else:
            rounding = {'floor': ROUND_FLOOR, 'ceil': ROUND_CEILING, 'nearest_half_up': ROUND_HALF_UP}[policy]
            result = origin + ratio.to_integral_value(rounding=rounding) * step
        if result <= 0 or result < minimum or maximum is not None and result > maximum:
            raise ValueError('normalization outside bounds')
        if unit == 'price' and result % Decimal(1).scaleb(-metadata.digits):
            raise ValueError('price precision')
        return Normalized(value, result, policy, result-value, metadata.identity, unit)


def distance(value, unit, metadata, *, authorize=False):
    """Explicit conversion only between price distance, points and ticks; no lots conversion."""
    if authorize is not True or type(metadata) is not Instrument:
        raise ValueError('authorized conversion with metadata required')
    value = decimal(value)
    if value < 0 or unit not in ('distance', 'points', 'ticks'): raise ValueError('distance unit/value')
    with localcontext(Context(prec=160)):
        return value * {'distance': Decimal(1), 'points': metadata.point_size, 'ticks': metadata.tick_size}[unit]


@dataclass(frozen=True)
class Validity:
    kind: str
    until: str | None = None
    session: str | None = None
    calendar: str | None = None
    candles: int | None = None
    timeframe: str | None = None

    def validate(self, at, calendar):
        if self.kind not in ('gtc', 'session', 'until', 'candles'): raise ValueError('unsupported validity')
        expected = {'gtc': (), 'until': ('until',), 'session': ('session','calendar'),
                    'candles': ('calendar','candles','timeframe')}[self.kind]
        for name in ('until','session','calendar','candles','timeframe'):
            if (getattr(self,name) is not None) != (name in expected): raise ValueError('incompatible validity fields')
        if self.until is not None:
            if memory.stamp(self.until) <= at: raise ValueError('validity must follow issuance')
        if self.calendar is not None and self.calendar != calendar: raise ValueError('validity calendar mismatch')
        if self.session is not None: events.identifier(self.session)
        if self.kind == 'candles':
            if type(self.candles) is not int or not 1 <= self.candles <= 4096: raise ValueError('bounded expected candles required')
            if self.timeframe not in ('M1','M5','M15','M30','H1','H4','D1'): raise ValueError('unsupported candle timeframe')


@dataclass(frozen=True)
class Spec:
    key: str
    order_type: str
    side: str
    quantity: Decimal
    unit: str
    metadata: str
    metadata_revision: str
    quantity_policy: str
    price_policy: str
    validity: Validity
    prices: tuple = ()  # (reference | activation | limit, C Slot/Parameter or B math)
    version: str = VERSION


@dataclass(frozen=True)
class Intent:
    identity: str
    request_key: str
    consumer: events.Consumer
    instrument: str
    transition: str
    producer_rule: str
    native_event: tuple | None
    order_type: str
    side: str
    quantity: Normalized
    prices: tuple
    validity: Validity
    issued_at: str
    parameters: tuple
    metadata: Instrument
    provenance: str
    evidence: tuple
    declaration: Spec
    pending_validations: tuple = PENDING
    effective_execution_price: None = None
    version: str = VERSION


@dataclass(frozen=True)
class Result:
    status: str
    reason: str
    intents: tuple = ()
    transition: object = None
    cost: tuple = ()


@dataclass(frozen=True)
class _Head:
    causal: object
    intents: tuple = ()
    batches: tuple = ()  # (decision instant, canonical declarations, intent identities)


class Book:
    """Sequential, volatile atomic composition; never accepts caller-built receipts."""
    def __init__(self, definition, consumer, metadata, *, opt_in=False, **limits):
        if opt_in is not True: raise ValueError('explicit intent opt-in required')
        if type(metadata) is not tuple or not 1 <= len(metadata) <= 8: raise ValueError('bounded metadata tuple required')
        if any(type(x) is not Instrument for x in metadata): raise ValueError('typed instrument metadata required')
        if len({x.identity for x in metadata}) != len(metadata): raise ValueError('duplicate metadata')
        self._engine = transitions.Engine(definition, consumer, opt_in=True, **limits)
        self._metadata = metadata
        self._metadata_ids = tuple(x.identity for x in metadata)
        self._head = _Head(self._engine._head)
        self.last_cost = {}

    @property
    def intents(self): return self._head.intents
    @property
    def state(self): return self._head.causal.state
    @property
    def receipts(self): return self._head.causal.receipts
    @property
    def records(self): return self._head.causal.book.records
    @property
    def events(self): return self._head.causal.book.events

    def _charge(self, b, value):
        raw = events.encoded(events.plain(value))
        b.charge(256+4*len(raw), 64+(len(raw)+511)//512, len(raw))

    def _evaluate(self, expression, causal, at, engine, b):
        transitions._math_schema(expression, 0, [0])
        aliases = dict(causal.state.aliases)
        if causal.receipts[-1].native_event: aliases['trigger'] = causal.receipts[-1].native_event
        owners = set()
        def compile_node(node):
            if type(node) is transitions.Slot:
                if node.alias not in aliases: raise memory.DataUnavailable('missing signal alias')
                ns, event = aliases[node.alias]; key = memory.MemoryKey(ns, event, node.name)
                if key not in causal.book._records: raise memory.DataUnavailable('missing typed memory')
                owners.add(causal.book._records[key].owner)
                return memory.Ref(key)
            if type(node) is transitions.Parameter:
                params = dict(engine.definition.parameters)
                if node.name not in params: raise ValueError('undeclared parameter')
                return params[node.name]
            if type(node) is memory.Op: return memory.Op(node.kind, tuple(compile_node(x) for x in node.args))
            if type(node) is not memory.Literal: raise ValueError('unsupported intention expression')
            return node
        compiled = compile_node(expression)
        if len(owners) > 1: raise ValueError('one producer per expression')
        owner = next(iter(owners), engine.consumer)
        book = transitions._fork(causal.book)
        remaining = (engine._limits[0], b.limit-b.work, b.max_entries-b.entries, b.max_bytes-b.bytes)
        if min(remaining) < 1: raise events.EvaluationLimitError('combined math reservation')
        book.max_records, book.max_work, book.max_entries, book.max_evidence_bytes = remaining
        result = book.evaluate(owner, at, compiled, opt_in=True)
        engine._add_cost(b, book)
        if result.status == 'blocked': raise events.EvaluationLimitError(result.reason)
        if result.status == 'unavailable': raise memory.DataUnavailable(result.reason)
        if result.status != 'available': raise ValueError(result.reason)
        if result.value.type.kind != 'price' or result.value.type.instrument != engine.definition.instrument:
            raise ValueError('typed instrument price required; points/ticks are not prices')
        if memory.stamp(result.value.available_at) > at: raise ValueError('source unavailable at issuance')
        return result.value

    def publish(self, decision, specs):
        b = None
        try:
            engine = copy(self._engine)
            b = engine._new_budget()
            # Revalidate limits before doing any C work, including post-construction mutation.
            for value, maximum in zip(engine._limits, (256,2000000,100000,1048576)):
                if type(value) is not int or not 1 <= value <= maximum: raise ValueError('quota cannot be enlarged')
            if type(decision) is not transitions.Decision or type(specs) is not tuple or not 1 <= len(specs) <= 8:
                raise ValueError('bounded typed intention batch required')
            if any(type(s) is not Spec for s in specs): raise ValueError('typed specifications required')
            if len({s.key for s in specs}) != len(specs): raise ValueError('duplicate request key in batch')
            # Fixed DTO schemas and bounded expressions before recursive serialization.
            for s in specs:
                events.identifier(s.key)
                events.identifier(s.metadata); events.identifier(s.metadata_revision)
                if s.version != VERSION or s.order_type not in ORDER_TYPES or s.side not in ('buy','sell'):
                    raise ValueError('unsupported order contract/type/side')
                decimal(s.quantity)
                if s.unit not in UNITS or s.quantity_policy not in POLICIES or s.price_policy not in POLICIES:
                    raise ValueError('explicit compatible units and policies required')
                if type(s.validity) is not Validity or type(s.prices) is not tuple or len(s.prices)>3:
                    raise ValueError('closed validity/price declarations required')
                for pair in s.prices:
                    if type(pair) is not tuple or len(pair)!=2 or pair[0] not in ('reference','activation','limit'):
                        raise ValueError('explicit price role required')
                    transitions._math_schema(pair[1],0,[0])
            if tuple(x.identity for x in self._metadata) != self._metadata_ids: raise ValueError('metadata changed')
            at = memory.stamp(decision.at)
            canonical = tuple(sorted(specs, key=lambda s:s.key))
            signature = events.digest(events.plain(canonical))
            self._charge(b, (self._metadata, self.intents, self._head.batches, canonical))
            b.references = sum(len(x.evidence)+1 for x in self.intents)+len(self._metadata)
            if b.references>4096: raise events.EvaluationLimitError('combined references')
            engine._limits = (engine._limits[0]-len(self.intents)-len(self._metadata),
                              b.limit-b.work,b.max_entries-b.entries,b.max_bytes-b.bytes)
            if min(engine._limits)<1: raise events.EvaluationLimitError('combined intent reservation')
            causal, outcome = engine._prepare(self._head.causal, decision)
            cost = dict(outcome.cost)
            b.charge(cost.get('work',0),cost.get('entries',0),cost.get('evidence_bytes',0))
            b.references += cost.get('evidence_references',0)
            if b.references>4096: raise events.EvaluationLimitError('combined references')
            if outcome.status == 'duplicate':
                batch = next((row for row in self._head.batches if row[0]==at), None)
                if batch is None:
                    return Result('duplicate','native event already used; no new intention',cost=transitions.Engine._cost(b))
                if batch[1] != signature: raise ValueError('request key/content or causal batch conflict')
                found = tuple(i for i in self.intents if i.identity in batch[2])
                return Result('idempotent','same keys and declarations reverified',found,cost=transitions.Engine._cost(b))
            if outcome.status != 'applied': return replace(Result(outcome.status,outcome.reason),cost=transitions.Engine._cost(b))
            receipt = outcome.receipt
            if not receipt.evidence: raise ValueError('causal evidence required')
            created = []
            for spec in canonical:
                if any(i.request_key==spec.key for i in self.intents): raise ValueError('request key already bound to another content/context')
                metadata = next((x for x in self._metadata if x.identity==spec.metadata),None)
                if metadata is None: raise ValueError('missing or altered metadata')
                if metadata.instrument!=engine.definition.instrument or metadata.revision!=spec.metadata_revision:
                    raise ValueError('instrument/metadata revision mismatch')
                if metadata.available_at>at: raise ValueError('metadata not yet available')
                spec.validity.validate(at,engine.definition.calendar)
                quantity = normalize(spec.quantity,metadata,spec.unit,spec.quantity_policy)
                roles = [name for name,_ in spec.prices]
                required = {'market':set(), 'stop':{'activation'}, 'limit':{'limit'}, 'stop_limit':{'activation','limit'}}[spec.order_type]
                if len(roles)!=len(set(roles)) or set(roles)-{'reference'}!=required:
                    raise ValueError('order price roles incompatible')
                prices=[];proofs=set(receipt.evidence)
                for role,expression in sorted(spec.prices):
                    value = self._evaluate(expression,causal,at,engine,b)
                    proofs.update(value.evidence)
                    prices.append((role,normalize(value.value,metadata,'price',spec.price_policy)))
                validity = replace(spec.validity,until=memory.stamp(spec.validity.until)) if spec.validity.until else spec.validity
                # Canonical parameter presentation agrees with C definition identity.
                intent = Intent('',spec.key,engine.consumer,metadata.instrument,receipt.identity,receipt.rule,
                    receipt.native_event,spec.order_type,spec.side,quantity,tuple(prices),validity,at,
                    tuple(sorted(engine.definition.parameters)),metadata,engine.consumer.provenance,tuple(sorted(proofs)),spec)
                self._charge(b,intent)
                b.references += len(proofs)+1
                if b.references>4096: raise events.EvaluationLimitError('combined intention evidence')
                intent = replace(intent,identity=events.digest(events.plain(intent)))
                self._charge(b,(intent.identity,quantity,intent.prices))
                created.append(intent)
            count = (len(causal.book.records)+len(causal.book.events)+len(causal.receipts)+len(causal.state.aliases)+2+
                     len(self.intents)+len(created)+len(self._metadata))
            if count>self._engine._limits[0]: raise events.EvaluationLimitError('combined retained records')
            batch = (at,signature,tuple(i.identity for i in created))
            self._charge(b,batch)
            # Restore original C ceilings, which are reduced afresh at each call.
            causal.book.max_records,causal.book.max_work,causal.book.max_entries,causal.book.max_evidence_bytes=self._engine._limits
            self._head = _Head(causal,self.intents+tuple(created),self._head.batches+(batch,))
            return Result('created','local intentions and causal transition published atomically',tuple(created),receipt,transitions.Engine._cost(b))
        except events.EvaluationLimitError as exc: return Result('blocked',str(exc),cost=transitions.Engine._cost(b))
        except memory.DataUnavailable as exc: return Result('unavailable',exc.reason,cost=transitions.Engine._cost(b))
        except (ValueError,TypeError,KeyError,AttributeError,memory.DecimalException) as exc:
            return Result('rejected',str(exc),cost=transitions.Engine._cost(b))
        finally:
            self.last_cost = dict(transitions.Engine._cost(b))
