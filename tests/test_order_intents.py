"""Small source-backed O12.8A fixtures and independent decimal oracles."""
import unittest
from dataclasses import replace, FrozenInstanceError
from decimal import Decimal, localcontext, ROUND_DOWN
import test_event_consumption as f
import test_operational_transitions as c
from strategy_factory import order_intents_v1 as o

t=o.transitions
m=o.memory


def metadata(**kw):
    return replace(o.Instrument('PETR4','fixture-market','fixture-provider','fixture-1','BRL',
        Decimal('.01'),Decimal('.05'),2,Decimal(1),'shares',Decimal(1),Decimal(1000),Decimal(1),
        'synthetic','local-fixture','2026-01-01T00:00:00Z','fixture-only-no-broker-spec'),**kw)


def spec(md=None,**kw):
    md=md or metadata()
    return replace(o.Spec('entry','market','buy',Decimal(10),'shares',md.identity,md.revision,
                         'reject','reject',o.Validity('gtc')),**kw)


def fixture(md=None,definition=None,req=None,**limits):
    req=req or f.cross(); md=md or metadata()
    book=o.Book(definition or c.definition(req),req.consumer,(md,),opt_in=True,**limits)
    return book,c.decision(req),md


class IntentAcceptance(unittest.TestCase):
    def created(self,book,decision,specs):
        result=book.publish(decision,specs)
        self.assertEqual(result.status,'created',result.reason)
        self.assertTrue(result.intents);return result

    def test_A_buy_market(self):
        b,d,md=fixture();r=self.created(b,d,(spec(md),));i=r.intents[0]
        self.assertEqual((i.order_type,i.side,i.quantity.normalized),('market','buy',10))
        self.assertEqual(i.transition,b.receipts[0].identity);self.assertEqual(i.consumer.strategy,b._engine.consumer.strategy)

    def test_B_sell_market(self):
        b,d,md=fixture();self.assertEqual(self.created(b,d,(spec(md,side='sell'),)).intents[0].side,'sell')

    def pending(self,kind,side,role,name,expected):
        b,d,md=fixture();s=spec(md,order_type=kind,side=side,prices=((role,t.Slot('signal',name)),))
        i=self.created(b,d,(s,)).intents[0]
        self.assertEqual(dict(i.prices)[role].original,Decimal(expected));return i

    def test_C_buy_stop(self): self.pending('stop','buy','activation','SignalHigh','13')
    def test_D_sell_stop(self): self.pending('stop','sell','activation','SignalLow','10.5')
    def test_E_buy_limit(self): self.pending('limit','buy','limit','SignalLow','10.5')
    def test_F_sell_limit(self): self.pending('limit','sell','limit','SignalHigh','13')

    def test_G_unsupported_type(self):
        b,d,md=fixture();self.assertEqual(b.publish(d,(spec(md,order_type='trailing'),)).status,'rejected');self.assertFalse(b.events)

    def test_H_deterministic_identity(self):
        a,d,md=fixture();b,_,_=fixture()
        self.assertEqual(self.created(a,d,(spec(md),)).intents,self.created(b,d,(spec(md),)).intents)
        i=a.intents[0];self.assertEqual(i.identity,o.events.digest(o.events.plain(replace(i,identity=''))))

    def test_I_idempotent(self):
        b,d,md=fixture();s=(spec(md),);first=self.created(b,d,s);head=b._head
        again=b.publish(d,s);self.assertEqual(again.status,'idempotent',again.reason)
        self.assertEqual(again.intents,first.intents);self.assertIs(b._head,head)

    def test_J_divergent_key_content(self):
        b,d,md=fixture();self.created(b,d,(spec(md),));head=b._head
        self.assertEqual(b.publish(d,(spec(md,quantity=Decimal(11)),)).status,'rejected');self.assertIs(b._head,head)

    def test_K_equal_values_independent(self):
        b,d,md=fixture();r=self.created(b,d,(spec(md,key='a'),spec(md,key='b')))
        self.assertNotEqual(r.intents[0].identity,r.intents[1].identity)
        self.assertEqual(len(b.events),1);self.assertEqual(b.state.generation,1)

    def test_L_scope_isolation(self):
        req=f.cross();ids=[]
        for field in ('strategy','instance','revision'):
            changed=replace(req,consumer=replace(req.consumer,**{field:'other'}))
            b,d,md=fixture(req=changed);ids.append(self.created(b,d,(spec(md),)).intents[0].identity)
        b,d,md=fixture(req=req);ids.append(self.created(b,d,(spec(md),)).intents[0].identity)
        self.assertEqual(len(set(ids)),4)

    def test_M_invalid_quantities(self):
        for value in ('0','-1','NaN','Infinity','1001','.5'):
            b,d,md=fixture();self.assertEqual(b.publish(d,(spec(md,quantity=value),)).status,'rejected',value)
            self.assertFalse(b.events)

    def test_N_incompatible_units(self):
        for unit in ('lots','contracts','ticks'):
            b,d,md=fixture();self.assertEqual(b.publish(d,(spec(md,unit=unit),)).status,'rejected')

    def test_O_point_not_tick(self):
        md=metadata();self.assertEqual(o.distance(3,'points',md,authorize=True),Decimal('.03'))
        self.assertEqual(o.distance(3,'ticks',md,authorize=True),Decimal('.15'))
        with self.assertRaises(ValueError):o.distance(3,'points',md)

    def test_P_price_normalization(self):
        md=metadata()
        expected={'floor':'13.00','ceil':'13.05','nearest_half_up':'13.05'}
        for policy,want in expected.items():
            n=o.normalize('13.025',md,'price',policy)
            self.assertEqual(n.normalized,Decimal(want));self.assertEqual(n.difference,n.normalized-Decimal('13.025'))
            self.assertEqual((n.original,n.policy,n.metadata),(Decimal('13.025'),policy,md.identity))

    def test_Q_quantity_normalization(self):
        md=metadata(minimum=Decimal(2),maximum=Decimal(10),step=Decimal(3))
        self.assertEqual(o.normalize('6',md,'shares','floor').normalized,5)
        self.assertEqual(o.normalize('6.5',md,'shares','nearest_half_up').normalized,8)
        with self.assertRaises(ValueError):o.normalize('10',md,'shares','ceil')

    def test_R_missing_policy(self):
        for field in ('price_policy','quantity_policy'):
            b,d,md=fixture();self.assertEqual(b.publish(d,(spec(md,**{field:None}),)).status,'rejected')

    def test_S_missing_tampered_metadata(self):
        b,d,md=fixture();self.assertEqual(b.publish(d,(spec(md,metadata='missing'),)).status,'rejected')
        altered=replace(md,tick_size=Decimal('.1'))
        self.assertEqual(b.publish(d,(spec(altered),)).status,'rejected');self.assertFalse(b.records)

    def test_T_revision(self):
        b,d,md=fixture();self.assertEqual(b.publish(d,(spec(md,metadata_revision='wrong'),)).status,'rejected')

    def test_U_frozen_signal(self):
        i=self.pending('stop','buy','activation','SignalHigh','13')
        self.assertTrue(i.evidence);self.assertTrue(i.native_event[1])
        with self.assertRaises(FrozenInstanceError):i.side='sell'

    def test_V_typed_math_above_and_below(self):
        for side,name,factor,want in [('buy','SignalHigh','1.005','13.065'),('sell','SignalLow','.995','10.4475')]:
            req=f.cross();definition=replace(c.definition(req),parameters=(('factor',m.Literal(factor,'scalar')),))
            b,d,md=fixture(req=req,definition=definition)
            expression=m.Op('mul',(t.Slot('signal',name),t.Parameter('factor')))
            i=self.created(b,d,(spec(md,side=side,order_type='stop',price_policy='nearest_half_up',prices=(('activation',expression),)),)).intents[0]
            self.assertEqual(dict(i.prices)['activation'].original,Decimal(want));self.assertEqual(i.parameters,definition.parameters)

    def test_W_duplicate_event_later_query(self):
        import selection_fixtures as fixtures
        rows=[f.i.bar(10,11,8,9)]*24+[f.i.bar(10,12,9,11)]*24
        ds,_,_,_=fixtures.fixture(48,rows=rows)
        expr=f.s.temporal('cross_above',fixtures.h.ref(tf='H1'),other=fixtures.h.c(10,'price','PETR4'),tf='H1')
        req=f.request(expr,ds,'2026-01-06T10:00:00Z');b,d,md=fixture(req=req);self.created(b,d,(spec(md),))
        later=f.request(expr,ds,'2026-01-06T10:05:00Z');r=b.publish(c.decision(later),(spec(md,key='extra'),))
        self.assertEqual(r.status,'duplicate',r.reason);self.assertEqual(len(b.intents),1)

    def test_X_missing_causal_evidence(self):
        req=f.cross();req=replace(req,evaluation=replace(req.evaluation,snapshot=None))
        b,d,md=fixture(req=req);self.assertEqual(b.publish(d,(spec(md),)).status,'rejected');self.assertFalse(b.events)

    def test_Y_before_source_available(self):
        b,d,md=fixture();d=replace(d,at='2026-01-01T00:00:00Z')
        self.assertEqual(b.publish(d,(spec(md),)).status,'rejected');self.assertFalse(b.intents)

    def test_Z_validity(self):
        for validity in (o.Validity('until',until='2026-01-01T00:00:00Z'),o.Validity('gtc',candles=1),
                         o.Validity('session',session='day',calendar='wrong'),o.Validity('candles',candles=0,calendar='x',timeframe='M5')):
            b,d,md=fixture();self.assertEqual(b.publish(d,(spec(md,validity=validity),)).status,'rejected')

    def test_AA_atomic_failure(self):
        b,d,md=fixture();head=b._head
        result=b.publish(d,(spec(md,key='valid'),spec(md,key='invalid',unit='lots')))
        self.assertEqual(result.status,'rejected');self.assertIs(b._head,head);self.assertFalse(b.events)
        self.created(b,d,(spec(md),))

    def test_AB_combined_limits(self):
        for limits in ({'max_records':18},{'max_work':1000},{'max_entries':100},{'max_evidence_bytes':1000}):
            b,d,md=fixture(**limits);head=b._head;r=b.publish(d,(spec(md),))
            self.assertEqual(r.status,'blocked',r.reason);self.assertIs(b._head,head)
        b,d,md=fixture();r=self.created(b,d,(spec(md),));cost=dict(r.cost)
        self.assertTrue(0<cost['work']<=2000000);self.assertLessEqual(cost['entries'],100000)
        self.assertLessEqual(cost['evidence_bytes'],1048576);self.assertLessEqual(cost['evidence_references'],4096)

    def test_AC_replay(self):
        a,d,md=fixture();b,_,_=fixture();s=(spec(md,key='one'),spec(md,key='two'))
        results=[self.created(book,d,s) for book in (a,b)]
        self.assertEqual(results[0],results[1]);self.assertEqual(a.state,b.state);self.assertEqual(a.records,b.records)

    def test_AD_no_financial_effect(self):
        b,d,md=fixture();i=self.created(b,d,(spec(md),)).intents[0]
        self.assertIsNone(i.effective_execution_price);self.assertEqual(b.receipts[0].future_effects,())
        self.assertEqual(i.prices,());self.assertIn('margin',i.pending_validations)

    def test_stop_limit_both_sides(self):
        for side in ('buy','sell'):
            b,d,md=fixture();i=self.created(b,d,(spec(md,order_type='stop_limit',side=side,prices=(
                ('activation',t.Slot('signal','SignalHigh')),('limit',t.Slot('signal','SignalLow')))),)).intents[0]
            self.assertEqual(set(dict(i.prices)),{'activation','limit'});self.assertIsNone(i.effective_execution_price)

    def test_wrong_price_roles(self):
        for kind,prices in [('market',(('limit',m.Literal(10,'price','PETR4')),)),('stop',()),('stop_limit',(('activation',m.Literal(10,'price','PETR4')),))]:
            b,d,md=fixture();self.assertEqual(b.publish(d,(spec(md,order_type=kind,prices=prices),)).status,'rejected')

    def test_reference_is_not_execution(self):
        b,d,md=fixture();i=self.created(b,d,(spec(md,prices=(('reference',t.Slot('signal','SignalPrice')),)),)).intents[0]
        self.assertEqual(dict(i.prices)['reference'].normalized,11);self.assertIsNone(i.effective_execution_price)

    def test_all_validity_forms(self):
        for validity in (o.Validity('gtc'),o.Validity('until',until='2026-02-01T00:00:00Z'),
                         o.Validity('session',session='declared-session',calendar='placeholder'),
                         o.Validity('candles',calendar='placeholder',candles=3,timeframe='M5')):
            b,d,md=fixture()
            if validity.calendar:validity=replace(validity,calendar=b._engine.definition.calendar)
            self.created(b,d,(spec(md,validity=validity),))

    def test_opt_in_and_metadata_required(self):
        req=f.cross()
        with self.assertRaises(ValueError):o.Book(c.definition(req),req.consumer,(metadata(),))
        with self.assertRaises(ValueError):o.Book(c.definition(req),req.consumer,(),opt_in=True)

    def test_no_implicit_points_to_price(self):
        b,d,md=fixture();s=spec(md,order_type='limit',prices=(('limit',m.Literal(10,'points','PETR4')),))
        self.assertEqual(b.publish(d,(s,)).status,'rejected');self.assertFalse(b.intents)

    def test_decimal_context_independence(self):
        with localcontext() as ctx:
            ctx.prec=3;ctx.rounding=ROUND_DOWN
            low=o.normalize('13.025',metadata(),'price','nearest_half_up')
            b,d,md=fixture();r=b.publish(d,(spec(md),))
        self.assertEqual(low.normalized,Decimal('13.05'));self.assertEqual(r.status,'created',r.reason)

    def test_quantity_units_never_convert(self):
        for unit in o.UNITS:
            md=metadata(quantity_unit=unit);b,d,_=fixture(md=md)
            self.created(b,d,(spec(md,unit=unit),))

    def test_future_metadata(self):
        md=metadata(available_at='2027-01-01T00:00:00Z');b,d,_=fixture(md=md)
        self.assertEqual(b.publish(d,(spec(md),)).status,'rejected');self.assertFalse(b.events)

    def test_duplicate_batch_keys(self):
        b,d,md=fixture();self.assertEqual(b.publish(d,(spec(md),spec(md))).status,'rejected')

    def test_no_new_key_same_transition(self):
        b,d,md=fixture();self.created(b,d,(spec(md),));head=b._head
        self.assertEqual(b.publish(d,(spec(md,key='extra'),)).status,'rejected');self.assertIs(head,b._head)

    def test_price_grid_reject_and_zero_floor(self):
        for value,policy in [('13.01','reject'),('.001','floor'),('NaN','ceil'),('-1','reject')]:
            with self.assertRaises(ValueError):o.normalize(value,metadata(),'price',policy)

    def test_metadata_validation(self):
        for changes in ({'tick_size':Decimal(0)},{'digits':1},{'origin':'broker-guaranteed'},
                        {'minimum':Decimal(1001)},{'quantity_unit':'lot_equals_share'}):
            with self.assertRaises(ValueError):metadata(**changes)

    def test_math_missing_alias(self):
        b,d,md=fixture();r=b.publish(d,(spec(md,order_type='stop',prices=(('activation',t.Slot('absent','SignalHigh')),)),))
        self.assertEqual(r.status,'unavailable');self.assertFalse(b.events)

    def test_indicator_and_distance_limit(self):
        import selection_fixtures as fixtures
        import test_operational_memory as mf
        req=f.cross();nodes=fixtures.indicator('EMA',2)
        observed=mf.observation(req,fixtures.c.series('value'),nodes=nodes)
        b,d,md=fixture(req=req)
        d=replace(d,inputs=(replace(d.inputs[0],capture=m.Capture(req,(m.Observation('HistoricalMean',observed),))),))
        expr=m.Op('sub',(t.Slot('signal','HistoricalMean'),m.Literal('.5','distance','PETR4')))
        i=self.created(b,d,(spec(md,order_type='limit',price_policy='nearest_half_up',prices=(('limit',expr),)),)).intents[0]
        # EMA(2) over 9,11,9,11: seed=10; next=28/3; final=94/9.
        with localcontext() as ctx:
            ctx.prec=34
            expected=Decimal(11)*Decimal(2)/3+(Decimal(9)*Decimal(2)/3+Decimal(10)/3)/3-Decimal('.5')
        self.assertLess(abs(dict(i.prices)['limit'].original-expected),Decimal('1e-30'))
        self.assertGreaterEqual(len(i.evidence),2)

    def test_historical_observation_sell_limit(self):
        import test_operational_memory as mf
        import selection_fixtures as fixtures
        req=f.cross();observed=mf.observation(req,fixtures.h.ref(),at='2026-01-05T09:10:00Z')
        b,d,md=fixture(req=req)
        d=replace(d,inputs=(replace(d.inputs[0],capture=m.Capture(req,(m.Observation('HistoricalLevel',observed),))),))
        i=self.created(b,d,(spec(md,side='sell',order_type='limit',prices=(('limit',t.Slot('signal','HistoricalLevel')),)),)).intents[0]
        self.assertEqual(dict(i.prices)['limit'].original,11)

    def test_observation_tamper_is_atomic(self):
        import test_operational_memory as mf
        import selection_fixtures as fixtures
        req=f.cross();observed=mf.observation(req,fixtures.h.ref())
        observed=replace(observed,evaluation=replace(observed.evaluation,value=Decimal(999)))
        b,d,md=fixture(req=req);head=b._head
        d=replace(d,inputs=(replace(d.inputs[0],capture=m.Capture(req,(m.Observation('HistoricalLevel',observed),))),))
        self.assertEqual(b.publish(d,(spec(md),)).status,'rejected');self.assertIs(b._head,head)

    def test_retained_intents_and_key_reuse(self):
        req=f.cross();b,d,md=fixture(req=req,definition=c.lifecycle(req))
        early=c.decision(c.at(req,'2026-01-05T09:10:00Z'))
        self.created(b,early,(spec(md),));head=b._head
        self.assertEqual(b.publish(d,(spec(md),)).status,'rejected');self.assertIs(b._head,head)
        self.created(b,d,(spec(md,key='second'),));self.assertEqual(len(b.events),2)
        self.assertEqual(len(b.intents),2);self.assertEqual(b.state.generation,2)

    def test_metadata_mutation_detected(self):
        b,d,md=fixture();object.__setattr__(md,'revision','altered')
        self.assertEqual(b.publish(d,(spec(md),)).status,'rejected');self.assertFalse(b.events)

    def test_input_order_and_batch_order(self):
        a,d,md=fixture();b,_,_=fixture();s=(spec(md,key='a'),spec(md,key='b'))
        self.assertEqual(self.created(a,d,s).intents,self.created(b,d,tuple(reversed(s))).intents)

    def test_wrong_consumer(self):
        b,d,md=fixture();request=d.inputs[0].capture.request
        changed=replace(request,consumer=replace(request.consumer,instance='other'))
        d=replace(d,inputs=(replace(d.inputs[0],capture=m.Capture(changed)),))
        self.assertEqual(b.publish(d,(spec(md),)).status,'rejected');self.assertFalse(b.events)

    def test_no_financial_field_as_price(self):
        b,d,md=fixture();r=b.publish(d,(spec(md,order_type='limit',prices=(('limit',t.Slot('signal','EntryPrice')),)),))
        self.assertEqual(r.status,'unavailable');self.assertFalse(b.events)

    def test_no_quota_enlargement(self):
        with self.assertRaises(ValueError):fixture(max_work=2000001)

    def test_batch_size_and_decimal_bounds(self):
        b,d,md=fixture();self.assertEqual(b.publish(d,tuple(spec(md,key=str(n)) for n in range(9))).status,'rejected')
        for value in (1.0,'1e999999','1e-999999',True):
            self.assertEqual(b.publish(d,(spec(md,quantity=value),)).status,'rejected')


if __name__=='__main__':unittest.main()
