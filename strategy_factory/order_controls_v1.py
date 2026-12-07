"""Experimental E.2 control commands. All financial evolution belongs to B.

This partial version deliberately exposes only the audited B control vocabulary;
it is not an implementation claim for amendments or the whole E authorization.
"""
from dataclasses import dataclass, replace
from . import operational_evidence_v1 as evidence

n, d, c, b, events = evidence.n, evidence.d, evidence.c, evidence.b, evidence.events
VERSION = 'sf-order-controls-1'
KINDS = ('propose_cancel', 'cancel_started', 'cancel_confirmed', 'cancel_rejected', 'unknown', 'expired')


@dataclass(frozen=True)
class Command:
    key: str
    targets: tuple
    kind: str
    occurred_at: str
    available_at: str
    sequence: int
    sequence_domain: str
    expected_states: tuple
    reason: str
    evidence: tuple
    version: str = VERSION


class Model(evidence.Model):
    def control(self, command, tape):
        budget = self._budget()
        try:
            self._resident(budget,self._head)
            if self._integrity(budget,self._head) != self._seal:
                raise ValueError('retained control integrity mismatch')
            if type(command) is not Command or command.version != VERSION:
                raise ValueError('versioned control command required')
            events.identifier(command.key)
            events.identifier(command.reason)
            events.identifier(command.sequence_domain)
            if command.kind not in KINDS or type(command.evidence) is not tuple or not 1<=len(command.evidence)<=16:
                raise ValueError('explicit control kind and evidence required')
            for proof in command.evidence:
                events.identifier(proof)
            if (type(command.targets) is not tuple or not 1<=len(command.targets)<=4 or
                    len(set(command.targets))!=len(command.targets) or
                    type(command.expected_states) is not tuple or len(command.expected_states)!=len(command.targets)):
                raise ValueError('bounded unique control targets and states required')
            if type(command.sequence) is not int or not 0<=command.sequence<=100000:
                raise ValueError('explicit bounded causal sequence required')
            occurred=d.memory.stamp(command.occurred_at)
            at=d.memory.stamp(command.available_at)
            if occurred>at:
                raise ValueError('control unavailable at occurrence')
            rows,prefix=self._check_tape(tape,at,budget)
            previous=next((r for r in self._head.records if r.command.key==command.key),None)
            if previous:
                if previous.command!=command or previous.prefix!=prefix:
                    raise ValueError('control identity reused with divergent content')
                return replace(previous.result,status='idempotent',cost=c._cost(budget))
            self._causal_control(command,rows,at,tape)
            c._charge(budget,(command,tape.prefix(at)))
            context=self._context(budget)
            execution=events.digest((VERSION,events.plain(command),prefix,context))
            states={s.intent:s for s in self.states}
            for identity,expected in zip(command.targets,command.expected_states):
                if identity not in states or states[identity].identity!=expected:
                    raise ValueError('stale or foreign control state')
            books,emitted,roots=[],[],[]
            for owners,prior in self._head.lifecycle_books:
                new_rows=[]
                for identity in command.targets:
                    if identity not in owners:
                        continue
                    state=states[identity]
                    if state.execution in b.TERMINAL:
                        raise ValueError('control targets terminal order')
                    intent=next(i for i in self.intentions if i.identity==identity)
                    order=next(o for o in self.orders if o.intent==identity)
                    quantity=state.remaining if command.kind in ('cancel_confirmed','expired') else None
                    event=self._event(intent,order,command.kind,state.last_sequence+1,at,execution,
                        quantity=quantity,reason=command.reason)
                    if command.kind=='propose_cancel':
                        request='local:'+events.digest((VERSION,execution,identity,'cancel-request'))
                        attempt='local:'+events.digest((VERSION,execution,identity,'cancel-attempt'))
                    elif command.kind in ('cancel_started','cancel_confirmed','cancel_rejected','unknown'):
                        request,attempt=state.cancel_request,state.cancel_attempt
                        if request is None:
                            raise ValueError('cancellation response without identified request')
                    else:
                        request,attempt=state.request,state.attempt
                    new_rows.append(replace(event,request=request,attempt=attempt,occurred_at=occurred))
                if new_rows:
                    book,new,root=self._bridge_pending(owners,prior,new_rows,execution,budget)
                    books.append((owners,book));emitted.extend(new);roots.append(root)
                else:
                    books.append((owners,prior))
            # State identity is the revision guard; command records preserve the
            # previous guard and result, not a second financial state machine.
            result_states=tuple(next(book.state(i.identity) for ids,book in books if i.identity in ids)
                for i in self.intentions if any(i.identity in ids for ids,_ in books))
            terminal={s.intent for s in result_states if s.execution in b.TERMINAL or s.reconciliation!='clear'}
            orders=tuple(replace(o,attempted=True) if o.intent in terminal else o for o in self.orders)
            result=d.Result('controlled',command.kind,execution,context,events=tuple(emitted),
                states=result_states,bridge_roots=tuple(roots),producer=VERSION)
            return self._commit(command,prefix,at,result,orders,self.pools,tuple(books),budget)
        except c._Outcome as exc:
            return d.Result(exc.status,exc.reason,cost=c._cost(budget),producer=VERSION)
        except events.EvaluationLimitError as exc:
            return d.Result('blocked',str(exc),cost=c._cost(budget),producer=VERSION)
        except (ValueError,TypeError,KeyError,AttributeError,d.memory.DecimalException) as exc:
            return d.Result('rejected',str(exc),cost=c._cost(budget),producer=VERSION)
        finally:
            self.last_cost=dict(c._cost(budget))

    def _causal_control(self,command,rows,at,tape):
        if self._head.watermark:
            if at<self._head.watermark:
                raise ValueError('control delivery moved backwards')
            if events.digest(events.plain(tape.prefix(self._head.watermark)))!=self._head.prefix:
                raise ValueError('control changed historical quote prefix')
            if at==self._head.watermark:
                prior=self._head.records[-1].command
                if type(prior) in (Command,d.Admission):
                    sequence,domain=prior.sequence,prior.sequence_domain
                else:
                    quote=self._head.records[-1].result.observation
                    sequence,domain=(quote.sequence,quote.sequence_domain) if quote else (None,None)
                if domain!=command.sequence_domain or sequence is None or command.sequence<=sequence:
                    raise c._Outcome('blocked','simultaneous control lacks causal order')

    def _evaluate(self,command,rows,prefix,at,context,execution,budget):
        prior=self._head.records[-1].command if self._head.records else None
        if type(prior) is Command and at==self._head.watermark:
            quote=next((row for row in rows if row.observation_id==command.observation_id),None)
            if quote is None or quote.sequence_domain!=prior.sequence_domain or quote.sequence is None or quote.sequence<=prior.sequence:
                raise c._Outcome('blocked','simultaneous quote/control lacks causal order')
        return super()._evaluate(command,rows,prefix,at,context,execution,budget)


def replay(source,operations,*,expected,opt_in=False,**limits):
    if opt_in is not True or type(operations) is not tuple or len(operations)>32:
        raise ValueError('explicit bounded control replay required')
    model=Model(source,opt_in=True,**limits)
    maximum=limits.get('max_work',2000000)
    used=dict(model.creation_cost)['work']
    results=[]
    for command,tape in operations:
        if used>=maximum:
            return dict(verified=False,reason='cumulative control replay capacity',work=used)
        model._limits=(model._limits[0],maximum-used,model._limits[2],model._limits[3])
        result=model.control(command,tape) if type(command) is Command else model.admit(command,tape) if type(command) is d.Admission else model.evaluate(command,tape)
        results.append(result);used+=dict(result.cost)['work']
        if result.status=='blocked':
            return dict(verified=False,reason=result.reason,work=used,results=tuple(results))
    return dict(verified=tuple(replace(r,cost=()) for r in results)==tuple(replace(r,cost=()) for r in expected),
        work=used,results=tuple(results),states=model.states,pools=model.pools)
