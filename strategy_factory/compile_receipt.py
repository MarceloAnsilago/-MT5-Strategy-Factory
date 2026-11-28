"""Validate compilation receipt coherence offline; never invoke a compiler."""
import argparse
import hashlib
from pathlib import Path, PureWindowsPath
import re

from .generator import canonical
from .validate_package import _file, _json, _object, validate_package


FIELDS = {'schema_version', 'artifact_type', 'package_manifest_sha256', 'candidate',
          'expected_source_path', 'source', 'compiler', 'dependencies', 'exit_code', 'log', 'ex5'}


def _text(value, label):
    if not isinstance(value, str) or not value.strip() or any(c in value for c in '\r\n\x00'):
        raise ValueError('invalid ' + label)


def _artifact(root, reference):
    _object(reference, {'path', 'sha256'}, 'artifact reference')
    expected = reference['sha256']
    if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
        raise ValueError('invalid artifact SHA-256')
    data = _file(root, reference['path'])
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('artifact hash mismatch: ' + reference['path'])
    if not data:
        raise ValueError('empty artifact: ' + reference['path'])
    return data


def _windows_source(value):
    """Lexical Windows identity only; never resolve/open a log path on the host."""
    _text(value, 'source log path')
    path = PureWindowsPath(value)
    if (not path.is_absolute() or '..' in path.parts or
            any(c in value for c in '\"\'') or
            any(part.endswith((' ', '.')) for part in path.parts[1:]) or
            ':' in value[len(path.drive):]):
        raise ValueError('invalid source log path')
    return path


def _validate_log_source(log, expected):
    lines = [line.rstrip(' \t') for line in log.splitlines()
             if re.search(r':\s*information:\s*compiling\b', line)]
    if len(lines) != 1:
        raise ValueError('log source path mismatch or ambiguous compilation')
    match = re.fullmatch(r'(.+?) : information: compiling (.+)', lines[0])
    if not match or _windows_source(match[1]) != expected:
        raise ValueError('log source path mismatch or incomplete compilation')
    target = match[2]
    if target.startswith("'"):
        # Legacy synthetic grammar: quoted filename, with full path on the left.
        if not re.fullmatch(r"'[^'\r\n]+'", target) or PureWindowsPath(target[1:-1]).name != target[1:-1]:
            raise ValueError('invalid quoted compilation target')
        if PureWindowsPath(target[1:-1]) != PureWindowsPath(expected.name):
            raise ValueError('log source filename mismatch')
    elif _windows_source(target) != expected:
        # Native grammar binds both sides to the full invocation path.
        raise ValueError('log source path mismatch')


def validate_compile_receipt(package, receipt):
    """Validate version 1.0 local snapshots, not provenance of an invocation.

    All artifact paths are flat filenames relative to the receipt's directory.
    expected_source_path is a Windows log identity only, never opened.
    """
    validated = validate_package(package)
    receipt = Path(receipt).absolute()
    raw = _file(receipt.parent, receipt.name)
    record = _json(raw)
    _object(record, FIELDS, 'compilation receipt')
    if record['schema_version'] != '1.0' or record['artifact_type'] != 'offline_compilation_receipt':
        raise ValueError('unsupported compilation receipt schema/type')
    if (record['package_manifest_sha256'] != validated['manifest_sha256'] or
            record['candidate'] != validated['candidate']):
        raise ValueError('receipt/package identity mismatch')
    candidate = validated['candidate']
    expected = record['expected_source_path']
    _text(expected, 'expected_source_path')
    winpath = _windows_source(expected)
    if winpath.name != candidate['source_file']:
        raise ValueError('invalid expected source log path')
    if record['source']['path'] != candidate['source_file']:
        raise ValueError('staged source filename mismatch')
    source = _artifact(receipt.parent, record['source'])
    if hashlib.sha256(source).hexdigest() != candidate['source_sha256']:
        raise ValueError('staged source differs from package')
    compiler = record['compiler']
    _object(compiler, {'name', 'version', 'executable'}, 'compiler')
    _text(compiler['name'], 'compiler name')
    _text(compiler['version'], 'compiler version/build')
    _artifact(receipt.parent, compiler['executable'])
    dependencies = record['dependencies']
    if not isinstance(dependencies, list) or not dependencies:
        raise ValueError('dependency snapshots required')
    names = set()
    for dependency in dependencies:
        _object(dependency, {'name', 'artifact'}, 'dependency')
        _text(dependency['name'], 'dependency name')
        if dependency['name'] in names:
            raise ValueError('duplicate dependency')
        names.add(dependency['name'])
        _artifact(receipt.parent, dependency['artifact'])
    refs = [record['source'], compiler['executable'], record['log'], record['ex5']]
    all_paths = [r['path'] for r in refs] + [d['artifact']['path'] for d in dependencies]
    if len(set(all_paths)) != len(all_paths) or receipt.name in all_paths:
        raise ValueError('artifact references must be distinct')
    if PureWindowsPath(record['ex5']['path']).name != winpath.with_suffix('.ex5').name:
        raise ValueError('unexpected EX5 filename')
    _artifact(receipt.parent, record['ex5'])
    log_bytes = _artifact(receipt.parent, record['log'])
    log = log_bytes.decode('utf-16' if log_bytes.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
    # Explicit supported log grammar. Unknown/localized formats fail closed.
    _validate_log_source(log, winpath)
    summaries = re.findall(r'^Result: (\d+) errors, (\d+) warnings(?:, [^\r\n]+)?\s*$', log, re.M)
    if summaries != [('0', '0')] or re.search(r':\s*(?:error|warning)\b', log, re.I):
        raise ValueError('log must prove zero errors and zero warnings')
    if type(record['exit_code']) is not int:
        raise ValueError('exit_code must be an integer')
    review = record['exit_code'] != 0
    return dict(schema_version='1.0', status='review_required' if review else 'coherent_offline',
                exit_code=record['exit_code'], exit_code_divergence=review,
                receipt_sha256=hashlib.sha256(raw).hexdigest(),
                package_manifest_sha256=validated['manifest_sha256'], candidate=candidate,
                compiler=compiler, dependencies=dependencies, source=record['source'],
                log=record['log'], ex5=record['ex5'],
                invocation_proven=False, native_admission='blocked',
                compilation_authorized=False, native_execution_authorized=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', required=True, type=Path)
    parser.add_argument('--receipt', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = validate_compile_receipt(args.package, args.receipt)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        parser.exit(2, f'compilation receipt validation failed: {error}\n')
    print(canonical(result))


if __name__ == '__main__':
    main()
