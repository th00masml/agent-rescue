"""Framework-independent contracts for evidence and conservative recovery decisions.

This module does not perform a retry or assert causality from an observed state.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Outcome(str, Enum):
    VERIFIED = "verified"
    FAILED = "failed"
    UNKNOWN = "unknown"


class RecoveryAction(str, Enum):
    NONE = "none"
    RECONCILE = "reconcile"
    RETRY_IF_SAFE = "retry_if_safe"
    ESCALATE = "escalate"


@dataclass(frozen=True)
class VerificationEvidence:
    operation_id: str
    outcome: Outcome
    reason: str
    postcondition_observed: bool
    authoritative_read: bool
    write_may_have_occurred: bool
    idempotency_guaranteed: bool = False
    version_conflict: bool = False
    observed_version: Optional[int] = None

    def __post_init__(self) -> None:
        if not self.operation_id.strip():
            raise ValueError("operation_id is required")
        if self.outcome is Outcome.VERIFIED and not (
            self.authoritative_read and self.postcondition_observed
        ):
            raise ValueError("VERIFIED requires authoritative postcondition evidence")
        if self.outcome is Outcome.FAILED and self.postcondition_observed:
            raise ValueError("FAILED cannot have a satisfied postcondition")


@dataclass(frozen=True)
class RecoveryDecision:
    action: RecoveryAction
    reason: str


def decide_recovery(evidence: VerificationEvidence) -> RecoveryDecision:
    """Fail closed on ambiguity; never execute a write in this function."""
    if evidence.outcome is Outcome.VERIFIED:
        return RecoveryDecision(RecoveryAction.NONE, "postcondition observed")
    if evidence.version_conflict:
        return RecoveryDecision(RecoveryAction.ESCALATE, "concurrent version change")
    if not evidence.authoritative_read:
        return RecoveryDecision(RecoveryAction.RECONCILE, "authoritative state unavailable")
    if evidence.outcome is Outcome.UNKNOWN:
        return RecoveryDecision(RecoveryAction.RECONCILE, "ambiguous outcome")
    if evidence.write_may_have_occurred and not evidence.idempotency_guaranteed:
        return RecoveryDecision(RecoveryAction.ESCALATE, "unsafe to repeat possible write")
    if evidence.idempotency_guaranteed:
        return RecoveryDecision(RecoveryAction.RETRY_IF_SAFE, "retry eligible, subject to policy limits")
    return RecoveryDecision(RecoveryAction.ESCALATE, "no proven safe retry strategy")
