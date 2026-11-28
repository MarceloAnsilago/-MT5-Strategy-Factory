"""Read-only validation of prepared offline packages; grants no native admission."""
import argparse
from dataclasses import asdict
import hashlib
from pathlib import Path, PureWindowsPath
import re

from .analysis import decode_artifact
from .generator import SUPPORTED_VERSIONS, TELEMETRY_VERSION, audit_source, canonical, render, validate_spec
from .prepare import SCENARIO_FIELDS
from .tester import BacktestConfig


CANDIDATE_FIELDS = {'candidate_id', 'generator_version', 'spec_sha256',
                    'source_sha256', 'template_sha256', 'source_file'}
MANIFEST_FIELDS = {'schema_version', 'artifact_type', 'status', 'native_admission',
                   'candidate', 'specification_file', 'scenario_file', 'artifact_sha256'}


def _object(value, fields, label):
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError(label + ': unexpected or missing fields')


def _unredirected(path):
    for part in (path, *path.parents):
        if part.is_symlink() or (part.exists() and
                getattr(part.stat(), 'st_file_attributes', 0) & 0x400):
            raise ValueError('redirected package path')


def _file(root, name):
    # Schema 1.0 uses flat filenames, never subdirectories, drives or NTFS streams.
    if (not isinstance(name, str) or not name or name in ('.', '..') or
            any(c in name for c in '/\\:\x00') or
            PureWindowsPath(name).name != name or name.endswith((' ', '.'))):
        raise ValueError('artifact path must stay inside package: ' + repr(name))
    path = root / name
    _unredirected(path)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('artifact path escapes package')
    if not path.is_file():
        raise ValueError('required artifact missing: ' + name)
    if path.stat().st_nlink != 1:
        raise ValueError('hardlinked package artifact: ' + name)
    return path.read_bytes()


def _json(data):
    return decode_artifact(data.decode('utf-8-sig'))


def validate_package(directory):
    """Validate existing schema 1.0 bytes and deterministic generator identity.

    Reads only the manifest and its three required payloads. SHA-256 identifies
    the exact manifest bytes; it is not a signature or native authorization.
    """
    root = Path(directory).absolute()
    _unredirected(root)
    if not root.is_dir():
        raise ValueError('package directory missing')
    manifest_bytes = _file(root, 'manifest.json')
    manifest = _json(manifest_bytes)
    _object(manifest, MANIFEST_FIELDS, 'manifest')
    if manifest['schema_version'] != '1.0':
        raise ValueError('unsupported package schema_version')
    if (manifest['artifact_type'] != 'offline_strategy_package' or
            manifest['status'] != 'prepared_offline' or manifest['native_admission'] != 'blocked'):
        raise ValueError('package must be prepared_offline with native_admission blocked')
    candidate = manifest['candidate']
    _object(candidate, CANDIDATE_FIELDS, 'candidate')
    if candidate['generator_version'] not in SUPPORTED_VERSIONS:
        raise ValueError(f"incompatible generator_version: {candidate['generator_version']!r}; supported: {SUPPORTED_VERSIONS}")
    names = [manifest['specification_file'], manifest['scenario_file'], candidate['source_file']]
    # Check every declared name before accepting the expected fixed layout.
    hashes = manifest['artifact_sha256']
    if not isinstance(hashes, dict):
        raise ValueError('artifact_sha256 must be an object')
    payloads = {}
    for name in [*names, *hashes]:
        if name not in payloads:
            payloads[name] = _file(root, name)
    if (names[:2] != ['spec.json', 'scenario.json'] or len(set(names)) != 3 or
            set(hashes) != set(names)):
        raise ValueError('required artifact layout mismatch')
    for name, expected in hashes.items():
        if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
            raise ValueError('invalid declared SHA-256: ' + name)
        if hashlib.sha256(payloads[name]).hexdigest() != expected:
            raise ValueError('artifact hash mismatch: ' + name)
    spec = validate_spec(_json(payloads['spec.json']))
    normalized, source, metadata = render(spec, version=candidate['generator_version'])
    if payloads[names[2]] != source.encode('utf-8'):
        raise ValueError('deterministic source mismatch')
    if candidate != {key: metadata[key] for key in CANDIDATE_FIELDS}:
        raise ValueError('candidate identity mismatch (specification/source/template)')
    if candidate['generator_version'] == TELEMETRY_VERSION:
        audit_source(source, version=TELEMETRY_VERSION)
    scenario = _json(payloads['scenario.json'])
    _object(scenario, SCENARIO_FIELDS | {'spread'}, 'scenario')
    config = BacktestConfig(expert=r'C:\OFFLINE_VALIDATION\candidate.ex5', **scenario)
    if (config.symbol, config.timeframe) != (normalized['symbol'], normalized['timeframe']):
        raise ValueError('scenario symbol/timeframe must match specification')
    validated = asdict(config)
    del validated['expert']
    return dict(status='validated_offline', native_admission='blocked',
                compilation_authorized=False, native_execution_authorized=False,
                candidate=candidate, scenario=validated,
                manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = validate_package(args.package)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        parser.exit(2, f'package validation failed: {error}\n')
    print(canonical(result))


if __name__ == '__main__':
    main()
