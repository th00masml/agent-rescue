# Execution Engine (MVP)

The synchronous `ExecutionEngine` coordinates an order mutation and an independent postcondition read. It records events in `AuditJournal` and returns a tri-state result plus a conservative recovery recommendation. It never automatically retries an ambiguous mutation.

```python
from rescue.order_service import OrderStore
from rescue.audit import AuditJournal
from rescue.execution import ExecutionEngine

store = OrderStore('demo.db')
engine = ExecutionEngine(store, AuditJournal('demo.db'))
result = engine.change_address('1234', 'Krakow', 'unique-operation-1')
print(result)
```

Events: `started`, `observed_before`, `tool_invoked`, `tool_returned`, `finished`. The journal deliberately records metadata rather than addresses or secrets. Idempotency is enforced by the SQLite store for repeated mutation keys, but **the engine is not a durable workflow coordinator**: it does not yet persist request payload fingerprints or atomically couple journal writes with mutations. Reusing a key after a prior completion can still produce an ambiguous classification. Recovery recommendations are not executed automatically.

Run: `python -m unittest discover -s tests -v` after installing the project's test extras. Next: persisted operation intent, crash reconciliation, explicit fault injection and API integration.
