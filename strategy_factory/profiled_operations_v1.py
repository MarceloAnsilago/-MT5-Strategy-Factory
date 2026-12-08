"""Opt-in E.4 facade. Delegates all operational/financial behavior to E.2/E.1/D.1/B.

The private owner versions budget propagation and the profile-bound evidence seal.
The public facade owns cumulative operation/verification ledgers. No checkpoints,
persistence, global mutation, new financial transitions or arbitrary limit API.
"""
from dataclasses import dataclass, replace
from copy import deepcopy
from types import MethodType
from time import perf_counter
from . import order_controls_v1 as controls
from . import resource_profiles_v1 as profiles
from .resource_safety_v1 import safety

e, n, d, c, b, events = controls.evidence, controls.n, controls.d, controls.c, controls.b, controls.events
VERSION = profiles.FACADE


def _bridge_validate(book):
    profile=profiles.admit(book._resource_profile)
    if len(book._limits)!=4 or any(type(v) is not int or not 1<=v<=m for v,m in zip(book._limits,profile.limits[:4])):
        raise ValueError('profile bridge quota exceeded')


def _bridge_budget(book):
    _bridge_validate(book)
    return events.Budget(0,book._limits[1],book._limits[2],book._limits[3])


def _bridge_records(head,fixture,extensions):
    return (len(head.states)+1+len(fixture.rows)+2*len(head.audits)
            +sum(len(s.fills) for s in head.states)+len(extensions)
            +sum(len(x.fixture.rows) for x in extensions))


class _Owner(controls.Model):
    def __init__(self, source, profile, market=False):
        self._resource_profile=profile
        self._market=market
        self._profile_hash=profile.canonical_hash
        self._remaining=profile.limits[4]
        self._constructing=True
        self._budgets=[]
        # Historical constructor defaults deliberately constrain A/source admission.
        if market:
            e.MarketModel.__init__(self,source,opt_in=True)
        else:
            super().__init__(source,opt_in=True)
        self._constructing=False
        self._limits=profile.limits[:4]

    def _budget(self):
        profile=profiles.admit(self._resource_profile)
        if profile.canonical_hash!=self._profile_hash:
            raise ValueError('profile changed during experiment')
        expected=(256,2000000,100000,1048576) if self._constructing else profile.limits[:4]
        if self._limits!=expected:
            raise ValueError('owner resource limits changed')
        budget=events.Budget(0,min(expected[1],max(0,self._remaining)),expected[2],expected[3])
        self._budgets.append(budget)
        payload=(VERSION,profile,self._profile_hash,self.reference,self._market)
        c._charge(budget,(payload,events.digest(events.plain(payload))))
        # Two bounded control envelopes (admission + telemetry + ledger) coexist.
        # Same 256+ceil(bytes/16), 64+ceil(bytes/512) coefficients as E.1.
        if not self._constructing:
            budget.charge(2*(256+8192//16),2*(64+8192//512),2*8192)
        return budget

    def _integrity(self,budget,head):
        original=super()._integrity(budget,head)
        return e.stream((VERSION,self._profile_hash,original),budget)[0]

    def _resident(self,budget,head):
        before=(budget.work,budget.entries,budget.bytes,budget.references)
        super()._resident(budget,head)
        after=(budget.work,budget.entries,budget.bytes,budget.references)
        phase='current' if head is self._head else 'candidate'
        rows=getattr(budget,'residency',[])
        rows.append((phase,self._record_count(head),tuple(y-x for x,y in zip(before,after))))
        budget.residency=rows

    def _extend(self,prior,extension,budget):
        # Reserve old owner and the prepared private B candidate independently.
        old_rows=() if prior is None else prior._fixtures[0].rows
        head=b._Head(self._initial) if prior is None else prior._head
        extensions=() if prior is None else prior.extensions
        count=(len(head.states)+1+len(extension.fixture.rows)+2*len(head.audits)
               +sum(len(s.fills) for s in head.states)+len(extensions)+1
               +sum(len(x.fixture.rows) for x in extensions)+len(extension.fixture.rows)-len(old_rows))
        budget.required_records=max(getattr(budget,'required_records',0),self._record_count(self._head)+count)
        book=super()._extend(prior,extension,budget)
        # Exact E.1 Bridge type is an integrity invariant; bind only resource hooks.
        book._resource_profile=self._resource_profile
        book._validate_limits=MethodType(_bridge_validate,book)
        book._budget=MethodType(_bridge_budget,book)
        return book


class _MarketOwner(_Owner, e.MarketModel):
    run=c.Model.run
    _bridge=n.MarketModel._bridge


@dataclass(frozen=True)
class Admission:
    version: str
    profile: profiles.Profile
    profile_hash: str
    reference: object
    market: bool
    canonical_hash: str


class Model:
    def __init__(self,source,*,profile=profiles.REFERENCE,opt_in=False,market=False):
        if opt_in is not True or type(market) is not bool:
            raise ValueError('explicit profiled facade opt-in required')
        profile=profiles.admit(profile)
        self._started=perf_counter()
        sample=safety(self._started)
        self._owner=(_MarketOwner if market else _Owner)(source,profile,market)
        payload=(VERSION,profile,profile.canonical_hash,self._owner.reference,market)
        self._admission=Admission(*payload,events.digest(events.plain(payload)))
        self._admission_hash=self._admission.canonical_hash
        self._work=dict(self._owner.creation_cost)['work']
        self._verification_work=0
        self._telemetry=[]
        self._sample=sample
        self._owner._remaining=profile.limits[4]-self._work
        self._anchor=(self._owner._head,self._owner._seal)

    @property
    def admission(self): return self._admission
    @property
    def profile(self): return self._admission.profile
    @property
    def states(self): return self._owner.states
    @property
    def pools(self): return self._owner.pools
    @property
    def orders(self): return self._owner.orders
    @property
    def intentions(self): return self._owner.intentions
    @property
    def creation_cost(self): return self._owner.creation_cost
    @property
    def cumulative_work(self): return self._work
    @property
    def verification_work(self): return self._verification_work
    @property
    def telemetry(self): return deepcopy(tuple(self._telemetry))

    def _validate(self):
        a=self._admission
        profile=profiles.admit(a.profile)
        payload=(a.version,profile,a.profile_hash,a.reference,a.market)
        if (a.version!=VERSION or a.profile_hash!=profile.canonical_hash or
            events.digest(events.plain(payload))!=self._admission_hash or a.canonical_hash!=self._admission_hash or
            self._owner.reference!=a.reference or self._owner._resource_profile!=profile or
            self._owner._profile_hash!=a.profile_hash or self._owner._limits!=profile.limits[:4]):
            raise ValueError('experiment admission identity/profile changed')
        if self._owner._head is not self._anchor[0] or self._owner._seal!=self._anchor[1]:
            raise ValueError('unpublished head substitution')

    def _execute(self,command,tape,kind):
        self._validate()
        owner=self._owner
        prior=(owner._head,owner._seal)
        start=perf_counter()
        owner._budgets=[]
        owner._remaining=self.profile.limits[4]-self._work
        try:
            self._sample=safety(self._started)
            if owner._remaining<=0:
                raise events.EvaluationLimitError('experiment cumulative work')
            result=getattr(owner,kind)(command,tape)
            # Post-operation physical checkpoint is still before facade publication.
            self._sample=safety(self._started)
        except (RuntimeError,events.EvaluationLimitError) as exc:
            owner._head,owner._seal=prior
            result=d.Result('blocked',str(exc),cost=c._cost(owner._budgets[-1] if owner._budgets else None))
        except Exception:
            owner._head,owner._seal=prior
            raise
        finally:
            # Debit actual attempted work even when rejected, blocked or exceptional.
            cost=dict(work=0,entries=0,evidence_bytes=0,evidence_references=0)
            cost.update(c._cost(owner._budgets[-1] if owner._budgets else None))
            self._work+=cost['work']
            owner._remaining=max(0,self.profile.limits[4]-self._work)
        if result.status in ('blocked','rejected'):
            owner._head,owner._seal=prior
        result=replace(result,cost=tuple(sorted(cost.items())))
        self._anchor=(owner._head,owner._seal)
        budget=owner._budgets[-1] if owner._budgets else None
        resource=('experiment_work' if result.status=='blocked' and self._work>=self.profile.limits[4]
                  else result.reason if result.status=='blocked' else None)
        required_records=max(getattr(budget,'required_records',0),owner._record_count(owner._head))
        if owner._head is not prior[0]:
            required_records=max(required_records,owner._record_count(prior[0])+max(
                (_bridge_records(book._head,book._fixtures[0],book.extensions) for _,book in owner._head.lifecycle_books),default=0))
        row=dict(status=result.status,limiting_resource=resource,operation_cost=cost,
                 cumulative_work=self._work,seconds=perf_counter()-start,
                 residency=tuple(getattr(budget,'residency',())),
                 progressive_scratch=getattr(budget,'operational_scratch',0),
                 B_sequential_peak=getattr(budget,'bridge_peak',0),
                 serialized_traffic=getattr(budget,'serialized_traffic',0),
                 retained_operations=len(owner._head.records),required_records=required_records,
                 current_records=owner._record_count(prior[0]),candidate_records=owner._record_count(owner._head),
                 evidence_references=cost['evidence_references'],
                 profile_hash=self.admission.profile_hash,head_preserved=owner._head is prior[0],
                 margins=dict(records=self.profile.limits[0]-required_records,
                              references=4096-cost['evidence_references'],work=self.profile.limits[1]-cost['work'],entries=self.profile.limits[2]-cost['entries'],
                              bytes=self.profile.limits[3]-cost['evidence_bytes'],
                              cumulative_work=self.profile.limits[4]-self._work),physical=self._sample)
        if len(events.encoded(events.plain((self.admission,row))))>8192:
            owner._head,owner._seal=prior
            self._anchor=prior
            raise events.EvaluationLimitError('telemetry envelope bytes')
        self._telemetry[:]=[row]
        return result

    def admit(self,command,tape): return self._execute(command,tape,'admit')
    def evaluate(self,command,tape): return self._execute(command,tape,'evaluate')
    def control(self,command,tape): return self._execute(command,tape,'control')
    def run(self,command,tape):
        if not self.admission.market: raise ValueError('market facade selection required')
        return self._execute(command,tape,'run')

    def verify(self,segment=None):
        """Full retained evidence audit; independently charged, never O(delta)."""
        self._validate()
        owner=self._owner
        owner._remaining=self.profile.limits[4]-self._verification_work
        owner._budgets=[]
        try:
            safety(self._started)
            budget=owner._budget()
            owner._resident(budget,owner._head)
            if owner._integrity(budget,owner._head)!=owner._seal:
                raise ValueError('profiled retained evidence mismatch')
            segments=owner.segments(budget)
            if segment is not None:
                if segment not in segments: raise ValueError('altered evidence reference')
                result=owner.resolve(segment,budget)
            else: result=segments
            safety(self._started)
            return result
        finally:
            self._verification_work+=sum(x.work for x in owner._budgets)
            owner._remaining=max(0,self.profile.limits[4]-self._work)


def apply(model,command,tape):
    return model.run(command,tape) if model.admission.market else model.control(command,tape) if type(command) is controls.Command else model.admit(command,tape) if type(command) is d.Admission else model.evaluate(command,tape)


def replay(source,operations,*,expected,admission,opt_in=False):
    if opt_in is not True or type(admission) is not Admission or type(operations) is not tuple or len(operations)>128:
        raise ValueError('bounded profiled replay and original admission required')
    model=Model(source,profile=admission.profile,opt_in=True,market=admission.market)
    if model.admission!=admission: raise ValueError('replay admission identity mismatch')
    results=[]
    for command,tape in operations:
        result=apply(model,command,tape);results.append(result)
        if result.status in ('blocked','rejected'):
            return dict(verified=False,reason=result.reason,work=model.cumulative_work)
    segments=model.verify()
    return dict(verified=tuple(replace(x,cost=()) for x in results)==tuple(replace(x,cost=()) for x in expected),
                work=model.cumulative_work,verification_work=model.verification_work,
                states=model.states,pools=model.pools,segments=segments,admission=model.admission)
