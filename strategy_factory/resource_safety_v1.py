"""Windows physical checkpoint guards; no continuous preemption."""
from time import perf_counter
import ctypes
from ctypes import wintypes
import os

def physical():
    if os.name!='nt': return dict(available=False,reason='Windows counters unavailable')
    class Memory(ctypes.Structure):
        _fields_=[('length',wintypes.DWORD),('load',wintypes.DWORD)]+[(name,ctypes.c_ulonglong) for name in
            ('total_ram','available_ram','total_page','available_page','total_virtual','available_virtual','extended')]
    class Process(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('faults',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in
            ('peak_working_set','working_set','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile','private')]
    memory=Memory();memory.length=ctypes.sizeof(memory)
    process=Process();process.cb=ctypes.sizeof(process)
    kernel=ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype=wintypes.HANDLE
    psapi=ctypes.windll.psapi
    psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Process),wintypes.DWORD]
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(memory)) or not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(process),process.cb):
        return dict(available=False,reason='Windows counter failure')
    return dict(available=True,total_ram=memory.total_ram,available_ram=memory.available_ram,
        memory_load_percent=memory.load,working_set=process.working_set,
        peak_working_set=process.peak_working_set,private_bytes=process.private,
        peak_pagefile_bytes=process.peak_pagefile)


def safety(start):
    sample=physical()
    if not sample['available']: raise RuntimeError('physical safety instrumentation required')
    if sample['available_ram']<512*1048576: raise RuntimeError('safety: free RAM below 512 MiB')
    if sample['private_bytes']>256*1048576: raise RuntimeError('safety: process private bytes above 256 MiB')
    if perf_counter()-start>120: raise RuntimeError('safety: sequence wall time above 120 seconds')
    return sample
