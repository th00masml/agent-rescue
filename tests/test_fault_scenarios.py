import os
import tempfile
import unittest
from rescue.audit import AuditJournal
from rescue.execution import ExecutionEngine
from rescue.api.faults import FaultScenario, FaultInjectedStore
from rescue.order_service import OrderStore


class FaultScenarioTests(unittest.TestCase):
    def test_all_scenarios_with_real_sqlite(self):
        expectations = [
            (FaultScenario.NORMAL, 'verified', 2),
            (FaultScenario.SILENT_NOOP, 'failed', 1),
            (FaultScenario.TIMEOUT_BEFORE_WRITE, 'unknown', 1),
            (FaultScenario.TIMEOUT_AFTER_WRITE, 'verified', 2),
        ]
        for scenario, expected_outcome, expected_version in expectations:
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, 'orders.db')
                store = OrderStore(path)
                engine = ExecutionEngine(FaultInjectedStore(store, scenario), AuditJournal(path))
                result = engine.change_address('1234', 'Krakow', 'op-' + scenario.value)
                self.assertEqual(result.outcome.value, expected_outcome)
                self.assertEqual(store.read('1234')['version'], expected_version)


if __name__ == '__main__':
    unittest.main()
