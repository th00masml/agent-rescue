# AgentRescue

### Your agent says it succeeded. Did the world actually change?

![Four large, colorful hand-drawn fruit mascots: apple, strawberry, lemon and grapes](docs/assets/fruit-characters.svg)

**AgentRescue** is an interactive local lab for studying whether an AI agent's *claimed* success corresponds to a real change in system state. A successful API response or confident LLM message is not proof that a task happened.

> **Research question:** Can independent postcondition verification and conservative reconciliation reduce false success claims and unsafe retries when tools fail?

[Explore the scenarios](#interactive-scenario-cards) · [Run the lab](#run-the-interactive-lab) · [Understand the results](#what-the-results-mean) · [Research limitations](#what-this-does-not-prove)

## What does it study, and why?

Suppose an agent changes an order's delivery address. The API returns success, but the database still contains the old address. AgentRescue reads the authoritative state after the call, records evidence and distinguishes `VERIFIED`, `FAILED` and `UNKNOWN`. When uncertain, it recommends read-only reconciliation or escalation, **not blind retry**.

It explores false success, lost responses after committed writes, ambiguous failures, state verification and auditability. This is a demonstrator of the problem and a test harness, not a completed comparative study.

## Interactive scenario cards

<details open><summary><strong>GREEN APPLE | Normal operation (click to collapse)</strong></summary>

![Large illustrated fruit mascots](docs/assets/fruit-characters.svg)

The tool updates the address. An independent read confirms the desired state. **Expected: `VERIFIED`.**

</details>

<details><summary><strong>RED STRAWBERRY | Silent no-op (click to expand)</strong></summary>

The tool reports success but does not write. The engine checks the state rather than trusting the response. **Expected: `FAILED`.**

</details>

<details><summary><strong>YELLOW LEMON | Timeout before write (click to expand)</strong></summary>

The tool times out before making a change. The engine cannot infer the outcome from a timeout alone. **Expected: `UNKNOWN`**, even though the fault injector knows what happened.

</details>

<details><summary><strong>PURPLE GRAPES | Timeout after commit (click to expand)</strong></summary>

The database changes, but the response is lost. A fresh authoritative read confirms the target state. **Expected: `VERIFIED`**, without a duplicate write.

</details>

## How the system works

```mermaid
flowchart LR
    A[Agent action] --> B[Execution Engine]
    B --> C[Order API / SQLite]
    C --> D[Independent read]
    D --> E{Postcondition}
    E -->|Observed| F[VERIFIED]
    E -->|Disproved| G[FAILED]
    E -->|Ambiguous| H[UNKNOWN]
    H --> I[Read-only recovery / escalation]
    B --> J[Audit Trail]
    D --> J
```

- **FastAPI + SQLite:** local order service with version checks and idempotency keys.
- **Execution Engine:** executes and independently checks the outcome.
- **Recovery Engine:** bounded read-only reconciliation, no blind replay.
- **Audit Trail:** event metadata for each operation.
- **Streamlit:** select faults, inspect outcomes, chart observed results, browse events.

## Run the interactive lab

Python 3.10+, disposable local data. From the repository root:

**Terminal 1**

```bash
python -m pip install -e '.[dashboard,test]'
AGENT_RESCUE_ENABLE_FAULTS=1 uvicorn rescue.api.app:app --host 127.0.0.1 --port 8000
```

On PowerShell set `$env:AGENT_RESCUE_ENABLE_FAULTS='1'` before starting uvicorn.

**Terminal 2**

```bash
streamlit run dashboard/app.py --server.address 127.0.0.1
```

1. In **Guarded execution**, select a failure scenario.
2. Use a new operation ID and a target address different from the current one.
3. Execute and inspect the status.
4. Open **Scenario results** for the grouped chart.
5. Inspect **Audit trail** and try **Read-only recovery**.

<details><summary><strong>Why a different target address?</strong></summary>

If the order already has the requested address, the engine can verify the target without invoking the write. To exercise a fault, use a different address or a fresh disposable database.

</details>

## What the results mean

| Result | Interpretation |
|---|---|
| `VERIFIED` | An authoritative read observed the desired postcondition, not necessarily proof of causality. |
| `FAILED` | The postcondition was not met and evidence supports failure classification. |
| `UNKNOWN` | The outcome is ambiguous; do not treat it as either success or failure. |
| `RECONCILE` | Read authoritative state again; not a write retry. |
| `ESCALATE` | Manual review required; no human approval workflow is implemented yet. |

The dashboard chart counts actual successful API responses in the **current Streamlit session only**. It is not a persisted benchmark or a performance claim.

## Testing

```bash
python -m unittest discover -s tests -v
```

The suite covers core verification, SQLite, HTTP flows, injected faults, recovery, audit records and chart aggregation. GitHub Actions is configured to run it.

## What this does not prove

AgentRescue does **not yet** establish that this strategy outperforms vanilla agents, blind retry or reflection. A proper study needs preregistered metrics, identical seeded fault schedules, held-out scenarios and measurements of false-success claims, duplicate side effects, cost and latency. Related papers: [PALADIN](https://<scrubbed-url-domain>/abs/2509.25238) and [AgentDebug](https://<scrubbed-url-domain>/abs/2509.25370).

**Not production-ready:** the API is unauthenticated; fault injection is disabled by default; audit and order writes are not one atomic transaction. No crash-safe coordinator or real LLM integration is included. Keep the services on `127.0.0.1` and use only disposable data.

*Visual in this file was generated with Microsoft Copilot.*
