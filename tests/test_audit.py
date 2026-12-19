import os
import tempfile
import unittest
from rescue.audit import AuditJournal


class AuditTests(unittest.TestCase):
    def test_persistent_ordered_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'audit.db')
            journal = AuditJournal(path)
            journal.append('op-1', 'started', {'order_id': '1234'})
            journal.append('op-1', 'completed', {'status': 'verified'})
            events = AuditJournal(path).list_events('op-1')
            self.assertEqual([event['event_type'] for event in events], ['started', 'completed'])
            self.assertEqual(events[1]['details']['status'], 'verified')
            self.assertEqual(AuditJournal(path).list_events('other'), [])


if __name__ == '__main__':
    unittest.main()
