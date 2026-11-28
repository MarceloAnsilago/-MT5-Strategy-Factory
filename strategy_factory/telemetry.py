"""SFO09 telemetry 1.1.0 and SET contracts; no execution or native admission."""
import math
import re

from .traceability import parse_set


def validate_run_id(run_id):
    if not isinstance(run_id, str) or not re.fullmatch(r'local_[0-9a-f]{32}', run_id):
        raise ValueError('invalid run_id')
    return run_id


def render_run_set(run_id):
    """Return ASCII bytes for a future separate attempt artifact, not a package edit."""
    return ('InpRunId=' + validate_run_id(run_id) + '\n').encode('ascii')


def validate_run_set(text, *, run_id):
    expected = render_run_set(run_id).decode('ascii')
    # parse_set is shared; strict byte-equivalent text additionally forbids ranges,
    # duplicate fields, comments and unrelated strategy inputs in this contract.
    if parse_set(text) != {'InpRunId': run_id} or text != expected:
        raise ValueError('run SET mismatch')
    return run_id


def read_telemetry(journal, *, run_id, candidate_id, spec_sha256):
    """Read caller-scoped journal text, validating identity, order and counters.

    Does not infer trades/deals/Tester liquidation from EA request counters.
    Consistency of a fixture is not proof of native execution or approval.
    """
    validate_run_id(run_id)
    if (not isinstance(spec_sha256, str) or not re.fullmatch('[0-9a-f]{64}', spec_sha256) or
            candidate_id != 'g1_' + spec_sha256[:16]):
        raise ValueError('invalid candidate/specification identity')
    identity = f'candidate={candidate_id} run={run_id} spec={spec_sha256}'
    events, orders, stats = [], [], {}
    counts = None
    halted = False
    for line in journal.splitlines():
        if 'SFO09 ' not in line:
            continue
        marker = line.split('SFO09 ', 1)[1]
        kind, _, payload = marker.partition(' ')
        if payload != identity and not payload.startswith(identity + ' '):
            raise ValueError('telemetry identity mismatch')
        suffix = payload[len(identity):].lstrip()
        events.append(kind)
        if kind == 'INIT':
            if suffix or events != ['INIT']:
                raise ValueError('one initial INIT required')
        elif not events or events[0] != 'INIT' or 'END' in events[:-1]:
            raise ValueError('telemetry event order invalid')
        elif kind == 'ORDER':
            if halted or stats:
                raise ValueError('request after HALT/statistics')
            match = re.fullmatch(r'action=(buy|sell|close) sent=([01]) retcode=(\d+) deal=(\d+) order=(\d+) confirmed=([01])', suffix)
            if not match:
                raise ValueError('invalid ORDER marker')
            action, sent, code, deal, order, confirmed = match.groups()
            order = dict(action=action, sent=int(sent), retcode=int(code), deal=int(deal),
                         order=int(order), confirmed=int(confirmed))
            if order['confirmed'] and (not order['sent'] or order['retcode'] != 10009 or
                                       not order['deal'] or not order['order']):
                raise ValueError('invalid confirmed request')
            orders.append(order)
        elif kind == 'STAT':
            match = re.fullmatch(r'name=(net_profit|trades|deals) value=(UNAVAILABLE|[+-]?\d+(?:\.\d+)?)', suffix)
            if not match or match[1] in stats:
                raise ValueError('invalid or duplicate STAT')
            key, raw = match.groups()
            value = None if raw == 'UNAVAILABLE' else float(raw)
            if value is not None and (not math.isfinite(value) or abs(value) >= 1e100 or
                    (key in ('trades', 'deals') and (value < 0 or not value.is_integer()))):
                raise ValueError('invalid statistic')
            stats[key] = value
        elif kind == 'HALT':
            if suffix:
                raise ValueError('invalid HALT marker')
            halted = True
        elif kind == 'END':
            match = re.fullmatch(r'requests=(\d+) rejected=(\d+) errors=(\d+) buys=(\d+) sells=(\d+) close_requests=(\d+) closes=(\d+) halted=([01])', suffix)
            if not match or counts is not None:
                raise ValueError('invalid or duplicate END')
            counts = dict(zip(('requests', 'rejected', 'errors', 'buys', 'sells',
                               'close_requests', 'closes', 'halted'), map(int, match.groups())))
        else:
            raise ValueError('unknown telemetry marker')
    if events.count('INIT') != 1 or counts is None or events[-1] != 'END' or set(stats) != {'net_profit', 'trades', 'deals'}:
        raise ValueError('complete INIT/STAT/END required')
    expected = dict(requests=len(orders),
                    rejected=sum(not o['sent'] or o['retcode'] != 10009 for o in orders),
                    errors=sum(o['sent'] and o['retcode'] == 10009 and not o['confirmed'] for o in orders),
                    buys=sum(o['action'] == 'buy' and o['confirmed'] for o in orders),
                    sells=sum(o['action'] == 'sell' and o['confirmed'] for o in orders),
                    close_requests=sum(o['action'] == 'close' for o in orders),
                    closes=sum(o['action'] == 'close' and o['confirmed'] for o in orders),
                    halted=int(halted))
    if counts != expected:
        raise ValueError('telemetry count mismatch')
    if (counts['rejected'] or counts['errors']) and not halted:
        raise ValueError('unconfirmed request must halt')
    return dict(status='telemetry_consistent', run_id=run_id, candidate_id=candidate_id,
                spec_sha256=spec_sha256, counts=counts, statistics=stats, requests=orders,
                zero_ea_requests_proven=counts['requests'] == 0,
                trades=stats['trades'], deals=stats['deals'], tester_final_liquidations=None,
                zero_operations_proven=(stats['trades'] == 0 and stats['deals'] == 0 and counts['requests'] == 0),
                native_execution_approved=False)
