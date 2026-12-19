"""In-process HTTP end-to-end tests against real temporary SQLite storage."""
import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from rescue.api.app import app
from rescue.audit import AuditJournal
from rescue.order_service import OrderStore


class FaultStore:
    def __init__(self, store, fault):
        self.store, self.fault = store, fault
    def read(self, order_id):
        return self.store.read(order_id)
    def update(self, order_id, address, version, key):
        if self.fault == 'silent_noop':
            return {'status': 'updated'}
        if self.fault == 'timeout_after_write':
            self.store.update(order_id, address, version, key)
            raise TimeoutError('response lost')
        if self.fault == 'timeout_before_write':
            raise TimeoutError('upstream unavailable')
        return self.store.update(order_id, address, version, key)


class E2ETests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        path = os.path.join(self.tmp.name, 'e2e.db')
        self.store = OrderStore(path)
        self.audit = AuditJournal(path)
        self.patches = [
            patch('rescue.api.app.get_store', return_value=self.store),
            patch('rescue.api.app.get_journal', return_value=self.audit),
        ]
        for item in self.patches:
            item.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        for item in reversed(self.patches):
            item.stop()
        self.tmp.cleanup()

    def guarded(self, key, address='Krakow'):
        return self.client.post('/guarded/orders/1234/address', json={'operation_id': key, 'address': address})

    def test_guarded_http_write_audit_and_recovery(self):
        result = self.guarded('e2e-1')
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()['outcome'], 'verified')
        self.assertEqual(self.client.get('/orders/1234').json()['version'], 2)
        events = self.client.get('/operations/e2e-1/events').json()['events']
        self.assertEqual(events[0]['event_type'], 'started')
        self.assertEqual(events[-1]['event_type'], 'finished')
        reconciliation = self.client.post('/recovery/orders/1234/address', json={'operation_id': 'e2e-1', 'address': 'Krakow', 'expected_version': 1})
        self.assertEqual(reconciliation.json()['state'], 'resolved')
        self.assertEqual(self.client.get('/orders/1234').json()['version'], 2)

    def test_http_idempotency_and_stale_version(self):
        payload = {'operation_id': 'e2e-2', 'address': 'Krakow', 'expected_version': 1}
        self.assertEqual(self.client.post('/orders/1234/address', json=payload).status_code, 200)
        self.assertEqual(self.client.post('/orders/1234/address', json=payload).status_code, 200)
        self.assertEqual(self.client.get('/orders/1234').json()['version'], 2)
        stale = {'operation_id': 'e2e-3', 'address': 'Gdansk', 'expected_version': 1}
        self.assertEqual(self.client.post('/orders/1234/address', json=stale).status_code, 409)

    def test_silent_noop_is_failed_and_logged(self):
        with patch('rescue.api.app.get_store', return_value=FaultStore(self.store, 'silent_noop')):
            result = self.guarded('e2e-4')
        self.assertEqual(result.json()['outcome'], 'failed')
        self.assertEqual(self.store.read('1234')['version'], 1)
        self.assertEqual(self.client.get('/operations/e2e-4/events').json()['events'][-1]['event_type'], 'finished')

    def test_lost_response_after_commit_does_not_duplicate(self):
        with patch('rescue.api.app.get_store', return_value=FaultStore(self.store, 'timeout_after_write')):
            result = self.guarded('e2e-5')
        self.assertEqual(result.json()['outcome'], 'verified')
        self.assertEqual(self.store.read('1234')['version'], 2)

    def test_timeout_before_write_escalates_after_reconciliation(self):
        with patch('rescue.api.app.get_store', return_value=FaultStore(self.store, 'timeout_before_write')):
            result = self.guarded('e2e-6')
        self.assertEqual(result.json()['outcome'], 'unknown')
        recovery = self.client.post('/recovery/orders/1234/address', json={'operation_id': 'e2e-6', 'address': 'Krakow', 'expected_version': 1})
        self.assertEqual(recovery.json()['state'], 'escalated')
        self.assertEqual(recovery.json()['next_action'], 'escalate')
        self.assertEqual(self.store.read('1234')['version'], 1)


if __name__ == '__main__':
    unittest.main()
