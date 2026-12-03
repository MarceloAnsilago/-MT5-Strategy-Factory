"""Pinned synthetic trading calendars. No real-market schedule is certified."""
from collections import defaultdict
from bisect import bisect_right
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from importlib.resources import files
from io import BytesIO
import hashlib
import re
from zoneinfo import ZoneInfo

from ..expressions import exact, identifier, integer
from ..expressions_v2 import instrument, _hash
from .causal_dataset import MINUTES, timestamp

VERSION = 'sf-calendar-1'
MAX_DAYS, MAX_INTERVALS = 3660, 50000
MAX_PLAN_CACHE = 8


class InvalidCalendar(ValueError):
    pass


class DataUnavailable(Exception):
    def __init__(self, reason, context=''):
        self.reason, self.context = reason, context
        super().__init__(reason, context)


class DataInconsistent(ValueError):
    reason = 'data_inconsistent'


@dataclass(frozen=True)
class Slot:
    identity: str
    timeframe: str
    label: str
    intervals: tuple
    covered: bool = True

    @property
    def start(self): return self.intervals[0][0]
    @property
    def end(self): return self.intervals[-1][1]


def zone_bytes(name):
    if type(name) is not str or not re.fullmatch(r'[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*', name):
        raise InvalidCalendar('invalid IANA timezone name')
    try:
        return files('tzdata.zoneinfo').joinpath(*name.split('/')).read_bytes()
    except (ModuleNotFoundError, FileNotFoundError) as exc:
        raise InvalidCalendar('pinned tzdata package/zone unavailable') from exc


def timezone_contract(name):
    return dict(name=name, tzif_sha256=hashlib.sha256(zone_bytes(name)).hexdigest())


def _date(value):
    if type(value) is not str or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise InvalidCalendar('ISO calendar date required')
    return date.fromisoformat(value)


def _clock(value):
    if type(value) is not str or not re.fullmatch(r'\d{2}:\d{2}', value):
        raise InvalidCalendar('HH:MM local boundary required')
    return time.fromisoformat(value)


def _wall(day, clock, fold, zone):
    wall = datetime.combine(day, _clock(clock))
    candidates = {}
    for f in (0,1):
        aware = wall.replace(tzinfo=zone, fold=f)
        utc = aware.astimezone(timezone.utc)
        if utc.astimezone(zone).replace(tzinfo=None) == wall:
            candidates[f] = utc
    if not candidates:
        raise InvalidCalendar('nonexistent DST wall boundary')
    if len(set(candidates.values())) > 1 and fold is None:
        raise InvalidCalendar('ambiguous DST wall boundary requires explicit fold')
    if fold is not None and fold not in candidates:
        raise InvalidCalendar('invalid DST fold')
    return candidates[fold if fold is not None else min(candidates)]


class TradingCalendar:
    def __init__(self, document):
        try:
            self._build(document)
        except (ValueError, OverflowError) as exc:
            if isinstance(exc, InvalidCalendar): raise
            raise InvalidCalendar(str(exc)) from exc

    def _build(self, d):
        exact(d, {'version','id','revision','market','provider','instrument','timezone',
                  'valid_from','valid_to','week','holidays','exceptions'})
        if d['version'] != VERSION: raise InvalidCalendar('unknown calendar version')
        for k in ('id','revision','market','provider'): identifier(d[k])
        instrument(d['instrument'])
        exact(d['timezone'], {'name','tzif_sha256'})
        raw = zone_bytes(d['timezone']['name'])
        if hashlib.sha256(raw).hexdigest() != d['timezone']['tzif_sha256']:
            raise InvalidCalendar('timezone rule fingerprint mismatch')
        self.zone = ZoneInfo.from_file(BytesIO(raw), key=d['timezone']['name'])
        self.first, self.until = _date(d['valid_from']), _date(d['valid_to'])
        if not 0 < (self.until-self.first).days <= MAX_DAYS:
            raise InvalidCalendar('calendar coverage limit')
        if type(d['week']) is not dict or any(k not in tuple(str(i) for i in range(7)) for k in d['week']):
            raise InvalidCalendar('weekly schedule keys must be weekdays 0..6')
        if type(d['holidays']) is not list or len(d['holidays'])>MAX_DAYS or type(d['exceptions']) is not dict or len(d['exceptions'])>MAX_DAYS:
            raise InvalidCalendar('bounded explicit holidays/exceptions required')
        holidays = {_date(v) for v in d['holidays']}
        if len(holidays) != len(d['holidays']): raise InvalidCalendar('duplicate holiday')
        exceptions = {_date(k):v for k,v in d['exceptions'].items()}
        if holidays.intersection(exceptions): raise InvalidCalendar('holiday/exception collision')
        if any(not self.first<=v<self.until for v in holidays|set(exceptions)):
            raise InvalidCalendar('holiday/exception outside coverage')
        def sessions(specs, day):
            if type(specs) is not list or len(specs)>8: raise InvalidCalendar('session count limit')
            result, names = [], set()
            for spec in specs:
                exact(spec, {'id','segments'}); identifier(spec['id'])
                if spec['id'] in names: raise InvalidCalendar('duplicate session name')
                names.add(spec['id'])
                if type(spec['segments']) is not list or not 1<=len(spec['segments'])<=8:
                    raise InvalidCalendar('segment count limit')
                intervals = []
                for seg in spec['segments']:
                    exact(seg, {'open','close','open_day','close_day','open_fold','close_fold'})
                    for k in ('open_day','close_day'): integer(seg[k],-1,1)
                    for k in ('open_fold','close_fold'):
                        if seg[k] is not None: integer(seg[k],-1,1)
                    start = _wall(day+timedelta(days=seg['open_day']),seg['open'],seg['open_fold'],self.zone)
                    end = _wall(day+timedelta(days=seg['close_day']),seg['close'],seg['close_fold'],self.zone)
                    if start>=end or intervals and start<intervals[-1][1]: raise InvalidCalendar('unordered/overlapping segments')
                    intervals.append((start,end))
                result.append(Slot(f"{d['id']}:{d['revision']}:{day}:{spec['id']}",'SESSION',day.isoformat(),tuple(intervals)))
            if any(a.end>b.start for a,b in zip(result,result[1:])):
                raise InvalidCalendar('unordered/overlapping sessions')
            return result
        # Validate even weekly rules that happen not to be exercised in coverage.
        for specs in d['week'].values():
            names=set()
            if type(specs) is not list or len(specs)>8:raise InvalidCalendar('session count limit')
            for spec in specs:
                exact(spec,{'id','segments'});identifier(spec['id'])
                if spec['id'] in names:raise InvalidCalendar('duplicate inactive session name')
                names.add(spec['id'])
                if type(spec['segments']) is not list or not 1<=len(spec['segments'])<=8:raise InvalidCalendar('segment count limit')
                for seg in spec['segments']:
                    exact(seg,{'open','close','open_day','close_day','open_fold','close_fold'})
                    _clock(seg['open']);_clock(seg['close'])
                    for key in ('open_day','close_day'):integer(seg[key],-1,1)
                    for key in ('open_fold','close_fold'):
                        if seg[key] is not None:integer(seg[key],0,1)
        all_sessions = []
        for i in range((self.until-self.first).days):
            day = self.first+timedelta(days=i)
            specs = [] if day in holidays else exceptions.get(day,d['week'].get(str(day.weekday()),[]))
            all_sessions.extend(sessions(specs,day))
        intervals = sorted((a,b) for s in all_sessions for a,b in s.intervals)
        if len(intervals)>MAX_INTERVALS or any(a[1]>b[0] for a,b in zip(intervals,intervals[1:])):
            raise InvalidCalendar('calendar intervals overlap or exceed budget')
        self.document = deepcopy(d)
        self.document['holidays'] = sorted(d['holidays'])
        self.identity = _hash(self.document)
        self.instrument = d['instrument']
        self.sessions = tuple(sorted(all_sessions,key=lambda s:s.start))
        self.intervals = tuple(intervals)
        self.interval_starts = tuple(a for a,b in intervals)
        self.session_starts = tuple(s.start for s in self.sessions)
        self.holidays = frozenset(holidays)
        self._slots = {}

    def status(self, decision):
        t = timestamp(decision)
        i=bisect_right(self.interval_starts,t)-1
        if i>=0 and t<self.intervals[i][1]: return 'market_open'
        j=bisect_right(self.session_starts,t)-1
        if j>=0 and t<self.sessions[j].end: return 'planned_break'
        local=t.astimezone(self.zone);day=local.date()
        # A holiday belongs to a trade label, which may start on the prior civil day.
        for offset in (-1,0,1):
            ordinal=day.toordinal()+offset
            if not 1<=ordinal<=date.max.toordinal():continue
            label=date.fromordinal(ordinal)
            if label not in self.holidays:continue
            for spec in self.document['week'].get(str(label.weekday()),[]):
                for seg in spec['segments']:
                    try:
                        start=datetime.combine(label+timedelta(days=seg['open_day']),_clock(seg['open']))
                        end=datetime.combine(label+timedelta(days=seg['close_day']),_clock(seg['close']))
                    except OverflowError:continue
                    if start<=local.replace(tzinfo=None)<end:return 'holiday'
        if not self.first<=day<self.until: return 'calendar_unknown'
        if day in self.holidays: return 'holiday'
        return 'market_closed'

    def slots(self, timeframe, *, horizon=None):
        cache_key=(timeframe,horizon if timeframe in MINUTES else None)
        if cache_key in self._slots: return self._slots[cache_key]
        if timeframe == 'SESSION': result = self.sessions
        elif timeframe in MINUTES:
            step=timedelta(minutes=MINUTES[timeframe]); result=[]
            for session in self.sessions:
                for start,end in session.intervals:
                    cursor=start
                    while cursor<end and (horizon is None or cursor<=horizon):
                        stop=min(cursor+step,end)
                        result.append(Slot(f'{session.identity}:{timeframe}:{cursor.isoformat()}',timeframe,session.label,((cursor,stop),)))
                        if len(result)>100000:
                            from ..expressions_v3 import EvaluationLimitError
                            raise EvaluationLimitError('calendar aggregation plan exceeds 100000 bars')
                        cursor=stop
            result=tuple(result)
        elif timeframe in ('D1','W1','MN1'):
            groups=defaultdict(list)
            for s in self.sessions:
                day=_date(s.label)
                label=day if timeframe=='D1' else day-timedelta(days=day.weekday()) if timeframe=='W1' else day.replace(day=1)
                groups[label].append(s)
            result=[]
            for day,ss in sorted(groups.items()):
                end=(day+timedelta(days=1) if timeframe=='D1' else day+timedelta(days=7) if timeframe=='W1' else
                     date(day.year+1,1,1) if day.month==12 else date(day.year,day.month+1,1))
                covered=self.first<=day and end<=self.until
                result.append(Slot(f'{self.identity}:{timeframe}:{day}',timeframe,day.isoformat(),
                                   tuple(i for s in ss for i in s.intervals),covered))
            result=tuple(result)
        else: raise InvalidCalendar('unsupported calendar timeframe')
        if len(self._slots)>=MAX_PLAN_CACHE:
            self._slots.pop(next(iter(self._slots)))
        self._slots[cache_key]=result
        return result

    def select(self, timeframe, mode, shift, decision):
        t=timestamp(decision)
        if self.status(decision)=='calendar_unknown': raise DataUnavailable('calendar_unknown')
        slots=self.slots(timeframe,horizon=t)
        if mode=='closed':
            candidates=[s for s in slots if s.end<=t]
            if len(candidates)<shift: raise DataUnavailable('insufficient_history',timeframe)
            selected=candidates[-shift]
        else:
            candidates=[s for s in slots if s.start<=t<s.end]
            if not candidates: raise DataUnavailable(self.status(decision),timeframe)
            selected=candidates[-1]
        if not selected.covered: raise DataUnavailable('calendar_unknown',selected.identity)
        return selected
