import unittest
from rescue import verified, Status


class VerifiedTests(unittest.TestCase):
    def setUp(self):
        self.value = 0
        self.writes = 0
        self.fail_read = False

    def wrap(self, action):
        def read(args):
            if self.fail_read:
                raise ConnectionError('unavailable')
            return self.value
        return verified(read=read, postcondition=lambda state, args: state == args['target'])(action)

    def test_verified(self):
        def update(target):
            self.writes += 1
            self.value = target
        result = self.wrap(update)(1)
        self.assertEqual(result.status, Status.VERIFIED)
        self.assertTrue(result.executed)
        self.assertEqual(self.writes, 1)

    def test_skip_when_already_satisfied(self):
        self.value = 1
        result = self.wrap(lambda target: self.fail('unexpected write'))(target=1)
        self.assertEqual(result.status, Status.VERIFIED)
        self.assertFalse(result.executed)

    def test_noop_fails(self):
        result = self.wrap(lambda target: None)(1)
        self.assertEqual(result.status, Status.FAILED)

    def test_timeout_after_write_verified(self):
        def update(target):
            self.value = target
            raise TimeoutError('response lost')
        self.assertEqual(self.wrap(update)(1).status, Status.VERIFIED)

    def test_timeout_before_write_unknown_no_retry(self):
        def update(target):
            self.writes += 1
            raise TimeoutError('response lost')
        self.assertEqual(self.wrap(update)(1).status, Status.UNKNOWN)
        self.assertEqual(self.writes, 1)

    def test_pre_read_unavailable_skips_write(self):
        self.fail_read = True
        result = self.wrap(lambda target: self.fail('unexpected write'))(1)
        self.assertEqual(result.status, Status.UNKNOWN)
        self.assertFalse(result.executed)

    def test_post_read_unavailable(self):
        def update(target):
            self.fail_read = True
        result = self.wrap(update)(1)
        self.assertEqual(result.status, Status.UNKNOWN)
        self.assertTrue(result.executed)

    def test_unexpected_exception_propagates(self):
        def update(target):
            raise ValueError('bug')
        with self.assertRaises(ValueError):
            self.wrap(update)(1)

    def test_dynamic_target_and_keyword_arguments(self):
        def update(target=2):
            self.value = target
        result = self.wrap(update)()
        self.assertEqual(result.status, Status.VERIFIED)
        self.assertEqual(self.value, 2)


if __name__ == '__main__':
    unittest.main()
