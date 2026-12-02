"""Opt-in offline CAS v1. Content integrity is not compilation authentication.

Only immutable compiler/dependency snapshots belong here. Existing receipts,
captures and admission gates deliberately do not resolve this new contract.
"""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import uuid

from .batch_manifest import identifier
from .local_tester import InstallationLock
from .validate_package import _file, _object

VERSION = 'sf-cas-reference-1'
FIELDS = {'schema_version', 'algorithm', 'sha256', 'size_bytes',
          'candidate_id', 'compilation_id', 'role', 'name'}


def _safe(path):
    # One lstat per ancestor covers both symlinks and Windows junctions. The
    # historical validator/pins remain unchanged; no repeated stat-follow pass.
    for part in (path, *path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('CAS reparse point rejected')


def validate_reference(ref):
    _object(ref, FIELDS, 'CAS reference')
    if ref['schema_version'] != VERSION or ref['algorithm'] != 'sha256':
        raise ValueError('unsupported CAS reference')
    if not isinstance(ref['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', ref['sha256']):
        raise ValueError('invalid CAS digest')
    if type(ref['size_bytes']) is not int or ref['size_bytes'] < 1:
        raise ValueError('invalid CAS size')
    for key in ('candidate_id', 'compilation_id', 'name'):
        identifier(ref[key])
    if ref['role'] not in ('compiler_snapshot', 'dependency_snapshot'):
        raise ValueError('only immutable input snapshots supported')
    return dict(ref)


def _encoded(ref):
    return json.dumps(ref, sort_keys=True, separators=(',', ':')).encode('utf-8')


class LegacyContentStore:
    """Single writer OS guard; busy writers fail closed without scheduling/retry.

    Quota covers all files, including staging, references and guard. Callers must
    reserve filesystem allocation/metadata headroom with min_free_bytes. No GC,
    migration, overwrite, link creation or native backend is provided.
    """
    def __init__(self, root, *, opt_in=False, max_bytes=1024**3,
                 max_object_bytes=128*1024**2, min_free_bytes=1024**3):
        if opt_in is not True:
            raise PermissionError('CAS requires explicit offline opt-in')
        for value in (max_bytes, max_object_bytes, min_free_bytes):
            if type(value) is not int or value < 0:
                raise ValueError('invalid CAS quota')
        self.root = Path(root).absolute()
        _safe(self.root)
        # A dedicated empty namespace is mandatory; never adopt historical files.
        self.root.mkdir(parents=True, exist_ok=True)
        self.max_bytes = max_bytes
        self.max_object_bytes = max_object_bytes
        self.min_free_bytes = min_free_bytes
        self.usage_bytes()  # reject a historical/foreign root before creating guard
        with self._guard():
            for name in ('objects', 'references', 'staging'):
                (self.root / name).mkdir(exist_ok=True)
            config = _encoded(dict(schema_version='sf-cas-store-1', max_bytes=max_bytes,
                max_object_bytes=max_object_bytes, min_free_bytes=min_free_bytes))
            self._publish('', 'store.json', config)
            self._budget(0)

    @contextmanager
    def _guard(self):
        _safe(self.root)
        guard = InstallationLock(self.root / 'writer')
        if not guard.enter_guard():
            raise BlockingIOError('CAS writer busy')
        try:
            self._transaction_usage = self.usage_bytes()
            yield
        finally:
            guard.close()

    def usage_bytes(self):
        total = 0
        def visit(folder):
            nonlocal total
            _safe(folder)
            with os.scandir(folder) as iterator:
                entries = list(iterator)
            for entry in entries:
                path = Path(entry.path)
                # CPython 3.11 Windows DirEntry.stat reports st_nlink=0.
                info = path.lstat() if os.name == 'nt' else entry.stat(follow_symlinks=False)
                if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                    raise ValueError('redirected CAS entry')
                if stat.S_ISDIR(info.st_mode):
                    if folder != self.root or path.name not in ('objects', 'references', 'staging'):
                        raise ValueError('unexpected CAS directory')
                    visit(path)
                elif stat.S_ISREG(info.st_mode):
                    if info.st_nlink != 1:
                        raise ValueError('hardlinked CAS file')
                    valid = (folder == self.root and path.name in ('writer.guard', 'store.json') or
                             folder == self.root / 'objects' and re.fullmatch('[0-9a-f]{64}', path.name) or
                             folder == self.root / 'references' and re.fullmatch('[0-9a-f]{64}\\.json', path.name) or
                             folder == self.root / 'staging' and re.fullmatch('[0-9a-f]{32}\\.pending', path.name))
                    if not valid:
                        raise ValueError('unexpected CAS file')
                    total += info.st_size
                else:
                    raise ValueError('nonregular CAS entry')
        visit(self.root)
        return total

    def _budget(self, extra):
        if self._transaction_usage + extra > self.max_bytes:
            raise ValueError('CAS storage quota exceeded')
        if shutil.disk_usage(self.root).free < self.min_free_bytes + extra:
            raise ValueError('CAS free space reserve exceeded')

    def _publish(self, folder, name, data):
        target = self.root / folder / name
        _safe(target)
        if target.exists():
            if target.stat().st_size != len(data) or _file(target.parent, name) != data:
                raise ValueError('CAS existing content differs; refusing replacement')
            return
        self._budget(len(data))
        pending = self.root / 'staging' / (uuid.uuid4().hex + '.pending')
        if hasattr(self,'_record_write'):
            self._record_write(pending.relative_to(self.root).as_posix())
        # Partial staging survives interruption and counts toward the quota.
        with pending.open('xb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        self._transaction_usage += len(data)
        if _file(pending.parent, pending.name) != data:
            raise ValueError('CAS staging integrity failure')
        if target.exists():
            raise ValueError('CAS unexpected publication collision')
        # On Windows rename refuses an existing destination. Other platforms rely
        # on the shared OS guard for cooperating writers (same-user attacks excluded).
        pending.rename(target)

    def put(self, data, *, candidate_id, compilation_id, role, name):
        if not isinstance(data, bytes) or not 0 < len(data) <= self.max_object_bytes:
            raise ValueError('invalid CAS object size/type')
        ref = validate_reference(dict(schema_version=VERSION, algorithm='sha256',
            sha256=hashlib.sha256(data).hexdigest(), size_bytes=len(data),
            candidate_id=candidate_id, compilation_id=compilation_id, role=role, name=name))
        raw = _encoded(ref)
        # Binding identity excludes digest: a published candidate/compilation slot
        # cannot be rebound to different bytes.
        slot = self._slot(ref)
        with self._guard():
            path = self.root / 'references' / slot
            if path.exists() and _file(path.parent, slot) != raw:
                raise ValueError('CAS reference substitution rejected')
            obj = self.root / 'objects' / ref['sha256']
            self._budget((0 if obj.exists() else len(data)) + (0 if path.exists() else len(raw)))
            self._publish('objects', ref['sha256'], data)
            self._publish('references', slot, raw)
        return ref

    @staticmethod
    def _slot(ref):
        binding = {k: ref[k] for k in ('candidate_id', 'compilation_id', 'role', 'name')}
        return hashlib.sha256(_encoded(binding)).hexdigest() + '.json'

    def read(self, reference):
        ref = validate_reference(reference)
        with self._guard():
            if _file(self.root / 'references', self._slot(ref)) != _encoded(ref):
                raise ValueError('CAS reference mismatch')
            path = self.root / 'objects' / ref['sha256']
            _safe(path)
            if path.stat().st_size != ref['size_bytes'] or ref['size_bytes'] > self.max_object_bytes:
                raise ValueError('CAS content size mismatch')
            data = _file(self.root / 'objects', ref['sha256'])
            if len(data) != ref['size_bytes'] or hashlib.sha256(data).hexdigest() != ref['sha256']:
                raise ValueError('CAS content integrity failure')
            return data

    def store_validated_inputs(self, package, receipt, *, compilation_id):
        """Read-only adapter over the historical validator, not a receipt upgrade.

        Leaves all historical bytes intact. The caller's compilation ID is only
        traceability metadata; it is never evidence of a new invocation.
        """
        from .compile_receipt import validate_compile_receipt
        from .validate_package import _json
        result = validate_compile_receipt(package, receipt)
        root = Path(receipt).absolute().parent
        _safe(root)
        raw = _file(root, Path(receipt).name)
        if hashlib.sha256(raw).hexdigest() != result['receipt_sha256']:
            raise ValueError('receipt changed during CAS import')
        record = _json(raw)
        inputs = [('compiler_snapshot', 'compiler', record['compiler']['executable'])]
        inputs += [('dependency_snapshot', f'dependency_{i:04}', d['artifact'])
                   for i, d in enumerate(record['dependencies'])]
        refs = []
        for role, name, artifact in inputs:
            _safe(root / artifact['path'])
            data = _file(root, artifact['path'])
            if hashlib.sha256(data).hexdigest() != artifact['sha256']:
                raise ValueError('snapshot changed during CAS import')
            refs.append(self.put(data, candidate_id=result['candidate']['candidate_id'],
                compilation_id=compilation_id, role=role, name=name))
        return refs


# The v1 reference/store contracts remain unchanged. New roots and explicit
# reopens use the audited incremental implementation; historical files stay put.
from .content_index import IndexedStoreMixin


class ContentStore(IndexedStoreMixin, LegacyContentStore):
    pass
