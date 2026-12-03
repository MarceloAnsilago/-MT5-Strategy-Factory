"""Deterministic offline acceptance and adversarial tests, no native execution."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import unittest

from strategy_factory import expressions as v1
from strategy_factory import expressions_v2 as v2
from strategy_factory.research.causal_dataset import CausalDataset
from strategy_factory.research.indicator_registry import registry, values, history_requirements

BASE=datetime(2026,1,5,tzinfo=timezone.utc)
DECISION='2026-01-05T04:00:00Z'


def source(count=300, *, start=BASE, flat=False):
    rows=[]
    for i in range(count):
        c=100 if flat else 100+i
        rows.append(dict(time=(start+timedelta(minutes=i)).isoformat(),
                         open=c,high=c+2,low=c-2,close=c,
                         tick_volume=1,volume=1,spread=0))
    return dict(ok=True,symbol='PETR4',period='M1',history=rows)


def dataset(count=300, **kwargs):
    return CausalDataset(source(count,**kwargs),timezone_label='UTC',availability='synthetic_nominal_close')


def ref(series='close',tf='M5',shift=1,mode='closed',symbol='PETR4'):
    return dict(kind='price_ref',instrument=symbol,timeframe=tf,series=series,mode=mode,shift=shift)


def ind(name='EMA',period=2,tf='M5',shift=1,buffer='main'):
    return dict(kind='indicator_ref',instrument='PETR4',timeframe=tf,series='close' if name in ('SMA','EMA','RSI') else 'ohlc',
                mode='closed',shift=shift,indicator=name,buffer=buffer,parameters=dict(period=period))


def constant(value,unit='scalar',symbol=None):
    return dict(kind='constant',value=value,unit=unit,instrument=symbol)


def op(kind,*args):return dict(kind=kind,args=list(args))


def param(value,domain,kind='integer',unit='scalar',symbol=None):
    return dict(type=kind,mode='variable' if domain else 'fixed',unit=unit,instrument=symbol,value=value,domain=domain)


def document(expr,parameters=None):
    return dict(version=v2.VERSION,registry='sf-indicators-1',evaluation='decision_snapshot',
                primary=dict(instrument='PETR4',timeframe='M5'),parameters=parameters or {},constraints=[],expression=expr)


class ContextAcceptanceTests(unittest.TestCase):
    def test_eight_acceptance_examples(self):
        ds=dataset()
        examples=[
            # M5 closes 104,109,...339; EMA2 seed 106.5, then increments 5 ->336.5.
            (document(ind(period={'parameter':'period'}),{'period':param(2,[2,3,20])}),Decimal('336.5'),'price'),
            # Last M5 low=333. EMA2-low=3.5.
            (document(op('sub',ind(),ref('low'))),Decimal('3.5'),'price'),
            # M5 range = (last+2)-(first-2)=8; close gaps=5, TR remains 8.
            (document(op('mul',ind('ATR'),dict(kind='parameter',name='multiple')),{'multiple':param('3',['1','2','3'],'number')}),Decimal('24'),'price'),
            # H1 closes159,219,279,339; EMA2 =309, M5 close339 ->30.
            (document(op('sub',ref(),ind(tf='H1'))),Decimal('30'),'price'),
            (document(ind('RSI',tf='M15')),Decimal('100'),'scalar'),
            # Previous H1 high341 - low278 =63.
            (document(ref('range','H1')),Decimal('63'),'price'),
            # At04:02, M1 rows04:00/04:01 have closed. Forming M5 high343-low338=5.
            (document(ref('range',shift=0,mode='forming')),Decimal('5'),'price'),
        ]
        for index,(doc,expected,unit) in enumerate(examples):
            with self.subTest(index=index):
                decision='2026-01-05T04:02:00Z' if index==6 else DECISION
                q=v2.evaluate(doc,ds,decision,opt_in=True)
                self.assertEqual(q.value,expected);self.assertEqual(q.unit,unit);self.assertEqual(q.instrument,'PETR4')
        with self.assertRaises(ValueError):v2.evaluate(document(ref(mode='forming',shift=0)),ds,'2026-01-05T04:02:30Z',opt_in=True)

    def test_all_price_fields_independent(self):
        raw=source(5)
        raw['history'][0].update(open=100,high=110,low=90,close=101)
        raw['history'][4].update(open=104,high=108,low=103,close=106)
        ds=CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close')
        expected=dict(open=100,high=110,low=90,close=106,range=20,body=6,
                      upper_wick=4,lower_wick=10,median=100,typical=102,weighted=103)
        for field,value in expected.items():
            with self.subTest(field=field):
                self.assertEqual(v2.evaluate(document(ref(field)),ds,'2026-01-05T00:05:00Z',opt_in=True).value,value)

    def test_prefix_causality_for_all_indicators_and_forming(self):
        prefix,extended=dataset(240),dataset(300)
        for name in registry():
            for buffer in registry()[name]['buffers']:
                doc=document(ind(name,tf='M15',buffer=buffer))
                with self.subTest(name=name,buffer=buffer):
                    self.assertEqual(v2.evaluate(doc,prefix,DECISION,opt_in=True),v2.evaluate(doc,extended,DECISION,opt_in=True))
                    self.assertEqual(v2.build_snapshot(doc,prefix,DECISION,opt_in=True),v2.build_snapshot(doc,extended,DECISION,opt_in=True))
        doc=document(ref('high',shift=0,mode='forming'))
        self.assertEqual(v2.evaluate(doc,dataset(242),'2026-01-05T04:02:00Z',opt_in=True),
                         v2.evaluate(doc,extended,'2026-01-05T04:02:00Z',opt_in=True))
        altered=source(300)
        for row in altered['history'][242:]:row.update(open=999,high=1000,low=998,close=999)
        self.assertEqual(v2.evaluate(doc,dataset(242),'2026-01-05T04:02:00Z',opt_in=True),
                         v2.evaluate(doc,CausalDataset(altered,timezone_label='UTC',availability='synthetic_nominal_close'),'2026-01-05T04:02:00Z',opt_in=True))

    def test_boundary_inclusive_close_and_previous_shift(self):
        ds=dataset();doc=document(ref(tf='H1'))
        with self.assertRaises(ValueError):v2.evaluate(doc,ds,'2026-01-05T00:59:59Z',opt_in=True)
        self.assertEqual(v2.evaluate(doc,ds,'2026-01-05T01:00:00Z',opt_in=True).value,159)
        self.assertEqual(v2.evaluate(doc,ds,'2026-01-05T01:59:59Z',opt_in=True).value,159)
        self.assertEqual(v2.evaluate(doc,ds,'2026-01-05T02:00:00Z',opt_in=True).value,219)
        self.assertEqual(v2.evaluate(document(ref(tf='H1',shift=2)),ds,'2026-01-05T02:00:00Z',opt_in=True).value,159)
        self.assertEqual(v2.evaluate(doc,ds,'2026-01-04T23:00:00-03:00',opt_in=True).value,219)

    def test_registry_reference_values(self):
        # Hand reference: constant increasing bars, high/low +/-2; TR4,
        # +DM1, -DM0 => DI+25, DI-0, DX/ADX100. ATR4, RSI100.
        rows=[dict(open=100+i,high=102+i,low=98+i,close=100+i) for i in range(10)]
        expected=dict(SMA=Decimal('108.5'),EMA=Decimal('108.5'),RSI=100,
                      DI_PLUS=25,DI_MINUS=0,ADX=100,ATR=4)
        for name,value in expected.items():
            with self.subTest(name=name):
                actual=values(name,rows,2)
                self.assertEqual(actual[-1],value)
                req=history_requirements(name,2)
                self.assertTrue(all(v is None for v in actual[:req['minimum_bars']-1]))
                self.assertIsNotNone(actual[req['minimum_bars']-1])
        # Independent RSI2: deltas+2,-1 => avg gain1/loss.5 =>66.666...
        rows=[dict(open=c,high=c+1,low=c-1,close=c) for c in [10,12,11,14]]
        self.assertAlmostEqual(float(values('RSI',rows,2)[2]),200/3,places=12)
        self.assertAlmostEqual(float(values('RSI',rows,2)[3]),800/9,places=12)
        self.assertEqual(values('ADX',[dict(open=10,high=10,low=10,close=10)]*5,2)[-1],0)
        self.assertEqual(values('RSI',[dict(open=10,high=10,low=10,close=10)]*5,2)[-1],50)
        r=registry();r['EMA']['buffers'].append('evil')
        self.assertEqual(registry()['EMA']['buffers'],['main'])


class TemporalAdversarialTests(unittest.TestCase):
    def test_gaps_and_session_boundaries(self):
        raw=source(300);del raw['history'][200]
        ds=CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close')
        # No partial H1 bucket and no stale substitution for missing M5.
        with self.assertRaises(ValueError):v2.evaluate(document(ref(tf='H1')),ds,DECISION,opt_in=True)
        with self.assertRaises(ValueError):v2.evaluate(document(ref()),ds,'2026-01-05T03:25:00Z',opt_in=True)
        # EMA H1 cannot bridge the broken session/bucket; H1 price is available next hour.
        self.assertEqual(v2.evaluate(document(ref(tf='H1')),ds,'2026-01-05T05:00:00Z',opt_in=True).value,399)
        with self.assertRaises(ValueError):v2.evaluate(document(ind(tf='H1')),ds,'2026-01-05T05:00:00Z',opt_in=True)
        raw=source(60);raw['history']+=source(60,start=BASE+timedelta(days=1))['history']
        ds=CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close')
        with self.assertRaises(ValueError):v2.evaluate(document(ind(tf='H1')),ds,'2026-01-06T01:00:00Z',opt_in=True)

    def test_timestamps_and_corruption(self):
        for mutation in ('duplicate','reverse','naive','misaligned','nan','bad_ohlc','invalid_offset'):
            raw=source(10)
            if mutation=='duplicate':raw['history'][1]['time']=raw['history'][0]['time']
            if mutation=='reverse':raw['history'].reverse()
            if mutation=='naive':raw['history'][0]['time']='2026-01-05T00:00:00'
            if mutation=='misaligned':raw['history'][0]['time']='2026-01-05T00:00:01Z'
            if mutation=='nan':raw['history'][0]['high']=float('nan')
            if mutation=='bad_ohlc':raw['history'][0]['low']=200
            if mutation=='invalid_offset':raw['history'][0]['time']='2026-01-05T00:00:00+00:99'
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):CausalDataset(raw,timezone_label='explicit_offsets',availability='synthetic_nominal_close')
        with self.assertRaises(ValueError):CausalDataset(source(10),timezone_label='unknown',availability='synthetic_nominal_close')
        with self.assertRaises(ValueError):v2.evaluate(document(ref()),dataset(), '2026-01-05T04:00:00',opt_in=True)

    def test_future_and_intrabar_unavailable(self):
        ds=dataset(240)
        for doc,decision in [(document(ref()),'2026-01-05T04:05:00Z'),
                             (document(ref(shift=0,mode='forming')),'2026-01-05T04:00:00Z'),
                             (document(ref(shift=0,mode='forming')),'2026-01-05T03:59:30Z')]:
            with self.subTest(decision=decision),self.assertRaises(ValueError):v2.evaluate(doc,ds,decision,opt_in=True)
        with self.assertRaises(ValueError):v2.evaluate(document(ind()),ds,DECISION)
        with self.assertRaises(ValueError):v2.evaluate(document(ref()),object(),DECISION,opt_in=True)
        # A source M5 OHLC cannot reveal the forming M5 interior or M1.
        raw=source(10);raw['period']='M5';raw['history']=raw['history'][::5]
        coarse=CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close')
        for expr in [ref(shift=0,mode='forming'),ref(tf='M1')]:
            with self.assertRaises(ValueError):v2.evaluate(document(expr),coarse,'2026-01-05T00:07:00Z',opt_in=True)

    def test_context_isolation(self):
        ds=dataset()
        for expr in [op('sub',ref(),ref(symbol='EURUSD')),
                     op('mul',ind('RSI'),ref(symbol='EURUSD')),
                     op('div',ref(),ref(symbol='EURUSD')),
                     op('sub',ref(),constant(1,'price','EURUSD'))]:
            with self.assertRaises(ValueError):v2.validate(document(expr))
        with self.assertRaises(ValueError):v2.evaluate(document(ref(symbol='EURUSD')),ds,DECISION,opt_in=True)
        for primary in [dict(instrument='EURUSD',timeframe='M5'),dict(instrument='PETR4',timeframe='W1')]:
            d=document(ref());d['primary']=primary
            with self.assertRaises(ValueError):v2.evaluate(d,ds,DECISION,opt_in=True)


class ContractAdversarialTests(unittest.TestCase):
    def test_typed_period_shift_domains(self):
        ds=dataset()
        for period in (2,3,10):
            for shift in (1,2,3):
                p=dict(p=param(period,[2,3,10]),s=param(shift,[1,2,3]))
                doc=document(ind(period={'parameter':'p'},shift={'parameter':'s'}),p)
                literal=document(ind(period=period,shift=shift))
                self.assertEqual(v2.evaluate(doc,ds,DECISION,opt_in=True),v2.evaluate(literal,ds,DECISION,opt_in=True))
        for p in [param(True,[True]),param(2.0,[2.0]),param(2,[2,501]),param(2,[0,2]),param(3,[2]),param('2',['2'],'number')]:
            with self.subTest(p=p),self.assertRaises(ValueError):v2.validate(document(ind(period={'parameter':'p'}),{'p':p}))
        with self.assertRaises(ValueError):v2.validate(document(ref(shift={'parameter':'s'}),{'s':param(1,[0,1])}))
        d=document(ind(period={'parameter':'p'}),{'p':param(2,[2,3]),'q':param(3,[])})
        d['constraints']=[dict(left='p',op='lt',right='q')];v2.validate(d)
        d['parameters']['p']['value']=3
        with self.assertRaises(ValueError):v2.validate(d)

    def test_identity_structure_assignment_and_v1_preservation(self):
        d=document(ind(period={'parameter':'p'}),{'p':param(2,[3,2,2])})
        a=v2.identities(d)
        self.assertEqual(a,v2.identities(dict(reversed(list(d.items())))))
        d['parameters']['p']['domain']=[2,3]
        self.assertEqual(a,v2.identities(d))
        d['parameters']['p']['value']=3;b=v2.identities(d)
        self.assertEqual(a['structure'],b['structure'])
        self.assertNotEqual(a['assignment'],b['assignment']);self.assertNotEqual(a['expression'],b['expression'])
        d['expression']['timeframe']='H1'
        self.assertNotEqual(b['structure'],v2.identities(d)['structure'])
        fixtures=json.loads(Path('config/generator/expressions_v1_examples.json').read_text())
        for e in fixtures['examples']:
            with self.assertRaises(ValueError):v2.validate(e['document'])
            self.assertEqual(v1.evaluate(e['document'],fixtures['context'],opt_in=True).value,Decimal(e['expected']))
        with self.assertRaises(ValueError):v1.validate(document(ref()))
        # Pins from the approved 5d35b6b; normalize checkout-only CRLF.
        pins={'strategy_factory/expressions.py': '0bf39da09383f04c1f50a71a43d4f7deb64598cdcb470ea8304903ab3fdb2a6a', 'config/generator/expressions_v1_examples.json': '8acd2637d65a75c7c3aa5d79d5f0db9ac028730bef81e9c5dc5d93c4a3fb7613'}
        for name,digest in pins.items():
            self.assertEqual(hashlib.sha256(Path(name).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),digest)

    def test_unknown_fields_registry_buffers_and_complexity(self):
        exprs=[dict(ref(),evil='ignored'),dict(ref(),shift=-1),dict(ref(),shift=0),
               dict(ind(),buffer='unknown'),dict(ind(),series='open'),dict(ind(),indicator='MACD'),
               dict(ind(),mode='forming',shift=0),op('add',ref(),constant(1)),
               op('mul',ref(),ref()),dict(kind='code',source='evil()')]
        for expr in exprs:
            with self.subTest(expr=expr),self.assertRaises(ValueError):v2.validate(document(expr))
        for key,value in [('version',v1.VERSION),('registry','sf-indicators-999'),('evaluation','tick_live')]:
            d=document(ref());d[key]=value
            with self.assertRaises(ValueError):v2.validate(d)
        d=document(ref());d['extra']=1
        with self.assertRaises(ValueError):v2.validate(d)
        node=ref()
        for _ in range(17):node=op('abs',node)
        with self.assertRaises(ValueError):v2.validate(document(node))
        node=ref()
        for _ in range(7):node=op('add',node,node)
        with self.assertRaises(ValueError):v2.validate(document(node))
        with self.assertRaises(ValueError):v2.evaluate(document(op('div',ref(),constant(0))),dataset(),DECISION,opt_in=True)


class DatasetIntegrationTests(unittest.TestCase):
    def test_approved_loader_and_committed_json_examples(self):
        from strategy_factory.research.local_dataset import ApprovedDataset,approved_dataset
        fixture=json.loads(Path('config/generator/expressions_v2_examples.json').read_text())
        src=fixture['source'];path=Path(src['path']).absolute()
        kwargs={k:src[k] for k in ('period','timezone_label','availability')}
        with self.assertRaises(ValueError):CausalDataset.from_approved(path,**kwargs)
        approval=ApprovedDataset(path,src['sha256'],src['origin'],period=src['period'],timezone_label=src['timezone_label'])
        before=path.read_bytes()
        with approved_dataset(approval):
            ds=CausalDataset.from_approved(path,**kwargs)
        self.assertFalse(ds.source_manifest['coverage_certified'])
        for e in fixture['examples']:
            with self.subTest(example=e['name']):
                actual=v2.evaluate(e['document'],ds,e['decision'],opt_in=True)
                self.assertEqual(actual.value,Decimal(e['expected']));self.assertEqual(actual.unit,e['unit'])
                snapshot=v2.build_snapshot(e['document'],ds,e['decision'],opt_in=True)
                for observation in snapshot.observations:
                    self.assertLessEqual(datetime.fromisoformat(observation.available_at),datetime.fromisoformat(snapshot.decision))
                    self.assertEqual(len(observation.history_sha256),64)
                    self.assertIsNone(observation.convergence_bars)
        for e in fixture['rejections']:
            with self.subTest(rejection=e['name']),self.assertRaisesRegex(ValueError,e['error_contains']):
                v2.evaluate(e['document'],ds,e['decision'],opt_in=True)
        self.assertEqual(path.read_bytes(),before)

    def test_explicit_availability_and_bad_numeric_domains(self):
        with self.assertRaises(ValueError):CausalDataset(source(10),timezone_label='UTC',availability='assume_realtime')
        for value in ('1e-999999999','1e999999999','NaN',True,'1000000000000000000000000000001'):
            with self.subTest(value=value),self.assertRaises(ValueError):v2.validate(document(constant(value)))
            with self.assertRaises(ValueError):v2.validate(document(ref(),{'a':param(value,[value],'number')}))
        bad=[dict(open=10,high=9,low=8,close=10)]
        with self.assertRaises(ValueError):values('EMA',bad,2)


class AdditionalReferenceTests(unittest.TestCase):
    def test_nonmonotonic_directional_reference(self):
        # Independent period2 hand sums: at i2 TR7,+DM2,-DM2 ->DX0;
        # i3 TR9.5,+DM4,-DM1 ->DX60, ADX30;
        # i4 TR8.75,+DM2,-DM1.5 ->DX100/7, ADX155/7.
        rows=[dict(open=c,high=h,low=l,close=c) for h,l,c in
              [(11,9,10),(13,10,12),(12,8,9),(15,11,14),(14,10,11)]]
        self.assertAlmostEqual(float(values('DI_PLUS',rows,2)[-1]),160/7,places=12)
        self.assertAlmostEqual(float(values('DI_MINUS',rows,2)[-1]),120/7,places=12)
        self.assertLess(abs(values('ADX',rows,2)[3]-30),Decimal('1e-28'))
        self.assertAlmostEqual(float(values('ADX',rows,2)[-1]),155/7,places=12)
        self.assertEqual(values('ATR',rows,2)[-1],Decimal('4.3125'))
        for buf,alias in [('plus_di','DI_PLUS'),('minus_di','DI_MINUS')]:
            self.assertEqual(values('ADX',rows,2,buf)[-1],values(alias,rows,2)[-1])

    def test_prefixes_keep_values_and_unavailability(self):
        extended=dataset(300)
        for minute in [60,61,119,120,121,239,240]:
            decision=(BASE+timedelta(minutes=minute)).isoformat()
            prefix=dataset(minute)
            docs=[document(ind(name,period=period,tf='H1')) for name in registry() for period in (2,20)]
            docs+=[document(ref('range',shift={'parameter':'s'},mode='forming'),{'s':param(0,[0])})]
            for d in docs:
                def outcome(ds):
                    try:return v2.evaluate(d,ds,decision,opt_in=True)
                    except ValueError as exc:return str(exc)
                with self.subTest(minute=minute,expr=d['expression']):self.assertEqual(outcome(prefix),outcome(extended))

    def test_normalized_snapshot_copy_and_forming_trace(self):
        raw=source();ds=CausalDataset(raw,timezone_label='UTC',availability='synthetic_nominal_close')
        doc=document(ref('close'))
        before=v2.evaluate(doc,ds,DECISION,opt_in=True)
        raw['history'][239]['close']=999
        self.assertEqual(before,v2.evaluate(doc,ds,DECISION,opt_in=True))
        snap=v2.build_snapshot(document(ref('range',mode='forming',shift=0)),ds,'2026-01-05T04:02:00Z',opt_in=True)
        o=snap.observations[0]
        self.assertEqual(o.mode,'forming');self.assertEqual(o.shift,0)
        self.assertEqual(o.observed_until,'2026-01-05T04:02:00+00:00')
        self.assertEqual(o.nominal_close,'2026-01-05T04:05:00+00:00')
        self.assertEqual(o.available_at,o.observed_until)
