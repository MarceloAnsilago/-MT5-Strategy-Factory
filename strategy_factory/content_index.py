"""Recoverable append-only quota index. Never substitutes for payload hashing."""
from contextlib import contextmanager
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import uuid

from .local_tester import InstallationLock
from .validate_package import _file


class ChangeWatch:
    """Windows recursive size/write/name/attribute notifications, no worker thread.

    Other platforms conservatively reconcile on each operation.
    """
    def __init__(self, root):
        self.handle = None
        self.handles = []
        if os.name == 'nt':
            self.api = ctypes.WinDLL('kernel32', use_last_error=True)
            self.api.FindFirstChangeNotificationW.argtypes = [ctypes.c_wchar_p, ctypes.c_int, ctypes.c_uint32]
            self.api.FindFirstChangeNotificationW.restype = ctypes.c_void_p
            for name in ('FindNextChangeNotification', 'FindCloseChangeNotification'):
                getattr(self.api, name).argtypes = [ctypes.c_void_p]
                getattr(self.api, name).restype = ctypes.c_int
            self.api.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            self.api.WaitForSingleObject.restype = ctypes.c_uint32
            # Include root metadata writes even if an external caller restores
            # timestamps. The guard does not write after its initial creation.
            for path, recursive, flags in [(root, False, 0x11f)] + [
                    (root/name, True, 0x11f) for name in ('objects','references','staging')]:
                handle = self.api.FindFirstChangeNotificationW(str(path), recursive, flags)
                if handle == ctypes.c_void_p(-1).value:
                    self.close()
                    raise ctypes.WinError(ctypes.get_last_error())
                self.handles.append(handle)
            self.handle = self.handles[0]

    def changed(self):
        if self.handle is None:
            return True
        changed = False
        for handle in self.handles:
            status = self.api.WaitForSingleObject(handle, 0)
            if status not in (0, 258):
                raise OSError('CAS change notification failed')
            changed |= status == 0
        return changed

    def reset(self):
        for handle in self.handles:
            for _ in range(64):
                status = self.api.WaitForSingleObject(handle, 0)
                if status == 258:
                    break
                if status != 0 or not self.api.FindNextChangeNotification(handle):
                    raise OSError('CAS notification reset failed')
            else:
                raise OSError('CAS filesystem did not become quiescent')

    def close(self):
        for handle in self.handles:
            self.api.FindCloseChangeNotification(handle)
        self.handles = []
        self.handle = None

    def __del__(self):
        self.close()


class IndexedStoreMixin:
    def __init__(self, *args, **kwargs):
        self._ready = False
        self._entries = {}
        self._head = '0'*64
        self._seq = 0
        self._tail = b''
        self.reconciliation_count = 0
        # Parent initialization publishes configuration under the same guard.
        super().__init__(*args, **kwargs)
        self._watch = ChangeWatch(self.root)
        with self._guard():
            pass

    def _scan(self):
        from .content_store import _safe, validate_reference, _encoded
        self.reconciliation_count += 1
        files = {}
        for folder in (self.root, self.root/'objects', self.root/'references', self.root/'staging'):
            _safe(folder)
            if not folder.exists():
                continue
            for path in folder.iterdir():
                _safe(path)
                if folder == self.root and path.name in ('objects', 'references', 'staging') and path.is_dir():
                    continue
                if not path.is_file() or path.stat().st_nlink != 1:
                    raise ValueError('unsafe indexed CAS entry')
                relative = path.relative_to(self.root).as_posix()
                valid = (relative in ('store.json', 'writer.guard', 'index.jsonl') or
                    re.fullmatch(r'objects/[0-9a-f]{64}', relative) or
                    re.fullmatch(r'references/[0-9a-f]{64}\.json', relative) or
                    re.fullmatch(r'staging/[0-9a-f]{32}\.pending', relative))
                if not valid:
                    raise ValueError('unknown indexed CAS file')
                if relative == 'writer.guard':
                    files[relative] = (path.stat().st_size, None)
                    continue  # its byte is locked by this guard on Windows
                if folder in (self.root/'objects', self.root/'staging'):
                    size = path.stat().st_size
                    if folder == self.root/'staging':
                        files[relative] = (size, None)
                        continue
                    if not 0 < size <= self.max_object_bytes:
                        raise ValueError('CAS object size exceeds contract')
                    digest = hashlib.sha256()
                    with path.open('rb') as stream:
                        for block in iter(lambda: stream.read(1024*1024), b''):
                            digest.update(block)
                    if digest.hexdigest() != path.name:
                        raise ValueError('CAS object corruption during reconciliation')
                    files[relative] = (size, digest.hexdigest())
                    continue
                data = _file(folder, path.name)
                digest = hashlib.sha256(data).hexdigest()
                if folder == self.root/'references':
                    ref = validate_reference(json.loads(data))
                    if data != _encoded(ref) or self._slot(ref) != path.name:
                        raise ValueError('CAS reference corruption during reconciliation')
                    if files.get('objects/'+ref['sha256']) != (ref['size_bytes'],ref['sha256']):
                        raise ValueError('CAS dangling or corrupted binding')
                files[relative] = (len(data), digest)
        return files

    def usage_bytes(self):
        # Explicit audit remains available. Normal hot operations use counters.
        return sum(size for size, _ in self._scan().values())

    def _load_index(self):
        from .content_store import _encoded
        path = self.root/'index.jsonl'
        entries = {}
        seq, head = 0, '0'*64
        self._tail = b''
        old_seen = self._seq == 0
        if path.exists():
            raw = _file(self.root, 'index.jsonl')
            if not raw:
                raise ValueError('empty CAS index rejected')
            # A torn tail can be audited after payload reconciliation; committed
            # malformed records fail closed. No evidence is truncated.
            lines = raw.splitlines(keepends=True)
            damaged = None
            for index, line in enumerate(lines):
                if not line.endswith(b'\n'):
                    if damaged is not None:
                        raise ValueError('repeated torn CAS recovery requires explicit review')
                    self._tail = line
                    break
                if index+1 < len(lines):
                    try:
                        following = json.loads(lines[index+1])
                    except (ValueError, UnicodeError):
                        following = {}
                    if (following.get('phase') == 'recovery' and
                        following.get('digest') == hashlib.sha256(line[:-1]).hexdigest()):
                        damaged = line[:-1]
                        continue
                try:
                    record = json.loads(line)
                except (ValueError, UnicodeError):
                    if damaged is not None or index+1 >= len(lines):
                        raise ValueError('corrupted CAS index record')
                    damaged = line[:-1]  # newline added by recovery, original tail preserved
                    continue
                digest = record.pop('hash')
                if (set(record) != {'seq','previous','phase','path','size','digest'} or
                    record['seq'] != seq+1 or record['previous'] != head or
                    hashlib.sha256(_encoded(record)).hexdigest() != digest or
                    record['phase'] not in ('intent','commit','recovery')):
                    raise ValueError('CAS index audit chain mismatch')
                relative = record['path']
                if record['phase'] == 'recovery':
                    if (damaged is None or relative != 'index-tail' or record['size'] != len(damaged) or
                        record['digest'] != hashlib.sha256(damaged).hexdigest()):
                        raise ValueError('CAS recovery audit mismatch')
                    damaged = None
                elif damaged is not None or not (relative == 'store.json' or re.fullmatch(r'(?:objects/[0-9a-f]{64}|references/[0-9a-f]{64}\.json)', relative)):
                    raise ValueError('unsafe CAS index path')
                value = (record['size'], record['digest'], record['phase'])
                prior = entries.get(relative)
                if prior and prior[:2] != value[:2]:
                    raise ValueError('CAS index rebinding rejected')
                if record['phase'] != 'recovery':
                    entries[relative] = value
                seq, head = record['seq'], digest
                if seq == self._seq:
                    if head != self._head:
                        raise ValueError('CAS index anchor changed')
                    old_seen = True
        if not old_seen:
            raise ValueError('CAS index rollback')
        if path.exists() and not seq:
            raise ValueError('CAS index lacks an atomic bootstrap')
        self._entries, self._seq, self._head = entries, seq, head

    def _append(self, phase, relative, size, digest):
        from .content_store import _encoded, _safe
        record = dict(seq=self._seq+1, previous=self._head, phase=phase,
                      path=relative, size=size, digest=digest)
        head = hashlib.sha256(_encoded(record)).hexdigest()
        raw = (b'\n' if phase == 'recovery' else b'') + _encoded(dict(record, hash=head)) + b'\n'
        self._budget(len(raw))
        path = self.root/'index.jsonl'
        _safe(path)
        if path.exists() and path.stat().st_nlink != 1:
            raise ValueError('hardlinked CAS index')
        with path.open('ab') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        self._transaction_usage += len(raw)
        self._seq, self._head = record['seq'], head
        if phase != 'recovery':
            self._entries[relative] = (size, digest, phase)
        else:
            self._tail = b''

    def _reconcile(self):
        self._load_index()
        files = self._scan()
        self._transaction_usage = sum(size for size, _ in files.values())
        for relative, (size, digest, phase) in self._entries.items():
            actual = files.get(relative)
            if actual is None and phase == 'intent':
                continue
            if actual != (size, digest):
                raise ValueError('CAS indexed artifact missing or altered')
        for relative, (size, digest) in files.items():
            if relative.startswith(('staging/',)) or relative in ('writer.guard','index.jsonl'):
                continue
            if relative not in self._entries:
                if self._seq:
                    raise ValueError('unindexed CAS artifact rejected')
        # Bootstrap a v1 root atomically, after full byte verification. A crash
        # cannot leave a partially seeded index that adopts arbitrary new files.
        if not self._seq and not (self.root/'index.jsonl').exists():
            self._bootstrap_index(files)
        if self._tail:
            self._append('recovery', 'index-tail', len(self._tail), hashlib.sha256(self._tail).hexdigest())
        self._ready = True

    def _bootstrap_index(self, files):
        from .content_store import _encoded
        lines=[]
        entries={}
        seq,head=0,'0'*64
        for relative,(size,digest) in sorted(files.items()):
            if relative != 'store.json' and not relative.startswith(('objects/','references/')):
                continue
            record=dict(seq=seq+1,previous=head,phase='commit',path=relative,size=size,digest=digest)
            head=hashlib.sha256(_encoded(record)).hexdigest()
            lines.append(_encoded(dict(record,hash=head))+b'\n')
            seq+=1
            entries[relative]=(size,digest,'commit')
        raw=b''.join(lines)
        self._budget(len(raw))
        pending=self.root/'staging'/(uuid.uuid4().hex+'.pending')
        with pending.open('xb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        if _file(pending.parent,pending.name)!=raw:
            raise ValueError('CAS bootstrap index staging mismatch')
        pending.rename(self.root/'index.jsonl')
        self._transaction_usage+=len(raw)
        self._entries,self._seq,self._head=entries,seq,head

    @contextmanager
    def _guard(self):
        from .content_store import _safe
        _safe(self.root)
        guard = InstallationLock(self.root/'writer')
        if not guard.enter_guard():
            raise BlockingIOError('CAS writer busy')
        try:
            if not hasattr(self, '_watch'):
                self._transaction_usage = self.usage_bytes()
            elif not self._ready or self._watch.changed() or self._root_state != self._metadata_state():
                self._reconcile()
            else:
                for folder in ('objects', 'references', 'staging'):
                    _safe(self.root/folder)
            yield
        except BaseException:
            self._ready = False
            raise
        finally:
            try:
                if hasattr(self, '_watch'):
                    self._watch.reset()
                    self._root_state = self._metadata_state()
            except BaseException:
                self._ready = False
                raise
            finally:
                guard.close()

    def _metadata_state(self):
        from .content_store import _safe
        result = [self.root.stat().st_ino]
        for name in ('store.json','index.jsonl'):
            path = self.root/name
            _safe(path)
            info = path.stat()
            if info.st_nlink != 1:
                raise ValueError('hardlinked CAS metadata')
            result.append((info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns))
        return result

    def _publish(self, folder, name, data):
        if not hasattr(self, '_watch'):
            return super()._publish(folder, name, data)
        relative = (Path(folder)/name).as_posix()
        digest = hashlib.sha256(data).hexdigest()
        prior = self._entries.get(relative)
        if prior and prior[:2] != (len(data), digest):
            raise ValueError('indexed CAS replacement rejected')
        if not (self.root/relative).exists():
            # Reserve payload plus both audit records before changing anything.
            self._budget(len(data) + 1024)
            self._append('intent', relative, len(data), digest)
        super()._publish(folder, name, data)
        if not prior or prior[2] != 'commit':
            self._append('commit', relative, len(data), digest)

    def reconcile(self):
        self._ready = False
        with self._guard():
            self._budget(0)
        return dict(schema_version='sf-cas-reconciliation-1', entries=len(self._entries),
                    audit_sequence=self._seq, audit_head=self._head,
                    logical_bytes=self._transaction_usage)

    def close(self):
        if hasattr(self, '_watch'):
            self._watch.close()
