"""Disposable F-only numeric experiments. No imports by strategy_factory/runtime."""
from collections import deque
from decimal import Decimal,localcontext,Context
from hashlib import sha256
import json

def sma(values,period,precision=128):
    window=deque();total=Decimal(0);blocked=False
    for value in values:
        if value is None:blocked=True
        if blocked:yield None;continue
        with localcontext(Context(prec=precision)):
            value=Decimal(value);window.append(value);total+=value
            if len(window)>period:total-=window.popleft()
            if len(window)<period:result=None
            else:
                with localcontext(Context(prec=34)):result=+(total/period)
        yield result

class EMA:
    """Mathematical state only; same seed and operation order as approved EMA."""
    def __init__(self,period):
        self.period=period;self.seed=[];self.average=None;self.count=0;self.blocked=False;self.prefix=''
    def update(self,value):
        self.count+=1;self.prefix=sha256((self.prefix+'|'+str(value)).encode()).hexdigest()
        if value is None:self.blocked=True
        if self.blocked:return None
        value=Decimal(value)
        with localcontext(Context(prec=34)):
            if self.average is None:
                self.seed.append(value)
                if len(self.seed)<self.period:return None
                self.average=sum(self.seed)/self.period;self.seed=[]
            else:self.average+=Decimal(2)/(self.period+1)*(value-self.average)
            return self.average
    def checkpoint(self):
        return dict(period=self.period,seed=list(map(str,self.seed)),average=None if self.average is None else str(self.average),count=self.count,blocked=self.blocked,prefix=self.prefix)
    @classmethod
    def restore(cls,state):
        obj=cls(state['period']);obj.seed=list(map(Decimal,state['seed']));obj.average=None if state['average'] is None else Decimal(state['average']);obj.count=state['count'];obj.blocked=state['blocked'];obj.prefix=state['prefix'];return obj

def ema(values,period):
    state=EMA(period)
    for value in values:yield state.update(value)

def extremes(values,period):
    high=deque();low=deque();blocked=False
    for index,value in enumerate(values):
        if value is None:blocked=True
        if blocked:yield None;continue
        while high and high[0][0]<=index-period:high.popleft()
        while low and low[0][0]<=index-period:low.popleft()
        while high and high[-1][1]<=value:high.pop()
        while low and low[-1][1]>=value:low.pop()
        high.append((index,value));low.append((index,value))
        yield None if index<period-1 else (high[0][1],low[0][1])

def boolean_counts(values,period):
    window=deque();count=0;blocked=False
    for value in values:
        if value is None:blocked=True
        if blocked:yield None;continue
        window.append(value);count+=int(value)
        if len(window)>period:count-=int(window.popleft())
        yield None if len(window)<period else count

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':')).encode()

def intern(payloads):
    """All payloads retained and resolvable. Hashing alone is not an evidence bundle."""
    records={};refs=[]
    for payload in payloads:
        raw=canonical(payload);identity=sha256(raw).hexdigest();records.setdefault(identity,payload);refs.append(identity)
    return dict(records=records,references=refs)

def verify_intern(bundle):
    for key,payload in bundle['records'].items():
        if sha256(canonical(payload)).hexdigest()!=key:raise ValueError('shared record integrity')
    if any(key not in bundle['records'] for key in bundle['references']):raise ValueError('unresolved shared record')
    return [bundle['records'][key] for key in bundle['references']]
