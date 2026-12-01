"""SF-O10 offline binding envelope over the existing sequential batch ledger."""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import sqlite3
import tempfile

from ..analysis import compare_runs, read_artifact
from ..batch_control import BatchController, BatchBlocked
from ..batch_manifest import validate_manifest, fingerprint, exact, sha
from ..generator import MAX_CANDIDATES
from ..validate_package import _unredirected

VERSION='sf-o10-offline-1'
MAX_TASKS=128


def scenario_id(parameters):
    return 'sc_'+fingerprint(parameters)[:16]


def validate_experiment(document):
    """Bind declarations, not runtime provenance or execution permission."""
    exact(document,{'schema_version','manifest','bindings'},'experiment')
    if document['schema_version']!=VERSION:
        raise ValueError('unsupported experiment version')
    manifest=validate_manifest(document['manifest'])
    if len(manifest['strategies'])>MAX_CANDIDATES or len(manifest['runs'])>MAX_TASKS:
        raise ValueError('experiment candidate/task ceiling exceeded')
    runs={r['run_id']:r for r in manifest['runs']}
    strategies={s['strategy_id']:s for s in manifest['strategies']}
    if not isinstance(document['bindings'],list) or len(document['bindings'])!=len(runs):
        raise ValueError('one binding per task required')
    seen=set();identities={};aliases={};source_aliases={};tasks=set()
    for binding in document['bindings']:
        exact(binding,{'run_id','candidate_id','candidate_manifest_sha256','receipt_sha256',
                       'scenario_id','scenario_sha256'},'task binding')
        key=binding['run_id']
        if key not in runs or key in seen:
            raise ValueError('unknown or duplicate task binding')
        seen.add(key);run=runs[key];candidate=strategies[run['strategy_id']]
        if binding['candidate_id']!=candidate['strategy_id']:
            raise ValueError('candidate binding mismatch')
        for field in ('candidate_manifest_sha256','receipt_sha256','scenario_sha256'):
            sha(binding[field])
        if binding['candidate_manifest_sha256'] is None or candidate['ea']['source_sha256'] is None:
            raise ValueError('manifest and source hashes required')
        if (binding['receipt_sha256'] is None)!=(candidate['ea']['compiled_sha256'] is None):
            raise ValueError('receipt and EX5 must both be declared or both unavailable')
        identity=(binding['candidate_manifest_sha256'],binding['receipt_sha256'])
        if candidate['strategy_id'] in identities and identities[candidate['strategy_id']]!=identity:
            raise ValueError('candidate changes across tasks')
        identities[candidate['strategy_id']]=identity
        if identity in aliases and aliases[identity]!=candidate['strategy_id']:
            raise ValueError('candidate aliased under another ID')
        aliases[identity]=candidate['strategy_id']
        source_identity=(candidate['ea']['source_sha256'],candidate['ea']['compiled_sha256'])
        if source_identity in source_aliases and source_aliases[source_identity]!=candidate['strategy_id']:
            raise ValueError('source/EX5 aliased under another candidate ID')
        source_aliases[source_identity]=candidate['strategy_id']
        digest=fingerprint(run['parameters'])
        if binding['scenario_sha256']!=digest or binding['scenario_id']!=scenario_id(run['parameters']):
            raise ValueError('scenario binding mismatch')
        task=fingerprint(dict(candidate=candidate,identity=identity,scenario=digest,inputs=run['inputs']))
        if task in tasks:
            raise ValueError('duplicate candidate/scenario/inputs task')
        tasks.add(task)
    return deepcopy(document)


class ExperimentBatchController(BatchController):
    """One existing ledger/lock/state machine; no new native adapter or scheduler.

    Defined synthetic task failures continue to independent tasks. Integrity,
    quota and ambiguous-execution failures stop the batch. No automatic retries.
    """
    def __init__(self,root,**kwargs):
        path=Path(root).absolute()
        _unredirected(path)
        allowed=(Path(__file__).resolve().parents[2]/'artifacts/offline',Path(tempfile.gettempdir()).resolve())
        if not any(path.resolve().is_relative_to(p.resolve()) and path.resolve()!=p.resolve() for p in allowed):
            raise ValueError('separate offline artifact or temporary root required')
        database=path/'control.sqlite'
        if database.exists():
            with closing(sqlite3.connect(database.resolve().as_uri()+'?mode=ro',uri=True)) as db:
                if not db.execute("SELECT 1 FROM sqlite_master WHERE name='experiment_envelopes' AND type='table'").fetchone():
                    raise BatchBlocked('historical ledger cannot be repurposed')
        super().__init__(path,**kwargs)
        with self._db() as db:
            db.execute('CREATE TABLE IF NOT EXISTS experiment_envelopes (id TEXT PRIMARY KEY, digest TEXT NOT NULL)')

    def plan(self,document):
        plan=validate_experiment(document);manifest=plan['manifest'];key=manifest['batch_id']
        with self._worker(key):
            state=self._plan(manifest)
            with self._db() as db:
                old=db.execute('SELECT digest FROM experiment_envelopes WHERE id=?',(key,)).fetchone()
                if old and old[0]!=fingerprint(plan):
                    raise BatchBlocked('experiment binding changed; new batch ID required')
                if not old:
                    self._write(manifest,Path('experiment.json'),plan)
                    db.execute('INSERT INTO experiment_envelopes VALUES(?,?)',(key,fingerprint(plan)))
        return state

    def _load(self,db,batch_id,*,verify_snapshot=True):
        manifest,state=super()._load(db,batch_id,verify_snapshot=verify_snapshot)
        if not verify_snapshot:
            return manifest,state  # inherited cancellation stays available after tampering
        row=db.execute('SELECT digest FROM experiment_envelopes WHERE id=?',(batch_id,)).fetchone()
        try:plan=validate_experiment(read_artifact(self.root/batch_id/'experiment.json'))
        except (OSError,ValueError,TypeError) as exc:
            raise BatchBlocked('missing or invalid experiment snapshot') from exc
        if row is None or row[0]!=fingerprint(plan) or fingerprint(plan['manifest'])!=fingerprint(manifest):
            raise BatchBlocked('experiment snapshot changed')
        return manifest,state

    def _write(self,manifest,relative,value,run_directory=None):
        if Path(relative).name!='run_summary.json':
            return super()._write(manifest,relative,value,run_directory)
        key=Path(relative).parts[1]
        with self._db() as db:
            self._load(db,manifest['batch_id'])
            plan=read_artifact(self.root/manifest['batch_id']/'experiment.json')
        binding=next(b for b in plan['bindings'] if b['run_id']==key)
        value['batch_context'].update(experiment_sha256=fingerprint(plan),binding=deepcopy(binding))
        super()._write(manifest,relative,value,run_directory)
        with self._db() as db:
            _,state=self._load(db,manifest['batch_id'])
            state['runs'][key]['attempts'][-1]['summary_sha256']=fingerprint(value)
            self._save(db,manifest['batch_id'],state)

    def simulate(self,batch_id,*,outcomes=None,cancel_after=None,resume=None):
        return super().simulate(batch_id,outcomes=outcomes,cancel_after=cancel_after,resume=resume,
                                continue_on_failure=True)

    def consolidate(self,batch_id):
        with self._worker(batch_id), self._db() as db:
            manifest,state=self._load(db,batch_id)
            if state['status'] in ('simulating','cancel_requested'):
                raise BatchBlocked('active batch cannot be consolidated')
            plan=read_artifact(self.root/batch_id/'experiment.json')
            summaries=[];tasks=[]
            for run in manifest['runs']:
                key=run['run_id'];task=state['runs'][key]
                row=dict(run_id=key,status=task['status'],financially_validated=False,attempts=len(task['attempts']))
                if task['status'] in ('simulated','failed') and task['attempts']:
                    last=task['attempts'][-1]
                    summary=read_artifact(self.root/batch_id/'runs'/key/('attempt_'+str(last['attempt']))/'run_summary.json')
                    binding=next(b for b in plan['bindings'] if b['run_id']==key)
                    if (last.get('summary_sha256')!=fingerprint(summary) or summary.get('evidence_kind')!='simulation' or
                        summary.get('batch_context',{}).get('binding')!=binding):
                        raise BatchBlocked('summary integrity or task binding changed')
                    row['summary_sha256']=last['summary_sha256'];summaries.append(summary)
                tasks.append(row)
            comparison=compare_runs(summaries)
            return dict(schema_version=VERSION,batch_id=batch_id,experiment_sha256=fingerprint(plan),
                        simulation_only=True,execution_enabled=False,tasks=tasks,comparison=comparison,
                        ranking=None,portfolio_total=None,
                        warning='Simulated/partial/inconclusive tasks are never financially validated or ranked.')
