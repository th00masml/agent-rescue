# AgentRescue

### Your AI agent says the task succeeded. Did the system actually change?

![Four colorful illustrated fruit characters](docs/assets/fruit-characters.png)

**AgentRescue explores a reliability gap in tool-using AI systems: a successful tool response is not the same thing as a successfully completed task.** It combines deterministic postcondition verification, conservative handling of ambiguous outcomes, and optional optimistic locking to make state-changing operations easier to reason about.

> **Core principle:** Execute at most once, inspect authoritative state, and never confuse an ambiguous outcome with permission to retry.

## Why this matters

Imagine an AI agent asked to change the delivery address of order `1234` from Warsaw to Krakow. The order API responds with HTTP 200, and the agent confidently tells the user the change is complete. But the database still contains Warsaw.

This is a **false success**: the system trusted an acknowledgment rather than checking the intended effect. A different failure is equally important: the database may commit a change, then the response is lost. Blindly retrying that write can introduce duplicate side effects.

AgentRescue makes these outcomes explicit. It verifies the desired state using an independent read instead of inferring success solely from the API response.

## What it provides

- **Deterministic verification:** an operation is checked against a caller-defined postcondition.
- **Three explicit outcomes:** `VERIFIED`, `FAILED`, and `UNKNOWN`.
- **No blind write retry:** an ambiguous transport failure does not trigger another mutation.
- **Optional optimistic locking:** the decorator can pass an expected record version to a backend that atomically enforces compare-and-swap.
- **Reproducible fault scenarios:** normal writes, silent no-ops, timeouts before writes, and timeouts after commits.
- **Observable behavior:** unit and concurrency tests, a small comparison benchmark, and an optional Streamlit interface with audit events.

## Minimal API: `@verified`

```python
from rescue import verified, VersionConflict

@verified(
    read=lambda args: get_order(args['order_id']),
    postcondition=lambda state, args: state['address'] == args['address'],
    version=lambda state: state['version'],  # optional
)
def change_address(order_id, address, *, expected_version=None):
    # update_if_version must atomically compare the stored version.
    updated = update_if_version(order_id, address, expected_version)
    if not updated:
        raise VersionConflict()

result = change_address('1234', 'Krakow')
print(result.status)
```

The `read` callback obtains authoritative state. The `postcondition` callback evaluates whether the requested final state is present. The optional `version` callback extracts a version from the initial read; the backend must enforce the check atomically. The wrapped function is attempted at most once.

| Status | Meaning |
|---|---|
| `VERIFIED` | An authoritative read observed the requested final state. |
| `FAILED` | The write returned normally, but the postcondition was not satisfied. |
| `UNKNOWN` | The result could not be confirmed, for example after a timeout or version conflict. |

**Important:** `VERIFIED` confirms a state, not causal ownership of that state. `UNKNOWN` must not be interpreted as safe-to-retry. See [decorator contract](docs/postcondition-decorator.md) and [optimistic locking](docs/optimistic-locking.md).

## Explore the failure modes

<details open><summary><strong>Green apple: normal write</strong></summary>

The update is committed and an independent read confirms the target. Expected outcome: `VERIFIED`.

</details>

<details><summary><strong>Red strawberry: HTTP success without a write</strong></summary>

The tool acknowledges the request but leaves the stored address unchanged. The postcondition check detects the mismatch. Expected outcome: `FAILED`.

</details>

<details><summary><strong>Yellow lemon: timeout before a write</strong></summary>

The client does not receive a successful response, and the desired state is not observed. The write result is ambiguous from the client's perspective. Expected outcome: `UNKNOWN` without automatic retry.

</details>

<details><summary><strong>Purple grapes: timeout after commit</strong></summary>

The change is committed, but the response is lost. A subsequent authoritative read sees the target state. Expected outcome: `VERIFIED` without a duplicate write.

</details>

## Deterministic comparison

The included benchmark compares three strategies under the same four synthetic fault scenarios:

1. **Plain API:** trust a successful tool response.
2. **Retry:** repeat a timed-out write once.
3. **`@verified`:** inspect the target state before and after at most one write.

In one supplied run of the deterministic benchmark:

| Measure across four scenarios | Plain | Retry | `@verified` |
|---|---:|---:|---:|
| Reported and actual successes | 1 | 1 | 2 |
| False success claims | 1 | 1 | 0 |
| Duplicate committed writes | 0 | 1 | 0 |
| Write calls | 4 | 6 | 4 |
| Read calls | 0 | 0 | 8 |

These are **scenario counts from a synthetic in-memory run**, not statistical estimates of production performance. The extra reads are a deliberate cost of independent verification. Nanosecond timings from this harness should not be treated as latency comparisons. [Benchmark design and limitations](docs/benchmark.md).

## Run it locally

Python 3.10+ is required. From the repository root:

```bash
python -m pip install -e '.[test]'
python -m experiments.benchmark
python -m unittest discover -s tests -v
```

The benchmark prints JSON records containing `reported_success`, `actual_success`, `false_success`, `duplicate_writes`, read/write call counts, and elapsed time.

### Optional interactive inspection

A Streamlit interface remains available for selecting faults, observing execution and recovery, and reviewing audit events. Use only disposable local data.

**Terminal 1**

```bash
python -m pip install -e '.[dashboard,test]'
AGENT_RESCUE_ENABLE_FAULTS=1 uvicorn rescue.api.app:app --host 127.0.0.1 --port 8000
```

On PowerShell, set `$env:AGENT_RESCUE_ENABLE_FAULTS='1'` before starting the server.

**Terminal 2**

```bash
streamlit run dashboard/app.py --server.address 127.0.0.1
```

In **Guarded execution**, choose a fault, use a fresh operation ID and a target different from the current state, then inspect **Scenario results** and **Audit trail**. The dashboard chart reflects the current Streamlit session rather than a persisted benchmark.

## Architecture and safety boundaries

The repository includes a small decorator API alongside an illustrative application: FastAPI, SQLite order storage with version checks, an execution engine, read-only recovery, an audit journal and a Streamlit dashboard. The decorator itself does not require an LLM.

- **Optimistic locking is cooperative:** the backing database or service must atomically reject stale versions. The decorator alone cannot enforce it.
- **No exactly-once guarantee:** concurrent callers, crashes, and intervening writes require backend idempotency and transaction design.
- **Conservative recovery:** ambiguous writes are not automatically repeated; read-only reconciliation can help classify outcomes.
- **Verification limits:** tests and green CI runs validate the checked cases, not arbitrary production workloads. The demo API is unauthenticated; audit and order mutations are not a single atomic transaction. No independent security audit, real LLM deployment validation, or external replication is claimed.

## AI assistance and authorship

**Project ownership and direction:** AgentRescue is a project by **Bartłomiej Nawara**. The underlying idea, motivation, project direction, key decisions, and majority of the work are his.

**Use of AI:** Microsoft Copilot assisted with code implementation, tests, documentation, technical writing, and README presentation. Some code and text were AI-generated or AI-assisted.

**Scope of verification:** The repository includes automated tests of selected state-verification, fault, concurrency, storage, and HTTP flows, with GitHub Actions configured to run them. Controlled scenarios and a passing CI run do not establish production reliability. The owner directs and accepts project changes, but no claim is made that every AI-assisted line received documented manual review. No independent security audit, production validation, or large-scale comparative study has been completed. Human review and representative testing remain necessary.

*Visual in this file was generated with Microsoft Copilot.*
