"""sf-incremental-math-1: bounded mathematical states, exact frozen operation order."""
from collections import deque
from copy import deepcopy
from decimal import Decimal,Context,localcontext,ROUND_HALF_EVEN,InvalidOperation,DivisionByZero,Overflow
import hashlib
from .expressions import number,integer
from .admission_budget import inspect_json
from .research import recurrent_indicators as frozen
from .research.causal_dataset import timestamp
from .research.sequence_contract import FORMULAS as SEQUENCE_FORMULAS
from .evidence_segments_v1 import canonical,EvidenceError

VERSION='sf-incremental-math-1'
KERNELS=frozenset(('SMA','EMA','SMMA','SUM','CUMSUM','SF_SIGNED_VOLUME','SF_DONCHIAN','SF_PRICE_MIDPOINT'))
OPERATORS=frozenset(('highest','lowest','count_true','consecutive_true','all_true','any_true'))
REQUIRED={'instrument','timeframe','dataset_id','revision','calendar','provenance','origin','dependencies'}


class State:
    def __init__(self,name,parameters,binding,*,outputs=None):
        if name not in KERNELS|OPERATORS:raise EvidenceError('component requires explicit integral fallback')
        if set(binding)!=REQUIRED:raise EvidenceError('complete incremental binding required')
        inspect_json(binding,max_bytes=131072,max_items=16384)
        if any(binding[k] in (None,'') for k in ('instrument','timeframe','dataset_id','revision','calendar','origin')):
            raise EvidenceError('explicit incremental identity required')
        self.name=name;self.parameters=deepcopy(parameters);self.binding=deepcopy(binding)
        allowed=('middle','upper','lower','width') if name=='SF_DONCHIAN' else ('main',)
        self.outputs=tuple(sorted(allowed if outputs is None else outputs))
        if not self.outputs or any(b not in allowed for b in self.outputs):raise EvidenceError('unsupported incremental output demand')
        if name in KERNELS:
            self.parameters=frozen.normalize_parameters(name,parameters,{},internal=True)
        else:
            if set(parameters)!={'period'}:raise EvidenceError('operator period required')
            integer(parameters['period'],1,64)
        self.period=self.parameters.get('period',1)
        if name=='SF_SIGNED_VOLUME':self.period=2
        self.precision=34 if name in ('SMA','EMA') else 128
        self.spec=dict(version=VERSION,name=name,formula=frozen.FORMULAS.get(name,SEQUENCE_FORMULAS.get(name,'frozen-window-'+name+'-1')),
            parameters=self.parameters,binding=self.binding,precision=self.precision,output_precision=34,
            rounding='ROUND_HALF_EVEN',seed='frozen chronological seed',warmup=self.period)
        self.spec['decimal_context']=dict(Emin=-999999,Emax=999999,rounding='ROUND_HALF_EVEN',traps=['InvalidOperation','DivisionByZero','Overflow'])
        self.spec['outputs']=list(self.outputs)
        self.identity=hashlib.sha256(canonical(self.spec)).hexdigest()
        self.window=deque();self.average=None;self.total=Decimal(0);self.previous=None
        self.count=0;self.blocked=None;self.last=None;self.prefix=self.identity;self.work=1+(len(canonical(self.spec))+63)//64
        self.failed=False
        self.retained_peak=24
    @property
    def scratch(self):return 2*self.period+32
    @property
    def retained_entries(self):return len(self.window)+24
    def update(self,value,*,at,ordinal=None,available_at=None,reason=None):
        if self.failed:raise EvidenceError('failed incremental state cannot continue')
        try:
            self.retained_peak=max(self.retained_peak,self.retained_entries+1)
            with localcontext(Context(prec=34,rounding=ROUND_HALF_EVEN,Emin=-999999,Emax=999999,traps=[InvalidOperation,DivisionByZero,Overflow])):
                return self._advance(value,at=at,ordinal=ordinal,available_at=available_at,reason=reason)
        except Exception:
            self.failed=True;raise
    def _advance(self,value,*,at,ordinal=None,available_at=None,reason=None):
        ordinal=self.count if ordinal is None else ordinal
        if self.count>=100000:raise EvidenceError('incremental observation bound')
        if type(ordinal) is not int or ordinal!=self.count:raise EvidenceError('duplicate, missing or out-of-order ordinal')
        at=timestamp(at).isoformat();available_at=timestamp(available_at or at).isoformat()
        if self.last is not None and timestamp(at)<=timestamp(self.last):raise EvidenceError('out-of-order observation time')
        if timestamp(available_at)>timestamp(at):raise EvidenceError('premature incremental availability')
        if timestamp(at)<timestamp(self.binding['origin']):raise EvidenceError('observation before declared series origin')
        boolean=self.name in ('count_true','consecutive_true','all_true','any_true')
        if value is not None:
            if boolean:
                if type(value) is not bool:raise EvidenceError('strict boolean input required')
            elif self.name in ('SF_SIGNED_VOLUME','SF_DONCHIAN','SF_PRICE_MIDPOINT'):
                if not isinstance(value,(list,tuple)) or len(value)!=2:raise EvidenceError('two explicit incremental inputs required')
                value=tuple(number(x) for x in value)
                if self.name=='SF_SIGNED_VOLUME' and value[1]<0:raise EvidenceError('negative raw volume')
            else:value=number(value)
        wire=[str(x) for x in value] if isinstance(value,tuple) else value if type(value) is bool or value is None else str(value)
        raw=canonical(dict(ordinal=ordinal,at=at,available_at=available_at,value=wire,reason=reason))
        digest=hashlib.sha256(bytes.fromhex(self.prefix)+raw).hexdigest()
        units=8+(self.period if self.name=='SMA' else 0)+1+(32+len(raw)+63)//64
        if self.work+units>2_000_000:raise EvidenceError('incremental cumulative work limit')
        self.work+=units;self.prefix=digest;self.last=at;self.count+=1
        if value is None:self.blocked=self.blocked or reason or 'expected_candle_missing'
        if self.blocked:return None
        context=Context(prec=self.precision,rounding=ROUND_HALF_EVEN,Emin=-999999,Emax=999999,
            traps=[InvalidOperation,DivisionByZero,Overflow])
        with localcontext(context):
            name=self.name
            if name in ('SMA','EMA','SMMA'):
                # The frozen oscillator contract makes period-one means an
                # identity with output rounding, including cancellation cases.
                if self.period==1:return frozen.rounded(value)
                if self.average is None or name=='SMA':
                    self.window.append(value)
                    if len(self.window)>self.period:self.window.popleft()
                    if len(self.window)<self.period:return None
                    self.average=sum(self.window)/self.period
                    if name!='SMA':self.window.clear()
                elif name=='EMA':self.average+=Decimal(2)/(self.period+1)*(value-self.average)
                else:self.average=((self.period-1)*self.average+value)/self.period
                return number(self.average) if name in ('SMA','EMA') else frozen.rounded(self.average)
            if name=='SUM':
                self.total+=value
                if len(self.window)==self.period:self.total-=self.window.popleft()
                self.window.append(value)
                return frozen.rounded(self.total) if len(self.window)==self.period else None
            if name=='CUMSUM':self.total+=value;return frozen.rounded(self.total)
            if name=='SF_SIGNED_VOLUME':
                price,volume=value;before=self.previous;self.previous=price
                return None if before is None else frozen.rounded(volume if price>before else -volume if price<before else Decimal(0))
            if name in ('SF_DONCHIAN','SF_PRICE_MIDPOINT'):
                a,b=value
                if name=='SF_PRICE_MIDPOINT':return frozen.rounded(a+(b-a)/2)
                if a<b:raise EvidenceError('inverted Donchian extrema')
                width=a-b
                values=dict(middle=b+width/2,upper=a,lower=b,width=width)
                return {k:frozen.rounded(values[k]) for k in self.outputs}
            if name in ('highest','lowest'):
                index=self.count-1
                while self.window and self.window[0][0]<=index-self.period:self.window.popleft()
                while self.window and (self.window[-1][1]<value if name=='highest' else self.window[-1][1]>value):self.window.pop()
                self.window.append((index,value))
                return None if self.count<self.period else self.window[0][1]
            self.window.append(value);self.total+=int(value)
            if len(self.window)>self.period:self.total-=int(self.window.popleft())
            if len(self.window)<self.period:return None
            return Decimal(self.total) if name=='count_true' else self.total>0 if name=='any_true' else self.total==self.period
    def checkpoint(self):
        if self.failed:raise EvidenceError('failed state cannot publish checkpoint')
        def text(v):
            if isinstance(v,Decimal):return str(v)
            if isinstance(v,(tuple,list)):return [text(x) for x in v]
            return v
        payload=dict(version=VERSION,spec=deepcopy(self.spec),state=dict(count=self.count,last=self.last,prefix=self.prefix,
            blocked=self.blocked,average=text(self.average),total=str(self.total),previous=text(self.previous),
            window=text(list(self.window)),work=self.work))
        payload['identity']=hashlib.sha256(canonical(payload)).hexdigest()
        inspect_json(payload,max_bytes=131072,max_items=16384)
        return payload


def restore(checkpoint,*,binding,prefix,calendar=None):
    """Verify full prefix and mathematical state; a re-signed hash alone is insufficient."""
    inspect_json(checkpoint,max_bytes=131072,max_items=16384)
    if set(checkpoint)!={'version','spec','state','identity'}:raise EvidenceError('incomplete checkpoint')
    payload={k:v for k,v in checkpoint.items() if k!='identity'}
    if checkpoint['version']!=VERSION or hashlib.sha256(canonical(payload)).hexdigest()!=checkpoint['identity']:
        raise EvidenceError('checkpoint integrity/version mismatch')
    spec=checkpoint['spec'];state=State(spec['name'],spec['parameters'],binding,outputs=spec['outputs'])
    if state.spec!=spec:raise EvidenceError('checkpoint identity, formula, precision or provenance mismatch')
    expected=None
    if binding['calendar']!='synthetic-index-1':
        if calendar is None or calendar.identity!=binding['calendar']['identity']:raise EvidenceError('checkpoint calendar resolver required')
        if checkpoint['state']['count']:
            expected=[s.end.isoformat() for s in calendar.slots(binding['timeframe'],horizon=timestamp(checkpoint['state']['last']))
                if s.covered and s.start>=timestamp(binding['origin']) and s.end<=timestamp(checkpoint['state']['last'])]
            if len(expected)!=checkpoint['state']['count']:raise EvidenceError('checkpoint expected-calendar continuity mismatch')
    consumed=0
    for observation in prefix:
        if consumed>=checkpoint['state']['count']:raise EvidenceError('checkpoint prefix too long')
        if expected is not None and timestamp(observation['at']).isoformat()!=expected[consumed]:raise EvidenceError('checkpoint expected candle missing')
        state.update(**observation);consumed+=1
    if state.checkpoint()!=checkpoint:raise EvidenceError('checkpoint prefix/state/continuity mismatch')
    return state
