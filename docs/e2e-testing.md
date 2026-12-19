# HTTP end-to-end testing

Run from repository root (Python 3.10+):

```bash
python -m pip install -e '.[test]'
python -m unittest discover -s tests -v
```

`tests/test_e2e.py` uses FastAPI's in-process `TestClient` and a real temporary SQLite database. It exercises HTTP routes through persistence, guarded execution, audit events and read-only recovery. Scenarios: successful write and reconciliation, replay idempotency, stale version conflict, silent no-op, timeout before write, timeout after commit.

This is **in-process HTTP integration**, not a browser test, separate-process deployment test, or crash-recovery test. Faults are deterministic test doubles around the real store. No external LLM or network services are used. The guarded endpoint is a local demo without authentication. Avoid exposing it publicly.

Known limitation: the execution engine does not yet durably bind operation IDs to immutable payload fingerprints before attempting a write, and the audit journal is not transactionally coupled to the order mutation. These need hardening before real-world use.
