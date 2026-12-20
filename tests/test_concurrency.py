"""Concurrency contract tests: expose limitations, not exactly-once promises."""
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor

from rescue import Status, verified


class ConcurrencyTests(unittest.TestCase):
    def test_two_callers_can_both_write_after_same_unsatisfied_read(self):
        # Force both precondition reads to finish before either write starts.
        barrier = threading.Barrier(2, timeout=5)
        lock = threading.Lock()
        state = {'value': 0, 'writes': 0, 'reads': 0}

        def read(args):
            with lock:
                state['reads'] += 1
                is_initial = state['reads'] <= 2
                observed = state['value']
            if is_initial:
                barrier.wait()
            return observed

        @verified(read=read, postcondition=lambda observed, args: observed == args['target'])
        def write(target):
            with lock:
                state['writes'] += 1
                state['value'] = target

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(write, 1) for _ in range(2)]
            results = [f.result(timeout=10) for f in futures]

        self.assertEqual([r.status for r in results], [Status.VERIFIED] * 2)
        self.assertEqual(state['writes'], 2)
        self.assertTrue(all(r.executed for r in results))
        # Both verified final state, but decorator alone did not deduplicate writes.

    def test_sequential_repeat_skips_second_write(self):
        state = {'value': 0, 'writes': 0}

        @verified(read=lambda args: state['value'],
                  postcondition=lambda observed, args: observed == args['target'])
        def write(target):
            state['writes'] += 1
            state['value'] = target

        first = write(1)
        second = write(1)
        self.assertTrue(first.executed)
        self.assertFalse(second.executed)
        self.assertEqual(state['writes'], 1)


if __name__ == '__main__':
    unittest.main()
