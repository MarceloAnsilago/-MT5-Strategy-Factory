"""SF-O12.4 deterministic calendar, history, causal and compatibility tests."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from decimal import Decimal
import hashlib,json
from pathlib import Path
import unittest
from unittest.mock import patch

from strategy_factory import expressions as v1,expressions_v2 as v2,expressions_v3 as v3,expressions_v4 as v4
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.local_dataset import ApprovedDataset,approved_dataset
from strategy_factory.research.trading_calendar import TradingCalendar,InvalidCalendar,DataInconsistent,timezone_contract
from strategy_factory.research.calendar_series import CalendarDataset,SeriesContext

ROOT=Path(__file__).resolve().parents[1]
DECISION='2026-02-02T10:25:00Z'


def segment(start,end,day=0,fold=None):
    return dict(open=start,close=end,open_day=0,close_day=day,open_fold=fold,close_fold=fold)


def calendar_doc(name,first,until,specs,zone='UTC',days=range(5)):
    return dict(version='sf-calendar-1',id=name,revision='r1',market='synthetic_only',provider='fixture_only',instrument='PETR4',
                timezone=timezone_contract(zone),valid_from=first,valid_to=until,
                week={str(i):deepcopy(specs) for i in days},holidays=[],exceptions={})


def c(value,kind='scalar',instrument=None):return dict(kind='constant',type=kind,instrument=instrument,value=value)
def op(kind,*args):return dict(kind=kind,args=list(args))
def ref(series='close',tf='M5',shift=1,mode='closed'):
    return dict(kind='price_ref',instrument='PETR4',timeframe=tf,series=series,shift=shift,mode=mode)
def ind(name='SMA',period=2,tf='M5',shift=1):
    return dict(kind='indicator_ref',instrument='PETR4',timeframe=tf,series='close' if name in ('SMA','EMA','RSI') else 'ohlc',
                indicator=name,buffer='main',parameters=dict(period=period),mode='closed',shift=shift)
def period(series='high',tf='SESSION',shift=0,mode='forming',select='aggregate',candle='M5'):
    return dict(kind='period_ref',instrument='PETR4',timeframe=tf,series=series,shift=shift,mode=mode,select=select,candle_timeframe=candle)
def query(kind,series,n=5,offset=0,tf='M5'):
    return dict(kind=kind,instrument='PETR4',timeframe=tf,period=n,offset=offset,series=series)
def doc(expr,calendar,parameters=None):
    return dict(version=v4.VERSION,registry='sf-indicators-1',types='sf-types-1',evaluation='strict_calendar_snapshot',
                calendar=dict(version='sf-calendar-1',identity=calendar.identity),primary=dict(instrument='PETR4',timeframe='M5'),
                parameters=parameters or {},constraints=[],expression=expr)
def integer(value,domain):return dict(type='integer',instrument=None,mode='variable',value=value,domain=domain)


def snapshot_of(source):
    return dict(ok=True,symbol=source.symbol,period=source.period,history=[dict(time=b.opened.isoformat(),**{k:float(v) for k,v in b.prices().items()},tick_volume=1,volume=1,spread=0) for b in source._bars])


def fixtures():
    calendars=json.loads((ROOT/'config/generator/calendar_v1_examples.json').read_text())['calendars']
    data=json.loads((ROOT/'config/generator/expressions_v4_examples.json').read_text())
    result={}
    for name,src in data['sources'].items():
        if 'derived_from' in src:
            parent=result[src['derived_from']];raw=snapshot_of(parent.source)
            raw['history']=[r for r in raw['history'] if r['time']!=src['drop_opened']]
            source=CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close')
            result[name]=CalendarDataset(source,parent.calendar,coverage_from=parent.first.isoformat(),coverage_until=parent.until.isoformat())
            continue
        cal=TradingCalendar(calendars[src['calendar']]);path=ROOT/src['path']
        approval=ApprovedDataset(path,src['sha256'],src['origin'],period='M1',timezone_label='UTC')
        with approved_dataset(approval):source=CausalDataset.from_approved(path,period='M1',timezone_label='UTC',availability='synthetic_nominal_close')
        result[name]=CalendarDataset(source,cal,coverage_from=src['coverage_from'],coverage_until=src['coverage_until'])
    return data,result


class CalendarAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.fixture,cls.data=fixtures()

    def test_all_acceptance_cases_a_through_v(self):
        self.assertEqual({case['id'] for case in self.fixture['cases']},set('ABCDEFGHIJKLMNOPQRSTUV'))
        for case in self.fixture['cases']:
            for test in case['checks']:
                with self.subTest(case=case['id'],check=test['name']):
                    ds=self.data[test.get('dataset','main')]
                    if test['kind']=='status':
                        self.assertEqual(ds.status(test['decision']),test['expected']);continue
                    if test['kind']=='duration':
                        slot=ds.calendar.select('SESSION','closed',1,test['decision'])
                        seconds=sum((b-a).total_seconds() for a,b in slot.intervals)
                        self.assertEqual(seconds,test['expected_seconds']);continue
                    d=test['document'];kwargs=dict(opt_in=True)
                    if 'max_work' in test:kwargs['max_work']=test['max_work']
                    if 'error' in test:
                        with self.assertRaises(getattr(v4,test['error'])):v4.evaluate(d,ds,test['decision'],**kwargs)
                        continue
                    if test.get('unknown_calendar'):
                        ds=CalendarDataset(ds.source,None,coverage_from=ds.first.isoformat(),coverage_until=ds.until.isoformat())
                    result=v4.evaluate(d,ds,test['decision'],**kwargs)
                    self.assertEqual(result.status,test['status'])
                    if result.status=='unavailable':
                        self.assertIsNone(result.value);self.assertIn(test['reason'],[m.reason for m in result.snapshot.unavailable])
                    else:
                        expected=test['expected'] if test['type']=='boolean' else Decimal(test['expected'])
                        self.assertEqual((result.type.kind,result.value),(test['type'],expected))
                    if test.get('prefix'):
                        at=datetime.fromisoformat(test['decision'].replace('Z','+00:00'))
                        raw=snapshot_of(ds.source);raw['history']=[r for r in raw['history'] if datetime.fromisoformat(r['time'])+timedelta(minutes=1)<=at]
                        prefix=CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close')
                        pd=CalendarDataset(prefix,ds.calendar,coverage_from=ds.first.isoformat(),coverage_until=at.isoformat())
                        self.assertEqual(result,v4.evaluate(d,pd,test['decision'],opt_in=True))

    def test_week_month_day_and_session_aggregates_not_fixed_minutes(self):
        ds=self.data['main']
        for frame,expected in [('D1','1288'),('W1','1248')]:
            value=v4.evaluate(doc(period('low',frame,1,'closed'),ds.calendar),ds,DECISION,opt_in=True)
            self.assertEqual(value.value,Decimal(expected))
        self.assertEqual(v4.evaluate(doc(period('count'),ds.calendar),ds,DECISION,opt_in=True).value,11)
        self.assertEqual(v4.evaluate(doc(period('close',select='last_closed_candle'),ds.calendar),ds,DECISION,opt_in=True).value,1374)

    def test_indicator_and_arithmetic_series_not_only_ohlc(self):
        ds=self.data['main']
        expressions=[query('lowest',ind('RSI'),5),query('highest',op('abs',op('sub',ref(),ind())),5)]
        for expression in expressions:
            result=v4.evaluate(doc(expression,ds.calendar),ds,DECISION,opt_in=True)
            self.assertEqual(result.status,'available')
        self.assertEqual(v4.validate(doc(expressions[1],ds.calendar))[1].kind,'distance')
        self.assertEqual(v4.evaluate(doc(query('highest',ref('range'),5),ds.calendar),ds,DECISION,opt_in=True).value,8)

    def test_indicator_prefix_is_cached_once_per_configuration(self):
        import strategy_factory.research.calendar_series as series
        ds=self.data['main'];real=series.values
        with patch.object(series,'values',wraps=real) as calculate:
            result=v4.evaluate(doc(query('highest',ind(),20),ds.calendar),ds,DECISION,opt_in=True)
            self.assertEqual(result.status,'available');self.assertEqual(calculate.call_count,1)

    def test_distinct_causal_times_and_future_price_changes(self):
        ds=self.data['main'];raw=snapshot_of(ds.source)
        for row in raw['history']:
            if row['time']>='2026-02-02T10:25:00+00:00':
                for key in ('open','high','low','close'):row[key]+=9999
        changed=CalendarDataset(CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close'),ds.calendar,
                                coverage_from=ds.first.isoformat(),coverage_until=ds.until.isoformat())
        for expr in [query('highest',ind(),5),query('lowest',op('sub',ref(),ind()),5),period('high')]:
            d=doc(expr,ds.calendar)
            self.assertEqual(v4.evaluate(d,ds,DECISION,opt_in=True),v4.evaluate(d,changed,DECISION,opt_in=True))


class CalendarBoundaryTests(unittest.TestCase):
    def setUp(self):self.fixture,self.data=fixtures()

    def test_dst_folds_nonexistent_boundaries_and_rule_pins(self):
        base=calendar_doc('fold','2026-11-01','2026-11-02',[dict(id='main',segments=[segment('01:30','03:00')])],zone='America/New_York',days=[6])
        with self.assertRaises(InvalidCalendar):TradingCalendar(base)
        results=[]
        for fold in (0,1):
            d=deepcopy(base);d['week']['6'][0]['segments'][0]['open_fold']=fold
            results.append(TradingCalendar(d).sessions[0].start.isoformat())
        self.assertEqual(results,['2026-11-01T05:30:00+00:00','2026-11-01T06:30:00+00:00'])
        bad=calendar_doc('bad_dst','2026-03-08','2026-03-09',[dict(id='main',segments=[segment('02:30','04:00')])],zone='America/New_York',days=[6])
        with self.assertRaises(InvalidCalendar):TradingCalendar(bad)
        bad=deepcopy(base);bad['timezone']['tzif_sha256']='0'*64
        with self.assertRaises(InvalidCalendar):TradingCalendar(bad)

    def test_multiple_sessions_breaks_and_overnight_trade_date(self):
        cal=self.data['overnight'].calendar
        slot=cal.select('D1','closed',1,'2026-01-06T02:00:00Z')
        self.assertEqual(slot.label,'2026-01-05')
        d=calendar_doc('two','2026-01-05','2026-01-06',[
            dict(id='morning',segments=[segment('09:00','10:00')]),dict(id='afternoon',segments=[segment('13:00','14:00')])])
        cal=TradingCalendar(d)
        self.assertEqual(len(cal.sessions),2);self.assertEqual(cal.status('2026-01-05T12:00:00Z'),'market_closed')
        self.assertNotEqual(cal.sessions[0].identity,cal.sessions[1].identity)

    def test_missing_candle_is_never_replaced_by_last_available(self):
        ds=self.data['main_missing']
        r=v4.evaluate(doc(ref(),ds.calendar),ds,DECISION,opt_in=True)
        self.assertEqual(r.status,'unavailable')
        self.assertIn('expected_candle_missing',[m.reason for m in r.snapshot.unavailable])
        self.assertEqual(ds.status(DECISION),'expected_candle_missing')

    def test_partial_period_coverage_and_source_corruption(self):
        ds=self.data['main']
        r=v4.evaluate(doc(period('high','W1',1,'closed'),ds.calendar),ds,'2026-01-05T09:05:00Z',opt_in=True)
        self.assertEqual(r.status,'unavailable');self.assertIn('calendar_unknown',[m.reason for m in r.snapshot.unavailable])
        raw=snapshot_of(ds.source);raw['history'][0]['time']='2026-01-01T09:00:00Z'
        source=CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close')
        with self.assertRaises(DataInconsistent):CalendarDataset(source,ds.calendar,coverage_from=ds.first.isoformat(),coverage_until=ds.until.isoformat())

    def test_period_open_requires_first_observation_and_final_close_is_withheld(self):
        ds=self.data['main']
        for at,field in [('2026-02-02T09:00:00Z','open'),('2026-02-02T10:25:00Z','close')]:
            result=v4.evaluate(doc(period(field),ds.calendar),ds,at,opt_in=True)
            self.assertEqual(result.status,'unavailable')
        result=v4.evaluate(doc(period('high',candle='M1'),ds.calendar),ds,'2026-02-02T09:02:00Z',opt_in=True)
        self.assertEqual(result.value,1323)
        self.assertEqual(v4.evaluate(doc(period('high'),ds.calendar),ds,'2026-02-02T09:02:00Z',opt_in=True).status,'unavailable')


class HistoryContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.fixture,cls.data=fixtures()

    def test_parameters_types_and_identity(self):
        ds=self.data['main'];d=doc(query('lowest',ref('low'),5,{'parameter':'offset'}),ds.calendar,{'offset':integer(0,[0,1,2])})
        a=v4.identities(d);d['parameters']['offset']['value']=2;b=v4.identities(d)
        self.assertEqual(a['structure'],b['structure']);self.assertNotEqual(a['assignment'],b['assignment'])
        self.assertEqual(v4.evaluate(d,ds,DECISION,opt_in=True).value,1338)
        d['parameters']['offset']['domain']=[-1,0,2]
        with self.assertRaises(v4.InvalidDocument):v4.validate(d)
        self.assertEqual(v4.validate(doc(period('count'),ds.calendar))[1].kind,'integer')
        invalid=doc(op('gt',period('range'),ref()),ds.calendar)
        with self.assertRaises(v4.InvalidDocument):v4.validate(invalid)
        d=doc(ref(),ds.calendar);d['calendar']['identity']='a'*64
        with self.assertRaises(v4.InvalidDocument):v4.evaluate(d,ds,DECISION,opt_in=True)

    def test_windows_nested_limits_and_rejection_before_data(self):
        ds=self.data['main'];bad=[query('highest',ref(),257),query('lowest',ref(),5,-1),query('highest',c(True,'boolean'),5),
            query('highest',query('highest',query('highest',ref(),2),2),2),query('highest',query('highest',ref(),256),256),
            dict(ref(),timeframe='Renko'),dict(ind(),mode='forming',shift=0),dict(ref(),extra='ignored')]
        for expr in bad:
            with self.subTest(expr=expr),patch.object(SeriesContext,'read',side_effect=AssertionError('static validation before data')):
                with self.assertRaises(v4.InvalidDocument):v4.evaluate(doc(expr,ds.calendar),object(),DECISION,opt_in=True)
        nested=query('highest',query('lowest',ref('low'),2),2)
        self.assertEqual(v4.evaluate(doc(nested,ds.calendar),ds,DECISION,opt_in=True).status,'available')
        with self.assertRaises(v4.EvaluationLimitError):v4.evaluate(doc(query('highest',ind(),20),ds.calendar),ds,DECISION,opt_in=True,max_work=10)
        with self.assertRaises(ValueError):v4.evaluate(doc(ref(),ds.calendar),ds,DECISION,opt_in=True,max_work=2000001)

    def test_historical_indicators_equal_independent_separate_prefix_evaluations(self):
        ds=self.data['compact']
        result=v4.evaluate(doc(query('highest',ind('EMA'),2),ds.calendar),ds,'2026-01-06T09:05:00Z',opt_in=True)
        # EMA2: seed mean(104,109)=106.5; next 106.5+2/3*(114-106.5)=111.5.
        self.assertEqual(result.value,Decimal('111.5'))
        for at,expected in [('2026-01-05T09:10:00Z','106.5'),('2026-01-06T09:05:00Z','111.5')]:
            self.assertEqual(v4.evaluate(doc(ind('EMA'),ds.calendar),ds,at,opt_in=True).value,Decimal(expected))

    def test_old_versions_and_files_remain_pinned(self):
        for name,digest in self.fixture['historical_pins_lf'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest)
        for validator in (v1.validate,v2.validate,v3.validate):
            with self.assertRaises(ValueError):validator(doc(ref(),self.data['main'].calendar))
        for version in ('sf-expression-1','sf-expression-2','sf-expression-3'):
            d=doc(ref(),self.data['main'].calendar);d['version']=version
            with self.assertRaises(v4.InvalidDocument):v4.validate(d)

    def test_provider_program_errors_not_converted_from_text(self):
        ds=self.data['main']
        with patch.object(SeriesContext,'read',side_effect=ValueError('causal data unavailable or incomplete bucket')):
            with self.assertRaises(ValueError):v4.evaluate(doc(ref(),ds.calendar),ds,DECISION,opt_in=True)
        with self.assertRaises(v4.EvaluationError):v4.evaluate(doc(op('div',c(1),c(0)),ds.calendar),ds,DECISION,opt_in=True)
        with self.assertRaises(ValueError):v4.evaluate(doc(ref(),ds.calendar),ds,DECISION)


class AdditionalCalendarSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.fixture,cls.data=fixtures()

    def test_forex_style_trade_label_can_start_on_prior_civil_day(self):
        seg=segment('22:00','22:00');seg.update(open_day=-1,close_day=0)
        cal=TradingCalendar(calendar_doc('broker_label','2026-01-05','2026-01-07',[dict(id='main',segments=[seg])]))
        slot=cal.select('D1','closed',1,'2026-01-05T22:00:00Z')
        self.assertEqual(slot.label,'2026-01-05');self.assertEqual(slot.start.isoformat(),'2026-01-04T22:00:00+00:00')
        d=deepcopy(cal.document);d['holidays']=['2026-01-05'];holiday=TradingCalendar(d)
        self.assertEqual(holiday.status('2026-01-04T23:00:00Z'),'holiday')
        self.assertEqual(holiday.status('2026-01-05T23:00:00Z'),'market_open')

    def test_calendar_schema_overlap_limits_and_determinism(self):
        base=deepcopy(self.data['compact'].calendar.document)
        variants=[]
        d=deepcopy(base);d['version']='unknown';variants.append(d)
        d=deepcopy(base);d['extra']='ignored';variants.append(d)
        d=deepcopy(base);d['holidays']=['2026-01-05'];d['exceptions']['2026-01-05']=[];variants.append(d)
        d=deepcopy(base);d['week']['0'][0]['segments'][0]['close']='08:00';variants.append(d)
        d=deepcopy(base);d['week']['0'].append(deepcopy(d['week']['0'][0]));variants.append(d)
        d=deepcopy(base);d['week']['0'][0]['segments'][0]['open_fold']=True;variants.append(d)
        d=deepcopy(base);d['valid_to']='2050-01-01';variants.append(d)
        for d in variants:
            with self.subTest(d=d),self.assertRaises(InvalidCalendar):TradingCalendar(d)
        a=TradingCalendar(base).identity
        self.assertEqual(a,TradingCalendar(dict(reversed(list(base.items())))).identity)
        d=deepcopy(base);d['provider']='another_fixture_broker'
        self.assertNotEqual(a,TradingCalendar(d).identity)

    def test_signal_window_excludes_signal_and_old_indicator_samples_do_not_change(self):
        ds=self.data['main'];raw=snapshot_of(ds.source)
        for r in raw['history']:
            if r['time']=='2026-02-02T10:24:00+00:00':r.update(open=1200,high=1202,low=1198,close=1200)
        changed=CalendarDataset(CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close'),ds.calendar,
                                coverage_from=ds.first.isoformat(),coverage_until=ds.until.isoformat())
        expression=op('lt',ref(),op('mul',query('lowest',ref('low'),5,1),c('.98')))
        self.assertTrue(v4.evaluate(doc(expression,ds.calendar),changed,DECISION,opt_in=True).value)
        # A later signal candle cannot contaminate older cached indicator outputs.
        d=doc(query('highest',ind(),5,1),ds.calendar)
        self.assertEqual(v4.evaluate(d,ds,DECISION,opt_in=True),v4.evaluate(d,changed,DECISION,opt_in=True))

    def test_strict_logic_conditional_and_actual_work_budget(self):
        ds=self.data['compact'];unknown=op('gt',ind('EMA',500),c(1,'price','PETR4'))
        for expr in [op('or',c(True,'boolean'),unknown),op('and',c(False,'boolean'),unknown),
                     dict(kind='if_then_else',condition=c(True,'boolean'),then=ref(),**{'else':ind('EMA',500)})]:
            self.assertEqual(v4.evaluate(doc(expr,ds.calendar),ds,'2026-01-06T09:05:00Z',opt_in=True).status,'unavailable')
        d=doc(query('highest',ind(),5),self.data['main'].calendar)
        value=v4.evaluate(d,self.data['main'],DECISION,opt_in=True)
        with self.assertRaises(v4.EvaluationLimitError):v4.evaluate(d,self.data['main'],DECISION,opt_in=True,max_work=value.snapshot.work-1)
        with self.assertRaises(TypeError):bool(value)

    def test_timezone_and_candle_resolution_invocations_are_explicit(self):
        ds=self.data['main']
        with self.assertRaises(ValueError):v4.evaluate(doc(ref(),ds.calendar),ds,'2026-02-02T10:25:00',opt_in=True)
        with self.assertRaises(TypeError):v4.evaluate(doc(ref(),ds.calendar),object(),DECISION,opt_in=True)
        d=doc(period('high'),ds.calendar);d['expression']['timeframe']='W2'
        with self.assertRaises(v4.InvalidDocument):v4.validate(d)


    def test_calendar_plan_cache_is_bounded_across_decisions(self):
        cal=self.data['compact'].calendar
        start=datetime(2026,1,5,9,tzinfo=timezone.utc)
        for i in range(80):cal.slots('M1',horizon=start+timedelta(seconds=i))
        self.assertLessEqual(len(cal._slots),8)
        ds=self.data['compact']
        self.assertEqual(v4.evaluate(doc(ind('EMA'),cal),ds,'2026-01-06T09:05:00Z',opt_in=True).value,Decimal('111.5'))
