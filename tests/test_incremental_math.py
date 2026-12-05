"""G.3 exact finite-Decimal states, verified checkpoints and integrated rollback."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from decimal import Decimal,Context,localcontext
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,unittest
import factory_integration_fixtures as f
import selection_fixtures as e
from strategy_factory.incremental_math import State,restore
from strategy_factory import incremental as run,indicator_library_v8 as library,retention_executor_v1 as integral
from strategy_factory.evidence_segments_v1 import EvidenceError,canonical
from strategy_factory.research import recurrent_indicators as frozen


BINDING=dict(instrument='PETR4',timeframe='M5',dataset_id='indexed-fixture',revision='1',calendar='synthetic-index-1',
    provenance=dict(source='explicit synthetic indexed observations'),origin='2026-01-05T09:00:00+00:00',dependencies=[])


def observations(values):
    start=datetime(2026,1,5,9,tzinfo=timezone.utc)
    return [dict(value=v,at=(start+timedelta(minutes=5*i)).isoformat(),ordinal=i) for i,v in enumerate(values)]


def params(name,p=3):return dict(origin=BINDING['origin']) if name=='CUMSUM' else dict(period=p)


SERIES={
    'up':[Decimal(i) for i in range(1,41)],'down':[Decimal(i) for i in range(40,0,-1)],
    'constant':[Decimal('1.000')]*40,'alternating':[Decimal((-1)**i)*(i+1)/7 for i in range(40)],
    'extreme':[Decimal('1e25'),Decimal('1e-20'),Decimal('-1e25'),Decimal(7)]*10,
    'fractional':[Decimal(i%17)/Decimal(19) for i in range(40)]}


class ExactStates(unittest.TestCase):pass


def numeric(name,series):
    def test(self):
        for period in (1,2,3,7):
            with self.subTest(period=period):
                data=SERIES[series];p=params(name,period);state=State(name,p,BINDING)
                actual=[state.update(**row) for row in observations(data)]
                with localcontext(Context(prec=34)):expected=frozen.calculate(name,data,p,['main'])[0]['main']
                self.assertEqual(list(map(type,actual)),list(map(type,expected)))
                self.assertEqual(list(map(str,actual)),list(map(str,expected)))
                self.assertLessEqual(state.retained_peak,period+25)
    return test


for name in ('SMA','EMA','SMMA','SUM','CUMSUM'):
    for series in SERIES:setattr(ExactStates,'test_'+name+'_'+series,numeric(name,series))


class Checkpoints(unittest.TestCase):
    def test_positions_and_extension_all_selected_means(self):
        rows=observations(SERIES['fractional'])
        for name in ('SMA','EMA','SMMA','SUM','CUMSUM'):
            for cut in (0,1,2,3,4,17,39):
                with self.subTest(name=name,cut=cut):
                    full=State(name,params(name),BINDING);expected=[full.update(**r) for r in rows]
                    original=State(name,params(name),BINDING)
                    for row in rows[:cut]:original.update(**row)
                    resumed=restore(original.checkpoint(),binding=BINDING,prefix=iter(rows[:cut]))
                    self.assertEqual(list(map(str,[resumed.update(**r) for r in rows[cut:]])),list(map(str,expected[cut:])))
                    self.assertEqual(resumed.checkpoint(),full.checkpoint())
    def test_re_signed_bad_state_rejected(self):
        state=State('EMA',dict(period=3),BINDING);rows=observations(SERIES['up'][:8])
        for row in rows:state.update(**row)
        cp=state.checkpoint();cp['state']['average']='999'
        cp['identity']=hashlib.sha256(canonical({k:v for k,v in cp.items() if k!='identity'})).hexdigest()
        with self.assertRaises(EvidenceError):restore(cp,binding=BINDING,prefix=rows)
    def test_integrity_incomplete_and_binding(self):
        state=State('SMMA',dict(period=3),BINDING);rows=observations(SERIES['up'][:4])
        for row in rows:state.update(**row)
        cp=state.checkpoint()
        for key in ('revision','calendar','origin','provenance','dependencies','dataset_id'):
            changed=deepcopy(BINDING);changed[key]='incompatible'
            with self.subTest(key=key),self.assertRaises((EvidenceError,ValueError)):
                restore(cp,binding=changed,prefix=rows)
        bad=deepcopy(cp);bad['state']['total']='1'
        with self.assertRaises(EvidenceError):restore(bad,binding=BINDING,prefix=rows)
        bad=deepcopy(cp);bad.pop('state')
        with self.assertRaises(EvidenceError):restore(bad,binding=BINDING,prefix=rows)
        with self.assertRaises(EvidenceError):restore(cp,binding=BINDING,prefix=rows[:-1])
        changed=deepcopy(rows);changed[0]['value']=Decimal(100)
        with self.assertRaises(EvidenceError):restore(cp,binding=BINDING,prefix=changed)
    def test_gap_sticky_and_resumption_no_reseed(self):
        state=State('EMA',dict(period=3),BINDING)
        rows=observations([1,2,3,None,5,6])
        results=[state.update(**r) for r in rows]
        self.assertEqual(results,[None,None,Decimal(2),None,None,None])
        resumed=restore(state.checkpoint(),binding=BINDING,prefix=rows)
        self.assertIsNone(resumed.update(10,at='2026-01-05T10:00:00Z'))
        self.assertEqual(resumed.blocked,'expected_candle_missing')
    def test_duplicate_out_of_order_and_availability(self):
        for row in [dict(value=2,at='2026-01-05T09:00:00Z'),dict(value=2,at='2026-01-05T09:05:00Z',ordinal=3),
                    dict(value=2,at='2026-01-05T09:05:00Z',available_at='2026-01-05T09:06:00Z')]:
            state=State('EMA',dict(period=3),BINDING);state.update(1,at=BINDING['origin'])
            with self.assertRaises(EvidenceError):state.update(**row)
            with self.assertRaises(EvidenceError):state.checkpoint()
    def test_calendar_sessions_and_missing_expected_candle(self):
        ds,_,_,_=e.fixture(48);slots=ds.calendar.slots('M5')[:48]
        binding=dict(BINDING,calendar=dict(version='sf-calendar-1',identity=ds.calendar.identity),origin=slots[0].start.isoformat())
        rows=[dict(value=Decimal(j),at=s.end.isoformat(),ordinal=j) for j,s in enumerate(slots)]
        state=State('SMA',dict(period=3),binding)
        for row in rows:state.update(**row)
        self.assertEqual(restore(state.checkpoint(),binding=binding,prefix=rows,calendar=ds.calendar).checkpoint(),state.checkpoint())
        with self.assertRaises(EvidenceError):restore(state.checkpoint(),binding=binding,prefix=rows)
        bad=State('SMA',dict(period=3),binding);omitted=[dict(r,ordinal=j) for j,r in enumerate(rows[:3]+rows[4:])]
        for row in omitted:bad.update(**row)
        with self.assertRaises(EvidenceError):restore(bad.checkpoint(),binding=binding,prefix=omitted,calendar=ds.calendar)
    def test_precision_formula_and_seed_identity(self):
        state=State('EMA',dict(period=3),BINDING);rows=observations([1,2,3,4])
        for r in rows:state.update(**r)
        for key,value in [('precision',128),('formula','other'),('seed','different')]:
            cp=state.checkpoint();cp['spec'][key]=value;cp['identity']=hashlib.sha256(canonical({k:v for k,v in cp.items() if k!='identity'})).hexdigest()
            with self.assertRaises(EvidenceError):restore(cp,binding=BINDING,prefix=rows)


class Operators(unittest.TestCase):
    def test_high_low_first_equal_ties_and_checkpoint(self):
        values=list(map(Decimal,['1.0','1','-0','0','-2','3','3.00','-1','2']))
        for name,operation in [('highest',max),('lowest',min)]:
            state=State(name,dict(period=3),BINDING);rows=observations(values)
            actual=[state.update(**r) for r in rows]
            expected=[None if i<2 else operation(values[i-2:i+1]) for i in range(len(values))]
            self.assertEqual(list(map(str,actual)),list(map(str,expected)))
            self.assertEqual(restore(state.checkpoint(),binding=BINDING,prefix=rows).checkpoint(),state.checkpoint())
    def test_boolean_sequences(self):
        values=[False,True,True,False,True,False,False,True]
        for name in ('count_true','consecutive_true','all_true','any_true'):
            state=State(name,dict(period=3),BINDING);actual=[state.update(**r) for r in observations(values)]
            expected=[None if i<2 else Decimal(sum(values[i-2:i+1])) if name=='count_true' else any(values[i-2:i+1]) if name=='any_true' else all(values[i-2:i+1]) for i in range(len(values))]
            self.assertEqual(actual,expected)
            self.assertEqual(restore(state.checkpoint(),binding=BINDING,prefix=observations(values)).checkpoint(),state.checkpoint())
    def test_signed_volume(self):
        values=[(10,2),(11,3),(10,5),(10,9),(12,0),(9,4)]
        state=State('SF_SIGNED_VOLUME',dict(volume_policy='real_quantity'),BINDING)
        actual=[state.update(**r) for r in observations(values)]
        with localcontext(Context(prec=34)):expected=frozen.calculate('SF_SIGNED_VOLUME',values,dict(volume_policy='real_quantity'),['main'])[0]['main']
        self.assertEqual(actual,expected)
    def test_selective_donchian_does_not_validate_unused_width(self):
        value=[Decimal('1e30'),Decimal('-1e30')]
        state=State('SF_DONCHIAN',{},BINDING,outputs=['middle'])
        self.assertEqual(state.update(value,at=BINDING['origin']),dict(middle=Decimal(0)))
    def test_sma_counterexample_preserves_frozen_order(self):
        from offline_scale_prototypes import sma
        data=list(map(Decimal,['1e25','1e-20','-1e25','7']))
        state=State('SMA',dict(period=3),BINDING);actual=[state.update(**r) for r in observations(data)]
        with localcontext(Context(prec=34)):expected=frozen.calculate('SMA',data,dict(period=3),['main'])[0]['main']
        self.assertEqual(actual,expected);self.assertNotEqual(actual,list(sma(data,3)))


class Integrated(unittest.TestCase):pass


def integrated(number):
    def test(self):
        item=f.case(number);env=library.request(item['document'],profile='composition_offline')
        old=library.evaluate(env,item['dataset'],item['decision'],opt_in=True)
        with TemporaryDirectory() as tmp:
            actual=run.evaluate(env,item['dataset'],item['decision'],directory=Path(tmp)/'one',revision='fixture-1',opt_in=True)
            result=run.verify(actual)
            self.assertEqual((old.status,old.type,type(old.value),str(old.value)),(result.status,result.type,type(result.value),str(result.value)))
            for name in integral.PROOF_FIELDS:self.assertEqual(getattr(old.snapshot,name),getattr(result.snapshot,name),name)
            self.assertTrue(run.replay(actual,item['dataset'],revision='fixture-1',directory=Path(tmp)/'replay'))
    return test


for number in range(1,29):setattr(Integrated,'test_%02d'%number,integrated(number))


class Runtime(unittest.TestCase):
    def test_gap_and_warmup(self):
        for count,drop in [(48,(5,0)),(2,None)]:
            ds,at,_,_=e.fixture(count,drop=drop);env=library.request(e.document(ds.calendar,e.c.series('value'),e.indicator('EMA',3)),profile='composition_offline')
            reference=integral.evaluate(env,ds,at,opt_in=True)
            with TemporaryDirectory() as tmp:
                result=run.verify(run.evaluate(env,ds,at,directory=Path(tmp)/'one',revision='1',opt_in=True))
                self.assertEqual(reference.snapshot.unavailable,result.snapshot.unavailable)
                self.assertEqual(reference.status,result.status)
    def test_atr_explicit_integral_fallback(self):
        ds,at,_,_=e.fixture(30);nodes={'source':e.c.ohlc(),'value':e.r.indicator('ATR',dict(period=3),[e.r.inp('source','ohlc')])}
        doc=e.document(ds.calendar,e.c.series('value'),nodes)
        env=library.request(doc,profile='composition_offline')
        with TemporaryDirectory() as tmp:
            result=run.evaluate(env,ds,at,directory=Path(tmp)/'one',revision='1',opt_in=True)
            self.assertTrue(any(n=='ATR' for _,n in result.metrics['legacy_metrics']['integral_fallback_nodes']))
            self.assertEqual(result.value,library.evaluate(env,ds,at,opt_in=True).value)
    def test_opt_in(self):
        with self.assertRaises(EvidenceError):run.evaluate({},None,None,directory='unused',revision='1')


if __name__=='__main__':unittest.main()
