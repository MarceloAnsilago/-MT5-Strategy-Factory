"""Bounded sequential measurement of historical snapshot bytes, never execution."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import statistics
import tempfile
import time

from .content_store import ContentStore, _safe
from .content_store_benchmark import inventory, allocated_bytes
from .validate_package import _file


def distribution(values):
    values=sorted(values)
    if not values:return dict(n=0,median_seconds=None,p95_seconds=None)
    return dict(n=len(values),median_seconds=statistics.median(values),
                p95_seconds=values[math.ceil(.95*len(values))-1],
                total_seconds=sum(values),p95_method='nearest_rank')


def measure(output, *, max_seconds=900, max_disk_bytes=512*1024**2, min_free_bytes=2*1024**3):
    started=time.perf_counter()
    if type(max_seconds) is not int or not 1<=max_seconds<=900:
        raise ValueError('explicit time budget must be 1..900 seconds')
    if type(max_disk_bytes) is not int or not 256*1024**2<=max_disk_bytes<=512*1024**2:
        raise ValueError('explicit disk budget must be 256..512 MiB')
    output=Path(output).absolute();_safe(output)
    if output.exists():raise FileExistsError(output)
    repo=Path(__file__).resolve().parents[1]
    anchors=json.loads((repo/'docs/SF_O11_STORAGE_VALIDATION.json').read_text(encoding='utf-8'))['historical_hashes']
    compiler=next(Path(p) for p in anchors if 'SFO10Pilot' in p and p.endswith('compiler.snapshot'))
    folder=compiler.parent;_safe(folder)
    receipt=json.loads(_file(folder,'receipt.json'))
    inputs=[receipt['compiler']['executable']]+[d['artifact'] for d in receipt['dependencies']]
    payloads=[]
    sources=[]
    for item in inputs:
        path=folder/item['path'];_safe(path)
        raw=_file(folder,item['path']);digest=hashlib.sha256(raw).hexdigest()
        if digest!=item['sha256'] or anchors.get(str(path))!=digest:
            raise ValueError('historical snapshot anchor mismatch')
        payloads.append(raw)
        sources.append(dict(role='compiler' if not sources else 'dependency',
            sha256=digest,size_bytes=len(raw),allocated_bytes=allocated_bytes(path)))
    approved=json.loads((repo/'config/tester/sf_o10.compile_policy.offline.json').read_text())['approved_compilers'][0]
    if sources[0]['sha256']!=approved['sha256']:
        raise ValueError('measured compiler is not the pinned snapshot')
    logical_per_copy=sum(len(p) for p in payloads)
    physical_per_copy=sum(s['allocated_bytes'] for s in sources)
    def check_time():
        if time.perf_counter()-started>max_seconds:
            raise TimeoutError('representative measurement time budget exhausted')
    results=[]
    with tempfile.TemporaryDirectory(prefix='sf_o11_3a_measure_') as temporary:
        root=Path(temporary)
        if shutil.disk_usage(root).free<min_free_bytes+max_disk_bytes:
            raise ValueError('measurement disk reservation unavailable')
        store=ContentStore(root/'cas',opt_in=True,max_bytes=max_disk_bytes,
                           min_free_bytes=min_free_bytes)
        try:
            first=0
            for target in (32,100,1000):
                write_times=[];fresh_times=[];dedup_times=[];candidate_times=[]
                compiler_writes=[];compiler_fresh=[];compiler_dedup=[];dependency_writes=[]
                phase_start=time.perf_counter()
                last_refs=[]
                for candidate in range(first,target):
                    check_time()
                    candidate_start=time.perf_counter();last_refs=[]
                    for index,data in enumerate(payloads):
                        tick=time.perf_counter()
                        ref=store.put(data,candidate_id=f'c{candidate}',compilation_id=f'i{candidate}',
                            role='compiler_snapshot' if index==0 else 'dependency_snapshot',name=f'input_{index}')
                        elapsed=time.perf_counter()-tick
                        write_times.append(elapsed)
                        if index==0:
                            compiler_writes.append(elapsed)
                            (compiler_fresh if candidate==0 else compiler_dedup).append(elapsed)
                        else:dependency_writes.append(elapsed)
                        (fresh_times if candidate==0 else dedup_times).append(elapsed)
                        last_refs.append(ref)
                    candidate_times.append(time.perf_counter()-candidate_start)
                    if (candidate+1)%50==0:
                        print(json.dumps(dict(progress_candidates=candidate+1,
                            elapsed_seconds=time.perf_counter()-started)),flush=True)
                write_elapsed=time.perf_counter()-phase_start
                read_times=[];compiler_reads=[]
                for _ in range(20):
                    for index,ref in enumerate(last_refs):
                        check_time()
                        tick=time.perf_counter();data=store.read(ref)
                        elapsed=time.perf_counter()-tick
                        if data!=payloads[index]:raise ValueError('verified read bytes mismatch')
                        read_times.append(elapsed)
                        if index==0:compiler_reads.append(elapsed)
                reconciliations=[]
                for _ in range(5):
                    check_time()
                    tick=time.perf_counter();audit=store.reconcile()
                    reconciliations.append(time.perf_counter()-tick)
                actual=inventory(store.root)
                if actual['logical_bytes']>max_disk_bytes or actual['allocated_file_bytes']>max_disk_bytes:
                    raise ValueError('measurement physical/logical disk budget exceeded')
                row=dict(candidates=target,new_candidates=target-first,objects=len(payloads),
                    references=target*len(payloads),phase_write_seconds=write_elapsed,
                    writes=distribution(write_times),fresh_object_writes=distribution(fresh_times),
                    deduplicated_writes=distribution(dedup_times),candidate_writes=distribution(candidate_times),
                    compiler_writes=distribution(compiler_writes),compiler_fresh_writes=distribution(compiler_fresh),
                    compiler_dedup_writes=distribution(compiler_dedup),dependency_writes=distribution(dependency_writes),
                    verified_reads=distribution(read_times),compiler_verified_reads=distribution(compiler_reads),
                    reconciliations=distribution(reconciliations),cas=actual,
                    journal_bytes=(store.root/'index.jsonl').stat().st_size,
                    audit_sequence=audit['audit_sequence'],audit_head=audit['audit_head'],
                    baseline_projected_logical_bytes=target*logical_per_copy,
                    baseline_projected_allocated_bytes=target*physical_per_copy,
                    projected_allocated_saving_percent=100*(1-actual['allocated_file_bytes']/(target*physical_per_copy)))
                results.append(row)
                print(json.dumps(dict(completed_candidates=target,cas=actual,
                    candidate_writes=row['candidate_writes'],compiler_reads=row['compiler_verified_reads'],
                    reconciliation=row['reconciliations'])),flush=True)
                first=target
        finally:store.close()
    report=dict(schema_version='sf-o11-3a-representative-measurement-1',
        budget=dict(max_seconds=max_seconds,max_logical_and_allocated_file_bytes=max_disk_bytes,
                    min_free_bytes=min_free_bytes,parallelism=1),
        actual_elapsed_seconds=time.perf_counter()-started,sources=sources,results=results,
        code_sha256={name:hashlib.sha256((repo/'strategy_factory'/name).read_bytes()).hexdigest()
            for name in ('content_store.py','content_index.py','cas_representative_benchmark.py')},
        native_compilations=0,backtests=0,limitations=[
            'Actual historical bytes; only one persistent CAS object per distinct content.',
            'Baseline for N candidates is a labelled projection from actual source allocation, not N physical copies.',
            'Allocation measures file streams, excluding directory/MFT metadata.',
            'Warm local filesystem/cache; P95 is empirical nearest-rank with disclosed sample size.',
            'Five reconciliation samples per milestone; not a statistical tail guarantee.',
            'New-candidate write samples are cumulative increments 32, 68, 900; not independent cold-store trials.'])
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8') as stream:json.dump(report,stream,indent=2);stream.write('\n')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--max-seconds',type=int,required=True)
    args=parser.parse_args()
    measure(args.output,max_seconds=args.max_seconds)


if __name__=='__main__':main()
