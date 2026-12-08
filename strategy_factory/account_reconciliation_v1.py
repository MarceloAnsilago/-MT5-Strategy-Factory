"""G: source-backed order/deal reconciliation; positions are derived DTOs only.

No order execution, prices, corrections or broker facts are generated here.
The persistent successor in reconciled_session_v1 uses the frozen F.3 protocol.
"""
from dataclasses import dataclass,replace
from decimal import Decimal,Context,localcontext
from fractions import Fraction
from . import transactional_checkpoint_v1 as t

a=t.a;b=a.q.b;events=b.events
VERSION='sf-account-reconciliation-1'
ZERO=Decimal(0)

class Error(ValueError):
    def __init__(self,message,code='incompatible_evidence'):
        super().__init__(message)
        self.diagnostic=Diagnostic(code,'G',message)

def ident(value):
    events.identifier(value)
    if len(value)>128:raise Error('bounded identity required')

@dataclass(frozen=True)
class Account:
    name:str
    model:str
    attribution:str
    revision:str
    version:str=VERSION
    def __post_init__(self):
        ident(self.name);ident(self.revision)
        if self.version!=VERSION or self.model not in ('netting','hedging') or self.attribution!='explicit_targets':
            raise Error('explicit netting/hedging and explicit_targets policy required')
    @property
    def identity(self):return a.q.fingerprint(self)

@dataclass(frozen=True)
class Ratio:
    numerator:int
    denominator:int
    def __post_init__(self):
        if type(self.numerator) is not int or type(self.denominator) is not int or self.denominator<=0:
            raise Error('exact positive-denominator rational required')
        f=Fraction(self.numerator,self.denominator)
        if (f.numerator,f.denominator)!=(self.numerator,self.denominator) or max(abs(self.numerator).bit_length(),self.denominator.bit_length())>4096:
            raise Error('canonical bounded rational required')
    @classmethod
    def of(cls,value):
        f=Fraction(value);return cls(f.numerator,f.denominator)
    def fraction(self):return Fraction(self.numerator,self.denominator)

@dataclass(frozen=True)
class Route:
    account:str
    intent:str
    source:str
    deal:str
    action:str
    position:str
    leg:str
    closes:tuple=()
    def __post_init__(self):
        for value in (self.account,self.intent,self.source,self.deal,self.action):ident(value)
        if self.action not in ('net','open','close'):raise Error('Close By and implicit close are unsupported')
        if self.position:ident(self.position)
        if self.leg:ident(self.leg)
        if type(self.closes) is not tuple:raise Error('explicit tuple of close allocations required')
        for key,qty in self.closes:
            ident(key)
            if type(qty) is not Decimal or b.intents.decimal(qty)<=0:raise Error('positive Decimal close allocation required')
        if len({key for key,_ in self.closes})!=len(self.closes):raise Error('duplicate logical close target')
    def wire(self):return tuple(getattr(self,f) for f in ('account','intent','source','deal','action','position','leg','closes'))

@dataclass(frozen=True)
class Leg:
    identity:str
    position:str
    instrument:str
    metadata:str
    strategy:str
    instance:str
    quantity:Decimal
    average:Ratio|None
    opened:Decimal
    closed:Decimal
    orders:tuple

@dataclass(frozen=True)
class Position:
    identity:str
    account:str
    instrument:str
    metadata:str
    unit:str
    quantity:Decimal
    average:Ratio|None
    revision:int

@dataclass(frozen=True)
class Deal:
    source:str
    identity:str
    intent:str
    order:str
    strategy:str
    instance:str
    instrument:str
    metadata:str
    position:str
    leg:str
    side:str
    quantity:Decimal
    price:Decimal
    closed:Decimal
    opened:Decimal
    allocations:tuple
    event:str
    occurrence:str
    sequence:int
    ordinal:int
    evidence:str

@dataclass(frozen=True)
class Order:
    identity:str
    intent:str
    instrument:str
    metadata:str
    strategy:str
    requested:Decimal
    authorized:Decimal
    accepted:Decimal|None
    executed:Decimal
    cancelled:Decimal
    expired:Decimal
    pending:Decimal
    unit:str

@dataclass(frozen=True)
class Diagnostic:
    code:str
    identity:str
    detail:str
    severity:str='inconclusive'

@dataclass(frozen=True)
class Projection:
    version:str
    account:Account
    positions:tuple
    legs:tuple
    deals:tuple
    orders:tuple
    consumed:tuple
    diagnostics:tuple
    evidence_root:str
    revision:int
    @property
    def root(self):return a.q.fingerprint(self)
    def exposure(self,instrument):
        with localcontext(Context(prec=160)):
            selected=[p for p in self.positions if p.instrument==instrument]
            if not selected:raise Error('unknown instrument exposure','missing_reference')
            qs=[p.quantity for p in selected]
            return Exposure(self.account.identity,instrument,selected[0].metadata,selected[0].unit,sum(qs,ZERO),sum((abs(q) for q in qs),ZERO))

@dataclass(frozen=True)
class Exposure:
    account:str
    instrument:str
    metadata:str
    unit:str
    net:Decimal
    gross:Decimal

@dataclass(frozen=True)
class Report:
    account:str
    positions:tuple  # (position identity, signed Decimal quantity, Ratio | None)
    deals:tuple      # source/id, intent/order, instrument/metadata, side, quantity/unit, price, position
    orders:tuple     # (order identity, executed, cancelled, expired, pending)
    legs:tuple       # (leg identity, signed Decimal quantity)
    def __post_init__(self):
        ident(self.account)
        for collection,size in ((self.positions,3),(self.deals,11),(self.orders,5),(self.legs,2)):
            if type(collection) is not tuple or len(collection)>1024 or any(type(row) is not tuple or len(row)!=size for row in collection):raise Error('bounded immutable report rows required')
        for key,quantity,price in self.positions:
            ident(key)
            if type(quantity) is not Decimal or (price is not None and type(price) is not Ratio):raise Error('explicit Decimal quantity and exact price ratio required')
            b.intents.decimal(quantity)
        for row in self.deals:
            for index in (0,1,2,3,4,5,6,8,10):ident(row[index])
            if row[6] not in ('buy','sell'):raise Error('reported deal direction must be explicit')
            for quantity in (row[7],row[9]):
                if type(quantity) is not Decimal or b.intents.decimal(quantity)<=0:raise Error('positive Decimal reported deal quantity/price required')
        for row in self.orders:
            ident(row[0])
            for quantity in row[1:]:
                if type(quantity) is not Decimal or b.intents.decimal(quantity)<0:raise Error('nonnegative Decimal order quantities required')
        for key,quantity in self.legs:
            ident(key)
            if type(quantity) is not Decimal:raise Error('explicit Decimal logical quantity required')
            b.intents.decimal(quantity)
    def wire(self):
        return (self.account,tuple((key,q,None if p is None else (p.numerator,p.denominator)) for key,q,p in self.positions),self.deals,self.orders,self.legs)
    @classmethod
    def from_projection(cls,p):
        return cls(p.account.identity,tuple((x.identity,x.quantity,x.average) for x in p.positions),
                   tuple((x.source,x.identity,x.intent,x.order,x.instrument,x.metadata,x.side,x.quantity,next(o.unit for o in p.orders if o.identity==x.order),x.price,x.position) for x in p.deals),
                   tuple((x.identity,x.executed,x.cancelled,x.expired,x.pending) for x in p.orders),
                   tuple((x.identity,x.quantity) for x in p.legs))
    @classmethod
    def from_wire(cls,wire):
        account,positions,deals,orders,legs=wire
        return cls(account,tuple((key,q,None if avg is None else Ratio(*avg)) for key,q,avg in positions),deals,orders,legs)

def position_id(account,metadata,label=''):
    if account.model=='netting':
        if label:raise Error('netting cannot invent physical position labels')
        label='net'
    elif not label:raise Error('hedging requires an unambiguous position label')
    return a.q.fingerprint((VERSION,account.identity,metadata.instrument,metadata.identity,label))

def leg_id(account,metadata,position,label):
    ident(label);return a.q.fingerprint((VERSION,'leg',account.identity,metadata.identity,position,label))

def average(old,old_qty,price,added):
    if not old_qty:return Ratio.of(price)
    return Ratio.of((old.fraction()*Fraction(old_qty)+Fraction(price)*Fraction(added))/Fraction(old_qty+added))

def charge_projection(meter,value):
    raw=a.z.canonical(events.plain(value))
    # Each deal has both a consumed-ID row and an explicit routing policy row.
    count=len(value.positions)+len(value.legs)+2*len(value.deals)+len(value.orders)+len(value.consumed)+len(value.diagnostics)+8
    # Current/candidate coexist with causal-event, routing, consumed-ID, order,
    # position and leg lookup tables. These are reservations, not copied engines.
    index_slots=3*len(value.deals)+2*len(value.orders)+2*len(value.legs)+len(value.positions)
    meter.hot+=2*len(raw)+64*index_slots
    meter.metadata_records+=2*count+index_slots;meter.history_records+=count
    meter.archive_references+=sum(12+len(x.allocations) for x in value.deals)+sum(len(x.orders)+4 for x in value.legs)+4*len(value.orders)+3*len(value.positions)
    meter.io(len(raw),'G_projection_and_relationships');meter._check()

def _project(account,intentions,states,audits,routes,meter,*,prior=None,statuses=()):
    """Private reducer: inputs must come from source-backed B or F certificates."""
    account.__post_init__()
    if len(routes)>128:raise Error('bounded explicit routing schedule required')
    by_intent={i.identity:i for i in intentions};by_state={s.intent:s for s in states}
    if len(by_state)!=len(states) or len(by_intent)!=len(intentions):raise Error('divergent order identity')
    metadata={};orders=[];positions={};legs={};deals=[];consumed=[];diagnostics=[]
    route_map={}
    for route in routes:
        if type(route) is not Route:raise Error('typed explicit deal routing required')
        route.__post_init__();key=(route.source,route.deal)
        if key in route_map:raise Error('duplicate/divergent deal routing identity')
        if route.account!=account.identity:raise Error('account aggregation forbidden')
        route_map[key]=route
    for state in states:
        i=by_intent.get(state.intent)
        if i is None:raise Error('order references nonexistent intention')
        md=i.metadata
        if md.instrument in metadata and metadata[md.instrument]!=md:raise Error('incompatible instrument metadata/revision')
        metadata[md.instrument]=md
        if state.reconciliation!='clear':diagnostics.append(Diagnostic('B_reconciliation_required',state.local_order,state.reason or 'B requires external reconciliation'))
        cap=state.accepted if state.accepted is not None else state.authorized
        with localcontext(Context(prec=160)):
            if any(q<0 for q in (state.executed,state.cancelled,state.expired,state.remaining)) or state.executed+state.cancelled+state.expired+state.remaining!=cap or sum((f.quantity for f in state.fills),ZERO)!=state.executed:
                raise Error('B order/deal quantity conservation mismatch')
        orders.append(Order(state.local_order,state.intent,i.instrument,md.identity,i.consumer.strategy,state.requested,state.authorized,state.accepted,state.executed,state.cancelled,state.expired,state.remaining,md.quantity_unit))
    seen_events=set();seen_deals={};used_routes=set()
    with localcontext(Context(prec=160)):
        for ordinal,audit in enumerate(audits):
            event=audit.event;event_key=(event.source,event.event_id)
            if event_key in seen_events:raise Error('reordered/duplicated confirmed audit identity')
            seen_events.add(event_key)
            meter.io(len(a.z.canonical(events.plain(audit))),'G_causal_audit_and_identity')
            if audit.disposition!='applied':
                diagnostics.append(Diagnostic('B_quarantine',event.event_id,audit.reason));continue
            if event.kind!='fill':continue
            i=by_intent.get(event.intent);state=by_state.get(event.intent)
            if i is None or state is None:raise Error('fill references nonexistent intention/order')
            fill=next((f for f in state.fills if (f.source,f.identity,f.event_id)==(event.source,event.fill_id,event.event_id)),None)
            if fill is None:raise Error('admitted deal absent from B state')
            if (event.local_order,event.instrument,event.metadata,event.strategy,event.instance,event.unit)!=(state.local_order,i.instrument,i.metadata.identity,i.consumer.strategy,i.consumer.instance,i.metadata.quantity_unit):raise Error('incompatible deal identity/instrument/unit')
            key=(fill.source,fill.identity);proof=a.q.fingerprint((i.identity,fill))
            if key in seen_deals:raise Error('duplicate admitted deal')
            seen_deals[key]=proof;consumed.append((key,proof))
            route=route_map.get(key)
            if route is None or route.intent!=i.identity:raise Error('missing/foreign explicit deal assignment')
            used_routes.add(key);md=i.metadata
            if account.model=='netting':
                if route.action!='net':raise Error('netting requires explicit net action')
                pid=position_id(account,md)
                if route.position and route.position!=pid:raise Error('incompatible netting physical position')
            else:
                pid=route.position
                if not pid:raise Error('hedging close/open position identity required')
                ident(pid)
                if route.action not in ('open','close'):raise Error('hedging requires explicit open or close')
            pos=positions.get(pid,Position(pid,account.identity,i.instrument,md.identity,md.quantity_unit,ZERO,None,0))
            if (pos.account,pos.instrument,pos.metadata)!=(account.identity,i.instrument,md.identity):raise Error('position from incompatible account/instrument')
            signed=fill.quantity if i.side=='buy' else -fill.quantity
            if account.model=='hedging':
                if route.action=='close':
                    if not pos.quantity or pos.quantity*signed>=0 or fill.quantity>abs(pos.quantity):raise Error('hedging close target/direction/quantity mismatch')
                    closed=fill.quantity;opened=ZERO
                else:
                    if pos.quantity and pos.quantity*signed<0:raise Error('hedging open cannot close another direction')
                    if pid in positions and not pos.quantity:raise Error('closed hedge identity cannot be silently reopened')
                    closed=ZERO;opened=fill.quantity
            else:
                closed=min(abs(pos.quantity),fill.quantity) if pos.quantity*signed<0 else ZERO
                opened=fill.quantity-closed
            if sum((qty for _,qty in route.closes),ZERO)!=closed:raise Error('explicit close allocation must equal closed quantity; no FIFO/LIFO inference')
            for lid,qty in route.closes:
                leg=legs.get(lid)
                if leg is None or leg.position!=pid or leg.quantity*signed>=0 or qty>abs(leg.quantity):raise Error('nonexistent/incompatible logical close target')
                remain=abs(leg.quantity)-qty
                legs[lid]=replace(leg,quantity=remain if leg.quantity>0 else -remain,average=leg.average if remain else None,closed=leg.closed+qty)
            lid=''
            if opened:
                if not route.leg:raise Error('new quantity requires explicit logical leg')
                lid=leg_id(account,md,pid,route.leg);leg=legs.get(lid)
                if leg is None:leg=Leg(lid,pid,i.instrument,md.identity,i.consumer.strategy,i.consumer.instance,ZERO,None,ZERO,ZERO,())
                if (leg.strategy,leg.instance)!=(i.consumer.strategy,i.consumer.instance) or leg.quantity*signed<0 or (leg.opened and not leg.quantity):raise Error('logical leg identity/strategy/direction reused')
                avg=average(leg.average,abs(leg.quantity),fill.price,opened)
                legs[lid]=replace(leg,quantity=leg.quantity+(opened if signed>0 else -opened),average=avg,opened=leg.opened+opened,orders=tuple(dict.fromkeys(leg.orders+(state.local_order,))))
            elif route.leg:raise Error('close-only deal cannot invent an opening leg')
            new_qty=pos.quantity+signed
            if not new_qty:new_avg=None
            elif not pos.quantity or pos.quantity*new_qty<0:new_avg=Ratio.of(fill.price)
            elif opened:new_avg=average(pos.average,abs(pos.quantity),fill.price,opened)
            else:new_avg=pos.average
            positions[pid]=replace(pos,quantity=new_qty,average=new_avg,revision=pos.revision+1)
            deals.append(Deal(fill.source,fill.identity,i.identity,state.local_order,i.consumer.strategy,i.consumer.instance,i.instrument,md.identity,pid,lid,i.side,fill.quantity,fill.price,closed,opened,route.closes,event.event_id,fill.occurred_at,event.sequence,ordinal,fill.evidence))
        if len(seen_deals)!=sum(len(s.fills) for s in states):raise Error('missing admitted B deal in causal audit stream')
        if set(route_map)!=used_routes:raise Error('unresolved/nonexistent deal assignment')
        for pid,p in positions.items():
            if sum((leg.quantity for leg in legs.values() if leg.position==pid),ZERO)!=p.quantity:raise Error('position/logical-leg quantity mismatch')
            if (p.average is None)!=(p.quantity==0):raise Error('position average/quantity mismatch')
        for leg in legs.values():
            if leg.opened-leg.closed!=abs(leg.quantity) or min(leg.opened,leg.closed)<0 or (leg.average is None)!=(leg.quantity==0):raise Error('logical leg open/close conservation mismatch')
        for instrument,md in metadata.items():
            signed_total=sum((d.quantity if d.side=='buy' else -d.quantity for d in deals if d.instrument==instrument and d.metadata==md.identity),ZERO)
            if sum((p.quantity for p in positions.values() if p.instrument==instrument and p.metadata==md.identity),ZERO)!=signed_total:raise Error('deal/position signed conservation mismatch')
    for status,reason,event_id in statuses:
        if status in ('duplicate','duplicate_fill'):diagnostics.append(Diagnostic('duplicate_deal_or_event',event_id,reason,'info'))
        elif status in ('rejected','blocked'):diagnostics.append(Diagnostic('B_'+status,event_id,reason))
    result=Projection(VERSION,account,tuple(positions.values()),tuple(legs.values()),tuple(deals),tuple(orders),tuple(consumed),tuple(diagnostics),a.q.fingerprint(tuple(audit.identity for audit in audits)),len(audits))
    if prior is not None:
        if prior.account!=account or result.deals[:len(prior.deals)]!=prior.deals or result.consumed[:len(prior.consumed)]!=prior.consumed:raise Error('confirmed reconciliation prefix changed')
    charge_projection(meter,result);return result

def compare(projection,reported,meter=None):
    if type(reported) is not Report:raise Error('typed complete reconciliation report required')
    if meter is not None:
        size=len(a.z.canonical(events.plain(reported)))+len(a.z.canonical(events.plain(projection)))
        rows=len(reported.positions)+len(reported.deals)+len(reported.orders)+len(reported.legs)
        meter.hot+=size+64*rows;meter.metadata_records+=2*rows;meter.archive_references+=2*rows
        meter.io(size,'G_report_comparison_and_root');meter._check()
    expected=Report.from_projection(projection);diagnostics=[]
    root=projection.root
    if reported.account!=expected.account:return (Diagnostic('account_mismatch',reported.account,'report belongs to another account'),)
    for code,actual,want in (('position_mismatch',reported.positions,expected.positions),('deal_mismatch',reported.deals,expected.deals),('order_quantity_mismatch',reported.orders,expected.orders),('logical_leg_mismatch',reported.legs,expected.legs)):
        if type(actual) is not tuple:raise Error('immutable reported collections required')
        keys=[row[:2] if code=='deal_mismatch' else row[:1] for row in actual]
        if len(keys)!=len(set(keys)):diagnostics.append(Diagnostic('duplicate_'+code,root,'duplicate reported identity'))
        if actual!=want:diagnostics.append(Diagnostic(code,root,'reported content/order differs from confirmed source-backed projection'))
        if code=='deal_mismatch':
            expected_deals={row[:2]:row for row in want};actual_deals={row[:2]:row for row in actual}
            for key in sorted(expected_deals.keys()-actual_deals.keys()):diagnostics.append(Diagnostic('missing_deal',a.q.fingerprint(key),'confirmed deal absent from report'))
            for key in sorted(actual_deals.keys()-expected_deals.keys()):diagnostics.append(Diagnostic('unknown_deal',a.q.fingerprint(key),'reported deal has no admitted B evidence'))
            for key in sorted(actual_deals.keys()&expected_deals.keys()):
                if actual_deals[key]!=expected_deals[key]:diagnostics.append(Diagnostic('incompatible_deal',a.q.fingerprint(key),'deal content/quantity/unit/price/reference differs from B evidence'))
    return tuple(diagnostics)

def replay_book(source,fixtures,policy,deliveries,expected,account,routes,*,opt_in=False):
    """Independent B reconstruction, never accepts a caller's Fill as authority."""
    if opt_in is not True or type(deliveries) is not tuple or len(deliveries)>128:raise Error('bounded explicit B replay required')
    meter=a.Meter(a.v.profiles.BALANCED,4000000,0,0,0,lane='audit',combined_remaining=584000000)
    book=b.Book(source,fixtures,policy,opt_in=True);used=0
    meter.engine(book.creation_cost,'G_B_source',len(book.states));used+=dict(book.creation_cost)['work']
    results=[]
    for delivery in deliveries:
        book._limits=(256,min(2000000-used,meter.limit-meter.work),100000,1048576)
        if book._limits[1]<1:raise Error('native B cumulative replay budget')
        result=book.apply(delivery.event,at=delivery.at);results.append(result)
        meter.engine(result.cost,'G_B_independent_replay',len(book.states));used+=dict(result.cost).get('work',0)
        if result.status=='blocked':raise Error('B replay blocked: '+result.reason)
    if tuple(replace(r,cost=()) for r in results)!=tuple(replace(r,cost=()) for r in expected):raise Error('independent B result mismatch')
    projected=_project(account,book.intentions,book.states,book.audits,routes,meter,statuses=tuple((r.status,r.reason,d.event.event_id) for r,d in zip(results,deliveries)))
    return projected,meter.report()
