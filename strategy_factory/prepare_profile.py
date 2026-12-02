"""Prepare finite pinned profiles offline; launch decisions remain independent."""
import argparse
from dataclasses import asdict
from pathlib import Path

from .analysis import read_artifact
from .compile_receipt import validate_compile_receipt
from .generator import canonical
from .prepare import SCENARIO_FIELDS
from .telemetry import read_telemetry, render_run_set, validate_run_set
from .tester import BacktestConfig
from .validate_package import validate_package


_BINDING = dict(
    candidate_id='g1_7c8b8c987b584dbb', generator_version='1.1.0',
    manifest_sha256='d33acf79c29d5bde5483b28f32494875742e78e157419dcd658d9c7afc169c35',
    source_sha256='1d2c22a8232b4fcd245c73fd0c1ea49fee2d2b635a1807f6d69a6b0b51564c67',
    receipt_sha256='7ed77d46507885712f4f6ff3eeeb4cdc6d88cba554fb81fbe671d724ad2d7d39',
    ex5_sha256='d2b277d3107b9f87ee96fa1eeef4eab82a33cfb3e067d50b4c0ed5a83c7230e1',
    scenario=dict(symbol='EURUSD', timeframe='M5', from_date='2023-11-01', to_date='2023-11-02',
                  deposit=10000, currency='USD', model='m1 ohlc', execution_delay=0,
                  leverage=1, spread=None))


def admitted_bindings():
    """Finite reviewed content identities; never accepts caller supplied bindings."""
    record = read_artifact(Path(__file__).resolve().parents[1] / 'config/tester/sf_o10.profiles.json')
    return record['profiles']


def native_expert(profile):
    from .local_tester import DATA
    from pathlib import PureWindowsPath
    for binding in admitted_bindings():
        if (profile['candidate']['candidate_id'] == binding['candidate_id'] and
                profile['receipt_sha256'] == binding['receipt_sha256']):
            path = PureWindowsPath(binding['compiled_path'])
            expected = DATA / ('MQL5/Experts/MT5StrategyFactory/SFO10/Compile_' +
                binding['candidate_id'] + '_001') / profile['ex5']['path']
            if path != expected:
                import re
                pilot_root=DATA/'MQL5/Experts/MT5StrategyFactory/SFO10Pilot'
                if (binding['candidate_id']!='g1_7c8b8c987b584dbb' or path.parent.parent!=pilot_root or
                        not re.fullmatch('Compile_[0-9a-f]{32}',path.parent.name) or
                        path.name!=profile['ex5']['path']):
                    raise ValueError('profile admission destination changed')
            return path
    return DATA / 'MQL5/Experts/MT5StrategyFactory/SFO09/Compile_g1_7c8b8c987b584dbb_001/MT5SF_G_7c8b8c987b584dbb.ex5'


def prepare_profile(package, receipt, scenario):
    """Read and verify artifacts, preserve the exact receipt's pending review.

    This record is intentionally not an ExecutionProfile accepted by native code.
    There is no parameter to accept nonzero exit codes or supply a new binding.
    """
    valid = validate_package(package)
    compilation = validate_compile_receipt(package, receipt)
    if not isinstance(scenario, dict) or set(scenario) not in (SCENARIO_FIELDS, SCENARIO_FIELDS | {'spread'}):
        raise ValueError('explicit complete proposed scenario required')
    config = BacktestConfig(expert=r'C:\OFFLINE_VALIDATION\candidate.ex5', **scenario)
    normalized = asdict(config)
    del normalized['expert']
    actual = dict(candidate_id=valid['candidate']['candidate_id'],
                  generator_version=valid['candidate']['generator_version'],
                  manifest_sha256=valid['manifest_sha256'], source_sha256=valid['candidate']['source_sha256'],
                  receipt_sha256=compilation['receipt_sha256'], ex5_sha256=compilation['ex5']['sha256'],
                  scenario=valid['scenario'])
    bindings = [_BINDING] + [{k:v for k,v in b.items() if k != 'compiled_path'}
                              for b in admitted_bindings()]
    if actual not in bindings or normalized != actual['scenario']:
        raise ValueError('candidate package/receipt/binary/scenario not pinned for this preparation')
    if compilation['exit_code'] != 1 or compilation['status'] != 'review_required':
        raise ValueError('expected original compilation review state')
    return dict(schema_version='1.0', artifact_type='offline_profile_preparation',
                name='sf_o09_g1_7c8b8c987b584dbb_telemetry_1_1',
                status='prepared_offline', native_admission='blocked',
                native_execution_authorized=False, scenario_status='proposed',
                candidate=valid['candidate'], package_manifest_sha256=valid['manifest_sha256'],
                source_sha256=valid['candidate']['source_sha256'], ex5=compilation['ex5'],
                compiled_path=str(Path(receipt).absolute().parent / compilation['ex5']['path']),
                receipt_path=str(Path(receipt).absolute()),
                receipt_sha256=compilation['receipt_sha256'], scenario=normalized,
                compilation_exit_code=compilation['exit_code'], compilation_status=compilation['status'],
                divergence_accepted=False, review_scope_receipt_sha256=compilation['receipt_sha256'],
                evaluator='sfo09_telemetry_1_1')


def simulate_profile(profile, *, package, receipt, scenario, run_id, backend, capture=None):
    """One trusted simulated-backend call; no terminal/backend-native routing."""
    if getattr(backend, 'simulated', None) is not True:
        raise ValueError('only simulated backend allowed')
    expected = prepare_profile(package, receipt, scenario)
    if profile != expected:
        raise ValueError('offline profile altered')
    inputs = render_run_set(run_id)
    validate_run_set(inputs.decode('ascii'), run_id=run_id)
    captured = backend.invoke(inputs_set=inputs, run_id=run_id, profile=canonical(expected))
    if capture is not None:
        capture(captured)
    validate_run_set(captured['inputs_set'], run_id=run_id)
    # Fixed selector for this one preparation; SF-O07/SF-O08 keep their evaluators.
    evaluated = read_telemetry(captured['journal'], run_id=run_id,
                              candidate_id=expected['candidate']['candidate_id'],
                              spec_sha256=expected['candidate']['spec_sha256'])
    return dict(simulation=True, invocation_count=1, evaluator=expected['evaluator'],
                telemetry=evaluated, compilation_status=expected['compilation_status'],
                compilation_exit_code=expected['compilation_exit_code'],
                receipt_sha256=expected['receipt_sha256'], native_admission='blocked',
                native_execution_authorized=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('package', 'receipt', 'scenario'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args(argv)
    try:
        result = prepare_profile(args.package, args.receipt, read_artifact(args.scenario))
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        parser.exit(2, f'offline profile preparation failed: {error}\n')
    print(canonical(result))


if __name__ == '__main__':
    main()
