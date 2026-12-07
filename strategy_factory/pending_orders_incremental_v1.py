"""Opt-in D.1 bridge. B v1 remains the sole transition authority.

An experiment retains one verified A book. Bridge books resolve that source by
reference and extend their producer manifest without replaying prior transitions.
The owner charges the full shared source; each bridge charges its own material.
"""
from dataclasses import dataclass, replace, fields, is_dataclass
from copy import copy
from . import pending_orders_v1 as d

c, b, events = d.c, d.b, d.events
VERSION = 'sf-pending-incremental-1'


def source_plain(value):
    """Canonical original source: never serialize a dataset's Python address."""
    from .research.calendar_series import CalendarDataset
    if isinstance(value, CalendarDataset):
        return events.plain(dict(symbol=value.symbol,period=value.period,first=value.first,until=value.until,
            calendar=value.calendar.document,calendar_intervals=value.calendar.intervals,
            bars=value._bars,source_bars=value.source._bars,
            source_manifest=getattr(value.source,'source_manifest',None),
            by_time=tuple(sorted(value._by_time.items())),
            source_by_time=tuple(sorted(value.source._by_time.items())),
            volume_records=tuple(sorted(getattr(value,'volume_records',{}).items())),
            volume_manifests=getattr(value,'volume_manifests',{})))
    if type(value) is events.Evaluation:
        return events.semantic(value)
    if is_dataclass(value):
        return {f.name:source_plain(getattr(value,f.name)) for f in fields(value)}
    if isinstance(value,dict):
        return {k:source_plain(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):
        return [source_plain(v) for v in value]
    return events.plain(value)


@dataclass(frozen=True)
class Reference:
    experiment: str
    source: str
    revision: str


@dataclass(frozen=True)
class Extension:
    reference: Reference
    previous: str
    prefix: str
    fixture: object


class Bridge(b.Book):
    def _source_material(self):
        return self.reference

    def _resident(self, budget, head):
        # A material is reserved by the owning model, once, not by each borrower.
        b._charge(budget, (self.reference, self.extensions, self._fixtures, self._policy, head))
        count = (len(head.states) + len(self._fixtures) + sum(len(f.rows) for f in self._fixtures)
                 + 2*len(head.audits) + sum(len(s.fills) for s in head.states) + len(self.extensions) + sum(len(x.fixture.rows) for x in self.extensions))
        if count > self._limits[0]:
            raise events.EvaluationLimitError('incremental bridge records')
        budget.charge(entries=64*count)
        budget.references += count + 1
        if budget.references > 4096:
            raise events.EvaluationLimitError('incremental bridge references')
        for state in head.states:
            self._invariants(state, budget)

    def _integrity(self, head, budget):
        material = (VERSION, self.reference, self.extensions, self._fixtures, self._policy, head)
        b._charge(budget, material)
        return events.digest(events.plain(material))


class Model(d.Model):
    def __init__(self, source, *, opt_in=False, **limits):
        if opt_in is not True:
            raise ValueError('explicit incremental model opt-in required')
        if type(source) is not b.IntentSource or type(source.batches) is not tuple or not 1<=len(source.batches)<=8:
            raise ValueError('bounded original A source required')
        # Reference is derived from original reconstructible input, not supplied hashes.
        self.reference = Reference(events.digest((VERSION, source_plain(source))),
                                   events.digest(source_plain(source)), source.consumer.revision)
        super().__init__(source, opt_in=opt_in, **limits)

    def _material(self, head):
        bridges = tuple((ids, book.reference, book.extensions, book._fixtures,
                         book._policy, book._head) for ids, book in head.lifecycle_books)
        return (VERSION, self.reference, self._initial,
                head.records, head.pools, head.watermark, head.prefix,
                getattr(head, 'orders', ()), bridges)

    def _record_count(self, head):
        causal = self._a._head.causal
        count = (len(causal.book.records)+len(causal.book.events)+len(causal.receipts)
                 + len(causal.state.aliases)+2+len(self._intents)+len(self._source.metadata)
                 + len(self._initial)+len(head.records)+len(head.pools)+2
                 + len(getattr(head, 'orders', ())))
        for _, book in head.lifecycle_books:
            if type(book) is not Bridge or len(book._fixtures) != 1 or not book.extensions:
                raise ValueError('bounded incremental bridge required')
            count += (len(book.states)+len(book._fixtures)+sum(len(f.rows) for f in book._fixtures)
                      + 2*len(book.audits)+sum(len(s.fills) for s in book.states)+len(book.extensions)+sum(len(x.fixture.rows) for x in book.extensions)+1)
        return count + sum(len(r.result.events)+len(getattr(r.result, "activations", ()))+len(r.result.consumptions)
                           +(1 if r.result.observation else 0) for r in head.records)

    def _resident(self, budget, head):
        if not getattr(budget,'shared_source_reserved',False):
            c._charge(budget,(source_plain(self._source),self._a_material()))
            budget.references += self._source_references(self._a)
            budget.shared_source_reserved=True
        count = self._record_count(head)
        if count > self._limits[0]:
            raise events.EvaluationLimitError('combined incremental records')
        c._charge(budget, self._material(head))
        budget.charge(entries=64*count)
        budget.references += count + len(head.lifecycle_books)
        if budget.references > 4096:
            raise events.EvaluationLimitError('combined incremental references')

    def _integrity(self, budget, head):
        # Verify resolvability/content, not object identity or a producer's claim.
        original=source_plain(self._source)
        material=(original,self._a_material())
        raw=events.encoded(events.plain(material))
        # Shared retained source is reserved once by _resident. Serial verification
        # buffers are released between checks: retain their maximum, charge all work
        # and entries using unchanged B coefficients.
        peak=getattr(budget,'source_verification_peak',0)
        budget.charge(256+(len(raw)+15)//16,64+(len(raw)+511)//512,max(0,len(raw)-peak))
        budget.source_verification_peak=max(peak,len(raw))
        source_seal=events.digest(events.plain(material))
        if self.reference != Reference(events.digest((VERSION, original)),
                                       events.digest(original), self._source.consumer.revision):
            raise ValueError('shared source reference mismatch')
        for _, book in head.lifecycle_books:
            if book.reference != self.reference or book._intent_book is not self._a:
                raise ValueError('unresolved experiment source')
            if book._seal != book._integrity(book._head, budget):
                raise ValueError('incremental retained bridge integrity')
            for extension in book.extensions:
                if type(extension) is not Extension or extension.reference != self.reference:
                    raise ValueError('foreign extension reference')
            self._verify_extensions(book, budget)
        return events.digest((source_seal,super()._integrity(budget, head)))

    def _verify_extensions(self, book, budget):
        rows, root, offset = (), '', 0
        for extension in book.extensions:
            delta = extension.fixture
            delta.__post_init__()
            if extension.previous != root or extension.prefix != events.digest(events.plain(rows)):
                raise ValueError('retained extension root/prefix mismatch')
            rows += delta.rows
            full = b.fixture(delta.name, delta.provenance, rows)
            envelope = replace(extension, fixture=full)
            c._charge(budget, envelope)
            root = events.digest((VERSION, extension.previous, events.plain(envelope)))
            for event in delta.rows:
                if offset >= len(book.audits):
                    raise ValueError('unresolved extension audit')
                audit = book.audits[offset]
                if audit.event != event or audit.previous_root != root or audit.fixture != full.identity:
                    raise ValueError('extension audit linkage')
                root = events.digest((root, audit.identity))
                offset += 1
        if rows != book._fixtures[0].rows or offset != len(book.audits) or root != book.audit_root:
            raise ValueError('unresolved cumulative manifest')

    def _bridge_pending(self, owners, prior, rows, execution, budget):
        old = () if prior is None else prior._fixtures[0].rows
        name = 'pending:'+execution if prior is None else prior._fixtures[0].name
        provenance = d.VERSION+':'+execution if prior is None else prior._fixtures[0].provenance
        fx = b.fixture(name, provenance, old+tuple(rows))
        extension = Extension(self.reference, '' if prior is None else prior.audit_root,
                              events.digest(events.plain(old)), fx)
        book = self._extend(prior, extension, budget)
        for event in fx.rows[len(old):]:
            book._limits = (self._limits[0]-self._record_count(self._head),
                            budget.limit-budget.work, budget.max_entries-budget.entries,
                            budget.max_bytes-budget.bytes+getattr(budget, 'bridge_peak', 0))
            if min(book._limits) < 1:
                raise events.EvaluationLimitError('incremental transition reservation')
            result = book.apply(event, at=event.available_at)
            self._add(budget, result.cost)
            if result.status == 'blocked':
                raise events.EvaluationLimitError(result.reason)
            if result.status != 'applied':
                raise ValueError('incremental B projection: '+result.reason)
        return book, fx.rows[len(old):], (None if prior is None else prior.audit_root,
                                         book.audit_root, fx.identity)

    def _extend(self, prior, extension, budget):
        if type(extension) is not Extension or extension.reference != self.reference:
            raise ValueError('unresolved extension reference')
        # The owner verified the prior seal at operation entry, on this budget.
        if prior and (prior.reference != self.reference or prior._intent_book is not self._a):
            raise ValueError('unresolved prior bridge')
        old = () if prior is None else prior._fixtures[0].rows
        expected_root = '' if prior is None else prior.audit_root
        fx = extension.fixture
        if type(fx) is not b.Fixture:
            raise ValueError('typed extension fixture required')
        fx.__post_init__()
        if (extension.previous != expected_root or extension.prefix != events.digest(events.plain(old))
                or fx.rows[:len(old)] != old or len(fx.rows) <= len(old)):
            raise ValueError('extension root or prefix mismatch')
        if prior and (fx.name, fx.provenance) != (prior._fixtures[0].name, prior._fixtures[0].provenance):
            raise ValueError('extension producer changed')
        c._charge(budget, extension)  # full incoming/temporary manifest, no coefficient discount
        reserve = self._limits[0]-self._record_count(self._head)
        if reserve < 1:
            raise events.EvaluationLimitError('incremental candidate reservation')
        if prior:
            book = copy(prior)  # immutable old head remains reachable until joint publication
        else:
            book = Bridge.__new__(Bridge)
            book._source, book._intent_book = self._source, self._a
            book._intents, book._intent_ids = self._intents, tuple(i.identity for i in self._intents)
            book._policy = b.Policy('contiguous_sequence','quarantine','quarantine','block','half_even')
            book._head = b._Head(self._initial, root=events.digest(events.plain((VERSION,self.reference))))
            book.extensions = ()
        book.reference = self.reference
        # Incremental envelopes retain only new rows; cumulative fixture is a resolvable index.
        delta = b.fixture(fx.name, fx.provenance, fx.rows[len(old):])
        book.extensions += (replace(extension, fixture=delta),)
        book._fixtures, book._fixture_ids = (fx,), (fx.identity,)
        book._head = replace(book._head, root=events.digest((VERSION, expected_root, events.plain(extension))))
        book._limits = (reserve,budget.limit-budget.work,budget.max_entries-budget.entries,
                        budget.max_bytes-budget.bytes+getattr(budget,'bridge_peak',0))
        book._resident(budget, book._head)
        book._seal = book._integrity(book._head, budget)
        return book


class MarketModel(Model):
    """C v1 policy/selection/producer, with a separate opt-in bridge envelope."""
    def __init__(self, source, *, opt_in=False, **limits):
        if opt_in is not True:
            raise ValueError('explicit incremental market opt-in required')
        if type(source) is not b.IntentSource or type(source.batches) is not tuple or not 1<=len(source.batches)<=8:
            raise ValueError('bounded original A source required')
        self.reference = Reference(events.digest((VERSION, source_plain(source))),
                                   events.digest(source_plain(source)), source.consumer.revision)
        c.Model.__init__(self, source, opt_in=opt_in, **limits)

    run = c.Model.run

    def _bridge(self, request, observation, plans, execution, budget):
        rows, links = [], {}
        at = d.memory.stamp(request.as_of)
        for ticket, intent, price, quantity, rejected, consumption in plans:
            kinds = ['propose_send','request_started','ack','request_rejected'] if rejected else [
                'propose_send','request_started','ack','accepted']
            if not rejected:
                if quantity > 0:
                    kinds.append('fill')
                if quantity < intent.quantity.normalized:
                    kinds += ['propose_cancel','cancel_confirmed']
            for sequence, kind in enumerate(kinds, 1):
                cancel = kind in ('propose_cancel','cancel_confirmed')
                event_id = events.digest((c.VERSION,execution,intent.identity,kind,sequence))
                with d.localcontext(d.Context(prec=160)):
                    amount = quantity if kind=='fill' else intent.quantity.normalized-quantity if kind=='cancel_confirmed' else None
                event = b.Event(event_id,intent.identity,b.order_identity(intent),intent.consumer.strategy,
                    intent.consumer.instance,intent.instrument,intent.metadata.identity,kind,
                    d.memory.stamp(request.submitted_at) if kind in ('propose_send','request_started','ack') else at,
                    at,sequence,request='local:'+events.digest((execution,intent.identity,'cancel' if cancel else 'request')),
                    attempt='local:'+events.digest((execution,intent.identity,'cancel-attempt' if cancel else 'attempt')),
                    venue_order='synthetic:'+events.digest((execution,intent.identity,'venue')) if kind not in (
                        'propose_send','request_started','ack','request_rejected') else None,
                    fill_id='synthetic:'+events.digest((execution,intent.identity,'fill')) if kind=='fill' else None,
                    quantity=amount,unit=intent.quantity.unit if amount is not None else None,
                    price=price.simulated if kind=='fill' else None,
                    reason='model FOK insufficient declared liquidity' if rejected and kind=='request_rejected' else None)
                rows.append(event)
                links[event_id] = consumption.identity if kind=='fill' and consumption else None
        fx = b.fixture('model:'+execution,c.VERSION+':'+execution,tuple(rows))
        extension = Extension(self.reference,'',events.digest(events.plain(())),fx)
        book = self._extend(None,extension,budget)
        for event in fx.rows:
            book._limits = (self._limits[0]-self._record_count(self._head),budget.limit-budget.work,
                budget.max_entries-budget.entries,budget.max_bytes-budget.bytes+getattr(budget,'bridge_peak',0))
            if min(book._limits)<1:
                raise events.EvaluationLimitError('incremental market reservation')
            outcome=book.apply(event,at=at)
            self._add(budget,outcome.cost)
            if outcome.status=='blocked':
                raise events.EvaluationLimitError(outcome.reason)
            if outcome.status!='applied':
                raise ValueError('incremental market B projection: '+outcome.reason)
        return book,tuple(c.Produced(e,execution,observation.identity,links[e.event_id]) for e in fx.rows)


def replay(source, operations, *, expected, opt_in=False, market=False, **limits):
    if opt_in is not True:
        raise ValueError('explicit incremental replay opt-in required')
    if type(operations) is not tuple or len(operations)>8:
        raise ValueError('bounded replay operations required')
    model = (MarketModel if market else Model)(source,opt_in=True,**limits)
    used = dict(model.creation_cost)['work']
    results = []
    maximum = limits.get('max_work',2000000)
    for command,tape in operations:
        if maximum-used < 1:
            raise events.EvaluationLimitError('cumulative incremental replay')
        model._limits = (model._limits[0],maximum-used,model._limits[2],model._limits[3])
        result = model.run(command,tape) if market else model.admit(command,tape) if type(command) is d.Admission else model.evaluate(command,tape)
        results.append(result)
        used += dict(result.cost)['work']
    verified = (all(r.status not in ('blocked','rejected') for r in results) and used<=maximum
                and tuple(replace(r,cost=()) for r in results)==tuple(replace(r,cost=()) for r in expected))
    return dict(verified=verified,results=tuple(results),states=model.states,pools=model.pools,work=used)
