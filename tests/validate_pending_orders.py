"""One final consolidation for D, including the corrected C and all 1696 IDs."""
from pathlib import Path
import hashlib, io, json, subprocess, sys, tarfile, time, unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
BASE = '6d483e64af8e08affd2924565b3ede2351945437'
APPENDS = ('docs/SF_SUCCESSOR_PLAN.md', 'docs/research/DEVELOPMENT_TRACKER.md')
AUTH = Path('C:/Users/User/.codex/attachments/999595e5-8500-4a64-b217-6120ff208a28/Pasted text.txt')


def sha(raw): return hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest()


def integrity():
    frozen, appended = {}, {}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git', 'archive', BASE], cwd=ROOT))) as tar:
        for member in tar:
            if not member.isfile(): continue
            old = tar.extractfile(member).read().replace(b'\r\n', b'\n')
            current = (ROOT/member.name).read_bytes().replace(b'\r\n', b'\n')
            if member.name in APPENDS:
                assert current.startswith(old) and current != old, member.name
                suffix = current[len(old):].decode('utf8', errors='strict')
                assert '?' not in suffix and '\ufffd' not in suffix, member.name
                appended[member.name] = dict(prefix=sha(old), suffix=sha(current[len(old):]))
            else:
                assert old == current, member.name
                frozen[member.name] = sha(current)
    assert AUTH.read_bytes() == (ROOT/'docs/SF_O12_8D_AUTHORIZATION.md').read_bytes()
    paths = list((ROOT/'docs').glob('SF_O12_8D*')) + [ROOT/'docs/SF_O12_8C_APPROVAL.md',
        ROOT/'docs/SF_O12_RETOMADA_AFTER_O12_8D.md', ROOT/'strategy_factory/pending_orders_v1.py',
        ROOT/'tests/test_pending_orders.py', ROOT/'tests/measure_pending_orders.py', Path(__file__)]
    hashes = {}
    for path in paths:
        if path.name == 'SF_O12_8D_VALIDATION.json': continue
        raw = path.read_bytes(); body = raw.decode('utf8', errors='strict')
        assert not raw.startswith(b'\xef\xbb\xbf') and '\ufffd' not in body, path
        assert '\u00c3\u00a7' not in body and '\u00e2\u20ac' not in body, path
        if path.suffix == '.md': assert '??' not in body, path
        hashes[path.relative_to(ROOT).as_posix()] = sha(raw)
    return dict(frozen_files=len(frozen), frozen_sha256=sha(json.dumps(frozen, sort_keys=True).encode()),
        append_only=appended, source_sha256_lf=hashes, utf8_strict=True, authorization_byte_exact=True)


def collect():
    baseline = json.loads((ROOT/'docs/SF_O12_8C_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests'] == 1696
    assert baseline['post_consolidation_fix']['directed_tests'] == 316
    suite, counts, ids = unittest.TestSuite(), {}, []
    def visit(value):
        if isinstance(value, unittest.TestSuite):
            for item in value: visit(item)
        else: ids.append(value.id())
    for pattern in list(baseline['suites']) + ['test_pending_orders.py']:
        found = unittest.TestLoader().discover(str(ROOT/'tests'), pattern=pattern)
        counts[pattern] = found.countTestCases(); visit(found); suite.addTests(found)
    assert len(ids) == len(set(ids)) and set(baseline['test_ids']).issubset(ids)
    return suite, counts, ids


def main():
    log_path = ROOT/'artifacts/SF_O12_8D_FINAL_TESTS.log'
    marker = ROOT/'artifacts/SF_O12_8D_CONSOLIDATION_STARTED.json'
    if marker.exists(): raise RuntimeError('D final consolidation already started; never repeat automatically')
    audited = integrity()
    suite, counts, ids = collect()
    assert history_integrity() == 201 and lib.registry()['counts'] == dict(public=53, private=30)
    cost = json.loads((ROOT/'docs/SF_O12_8D_COST.json').read_text(encoding='utf8'))
    replay = json.loads((ROOT/'docs/SF_O12_8D_REPLAY.json').read_text(encoding='utf8'))
    assert replay['verified'] and all(c['cumulative_work'] == c['replay_work'] <= 2000000 for c in cost['cases'])
    assert cost['blocked_two_IOC']['status'] == 'blocked' and not cost['blocked_two_IOC']['published']
    assert cost['mixed_market_pending']['first_status'] == 'blocked'
    marker.write_text(json.dumps(dict(base=BASE, tests=len(ids), source_integrity=audited), ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    start = time.perf_counter()
    with log_path.open('w', encoding='utf8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=1).run(suite)
    assert integrity() == audited and history_integrity() == 201
    report = dict(version='sf-pending-validation-1', date='2026-12-07', timezone='America/Sao_Paulo', base=BASE,
        passed=result.wasSuccessful() and not result.skipped, distinct_tests=len(ids), previous_tests=1696,
        new_tests=counts['test_pending_orders.py'], test_ids=sorted(ids), suites=counts,
        failures=[t.id() for t, _ in result.failures], errors=[t.id() for t, _ in result.errors],
        skips=[t.id() for t, _ in result.skipped], elapsed_seconds=time.perf_counter()-start,
        consolidated_runs=1, corrected_C_included=True, prior_C_consolidation_before_identity_fix=True,
        prior_C_post_fix_targeted_tests=316, previous_ids_preserved=True, historical_before_after=[201, 201],
        registry_counts=lib.registry()['counts'], integrity=audited, log_sha256=sha(log_path.read_bytes()),
        replay_verified=True, capacity_blocked=True, full_D_acceptance=False, human_evaluation_pending=True,
        restrictions=dict(subagents=0, real_orders=0, mt5_started=False, rico_started=False,
            native_compilations=0, native_backtests=0, merge=False, historical_changes=False,
            quotas_enlarged=False, o12_8e_started=False, capacity_fix_implemented=False))
    (ROOT/'docs/SF_O12_8D_VALIDATION.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({k: report[k] for k in ('passed', 'distinct_tests', 'new_tests', 'failures', 'errors', 'skips', 'elapsed_seconds', 'full_D_acceptance')}))
    return 0 if report['passed'] else 1


if __name__ == '__main__': raise SystemExit(main())
