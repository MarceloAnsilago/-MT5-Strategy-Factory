"""Synthetic native-layout regressions. No terminal, account, network or real run data."""
import unittest

from strategy_factory.financial import journal_statistics, validate_financial
from strategy_factory.reports import analyze_report

RID = 'local_'+'a'*32


def table(rows):
    return '<table>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</table>'


def history():
    orders = [['Ordens'], ['Horário da Abertura','Ordem','Ativo','Tipo','Volume','Preço','S / L','T / P','Horário','Estado','Comentário']]
    deals = [['Transações'], ['Horário','Oferta','Ativo','Tipo','Direção','Volume','Preço','Ordem','Comissão','Swap','Lucro','Saldo','Comentário'],
             ['2023.11.01 00:00:00','1','','balance','','','','','0.00','0.00','10000.00','10000.00','']]
    for i,(direction,profit,balance) in enumerate([('in','0','10000'),('out','3','10003'),('in','0','10003'),('out','-1','10002')],2):
        time=f'2023.11.01 00:0{i}:00'
        orders.append([time,str(i),'EURUSD','buy','0.01 / 0.01','0','','',time,'filled',''])
        deals.append([time,str(i),'EURUSD','buy',direction,'0.01','1.05',str(i),'0','0',profit,balance,''])
    return orders+[['']]+deals+[['','0','0','2','10002',''],['']]


def report(rows=None):
    stats=table([['Initial Deposit:','10000','Total Net Profit:','2','Total Trades:','2'],
                 ['Total Deals:','4','Gross Profit:','3','Gross Loss:','-1'],
                 ['Retorno Esperado (Payoff):','1','Profit Factor:','3'],
                 ['Balance Drawdown Absolute:','0','Balance Drawdown Relative:','0.01% (1)'],
                 ['Balance Drawdown Maximal:','1 (0.01%)','Equity Drawdown Maximal:','1.5 (0.02%)'],
                 ['Nível de Margem:','945.38%']])
    return stats+table(history() if rows is None else rows)


class NativeHistoryTests(unittest.TestCase):
    def test_explicit_tables_keep_orders_deals_and_trades_distinct(self):
        result=analyze_report(report())
        self.assertEqual([result['metrics'][k] for k in ('trades','orders','deals')],[2,4,4])
        self.assertIsNone(result['metrics']['positions'])
        self.assertEqual(result['metrics']['final_balance'],10002)
        self.assertEqual(result['metrics']['expected_payoff'],1)
        self.assertEqual(result['history']['funding_records'],1)
        self.assertEqual(result['history']['all_record_costs'],{'commission':0,'swap':0})
        self.assertIsNone(result['history']['other_costs'])
        self.assertIn('complete order rows',result['native_mapping']['orders']['operation'])

    def test_maximum_absolute_drawdown_and_margin_do_not_alias(self):
        result=analyze_report(report())
        self.assertEqual(result['metrics']['balance_drawdown_absolute'],0)
        self.assertEqual(result['additional_metrics']['balance_drawdown_maximal']['value'],1)
        self.assertEqual(result['additional_metrics']['equity_drawdown_maximal']['percent'],0.02)
        self.assertEqual(result['additional_metrics']['margin_level']['value'],945.38)
        self.assertNotIn('margin_required',result['additional_metrics'])

    def test_missing_or_duplicate_native_rows_never_promote_counts(self):
        rows=history()
        deal_header=next(i for i,r in enumerate(rows) if len(r)==13)
        variants=[rows[:deal_header+3], rows+rows,
                  rows[:deal_header+3]+[rows[deal_header+2]]+rows[deal_header+3:]]
        variants.append(rows[:3]+[rows[2]]+rows[3:])
        bad=[list(r) for r in rows];bad[deal_header+2]=bad[deal_header+2][:-1];variants.append(bad)
        for variant in variants:
            with self.subTest(rows=len(variant)):
                result=analyze_report(report(variant))
                self.assertEqual(result['history']['status'],'inconclusive')
                self.assertIsNone(result['metrics']['orders'])
                self.assertIsNone(result['metrics']['final_balance'])

    def test_missing_ledger_row_or_conflicting_final_balance_is_divergent(self):
        rows=history();header=next(i for i,r in enumerate(rows) if len(r)==13)
        missing=rows[:header+2]+rows[header+3:]
        changed=[list(r) for r in rows];changed[-2][4]='10009'
        for variant in (missing,changed):
            result=validate_financial(report(variant))
            self.assertEqual(result['status'],'divergent')

    def test_commission_swap_and_balance_flow_are_read_not_assumed_zero(self):
        rows=history();header=next(i for i,r in enumerate(rows) if len(r)==13)
        for row in rows[header+2:header+6]:
            row[8]='-0.10'
        rows[header+3][9]='-0.20'
        for row,balance in zip(rows[header+2:header+6],['9999.90','10002.60','10002.50','10001.40']):row[11]=balance
        rows[-2]=['','-0.40','-0.20','2','10001.40','']
        parsed=analyze_report(report(rows))
        self.assertEqual(parsed['history']['all_record_costs'],{'commission':-0.4,'swap':-0.2})
        self.assertEqual(parsed['history']['maximum_balance_flow_residual'],0)
        result=validate_financial(report(rows)) # reported net 2 ignores the explicit costs
        self.assertTrue(any(c['metric']=='net_profit' and c['status']=='divergent' for c in result['checks']))

    def test_explicit_summary_does_not_silently_override_conflicting_table(self):
        result=validate_financial(table([['Final Balance:','9000','Total Orders:','99']])+report())
        self.assertEqual(result['report']['metrics']['final_balance'],9000)
        self.assertEqual(result['report']['metrics']['orders'],99)
        self.assertEqual(result['status'],'divergent')

    def test_english_native_headers_use_the_same_count_semantics(self):
        rows=history()
        rows[0]=['Orders']
        rows[1]=['Open Time','Order','Symbol','Type','Volume','Price','S / L','T / P','Time','State','Comment']
        i=next(i for i,r in enumerate(rows) if len(r)==13)
        rows[i-1]=['Deals']
        rows[i]=['Time','Deal','Symbol','Type','Direction','Volume','Price','Order','Commission','Swap','Profit','Balance','Comment']
        result=analyze_report(report(rows))
        self.assertEqual(result['history']['status'],'complete')
        self.assertEqual(result['metrics']['orders'],4)
        self.assertEqual(result['history']['market_deals'],4)

    def test_unsupported_cost_record_does_not_become_zero_cost(self):
        rows=history();i=next(i for i,r in enumerate(rows) if len(r)==13)
        rows[i+1][3]='charge'
        result=analyze_report(report(rows))
        self.assertEqual(result['history']['status'],'inconclusive')
        self.assertNotIn('all_record_costs',result['history'])

    def test_native_prefixed_journal_and_run_bound_sfo09_markers(self):
        msg=f'SFO09 STAT candidate=g1_abc run={RID} spec={"b"*64} name=net_profit value=2'
        journal='AB\t0\t16:00:00.000\tCore 01\t2023.11.01 23:59:59   '+msg
        journal+='\nAB\t0\t16:00:00.001\tCore 01\tfinal balance 10002.00 USD'
        journal+='\nAB\t0\t16:00:00.000\tCore 01\tinitial deposit 10000.00 USD, leverage 1:1'
        parsed,issues=journal_statistics(journal,run_id=RID)
        self.assertFalse(issues)
        self.assertEqual(parsed['metrics']['net_profit'],2)
        self.assertEqual(parsed['metrics']['final_balance'],10002)
        self.assertEqual(parsed['metrics']['initial_balance'],10000)
        self.assertIsNone(journal_statistics(journal)[0]['metrics']['net_profit'])
        result=validate_financial(report(),journal=journal,run_id='local_'+'c'*32,journal_run_id='local_'+'c'*32)
        self.assertEqual(result['status'],'divergent')

    def test_payoff_rounding_is_allowed_but_material_difference_is_not(self):
        for value,expected in [('0.14','match'),('0.20','divergent')]:
            parsed=validate_financial(table([['Retorno Esperado (Payoff):',value],['Total Trades:','11','Total Net Profit:','1.50']]))
            check=next(c for c in parsed['checks'] if c['metric']=='expected_payoff')
            self.assertEqual(check['status'],expected)

    def test_optional_history_does_not_change_complete_normalized_legacy_contract(self):
        from pathlib import Path
        import json
        legacy=json.loads((Path(__file__).parent/'fixtures/financial_synthetic.json').read_text())
        self.assertEqual(analyze_report(legacy)['status'],'complete')
        self.assertNotIn('history',analyze_report(legacy))
        self.assertNotIn('additional_metrics',analyze_report(legacy))

    def test_sealed_legacy_policy_preserves_missing_fields_without_disabling_current_mapping(self):
        current=analyze_report(report())
        previous=analyze_report(report(),legacy=True)
        for key in ('orders','final_balance','expected_payoff'):
            self.assertIsNotNone(current['metrics'][key])
            self.assertIsNone(previous['metrics'][key])
        self.assertNotIn('history',previous)
        self.assertNotIn('additional_metrics',previous)


if __name__=='__main__':
    unittest.main()
