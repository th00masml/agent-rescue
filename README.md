# AgentRescue

### Your agent says it succeeded. Did the world actually change?

![Four large colorful illustrated fruit mascots](docs/assets/fruit-characters.png)

**AgentRescue** is an interactive local lab for studying whether an AI agent's *claimed* success corresponds to a real change in system state. A successful API response or confident LLM message is not proof that a task happened.

> **Research question:** Can independent postcondition verification and conservative reconciliation reduce false success claims and unsafe retries when tools fail?

[Explore scenarios](#interactive-scenario-cards) | [Run the lab](#run-the-interactive-lab) | [Interpret results](#what-the-results-mean)

## What does it study, and why?

Suppose an agent changes an order's delivery address. The API returns success, but the database still contains the old address. AgentRescue reads the authoritative state after the call, records evidence and distinguishes `VERIFIED`, `FAILED` and `UNKNOWN`. When uncertain, it recommends read-only reconciliation or escalation, **not blind retry**.

It explores false success, lost responses after committed writes, ambiguous failures, state verification and auditability. This is a demonstrator, not a completed comparative study.

## Interactive scenario cards

<details open><summary><strong>GREEN APPLE | Normal operation</strong></summary>

The tool updates the address. An independent read confirms the desired state. **Expected: `VERIFIED`.**

</details>

<details><summary><strong>RED STRAWBERRY | Silent no-op</strong></summary>

The tool reports success but does not write. The engine checks the state rather than trusting the response. **Expected: `FAILED`.**

</details>

<details><summary><strong>YELLOW LEMON | Timeout before write</strong></summary>

The tool times out before making a change. The engine cannot infer the outcome from a timeout alone. **Expected: `UNKNOWN`**, even though the fault injector knows what happened.

</details>

<details><summary><strong>PURPLE GRAPES | Timeout after commit</strong></summary>

The database changes, but the response is lost. A fresh authoritative read confirms the target state. **Expected: `VERIFIED`**, without a duplicate write.

</details>

## How the system works

1. **Agent action:** request an order update.
2. **Execution Engine:** call the order tool.
3. **Order API + SQLite:** apply a version-checked mutation.
4. **Independent read:** check the authoritative state, not the tool's claim.
5. **Verification:** return `VERIFIED`, `FAILED`, or `UNKNOWN`.
6. **Recovery Engine:** perform bounded read-only reconciliation or recommend escalation.
7. **Audit Trail:** record the events and outcome for inspection.

Streamlit provides an operator console for selecting injected faults and charting observed results.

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

## AI assistance and authorship

**Project ownership and direction:** AgentRescue is a project by **Bartłomiej Nawara**. The underlying idea, research motivation, project direction, key decisions and the majority of the work are his.

**Use of AI:** Microsoft Copilot was used as an assisting tool during development, including support with code implementation, tests, documentation, technical writing and README presentation. Some code and text were AI-generated or AI-assisted.

**Scope of verification:** Verification is currently limited to the checks that can be evidenced by the repository and its CI runs:

- **Automated checks:** The repository includes unit and HTTP integration/end-to-end-style tests for verification, storage, injected faults, recovery and audit behavior. GitHub Actions is configured to run the test suite; a green run confirms only the checks executed in that particular run, not the correctness of every possible behavior.
- **Demonstration scenarios:** The local dashboard and fault injector are intended for inspecting expected outcomes (`VERIFIED`, `FAILED`, `UNKNOWN`) and audit records. These are controlled examples, not independent proof of reliability in production.
- **Human review:** Project direction and acceptance of changes remain under the project owner's control. This statement does **not** claim that every AI-assisted line has received a documented manual review, or that every scenario has been manually reproduced.
- **Not yet verified:** No independent security audit, production deployment validation, large-scale benchmark against alternative agents, or external replication of research findings is claimed.

AI-generated or AI-assisted code and documentation may contain errors. Passing tests does not replace human code review, security assessment or validation with representative production workloads.

*Visual in this file was generated with Microsoft Copilot.*
