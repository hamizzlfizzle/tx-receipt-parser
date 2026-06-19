import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from receipt_parser.cli import format_json, format_table, main
from receipt_parser.core import parse_receipts, summarize_receipt


class SummarizeReceiptTest(unittest.TestCase):
    def test_hex_gas_and_failed_status(self):
        item = summarize_receipt(
            {
                'transactionHash': '0xabc',
                'status': '0x0',
                'gasUsed': '0x5208',
                'logs': [{}, {}],
            }
        )
        self.assertFalse(item.status)
        self.assertTrue(item.failed)
        self.assertEqual(item.gas_used, 21000)
        self.assertEqual(item.log_count, 2)

    def test_defaults_for_missing_status_and_gas(self):
        item = summarize_receipt({'hash': '0xdef', 'logs': []})
        self.assertTrue(item.status)
        self.assertEqual(item.gas_used, 0)

    def test_rejects_non_array_logs(self):
        with self.assertRaises(ValueError):
            summarize_receipt({'transactionHash': '0x1', 'logs': {}})


class ParseReceiptsTest(unittest.TestCase):
    def test_reads_wrapped_payload_and_filters(self):
        payload = {
            'receipts': [
                {'transactionHash': '0x1', 'status': 1, 'gasUsed': 5, 'logs': []},
                {'transactionHash': '0x2', 'status': 0, 'gasUsed': 7, 'logs': [{}]},
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps(payload), encoding='utf-8')
            all_rows = parse_receipts(path)
            failed_rows = parse_receipts(path, failed_only=True)
        self.assertEqual(len(all_rows), 2)
        self.assertEqual([row.transaction_hash for row in failed_rows], ['0x2'])
        self.assertEqual(failed_rows[0].gas_used, 7)


class CliTest(unittest.TestCase):
    def test_table_includes_total(self):
        row = summarize_receipt(
            {'transactionHash': '0x1', 'status': 1, 'gasUsed': 5, 'logs': []}
        )
        text = format_table([row])
        self.assertIn('1 receipt(s), 5 gas used', text)
        self.assertIn('ok', text)

    def test_json_contains_failed_flag(self):
        row = summarize_receipt(
            {'transactionHash': '0x2', 'status': 0, 'gasUsed': '0x7', 'logs': []}
        )
        text = format_json([row])
        self.assertIn('failed', text)
        self.assertIn('true', text)
        self.assertIn('gas_used', text)
        self.assertIn('7', text)

    def test_main_reports_bad_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.json'
            path.write_text('{', encoding='utf-8')
            code = main([str(path)])
        self.assertEqual(code, 2)


if __name__ == '__main__':
    unittest.main()
