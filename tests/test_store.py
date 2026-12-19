import os
import tempfile
import unittest
from rescue.order_service import OrderStore, IdempotencyConflict


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = OrderStore(os.path.join(self.tmp.name, 'orders.db'))

    def tearDown(self):
        self.tmp.cleanup()

    def test_write_and_replay_are_idempotent(self):
        first = self.store.update('1234', 'Krakow', 1, 'op-1')
        replay = self.store.update('1234', 'Krakow', 1, 'op-1')
        self.assertEqual(first, replay)
        self.assertEqual(self.store.read('1234')['version'], 2)

    def test_stale_version_conflicts(self):
        self.store.update('1234', 'Krakow', 1, 'op-1')
        self.assertEqual(self.store.update('1234', 'Gdansk', 1, 'op-2')['status'], 'conflict')
        self.assertEqual(self.store.read('1234')['address'], 'Krakow')

    def test_key_reuse_different_payload_rejected(self):
        self.store.update('1234', 'Krakow', 1, 'op-1')
        with self.assertRaises(IdempotencyConflict):
            self.store.update('1234', 'Gdansk', 1, 'op-1')

    def test_unknown_order(self):
        self.assertIsNone(self.store.read('missing'))
        self.assertEqual(self.store.update('missing', 'Krakow', 1, 'op-1')['status'], 'not_found')


if __name__ == '__main__':
    unittest.main()
