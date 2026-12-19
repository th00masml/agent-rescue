import os
import tempfile
import unittest
from rescue.audit import AuditJournal
from rescue.execution import ExecutionEngine
from rescue.contracts import Outcome, RecoveryAction
from rescue.order_service import OrderStore


class FaultyStore:
    def __init__(self, underlying, fault):
        self.store, self.fault = underlying, fault

    def read(self, order_id):
        return self.store.read(order_id)

    def update(self, order_id, address, version, key):
        if self.fault == 'silent_noop':
            return {'status': 'updated'}
        if self.fault == 'timeout_after_write':
            self.store.update(order_id, address, version, key)
            raise TimeoutError('response lost')
        if self.fault == 'timeout_before_write':
            raise TimeoutError('unavailable')
        return self.store.update(order_id, address, version, key)


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        path = os.path.join(self.tmp.name, 'test.db')
        self.store = OrderStore(path)
        self.journal = AuditJournal(path)

    def tearDown(self):
        self.tmp.cleanup()

    def run_case(self, fault, key):
        return ExecutionEngine(FaultyStore(self.store, fault), self.journal).change_address('1234', 'Krakow', key)

    def test_success(self):
        result = self.run_case(None, 'op-success')
        self.assertEqual(result.outcome, Outcome.VERIFIED)
        self.assertEqual(result.recovery, RecoveryAction.NONE)
        self.assertEqual(self.journal.list_events('op-success')[-1]['event_type'], 'finished')

    def test_silent_noop_is_not_success(self):
        result = self.run_case('silent_noop', 'op-noop')
        self.assertEqual(result.outcome, Outcome.FAILED)
        self.assertEqual(self.store.read('1234')['version'], 1)

    def test_timeout_after_write_reconciles_to_verified(self):
        result = self.run_case('timeout_after_write', 'op-timeout')
        self.assertEqual(result.outcome, Outcome.VERIFIED)
        self.assertEqual(self.store.read('1234')['version'], 2)

    def test_timeout_before_write_remains_unknown(self):
        result = self.run_case('timeout_before_write', 'op-unknown')
        self.assertEqual(result.outcome, Outcome.UNKNOWN)
        self.assertEqual(result.recovery, RecoveryAction.RECONCILE)
        self.assertEqual(self.store.read('1234')['version'], 1)


if __name__ == '__main__':
    unittest.main()
