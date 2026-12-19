import unittest
from dashboard.metrics import summarize


class DashboardMetricsTests(unittest.TestCase):
    def test_empty_has_no_fabricated_data(self):
        self.assertEqual(summarize([]), [])

    def test_counts_only_observed_results(self):
        rows = summarize([
            {'scenario': 'normal', 'outcome': 'verified'},
            {'scenario': 'normal', 'outcome': 'verified'},
            {'scenario': 'silent_noop', 'outcome': 'failed'},
            {'scenario': 'normal', 'outcome': 'not-a-result'},
        ])
        self.assertEqual(rows, [
            {'scenario': 'normal', 'verified': 2, 'failed': 0, 'unknown': 0},
            {'scenario': 'silent_noop', 'verified': 0, 'failed': 1, 'unknown': 0},
        ])


if __name__ == '__main__':
    unittest.main()
