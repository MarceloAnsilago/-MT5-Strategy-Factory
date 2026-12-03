"""Calendar-aware causal series with typed availability and per-evaluation caches."""
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from bisect import bisect_right

from .causal_dataset import CausalDataset, MINUTES, Bar, timestamp
from .trading_calendar import TradingCalendar, DataUnavailable, DataInconsistent
from .indicator_registry import values, history_requirements
from ..expressions_v2 import _price, _hash, _text
from ..expressions_v3 import EvaluationLimitError


class CalendarDataset:
    def __init__(self, source, calendar, *, coverage_from, coverage_until):
        if not isinstance(source,CausalDataset): raise TypeError('audited CausalDataset required')
        if calendar is not None and not isinstance(calendar,TradingCalendar): raise TypeError('TradingCalendar or None required')
        self.source, self.calendar = source, calendar
        self.first, self.until = timestamp(coverage_from), timestamp(coverage_until)
        if self.first>=self.until: raise DataInconsistent('invalid explicit data coverage')
        self.symbol, self.period = source.symbol, source.period
        if calendar is not None and calendar.instrument!=self.symbol:
            raise DataInconsistent('source/calendar instrument mismatch')
        self._bars = tuple(source._bars)
        self._by_time = {b.opened:b for b in self._bars}
        for bar in self._bars:
            if bar.opened<self.first or bar.available>self.until:
                raise DataInconsistent('source outside declared data coverage')
            if calendar is None: continue
            position=bisect_right(calendar.interval_starts,bar.opened)-1
            match=calendar.intervals[position] if position>=0 and bar.opened<calendar.intervals[position][1] else None
            if match is None:
                if calendar.status(bar.opened.isoformat())=='calendar_unknown': continue
                raise DataInconsistent('source candle during a scheduled market closure')
            a,b=match
            if bar.closed>b or (bar.opened-a).total_seconds()%(60*MINUTES[self.period]):
                raise DataInconsistent('source candle incompatible with session grid')

    def status(self, decision):
        if self.calendar is None: return 'calendar_unknown'
        state=self.calendar.status(decision)
        if state!='market_open': return state
        t=timestamp(decision)
        if not self.first<=t<=self.until: return 'insufficient_history'
        for slot in self.calendar.slots(self.period,horizon=t):
            if slot.start>=t: break
            if slot.end<=t and slot.start>=self.first and slot.start not in self._by_time:
                return 'expected_candle_missing'
        return 'candle_forming'


@dataclass(frozen=True)
class Proof:
    query: str
    decision: str
    slot: str
    observed_until: str
    value: str
    history_sha256: str


class SeriesContext:
    def __init__(self, dataset, decision, *, max_work=2_000_000):
        if not isinstance(dataset,CalendarDataset): raise TypeError('CalendarDataset required')
        self.data=dataset;self.decision=timestamp(decision);self.limit=max_work;self.work=0
        self.calendar=dataset.calendar
        self.bar_cache={};self.indicator_cache={};self.slots_cache={};self.proofs={};self.end_cache={};self.samples_cache={}
        self.source_times=[];self.source_hashes=[]
        digest=_hash(dict(calendar=dataset.calendar.identity if dataset.calendar else None,coverage_from=dataset.first.isoformat()))
        for bar in dataset._bars:
            if bar.available>self.decision:break
            self.charge()
            digest=_hash(dict(previous=digest,opened=bar.opened.isoformat(),closed=bar.closed.isoformat(),
                              prices={k:_text(v) for k,v in bar.prices().items()}))
            self.source_times.append(bar.available);self.source_hashes.append(digest)

    def charge(self, cost=1):
        self.work+=cost
        if self.work>self.limit: raise EvaluationLimitError('calendar/history evaluation budget exceeded')

    def slots(self, timeframe):
        if self.calendar is None: raise DataUnavailable('calendar_unknown')
        if timeframe in MINUTES and MINUTES[timeframe]<MINUTES[self.data.period]:
            raise DataUnavailable('source_resolution_unavailable',timeframe)
        if timeframe not in self.slots_cache:
            slots=self.calendar.slots(timeframe,horizon=self.decision)
            # Charge only the causal plan; valid future additions cannot change cost.
            slots=tuple(s for s in slots if s.start<=self.decision)
            self.charge(len(slots))
            self.slots_cache[timeframe]=slots
            self.end_cache[timeframe]=tuple(s.end for s in slots)
        return self.slots_cache[timeframe]

    def select(self, timeframe, mode, shift, at):
        if self.calendar is None: raise DataUnavailable('calendar_unknown')
        if at>self.decision: raise DataUnavailable('future_access')
        if self.calendar.status(at.isoformat())=='calendar_unknown': raise DataUnavailable('calendar_unknown')
        slots=self.slots(timeframe)
        count=bisect_right(self.end_cache[timeframe],at)
        if mode=='closed':
            if count<shift: raise DataUnavailable('insufficient_history',timeframe)
            slot=slots[count-shift]
        else:
            if count>=len(slots) or not slots[count].start<=at<slots[count].end:
                raise DataUnavailable(self.calendar.status(at.isoformat()),timeframe)
            slot=slots[count]
        if not slot.covered: raise DataUnavailable('calendar_unknown',slot.identity)
        return slot

    def bar(self, slot, at):
        self.charge()
        if not slot.covered: raise DataUnavailable('calendar_unknown',slot.identity)
        stop=min(at,slot.end)
        key=(slot.identity,stop)
        if key in self.bar_cache:
            cached=self.bar_cache[key]
            if isinstance(cached,DataUnavailable): raise cached
            return cached
        try:
            rows=[];step=timedelta(minutes=MINUTES[self.data.period])
            for start,end in slot.intervals:
                end=min(end,stop)
                cursor=start
                while cursor<end:
                    self.charge()
                    if cursor<self.data.first or cursor+step>self.data.until:
                        raise DataUnavailable('insufficient_history',slot.identity)
                    if cursor+step>end: raise DataUnavailable('candle_forming',slot.identity)
                    row=self.data._by_time.get(cursor)
                    if row is None: raise DataUnavailable('expected_candle_missing',cursor.isoformat())
                    if row.available>at: raise DataUnavailable('candle_forming',cursor.isoformat())
                    rows.append(row);cursor+=step
            if not rows: raise DataUnavailable('candle_forming',slot.identity)
            bar=Bar(slot.start,rows[-1].closed,max(r.available for r in rows),rows[0].open,max(r.high for r in rows),
                    min(r.low for r in rows),rows[-1].close)
            self.bar_cache[key]=bar
            return bar
        except DataUnavailable as exc:
            self.bar_cache[key]=exc
            raise

    def window(self, timeframe, period, offset, at):
        slots=self.slots(timeframe);count=bisect_right(self.end_cache[timeframe],at)
        if count<period+offset: raise DataUnavailable('insufficient_history',timeframe)
        selected=slots[count-offset-period:count-offset]
        for slot in selected: self.bar(slot,slot.end)
        return selected

    def indicator(self, reference, at):
        tf=reference['timeframe'];name=reference['indicator'];p=reference['parameters']['period'];buffer=reference['buffer']
        target=self.select(tf,'closed',reference['shift'],at)
        key=(tf,name,p,buffer)
        if key not in self.indicator_cache:
            slots=[s for s in self.slots(tf) if s.end<=self.decision and s.start>=self.data.first and s.covered]
            rows=[];out={};gap=None
            for slot in slots:
                if gap is not None:
                    out[slot.identity]=gap;continue
                try:
                    if not slot.covered: raise DataUnavailable('calendar_unknown',slot.identity)
                    rows.append(self.bar(slot,slot.end).prices())
                except DataUnavailable as exc:
                    gap=exc;out[slot.identity]=exc
            self.charge(len(rows)*(p+8 if name=='SMA' else 8))
            computed=values(name,rows,p,buffer)
            i=0
            for slot in slots:
                if slot.identity in out: continue
                value=computed[i];i+=1
                out[slot.identity]=(DataUnavailable('insufficient_history',name) if value is None else value)
            self.indicator_cache[key]=out
        result=self.indicator_cache[key].get(target.identity,DataUnavailable('insufficient_history',name))
        if isinstance(result,DataUnavailable): raise result
        return result,target

    def read(self, reference, at):
        if reference['instrument']!=self.data.symbol: raise DataUnavailable('instrument_unavailable')
        if reference['kind']=='indicator_ref':
            value,slot=self.indicator(reference,at)
            observed=slot.end
        elif reference['kind']=='price_ref':
            slot=self.select(reference['timeframe'],reference['mode'],reference['shift'],at)
            if reference['mode']=='forming' and reference['series']=='close':
                raise DataUnavailable('final_value_unavailable',slot.identity)
            if reference['series']=='open':
                plan=self.slots(self.data.period);i=bisect_right(self.end_cache[self.data.period],slot.start)
                first=plan[i] if i<len(plan) and plan[i].start==slot.start else None
                if first is None or first.end>at:raise DataUnavailable('candle_forming',slot.identity)
                bar=self.bar(first,first.end)
            else:bar=self.bar(slot,at)
            value=_price(bar,reference['series']);observed=bar.closed
        else:
            slot=self.select(reference['timeframe'],reference['mode'],reference['shift'],at)
            tf=reference['candle_timeframe']
            sample_key=(slot.identity,tf)
            if sample_key not in self.samples_cache:
                plan=self.slots(tf);self.charge(len(plan))
                self.samples_cache[sample_key]=tuple(s for s in plan if any(a<=s.start and s.end<=b for a,b in slot.intervals))
            samples=self.samples_cache[sample_key]
            if reference['select']=='first_candle' or reference['select']=='aggregate' and reference['series']=='open':
                if not samples or samples[0].end>at: raise DataUnavailable('candle_forming',slot.identity)
                bar=self.bar(samples[0],samples[0].end)
            elif reference['select']=='last_closed_candle':
                samples=[s for s in samples if s.end<=at]
                if not samples: raise DataUnavailable('candle_forming',slot.identity)
                bar=self.bar(samples[-1],samples[-1].end)
            else:
                if reference['mode']=='forming' and reference['series']=='close':
                    raise DataUnavailable('final_value_unavailable',slot.identity)
                closed=[s for s in samples if s.end<=at]
                if reference['series']=='count':
                    for s in closed:self.bar(s,s.end)
                    value=Decimal(len(closed));bar=None
                else:
                    if any(s.start<at<s.end for s in samples):
                        raise DataUnavailable('candle_forming',slot.identity)
                    rows=[self.bar(s,s.end) for s in closed]
                    if not rows:raise DataUnavailable('candle_forming',slot.identity)
                    bar=Bar(rows[0].opened,rows[-1].closed,rows[-1].available,rows[0].open,
                            max(r.high for r in rows),min(r.low for r in rows),rows[-1].close)
            if reference['series']!='count':value=_price(bar,reference['series'])
            observed=bar.closed if bar is not None else min(at,slot.end)
        proof_key=_hash(dict(reference=reference,at=at.isoformat()))
        source_index=bisect_right(self.source_times,observed)-1
        source_hash=self.source_hashes[source_index] if source_index>=0 else None
        proof_hash=_hash(dict(calendar=self.calendar.identity,source_prefix=source_hash,slot=slot.identity,
                              observed=observed.isoformat(),value=_text(value)))
        self.proofs[proof_key]=Proof(proof_key,at.isoformat(),slot.identity,observed.isoformat(),_text(value),proof_hash)
        return value
