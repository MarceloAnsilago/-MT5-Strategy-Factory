"""Opt-in progressive operational serialization; B is the transition authority.

Segments borrow original immutable material. No duplicate payload archive, disk,
global cache or financial transition is introduced. Retained material continues
to be charged by D.1; only full temporary JSON buffers become bounded chunks.
"""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from . import pending_orders_incremental_v1 as n

d, c, b, events = n.d, n.c, n.b, n.events
VERSION = 'sf-operational-evidence-1'
CHUNK = 4096


@dataclass(frozen=True)
class Segment:
    scope: str
    ordinal: int
    previous: str
    digest: str
    size: int


def stream(value, budget):
    """Same canonical bytes/hash, bounded UTF-8 pieces, unchanged coefficients.

    Plain semantic input remains retained and charged. Encoder traffic is charged
    fully in work/entries; bytes reserve the maximum live sequential chunk.
    """
    encoder = json.JSONEncoder(sort_keys=True, separators=(',', ':'),
                               ensure_ascii=False, allow_nan=False)
    digest, size, peak = sha256(), 0, 0
    budget.charge(256, 64)
    # iterencode yields one token at a time (bounded identifiers in these models).
    # Reserve that token as well as its UTF8/sliced chunk copies conservatively.
    for token in encoder.iterencode(events.plain(value)):
        raw = token.encode('utf8')
        previous_size = size
        size += len(raw)
        budget.charge((size+15)//16-(previous_size+15)//16,
                      (size+511)//512-(previous_size+511)//512)
        peak = max(peak, len(raw) + min(CHUNK, len(raw)))
        old = getattr(budget, 'operational_scratch', 0)
        budget.charge(bytes_=max(0, peak-old))
        budget.operational_scratch = max(old, peak)
        for offset in range(0, len(raw), CHUNK):
            digest.update(raw[offset:offset+CHUNK])
    # Do not discount traffic or coefficients because the scratch is reusable.
    budget.serialized_traffic = getattr(budget, 'serialized_traffic', 0) + size
    return digest.hexdigest(), size


class Bridge(n.Bridge):
    def _integrity(self, head, budget):
        return stream((n.VERSION, self.reference, self.extensions,
                       self._fixtures, self._policy, head), budget)[0]


class Model(n.Model):
    def __init__(self, source, *, opt_in=False, **limits):
        if opt_in is not True:
            raise ValueError('explicit operational evidence opt-in required')
        super().__init__(source, opt_in=True, **limits)

    def _record_count(self, head):
        causal = self._a._head.causal
        count = (len(causal.book.records)+len(causal.book.events)+len(causal.receipts)
                 + len(causal.state.aliases)+2+len(self._intents)+len(self._source.metadata)
                 + len(self._initial)+len(head.records)+len(head.pools)+2
                 + len(getattr(head, 'orders', ())))
        for _, book in head.lifecycle_books:
            if type(book) is not Bridge or len(book._fixtures) != 1 or not book.extensions:
                raise ValueError('bounded operational bridge required')
            count += (len(book.states)+len(book._fixtures)+sum(len(f.rows) for f in book._fixtures)
                      + 2*len(book.audits)+sum(len(s.fills) for s in book.states)+len(book.extensions)
                      + sum(len(x.fixture.rows) for x in book.extensions)+1)
        return count + sum(len(r.result.events)+len(getattr(r.result, 'activations', ()))
            + len(r.result.consumptions)+(1 if r.result.observation else 0) for r in head.records)

    def _integrity(self, budget, head):
        original = n.source_plain(self._source)
        source_seal = stream((original, self._a_material()), budget)[0]
        if self.reference != n.Reference(stream((n.VERSION, original), budget)[0],
                                         stream(original, budget)[0], self._source.consumer.revision):
            raise ValueError('shared source reference mismatch')
        for _, book in head.lifecycle_books:
            if type(book) is not Bridge or book.reference != self.reference or book._intent_book is not self._a:
                raise ValueError('unresolved operational bridge')
            if book._seal != book._integrity(book._head, budget):
                raise ValueError('operational retained bridge integrity')
            for extension in book.extensions:
                if type(extension) is not n.Extension or extension.reference != self.reference:
                    raise ValueError('foreign operational extension reference')
            self._verify_extensions(book, budget)
        material = self._material(head)
        material_seal, size = stream(material, budget)
        # One manifest reference per retained operation plus root/source links.
        manifest = (VERSION, self.reference, source_seal, material_seal,
                    tuple((ids, book.audit_root) for ids, book in head.lifecycle_books),
                    self._segments(head, budget))
        c._charge(budget, manifest)
        budget.references += len(head.records)+2
        if budget.references > 4096:
            raise events.EvaluationLimitError('operational manifest references')
        return events.digest(events.plain(manifest))

    def _extend(self, prior, extension, budget):
        # D.1 validates manifests and prepares the private candidate. Its full
        # envelope reservation remains charged; use progressive seal thereafter.
        book = super()._extend(prior, extension, budget)
        book.__class__ = Bridge
        book._seal = book._integrity(book._head, budget)
        return book

    def segments(self, budget):
        """Resolvable append-only operation segments; no detached trusted hashes."""
        return self._segments(self._head, budget)

    def _segments(self, head, budget):
        root, result = '', []
        for ordinal, record in enumerate(head.records):
            digest, size = stream(record, budget)
            segment = Segment(self.reference.experiment, ordinal, root, digest, size)
            c._charge(budget, segment)
            budget.references += 1
            if budget.references > 4096:
                raise events.EvaluationLimitError('operational segment references')
            root = events.digest(events.plain(segment))
            result.append(segment)
        return tuple(result)

    def resolve(self, segment, budget):
        if type(segment) is not Segment or segment.scope != self.reference.experiment:
            raise ValueError('foreign operational segment')
        self._resident(budget, self._head)
        if self._integrity(budget, self._head) != self._seal:
            raise ValueError('operational segment source/head mismatch')
        segments = self.segments(budget)
        if not 0 <= segment.ordinal < len(segments) or segments[segment.ordinal] != segment:
            raise ValueError('missing or altered operational segment')
        return self._head.records[segment.ordinal]


class MarketModel(Model, n.MarketModel):
    def __init__(self, source, *, opt_in=False, **limits):
        if opt_in is not True:
            raise ValueError('explicit operational market evidence opt-in required')
        n.MarketModel.__init__(self, source, opt_in=True, **limits)

    run = c.Model.run
    _bridge = n.MarketModel._bridge


def replay(source, operations, *, expected, opt_in=False, market=False, **limits):
    if opt_in is not True or type(operations) is not tuple or len(operations) > 32:
        raise ValueError('explicit bounded operational replay required')
    model = (MarketModel if market else Model)(source, opt_in=True, **limits)
    used = dict(model.creation_cost)['work']
    maximum = limits.get('max_work', 2000000)
    results = []
    for command, tape in operations:
        if used >= maximum:
            return dict(verified=False, work=used, reason='cumulative replay capacity')
        model._limits = (model._limits[0], maximum-used, model._limits[2], model._limits[3])
        result = model.run(command, tape) if market else model.admit(command, tape) if type(command) is d.Admission else model.evaluate(command, tape)
        results.append(result)
        used += dict(result.cost)['work']
        if result.status in ('blocked', 'rejected'):
            return dict(verified=False, work=used, reason=result.reason)
    if used >= maximum:
        return dict(verified=False, work=used, reason='cumulative replay finalization capacity')
    try:
        model._limits = (model._limits[0], maximum-used, model._limits[2], model._limits[3])
        final_budget = model._budget()
        model._resident(final_budget, model._head)
        segments = model.segments(final_budget)
        used += final_budget.work
    except events.EvaluationLimitError as exc:
        return dict(verified=False, work=used+final_budget.work, reason=str(exc))
    verified = tuple(replace(r, cost=()) for r in results) == tuple(replace(r, cost=()) for r in expected)
    return dict(verified=verified, work=used, states=model.states, pools=model.pools,
                segments=segments, results=tuple(results))
