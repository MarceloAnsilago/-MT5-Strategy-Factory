"""Opt-in synthetic volume sidecars; existing OHLC datasets remain immutable."""
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal,localcontext,ROUND_HALF_EVEN
from pathlib import Path
from types import MappingProxyType
import hashlib,json
from .calendar_series import CalendarDataset,SeriesContext
from .causal_dataset import timestamp,MINUTES,floor_bar
from .trading_calendar import DataUnavailable
from .. import expressions as v1,expressions_v2 as v2

VERSION='sf-volume-source-1'
DATASET_VERSION='sf-volume-dataset-1'
FIELDS={'version','id','instrument','timeframe','provider','nature','unit','origin','availability',
        'coverage_from','coverage_until','dataset_id','revision','aggregation','support'}
UNITS={'tick_count':('ticks',),'traded_quantity':('shares','contracts','lots'),
       'financial_value':('currency_units',),'trade_count':('trades',),
       'aggression_buy':('shares','contracts','lots'),'aggression_sell':('shares','contracts','lots')}


def metadata(value):
    v1.exact(value,FIELDS);d=deepcopy(value)
    if d['version']!=VERSION:raise ValueError('unknown volume source version')
    v1.identifier(d['id']);v2.instrument(d['instrument'])
    for key in ('provider','origin','dataset_id','revision'):
        if type(d[key]) is not str or not 1<=len(d[key])<=160 or not d[key].isprintable():raise ValueError('bounded explicit volume provenance required')
    if any(type(d[key]) is not str for key in ('timeframe','nature','unit','support','aggregation','availability')):raise ValueError('closed volume metadata categories required')
    if d['timeframe'] not in ('M1','M5'):raise ValueError('volume base timeframe')
    if d['nature'] not in UNITS or d['unit'] not in UNITS[d['nature']]:raise ValueError('volume nature/unit mismatch')
    if d['support'] not in ('supported','unsupported'):raise ValueError('explicit source support required')
    if d['support']=='supported' and d['nature'] not in ('tick_count','traded_quantity'):raise ValueError('nature needs a separate verified source contract')
    if d['aggregation']!='sum' or d['availability']!='synthetic_nominal_close_states':raise ValueError('unknown volume aggregation/availability')
    a,b=timestamp(d['coverage_from']),timestamp(d['coverage_until'])
    if a>=b:raise ValueError('volume coverage')
    d['coverage_from']=a.isoformat();d['coverage_until']=b.isoformat()
    return d


def identity(value):return v2._hash(metadata(value))


class VolumeDataset(CalendarDataset):
    """Audited synthetic sidecar; no inference from legacy zero-valued volume fields."""
    def __init__(self,prices,package):
        if not isinstance(prices,CalendarDataset):raise TypeError('CalendarDataset required')
        super().__init__(prices.source,prices.calendar,coverage_from=prices.first.isoformat(),coverage_until=prices.until.isoformat())
        v1.exact(package,{'version','classification','sources'})
        if package['version']!=DATASET_VERSION or package['classification']!='synthetic_only':raise ValueError('explicit synthetic volume dataset contract required')
        sources=package['sources']
        if type(sources) is not list or not 1<=len(sources)<=8:raise ValueError('volume source count limit')
        manifests={};records={};ids=set();total=0
        for source in sources:
            v1.exact(source,{'metadata','rows'});m=metadata(source['metadata']);key=identity(m)
            if m['id'] in ids:raise ValueError('duplicate volume source id')
            ids.add(m['id'])
            if m['instrument']!=self.symbol or m['timeframe']!=self.period:raise ValueError('volume/prices instrument or base timeframe mismatch')
            if type(source['rows']) is not list:raise ValueError('volume rows list required')
            if m['support']=='unsupported' and source['rows']:raise ValueError('unsupported source cannot claim observations')
            rows={};last=None;step=timedelta(minutes=MINUTES[self.period])
            for row in source['rows']:
                total+=1
                if total>100000:raise ValueError('volume dataset row limit')
                v1.exact(row,{'time','state','value'});t=timestamp(row['time'])
                if last is not None and t<=last:raise ValueError('duplicate/unordered volume rows')
                last=t
                if t!=floor_bar(t,MINUTES[self.period]) or t not in self._by_time:raise ValueError('volume row without matching audited price bar')
                if not timestamp(m['coverage_from'])<=t or t+step>timestamp(m['coverage_until']):raise ValueError('volume row outside declared coverage')
                state=row['state'];value=row['value']
                if state not in ('observed','missing','pending','invalid'):raise ValueError('unknown volume observation state')
                if state=='observed':
                    value=v1.number(value)
                    if value<0 or m['nature']=='tick_count' and value!=value.to_integral_value():raise ValueError('raw volume must be nonnegative; tick count integral')
                elif value is not None:raise ValueError('unavailable volume cannot contain a numeric substitute')
                rows[t]=(state,value)
            manifests[key]=MappingProxyType(m);records[key]=MappingProxyType(rows)
        self.volume_manifests=MappingProxyType(manifests);self.volume_records=MappingProxyType(records)
        self.volume_audit=MappingProxyType(dict(version=DATASET_VERSION,classification='synthetic_only',sources=len(sources),rows=total,
            payload_sha256=v2._hash(dict(manifests=[dict(m) for m in manifests.values()],records={key:[dict(time=t.isoformat(),state=state,value=str(value) if value is not None else None) for t,(state,value) in rows.items()] for key,rows in records.items()}))))

    @classmethod
    def from_fixture(cls,prices,path,sha256):
        with Path(path).open('rb') as stream:raw=stream.read(32*1024*1024+1)
        if len(raw)>32*1024*1024:raise ValueError('volume fixture byte limit')
        if hashlib.sha256(raw).hexdigest()!=sha256:raise ValueError('volume fixture hash mismatch')
        return cls(prices,json.loads(raw.decode('utf-8')))

    def record(self,manifest,opened):
        key=identity(manifest)
        if key not in self.volume_manifests:raise DataUnavailable('volume_source_mismatch',manifest['id'])
        if manifest['support']=='unsupported':raise DataUnavailable('volume_not_supported',manifest['id'])
        state,value=self.volume_records[key].get(opened,('missing',None))
        if state!='observed':raise DataUnavailable({'missing':'volume_missing','pending':'volume_not_yet_available','invalid':'volume_invalid'}[state],opened.isoformat())
        return value

    def aggregate_volume(self,manifest,slot,at,charge):
        if slot.end>at:raise DataUnavailable('volume_not_yet_available')
        if slot.start<timestamp(manifest['coverage_from']) or slot.end>timestamp(manifest['coverage_until']):raise DataUnavailable('volume_outside_coverage')
        total=Decimal(0);step=timedelta(minutes=MINUTES[self.period])
        with localcontext() as ctx:
            ctx.prec=128;ctx.rounding=ROUND_HALF_EVEN
            for a,b in slot.intervals:
                t=a
                while t<b:
                    charge()
                    if t+step>b:raise DataUnavailable('source_resolution_unavailable')
                    total+=self.record(manifest,t);t+=step
        return v1.number(total)


class VolumeContext(SeriesContext):
    def __init__(self,dataset,decision,*,max_work,manifests):
        super().__init__(dataset,decision,max_work=max_work)
        self.volume_sources=tuple(metadata(m) for m in sorted(manifests,key=identity))
        if self.volume_sources and not isinstance(dataset,VolumeDataset):raise TypeError('opt-in VolumeDataset required for volume sources')
        digest=v2._hash(dict(volume_sources=self.volume_sources))
        for index,t in enumerate(self.source_times):
            if not self.volume_sources:break
            bar=dataset._bars[index];samples=[]
            for manifest in self.volume_sources:
                self.charge()
                try:value=dataset.record(manifest,bar.opened);entry=dict(state='observed',value=str(value))
                except DataUnavailable as exc:entry=dict(state=exc.reason)
                samples.append(dict(source=identity(manifest),**entry))
            digest=v2._hash(dict(previous=digest,opened=bar.opened.isoformat(),samples=samples))
            self.source_hashes[index]=v2._hash(dict(ohlc=self.source_hashes[index],volume_prefix=digest))

    def session_group(self,slot):
        from bisect import bisect_right
        self.charge();i=bisect_right(self.calendar.session_starts,slot.start)-1
        session=self.calendar.sessions[i] if i>=0 else None
        if session is None or slot.end>session.end:return None,False
        if not all(any(x<=a and b<=y for x,y in session.intervals) for a,b in slot.intervals):return None,False
        return session.identity,session.start>=self.data.first
