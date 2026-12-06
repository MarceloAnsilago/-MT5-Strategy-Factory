"""O12.7B causal memory A--V, independent OHLC and small typed-math oracles."""
from dataclasses import replace,FrozenInstanceError
from copy import copy
from decimal import Decimal
import unittest
import test_event_consumption as a
import selection_fixtures as f
import temporal_fixtures as t
import structural_fixtures as s
import interaction_fixtures as i
from strategy_factory import operational_memory_v1 as m,indicator_library_v8 as lib


def book(**kw):return m.Memory(opt_in=True,**kw)
def capture(memory,req,observations=()):return memory.capture([m.Capture(req,observations)])
def key(signal,name):return next(k for k in signal.keys if k.name==name)
def observation(req,expr,nodes=None,at=None):
    return a.request(expr,req.dataset,at or req.decision,c=req.consumer,nodes=nodes)


class MemoryAcceptance(unittest.TestCase):
    def signal(self,memory,req=None,observations=()):
        req=req or a.cross();result=capture(memory,req,observations)
        self.assertEqual(result[0].status,'accepted',result);return result[0].value

    def test_A_verified_capture(self):
        req=a.cross();memory=book();signal=self.signal(memory,req)
        self.assertEqual((signal.origin.open,signal.origin.high,signal.origin.low,signal.origin.close),
                         (Decimal(11),Decimal(13),Decimal('10.5'),Decimal(11)))
        self.assertEqual(signal.origin.event,signal.event.identity)
        self.assertEqual(memory.events[0].namespace,signal.event.namespace)

    def test_B_future_candles_do_not_replace(self):
        req=a.cross((9,11));memory=book();signal=self.signal(memory,req)
        future=a.cross((9,11,9,11));future=replace(future,decision=req.decision,
            evaluation=lib.evaluate(future.envelope,future.dataset,req.decision,opt_in=True))
        before=memory.records;self.assertEqual(capture(memory,future)[0].status,'duplicate')
        self.assertEqual(memory.records,before);self.assertEqual(memory.signals[0],signal)

    def test_C_range_body_wicks(self):
        ds,at=i.dataset([i.bar(9,10,8,9),i.bar(9,14,8,12)])
        req=a.request(i.atom('breakout'),ds,at);signal=self.signal(book(),req)
        self.assertEqual((signal.origin.range,signal.origin.body,signal.origin.upper_wick,
                          signal.origin.lower_wick,signal.origin.direction),(6,3,2,1,'up'))

    def test_D_pivot_origin_confirmation_decision(self):
        ds,at=t.vector([1,5,2]);req=a.request(s.pivot(l=1,r=1),ds,at)
        signal=self.signal(book(),req)
        self.assertEqual(signal.origin.closed,'2026-01-05T09:10:00+00:00')
        self.assertEqual(signal.confirmation.closed,'2026-01-05T09:15:00+00:00')
        self.assertEqual(signal.origin.high,7);self.assertEqual(signal.confirmation.high,4)

    def test_E_H1_in_M5(self):
        rows=[i.bar(10,11,8,9)]*24+[i.bar(10,12,9,11)]*24
        ds,_,_,_=f.fixture(48,rows=rows)
        expr=s.temporal('cross_above',f.h.ref(tf='H1'),other=f.h.c(10,'price','PETR4'),tf='H1')
        req=a.request(expr,ds,'2026-01-06T10:00:00Z');later=a.request(expr,ds,'2026-01-06T10:05:00Z')
        memory=book();signal=self.signal(memory,req)
        self.assertEqual(signal.origin.timeframe,'H1');self.assertEqual(signal.origin.opened,'2026-01-06T09:00:00+00:00')
        self.assertEqual(signal.origin.closed,'2026-01-06T10:00:00+00:00')
        self.assertEqual(signal.decision.timeframe,'M5');self.assertEqual(capture(memory,later)[0].status,'duplicate')
        self.assertEqual(len(memory.signals),1)

    def test_F_duplicate_immutable(self):
        req=a.cross();memory=book();self.signal(memory,req);before=(memory.events,memory.records,memory.signals)
        self.assertEqual(capture(memory,req)[0].status,'duplicate');self.assertEqual(before,(memory.events,memory.records,memory.signals))

    def test_G_distinct_equal_values(self):
        req=a.cross();early=replace(req,decision='2026-01-05T09:10:00Z',evaluation=lib.evaluate(req.envelope,req.dataset,'2026-01-05T09:10:00Z',opt_in=True))
        memory=book();one=self.signal(memory,early);two=self.signal(memory,req)
        self.assertEqual(one.origin.close,two.origin.close);self.assertNotEqual(one.origin.identity,two.origin.identity)
        self.assertNotEqual(one.event.identity,two.event.identity)

    def test_H_namespace_isolation(self):
        req=a.cross();memory=book();signal=self.signal(memory,req)
        for c in (a.consumer(strategy='other'),a.consumer(instance='other'),a.consumer(rule='z_other')):
            self.assertEqual(memory.read(key(signal,'SignalHigh'),c,req.decision).status,'rejected')
            self.signal(memory,replace(req,consumer=c))
        self.assertEqual(len(memory.signals),4)

    def test_I_premature_query_and_capture(self):
        req=a.cross();memory=book();signal=self.signal(memory,req)
        self.assertEqual(memory.read(key(signal,'SignalHigh'),req.consumer,'2026-01-05T09:19:00Z').status,'rejected')
        self.assertEqual(capture(book(),replace(req,decision='2026-01-05T09:19:00Z'))[0].status,'rejected')

    def test_J_absent_tampered_evidence(self):
        req=a.cross()
        for ev in (None,replace(req.evaluation,value=False)):
            memory=book();self.assertEqual(capture(memory,replace(req,evaluation=ev))[0].status,'rejected')
            self.assertFalse(memory.events);self.assertFalse(memory.records)

    def test_K_uninitialized_not_zero(self):
        memory=book();result=memory.read(m.MemoryKey('absent','absent','SignalHigh'),a.consumer(),'2026-01-05T09:20:00Z')
        self.assertEqual(result.status,'uninitialized');self.assertIsNone(result.value)

    def test_L_no_incompatible_units(self):
        req=a.cross();memory=book();signal=self.signal(memory,req)
        for literal in (m.Literal(2,'ticks','PETR4'),m.Literal(2,'points','PETR4'),m.Literal(2,'distance','VALE3')):
            result=memory.evaluate(req.consumer,req.decision,m.Op('add',(m.Ref(key(signal,'SignalHigh')),literal)),opt_in=True)
            self.assertEqual(result.status,'rejected',result)

    def test_M_frozen_range_calculations_A_D(self):
        req=a.cross();memory=book();signal=self.signal(memory,req)
        cases=[('add','SignalHigh',m.Literal(2,'distance','PETR4'),15,'price'),
               ('sub','SignalLow',m.Literal(2,'distance','PETR4'),Decimal('8.5'),'price'),
               ('mul','SignalRange',m.Literal('0.75'),Decimal('1.875'),'distance'),
               ('mul','SignalRange',m.Literal(2),5,'distance')]
        for op,name,literal,expected,kind in cases:
            r=memory.evaluate(req.consumer,req.decision,m.Op(op,(m.Ref(key(signal,name)),literal)),opt_in=True)
            self.assertEqual(r.status,'available',r);self.assertEqual(r.value.value,expected);self.assertEqual(r.value.type.kind,kind)

    def test_N_current_price_vs_frozen_high_low(self):
        req=a.cross();memory=book();signal=self.signal(memory,req);current=observation(req,f.h.ref())
        for op,name,expected in (('lt','SignalHigh',True),('gt','SignalLow',True)):
            result=memory.evaluate(req.consumer,req.decision,m.Op(op,(m.Live(current),m.Ref(key(signal,name)))),opt_in=True)
            self.assertEqual(result.status,'available',result);self.assertIs(result.value.value,expected)

    def test_O_financial_variables_unavailable(self):
        req=a.cross();memory=book();signal=self.signal(memory,req)
        for name in m.RESERVED_VARIABLES:
            k=m.MemoryKey(signal.event.namespace,signal.event.identity,name)
            r=memory.read(k,req.consumer,req.decision);self.assertEqual(r.status,'unavailable');self.assertIsNone(r.value)

    def test_P_valid_extension(self):self.test_B_future_candles_do_not_replace()

    def test_Q_history_revision_rejected(self):
        req=a.cross();memory=book();self.signal(memory,req);before=(memory.records,memory.events)
        r=capture(memory,a.cross((8,11,9,11)))[0];self.assertEqual(r.status,'rejected');self.assertEqual(before,(memory.records,memory.events))

    def test_R_no_partial_update(self):
        req=a.cross();memory=book(max_records=5)
        self.assertEqual(capture(memory,req)[0].status,'blocked');self.assertFalse(memory.events);self.assertFalse(memory.records)
        good=m.Capture(req);bad=m.Capture(replace(req,evaluation=None))
        memory=book();self.assertEqual(memory.capture([good,bad])[0].status,'rejected');self.assertFalse(memory.events)

    def test_S_memory_work_and_bytes_limits(self):
        for kw in (dict(max_work=1),dict(max_entries=1),dict(max_evidence_bytes=1)):
            memory=book(**kw);self.assertEqual(capture(memory,a.cross())[0].status,'blocked');self.assertFalse(memory.events)

    def test_T_deterministic_memory(self):
        req=a.cross();left=book();right=book();self.assertEqual(capture(left,req),capture(right,req))
        self.assertEqual(left.records,right.records);self.assertEqual(left.last_cost,right.last_cost)

    def test_U_separate_state(self):
        memory=book();req=a.cross();self.assertEqual(memory.state(req.consumer).phase,'waiting_signal')
        self.signal(memory,req);self.assertEqual(memory.state(req.consumer).phase,'signal_recorded')
        with self.assertRaises(ValueError):m.OperationalState(req.consumer.namespace,'active')
        with self.assertRaises(ValueError):m.OperationalState(req.consumer.namespace,'signal_recorded')

    def test_V_resolvable_event_evidence(self):
        memory=book();req=a.cross();signal=self.signal(memory,req);k=key(signal,'SignalCandle')
        self.assertEqual(memory.resolve(k,req.consumer,req).status,'available')
        self.assertEqual(memory.resolve(k,req.consumer,replace(req,evaluation=None)).status,'rejected')
        with self.assertRaises(FrozenInstanceError):signal.origin.close=Decimal(0)

    def test_W_verified_indicator_historical_value(self):
        req=a.cross();nodes=f.indicator('EMA',2)
        historical=observation(req,f.c.series('value'),nodes=nodes)
        memory=book();signal=self.signal(memory,req,(m.Observation('HistoricalMean',historical),))
        r=memory.evaluate(req.consumer,req.decision,m.Op('eq',(m.Live(historical),m.Ref(key(signal,'HistoricalMean')))),opt_in=True)
        self.assertEqual(r.status,'available',r);self.assertIs(r.value.value,True)

    def test_X_breakout_and_retest_distinct(self):
        ds,at=i.dataset(i.UP_RETEST);memory=book()
        one=self.signal(memory,a.request(i.atom('breakout'),ds,'2026-01-05T09:10:00Z'))
        two=self.signal(memory,a.request(i.retest(n=2),ds,at))
        self.assertNotEqual(one.origin.identity,two.origin.identity);self.assertEqual(len(memory.signals),2)

    def test_Y_expected_elapsed_closed_bars(self):
        req=a.cross();early=replace(req,decision='2026-01-05T09:10:00Z',evaluation=lib.evaluate(req.envelope,req.dataset,'2026-01-05T09:10:00Z',opt_in=True))
        memory=book();signal=self.signal(memory,early)
        live=observation(req,f.h.ref())
        result=memory.evaluate(req.consumer,req.decision,m.Elapsed(key(signal,'SignalCandle'),live),opt_in=True)
        self.assertEqual(result.status,'available',result);self.assertEqual(result.value.value,2)

    def test_Z_no_arbitrary_value_or_overwrite(self):
        req=a.cross();memory=book();signal=self.signal(memory,req)
        bad=m.Capture(req,(m.Observation('SignalHigh',observation(req,f.h.ref())),))
        self.assertEqual(memory.capture([bad])[0].status,'rejected');self.assertEqual(len(memory.events),1)
        self.assertEqual(memory.evaluate(req.consumer,req.decision,signal.origin,opt_in=True).status,'rejected')
        with self.assertRaises(ValueError):m.Memory()

    def test_AA_tampered_OHLC_index_rejected(self):
        req=a.cross();ds=copy(req.dataset);ds._by_time=dict(ds._by_time)
        at=ds._bars[-1].opened;ds._by_time[at]=replace(ds._by_time[at],high=Decimal(999))
        memory=book();result=capture(memory,replace(req,dataset=ds))[0]
        self.assertEqual(result.status,'rejected');self.assertFalse(memory.events);self.assertFalse(memory.records)

    def test_AB_generic_basic_type_inventory(self):
        req=a.cross();cond=f.h.op('gt',f.h.ref(),f.h.c(0,'price','PETR4'))
        observations=[]
        for kind in m.NUMERIC:
            value=True if kind=='boolean' else 3
            inst='PETR4' if kind in ('price','distance','points','ticks') else None
            literal=dict(kind='constant',type=kind,instrument=inst,value=value)
            expr=dict(kind='if_then_else',condition=cond,then=literal,**{'else':literal})
            observations.append(m.Observation('Stored_'+kind,observation(req,expr)))
        memory=book();signal=self.signal(memory,req,tuple(observations))
        for kind in m.NUMERIC:
            result=memory.read(key(signal,'Stored_'+kind),req.consumer,req.decision)
            self.assertEqual(result.status,'available');self.assertEqual(result.value.type.kind,kind)
        for name,kind in (('SignalTime','instant'),('EventIdentity','event_id'),
                          ('SignalCandle','candle_ref'),('EvidenceReference','evidence_ref')):
            self.assertEqual(memory.read(key(signal,name),req.consumer,req.decision).value.type.kind,kind)

    def test_AC_generic_evidence_resolution(self):
        req=a.cross();ob=observation(req,f.h.ref());memory=book()
        signal=self.signal(memory,req,(m.Observation('HistoricalPrice',ob),))
        k=key(signal,'HistoricalPrice');self.assertEqual(memory.resolve(k,req.consumer,ob).status,'available')
        bad=replace(ob,evaluation=replace(ob.evaluation,value=Decimal(999)))
        self.assertEqual(memory.resolve(k,req.consumer,bad).status,'rejected')
        before=memory.records
        self.assertEqual(capture(memory,req,(m.Observation('HistoricalPrice',bad),))[0].status,'rejected')
        self.assertEqual(memory.records,before)

    def test_AD_missing_observation_rolls_back_consumption(self):
        req=a.cross();bad=replace(observation(req,f.h.ref()),evaluation=None);memory=book()
        self.assertEqual(capture(memory,req,(m.Observation('HistoricalPrice',bad),))[0].status,'rejected')
        self.assertFalse(memory.events);self.assertFalse(memory.records)

    def test_AE_query_limits_and_no_implicit_execution(self):
        req=a.cross();memory=book();signal=self.signal(memory,req)
        expr=m.Ref(key(signal,'SignalRange'))
        for _ in range(10):expr=m.Op('mul',(expr,m.Literal(1)))
        self.assertEqual(memory.evaluate(req.consumer,req.decision,expr,opt_in=True).status,'blocked')
        with self.assertRaises(ValueError):memory.evaluate(req.consumer,req.decision,m.Literal(1))
        memory.max_work=m.events.MAX_WORK+1
        self.assertEqual(capture(memory,req)[0].status,'rejected')

    def test_AF_no_mathematical_state_as_operational_state(self):
        with self.assertRaises(ValueError):book().state(a.cross().evaluation.snapshot)

    def test_AG_simultaneous_rule_batch(self):
        req=a.cross();other=replace(req,consumer=a.consumer(rule='independent'))
        left=book();right=book()
        self.assertEqual(left.capture([m.Capture(req),m.Capture(other)]),
                         right.capture([m.Capture(other),m.Capture(req)]))
        self.assertEqual(left.records,right.records)

    def test_AH_gate_OHLC_resolution_binds_full_source_prefix(self):
        ds,at,_,_=f.fixture(2,rows=[i.bar(10,12,8,11)]*2)
        req=a.request(f.gate(ordinals=[2]),ds,at);memory=book();signal=self.signal(memory,req)
        changed,_,_,_=f.fixture(2,rows=[i.bar(10,99,8,11)]*2)
        # Gates are true independently of OHLC. The original evaluation alone
        # therefore cannot attest the high captured by operational memory.
        replay=lib.evaluate(req.envelope,changed,at,opt_in=True)
        bad=replace(req,dataset=changed,evaluation=replay)
        self.assertEqual(memory.resolve(key(signal,'SignalHigh'),req.consumer,bad).status,'rejected')
        self.assertEqual(signal.origin.high,12)

    def test_AI_memory_not_available_before_capture_decision(self):
        req=a.cross();old=observation(req,f.h.ref(),at='2026-01-05T09:10:00Z')
        memory=book();signal=self.signal(memory,req,(m.Observation('OlderPrice',old),))
        for name in ('SignalHigh','OlderPrice'):
            self.assertEqual(memory.read(key(signal,name),req.consumer,'2026-01-05T09:15:00Z').status,'rejected')
        self.assertEqual(memory.resolve(key(signal,'OlderPrice'),req.consumer,old).status,'available')

    def test_AJ_false_and_zero_remain_available_values(self):
        req=a.cross();cond=f.h.op('gt',f.h.ref(),f.h.c(0,'price','PETR4'))
        obs=[]
        for name,kind,value in (('FalseValue','boolean',False),('ZeroValue','integer',0)):
            literal=dict(kind='constant',type=kind,instrument=None,value=value)
            expr=dict(kind='if_then_else',condition=cond,then=literal,**{'else':literal})
            obs.append(m.Observation(name,observation(req,expr)))
        memory=book();signal=self.signal(memory,req,tuple(obs))
        for name,value in (('FalseValue',False),('ZeroValue',0)):
            r=memory.read(key(signal,name),req.consumer,req.decision)
            self.assertEqual(r.status,'available');self.assertEqual(r.value.value,value)

    def test_AK_unavailable_data_is_not_false(self):
        req=a.cross();nodes=f.indicator('EMA',20)
        missing=observation(req,f.c.series('value'),nodes=nodes);memory=book()
        self.assertEqual(capture(memory,req,(m.Observation('NotReady',missing),))[0].status,'unavailable')
        self.assertFalse(memory.events);self.assertFalse(memory.records)

    def test_AL_late_H1_capture_does_not_anticipate_memory(self):
        rows=[i.bar(10,11,8,9)]*24+[i.bar(10,12,9,11)]*24
        ds,_,_,_=f.fixture(48,rows=rows)
        expr=s.temporal('cross_above',f.h.ref(tf='H1'),other=f.h.c(10,'price','PETR4'),tf='H1')
        req=a.request(expr,ds,'2026-01-06T10:05:00Z');memory=book();signal=self.signal(memory,req)
        self.assertEqual(signal.origin.closed,'2026-01-06T10:00:00+00:00')
        self.assertEqual(signal.decision.closed,'2026-01-06T10:05:00+00:00')
        self.assertEqual(memory.read(key(signal,'SignalHigh'),req.consumer,'2026-01-06T10:00:00Z').status,'rejected')

    def test_AM_calendar_tampering_rejected(self):
        req=a.cross();ds=copy(req.dataset);ds.calendar=copy(ds.calendar);ds.calendar.intervals=()
        memory=book();self.assertEqual(capture(memory,replace(req,dataset=ds))[0].status,'rejected')
        self.assertFalse(memory.events)

    def test_AN_no_persistent_or_restart_guarantee(self):
        req=a.cross();one=book();self.signal(one,req);two=book()
        self.assertFalse(two.records);self.assertFalse(two.events)
        self.signal(two,req)


if __name__=='__main__':unittest.main()
