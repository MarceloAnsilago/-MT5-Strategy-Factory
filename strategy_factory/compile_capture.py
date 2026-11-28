"""Simulated compilation capture only. No native compiler backend or launcher."""
import argparse
import hashlib
from pathlib import Path, PureWindowsPath

from .compile_receipt import validate_compile_receipt
from .generator import canonical
from .prepare import _destination, _write
from .validate_package import _file, validate_package


def _reference(directory, name):
    data = _file(directory, name)
    return {'path': name, 'sha256': hashlib.sha256(data).hexdigest()}


class SimulatedCompilerBackend:
    """Writes unmistakably synthetic artifacts; never executes a binary."""
    simulated = True

    def invoke(self, directory, *, source_name, log_name, ex5_name, expected_source_path, timeout):
        _write(directory / log_name,
               (expected_source_path + " : information: compiling '" + source_name +
                "'\r\nResult: 0 errors, 0 warnings, synthetic capture\r\n").encode('utf-16'))
        _write(directory / ex5_name, b'SYNTHETIC EX5: NOT A COMPILED PROGRAM\n')
        _write(directory / 'compiler.snapshot', b'SYNTHETIC COMPILER: NOT EXECUTABLE\n')
        _write(directory / 'dependency.snapshot', b'SYNTHETIC INCLUDE SNAPSHOT\n')
        return dict(exit_code=0,
                    compiler=dict(name='simulated compiler', version='fixture-1',
                                  executable=_reference(directory, 'compiler.snapshot')),
                    dependencies=[dict(name='Trade/Trade.mqh (synthetic)',
                                       artifact=_reference(directory, 'dependency.snapshot'))])


def capture_compilation(package, output, *, backend, timeout=30):
    """One simulated call in a new directory; failures retain partial evidence.

    Injected backends are trusted test code, must declare simulated=True and
    implement invoke with cooperative timeout (raising TimeoutError). No retry.
    The receipt proves file coherence only; this capture is explicitly synthetic.
    """
    if getattr(backend, 'simulated', None) is not True:
        raise ValueError('only explicitly simulated backends are supported')
    if type(timeout) not in (int, float) or not 0 < timeout <= 600:
        raise ValueError('invalid simulated timeout')
    package = Path(package).absolute()
    validated = validate_package(package)
    output = _destination(output)
    if output.resolve().is_relative_to(package.resolve()):
        raise ValueError('capture output must be outside package')
    source_name = validated['candidate']['source_file']
    source = _file(package, source_name)
    expected_hash = validated['candidate']['source_sha256']
    if hashlib.sha256(source).hexdigest() != expected_hash:
        raise ValueError('package source changed before copy')
    output.mkdir(exist_ok=False)
    calls = 0
    log_name, ex5_name = 'compile.log', PureWindowsPath(source_name).with_suffix('.ex5').name
    # Logical Windows identity used in synthetic logs; never opened as a path.
    expected_source_path = str(PureWindowsPath('C:/SIMULATED_CAPTURE') / output.name / source_name)
    try:
        _write(output / source_name, source)
        if _file(output, source_name) != source:
            raise ValueError('staged source copy mismatch')
        for name in (log_name, ex5_name, 'receipt.json', '.receipt.pending.json'):
            if (output / name).exists():
                raise ValueError('output artifact already exists before invocation')
        _write(output / 'invocation.json', canonical(dict(
            schema_version='1.0', simulation=True, invocation_limit=1, consumed=True,
            package_manifest_sha256=validated['manifest_sha256'], source_sha256=expected_hash,
            expected_source_path=expected_source_path, timeout=timeout,
            log_absent_before=True, ex5_absent_before=True)).encode())
        calls = 1
        outcome = backend.invoke(output, source_name=source_name, log_name=log_name,
                                 ex5_name=ex5_name, expected_source_path=expected_source_path,
                                 timeout=timeout)
        _write(output / 'backend_result.json', canonical(outcome).encode())
        if _file(output, source_name) != source:
            raise ValueError('source altered during capture')
        if validate_package(package) != validated:
            raise ValueError('package changed during capture')
        record = dict(schema_version='1.0', artifact_type='offline_compilation_receipt',
                      package_manifest_sha256=validated['manifest_sha256'],
                      candidate=validated['candidate'], expected_source_path=expected_source_path,
                      source=_reference(output, source_name), compiler=outcome['compiler'],
                      dependencies=outcome['dependencies'], exit_code=outcome['exit_code'],
                      log=_reference(output, log_name), ex5=_reference(output, ex5_name))
        pending = output / '.receipt.pending.json'
        _write(pending, canonical(record).encode())
        result = validate_compile_receipt(package, pending)
        if (output / 'receipt.json').exists():
            raise ValueError('backend supplied an unexpected final receipt')
        _write(output / 'capture_result.json', canonical(dict(
            schema_version='1.0', simulation=True, invocation_count=calls,
            status=result['status'], exit_code=outcome['exit_code'],
            invocation_proven=False, native_admission='blocked')).encode())
        pending.rename(output / 'receipt.json')
        return dict(result, simulation=True, invocation_count=calls,
                    receipt=str(output / 'receipt.json'))
    except Exception as error:
        # No cleanup and no exception-message persistence from injected code.
        failure = output / 'capture_failure.json'
        try:
            _write(failure, canonical(dict(schema_version='1.0', simulation=True,
                   invocation_count=calls, status='invalid_capture',
                   error_type=type(error).__name__, native_admission='blocked')).encode())
        except OSError:
            pass
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = capture_compilation(args.package, args.output, backend=SimulatedCompilerBackend())
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        parser.exit(2, f'simulated capture failed: {type(error).__name__}; partial evidence retained\n')
    print(canonical(result))


if __name__ == '__main__':
    main()
