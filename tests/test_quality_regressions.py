"""Synthetic quality-first tests: independent of a model's written answer."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from quality_regressions import approved_at_cutoff, duplicate_business_keys, pc_variance


class QualityRegressions(unittest.TestCase):
    def setUp(self):
        self.records = [
            {'period': '2026-09', 'entity': 'Plant A', 'status': 'approved',
             'available_at': '2026-09-25', 'revision': 'a', 'PC': '100'},
            {'period': '2026-09', 'entity': 'Plant A', 'status': 'draft',
             'available_at': '2026-10-03', 'revision': 'b', 'PC': '107'},
            {'period': '2026-09', 'entity': 'Plant A', 'status': 'approved',
             'available_at': '2026-10-20', 'revision': 'c', 'PC': '106'},
            {'period': '2026-09', 'entity': 'Plant B', 'status': 'approved',
             'available_at': '2026-09-26', 'revision': 'a', 'PC': '110'},
        ]

    def test_approved_source_period_scope_and_vintage(self):
        result = approved_at_cutoff(self.records, period='2026-09',
                                    entity='Plant A', cutoff='2026-09-30')
        self.assertEqual('100', result['PC'])
        self.assertEqual('a', result['revision'])
        self.assertEqual('2.5', str(pc_variance('102.5', result['PC'])))

    def test_no_approved_source_does_not_fallback_to_draft(self):
        with self.assertRaisesRegex(ValueError, 'No approved'):
            approved_at_cutoff(self.records, period='2026-10',
                               entity='Plant A', cutoff='2026-10-31')

    def test_later_revisions_do_not_leak_into_earlier_cutoff(self):
        result = approved_at_cutoff(self.records, period='2026-09',
                                    entity='Plant A', cutoff='2026-10-01')
        self.assertEqual('100', result['PC'])

    def test_duplicate_detail_still_detected_when_amounts_cancel(self):
        rows = [{'employee_id': '0017', 'period': '2026-09', 'amount': 10},
                {'employee_id': '0017', 'period': '2026-09', 'amount': -10},
                {'employee_id': '0024', 'period': '2026-09', 'amount': 4}]
        self.assertEqual(4, sum(row['amount'] for row in rows))
        self.assertEqual({('0017', '2026-09'): 2},
                         duplicate_business_keys(rows, ('employee_id', 'period')))

    def test_missing_pc_is_not_zero(self):
        for value in (None, ''):
            with self.subTest(value=value), self.assertRaises(ValueError):
                pc_variance(value, 100)

    def test_non_finite_pc_is_rejected(self):
        with self.assertRaises(ValueError):
            pc_variance('NaN', 100)

    def test_ambiguous_same_version_is_rejected(self):
        duplicates = [self.records[0], dict(self.records[0])]
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            approved_at_cutoff(duplicates, period='2026-09',
                               entity='Plant A', cutoff='2026-09-30')


if __name__ == '__main__':
    unittest.main()
