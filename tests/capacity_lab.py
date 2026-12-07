"""E.3 TEST LAB ONLY. No class/global patch, financial rule or production API.

Approved model instances remain untouched. Bind resource validators to private
clones; all selection, transition, publication and evidence methods stay approved.
"""
from copy import copy
from dataclasses import dataclass, replace
from types import MethodType
from time import perf_counter
import ctypes
from ctypes import wintypes
import os

from strategy_factory import order_controls_v1 as controls

e, n, d, c, b, events = controls.evidence, controls.n, controls.d, controls.c, controls.b, controls.events
VERSION = 'sf-capacity-lab-1'


@dataclass(frozen=True)
class Profile:
    name: str
    records: int
    work: int
    entries: int
    bytes: int
    experiment_work: int

    @property
    def limits(self): return self.records,self.work,self.entries,self.bytes


CURRENT=Profile('current-test-reference',256,2000000,100000,1048576,2000000)
RECORDS_ONLY=Profile('records-only-negative-control',1024,2000000,100000,1048576,2000000)
BALANCED=Profile('balanced-test-only',1024,4000000,200000,4194304,64000000)
PROFILES=(CURRENT,RECORDS_ONLY,BALANCED)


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


def _validate(instance):
    if instance._e3_profile not in PROFILES: raise ValueError('unrecognized isolated profile')
    for value,maximum in zip(instance._limits,instance._e3_profile.limits):
        if type(value) is not int or not 1<=value<=maximum:
            raise ValueError('laboratory profile exceeded')


def _budget(instance):
    _validate(instance)
    budget=events.Budget(0,instance._limits[1],instance._limits[2],instance._limits[3])
    # Retained checkpoint snapshots coexist with the live head. Charge each old
    # head conservatively, not just the small descriptor, with unchanged rates.
    for checkpoint in getattr(instance,'_e3_checkpoints',()):
        c._charge(budget,checkpoint.header)
        if checkpoint.head is not instance._head:
            c._charge(budget,instance._material(checkpoint.head))
            budget.charge(entries=64*instance._record_count(checkpoint.head))
        budget.references+=1
    return budget


def _extend(instance,prior,extension,budget):
    book=e.Model._extend(instance,prior,extension,budget)
    book._e3_profile=instance._e3_profile
    book._validate_limits=MethodType(_validate,book)
    book._budget=MethodType(_budget,book)
    return book


def laboratory(source,profile,*,opt_in=False):
    if opt_in is not True or profile not in PROFILES:
        raise ValueError('explicit TEST LAB profile opt-in required')
    # A reconstruction still uses its unchanged approved constraints. Alternate
    # limits apply only after the small original source has been verified.
    model=controls.Model(source,opt_in=True)
    return bind(model,profile)


def bind(model,profile):
    candidate=copy(model)
    candidate._e3_profile=profile
    candidate._limits=profile.limits
    candidate._budget=MethodType(_budget,candidate)
    candidate._extend=MethodType(_extend,candidate)
    return candidate


@dataclass(frozen=True)
class Checkpoint:
    header: tuple
    head: object
    anchor: str


def checkpoint(model):
    budget=model._budget()
    model._resident(budget,model._head)
    if model._integrity(budget,model._head)!=model._seal:
        raise ValueError('checkpoint source/head mismatch')
    segments=model.segments(budget)
    header=(VERSION,model._e3_profile,model.reference,model._seal,len(model._head.records),segments)
    c._charge(budget,header)
    cp=Checkpoint(header,model._head,events.digest(events.plain(header)))
    return cp,dict(c._cost(budget))


def resume(model,cp,*,trusted_anchor):
    if type(cp) is not Checkpoint or cp.anchor!=trusted_anchor or cp.anchor!=events.digest(events.plain(cp.header)):
        raise ValueError('checkpoint trusted anchor mismatch')
    if cp.header[:3]!=(VERSION,model._e3_profile,model.reference):
        raise ValueError('foreign checkpoint profile/source')
    candidate=bind(model,model._e3_profile)
    candidate._head,candidate._seal=cp.head,cp.header[3]
    candidate._e3_checkpoints=(cp,)
    budget=candidate._budget()
    candidate._resident(budget,candidate._head)
    if candidate._integrity(budget,candidate._head)!=candidate._seal:
        raise ValueError('checkpoint retained material corrupted')
    if candidate.segments(budget)!=cp.header[5] or len(candidate._head.records)!=cp.header[4]:
        raise ValueError('checkpoint segments mismatch')
    return candidate,dict(c._cost(budget))


def verify_extension(model,cp):
    budget=model._budget()
    model._resident(budget,model._head)
    if model._integrity(budget,model._head)!=model._seal:
        raise ValueError('extension material mismatch')
    segments=model.segments(budget)
    if segments[:cp.header[4]]!=cp.header[5]:
        raise ValueError('extension changed trusted prefix')
    return dict(verified=True,new_segments=len(segments)-cp.header[4],cost=dict(c._cost(budget)))


def apply(model,command,tape):
    return model.control(command,tape) if type(command) is controls.Command else model.admit(command,tape) if type(command) is d.Admission else model.evaluate(command,tape)


def replay(source,operations,expected,profile):
    model=laboratory(source,profile,opt_in=True)
    work=dict(model.creation_cost)['work'];results=[];start=perf_counter()
    for command,tape in operations:
        try:safety(start)
        except RuntimeError as exc:return dict(verified=False,reason=str(exc),work=work)
        if work>=profile.experiment_work:
            return dict(verified=False,reason='experiment work budget',work=work)
        model._limits=(profile.records,min(profile.work,profile.experiment_work-work),profile.entries,profile.bytes)
        result=apply(model,command,tape)
        results.append(result);work+=dict(result.cost)['work']
        if result.status=='blocked':
            return dict(verified=False,reason=result.reason,work=work)
    return dict(verified=tuple(replace(r,cost=()) for r in results)==tuple(replace(r,cost=()) for r in expected),
        work=work,states=model.states,pools=model.pools,model=model)
