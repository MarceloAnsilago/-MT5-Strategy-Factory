"""Opt-in offline code-1 assessment. Never emits a native review decision."""
from pathlib import Path, PureWindowsPath
import re

from .analysis import read_artifact
from .batch_manifest import fingerprint
from .compile_receipt import validate_compile_receipt, _windows_source
from .validate_package import _file, _json, _object


POLICY = 'sf-o10-code1-offline-1'
CAPTURE_FIELDS = {'schema_version', 'invocation_id', 'evidence_kind', 'receipt_sha256',
    'candidate_id', 'package_manifest_sha256', 'expected_source_path', 'compiler',
    'source_before', 'source_after', 'dependencies_before', 'dependencies_after',
    'compiler_before', 'compiler_after', 'log_sha256', 'ex5_sha256', 'exit_code',
    'launch_count', 'directory_created_exclusively', 'log_absent_before',
    'ex5_absent_before', 'process_terminated', 'timed_out', 'started_ns',
    'finished_ns', 'ex5_mtime_ns', 'log_mtime_ns', 'include_root', 'timeout_seconds',
    'log_complete', 'log_size_bytes'}


def assess_code1(package, receipt, capture, *, expected_capture_sha256,
                 opt_in=False, policy=None):
    """Require pinned capture claims in addition to existing byte validation.

    Capture digests prove integrity against a caller-held anchor, not authenticity.
    Even an eligible assessment cannot satisfy validate_launch_gate. Production
    capture provenance and policy homologation remain separate unimplemented gates.
    No compiler, executable, account, reservation or worker is invoked here.
    """
    if opt_in is not True:
        raise PermissionError('offline_compilation_policy_requires_opt_in')
    if policy is None:
        policy = read_artifact(Path(__file__).resolve().parents[1] /
                               'config/tester/sf_o10.compile_policy.offline.json')
    _object(policy, {'schema_version', 'mode', 'approved_compilers'}, 'offline policy')
    if policy['schema_version'] != POLICY or policy['mode'] != 'offline_only':
        raise ValueError('unsupported offline policy')
    if not isinstance(policy['approved_compilers'], list) or not policy['approved_compilers']:
        raise ValueError('compiler allowlist required')
    for compiler in policy['approved_compilers']:
        _object(compiler, {'name', 'version', 'build', 'sha256'}, 'approved compiler')
        if (type(compiler['build']) is not int or compiler['build'] <= 0 or
                compiler['version'] != '5.0.0.' + str(compiler['build']) or
                not re.fullmatch('[0-9a-f]{64}', compiler['sha256'])):
            raise ValueError('invalid compiler identity')
    validated = None
    try:
        validated = validate_compile_receipt(package, receipt)
        if validated['exit_code'] != 1 or validated['status'] != 'review_required':
            raise ValueError('policy_only_covers_original_code_1')
        _object(capture, CAPTURE_FIELDS, 'capture')
        if (not re.fullmatch('[0-9a-f]{64}', str(expected_capture_sha256)) or
                fingerprint(capture) != expected_capture_sha256):
            raise ValueError('capture_anchor_mismatch')
        if capture['schema_version'] != 'compilation-invocation-1':
            raise ValueError('unsupported_capture_schema')
        if capture['evidence_kind'] not in ('synthetic', 'observed'):
            raise ValueError('capture_evidence_kind_required')
        if not re.fullmatch('[0-9a-f]{32}', str(capture['invocation_id'])):
            raise ValueError('unique_invocation_identity_required')
        compiler = validated['compiler']
        approved = [c for c in policy['approved_compilers']
                    if (c['name'], c['version'], c['sha256']) ==
                    (compiler['name'], compiler['version'], compiler['executable']['sha256'])]
        if len(approved) != 1 or capture['compiler'] != approved[0]:
            raise ValueError('compiler_identity_build_or_hash_not_approved')
        expected = dict(receipt_sha256=validated['receipt_sha256'],
            candidate_id=validated['candidate']['candidate_id'],
            package_manifest_sha256=validated['package_manifest_sha256'],
            source_before=validated['source']['sha256'], source_after=validated['source']['sha256'],
            compiler_before=compiler['executable']['sha256'], compiler_after=compiler['executable']['sha256'],
            dependencies_before=validated['dependencies'], dependencies_after=validated['dependencies'],
            log_sha256=validated['log']['sha256'], ex5_sha256=validated['ex5']['sha256'])
        if any(capture[k] != value for k, value in expected.items()):
            raise ValueError('capture_candidate_receipt_or_artifacts_diverge')
        if validated['ex5']['sha256'] in {validated['source']['sha256'],
                compiler['executable']['sha256'],validated['log']['sha256'],
                *(d['artifact']['sha256'] for d in validated['dependencies'])}:
            raise ValueError('ex5_reuses_a_non_binary_input_or_log')
        raw = _json(_file(Path(receipt).absolute().parent, Path(receipt).name))
        if capture['expected_source_path'] != raw['expected_source_path']:
            raise ValueError('capture_source_path_diverges')
        if (type(capture['exit_code']) is not int or capture['exit_code'] != 1 or
                type(capture['launch_count']) is not int or capture['launch_count'] != 1 or
                any(capture[k] is not True for k in ('directory_created_exclusively',
                    'log_absent_before', 'ex5_absent_before', 'process_terminated', 'log_complete')) or
                capture['timed_out'] is not False):
            raise ValueError('fresh_single_completed_invocation_required')
        for k in ('started_ns', 'finished_ns', 'ex5_mtime_ns', 'log_mtime_ns'):
            if type(capture[k]) is not int or capture[k] <= 0:
                raise ValueError('invalid_capture_clock')
        if (type(capture['timeout_seconds']) is not int or not 0 < capture['timeout_seconds'] <= 600 or
                capture['finished_ns']-capture['started_ns'] > capture['timeout_seconds']*10**9):
            raise ValueError('invalid_or_exceeded_compilation_timeout')
        if not (capture['started_ns'] < capture['finished_ns'] and
                all(capture['started_ns'] <= capture[k] <= capture['finished_ns']
                    for k in ('ex5_mtime_ns', 'log_mtime_ns'))):
            raise ValueError('stale_or_unfinished_output')
        data = _file(Path(receipt).absolute().parent, validated['log']['path'])
        if type(capture['log_size_bytes']) is not int or capture['log_size_bytes'] != len(data):
            raise ValueError('incomplete_log_byte_range')
        text = data.decode('utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
        lines = [s.rstrip() for s in text.splitlines() if s.strip()]
        # More restrictive than the compatibility receipt parser: native absolute
        # invocation, complete progress and one final summary, no unknown lines.
        expected_path = capture['expected_source_path']
        if (not lines or lines[0] != expected_path + ' : information: compiling ' + expected_path or
                len([s for s in lines if ': information: compiling ' in s]) != 1 or
                lines.count(' : information: code generated') != 1 or
                not re.fullmatch(r"Result: 0 errors, 0 warnings, \d+ ms elapsed, cpu='X64 Regular'", lines[-1])):
            raise ValueError('complete_unambiguous_native_log_required')
        include_root = _windows_source(capture['include_root'])
        dependencies = {include_root / PureWindowsPath(d['name']) for d in validated['dependencies']}
        if any(not p.is_relative_to(include_root) or '..' in p.parts for p in dependencies):
            raise ValueError('dependency_path_outside_include_root')
        includes = []
        progress = []
        visited = {_windows_source(expected_path)}
        generating = False
        for line in lines[1:-1]:
            if line == ' : information: code generated':
                if line != lines[-2]:
                    raise ValueError('code_generation_not_final')
            elif line == ' : information: generating code' and not generating:
                generating = True
            elif generating and re.fullmatch(r' : information: generating code \d+%', line):
                progress.append(int(re.search(r'(\d+)%', line)[1]))
            elif not generating and ' : information: including ' in line:
                parent, target = line.split(' : information: including ', 1)
                target = _windows_source(target)
                if _windows_source(parent) not in visited or target not in dependencies or target in visited:
                    raise ValueError('unknown_reused_or_unbound_dependency')
                visited.add(target)
                includes.append(target)
            else:
                raise ValueError('unknown_or_ambiguous_log_record')
        if (set(includes) != dependencies or len(includes) != len(dependencies) or
                not progress or progress[-1] != 100 or
                any(not 0 <= n <= 100 for n in progress) or
                any(a >= b for a,b in zip(progress,progress[1:]))):
            raise ValueError('incomplete_dependencies_or_code_generation')
        reasons = []
    except (ValueError, TypeError, KeyError, OSError, UnicodeError) as error:
        # Exception messages can contain private machine paths. Stable type only;
        # specific checks use identifiers, exposed only for our own ValueErrors.
        reason = str(error) if type(error) is ValueError and re.fullmatch('[a-z0-9_]+', str(error)) else type(error).__name__
        reasons = [reason]
    try:
        capture_hash=fingerprint(capture)
    except (ValueError,TypeError):
        capture_hash=None
    return dict(schema_version=POLICY, mode='offline_only',
        assessment='eligible_offline' if not reasons else 'rejected_offline', reasons=reasons,
        original_exit_code=validated['exit_code'] if validated else None,
        original_status=validated['status'] if validated else None,
        receipt_sha256=validated['receipt_sha256'] if validated else None,
        policy_sha256=fingerprint(policy), capture_sha256=capture_hash,
        native_admission='blocked', native_execution_authorized=False,
        production_approved=False, invocation_authenticated=False,
        evidence_kind=capture.get('evidence_kind') if isinstance(capture,dict) else None,
        limitations=['capture_claims_require_independent_authenticated_producer',
                     'offline_assessment_is_not_accept_this_receipt_divergence'])
