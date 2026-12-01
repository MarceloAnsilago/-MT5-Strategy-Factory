"""Conservative extraction of explicit MT5 HTML / normalized JSON statistics."""
import json
import math
import re
import unicodedata
from datetime import datetime
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path


def normalized(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value.lower())
                   if not unicodedata.combining(c)).strip().rstrip(':').rstrip()


ALIASES = {
    'net_profit': ('total net profit', 'lucro liquido total', 'lucro liquido'),
    'profit_factor': ('profit factor', 'fator de lucro'),
    'balance_drawdown_absolute': ('balance drawdown absolute', 'rebaixamento absoluto do saldo'),
    'balance_drawdown_relative': ('balance drawdown relative', 'rebaixamento relativo do saldo'),
    'equity_drawdown_absolute': ('equity drawdown absolute', 'rebaixamento absoluto do capital liquido'),
    'equity_drawdown_relative': ('equity drawdown relative', 'rebaixamento relativo do capital liquido'),
    'trades': ('total trades', 'total de negociacoes'),
    'win_rate': ('profit trades (% of total)', 'negociacoes com lucro (% do total)'),
    'expected_payoff': ('expected payoff', 'retorno esperado', 'retorno esperado (payoff)'),
    'initial_balance': ('initial deposit', 'deposito inicial'),
    'final_balance': ('final balance', 'saldo final'),
    'gross_profit': ('gross profit', 'lucro bruto'),
    'gross_loss': ('gross loss', 'perda bruta'),
    'deals': ('total deals', 'ofertas total', 'total de negocios'),
    'orders': ('total orders', 'total de ordens'),
    'positions': ('total positions', 'total de posicoes'),
    'winning_trades': ('profit trades (% of total)', 'negociacoes com lucro (% do total)', 'negociacoes com lucro (% of total)'),
    'losing_trades': ('loss trades (% of total)', 'negociacoes com perda (% do total)', 'negociacoes com perda (% of total)'),
    'history_quality': ('history quality', 'qualidade do historico'),
}
ALIASES['win_rate'] += ('negociacoes com lucro (% of total)',)
COUNT_METRICS = frozenset(('trades', 'deals', 'orders', 'positions', 'winning_trades', 'losing_trades'))


class TableCells(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.row = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.row = []
        if tag in ('td', 'th'):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.cell is not None:
            self.row.append(''.join(self.cell).strip())
            self.cell = None
        if tag == 'tr':
            self.rows.append(self.row)


def number(value):
    text = str(value).replace('\u00a0', '').replace(' ', '')
    if not re.fullmatch(r'[+-]?\d+(?:[.,]\d+)*', text):
        raise ValueError('unavailable numeric value')
    if ',' in text and '.' in text:
        if text.rfind(',') > text.rfind('.'):
            text = text.replace('.', '').replace(',', '.')
        else:
            text = text.replace(',', '')
    else:
        text = text.replace(',', '.')
    result = float(text)
    if not math.isfinite(result):
        raise ValueError('non-finite value')
    return result


def _html_history(rows):
    """Read complete native MT5 order/deal tables; never equate their counts to trades.

    The supported layout has explicit column headers, a closing deal totals row,
    and a separate order section. Unknown, duplicate or truncated layouts stay absent.
    """
    order_headers = [i for i, r in enumerate(rows) if len(r) == 11 and
                     normalized(r[1]) in ('order', 'ordem') and
                     normalized(r[3]) in ('type', 'tipo') and normalized(r[4]) == 'volume']
    deal_headers = [i for i, r in enumerate(rows) if len(r) == 13 and
                    normalized(r[1]) in ('deal', 'oferta') and
                    normalized(r[4]) in ('direction', 'direcao') and
                    normalized(r[8]) in ('commission', 'comissao') and normalized(r[9]) == 'swap' and
                    normalized(r[10]) in ('profit', 'lucro') and normalized(r[11]) in ('balance', 'saldo')]
    if not order_headers and not deal_headers:
        return {'status': 'unavailable', 'statistics': {}, 'issues': []}
    try:
        if len(order_headers) != 1 or len(deal_headers) != 1 or order_headers[0] >= deal_headers[0]:
            raise ValueError('ambiguous native history headers')

        def money(text):
            n = number(text)
            if abs(n) >= 1e100:
                raise ValueError('invalid history money')
            return Decimal(str(n))

        def ticket(text):
            if not re.fullmatch(r'[1-9]\d*', text):
                raise ValueError('invalid history ticket')
            return text  # preserve exact large identifiers, never float-cast tickets

        orders = []
        for row in rows[order_headers[0]+1:deal_headers[0]]:
            if not any(row) or (len(row) == 1 and normalized(row[0]) in ('deals', 'transacoes')):
                continue
            if len(row) != 11:
                raise ValueError('malformed native order row')
            datetime.strptime(row[0], '%Y.%m.%d %H:%M:%S')
            orders.append(ticket(row[1]))
        if len(set(orders)) != len(orders):
            raise ValueError('duplicate native order ticket')
        deals, totals = [], None
        for row in rows[deal_headers[0]+1:]:
            if not any(row):
                continue
            if len(row) == 6 and row[0] == '' and totals is None:
                totals = dict(zip(('commission', 'swap', 'profit', 'final_balance'),
                                  (money(x) for x in row[1:5])))
                continue
            if totals is not None or len(row) != 13:
                raise ValueError('malformed or trailing native deal row')
            datetime.strptime(row[0], '%Y.%m.%d %H:%M:%S')
            kind = row[3].lower()
            if kind not in ('buy', 'sell', 'balance'):
                raise ValueError('unsupported financial deal type')
            market = kind in ('buy', 'sell')
            if market and (row[4].lower() not in ('in', 'out', 'in/out', 'out by') or money(row[5]) <= 0):
                raise ValueError('invalid native market deal')
            deals.append(dict(ticket=ticket(row[1]), time=row[0], type=kind, direction=row[4].lower(),
                order=ticket(row[7]) if market else None,
                **{k: money(row[i]) for k, i in [('commission', 8), ('swap', 9), ('profit', 10), ('balance', 11)]}))
        if totals is None or not deals or len({r['ticket'] for r in deals}) != len(deals):
            raise ValueError('incomplete or duplicate native deals')
        if [r['time'] for r in deals] != sorted(r['time'] for r in deals):
            raise ValueError('unordered native deals')
        market = [r for r in deals if r['type'] in ('buy', 'sell')]
        funding = [r for r in deals if r['type'] == 'balance']
        linked = all(r['order'] in orders for r in market)
        flows = [abs(r['balance'] - (deals[i-1]['balance'] if i else Decimal(0)) -
                     r['profit'] - r['commission'] - r['swap']) for i, r in enumerate(deals)]
        sums = {k: sum((r[k] for r in market), Decimal(0)) for k in ('commission', 'swap', 'profit')}
        total_costs = {k: sum((r[k] for r in deals), Decimal(0)) for k in ('commission', 'swap')}
        return {'status': 'complete', 'issues': [],
                'statistics': {'orders': len(orders), 'final_balance': float(totals['final_balance'])},
                'market_deals': len(market), 'funding_records': len(funding),
                'cash_flows': float(sum((r['profit']+r['commission']+r['swap'] for r in funding), Decimal(0))),
                'market_totals': {k: float(v) for k, v in sums.items()},
                'all_record_costs': {k: float(v) for k, v in total_costs.items()},
                'native_totals_row': {k: float(v) for k, v in totals.items()},
                'last_deal_balance': float(deals[-1]['balance']),
                'maximum_balance_flow_residual': float(max(flows)), 'all_market_orders_linked': linked,
                'other_costs': None, 'position_count': None,
                'count_semantics': 'Orders are unique explicit order rows; market deals exclude funding. Trades and positions are never inferred.'}
    except (ValueError, TypeError):
        return {'status': 'inconclusive', 'statistics': {}, 'issues': ['native history incomplete, ambiguous or unsupported']}


def _additional_html_metrics(rows):
    labels = {'balance_drawdown_maximal': ('balance drawdown maximal', 'rebaixamento maximo do saldo'),
              'equity_drawdown_maximal': ('equity drawdown maximal', 'rebaixamento maximo do capital liquido'),
              'margin_level': ('margin level', 'nivel de margem')}
    found = {key: [] for key in labels}
    for row in rows:
        for i, cell in enumerate(row[:-1]):
            for key, aliases in labels.items():
                if normalized(cell) in aliases:
                    found[key].append(row[i+1])
    result = {}
    for key, values in found.items():
        if len(values) != 1:
            continue
        raw = values[0]
        pattern = r'([\d., ]+)\s*%' if key == 'margin_level' else r'([\d., ]+)\s*\(([\d., ]+)\s*%\)'
        match = re.fullmatch(pattern, raw.strip())
        if match:
            try:
                value = number(match[1])
                if value < 0 or value >= 1e100:
                    continue
                item = {'value': value, 'unit': 'percent' if key == 'margin_level' else 'account_currency', 'raw': raw}
                if key != 'margin_level':
                    item['percent'] = number(match[2])
                    if item['percent'] < 0 or item['percent'] >= 1e100:
                        continue
                result[key] = item
            except ValueError:
                pass
    return result


def analyze_report(source, *, legacy=False):
    """Absent/ambiguous statistics stay None; never infer wins from deals.

    legacy reproduces the sealed SF-O08 analysis contract, used only by its
    historical importer. New analyses use corrected mappings by default.
    """
    raw = source
    if isinstance(source, Path):
        data = source.read_bytes()
        raw = data.decode('utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
    if isinstance(raw, str) and raw.lstrip().startswith('{'):
        raw = json.loads(raw)
    found = {}
    native_mapping = {}
    derived_metrics = {}
    history = {'status': 'unavailable', 'statistics': {}, 'issues': []}
    additional_metrics = {}
    if isinstance(raw, dict):
        # Rico's native backtest JSON uses profit for total test profit.
        # Require its identifying fields; do not reinterpret arbitrary profit objects.
        if all(key in raw for key in ('run_id', 'generated_bars', 'generated_ticks', 'initial_deposit', 'profit', 'trades')) and 'statistics' not in raw:
            raw = dict(raw)
            original = dict(raw)
            # Conflicting aliases must not silently prefer one value.
            if 'net_profit' in raw and raw['net_profit'] != raw['profit']:
                raw['net_profit'] = None
            else:
                raw['net_profit'] = raw['profit']
            if 'initial_balance' in raw and raw['initial_balance'] != raw['initial_deposit']:
                raw['initial_balance'] = None
            else:
                raw['initial_balance'] = raw['initial_deposit']
            # The Rico JSON reports gross_loss as a positive magnitude, unlike
            # TesterStatistics/normalized JSON where losing money is negative.
            if 'gross_loss' in raw:
                try:
                    value = -abs(number(raw['gross_loss']))
                    raw['gross_loss'] = value
                    native_mapping['gross_loss'] = {'field':'gross_loss','raw':str(original['gross_loss']),
                                                   'operation':'negative magnitude','value':value}
                except (ValueError, TypeError):
                    pass
            for target,field in (('winning_trades','profit_trades'),('losing_trades','loss_trades'),
                    ('balance_drawdown_relative','rel_drawdown_percent_balance'),
                    ('equity_drawdown_relative','rel_drawdown_percent_equity')):
                if field in raw:
                    raw[target] = raw[field] if target not in raw or raw[target]==raw[field] else None
                    native_mapping[target] = {'field':field,'raw':str(original[field])}
            # These are explicit calculations, kept separate from reported metrics.
            for target,field in (('balance_drawdown_absolute','balance_min'),('equity_drawdown_absolute','equity_min')):
                try:
                    initial,minimum = number(original['initial_deposit']),number(original[field])
                    if initial<0 or max(abs(initial),abs(minimum))>=1e100:
                        raise ValueError('invalid native balance')
                    derived_metrics[target] = {'value':max(0,initial-minimum),
                       'formula':'max(0, initial_deposit - '+field+')',
                       'operands':{'initial_deposit':initial,field:minimum}}
                except (KeyError,ValueError,TypeError):
                    pass
            try:
                wins,trades = number(original['profit_trades']),number(original['trades'])
                if not (wins.is_integer() and trades.is_integer() and 0<=wins<=trades and trades>0):
                    raise ValueError('invalid trade counts')
                derived_metrics['win_rate'] = {'value':100*wins/trades,
                    'formula':'100 * profit_trades / trades',
                    'operands':{'profit_trades':int(wins),'trades':int(trades)}}
            except (KeyError,ValueError,TypeError):
                pass
        stats = raw.get('statistics', raw)
        if isinstance(stats, dict):
            found = {k: [v] for k, v in stats.items() if k in ALIASES and v is not None}
    elif isinstance(raw, str):
        parser = TableCells()
        parser.feed(raw)
        for row in parser.rows:
            for i, cell in enumerate(row[:-1]):
                for key, labels in ALIASES.items():
                    if legacy and key == 'expected_payoff':
                        labels = tuple(label for label in labels if label != 'retorno esperado (payoff)')
                    if normalized(cell) in labels:
                        found.setdefault(key, []).append(row[i + 1])
        if not legacy:
            history = _html_history(parser.rows)
            additional_metrics = _additional_html_metrics(parser.rows)
        for key, value in history['statistics'].items():
            if not found.get(key):
                found[key] = [value]
                native_mapping[key] = {'field': 'native_history.'+key, 'raw': str(value),
                                       'operation': 'explicit totals row' if key == 'final_balance' else 'count unique complete order rows'}
    metrics, issues, availability = {}, [], {}
    for key in ALIASES:
        values = found.get(key, [])
        try:
            if len(values) != 1 or isinstance(values[0], bool):
                raise ValueError('missing or duplicate')
            value = values[0]
            if key in ('win_rate', 'balance_drawdown_relative', 'equity_drawdown_relative', 'history_quality'):
                # win_rate normalized JSON is percent; HTML wins contain count (percent).
                matches = re.findall(r'([+-]?[\d.,]+)\s*%', str(value))
                if len(matches)>1:
                    raise ValueError('ambiguous percentages')
                value = number(matches[0]) if matches else number(value)
                if value < 0 or (key in ('win_rate', 'history_quality') and value > 100):
                    raise ValueError('invalid percentage')
            elif key in ('winning_trades', 'losing_trades') and isinstance(value, str) and '(' in value:
                match = re.fullmatch(r'\s*(\d+)\s*\([\d.,]+\s*%\)\s*', value)
                if not match:
                    raise ValueError('ambiguous trade count')
                value = number(match.group(1))
            else:
                value = number(value)
            if abs(value)>=1e100:
                raise ValueError('native sentinel or implausible magnitude')
            if key in COUNT_METRICS and (value < 0 or not value.is_integer()):
                raise ValueError('invalid trade count')
            if key in ('gross_profit', 'profit_factor', 'balance_drawdown_absolute', 'equity_drawdown_absolute') and value<0:
                raise ValueError('invalid sign')
            if key == 'gross_loss' and value>0:
                raise ValueError('ambiguous gross loss sign')
            metrics[key] = int(value) if key in COUNT_METRICS else value
            availability[key] = 'available'
        except (ValueError, TypeError):
            metrics[key] = None
            availability[key] = 'unavailable' if not values else 'inconclusive'
            issues.append(key + ': indisponivel ou inconclusivo')
    if metrics['gross_loss'] == 0:
        metrics['profit_factor'] = None
        availability['profit_factor'] = 'infinite' if (metrics['gross_profit'] or 0)>0 else 'undefined'
        issues.append('profit_factor: sem denominador de perdas; nenhum numero finito publicado')
    elif found.get('profit_factor') and str(found['profit_factor'][0]).strip().lower() in ('inf', '+inf', 'infinity', '+infinity', '∞'):
        metrics['profit_factor'] = None
        availability['profit_factor'] = 'infinite'
    if metrics['trades'] == 0:
        for key in ('win_rate', 'expected_payoff'):
            metrics[key] = None
            availability[key] = 'not_applicable'
        issues.append('win_rate/expected_payoff: sem operacoes')
    periods = None
    # Accept explicitly aggregated periods in the normalized JSON contract only.
    if isinstance(raw, dict) and isinstance(raw.get('period_results'), list):
        periods = []
        seen = set()
        for entry in raw['period_results']:
            try:
                period = entry['period']
                if not isinstance(period, str) or not period or period in seen:
                    raise ValueError('invalid/duplicate period')
                seen.add(period)
                item = {'period': period}
                for key in ('net_profit', 'trades', 'win_rate'):
                    value = entry.get(key)
                    if value is None:
                        item[key] = None
                        continue
                    value = number(value)
                    if key == 'trades' and (value < 0 or not value.is_integer()):
                        raise ValueError('invalid trade count')
                    if key == 'win_rate' and not 0 <= value <= 100:
                        raise ValueError('invalid percentage')
                    item[key] = int(value) if key == 'trades' else value
                periods.append(item)
            except (KeyError, TypeError, ValueError):
                periods = None
                break
        if not periods:
            periods = None
    if periods is None:
        issues.append('period_results: indisponivel; requer historico atribuido por periodo')
    if isinstance(raw, dict) and (raw.get('complete') is False or raw.get('ok') is False):
        issues.append('report: fonte declarou resultado incompleto ou falha')
    result = {'status': 'complete' if not issues else 'inconclusive', 'metrics': metrics,
            'availability': availability,
            'native_mapping': native_mapping, 'derived_metrics':derived_metrics,
            'source_values': {key:[str(value) for value in values] for key,values in found.items()},
            'period_results': periods, 'issues': issues}
    # Preserve the exact legacy serialized analysis when these optional native
    # sections do not exist; historical import hashes/equality checks stay intact.
    if history['status'] != 'unavailable':
        result['history'] = history
    if additional_metrics:
        result['additional_metrics'] = additional_metrics
    return result
