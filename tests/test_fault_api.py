import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from rescue.api.app import app
from rescue.order_service import OrderStore
from rescue.audit import AuditJournal


class FaultAPITests(unittest.TestCase):
    def test_disabled_by_default_and_enabled_scenarios(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'test.db')
            store = OrderStore(path)
            journal = AuditJournal(path)
            with patch('rescue.api.app.get_store', return_value=store), patch('rescue.api.app.get_journal', return_value=journal), TestClient(app) as client:
                payload = {'address': 'Krakow', 'operation_id': 'fault-1', 'scenario': 'silent_noop'}
                with patch.dict(os.environ, {'AGENT_RESCUE_ENABLE_FAULTS': '0'}):
                    self.assertEqual(client.post('/demo/orders/1234/address', json=payload).status_code, 404)
                with patch.dict(os.environ, {'AGENT_RESCUE_ENABLE_FAULTS': '1'}):
                    result = client.post('/demo/orders/1234/address', json=payload)
                    self.assertEqual(result.status_code, 200)
                    self.assertEqual(result.json()['outcome'], 'failed')
                    self.assertEqual(store.read('1234')['version'], 1)
                    self.assertEqual(client.post('/demo/orders/1234/address', json={**payload, 'scenario': 'invalid'}).status_code, 422)


if __name__ == '__main__':
    unittest.main()
