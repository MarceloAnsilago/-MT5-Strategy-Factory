"""Single final consolidation of the interrupted E.2 functional delivery."""
from pathlib import Path
import hashlib
import io
import json
import subprocess
import sys
import tarfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from test_indicator_library import history_integrity
from strategy_factory import indicator_library_v8 as lib
from test_pending_incremental import scenario, f, n

# Full revision is resolved from the exact authorized short commit.
BASE = subprocess.check_output(['git', 'rev-parse', '0bec84d'], cwd=ROOT, text=True).strip()


def sha(raw):
    return hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest()


def integrity():
    frozen, appends = {}, {}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git', 'archive', BASE], cwd=ROOT))) as archive:
        for member in archive:
            if not member.isfile():
                continue
            old = archive.extractfile(member).read().replace(b'\r\n', b'\n')
            current = (ROOT / member.name).read_bytes().replace(b'\r\n', b'\n')
            if member.name in ('docs/SF_SUCCESSOR_PLAN.md', 'docs/research/DEVELOPMENT_TRACKER.md'):
                assert current.startswith(old) and current != old, member.name
                appends[member.name] = sha(current[len(old):])
            else:
                assert current == old, member.name
                frozen[member.name] = sha(current)
    original = Path(r'C:\Users\User\.codex\attachments\e7470564-5a85-4168-8d9c-568578e9175d\Pasted text.txt').read_bytes()
    assert original == (ROOT / 'docs/SF_O12_8E2_AUTHORIZATION.md').read_bytes()
    paths = list((ROOT / 'docs').glob('SF_O12_8E*')) + [ROOT / 'strategy_factory/order_controls_v1.py',
        ROOT / 'tests/measure_order_controls.py', ROOT / 'tests/test_order_controls.py', Path(__file__)]
    hashes = {}
    for path in paths:
        if path.name == 'SF_O12_8E2_VALIDATION.json':
            continue
        raw = path.read_bytes()
        text = raw.decode('utf8', errors='strict')
        assert '\ufffd' not in text and '\u00c3\u00a7' not in text and '\u00e2\u20ac' not in text, path
        hashes[path.relative_to(ROOT).as_posix()] = sha(raw)
    return dict(frozen_files=len(frozen), frozen_sha256=sha(json.dumps(frozen, sort_keys=True).encode()),
        append_only=appends, source_sha256_lf=hashes, authorization_byte_exact=True, utf8_strict=True)


def preserved_scenarios():
    evidence = []
    for args in [('limit', 2, 'IOC', False), ('stop', 1, 'FOK', True)]:
        model, source, ins, ops, results = scenario(*args)
        replay = n.replay(source, ops, expected=results, opt_in=True)
        assert replay['verified']
        actual = [(s.executed, s.cancelled, s.remaining) for s in model.states]
        assert actual == ([(10, 0, 0), (5, 5, 0)] if not args[-1] else [(10, 0, 0), (0, 0, 10)])
        evidence.append(dict(name='two_limit_IOC' if not args[-1] else 'market_buy_stop',
            replay_verified=True, states=n.events.plain(model.states), costs=[dict(r.cost) for r in results]))
    _, command, tape, source, _ = f.fixture(count=2, fill='IOC', priorities=(100, 99),
        q=lambda i: f.quote(i, ask_quantity='15'))
    model = n.MarketModel(source, opt_in=True)
    result = model.run(command, tape)
    assert result.status == 'simulated'
    assert [(s.executed, s.cancelled) for s in model.states] == [(10, 0), (5, 5)]
    assert n.replay(source, ((command, tape),), expected=(result,), market=True, opt_in=True)['verified']
    evidence.append(dict(name='two_market_IOC', replay_verified=True, states=n.events.plain(model.states), cost=dict(result.cost)))
    return evidence


def main():
    marker = ROOT / 'artifacts/SF_O12_8E2_CONSOLIDATION_STARTED.json'
    if marker.exists():
        raise RuntimeError('Consolidation already started; do not repeat automatically')
    audited = integrity()
    baseline = json.loads((ROOT / 'docs/SF_O12_8E1_VALIDATION.json').read_text(encoding='utf8'))
    assert baseline['passed'] and baseline['distinct_tests'] == 1798
    suite, ids, counts = unittest.TestSuite(), [], {}
    def visit(tests):
        if isinstance(tests, unittest.TestSuite):
            for test in tests:
                visit(test)
        else:
            ids.append(tests.id())
    for pattern in list(baseline['suites']) + ['test_order_controls.py']:
        tests = unittest.TestLoader().discover(str(ROOT / 'tests'), pattern=pattern)
        visit(tests)
        counts[pattern] = tests.countTestCases()
        suite.addTests(tests)
    assert len(ids) == len(set(ids)) == 1812 and set(baseline['test_ids']).issubset(ids)
    assert history_integrity() == 201 and lib.registry()['counts'] == dict(public=53, private=30)
    regressions = preserved_scenarios()
    cost = json.loads((ROOT / 'docs/SF_O12_8E2_COST.json').read_text(encoding='utf8'))
    assert cost['status'] == 'partial_capacity_blocked'
    assert cost['candidate_bridge_records'] == 103 and cost['combined_record_reservation'] == 263
    assert cost['failure']['candidate_record_reserve'] == 96 and cost['unchanged_head']
    assert json.loads((ROOT / 'docs/SF_O12_8E2_REPLAY.json').read_text(encoding='utf8'))['verified_admitted_prefix']
    marker.write_text(json.dumps(dict(base=BASE, integrity=audited, tests=len(ids)), indent=2) + '\n', encoding='utf8')
    start = time.perf_counter()
    log = ROOT / 'artifacts/SF_O12_8E2_FINAL_TESTS.log'
    with log.open('w', encoding='utf8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=1).run(suite)
    assert integrity() == audited and history_integrity() == 201
    report = dict(version='sf-order-controls-validation-1', base=BASE,
        date='2026-12-07', timezone='America/Sao_Paulo',
        passed=result.wasSuccessful() and not result.skipped, distinct_tests=len(ids),
        previous_tests=1798, new_tests=14, previous_ids_preserved=True, test_ids=sorted(ids), suites=counts,
        failures=[t.id() for t, _ in result.failures], errors=[t.id() for t, _ in result.errors],
        skips=[t.id() for t, _ in result.skipped], consolidated_runs=1,
        elapsed_seconds=time.perf_counter()-start, historical_before_after=[201, 201],
        registry_counts=lib.registry()['counts'], integrity=audited, log_sha256=sha(log.read_bytes()),
        D1_regressions=regressions, E_completed=False, E2_capacity_gate_blocked=True,
        E_functional_acceptance=False, human_evaluation_required=True,
        restrictions=dict(subagents=0, quotas_enlarged=False, historical_runtime_changes=False,
            real_orders=0, mt5_started=False, rico_started=False, native_compilations=0,
            native_backtests=0, merge=False, o12_8f_started=False, o12_9_started=False))
    (ROOT / 'docs/SF_O12_8E2_VALIDATION.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: report[k] for k in ('passed', 'distinct_tests', 'failures', 'errors', 'skips', 'elapsed_seconds')}))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
