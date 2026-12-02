"""Sequential synthetic CAS measurement; never compiles or admits candidates."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import tempfile
import time

from .content_store import ContentStore


def allocated_bytes(path):
    if os.name == 'nt':
        api = ctypes.WinDLL('kernel32', use_last_error=True)
        class StandardInfo(ctypes.Structure):
            _fields_ = [('allocation', ctypes.c_int64), ('end', ctypes.c_int64),
                        ('links', ctypes.c_uint32), ('delete_pending', ctypes.c_ubyte),
                        ('directory', ctypes.c_ubyte)]
        create = api.CreateFileW
        create.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
                          ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        create.restype = ctypes.c_void_p
        get = api.GetFileInformationByHandleEx
        get.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
        get.restype = ctypes.c_int
        close = api.CloseHandle
        close.argtypes = [ctypes.c_void_p]
        handle = create(str(path.absolute()), 0, 7, None, 3, 0, None)
        if handle == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            info = StandardInfo()
            if not get(handle, 1, ctypes.byref(info), ctypes.sizeof(info)):
                raise ctypes.WinError(ctypes.get_last_error())
            return info.allocation
        finally:
            close(handle)
    return path.stat().st_blocks * 512


def inventory(root):
    files = [p for p in root.rglob('*') if p.is_file()]
    return dict(files=len(files), logical_bytes=sum(p.stat().st_size for p in files),
                allocated_file_bytes=sum(allocated_bytes(p) for p in files))


def measure(count):
    # Scaled fixtures: not a copy/benchmark of the native 70,224,264-byte binary.
    inputs = [hashlib.shake_256(b'synthetic compiler').digest(256*1024),
              hashlib.shake_256(b'synthetic dependency').digest(16*1024)]
    with tempfile.TemporaryDirectory(prefix='sf_o11_measure_') as tmp:
        root = Path(tmp)
        baseline = root / 'baseline'
        baseline.mkdir()
        start = time.perf_counter()
        for i in range(count):
            folder = baseline / f'c{i}'
            folder.mkdir()
            for j, data in enumerate(inputs):
                with (folder / f'{j}.snapshot').open('xb') as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
        baseline_write = time.perf_counter() - start
        start = time.perf_counter()
        for i in range(count):
            for j, data in enumerate(inputs):
                if (baseline / f'c{i}' / f'{j}.snapshot').read_bytes() != data:
                    raise ValueError('baseline corruption')
        baseline_read = time.perf_counter() - start
        store = ContentStore(root / 'cas', opt_in=True, min_free_bytes=64*1024**2)
        refs = []
        start = time.perf_counter()
        for i in range(count):
            for j, data in enumerate(inputs):
                refs.append(store.put(data, candidate_id=f'c{i}', compilation_id=f'compile_{i}',
                    role='compiler_snapshot' if j == 0 else 'dependency_snapshot', name=f'input_{j}'))
        cas_write = time.perf_counter() - start
        start = time.perf_counter()
        for index, ref in enumerate(refs):
            if store.read(ref) != inputs[index % 2]:
                raise ValueError('CAS corruption')
        cas_read = time.perf_counter() - start
        scans = store.reconciliation_count
        start = time.perf_counter()
        reconciliation = store.reconcile()
        reconciliation_seconds = time.perf_counter() - start
        b, c = inventory(baseline), inventory(store.root)
        store.close()
        return dict(candidates=count, baseline=b, cas=c,
            allocated_saving_percent=100*(1-c['allocated_file_bytes']/b['allocated_file_bytes']),
            baseline_write_seconds=baseline_write, baseline_read_seconds=baseline_read,
            cas_write_seconds=cas_write, cas_verified_read_seconds=cas_read,
            full_scans_before_explicit_audit=scans,
            explicit_reconciliation_seconds=reconciliation_seconds,
            reconciled_logical_bytes=reconciliation['logical_bytes'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    results = []
    for count in (32, 100, 1000):
        result = measure(count)
        results.append(result)
        print(json.dumps(result), flush=True)
    report = dict(schema_version='sf-o11-storage-measurement-2', synthetic=True,
        native_homologation=False, platform=platform.platform(), python=platform.python_version(),
        fixture_bytes=dict(compiler=256*1024, dependency=16*1024), results=results,
        allocation_method='GetFileInformationByHandleEx/FileStandardInfo.AllocationSize' if os.name == 'nt' else 'st_blocks',
        limitations=['warm cache; one sequential sample per size',
            'allocation includes file streams; excludes directory/MFT metadata',
            'baseline read compares bytes; CAS read also verifies binding and SHA-256',
            'scaled synthetic snapshots; no EX5, logs or native workload'])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    main()
