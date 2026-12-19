import os
import tempfile
import unittest
from fastapi.testclient import TestClient
from rescue.api.app import app, get_store
from rescue.order_service import OrderStore


class APITests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = OrderStore(os.path.join(self.tmp.name, 'test.db'))
        app.dependency_overrides.clear()
        # The current API uses a cached store factory rather than Depends.
        import rescue.api.app as module
        self.module = module
        self.original = module.get_store
        module.get_store = lambda: self.store
        self.client = TestClient(app)

    def tearDown(self):
        self.module.get_store = self.original
        self.tmp.cleanup()

    def test_read_and_write(self):
        self.assertEqual(self.client.get('/orders/1234').json()['version'], 1)
        payload = {'address': 'Krakow', 'expected_version': 1, 'operation_id': 'op-1'}
        self.assertEqual(self.client.post('/orders/1234/address', json=payload).status_code, 200)
        self.assertEqual(self.client.post('/orders/1234/address', json=payload).status_code, 200)
        self.assertEqual(self.client.get('/orders/1234').json()['version'], 2)

    def test_conflict(self):
        payload = {'address': 'Krakow', 'expected_version': 9, 'operation_id': 'op-2'}
        self.assertEqual(self.client.post('/orders/1234/address', json=payload).status_code, 409)


if __name__ == '__main__':
    unittest.main()
