"""Small, dependency-free reference implementation. No LLM required for the test harness."""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Status(str, Enum):
    VERIFIED = 'verified'
    FAILED = 'failed'
    UNKNOWN = 'unknown'


@dataclass(frozen=True)
class Result:
    status: Status
    attempts: int
    observed_address: Optional[str]
    reason: str


class SimulatedOrders:
    """A toy stateful API; faults are one-shot and intentionally deterministic."""
    def __init__(self):
        self.orders = {'1234': {'address': 'Warsaw', 'version': 1}}
        self.next_fault = None
        self.writes = 0

    def read(self, order_id):
        return dict(self.orders[order_id])

    def update(self, order_id, address, expected_version):
        fault, self.next_fault = self.next_fault, None
        if fault == 'error_before_write':
            raise ConnectionError('upstream unavailable')
        if fault == 'silent_noop':
            return {'ok': True}
        order = self.orders[order_id]
        if order['version'] != expected_version:
            return {'ok': False, 'code': 'conflict'}
        order['address'] = address
        order['version'] += 1
        self.writes += 1
        if fault == 'timeout_after_write':
            raise TimeoutError('response lost after commit')
        return {'ok': True}


class AgentRescue:
    """Fail closed: never blindly retry an ambiguous state-changing operation."""
    def __init__(self, api: SimulatedOrders):
        self.api = api

    def change_address(self, order_id: str, address: str) -> Result:
        if not address.strip():
            return Result(Status.FAILED, 0, None, 'empty address')
        try:
            before = self.api.read(order_id)
        except (KeyError, ConnectionError, TimeoutError):
            return Result(Status.UNKNOWN, 0, None, 'cannot establish initial state')
        if before['address'] == address:
            return Result(Status.VERIFIED, 0, address, 'already at target state')
        try:
            response = self.api.update(order_id, address, before['version'])
        except (ConnectionError, TimeoutError):
            response = None
        try:
            after = self.api.read(order_id)
        except (KeyError, ConnectionError, TimeoutError):
            return Result(Status.UNKNOWN, 1, None, 'postcondition could not be checked; no retry')
        if after['address'] == address:
            return Result(Status.VERIFIED, 1, address, 'postcondition confirmed')
        if after['version'] != before['version']:
            return Result(Status.UNKNOWN, 1, after['address'], 'concurrent change; escalate')
        if response is None:
            return Result(Status.UNKNOWN, 1, after['address'], 'ambiguous write outcome; no retry')
        return Result(Status.FAILED, 1, after['address'], 'postcondition false')
