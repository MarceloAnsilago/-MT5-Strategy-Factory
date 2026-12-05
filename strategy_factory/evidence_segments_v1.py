"""sf-evidence-segments-1: bounded, typed Merkle records, separate from CAS."""
from dataclasses import fields, is_dataclass
from decimal import Decimal
from pathlib import Path
import hashlib, importlib, json, math, os, time
from functools import lru_cache
from .admission_budget import inspect_json, MAX_HASH_BYTES, MAX_HASH_VALUE_BYTES

VERSION = 'sf-evidence-segments-1'
TOTAL_BYTES = MAX_HASH_BYTES
SEGMENT_BYTES = MAX_HASH_VALUE_BYTES
MAX_RECORDS = 32768
MAX_WORK = 2_000_000


class EvidenceError(ValueError):
    """Explicit invalid, incomplete, incompatible or over-budget evidence."""


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False,
                      ensure_ascii=True).encode('ascii')


@lru_cache(maxsize=1)
def trusted_types():
    modules = ['library_executor_v8', 'expressions_v4', 'expression_types',
        'volume_types', 'integrated_types', 'temporal_types', 'sequence_types',
        'structural_types', 'selection_types', 'research.calendar_series',
        'research.temporal_runtime', 'research.sequence_runtime',
        'research.structural_runtime', 'research.interaction_runtime']
    result = {}
    for module in modules:
        for item in vars(importlib.import_module('strategy_factory.'+module)).values():
            if isinstance(item, type) and is_dataclass(item):
                result[item.__module__+'.'+item.__qualname__] = item
    return result


class SequenceView:
    """Internal streaming tuple view; records stay in the immutable arena."""
    def __init__(self,mapping):self.mapping=mapping;self.keys=tuple(sorted(mapping))
    def __len__(self):return len(self.keys)
    def __iter__(self):
        for key in self.keys:yield self.mapping[key]


def children(tag, payload):
    if tag in ('L', 'T', 'D', 'K', 'C'): return payload
    return ()


def identity(scope, tag, payload, ids):
    h = hashlib.sha256(VERSION.encode()+bytes.fromhex(scope)+tag.encode())
    if tag in ('L', 'T', 'D', 'K', 'C'):
        for index in payload: h.update(ids[index])
    else: h.update(canonical(payload))
    return h.digest()


class Arena:
    def __init__(self, scope):
        self.scope_data = scope
        raw = canonical(scope)
        if len(raw)>SEGMENT_BYTES: raise EvidenceError('scope record limit')
        self.scope = hashlib.sha256(raw).hexdigest()
        self.nodes=[];self.ids=[];self.index={};self.bytes=len(raw)
        self.references=0;self.declared=0;self.work=0;self.hash_work_bytes=0
        self.legacy_bytes=0;self.identification_seconds=0.;self.canonical_seconds=0.
        self.base_entries=0
        self.evaluation_work=0;self.max_work=MAX_WORK

    @property
    def modeled_entries(self):
        # Bytes plus two index/record owner entries per unique immutable record.
        return (self.bytes+511)//512+2*len(self.nodes)+3*SEGMENT_BYTES//512

    def charge(self, units):
        self.work+=units
        if self.work+self.evaluation_work>self.max_work: raise EvidenceError('combined evidence cumulative work limit')

    def node(self, tag, payload):
        began=time.perf_counter();self.declared+=1
        digest=identity(self.scope,tag,payload,self.ids)
        size=(len(canonical(payload)) if not children(tag,payload) else 32*len(payload))+len(VERSION.encode())+32+len(tag)
        self.hash_work_bytes+=size;self.charge(1+(size+63)//64)
        self.identification_seconds+=time.perf_counter()-began
        if digest in self.index:
            self.references+=1;return self.index[digest]
        began=time.perf_counter();raw=canonical([tag,payload])+b'\n'
        self.canonical_seconds+=time.perf_counter()-began
        if len(raw)>SEGMENT_BYTES: raise EvidenceError('evidence record byte limit')
        if self.bytes+len(raw)>TOTAL_BYTES: raise EvidenceError('evidence cumulative canonical byte limit')
        if len(self.nodes)>=MAX_RECORDS: raise EvidenceError('evidence record count limit')
        projected=(self.bytes+len(raw)+511)//512+2*(len(self.nodes)+1)+3*SEGMENT_BYTES//512
        if self.base_entries+projected>100000:raise EvidenceError('archive packing modeled memory limit')
        index=len(self.nodes);self.index[digest]=index;self.ids.append(digest)
        self.nodes.append(raw);self.bytes+=len(raw)
        return index

    def put(self, value, active=None, depth=0):
        if depth>32: raise EvidenceError('evidence depth limit')
        active=set() if active is None else active
        complex_value=is_dataclass(value) or type(value) in (dict,list,tuple)
        if complex_value:
            if id(value) in active: raise EvidenceError('circular evidence')
            active.add(id(value))
        def put(v):return self.put(v,active,depth+1)
        try:
            if isinstance(value,SequenceView):return self.node('T',[put(v) for v in value])
            if is_dataclass(value):
                label=value.__class__.__module__+'.'+value.__class__.__qualname__
                if label not in trusted_types():raise EvidenceError('untrusted record type')
                return self.node('C',[put(label),put({f.name:getattr(value,f.name) for f in fields(value)})])
            if type(value) is dict:
                if any(type(k) is not str for k in value):raise EvidenceError('string evidence keys required')
                keys=sorted(value)
                schema=self.node('K',[put(k) for k in keys])
                return self.node('D',[schema]+[put(value[k]) for k in keys])
            if type(value) in (tuple,list):
                return self.node('T' if type(value) is tuple else 'L',[put(v) for v in value])
            if type(value) is Decimal:return self.node('N',str(value))
            if value is None:return self.node('0',None)
            if type(value) is bool:return self.node('B',value)
            if type(value) is int:
                if value.bit_length()>256:raise EvidenceError('integer limit')
                return self.node('I',value)
            if type(value) is float:
                if not math.isfinite(value):raise EvidenceError('nonfinite evidence')
                return self.node('F',value)
            if type(value) is str:
                if len(value)>8192:raise EvidenceError('string limit')
                return self.node('S',value)
            raise EvidenceError('unsupported evidence type')
        finally:
            if complex_value:active.remove(id(value))

    def json_chunks(self,index):
        tag,payload=json.loads(self.nodes[index])
        if tag in ('S','0','B','I','F'):yield canonical(payload)
        elif tag in ('L','T'):
            yield b'['
            for j,child in enumerate(payload):
                if j:yield b','
                yield from self.json_chunks(child)
            yield b']'
        elif tag=='D':
            _,keys=json.loads(self.nodes[payload[0]])
            yield b'{'
            for j,(key,child) in enumerate(zip(keys,payload[1:])):
                if j:yield b','
                yield from self.json_chunks(key);yield b':'
                yield from self.json_chunks(child)
            yield b'}'
        else:raise EvidenceError('not a plain JSON hash record')

    def legacy_hash(self,value):
        # Inspect expanded per-value bounds; never reset the evaluation-wide arena.
        inspect_json(value,max_bytes=SEGMENT_BYTES,max_items=16384)
        root=self.put(value);self.bytes+=4
        if self.bytes>TOTAL_BYTES:raise EvidenceError('evidence cumulative reference byte limit')
        h=hashlib.sha256()
        emitted=0
        for chunk in self.json_chunks(root):
            h.update(chunk);emitted+=len(chunk)
        self.legacy_bytes+=emitted
        # Hash updates on expanded legacy bytes are work, not free canonicalization.
        self.charge(1+(emitted+63)//64)
        return h.hexdigest()

    def resolve_node(self,index):
        return decode_nodes(lambda i:json.loads(self.nodes[i]),index)

    def commit(self,directory,root,*,interrupt=None):
        path=Path(directory)
        path.mkdir(parents=True,exist_ok=False)
        segments=[];block=bytearray();first=0
        def flush(end):
            nonlocal block,first
            name='%05d.seg'%len(segments);raw=bytes(block)
            pending=path/(name+'.pending')
            with pending.open('xb') as stream:
                stream.write(raw);stream.flush();os.fsync(stream.fileno())
            if interrupt=='segment':raise EvidenceError('interrupted segment write')
            pending.replace(path/name)
            segments.append(dict(name=name,first=first,count=end-first,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
            first=end;block=bytearray()
        for i,raw in enumerate(self.nodes):
            if len(block)+len(raw)>SEGMENT_BYTES:flush(i)
            block.extend(raw)
        if block:flush(len(self.nodes))
        manifest=dict(version=VERSION,scope=self.scope_data,scope_identity=self.scope,
            root=root,root_identity=self.ids[root].hex(),records=len(self.nodes),segments=segments,
            canonical_bytes=self.bytes,work=self.work,legacy_hash_bytes=self.legacy_bytes)
        raw=canonical(manifest)
        if len(raw)>SEGMENT_BYTES or sum(s['bytes'] for s in segments)+len(raw)>TOTAL_BYTES:
            raise EvidenceError('evidence total storage limit')
        with (path/'manifest.pending').open('xb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        if interrupt=='manifest':raise EvidenceError('interrupted manifest write')
        (path/'manifest.pending').replace(path/'manifest.json')
        return Archive(path,expected_scope=self.scope,expected_root=self.ids[root].hex())


class Archive:
    def __init__(self,directory,*,expected_scope=None,expected_root=None):
        self.path=Path(directory);self.expected_scope=expected_scope;self.expected_root=expected_root

    def load(self):
        try:
            manifest_path=self.path/'manifest.json'
            if not manifest_path.exists():raise EvidenceError('incomplete evidence transaction')
            if manifest_path.stat().st_size>SEGMENT_BYTES:raise EvidenceError('manifest byte limit')
            manifest=json.loads(manifest_path.read_bytes())
            if manifest['version']!=VERSION:raise EvidenceError('incompatible evidence version')
            scope=hashlib.sha256(canonical(manifest['scope'])).hexdigest()
            if scope!=manifest['scope_identity'] or self.expected_scope not in (None,scope):raise EvidenceError('incompatible evidence scope')
            nodes=[];ids=[];total=manifest_path.stat().st_size;seen=set()
            if len(manifest['segments'])>MAX_RECORDS:raise EvidenceError('segment count limit')
            expected={'manifest.json'}
            for number,s in enumerate(manifest['segments']):
                if s['name']!='%05d.seg'%number or s['first']!=len(nodes):raise EvidenceError('invalid segment order')
                expected.add(s['name']);path=self.path/s['name']
                if not path.exists():raise EvidenceError('missing evidence segment')
                size=path.stat().st_size;total+=size
                if size>SEGMENT_BYTES or total>TOTAL_BYTES:raise EvidenceError('evidence storage limit')
                raw=path.read_bytes()
                if len(raw)!=s['bytes'] or hashlib.sha256(raw).hexdigest()!=s['sha256']:raise EvidenceError('segment integrity mismatch')
                lines=raw.splitlines()
                if len(lines)!=s['count'] or not raw.endswith(b'\n'):raise EvidenceError('incomplete evidence segment')
                for line in lines:
                    tag,payload=json.loads(line)
                    if tag not in ('S','N','0','B','I','F','L','T','D','K','C'):raise EvidenceError('unknown record tag')
                    for ref in children(tag,payload):
                        if type(ref) is not int or not 0<=ref<len(nodes):raise EvidenceError('missing, circular or forward evidence reference')
                    digest=identity(scope,tag,payload,ids)
                    if digest in seen:raise EvidenceError('duplicate immutable record')
                    seen.add(digest);ids.append(digest);nodes.append((tag,payload))
                    if len(nodes)>MAX_RECORDS:raise EvidenceError('record count limit')
            if {p.name for p in self.path.iterdir()}!=expected:raise EvidenceError('incomplete or unexpected transaction files')
            root=manifest['root']
            if type(root) is not int or not 0<=root<len(nodes) or len(nodes)!=manifest['records'] or ids[root].hex()!=manifest['root_identity']:
                raise EvidenceError('root integrity mismatch')
            if self.expected_root not in (None,manifest['root_identity']):raise EvidenceError('trusted root mismatch')
            self.storage_bytes=total;self.manifest=manifest
            return nodes,root
        except (OSError,KeyError,TypeError,json.JSONDecodeError,IndexError) as exc:
            raise EvidenceError('evidence resolution failed: '+str(exc)) from exc

    def resolve(self):
        nodes,root=self.load()
        counter=[0]
        reserve=2*len(nodes)+(self.storage_bytes+511)//512+3*SEGMENT_BYTES//512
        result=decode_nodes(lambda i:nodes[i],root,counter,memory_limit=100000-reserve)
        self.resolution_work=counter[0]
        return result


def decode_nodes(get,root,counter=None,*,memory_limit=100000):
        types=trusted_types();counter=[0] if counter is None else counter
        def decode(index,depth=0):
            counter[0]+=1
            if counter[0]>MAX_WORK or counter[0]>memory_limit or depth>32:raise EvidenceError('resolution cumulative work/memory/depth limit')
            tag,payload=get(index)
            if tag=='N':return Decimal(payload)
            if tag in ('S','0','B','I','F'):return payload
            if tag in ('T','L','K'):
                values=[decode(i,depth+1) for i in payload]
                return values if tag=='L' else tuple(values)
            if tag=='D':
                keys=decode(payload[0],depth+1)
                if len(keys)!=len(payload)-1 or len(set(keys))!=len(keys):raise EvidenceError('invalid dictionary schema')
                return dict(zip(keys,(decode(i,depth+1) for i in payload[1:])))
            if tag=='C':
                label=decode(payload[0],depth+1);data=decode(payload[1],depth+1)
                if label not in types:raise EvidenceError('untrusted record class')
                try:return types[label](**data)
                except (TypeError,ValueError) as exc:raise EvidenceError('invalid typed record') from exc
            raise EvidenceError('unresolved record')
        return decode(root)
