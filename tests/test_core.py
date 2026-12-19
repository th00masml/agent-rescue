import unittest
from rescue import AgentRescue, SimulatedOrders, Status


class RescueTests(unittest.TestCase):
    def setUp(self):
        self.api = SimulatedOrders()
        self.guard = AgentRescue(self.api)

    def test_normal_success(self):
        self.assertEqual(self.guard.change_address('1234', 'Krakow').status, Status.VERIFIED)
        self.assertEqual(self.api.writes, 1)

    def test_silent_success_is_rejected(self):
        self.api.next_fault = 'silent_noop'
        self.assertEqual(self.guard.change_address('1234', 'Krakow').status, Status.FAILED)
        self.assertEqual(self.api.writes, 0)

    def test_timeout_after_commit_is_verified_without_duplicate(self):
        self.api.next_fault = 'timeout_after_write'
        self.assertEqual(self.guard.change_address('1234', 'Krakow').status, Status.VERIFIED)
        self.assertEqual(self.api.writes, 1)

    def test_error_before_write_is_unknown_not_retried(self):
        self.api.next_fault = 'error_before_write'
        self.assertEqual(self.guard.change_address('1234', 'Krakow').status, Status.UNKNOWN)
        self.assertEqual(self.api.writes, 0)

    def test_idempotent_target(self):
        self.assertEqual(self.guard.change_address('1234', 'Warsaw').attempts, 0)

    def test_invalid_input(self):
        self.assertEqual(self.guard.change_address('1234', ' ').status, Status.FAILED)


if __name__ == '__main__':
    unittest.main()
