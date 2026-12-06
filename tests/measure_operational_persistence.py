"""Small D acceptance measurements, not a scale benchmark or repeat of C."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_operational_transitions as f
from strategy_factory import operational_persistence_v1 as p


def write(name,value):
    (ROOT/'docs'/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def measure():
    req,d,decisions=f.TransitionsAcceptance().sequence()
    with TemporaryDirectory() as tmp:
        store=p.Store(Path(tmp)/'operational.db',opt_in=True);live=store.create(d,req.consumer)
        creation=dict(store.last_cost);initial=live.head;rows=[]
        for n,decision in enumerate(decisions):
            started=time.perf_counter();out=live.publish(decision,'sequence_'+str(n),expected_head=live.head)
            assert out.status=='committed'
            rows.append(dict(index=n+1,phase=live.state.phase,head=live.head,transition=out.transition_identity,
                             cost=dict(live.last_cost),seconds=time.perf_counter()-started,physical_db_bytes=store.path.stat().st_size))
        view=store.inspect(d,req.consumer,expected_head=live.head);inspection=dict(store.last_cost)
        started=time.perf_counter();restored=store.restore(d,req.consumer,expected_head=live.head)
        restoration=dict(store.last_cost);restoration_seconds=time.perf_counter()-started
        assert restored.state==live.state and restored.records==live.records and restored.events==live.events
        assert restored.receipts==live.receipts and restored.state.phase=='waiting' and len(restored.events)==2
        retry=restored.publish(decisions[-1],'sequence_3',expected_head=initial)
        assert retry.status=='already_committed';retry_cost=dict(restored.last_cost)
        replay=dict(version='sf-operational-persistence-replay-1',verified=True,full_source_backed_semantic_replay=True,
                    initial_head=initial,final_head=restored.head,state=p.events.plain(restored.state),
                    transition_identities=[r.identity for r in restored.receipts],
                    records=len(restored.records),consumptions=len(restored.events),signals=len(restored.signals),
                    phases=[r['phase'] for r in rows],snapshot_sha256=view.snapshot_sha256,integrity=view.integrity,
                    duplicate_retry_status=retry.status,no_additional_transition=restored.sequence==4,
                    order=[r.rule for r in restored.receipts])
    prior=ROOT/'docs/SF_O12_7C_COST.json'
    cost=dict(version='sf-operational-persistence-cost-1',date='2026-12-06',scope='small synthetic integral-runtime acceptance; no scale benchmark',
        units='modeled work/entries/canonical bytes; wall time diagnostic only; not process RSS',
        limits=dict(work=2000000,entries=100000,canonical_storage_and_working_peak_bytes=1048576,records=256,
                    references=4096,database_physical_bytes=p.MAX_DB_BYTES,commits_per_namespace=p.MAX_COMMITS,
                    sources_per_namespace=p.MAX_SOURCES,namespaces=p.MAX_NAMESPACES),
        prior_C=dict(path='docs/SF_O12_7C_COST.json',sha256_lf=hashlib.sha256(prior.read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
                     capture_work=107808,sequence_work=817702,full_replay_work=1080589,measurement_repeated=False),
        creation=creation,publication=rows,publication_work_sum=sum(r['cost']['work'] for r in rows),
        opening_policy='connection/schema open charged in fixed integrity overhead; no isolated wall-clock claim',
        open_and_structural_integrity=inspection,restoration_including_full_replay=restoration,
        restoration_seconds=restoration_seconds,retry=retry_cost,
        storage_policy='global logical storage plus retained working canonical peak <= 1 MiB; physical SQLite DB <= 4 MiB; rollback journal additional',
        notes=['work is cumulative over each complete API operation, including restoration of all commits',
               'processed_bytes is cumulative traversal traffic, distinct from retained canonical peak',
               'writes verify structural/hash chain and the new decision; old semantic replay occurs only on restore',
               'no garbage collection, truncation, compaction, checkpoint promotion or quota enlargement',
               'SQLite fixed cache is conservatively modeled as 2048 entries; Python/RSS and filesystem overhead are not byte-accurately modeled'])
    write('SF_O12_7D_COST.json',cost);write('SF_O12_7D_REPLAY.json',replay)
    print(json.dumps(dict(publication_work=cost['publication_work_sum'],restore_work=restoration['work'],
                         retained_bytes=restoration['storage_bytes'],verified=True)))


if __name__=='__main__':measure()
