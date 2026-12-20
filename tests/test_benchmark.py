import unittest
from experiments.benchmark import run_benchmark, run_case


class BenchmarkTests(unittest.TestCase):
    def test_complete_matrix(self):
        rows = run_benchmark()
        self.assertEqual(len(rows), 12)
        self.assertEqual(len({(r.strategy, r.scenario) for r in rows}), 12)

    def test_silent_noop_false_success_in_plain_and_retry(self):
        for strategy in ('plain', 'retry'):
            row = run_case(strategy, 'silent_noop')
            self.assertTrue(row.false_success)
            self.assertFalse(row.actual_success)
        guarded = run_case('verified', 'silent_noop')
        self.assertFalse(guarded.reported_success)
        self.assertFalse(guarded.false_success)

    def test_timeout_after_commit_is_verified(self):
        row = run_case('verified', 'timeout_after')
        self.assertTrue(row.reported_success)
        self.assertTrue(row.actual_success)
        self.assertEqual(row.write_calls, 1)
        self.assertEqual(row.read_calls, 2)

    def test_retry_can_duplicate_committed_writes(self):
        row = run_case('retry', 'timeout_after')
        self.assertEqual(row.duplicate_writes, 1)
        self.assertEqual(row.write_calls, 2)
        self.assertFalse(row.reported_success)

    def test_guard_never_retries(self):
        for scenario in ('normal', 'silent_noop', 'timeout_before', 'timeout_after'):
            self.assertEqual(run_case('verified', scenario).write_calls, 1)


if __name__ == '__main__':
    unittest.main()
