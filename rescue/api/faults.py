"""One-shot deterministic faults for local demos only. Never use in production."""
from enum import Enum


class FaultScenario(str, Enum):
    NORMAL = 'normal'
    SILENT_NOOP = 'silent_noop'
    TIMEOUT_BEFORE_WRITE = 'timeout_before_write'
    TIMEOUT_AFTER_WRITE = 'timeout_after_write'


class FaultInjectedStore:
    def __init__(self, store, scenario: FaultScenario):
        self.store = store
        self.scenario = scenario

    def read(self, order_id):
        return self.store.read(order_id)

    def update(self, order_id, address, version, operation_id):
        if self.scenario is FaultScenario.SILENT_NOOP:
            return {'status': 'updated'}
        if self.scenario is FaultScenario.TIMEOUT_BEFORE_WRITE:
            raise TimeoutError('injected timeout before write')
        result = self.store.update(order_id, address, version, operation_id)
        if self.scenario is FaultScenario.TIMEOUT_AFTER_WRITE:
            raise TimeoutError('injected timeout after committed write')
        return result
