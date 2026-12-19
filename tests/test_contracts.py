import unittest

from rescue.contracts import (
    Outcome,
    RecoveryAction,
    VerificationEvidence,
    decide_recovery,
)


def evidence(**overrides):
    data = dict(
        operation_id="op-1", outcome=Outcome.UNKNOWN, reason="timeout",
        postcondition_observed=False, authoritative_read=False,
        write_may_have_occurred=True,
    )
    data.update(overrides)
    return VerificationEvidence(**data)


class ContractTests(unittest.TestCase):
    def test_verified_requires_authoritative_evidence(self):
        with self.assertRaises(ValueError):
            evidence(outcome=Outcome.VERIFIED, postcondition_observed=True)

    def test_verified_does_not_retry(self):
        item = evidence(outcome=Outcome.VERIFIED, postcondition_observed=True,
                        authoritative_read=True)
        self.assertEqual(decide_recovery(item).action, RecoveryAction.NONE)

    def test_unknown_without_read_reconciles(self):
        self.assertEqual(decide_recovery(evidence()).action, RecoveryAction.RECONCILE)

    def test_concurrent_change_escalates(self):
        self.assertEqual(decide_recovery(evidence(version_conflict=True)).action,
                         RecoveryAction.ESCALATE)

    def test_possible_non_idempotent_write_never_retried(self):
        item = evidence(outcome=Outcome.FAILED, authoritative_read=True)
        self.assertEqual(decide_recovery(item).action, RecoveryAction.ESCALATE)

    def test_idempotent_failed_write_is_only_retry_eligible(self):
        item = evidence(outcome=Outcome.FAILED, authoritative_read=True,
                        idempotency_guaranteed=True)
        self.assertEqual(decide_recovery(item).action, RecoveryAction.RETRY_IF_SAFE)

    def test_empty_operation_id_rejected(self):
        with self.assertRaises(ValueError):
            evidence(operation_id=" ")


if __name__ == "__main__":
    unittest.main()
