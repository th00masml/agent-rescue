import unittest

from rescue.postcondition import Verdict, verify_postcondition


class PostconditionTests(unittest.TestCase):
    def setUp(self):
        self.state = {'value': 0, 'writes': 0, 'read_error': False}

    def wrap(self, action):
        def read(target):
            if self.state['read_error']:
                raise ConnectionError('read unavailable')
            return self.state['value']
        return verify_postcondition(read, lambda observed: observed == 1)(action)

    def test_success(self):
        def write(target):
            self.state['writes'] += 1
            self.state['value'] = target
        result = self.wrap(write)(1)
        self.assertEqual(result.verdict, Verdict.VERIFIED)
        self.assertTrue(result.executed)
        self.assertEqual(self.state['writes'], 1)

    def test_already_satisfied_skips_write(self):
        self.state['value'] = 1
        result = self.wrap(lambda target: self.fail('should not write'))(1)
        self.assertEqual(result.verdict, Verdict.VERIFIED)
        self.assertFalse(result.executed)

    def test_silent_noop_is_failed(self):
        result = self.wrap(lambda target: None)(1)
        self.assertEqual(result.verdict, Verdict.FAILED)

    def test_timeout_after_commit_is_verified(self):
        def write(target):
            self.state['writes'] += 1
            self.state['value'] = target
            raise TimeoutError('lost response')
        result = self.wrap(write)(1)
        self.assertEqual(result.verdict, Verdict.VERIFIED)
        self.assertEqual(self.state['writes'], 1)

    def test_timeout_before_commit_is_unknown_without_retry(self):
        def write(target):
            self.state['writes'] += 1
            raise TimeoutError('lost response')
        result = self.wrap(write)(1)
        self.assertEqual(result.verdict, Verdict.UNKNOWN)
        self.assertEqual(self.state['writes'], 1)

    def test_unavailable_precondition_prevents_write(self):
        self.state['read_error'] = True
        result = self.wrap(lambda target: self.fail('should not write'))(1)
        self.assertEqual(result.verdict, Verdict.UNKNOWN)
        self.assertFalse(result.executed)

    def test_unavailable_postcondition_is_unknown(self):
        def write(target):
            self.state['read_error'] = True
        result = self.wrap(write)(1)
        self.assertEqual(result.verdict, Verdict.UNKNOWN)
        self.assertTrue(result.executed)

    def test_unexpected_exception_propagates(self):
        def write(target):
            raise ValueError('programming bug')
        with self.assertRaises(ValueError):
            self.wrap(write)(1)


if __name__ == '__main__':
    unittest.main()
