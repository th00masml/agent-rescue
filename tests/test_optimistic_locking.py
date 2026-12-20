import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from rescue import Status, VersionConflict, verified


class OptimisticLockingTests(unittest.TestCase):
    def test_version_passed_to_atomic_backend(self):
        state = {'value': 0, 'version': 3}
        seen = []

        @verified(read=lambda args: dict(state),
                  postcondition=lambda s, a: s['value'] == a['target'],
                  version=lambda s: s['version'])
        def write(target, *, expected_version=None):
            seen.append(expected_version)
            if state['version'] != expected_version:
                raise VersionConflict()
            state['value'] = target
            state['version'] += 1

        result = write(7)
        self.assertEqual(result.status, Status.VERIFIED)
        self.assertEqual(seen, [3])
        self.assertEqual(state['version'], 4)
        self.assertFalse(write(7).executed)

    def test_stale_version_is_unknown_and_not_retried(self):
        state = {'value': 0, 'version': 1}
        calls = []

        @verified(read=lambda args: dict(state),
                  postcondition=lambda s, a: s['value'] == a['target'],
                  version=lambda s: s['version'])
        def write(target, *, expected_version=None):
            calls.append(expected_version)
            state['version'] += 1  # simulate concurrent modification
            raise VersionConflict()

        result = write(5)
        self.assertEqual(result.status, Status.UNKNOWN)
        self.assertEqual(calls, [1])

    def test_two_concurrent_cas_attempts_only_one_commits(self):
        barrier = threading.Barrier(2, timeout=5)
        lock = threading.Lock()
        state = {'value': 0, 'version': 0, 'commits': 0, 'reads': 0}

        def read(args):
            with lock:
                state['reads'] += 1
                initial = state['reads'] <= 2
                snapshot = dict(state)
            if initial:
                barrier.wait()
            return snapshot

        @verified(read=read, postcondition=lambda s, a: s['value'] == a['target'],
                  version=lambda s: s['version'])
        def write(target, *, expected_version=None):
            with lock:
                if state['version'] != expected_version:
                    raise VersionConflict()
                state['value'] = target
                state['version'] += 1
                state['commits'] += 1

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(write, 1) for _ in range(2)]
            results = [f.result(timeout=10) for f in futures]

        self.assertEqual(state['commits'], 1)
        self.assertEqual(sorted(r.status.value for r in results), ['unknown', 'verified'])

    def test_version_requires_expected_version_parameter(self):
        with self.assertRaises(TypeError):
            @verified(read=lambda a: {}, postcondition=lambda s, a: False,
                      version=lambda s: 1)
            def write(target):
                pass


if __name__ == '__main__':
    unittest.main()
