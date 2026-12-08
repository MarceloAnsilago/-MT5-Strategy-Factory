"""G manual rational/quantity oracles and source-backed B quarantine fixtures."""
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal,localcontext,ROUND_DOWN
from fractions import Fraction
import unittest
from strategy_factory import account_reconciliation_v1 as g
import test_order_intents as ia
import test_order_lifecycle as f

D=Decimal;CASES=[];NEGATIVES=[]
def account(model='netting',name='acct'):return g.Account(name,model,'explicit_targets','r1')

def fixture(specifications,*,tail=None):
    """Each (side, authorized, fills) becomes one A intention and one B order."""
    original,decision,md=ia.fixture()
    specs=tuple(ia.spec(md,key='g-order-'+str(n),side=side,quantity=D(qty)) for n,(side,qty,_) in enumerate(specifications))
    result=original.publish(decision,specs);assert result.status=='created',result.reason
    ins=result.intents;source=f.b.IntentSource(original._engine.definition,original._engine.consumer,(md,),((decision,specs),))
    rows=[]
    for index,(i,(_,_,fills)) in enumerate(zip(ins,specifications)):
        kinds=[(kind,{}) for kind in f.PREFIX]+[('fill',dict(quantity=q,price=p)) for q,p in fills]
        if tail and index in tail:kinds+=tail[index]
        for n,(kind,kw) in enumerate(kinds,1):
            row=f.row(i,kind,n,**kw);at=(f.b.memory.timestamp(i.issued_at)+timedelta(seconds=index*20+n)).isoformat()
            rows.append(replace(row,occurred_at=at,available_at=at))
    fx=f.b.fixture('G-declarations','synthetic-G-only',tuple(rows));book=f.b.Book(source,(fx,),f.policy(),opt_in=True)
    results=tuple(book.apply(row,at=row.available_at) for row in fx.rows)
    assert all(r.status=='applied' for r in results),[(r.status,r.reason) for r in results]
    deliveries=tuple(f.b.Delivery(row,row.available_at) for row in fx.rows)
    return source,fx,book,ins,results,deliveries

def routed(ac,ins,book,plans):
    routes=[]
    for index,(i,plan) in enumerate(zip(ins,plans)):
        for fill,assignment in zip(book.state(i.identity).fills,plan):
            action,pos_label,leg,closes=assignment
            pid=g.position_id(ac,i.metadata,pos_label)
            allocations=tuple((g.leg_id(ac,i.metadata,pid,label),D(qty)) for label,qty in closes)
            routes.append(g.Route(ac.identity,i.identity,fill.source,fill.identity,action,pid,leg,allocations))
    return tuple(routes)

def run_case(name,specifications,plans,expected,*,model='netting',tail=None):
    ac=account(model);src,fx,book,ins,rs,ds=fixture(specifications,tail=tail);routes=routed(ac,ins,book,plans)
    projection,cost=g.replay_book(src,(fx,),f.policy(),ds,rs,ac,routes,opt_in=True)
    quantities=tuple(p.quantity for p in projection.positions)
    averages=tuple(None if p.average is None else p.average.fraction() for p in projection.positions)
    assert (quantities,averages)==expected,(name,quantities,averages,expected)
    assert not g.compare(projection,g.Report.from_projection(projection))
    CASES.append(dict(name=name,projection=g.events.plain(projection),cost=cost,manual_oracle=True,independent_B_replay=True))
    return projection,(src,fx,book,ins,rs,ds,routes,ac)

N=lambda leg='a',closes=():('net','',leg,closes)
H=lambda pos,leg='a',closes=(),action='open':(action,pos,leg,closes)

class Netting(unittest.TestCase):
    def test_01_buy_ten(self):
        run_case('01_net_buy10',[('buy','10',[('10','10')])],[[N()]],((D(10),),(Fraction(10),)))
    def test_02_increase_different_price(self):
        run_case('02_net_increase',[('buy','10',[('10','10')]),('buy','5',[('5','14')])],[[N('a')],[N('b')]],((D(15),),(Fraction(34,3),)))
    def test_03_partial_reduction_keeps_physical_average(self):
        p,_=run_case('03_net_reduce',[('buy','10',[('10','10')]),('buy','5',[('5','14')]),('sell','4',[('4','20')])],[[N('a')],[N('b')],[N('',(('a','4'),))]],((D(11),),(Fraction(34,3),)))
        self.assertEqual([leg.quantity for leg in p.legs],[6,5]);self.assertEqual(p.deals[-1].closed,4);self.assertEqual(p.deals[-1].opened,0)
    def test_04_integral_close(self):
        run_case('04_net_close',[('buy','10',[('10','10')]),('buy','5',[('5','14')]),('sell','4',[('4','20')]),('sell','11',[('11','9')])],[[N('a')],[N('b')],[N('',(('a','4'),))],[N('',(('a','6'),('b','5')))]],((D(0),),(None,)))
    def test_05_long_to_short_reversal(self):
        p,_=run_case('05_net_reverse_short',[('buy','10',[('10','10')]),('sell','15',[('15','9')])],[[N('a')],[N('short',(('a','10'),))]],((D(-5),),(Fraction(9),)))
        self.assertEqual((p.deals[-1].closed,p.deals[-1].opened),(10,5))
    def test_06_short_to_long_reversal(self):
        p,_=run_case('06_net_reverse_long',[('sell','10',[('10','10')]),('buy','15',[('15','12')])],[[N('short')],[N('long',(('short','10'),))]],((D(5),),(Fraction(12),)))
        self.assertEqual((p.deals[-1].closed,p.deals[-1].opened),(10,5))
    def test_11_multiple_fills_cancel_remaining(self):
        p,_=run_case('11_partial_fills_cancel',[('buy','10',[('4','10'),('3','12')])],[[N(),N()]],((D(7),),(Fraction(76,7),)),tail={0:[('propose_cancel',{}),('cancel_confirmed',dict(quantity='3'))]})
        self.assertEqual((p.orders[0].executed,p.orders[0].cancelled,p.orders[0].pending),(7,3,0))
    def test_16_explicit_logical_entries(self):
        p,_=run_case('16_logical_entries',[('buy','10',[('10','10')]),('buy','5',[('5','14')]),('sell','5',[('5','11')])],[[N('entry1')],[N('entry2')],[N('',(('entry2','5'),))]],((D(10),),(Fraction(34,3),)))
        self.assertEqual(len(p.positions),1);self.assertEqual([leg.quantity for leg in p.legs],[10,0])
        self.assertEqual(p.legs[0].average.fraction(),10) # logical attribution differs explicitly from physical average
    def test_exact_rational_ignores_ambient_rounding(self):
        with localcontext() as ctx:
            ctx.prec=3;ctx.rounding=ROUND_DOWN
            p,_=run_case('exact_rational',[('buy','10',[('10','10')]),('buy','5',[('5','14')])],[[N('a')],[N('b')]],((D(15),),(Fraction(34,3),)))
        self.assertEqual(p.positions[0].average,g.Ratio(34,3))

class Hedging(unittest.TestCase):
    def test_07_two_long_positions(self):
        run_case('07_hedge_two_long',[('buy','10',[('10','10')]),('buy','5',[('5','12')])],[[H('p1')],[H('p2')]],((D(10),D(5)),(Fraction(10),Fraction(12))),model='hedging')
    def test_two_short_positions(self):
        run_case('hedge_two_short',[('sell','10',[('10','10')]),('sell','5',[('5','12')])],[[H('p1')],[H('p2')]],((D(-10),D(-5)),(Fraction(10),Fraction(12))),model='hedging')
    def test_08_long_and_short_coexist(self):
        p,_=run_case('08_hedge_both_sides',[('buy','10',[('10','10')]),('sell','10',[('10','12')])],[[H('long')],[H('short')]],((D(10),D(-10)),(Fraction(10),Fraction(12))),model='hedging')
        exposure=p.exposure('PETR4');self.assertEqual((exposure.net,exposure.gross,exposure.unit),(0,20,'shares'))
    def test_09_partial_specific_close(self):
        run_case('09_hedge_partial_close',[('buy','10',[('10','10')]),('buy','5',[('5','12')]),('sell','4',[('4','14')])],[[H('p1')],[H('p2')],[H('p1','',(('a','4'),),action='close')]],((D(6),D(5)),(Fraction(10),Fraction(12))),model='hedging')
    def test_10_integral_specific_close(self):
        run_case('10_hedge_integral_close',[('buy','10',[('10','10')]),('buy','5',[('5','12')]),('sell','10',[('10','14')])],[[H('p1')],[H('p2')],[H('p1','',(('a','10'),),action='close')]],((D(0),D(5)),(None,Fraction(12))),model='hedging')
    def test_multiple_fills_same_hedge(self):
        run_case('hedge_multiple_fills',[('buy','10',[('4','10'),('6','12')])],[[H('p1'),H('p1')]],((D(10),),(Fraction(56,5),)),model='hedging')

class Reconciliation(unittest.TestCase):
    def setUp(self):
        self.p,self.ctx=run_case('diagnostic_reference',[('buy','10',[('10','10')])],[[N()]],((D(10),),(Fraction(10),)))
    def test_12_duplicate_deal(self):
        src,fx,book,ins,rs,ds,routes,ac=self.ctx
        duplicate=book.apply(fx.rows[-1],at=fx.rows[-1].available_at);self.assertEqual(duplicate.status,'duplicate')
        p,_=g.replay_book(src,(fx,),f.policy(),ds+(ds[-1],),rs+(duplicate,),ac,routes,opt_in=True)
        self.assertEqual(p.positions,self.p.positions);self.assertEqual(p.consumed,self.p.consumed)
        self.assertTrue(any(d.code=='duplicate_deal_or_event' for d in p.diagnostics))
        CASES.append(dict(name='12_duplicate_deal',projection=g.events.plain(p),manual_oracle=True))
    def test_13_quarantine_out_of_order_and_late_terminal(self):
        for kind in ('gapped','ambiguous','late','after_cancel'):
            src,ins=f.source();i=ins[0];rows=[f.row(i,k,n+1) for n,k in enumerate(f.PREFIX)]
            if kind=='after_cancel':rows += [f.row(i,'propose_cancel',5),f.row(i,'cancel_confirmed',6,quantity='10')]
            n=len(rows)+1;extra=f.row(i,'fill',n,quantity='2',price='10')
            if kind=='gapped':extra=replace(extra,sequence=n+1)
            elif kind=='ambiguous':extra=replace(extra,sequence=None)
            elif kind=='late':extra=replace(extra,occurred_at=rows[0].occurred_at)
            rows.append(extra);fx=f.b.fixture('quarantine-'+kind,'synthetic',tuple(rows));book=f.b.Book(src,(fx,),f.policy(),opt_in=True)
            rs=f.run(book,fx);self.assertEqual(rs[-1].status,'quarantined')
            p,_=g.replay_book(src,(fx,),f.policy(),tuple(f.b.Delivery(r,r.available_at) for r in fx.rows),rs,account(),(),opt_in=True)
            self.assertFalse(p.positions);self.assertTrue(p.diagnostics);self.assertFalse(p.deals)
            NEGATIVES.append(dict(kind=kind,B_status=rs[-1].status,G_diagnostics=g.events.plain(p.diagnostics),no_effect=True))
        CASES.append(dict(name='13_incompatible_ordering',manual_oracle=True,quarantine_cases=4))
    def test_missing_duplicate_excess_and_divergent_reports(self):
        report=g.Report.from_projection(self.p)
        changes=[replace(report,deals=()),replace(report,deals=report.deals*2),replace(report,positions=((report.positions[0][0],D(11),g.Ratio(10,1)),)),replace(report,legs=()),replace(report,orders=())]
        for value in changes:self.assertTrue(g.compare(self.p,value))
        for index,value in ((7,D(11)),(8,'contracts'),(9,D(99)),(5,'foreign-metadata'),(10,'nonexistent-position')):
            changed=list(report.deals[0]);changed[index]=value
            diagnostics=g.compare(self.p,replace(report,deals=(tuple(changed),)))
            self.assertTrue(any(d.code=='incompatible_deal' for d in diagnostics))
        self.assertEqual(self.p.positions[0].quantity,10)
    def test_15_account_and_instrument_separation(self):
        src,fx,book,ins,rs,ds,routes,ac=self.ctx
        with self.assertRaises(g.Error):g.replay_book(src,(fx,),f.policy(),ds,rs,account(name='other'),routes,opt_in=True)
        bad=replace(ins[0].metadata,instrument='VALE3')
        self.assertNotEqual(g.position_id(ac,ins[0].metadata),g.position_id(ac,bad))
        with self.assertRaises(g.Error):self.p.exposure('VALE3')
        from strategy_factory.research.causal_dataset import CausalDataset
        with self.assertRaisesRegex(ValueError,'PETR4'):
            CausalDataset(dict(ok=True,symbol='VALE3',period='M1',history=ia.f.cross().dataset.source.audit['records']),timezone_label='UTC',availability='synthetic_nominal_close')
        report=replace(g.Report.from_projection(self.p),account='foreign');self.assertEqual(g.compare(self.p,report)[0].code,'account_mismatch')
        CASES.append(dict(name='15_separation',account_separated=True,instrument_separated=True))
    def test_explicit_target_and_close_by_rejected(self):
        src,fx,book,ins,rs,ds,routes,ac=self.ctx
        with self.assertRaises(g.Error):g.Route(ac.identity,ins[0].identity,'s','d','close_by','','')
        with self.assertRaises(g.Error):g.replay_book(src,(fx,),f.policy(),ds,rs,ac,(),opt_in=True)
        with self.assertRaises(g.Error):g.Account('account','netting','FIFO','r1')
    def test_native_B_incompatible_excess_missing_reference(self):
        for change in (dict(quantity=D(11)),dict(unit='contracts'),dict(intent='nonexistent')):
            book,fx,src,ins=f.scenario((('fill',dict(quantity='10',price='10')),))
            row=replace(fx.rows[-1],**change);fx=f.b.fixture('bad','synthetic',fx.rows[:-1]+(row,));book=f.b.Book(src,(fx,),f.policy(),opt_in=True)
            rs=f.run(book,fx);self.assertEqual(rs[-1].status,'rejected');self.assertEqual(book.states[0].executed,0)
            p,_=g.replay_book(src,(fx,),f.policy(),tuple(f.b.Delivery(r,r.available_at) for r in fx.rows),rs,account(),(),opt_in=True)
            self.assertFalse(p.deals);self.assertTrue(any(d.code=='B_rejected' for d in p.diagnostics))
    def test_after_filled_preserves_confirmed_facts(self):
        book,fx,src,ins=f.scenario((('fill',dict(quantity='10',price='10')),('fill',dict(quantity='2',price='10'))))
        rs=f.run(book,fx);self.assertEqual(rs[-1].status,'quarantined')
        ac=account();fill=book.states[0].fills[0];route=g.Route(ac.identity,ins[0].identity,fill.source,fill.identity,'net','','confirmed')
        p,_=g.replay_book(src,(fx,),f.policy(),tuple(f.b.Delivery(row,row.available_at) for row in fx.rows),rs,ac,(route,),opt_in=True)
        self.assertEqual(p.positions[0].quantity,10);self.assertEqual(len(p.deals),1);self.assertTrue(any(d.code=='B_quarantine' for d in p.diagnostics))
    def test_duplicate_fill_new_envelope_is_not_a_new_deal(self):
        book,fx,src,ins=f.scenario((('fill',dict(quantity='10',price='10')),))
        extra=replace(fx.rows[-1],event_id='new-envelope',sequence=6)
        fx=f.b.fixture('duplicate-fill','synthetic',fx.rows+(extra,));book=f.b.Book(src,(fx,),f.policy(),opt_in=True);rs=f.run(book,fx)
        self.assertEqual(rs[-1].status,'duplicate_fill');ac=account();fill=book.states[0].fills[0]
        route=g.Route(ac.identity,ins[0].identity,fill.source,fill.identity,'net','','one')
        p,_=g.replay_book(src,(fx,),f.policy(),tuple(f.b.Delivery(row,row.available_at) for row in fx.rows),rs,ac,(route,),opt_in=True)
        self.assertEqual(len(p.deals),1);self.assertEqual(p.positions[0].quantity,10)
    def test_hedge_unknown_position_and_overclose_are_not_inferred(self):
        src,fx,book,ins,rs,ds=fixture([('buy','10',[('10','10')]),('sell','11',[('11','10')])]);ac=account('hedging')
        for position in ('p1','missing'):
            routes=routed(ac,ins,book,[[H('p1')],[H(position,'',(('a','11'),),action='close')]])
            with self.assertRaises(g.Error) as error:g.replay_book(src,(fx,),f.policy(),ds,rs,ac,routes,opt_in=True)
            self.assertIsInstance(error.exception.diagnostic,g.Diagnostic)
    def test_report_rejects_implicit_float_or_quantity_conversion(self):
        report=g.Report.from_projection(self.p)
        with self.assertRaises(g.Error):replace(report,positions=((report.positions[0][0],10.0,g.Ratio(10,1)),))
    def test_uncertain_B_submission_is_inconclusive_without_invented_fills(self):
        book,fx,source,ins=f.scenario((('no_response',dict(reason='external-information-unavailable')),),prefix=f.PREFIX[:3])
        rs=f.run(book,fx);self.assertEqual(rs[-1].status,'applied');self.assertEqual(book.states[0].reconciliation,'required')
        p,_=g.replay_book(source,(fx,),f.policy(),tuple(f.b.Delivery(row,row.available_at) for row in fx.rows),rs,account(),(),opt_in=True)
        self.assertFalse(p.positions);self.assertFalse(p.deals);self.assertTrue(any(d.code=='B_reconciliation_required' for d in p.diagnostics))

if __name__=='__main__':unittest.main()
