"""Incremental bounded admission and canonicalization, before copies/expansion."""
import json,math,hashlib
MAX_BYTES=65536
MAX_INPUT_ITEMS=4096
MAX_CONTAINER_DEPTH=32
MAX_STRING=8192
MAX_EXPANDED=40
MAX_DECLARED=32
MAX_STRUCTURAL_REFERENCES=24
MAX_STRUCTURAL_KERNELS=28
MAX_HASH_BYTES=1048576
MAX_HASH_VALUE_BYTES=131072


def inspect_json(value,*,max_bytes=MAX_BYTES,max_items=MAX_INPUT_ITEMS):
    count=0;size=0;active=set()
    def add(n):
        nonlocal size
        size+=n
        if size>max_bytes:raise ValueError('absolute document/canonical byte limit')
    def walk(v,depth=0):
        nonlocal count
        count+=1
        if count>max_items or depth>MAX_CONTAINER_DEPTH:raise ValueError('absolute validation item/depth limit')
        t=type(v)
        if t in (dict,list):
            if id(v) in active:raise ValueError('cyclic JSON container')
            if len(v)>max_items:raise ValueError('absolute container item limit')
            active.add(id(v));add(2+max(0,len(v)-1))
            if t is dict:
                for key,item in v.items():
                    if type(key) is not str:raise ValueError('JSON object string keys required')
                    walk(key,depth+1);add(1);walk(item,depth+1)
            else:
                for item in v:walk(item,depth+1)
            active.remove(id(v))
        elif t is str:
            if len(v)>MAX_STRING:raise ValueError('absolute string limit')
            add(len(json.dumps(v,ensure_ascii=True).encode()))
        elif t in (int,float,bool) or v is None:
            if t is int and v.bit_length()>256:raise ValueError('absolute integer size limit')
            if t is float and not math.isfinite(v):raise ValueError('nonfinite JSON literal')
            add(len(json.dumps(v,allow_nan=False)))
        else:raise ValueError('plain JSON data required')
    walk(value)
    return dict(bytes=size,items=count)


class HashBudget:
    def __init__(self):self.bytes=0;self.calls=0
    def hash(self,value):
        stats=inspect_json(value,max_bytes=MAX_HASH_VALUE_BYTES,max_items=16384)
        if self.bytes+stats['bytes']>MAX_HASH_BYTES:raise ValueError('absolute canonicalization byte budget')
        self.bytes+=stats['bytes'];self.calls+=1
        return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


class Definitions(dict):
    def __setitem__(self,key,value):
        if key not in self and len(self)>=MAX_EXPANDED:raise ValueError('incremental expanded node limit')
        super().__setitem__(key,value)
