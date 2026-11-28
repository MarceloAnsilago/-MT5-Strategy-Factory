"""Prepare one strategy offline. No registry, transport or native backend."""
import argparse
from dataclasses import asdict
import hashlib
import os
from pathlib import Path

from .analysis import read_artifact
from .generator import VERSION, SUPPORTED_VERSIONS, canonical, render, validate_spec
from .tester import BacktestConfig


SCENARIO_FIELDS = {'symbol', 'timeframe', 'from_date', 'to_date', 'deposit',
                   'currency', 'model', 'execution_delay', 'leverage'}


def _json_bytes(value):
    return canonical(value).encode('utf-8')


def _destination(path):
    path = Path(os.path.abspath(path))
    for part in (path, *path.parents):
        if part.is_symlink():
            raise ValueError('redirected output path')
        if part.exists() and getattr(part.stat(), 'st_file_attributes', 0) & 0x400:
            raise ValueError('redirected output path')
    if path.exists():
        raise FileExistsError(path)
    if not path.parent.is_dir():
        raise ValueError('output parent must already exist')
    return path


def _write(path, data):
    with path.open('xb') as stream:
        stream.write(data)


def prepare(specification, scenario, *, output_root, generator_version=VERSION):
    """Validate everything before mkdir; manifest.json is the completion marker.

    Failed writes may leave an incomplete directory, never a completed manifest.
    No retry, deletion or overwrite of an existing destination is performed.
    """
    spec = validate_spec(specification)
    spec, source, metadata = render(spec, version=generator_version)
    if not isinstance(scenario, dict) or set(scenario) != SCENARIO_FIELDS:
        raise ValueError('scenario requires exactly the documented test fields')
    # BacktestConfig requires an absolute EX5 path. This validation-only placeholder
    # is never accessed, serialized, compiled or admitted to a native profile.
    config = BacktestConfig(expert=r'C:\OFFLINE_VALIDATION\candidate.ex5', **scenario)
    if (config.symbol, config.timeframe) != (spec['symbol'], spec['timeframe']):
        raise ValueError('scenario symbol/timeframe must match specification')
    requested = asdict(config)
    del requested['expert']
    files = {'spec.json': _json_bytes(spec),
             metadata['source_file']: source.encode('utf-8'),
             'scenario.json': _json_bytes(requested)}
    manifest = dict(
        schema_version='1.0', artifact_type='offline_strategy_package',
        status='prepared_offline', native_admission='blocked',
        candidate={key: metadata[key] for key in (
            'candidate_id', 'generator_version', 'spec_sha256',
            'source_sha256', 'template_sha256', 'source_file')},
        specification_file='spec.json', scenario_file='scenario.json',
        artifact_sha256={name: hashlib.sha256(data).hexdigest()
                         for name, data in files.items()})
    manifest_bytes = _json_bytes(manifest)
    output = _destination(output_root)
    output.mkdir(exist_ok=False)
    for name, data in files.items():
        _write(output / name, data)
    # A short/failed manifest write cannot expose a prepared_offline package.
    pending = output / '.manifest.pending'
    _write(pending, manifest_bytes)
    pending.rename(output / 'manifest.json')
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spec', required=True, type=Path, help='one JSON specification object')
    parser.add_argument('--scenario', required=True, type=Path, help='explicit requested test scenario')
    parser.add_argument('--output', required=True, type=Path, help='new directory; parent must exist')
    parser.add_argument('--generator-version', choices=SUPPORTED_VERSIONS, default=VERSION)
    args = parser.parse_args(argv)
    try:
        manifest = prepare(read_artifact(args.spec), read_artifact(args.scenario),
                           output_root=args.output, generator_version=args.generator_version)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        parser.exit(2, f'preparation failed ({type(error).__name__}); no completed package published\n')
    print(canonical(manifest))


if __name__ == '__main__':
    main()
