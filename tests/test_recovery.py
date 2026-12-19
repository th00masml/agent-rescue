import os
import tempfile
import unittest
from rescue.audit import AuditJournal
from rescue.order_service import OrderStore
from rescue.recovery import RecoveryEngine, RecoveryState
from rescue.contracts import Outcome, RecoveryAction


class UnavailableStore:
    def __init__(self):
        self.calls = 0
    def read(self, order_id):
        self.calls += 1
        raise TimeoutError('offline')


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        path = os.path.join(self.tmp.name, 'test.db')
        self.store = OrderStore(path)
        self.audit = AuditJournal(path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_committed_write_reconciles(self):
        self.store.update('1234', 'Krakow', 1, 'op-1')
        report = RecoveryEngine(self.store, self.audit).reconcile_address('1234', 'Krakow', 'op-1', expected_version=1)
        self.assertEqual(report.state, RecoveryState.RESOLVED)
        self.assertEqual(report.outcome, Outcome.VERIFIED)
        self.assertEqual(self.store.read('1234')['version'], 2)
        self.assertEqual(self.audit.list_events('op-1')[-1]['event_type'], 'recovery_finished')

    def test_uncommitted_write_is_not_replayed(self):
        report = RecoveryEngine(self.store, self.audit).reconcile_address('1234', 'Krakow', 'op-2', expected_version=1)
        self.assertEqual(report.state, RecoveryState.ESCALATED)
        self.assertEqual(report.next_action, RecoveryAction.ESCALATE)
        self.assertEqual(self.store.read('1234')['version'], 1)

    def test_conflicting_version_escalates(self):
        self.store.update('1234', 'Gdansk', 1, 'another')
        report = RecoveryEngine(self.store, self.audit).reconcile_address('1234', 'Krakow', 'op-3', expected_version=1)
        self.assertEqual(report.outcome, Outcome.UNKNOWN)
        self.assertEqual(report.state, RecoveryState.ESCALATED)

    def test_read_failure_is_bounded(self):
        unavailable = UnavailableStore()
        report = RecoveryEngine(unavailable, self.audit, max_reads=2).reconcile_address('1234', 'Krakow', 'op-4')
        self.assertEqual(unavailable.calls, 2)
        self.assertEqual(report.state, RecoveryState.UNRESOLVED)
        self.assertEqual(report.next_action, RecoveryAction.ESCALATE)

    def test_invalid_limit_rejected(self):
        with self.assertRaises(ValueError):
            RecoveryEngine(self.store, self.audit, max_reads=0)


if __name__ == '__main__':
    unittest.main()
