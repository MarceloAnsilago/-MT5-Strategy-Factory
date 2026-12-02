"""Versioned offline CAS compilation envelope; no native admission or launcher."""
import hashlib
from pathlib import Path
import tempfile

from .batch_manifest import fingerprint, identifier
from .compile_capture import capture_compilation
from .compile_receipt import validate_compile_receipt
from .compile_policy import assess_code1
from .content_store import validate_reference, _safe
from .validate_package import _file, _json, _object

VERSION = 'sf-compilation-cas-2'


def export_shared(package, receipt, *, store, compilation_id, capture, opt_in=False):
    """New envelope, no edits/deletes of producer output or historical receipts."""
    if opt_in is not True:
        raise PermissionError('shared compilation requires offline opt-in')
    identifier(compilation_id)
    validated = validate_compile_receipt(package, receipt)
    root = Path(receipt).absolute().parent
    _safe(root)
    raw = _file(root, Path(receipt).name)
    if hashlib.sha256(raw).hexdigest() != validated['receipt_sha256']:
        raise ValueError('receipt changed')
    record = _json(raw)
    if capture.get('receipt_sha256') != validated['receipt_sha256']:
        raise ValueError('capture/receipt mismatch')
    refs = store.store_validated_inputs(package, receipt, compilation_id=compilation_id)
    return dict(schema_version=VERSION, mode='offline_only', compilation_id=compilation_id,
                legacy_receipt=record, legacy_receipt_sha256=validated['receipt_sha256'],
                legacy_receipt_bytes_hex=raw.hex(), capture_sha256=fingerprint(capture),
                shared_inputs=refs, native_execution_authorized=False)


def validate_shared(package, envelope, *, store, invocation_root, capture,
                    expected_envelope_sha256, opt_in=False, policy=None):
    """Resolve verified CAS bytes into temporary ordinary files for old verifiers.

    The caller-held envelope/capture anchors are not created on mismatch. Source,
    EX5 and log always come from the supplied invocation, never from the CAS.
    """
    if opt_in is not True:
        raise PermissionError('shared compilation requires offline opt-in')
    _object(envelope, {'schema_version','mode','compilation_id','legacy_receipt',
        'legacy_receipt_sha256','legacy_receipt_bytes_hex','capture_sha256',
        'shared_inputs','native_execution_authorized'}, 'shared compilation envelope')
    if (envelope['schema_version'] != VERSION or envelope['mode'] != 'offline_only' or
        envelope['native_execution_authorized'] is not False or
        fingerprint(envelope) != expected_envelope_sha256 or
        fingerprint(capture) != envelope['capture_sha256']):
        raise ValueError('shared compilation contract/anchor mismatch')
    identifier(envelope['compilation_id'])
    raw = bytes.fromhex(envelope['legacy_receipt_bytes_hex'])
    if (hashlib.sha256(raw).hexdigest() != envelope['legacy_receipt_sha256'] or
        _json(raw) != envelope['legacy_receipt'] or
        capture.get('receipt_sha256') != envelope['legacy_receipt_sha256']):
        raise ValueError('legacy receipt binding mismatch')
    record = envelope['legacy_receipt']
    inputs = [record['compiler']['executable']] + [d['artifact'] for d in record['dependencies']]
    refs = envelope['shared_inputs']
    if not isinstance(refs, list) or len(refs) != len(inputs):
        raise ValueError('exact shared input set required')
    root = Path(invocation_root).absolute()
    _safe(root)
    with tempfile.TemporaryDirectory(prefix='sf_shared_verify_') as temp:
        target = Path(temp)
        for i, (ref, original) in enumerate(zip(refs, inputs)):
            ref = validate_reference(ref)
            if (ref['candidate_id'] != record['candidate']['candidate_id'] or
                ref['compilation_id'] != envelope['compilation_id'] or
                ref['role'] != ('compiler_snapshot' if i == 0 else 'dependency_snapshot') or
                ref['name'] != ('compiler' if i == 0 else f'dependency_{i-1:04}') or
                ref['sha256'] != original['sha256']):
                raise ValueError('CAS compilation input binding mismatch')
            data = store.read(ref)
            # _file applies the historical flat filename restrictions before I/O.
            from .prepare import _write
            name = original['path']
            from pathlib import PureWindowsPath
            if not isinstance(name, str) or PureWindowsPath(name).name != name or any(c in name for c in '/\\:\x00') or name in ('.','..') or name.endswith((' ','.')):
                raise ValueError('unsafe shared snapshot filename')
            _write(target/name, data)
        for key in ('source','log','ex5'):
            ref = record[key]
            _safe(root/ref['path'])
            data = _file(root, ref['path'])
            if hashlib.sha256(data).hexdigest() != ref['sha256']:
                raise ValueError('fresh invocation output mismatch')
            _write(target/ref['path'], data)
        _write(target/'receipt.json', raw)
        validated = validate_compile_receipt(package, target/'receipt.json')
        verdict = assess_code1(package, target/'receipt.json', capture,
            expected_capture_sha256=envelope['capture_sha256'], opt_in=True, policy=policy)
    return dict(schema_version=VERSION, validation=validated, policy=verdict,
                invocation_authenticated=False, native_admission='blocked',
                native_execution_authorized=False)


def capture_shared_compilation(package, output, *, backend, store, compilation_id, opt_in=False):
    """One fresh simulated invocation through the existing capture producer."""
    if opt_in is not True or getattr(backend, 'simulated', None) is not True:
        raise PermissionError('only opt-in simulated compilation supported')
    result = capture_compilation(package, output, backend=backend)
    capture = dict(schema_version='sf-shared-synthetic-capture-1',
                   receipt_sha256=result['receipt_sha256'], compilation_id=compilation_id,
                   evidence_kind='synthetic', launch_count=result['invocation_count'])
    envelope = export_shared(package, result['receipt'], store=store,
        compilation_id=compilation_id, capture=capture, opt_in=True)
    return dict(envelope=envelope, capture=capture, producer_result=result)
