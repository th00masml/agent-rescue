"""Execution boundary for state-changing order tools; no LLM required.

This is a synchronous local MVP. Audit writes and tool writes are not one transaction.
"""
from dataclasses import dataclass
from typing import Optional
from rescue.contracts import Outcome, RecoveryAction, VerificationEvidence, decide_recovery
from rescue.order_service import IdempotencyConflict


@dataclass(frozen=True)
class ExecutionResult:
    operation_id: str
    outcome: Outcome
    recovery: RecoveryAction
    reason: str
    observed_version: Optional[int]


class ExecutionEngine:
    def __init__(self, store, journal):
        self.store = store
        self.journal = journal

    def change_address(self, order_id: str, address: str, operation_id: str) -> ExecutionResult:
        if not operation_id or not operation_id.strip() or not address or not address.strip():
            raise ValueError('operation_id and address required')
        # Never start a second write for a previously observed operation in this process.
        # The store independently enforces idempotency across processes.
        self.journal.append(operation_id, 'started', {'order_id': order_id})
        try:
            before = self.store.read(order_id)
        except (OSError, ConnectionError, TimeoutError):
            return self._finish(operation_id, Outcome.UNKNOWN, 'initial read unavailable', False, False, False)
        if before is None:
            return self._finish(operation_id, Outcome.FAILED, 'order not found', True, False, False)
        self.journal.append(operation_id, 'observed_before', {'version': before['version']})
        if before['address'] == address:
            return self._finish(operation_id, Outcome.VERIFIED, 'target state already observed', True, True, False, before['version'])
        response = None
        error = None
        self.journal.append(operation_id, 'tool_invoked', {'expected_version': before['version']})
        try:
            response = self.store.update(order_id, address, before['version'], operation_id)
        except IdempotencyConflict:
            return self._finish(operation_id, Outcome.UNKNOWN, 'operation key reused with different payload', False, False, True)
        except (OSError, ConnectionError, TimeoutError) as exc:
            error = type(exc).__name__
        self.journal.append(operation_id, 'tool_returned', {'status': response['status'] if response else 'ambiguous', 'error_type': error})
        try:
            after = self.store.read(order_id)
        except (OSError, ConnectionError, TimeoutError):
            return self._finish(operation_id, Outcome.UNKNOWN, 'postcondition read unavailable', False, False, True)
        if after is None:
            return self._finish(operation_id, Outcome.UNKNOWN, 'order disappeared', False, False, True)
        if after['address'] == address:
            return self._finish(operation_id, Outcome.VERIFIED, 'authoritative postcondition observed', True, True, True, after['version'])
        if after['version'] != before['version']:
            return self._finish(operation_id, Outcome.UNKNOWN, 'concurrent state change', True, False, True, after['version'], True)
        if error:
            return self._finish(operation_id, Outcome.UNKNOWN, 'tool outcome ambiguous', True, False, True, after['version'])
        return self._finish(operation_id, Outcome.FAILED, 'postcondition false', True, False, bool(response and response['status'] == 'updated'), after['version'])

    def _finish(self, operation_id, outcome, reason, authoritative, observed, may_have_written, version=None, conflict=False):
        evidence = VerificationEvidence(
            operation_id=operation_id, outcome=outcome, reason=reason,
            postcondition_observed=observed, authoritative_read=authoritative,
            write_may_have_occurred=may_have_written, idempotency_guaranteed=False,
            version_conflict=conflict, observed_version=version,
        )
        action = decide_recovery(evidence).action
        result = ExecutionResult(operation_id, outcome, action, reason, version)
        self.journal.append(operation_id, 'finished', {'outcome': outcome.value, 'recovery': action.value, 'reason': reason, 'observed_version': version})
        return result
