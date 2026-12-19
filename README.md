# 🍎🍊🍋 AgentRescue 🍇🍓🥝

### Your AI agent says it succeeded. Did the world actually change?

**AgentRescue is a local, interactive reliability lab for state-changing LLM tool calls.** It demonstrates how to verify the *result* of an action rather than trusting the agent's message or an API's success response. The fruit characters below are visual metaphors for the four test scenarios, not claims about real-world performance.

> **Research question:** Can independent postcondition verification and conservative reconciliation reduce false success claims and unsafe retries when an agent's tools fail?

[▶ Run the dashboard](#-try-the-interactive-lab) · [🔬 What is being tested?](#-what-does-it-investigate) · [📊 How to read results](#-what-does-the-dashboard-show) · [🧪 Test suite](#-testing)

## 🍎 Why does this exist?

Imagine an AI assistant changing the delivery address of an order. It calls an API, receives `200 OK`, and confidently tells the customer that the address changed. But the database still contains the old address. **A plausible answer is not evidence of a successful operation.**

AgentRescue checks the authoritative order state *after* the call, records evidence, and recommends reconciliation or escalation when the outcome is uncertain. It does **not** automatically retry ambiguous writes.

## 🍊 What does it investigate?

- **False success:** Can a tool claim success without producing the desired state?
- **Ambiguous completion:** What if the write committed but its response was lost?
- **Safe recovery:** When should the system read again, stop, or escalate instead of retrying?
- **Observability:** Can an operator inspect the sequence of events behind an outcome?

**This is a demonstrator, not a completed comparative study.** The current dashboard charts observed outcomes for selected injected faults. It does not yet establish superiority over vanilla, retry, or reflection baselines.

## 🍋 Meet the illustrated fruit scenarios

<details open>
<summary><strong>🍏 Green apple · Normal operation (click to collapse)</strong></summary>

**Story:** The tool writes the new address, then a fresh read confirms it.

**Expected classification:** `VERIFIED`. The desired state was observed; this does not prove causality in general.

</details>

<details>
<summary><strong>🍓 Strawberry · Silent no-op (click to reveal)</strong></summary>

**Story:** The tool reports success but never changes the order.

**Expected classification:** `FAILED`. A successful-looking API response is not enough.

</details>

<details>
<summary><strong>🍋 Lemon · Timeout before write (click to reveal)</strong></summary>

**Story:** The tool times out before making a change.

**Expected classification:** `UNKNOWN` in the execution engine. The engine cannot safely infer the outcome from a timeout alone, even though the test harness knows what was injected.

</details>

<details>
<summary><strong>🍇 Grapes · Timeout after commit (click to reveal)</strong></summary>

**Story:** The database changes, but the response is lost.

**Expected classification:** `VERIFIED` after an authoritative read. A blind retry would be unnecessary and potentially harmful.

</details>

## 🥝 How the system works

```mermaid
flowchart TD
    A[🍎 Agent requests state change] --> B[🍊 Execution Engine]
    B --> C[🍋 Tool / order service]
    C --> D[🍇 Independent state read]
    D --> E{🍓 Postcondition?}
    E -->|Observed| F[✅ VERIFIED]
    E -->|Disproved| G[❌ FAILED]
    E -->|Ambiguous| H[❔ UNKNOWN]
    H --> I[🥝 Read-only reconciliation / escalation]
    B --> J[📒 Audit Trail]
    D --> J
    I --> J
```

The **FastAPI** service exposes a local order API backed by **SQLite**. The **Execution Engine** performs a write and independently verifies the resulting state. **Audit Trail** records execution metadata. **Recovery Engine** performs bounded, read-only reconciliation. **Streamlit** is a thin operator console.

## 🍉 Try the interactive lab

Python 3.10+. Use a disposable local database. From the repository root:

**Terminal 1: API with demo faults enabled**

```bash
python -m pip install -e '.[dashboard,test]'
AGENT_RESCUE_ENABLE_FAULTS=1 uvicorn rescue.api.app:app --host 127.0.0.1 --port 8000
```

On PowerShell, set `$env:AGENT_RESCUE_ENABLE_FAULTS='1'` before starting uvicorn.

**Terminal 2: dashboard**

```bash
streamlit run dashboard/app.py --server.address 127.0.0.1
```

Then:

1. Open **Guarded execution** and choose a fruit scenario.
2. Set a **new operation ID** and an address different from the current address.
3. Click **Execute scenario** and inspect `VERIFIED`, `FAILED`, or `UNKNOWN`.
4. Open **Scenario results** to see observed counts by scenario.
5. Inspect **Audit trail** for the operation ID and try **Read-only recovery**.

<details>
<summary><strong>🍒 Why should I change the target address each time?</strong></summary>

If the order already has the desired address, the engine can immediately verify the postcondition without invoking the write. That is correct behavior, but it will not exercise the selected fault. Use a different target or a fresh disposable database for each comparison.

</details>

## 📊 What does the dashboard show?

| Signal | Meaning | What it does **not** mean |
|---|---|---|
| `VERIFIED` | Authoritative read observed the desired postcondition | Proof that this particular call caused the state |
| `FAILED` | The engine observed an unmet postcondition with sufficient evidence | Every possible side effect has been ruled out |
| `UNKNOWN` | Outcome remains ambiguous | The operation definitely failed |
| Recovery: `RECONCILE` | Read authoritative state again | Retry the write automatically |
| Recovery: `ESCALATE` | Manual review is required | A human approval workflow already exists |

**The scenario chart counts actual successful API responses in the current Streamlit session only.** It is not a persisted benchmark, not a rate estimate, and not evidence of production robustness. It resets with the session; clearing the chart does not erase SQLite or audit events.

## 🧪 Testing

```bash
python -m unittest discover -s tests -v
```

Tests cover core verification, SQLite idempotency/version conflicts, API flows, deterministic fault injection, recovery, audit records, and dashboard aggregation. GitHub Actions is configured to run the suite. Passing these tests does not establish crash safety or real-world reliability.

## 🔬 Research roadmap

1. Add a durable operation-intent record and crash-safe reconciliation.
2. Run identical seeded fault schedules across vanilla, blind retry, reflection, and verification-based strategies.
3. Pre-register metrics: task success, **false-success claims**, duplicate side effects, recovery outcomes, latency, and cost.
4. Evaluate held-out faults and report failures and negative results.

Related research: [PALADIN](https://<scrubbed-url-domain>/abs/2509.25238) and [AgentDebug](https://<scrubbed-url-domain>/abs/2509.25370). AgentRescue is inspired by the problem, not a reproduction of their results.

## ⚠️ Safety and scope

This is **not production-ready**. The API is unauthenticated; fault injection is disabled by default and must never be enabled against real systems. Audit and order writes are not one atomic transaction. There is no durable orchestration, authorization, real LLM integration, or automated human approval workflow yet. Bind services to `127.0.0.1` and use disposable data.

**Fruit guide:** 🍏 success · 🍓 false success · 🍋 uncertain failure · 🍇 lost response · 🥝 cautious recovery.
