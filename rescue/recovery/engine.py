"""Conservative recovery: reconcile state; never replay writes automatically.

This MVP deliberately separates a recovery recommendation from execution of side effects.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional
from rescue.contracts import Outcome, RecoveryAction


class RecoveryState(str, Enum):
    RESOLVED = 'resolved'
    UNRESOLVED = 'unresolved'
    ESCALATED = 'escalated'


@dataclass(frozen=True)
class RecoveryReport:
    operation_id: str
    state: RecoveryState
    outcome: Outcome
    next_action: RecoveryAction
    reason: str
    observed_version: Optional[int]
    reads: int


class RecoveryEngine:
    def __init__(self, store, journal, max_reads=2):
        if not isinstance(max_reads, int) or isinstance(max_reads, bool) or not 1 <= max_reads <= 10:
            raise ValueError('max_reads must be an integer from 1 to 10')
        self.store, self.journal, self.max_reads = store, journal, max_reads

    def reconcile_address(self, order_id: str, address: str, operation_id: str, *, expected_version: Optional[int] = None) -> RecoveryReport:
        if not order_id.strip() or not address.strip() or not operation_id.strip():
            raise ValueError('order_id, address and operation_id required')
        if expected_version is not None and (isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1):
            raise ValueError('expected_version must be positive')
        self.journal.append(operation_id, 'recovery_started', {'order_id': order_id, 'max_reads': self.max_reads})
        last = None
        for attempt in range(1, self.max_reads + 1):
            try:
                last = self.store.read(order_id)
            except (OSError, ConnectionError, TimeoutError):
                self.journal.append(operation_id, 'recovery_read_failed', {'attempt': attempt})
                continue
            if last is None:
                return self._finish(operation_id, RecoveryState.ESCALATED, Outcome.UNKNOWN, RecoveryAction.ESCALATE, 'order not found during reconciliation', None, attempt)
            self.journal.append(operation_id, 'recovery_observed', {'attempt': attempt, 'version': last['version'], 'postcondition_met': last['address'] == address})
            if last['address'] == address:
                return self._finish(operation_id, RecoveryState.RESOLVED, Outcome.VERIFIED, RecoveryAction.NONE, 'target state observed; causality not proven', last['version'], attempt)
            if expected_version is not None and last['version'] != expected_version:
                return self._finish(operation_id, RecoveryState.ESCALATED, Outcome.UNKNOWN, RecoveryAction.ESCALATE, 'state version changed; manual review required', last['version'], attempt)
            # A negative observation alone does not prove an ambiguous write failed.
            return self._finish(operation_id, RecoveryState.ESCALATED, Outcome.UNKNOWN, RecoveryAction.ESCALATE, 'target not observed; automatic replay prohibited', last['version'], attempt)
        return self._finish(operation_id, RecoveryState.UNRESOLVED, Outcome.UNKNOWN, RecoveryAction.ESCALATE, 'authoritative read unavailable; manual review required', None, self.max_reads)

    def _finish(self, operation_id, state, outcome, action, reason, version, reads):
        report = RecoveryReport(operation_id, state, outcome, action, reason, version, reads)
        self.journal.append(operation_id, 'recovery_finished', {'state': state.value, 'outcome': outcome.value, 'next_action': action.value, 'reason': reason, 'reads': reads, 'observed_version': version})
        return report
