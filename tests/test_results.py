"""Offline results contracts; original evidence is read-only, all writes temporary."""
from copy import deepcopy
from contextlib import closing
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from strategy_factory import results
from strategy_factory.reports import analyze_report

ROOT = Path(__file__).resolve().parents[1]
RID = 'local_2fbcf19e8dd240fcbb248ac2090258c5'
RUN = ROOT / 'runs' / RID
AUDIT = ROOT / 'artifacts/sf_o08_offline_audit_a9cb3428822246b799398cedf9b91d46'
REPORT = Path('C:/Users/User/AppData/Roaming/MetaQuotes/Terminal/AEF1E6F57078EAB3775179FCBD94D671') / (RID + '.htm')


def fixture():
    return dict(run_id='attempt_a', original_status='inconclusive', original_reason='missing_pair',
        reanalysis_status='offline_evidence_consistent', proposed_classification='APROVADO COM RESSALVAS',
        financial_status='inconclusive', strategy_id='same_strategy', candidate_id=None,
        spec_sha256='a'*64, report={'metrics': {'trades': 0, 'orders': None},
        'availability': {'trades': 'available', 'orders': 'unavailable'}},
        telemetry={'orders': 0}, journal_counts={'rejected': 0},
        artifacts={'native_report': 'b'*64, 'tester.journal.txt': 'c'*64})


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / 'results.sqlite'
        self.record = fixture()

    def test_idempotence_conflict_and_distinct_attempt(self):
        self.assertEqual(results.persist(self.db, self.record)['status'], 'imported')
        self.assertEqual(results.persist(self.db, self.record)['status'], 'already_imported')
        changed = deepcopy(self.record)
        changed['original_reason'] = 'divergent evidence'
        with self.assertRaisesRegex(ValueError, 'conflict'):
            results.persist(self.db, changed)
        changed['run_id'] = 'attempt_b'
        results.persist(self.db, changed)
        with closing(sqlite3.connect(self.db)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM offline_attempts').fetchone()[0], 2)
            self.assertEqual(db.execute('SELECT original_reason FROM offline_attempts WHERE run_id="attempt_a"').fetchone()[0], 'missing_pair')
            self.assertEqual(db.execute('SELECT count(*) FROM offline_metrics').fetchone()[0], 8)

    def test_rollback_after_metric_write_failure(self):
        results.persist(self.db, self.record)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TRIGGER fail_metric BEFORE INSERT ON offline_metrics BEGIN SELECT RAISE(ABORT,'write failure'); END")
        changed = deepcopy(self.record)
        changed['run_id'] = 'attempt_b'
        with self.assertRaises(sqlite3.IntegrityError):
            results.persist(self.db, changed)
        with closing(sqlite3.connect(self.db)) as db, db:
            self.assertEqual(db.execute('SELECT count(*) FROM offline_attempts').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT count(*) FROM offline_metrics').fetchone()[0], 4)

    def test_zero_is_not_missing_and_external_orders_remain_separate(self):
        results.persist(self.db, self.record)
        with closing(sqlite3.connect(self.db)) as db, db:
            self.assertEqual(db.execute("SELECT value,availability FROM offline_metrics WHERE source='report' AND name='trades'").fetchone(), (0, 'available'))
            self.assertEqual(db.execute("SELECT value,availability FROM offline_metrics WHERE source='report' AND name='orders'").fetchone(), (None, 'unavailable'))
        self.assertEqual(analyze_report({'statistics': {'trades': 0}})['metrics']['trades'], 0)
        self.assertIsNone(analyze_report({'statistics': {}})['metrics']['trades'])

    def test_existing_generator_catalog_is_rejected(self):
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute('CREATE TABLE candidates (id TEXT)')
        with self.assertRaisesRegex(ValueError, 'unrelated'):
            results.persist(self.db, self.record)

    def test_cli_failure_does_not_create_catalog(self):
        with self.assertRaises(SystemExit) as exit_info:
            results.main(['--run', str(RUN), '--audit', str(self.db.parent / 'absent'),
                          '--report', str(REPORT), '--database', str(self.db)])
        self.assertEqual(exit_info.exception.code, 2)
        self.assertFalse(self.db.exists())


@unittest.skipUnless(RUN.exists() and AUDIT.exists() and REPORT.exists(), 'private SF-O08 evidence unavailable')
class PreservedIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.run = self.root / 'runs' / RID
        shutil.copytree(RUN, self.run)
        (self.root / 'runs/receipts').mkdir()
        shutil.copy2(ROOT / 'runs/receipts' / (RID+'.json'), self.root / 'runs/receipts')

    def test_preserved_import(self):
        record = results.collect(self.run, AUDIT, REPORT)
        self.assertEqual(record['original_status'], 'inconclusive')
        self.assertEqual(record['original_issues'], ['balance_drawdown_relative_report_unavailable'])
        self.assertEqual(record['reanalysis_status'], 'offline_evidence_consistent')
        self.assertEqual(record['financial_status'], 'inconclusive')
        self.assertIsNone(record['candidate_id'])
        self.assertEqual(record['journal_counts']['buys'], 8)
        self.assertEqual(record['journal_counts']['sells'], 7)
        self.assertEqual(record['journal_counts']['rejected'], 0)
        for name in ('orders', 'positions', 'expected_payoff', 'final_balance'):
            self.assertIsNone(record['report']['metrics'][name])
        self.assertIsNone(record['report']['period_results'])
        dbpath = self.root / 'catalog.sqlite'
        results.persist(dbpath, record)
        with closing(sqlite3.connect(dbpath)) as db, db:
            self.assertEqual(dict(db.execute("SELECT name,value FROM offline_metrics WHERE source='report' AND name IN ('trades','deals','net_profit')")), {'trades':15, 'deals':30, 'net_profit':-2.82})

    def test_required_evidence_absent(self):
        (self.run / 'tester.journal.txt').unlink()
        with self.assertRaises(FileNotFoundError):
            results.collect(self.run, AUDIT, REPORT)

    def test_hash_mismatch(self):
        (self.run / 'tester.journal.txt').write_text('changed', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'integrity_mismatch'):
            results.collect(self.run, AUDIT, REPORT)

    def test_missing_published_link(self):
        real = results.read_artifact
        def read(path):
            value = real(path)
            if Path(path).name == 'reanalysis.json':
                del value['original_file_sha256']['runs\\'+RID+'\\request.json']
            return value
        with patch.object(results, 'read_artifact', side_effect=read):
            with self.assertRaises(KeyError):
                results.collect(self.run, AUDIT, REPORT)
