"""Bounded, instrumented causal context for the opt-in integrated executor."""
from time import perf_counter
from datetime import timedelta
from decimal import Decimal
from bisect import bisect_right
from .volume_dataset import VolumeContext
from .calendar_series import Proof,Bar,MINUTES,DataUnavailable,EvaluationLimitError,_hash,_text,_price


class IntegratedContext(VolumeContext):
    def __init__(self,dataset,decision,*,max_work,manifests,metrics=None):
        from .causal_dataset import timestamp
        self.metrics=metrics if metrics is not None else {}
        count=0;at=timestamp(decision)
        for bar in dataset._bars:
            if bar.available>at:break
            count+=1
            if 2*count>100000:raise EvaluationLimitError('causal context modeled memory limit')
        super().__init__(dataset,decision,max_work=max_work,manifests=manifests)

    def slots(self,timeframe):
        if self.calendar is not None and timeframe in MINUTES and timeframe not in self.slots_cache:
            estimate=0
            for start,end in self.calendar.intervals:
                if start>self.decision:break
                self.charge()
                seconds=max(0,(min(end,self.decision)-start).total_seconds())
                estimate+=int(seconds//(MINUTES[timeframe]*60))+1
                if self.modeled_entries()+getattr(self,'reserved_entries',0)+2*estimate>100000:raise EvaluationLimitError('causal slot modeled memory allocation bound')
        return super().slots(timeframe)

    def modeled_entries(self):
        return (len(self.source_times)+len(self.source_hashes)+len(self.bar_cache)+
                sum(len(s) for s in self.slots_cache.values())+
                sum(len(s) for s in self.end_cache.values())+
                sum(len(s) for s in self.samples_cache.values()))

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
        began=perf_counter()
        proof_key=_hash(dict(reference=reference,at=at.isoformat()))
        source_index=bisect_right(self.source_times,observed)-1
        source_hash=self.source_hashes[source_index] if source_index>=0 else None
        proof_hash=_hash(dict(calendar=self.calendar.identity,source_prefix=source_hash,slot=slot.identity,
                              observed=observed.isoformat(),value=_text(value)))
        self.proofs[proof_key]=Proof(proof_key,at.isoformat(),slot.identity,observed.isoformat(),_text(value),proof_hash)
        self.metrics['source_proof_seconds']=self.metrics.get('source_proof_seconds',0)+(perf_counter()-began)
        return value
