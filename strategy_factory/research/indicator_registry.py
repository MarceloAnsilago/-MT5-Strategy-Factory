"""Versioned offline reference indicators. No native equivalence is implied."""
from copy import deepcopy
from decimal import Decimal, localcontext
from .indicator_reference import atr
from ..expressions import integer, number

VERSION = 'sf-indicators-1'
_NAMES = ('SMA', 'EMA', 'RSI', 'ADX', 'DI_PLUS', 'DI_MINUS', 'ATR')


def registry():
    """Return fresh descriptors; callers cannot mutate the registered semantics."""
    result = {}
    for name in _NAMES:
        result[name] = dict(version=VERSION, parameters={'period': {'type': 'integer', 'min': 2, 'max': 500}},
                            series=['close'] if name in ('SMA', 'EMA', 'RSI') else ['ohlc'],
                            buffers=['main', 'plus_di', 'minus_di'] if name == 'ADX' else ['main'],
                            unit='price' if name in ('SMA', 'EMA', 'ATR') else 'scalar',
                            context='single_instrument_timeframe_closed_contiguous_bars',
                            implemented=True, seed={'SMA':'window_mean','EMA':'SMA_then_alpha_2_over_p_plus_1',
                                'RSI':'Wilder_p_deltas_flat_50','ADX':'Wilder_DM_then_p_DX_mean',
                                'DI_PLUS':'Wilder_p_directional_deltas','DI_MINUS':'Wilder_p_directional_deltas',
                                'ATR':'existing_reference_Wilder_first_bar_range'}[name],
                            minimum_bars='2*period' if name=='ADX' else 'period+1' if name in ('RSI','DI_PLUS','DI_MINUS') else 'period',
                            warmup='minimum_bars', pending=['native_validation','forming_indicator'],
                            convergence='not_certified', native_equivalence=False)
    return deepcopy(result)


def history_requirements(name, period):
    if name not in _NAMES:
        raise ValueError('unregistered indicator')
    integer(period, 2, 500)
    minimum = 2 * period if name == 'ADX' else period + (name in ('RSI', 'DI_PLUS', 'DI_MINUS'))
    return dict(minimum_bars=minimum, warmup_bars=minimum, convergence_bars=None)


def values(name, rows, period, buffer='main'):
    """Chronological outputs, None before the documented seed is available."""
    descriptors = registry()
    if type(name) is not str or name not in descriptors or buffer not in descriptors[name]['buffers']:
        raise ValueError('unsupported indicator buffer')
    history_requirements(name, period)
    if not isinstance(rows, (list, tuple)) or len(rows) > 100000:
        raise ValueError('bounded chronological rows required')
    checked = []
    for row in rows:
        if type(row) is not dict or not all(k in row for k in ('open','high','low','close')):
            raise ValueError('OHLC indicator input required')
        r = {k:number(row[k]) for k in ('open','high','low','close')}
        if not 0 < r['low'] <= min(r['open'],r['close']) <= max(r['open'],r['close']) <= r['high']:
            raise ValueError('invalid indicator OHLC')
        checked.append(r)
    rows = checked
    close = [r['close'] for r in rows]
    with localcontext() as ctx:
        ctx.prec = 34
        if name == 'ATR':
            # Reuse the existing float/Wilder reference, including its seed.
            return [None if v is None else number(v) for v in atr(
                [float(r['high']) for r in rows], [float(r['low']) for r in rows],
                [float(v) for v in close], period)]
        result = [None] * len(rows)
        if name in ('SMA', 'EMA'):
            average = None
            for i in range(period - 1, len(rows)):
                if name == 'SMA' or average is None:
                    average = sum(close[i-period+1:i+1]) / period
                else:
                    average += Decimal(2) / (period + 1) * (close[i] - average)
                result[i] = number(average)
            return result
        if name == 'RSI':
            gain = loss = Decimal(0)
            for i in range(1, len(rows)):
                delta = close[i] - close[i-1]
                up, down = max(delta, Decimal(0)), max(-delta, Decimal(0))
                if i <= period:
                    gain += up / period
                    loss += down / period
                else:
                    gain = (gain * (period - 1) + up) / period
                    loss = (loss * (period - 1) + down) / period
                if i >= period:
                    result[i] = (Decimal(50) if gain == loss == 0 else Decimal(100) if loss == 0
                                 else number(100 - 100 / (1 + gain / loss)))
            return result
        # One shared directional movement implementation for ADX and both DIs.
        tr = plus = minus = Decimal(0)
        dxs = []
        adx = None
        for i in range(1, len(rows)):
            current, previous = rows[i], rows[i-1]
            h,l = number(current['high']), number(current['low'])
            up, down = h-number(previous['high']), number(previous['low'])-l
            true_range = max(h-l, abs(h-close[i-1]), abs(l-close[i-1]))
            pdm = up if up > down and up > 0 else Decimal(0)
            mdm = down if down > up and down > 0 else Decimal(0)
            if i <= period:
                tr += true_range; plus += pdm; minus += mdm
            else:
                tr = tr - tr / period + true_range
                plus = plus - plus / period + pdm
                minus = minus - minus / period + mdm
            if i < period:
                continue
            pdi, mdi = (100*plus/tr, 100*minus/tr) if tr else (Decimal(0), Decimal(0))
            dx = 100*abs(pdi-mdi)/(pdi+mdi) if pdi+mdi else Decimal(0)
            dxs.append(dx)
            if len(dxs) == period:
                adx = sum(dxs) / period
            elif len(dxs) > period:
                adx = (adx * (period-1) + dx) / period
            selected = (pdi if name == 'DI_PLUS' or buffer == 'plus_di' else
                        mdi if name == 'DI_MINUS' or buffer == 'minus_di' else adx)
            # ADX buffers share the main buffer's conservative warmup contract.
            if selected is not None and (name != 'ADX' or adx is not None):
                result[i] = number(selected)
        return result
