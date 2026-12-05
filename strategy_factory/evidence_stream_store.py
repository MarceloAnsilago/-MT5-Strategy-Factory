"""Local G.2.1 evolution of the G.2 typed DAG: sealed segments and bounded caches."""
from array import array
from collections import OrderedDict
from collections.abc import MutableMapping, Sequence
from dataclasses import fields,is_dataclass
from pathlib import Path
from decimal import Decimal
import hashlib,json,os,re,struct,sys,time
from weakref import proxy
from . import evidence_segments_v1 as old

VERSION='sf-evidence-stream-1'
REFS=frozenset(('L','T','D','K','C','P','R'))
CACHE_BYTES=32768
EvidenceError=old.EvidenceError


def varint(n):
    out=bytearray()
    while n>=128:out.append((n&127)|128);n>>=7
    out.append(n);return out


def encode(tag,payload):
    data=bytearray()
    if tag=='X':data.extend(bytes.fromhex(payload))
    elif tag in REFS:
        for ref in payload:data.extend(varint(ref))
    else:data.extend(old.canonical(payload))
    size=1+len(data)
    if size+4>old.SEGMENT_BYTES:raise EvidenceError('stream record byte limit')
    return struct.pack('<I',size)+tag.encode('ascii')+data


def unpack(raw):
    if len(raw)<5 or struct.unpack('<I',raw[:4])[0]!=len(raw)-4:raise EvidenceError('incomplete stream record')
    tag=chr(raw[4]);data=raw[5:]
    if tag=='X':
        if len(data)!=32:raise EvidenceError('invalid packed hash string')
        return tag,bytes(data).hex()
    if tag not in REFS:
        if tag not in ('S','N','0','B','I','F'):raise EvidenceError('unknown stream tag')
        return tag,json.loads(data)
    values=[];value=shift=0
    for byte in data:
        value|=(byte&127)<<shift
        if byte<128:values.append(value);value=shift=0
        else:
            shift+=7
            if shift>28:raise EvidenceError('stream reference integer limit')
    if shift:raise EvidenceError('incomplete stream reference')
    return tag,tuple(values)


class Digests:
    def __init__(self):self.chunks=[];self.count=0;self.owned=0
    @property
    def allocated_bytes(self):return self.owned+sys.getsizeof(self.chunks)
    def __len__(self):return self.count
    def append(self,value):
        if self.count%256==0:
            block=bytearray(8192);self.chunks.append(block);self.owned+=sys.getsizeof(block)
        offset=(self.count%256)*32;self.chunks[-1][offset:offset+32]=value;self.count+=1
    def __getitem__(self,index):
        if type(index) is not int or not 0<=index<len(self):raise EvidenceError('missing stream digest reference')
        offset=(index%256)*32;return self.chunks[index//256][offset:offset+32]


class PackedU32:
    def __init__(self):self.chunks=[];self.count=0;self.owned=0
    @property
    def allocated_bytes(self):return self.owned+sys.getsizeof(self.chunks)
    def __len__(self):return self.count
    def append(self,value):
        if self.count%256==0:
            block=array('I',[0])*256;self.chunks.append(block);self.owned+=sys.getsizeof(block)
        self.chunks[-1][self.count%256]=value;self.count+=1
    def __getitem__(self,index):return self.chunks[index//256][index%256]


class CompactIndex:
    """Fixed-size open addressing; exact full-digest equality, no Python key objects."""
    def __init__(self,ids):self.ids=ids;self.slots=array('i',[-1])*65536;self.count=0;self.probes=0
    def get(self,value):
        position=int.from_bytes(value[:8],'little')&65535
        for _ in range(65536):
            self.probes+=1;ordinal=self.slots[position]
            if ordinal<0:return None
            if self.ids[ordinal]==value:return ordinal
            position=(position+1)&65535
        raise EvidenceError('compact index capacity exceeded')
    def __setitem__(self,value,index):
        position=int.from_bytes(value[:8],'little')&65535
        while self.slots[position]>=0:
            self.probes+=1;position=(position+1)&65535
        self.probes+=1;self.slots[position]=index;self.count+=1
    def __len__(self):return self.count


def digest(scope,tag,payload,ids):
    prefix=VERSION.encode()+bytes.fromhex(scope)+tag.encode()
    h=hashlib.sha256(prefix);size=len(prefix)
    if tag=='X':
        raw=bytes.fromhex(payload);h.update(raw);size+=len(raw)
    elif tag in REFS:
        for ref in payload:h.update(ids[ref]);size+=32
    else:
        raw=old.canonical(payload);h.update(raw);size+=len(raw)
    return h.digest(),size


class BoundedCache:
    def __init__(self):self.data=OrderedDict();self.bytes=0;self.peak=0
    def get(self,key):
        row=self.data.get(key)
        if row is None:return None
        self.data.move_to_end(key);return row[0]
    def put(self,key,value,size):
        # Retain only small immutable keys/payloads; never a large record or snapshot.
        size+=160
        if size>1024:return
        if key in self.data:self.bytes-=self.data.pop(key)[1]
        while self.data and (self.bytes+size>CACHE_BYTES or len(self.data)>=256):
            _,(_,cost)=self.data.popitem(last=False);self.bytes-=cost
        self.data[key]=(value,size);self.bytes+=size;self.peak=max(self.peak,self.bytes)


class Spool:
    def __init__(self,path,arena):
        self.path=Path(path);self.path.mkdir(parents=True,exist_ok=False)
        self.arena=proxy(arena);self.block=bytearray();self.offsets=PackedU32();self.lengths=PackedU32();self.segment=PackedU32()
        self.segments=[];self.first=0;self.cache=BoundedCache();self.released_bytes=0
        self.read_bytes=0;self.hash_bytes=0
    def __len__(self):return len(self.offsets)
    def append(self,raw,tag,payload):
        if len(self.block)+len(raw)>old.SEGMENT_BYTES:self.seal()
        self.offsets.append(len(self.block));self.lengths.append(len(raw));self.segment.append(len(self.segments))
        self.block.extend(raw)
        self.cache.put(len(self)-1,(tag,payload),len(raw)+32*len(payload) if tag in REFS else len(raw))
    def seal(self,interrupt=None):
        if not self.block:return
        name='%05d.seg'%len(self.segments);pending=self.path/(name+'.pending')
        with pending.open('xb') as stream:
            stream.write(self.block);stream.flush();os.fsync(stream.fileno())
        if interrupt=='segment':raise EvidenceError('interrupted progressive segment')
        pending.replace(self.path/name)
        expected=hashlib.sha256(self.block).hexdigest()
        with (self.path/name).open('rb') as stream:observed=stream.read(old.SEGMENT_BYTES+1)
        if hashlib.sha256(observed).hexdigest()!=expected:raise EvidenceError('progressive seal verification failed')
        self.hash_bytes+=2*len(self.block);self.read_bytes+=len(self.block)
        self.arena.charge(2+(4*len(self.block)+63)//64)
        self.segments.append(dict(name=name,first=self.first,count=len(self)-self.first,bytes=len(self.block),sha256=expected))
        self.first=len(self);self.released_bytes+=len(self.block);self.block=bytearray()
    def get(self,index):
        if type(index) is not int or not 0<=index<len(self):raise EvidenceError('missing stream record')
        cached=self.cache.get(index)
        if cached is not None:return cached
        number=self.segment[index];offset=self.offsets[index];size=self.lengths[index]
        if number==len(self.segments):raw=self.block[offset:offset+size]
        else:
            with (self.path/self.segments[number]['name']).open('rb') as stream:
                stream.seek(offset);raw=stream.read(size)
            self.read_bytes+=len(raw)
        self.arena.charge(2+(2*len(raw)+63)//64)
        result=unpack(raw);self.cache.put(index,result,len(raw)+32*len(result[1]) if result[0] in REFS else len(raw))
        return result


class StoredTuple:
    def __init__(self,arena,refs):self.arena=arena;self.refs=tuple(refs)


class ProofMap(MutableMapping):
    def __init__(self,arena):self.arena=arena;self.refs={}
    def __getitem__(self,key):return self.arena.resolve_node(self.refs[key])
    def __setitem__(self,key,value):self.refs[key]=self.arena.put(value)
    def __delitem__(self,key):del self.refs[key]
    def __iter__(self):return iter(self.refs)
    def __len__(self):return len(self.refs)
    def sequence(self):return StoredTuple(self.arena,self.refs.values())


class Arena(old.Arena):
    def __init__(self,scope,directory):
        super().__init__(scope)
        self.ids=Digests();self.index=CompactIndex(self.ids);self.nodes=Spool(directory,self)
        self.reuse=BoundedCache();self.schemas={};self.hash_reuses=0;self.index_payload_bytes=0
        self.resolution_work=0;self.modeled_peak=0
        self.published=False
    @property
    def modeled_entries(self):
        # Actual owned compact allocations, bounded-cache reservations and staging.
        # Payloads on disk remain charged to bytes/storage/work, not to hot RAM.
        return (self.observed_index_bytes+4*CACHE_BYTES+3*old.SEGMENT_BYTES+16384+511)//512
    @property
    def observed_index_bytes(self):
        return sys.getsizeof(self.index.slots)+self.ids.allocated_bytes+sum(v.allocated_bytes for v in (self.nodes.offsets,self.nodes.lengths,self.nodes.segment))
    def node(self,tag,payload):
        if self.published:raise EvidenceError('immutable stream already published')
        began=time.perf_counter();self.declared+=1
        payload=tuple(payload) if tag in REFS else payload
        key=(tag,repr(payload) if tag=='F' else payload)
        found=self.reuse.get(key)
        self.charge(1)
        if found is not None:
            self.references+=1;self.hash_reuses+=1;return found
        value,size=digest(self.scope,tag,payload,self.ids)
        self.hash_work_bytes+=size;self.charge((size+63)//64)
        self.identification_seconds+=time.perf_counter()-began
        probes=self.index.probes;found=self.index.get(value)
        if found is not None:
            index=found;self.references+=1
        else:
            began=time.perf_counter();raw=encode(tag,payload);self.canonical_seconds+=time.perf_counter()-began
            if self.bytes+len(raw)>old.TOTAL_BYTES:raise EvidenceError('stream cumulative canonical byte limit')
            if len(self.nodes)>=old.MAX_RECORDS:raise EvidenceError('stream cumulative record limit')
            if self.base_entries+self.modeled_entries+32>100000:raise EvidenceError('stream cumulative memory limit')
            index=len(self.nodes);self.index[value]=index;self.ids.append(value)
            self.nodes.append(raw,tag,payload);self.bytes+=len(raw)
            # Independently check that the owner reservation covers actual index allocations.
            if self.observed_index_bytes>sys.getsizeof(self.index.slots)+512*(len(self.nodes)+32):raise EvidenceError('stream index ownership bound')
        self.charge(self.index.probes-probes)
        self.reuse.put(key,index,sys.getsizeof(key)+sys.getsizeof(payload)+(8*len(payload) if tag in REFS else 0))
        self.modeled_peak=max(self.modeled_peak,self.modeled_entries)
        return index
    def put(self,value,active=None,depth=0):
        if depth>32:raise EvidenceError('stream evidence depth limit')
        if isinstance(value,StoredTuple):
            if value.arena is not self:raise EvidenceError('incompatible streamed tuple namespace')
            return self.node('T',value.refs)
        if isinstance(value,old.SequenceView):
            return self.node('T',[value.mapping.cold[k] if k in value.mapping.cold else self.put(value.mapping.hot[k],active,depth+1) for k in value.keys])
        if is_dataclass(value):
            active=set() if active is None else active
            if id(value) in active:raise EvidenceError('circular stream dataclass')
            active.add(id(value))
            try:
                label=value.__class__.__module__+'.'+value.__class__.__qualname__
                if label not in old.trusted_types():raise EvidenceError('untrusted stream dataclass')
                if label not in self.schemas:
                    names=tuple(f.name for f in fields(value))
                    self.schemas[label]=(self.put(label),self.node('K',[self.put(n) for n in names]),names)
                name_id,schema,names=self.schemas[label]
                return self.node('R',[name_id,schema]+[self.put(getattr(value,n),active,depth+1) for n in names])
            finally:active.remove(id(value))
        if type(value) is str:
            if len(value)>8192:raise EvidenceError('stream string limit')
            if re.fullmatch('[0-9a-f]{64}',value):return self.node('X',value)
            # Exact concatenation of the repeated ISO-date prefix and clock suffix.
            position=value.rfind('T')
            if position>=10 and re.fullmatch(r'\d{4}-\d{2}-\d{2}',value[position-10:position]) and re.fullmatch(r'\d{2}:\d{2}:\d{2}(?:\.\d+)?[+-]\d{2}:\d{2}',value[position+1:]):
                return self.node('P',[self.node('S',value[:position+1]),self.node('S',value[position+1:])])
        return super().put(value,active,depth)
    def json_chunks(self,index):
        tag,payload=self.nodes.get(index)
        if tag=='P':
            yield b'"'
            for child in payload:
                part=self.nodes.get(child)
                if part[0]!='S':raise EvidenceError('invalid string prefix record')
                yield old.canonical(part[1])[1:-1]
            yield b'"'
        elif tag in ('S','X','0','B','I','F'):yield old.canonical(payload)
        elif tag in ('L','T'):
            yield b'['
            for j,child in enumerate(payload):
                if j:yield b','
                yield from self.json_chunks(child)
            yield b']'
        elif tag=='D':
            _,keys=self.nodes.get(payload[0]);yield b'{'
            for j,(key,child) in enumerate(zip(keys,payload[1:])):
                if j:yield b','
                yield from self.json_chunks(key);yield b':';yield from self.json_chunks(child)
            yield b'}'
        else:raise EvidenceError('non-JSON stream hash record')
    def resolve_node(self,index):
        counter=[0];result=decode(self.nodes.get,index,counter)
        self.resolution_work+=counter[0];self.charge(counter[0]);return result
    def commit(self,directory,root,*,interrupt=None):
        if self.published:raise EvidenceError('stream already published')
        if Path(directory)!=self.nodes.path:raise EvidenceError('stream transaction directory mismatch')
        self.nodes.seal(interrupt=interrupt)
        total=0
        for segment in self.nodes.segments:
            raw=(self.nodes.path/segment['name']).read_bytes();total+=len(raw)
            if hashlib.sha256(raw).hexdigest()!=segment['sha256']:raise EvidenceError('sealed segment adulterated before publication')
            self.nodes.hash_bytes+=len(raw);self.nodes.read_bytes+=len(raw)
            self.charge(1+(2*len(raw)+63)//64)
        if {p.name for p in self.nodes.path.iterdir()}!={s['name'] for s in self.nodes.segments}:
            raise EvidenceError('unexpected or incomplete files before stream publication')
        manifest=dict(version=VERSION,scope=self.scope_data,scope_identity=self.scope,root=root,
            root_identity=bytes(self.ids[root]).hex(),records=len(self.nodes),segments=self.nodes.segments,
            canonical_bytes=self.bytes,work=self.work,legacy_hash_bytes=self.legacy_bytes)
        raw=old.canonical(manifest)
        if len(raw)>old.SEGMENT_BYTES or total+len(raw)>old.TOTAL_BYTES:raise EvidenceError('stream cumulative total storage limit')
        with (self.nodes.path/'manifest.pending').open('xb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        if interrupt=='manifest':raise EvidenceError('interrupted stream manifest')
        (self.nodes.path/'manifest.pending').replace(self.nodes.path/'manifest.json')
        self.published=True
        return Archive(directory,expected_scope=self.scope,expected_root=bytes(self.ids[root]).hex())


class LazyTuple(Sequence):
    def __init__(self,reader,refs):self.reader=reader;self.refs=array('I',refs)
    def __len__(self):return len(self.refs)
    def __getitem__(self,index):
        if isinstance(index,slice):return tuple(self[i] for i in range(*index.indices(len(self))))
        return self.reader.decode(self.refs[index])
    def __iter__(self):
        for ref in self.refs:yield self.reader.decode(ref)
    def __eq__(self,other):
        if not hasattr(other,'__len__') or len(self)!=len(other):return False
        return all(a==b for a,b in zip(self,other))


def decode(get,index,counter,*,reader=None,depth=0,owners=None,allow_lazy=True):
    owners=[0] if owners is None else owners;owners[0]+=1
    counter[0]+=1
    if counter[0]>old.MAX_WORK or depth>32:raise EvidenceError('localized resolution cumulative work/depth limit')
    reserve=reader.modeled_entries if reader is not None else 1024
    if owners[0]+reserve>100000:raise EvidenceError('localized resolution memory limit')
    tag,payload=get(index)
    def child(i):return decode(get,i,counter,reader=reader,depth=depth+1,owners=owners,allow_lazy=allow_lazy)
    if tag=='N':return Decimal(payload)
    if tag in ('S','X'):
        if type(payload) is not str or len(payload)>8192:raise EvidenceError('localized string limit')
        return payload
    if tag in ('0','B','I','F'):return payload
    if tag=='P':
        parts=[child(i) for i in payload]
        if any(type(v) is not str for v in parts):raise EvidenceError('invalid localized string record')
        result=''.join(parts)
        if len(result)>8192:raise EvidenceError('localized combined string limit')
        return result
    if tag=='T' and reader is not None and allow_lazy and len(payload)>32:return LazyTuple(reader,payload)
    if tag in ('T','L','K'):
        values=[child(i) for i in payload]
        return values if tag=='L' else tuple(values)
    if tag=='D':
        keys=child(payload[0])
        if len(keys)!=len(payload)-1 or len(set(keys))!=len(keys):raise EvidenceError('invalid localized dictionary schema')
        return dict(zip(keys,(child(i) for i in payload[1:])))
    if tag=='R':
        label=child(payload[0]);names=child(payload[1]);cls=old.trusted_types().get(label)
        if cls is None or tuple(f.name for f in fields(cls))!=names or len(payload)!=len(names)+2:
            raise EvidenceError('incompatible localized class schema')
        lazy_fields=label in ('strategy_factory.library_executor_v8.Snapshot','strategy_factory.library_executor_v8.Evaluation')
        return cls(**dict(zip(names,(decode(get,i,counter,reader=reader,depth=depth+1,owners=owners,allow_lazy=lazy_fields) for i in payload[2:]))))
    if tag=='C':
        cls=old.trusted_types().get(child(payload[0]))
        if cls is None:raise EvidenceError('untrusted localized class')
        return cls(**child(payload[1]))
    raise EvidenceError('unresolved stream record')


class Reader:
    def __init__(self,archive):
        self.archive=archive;self.cache=BoundedCache();self.counter=[0];self.segment_number=None;self.segment_raw=b''
        self.files=OrderedDict()
        self.offsets=PackedU32();self.lengths=PackedU32();self.segment=PackedU32();self.ids=Digests();self.hash_bytes=0
        self.verify_progressive()
    @property
    def modeled_entries(self):return (self.ids.allocated_bytes+sum(v.allocated_bytes for v in (self.offsets,self.lengths,self.segment))+4*CACHE_BYTES+3*old.SEGMENT_BYTES+16384+511)//512
    def verify_progressive(self):
        path=self.archive.path/'manifest.json'
        if not path.exists():raise EvidenceError('incomplete stream transaction')
        if path.stat().st_size>old.SEGMENT_BYTES:raise EvidenceError('stream manifest limit')
        m=json.loads(path.read_bytes());scope=hashlib.sha256(old.canonical(m['scope'])).hexdigest()
        if m['version']!=VERSION or scope!=m['scope_identity'] or self.archive.expected_scope not in (None,scope):raise EvidenceError('incompatible stream scope/version')
        seen=CompactIndex(self.ids);total=path.stat().st_size;expected={'manifest.json'};validation_peak=0
        if len(m['segments'])>32:raise EvidenceError('stream segment count limit')
        for number,s in enumerate(m['segments']):
            if s['name']!='%05d.seg'%number or s['first']!=len(self.ids):raise EvidenceError('invalid stream segment order')
            expected.add(s['name']);p=self.archive.path/s['name']
            if not p.exists():raise EvidenceError('missing stream segment')
            size=p.stat().st_size;total+=size
            if size>old.SEGMENT_BYTES or total>old.TOTAL_BYTES:raise EvidenceError('stream cumulative storage limit')
            raw=p.read_bytes()
            if size!=s['bytes'] or hashlib.sha256(raw).hexdigest()!=s['sha256']:raise EvidenceError('stream segment integrity mismatch')
            offset=0;count=0
            while offset<len(raw):
                if offset+4>len(raw):raise EvidenceError('incomplete stream segment')
                length=struct.unpack('<I',raw[offset:offset+4])[0]+4
                if length>old.SEGMENT_BYTES or offset+length>len(raw):raise EvidenceError('incomplete stream record')
                tag,payload=unpack(raw[offset:offset+length])
                if tag in REFS and any(not 0<=i<len(self.ids) for i in payload):raise EvidenceError('missing, circular or forward stream reference')
                value,work=digest(scope,tag,payload,self.ids);self.hash_bytes+=work
                if seen.get(value) is not None:raise EvidenceError('duplicate stream record')
                seen[value]=len(self.ids);self.ids.append(value)
                self.offsets.append(offset);self.lengths.append(length);self.segment.append(number)
                if len(self.ids)>old.MAX_RECORDS:raise EvidenceError('stream record count limit')
                record_owners=sys.getsizeof(payload)+(36*len(payload) if tag in REFS else sys.getsizeof(payload))
                transient=(sys.getsizeof(seen.slots)+2*len(raw)+record_owners+511)//512
                validation_peak=max(validation_peak,self.modeled_entries+transient)
                if validation_peak>100000:raise EvidenceError('progressive verification memory limit')
                offset+=length;count+=1
            if count!=s['count']:raise EvidenceError('incomplete stream segment count')
        if {p.name for p in self.archive.path.iterdir()}!=expected:raise EvidenceError('unexpected or pending stream files')
        root=m['root']
        if type(root) is not int or not 0<=root<len(self.ids) or len(self.ids)!=m['records'] or bytes(self.ids[root]).hex()!=m['root_identity'] or self.archive.expected_root not in (None,m['root_identity']):raise EvidenceError('stream root integrity mismatch')
        if not 0<=m['canonical_bytes']<=old.TOTAL_BYTES or not 0<=m['work']<=old.MAX_WORK:raise EvidenceError('stream manifest cumulative limits')
        self.archive.manifest=m;self.archive.storage_bytes=total
        self.archive.validation_peak_entries=validation_peak
        self.counter[0]=len(self.ids)+seen.probes+(self.hash_bytes+2*total+63)//64
        if self.counter[0]>old.MAX_WORK:raise EvidenceError('stream verification cumulative work limit')
    def get(self,index):
        if type(index) is not int or not 0<=index<len(self.ids):raise EvidenceError('missing localized reference')
        result=self.cache.get(index)
        if result is not None:return result
        number=self.segment[index]
        if number not in self.files:
            s=self.archive.manifest['segments'][number];p=self.archive.path/s['name']
            if p.stat().st_size!=s['bytes']:raise EvidenceError('localized segment size mismatch')
            self.files[number]=p.open('rb',buffering=0)
            if len(self.files)>4:self.files.popitem(last=False)[1].close()
        self.files.move_to_end(number);file=self.files[number]
        file.seek(self.offsets[index]);raw=file.read(self.lengths[index])
        result=unpack(raw);value,work=digest(self.archive.manifest['scope_identity'],result[0],result[1],self.ids)
        if value!=self.ids[index]:raise EvidenceError('localized record integrity mismatch')
        self.counter[0]+=1+(work+2*len(raw)+63)//64
        self.cache.put(index,result,len(raw)+32*len(result[1]) if result[0] in REFS else len(raw))
        return result
    def decode(self,index):
        try:
            result=decode(self.get,index,self.counter,reader=self)
            if self.counter[0]>old.MAX_WORK:raise EvidenceError('localized resolution cumulative work limit')
            self.archive.resolution_work=self.counter[0]
            return result
        except EvidenceError:raise
        except (OSError,ValueError,KeyError,TypeError,IndexError) as exc:raise EvidenceError('localized resolution failed: '+str(exc)) from exc
        finally:self.close()
    def close(self):
        for file in self.files.values():file.close()
        self.files.clear()
    def __del__(self):self.close()
    def semantic_roots(self):
        root=self.archive.manifest['root'];tag,payload=self.get(root)
        if tag!='R':return None
        label=self.decode(payload[0])
        if label!='strategy_factory.library_executor_v8.Evaluation':return None
        names=self.decode(payload[1]);cls=old.trusted_types()[label]
        if names!=tuple(f.name for f in fields(cls)) or len(payload)!=len(names)+2:raise EvidenceError('replay evaluation schema mismatch')
        evaluation=dict(zip(names,payload[2:]));tag,values=self.get(evaluation['snapshot'])
        if tag!='R' or self.decode(values[0])!='strategy_factory.library_executor_v8.Snapshot':raise EvidenceError('replay snapshot schema mismatch')
        names=self.decode(values[1]);cls=old.trusted_types()['strategy_factory.library_executor_v8.Snapshot']
        if names!=tuple(f.name for f in fields(cls)) or len(values)!=len(names)+2:raise EvidenceError('replay snapshot field mismatch')
        result={name:bytes(self.ids[index]).hex() for name,index in zip(names,values[2:])}
        result.update({'evaluation.'+name:bytes(self.ids[evaluation[name]]).hex() for name in ('status','type','value')})
        return result


class Archive(old.Archive):
    def resolve(self):
        try:
            reader=Reader(self);result=reader.decode(self.manifest['root'])
            self.semantic_roots=reader.semantic_roots()
            reader.close()
            self.resolution_work=reader.counter[0];return result
        except EvidenceError:raise
        except (OSError,ValueError,KeyError,TypeError,IndexError) as exc:raise EvidenceError('stream resolution failed: '+str(exc)) from exc
    def resolve_record(self,index):
        try:
            reader=Reader(self);result=reader.decode(index);self.resolution_work=reader.counter[0];return result
        except EvidenceError:raise
        except (OSError,ValueError,KeyError,TypeError,IndexError) as exc:raise EvidenceError('localized resolution failed: '+str(exc)) from exc
