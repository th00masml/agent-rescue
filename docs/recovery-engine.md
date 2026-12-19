# Recovery Engine MVP

`RecoveryEngine` performs **read-only** reconciliation of an ambiguous state-changing operation. It never repeats a write. It records recovery events in the existing SQLite audit journal, limits failed reads, and returns a typed report with `RESOLVED`, `UNRESOLVED`, or `ESCALATED` state.

```python
from rescue.order_service import OrderStore
from rescue.audit import AuditJournal
from rescue.recovery import RecoveryEngine

store = OrderStore('demo.db')
recovery = RecoveryEngine(store, AuditJournal('demo.db'), max_reads=2)
report = recovery.reconcile_address('1234', 'Krakow', 'op-123', expected_version=1)
print(report)
```

Safety rules:
- Observing the desired state yields `VERIFIED` but **does not establish which operation caused it**.
- Missing order, conflicting version or a negative observation after an ambiguous write triggers escalation, not a blind retry.
- Unavailable authoritative reads are bounded and result in `UNKNOWN` plus escalation.
- No autonomous retry, rollback, human approval workflow, durable locking or crash-safe orchestration is implemented yet.
- This local prototype assumes a trusted authoritative read source. Do not connect to real customer operations without authorization, retention, replay protection and operator controls.

Run tests: `python -m unittest discover -s tests -v`.
