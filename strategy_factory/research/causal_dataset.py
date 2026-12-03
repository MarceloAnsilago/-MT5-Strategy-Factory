"""Causal offline resampling over the existing audited M1/M5 dataset format."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from ..history_audit import audit_snapshot, _stamp
from ..expressions import number
from .local_dataset import load_dataset

MINUTES = {'M1': 1, 'M5': 5, 'M15': 15, 'H1': 60}
MAX_ROWS = 100000


def timestamp(value):
    if isinstance(value, str) and value[-6:-5] in ("+", "-") and int(value[-2:]) >= 60:
        raise ValueError("invalid timestamp offset minutes")
    stamp = _stamp(value)
    if stamp.tzinfo is None:
        raise ValueError('explicit timezone required for causal alignment')
    return stamp.astimezone(timezone.utc)


def floor_bar(stamp, minutes):
    midnight = stamp.replace(hour=0, minute=0, second=0, microsecond=0)
    return midnight + timedelta(minutes=((stamp.hour*60+stamp.minute)//minutes)*minutes)


@dataclass(frozen=True)
class Bar:
    opened: datetime
    closed: datetime
    available: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal

    def prices(self):
        return {key: getattr(self, key) for key in ('open', 'high', 'low', 'close')}


class CausalDataset:
    """Audit synthetic PETR4 inputs; do not certify source/market coverage.

    Historical OHLC is available at nominal close, never during its own bar.
    No source mutation is retained. All target bars are derived from one source.
    """
    def __init__(self, snapshot, *, timezone_label, availability):
        if availability != "synthetic_nominal_close":
            raise ValueError("explicit synthetic nominal-close availability required")
        if timezone_label not in ('UTC', 'explicit_offsets'):
            raise ValueError('unknown timezone cannot align multiple timeframes')
        if type(snapshot) is not dict or type(snapshot.get('history')) is not list or not 0 < len(snapshot['history']) <= MAX_ROWS:
            raise ValueError('bounded nonempty source history required')
        audit = audit_snapshot(snapshot, source_id='expression_source', timezone_label=timezone_label,
                               origin='offline_expression_input_unverified')
        if audit['errors']:
            raise ValueError('invalid audited source')
        step = timedelta(minutes=MINUTES[snapshot['period']])
        bars = []
        for row in snapshot['history']:
            opened = timestamp(row['time'])
            if opened != floor_bar(opened, MINUTES[snapshot['period']]):
                raise ValueError('source grid not aligned in UTC')
            if bars and opened <= bars[-1].opened:
                raise ValueError('duplicate or unordered source timestamps')
            try:
                closed = opened+step
            except OverflowError as exc:
                raise ValueError('source timestamp exceeds supported calendar') from exc
            bars.append(Bar(opened, closed, closed,
                            *(number(row[k]) for k in ('open','high','low','close'))))
        self.symbol = snapshot['symbol']
        self.period = snapshot['period']
        self._bars = tuple(bars)
        self._by_time = {b.opened: b for b in bars}
        self.audit = audit
        self.source_manifest = None

    @classmethod
    def from_approved(cls, path, *, availability, **kwargs):
        """Retain the loader's approved manifest, hash and path controls."""
        loaded = load_dataset(path, **kwargs)
        result = cls(loaded['snapshot'], timezone_label=kwargs.get('timezone_label', 'unknown'), availability=availability)
        result.source_manifest = loaded['manifest']
        return result

    def _aggregate(self, start, end, decision):
        base = MINUTES[self.period]
        rows = []
        cursor = start
        while cursor < end:
            row = self._by_time.get(cursor)
            if row is None or row.closed > decision or row.available > decision:
                raise ValueError('causal data unavailable or incomplete bucket')
            rows.append(row)
            cursor += timedelta(minutes=base)
        if not rows or cursor != end:
            raise ValueError('intrabar boundary cannot be reconstructed')
        return Bar(start, end, max(b.available for b in rows), rows[0].open,
                   max(b.high for b in rows), min(b.low for b in rows), rows[-1].close)

    def select(self, instrument, timeframe, mode, shift, decision):
        if instrument != self.symbol:
            raise ValueError('instrument dataset unavailable')
        if timeframe not in MINUTES or MINUTES[timeframe] < MINUTES[self.period]:
            raise ValueError('unsupported source/target timeframe')
        if type(shift) is not int or mode not in ('closed','forming') or (mode=='closed' and not 1<=shift<=10000) or (mode=='forming' and shift!=0):
            raise ValueError('invalid candle mode/shift')
        stamp = timestamp(decision)
        size = MINUTES[timeframe]
        anchor = floor_bar(stamp, size)
        if mode == 'forming':
            if size <= MINUTES[self.period] or stamp <= anchor or stamp != floor_bar(stamp, MINUTES[self.period]):
                raise ValueError('source does not permit causal intrabar reconstruction')
            return self._aggregate(anchor, stamp, stamp)
        try:
            start = anchor - timedelta(minutes=size*shift)
        except OverflowError as exc:
            raise ValueError('shift exceeds supported calendar') from exc
        return self._aggregate(start, start+timedelta(minutes=size), stamp)

    def history(self, instrument, timeframe, shift, decision):
        """Contiguous prefix ending at the selected closed candle; reset at gaps."""
        target = self.select(instrument, timeframe, 'closed', shift, decision)
        size = timedelta(minutes=MINUTES[timeframe])
        rows = [target]
        first = self._bars[0].opened
        start = target.opened
        while start - first >= size:
            start -= size
            try:
                rows.append(self._aggregate(start, start+size, timestamp(decision)))
            except ValueError:
                break
        return tuple(reversed(rows))
