# AgentRescue application architecture (proposed)

## Goal and non-goals

Provide independent evidence about state-changing agent actions, with explicit uncertainty and safe escalation. This is a local demo/research platform, **not** a production-ready transaction manager. Do not interpret an HTTP 200 or a model's text as proof of completion. Verification of a target state does not establish causality.

## Components and boundaries

1. **Order service** (`rescue/order_service/` planned): FastAPI endpoints for order reads and mutations, SQLite persistence, version-based optimistic concurrency and idempotency keys. Only this service writes order state.
2. **Execution boundary** (`rescue/execution/` planned): tool-call adapter with request IDs, bounded timeouts, structured responses, no automatic retry on ambiguous writes. No model-specific logic in the verifier.
3. **Verification & recovery** (`rescue/verification/`, `rescue/recovery/` planned): independent postcondition reads, tri-state result (`verified`, `failed`, `unknown`), explicit policies for retry, reconcile or human escalation. UNKNOWN must not silently become FAILED or SUCCESS.
4. **Audit storage** (`rescue/audit/` planned): append-only execution events, correlation IDs, timestamps, before/after observations, policy decisions. Do not log credentials or sensitive payloads by default.
5. **API / UI** (`rescue/api/`, `dashboard/` planned): FastAPI orchestration API and thin Streamlit operator UI for fault scenarios and event timelines. No direct DB mutation from UI.
6. **Experiments** (`experiments/` planned): seeded fault schedules, identical tasks across vanilla/retry/reflection/guarded baselines, holdout cases and machine-readable metrics.

The current dependency-free `rescue/core.py` is a reference slice and remains runnable until equivalent behavior is covered by integration tests. Introduce dependencies only when the vertical slice needs them.

## Request lifecycle

`request -> validate/authorize -> record intent -> read state/version -> tool call -> independent read -> evaluate postcondition -> policy decision -> durable outcome -> UI`

Every state-changing request carries a stable operation ID and expected version. If the response is lost, first reconcile via operation ID and authoritative state; do not blindly repeat a non-idempotent action.

## Contracts

- `verified`: desired postcondition observed from an authoritative read; attribution may remain uncertain.
- `failed`: authoritative observation disproves the postcondition and there is sufficient evidence to classify the operation as unsuccessful.
- `unknown`: read unavailable, concurrency ambiguity, or uncertain side effects. Requires reconciliation/escalation.
- `recovery_action`: `none`, `reconcile`, `retry_if_safe`, `escalate`. An action is a *decision*, not proof it was executed.

## Proposed tree

```text
rescue/
  core.py                   # existing reference implementation
  contracts.py              # stable domain types
  order_service/            # FastAPI, repository, SQLite schema
  execution/                # adapters and execution records
  verification/             # postcondition evaluators
  recovery/                 # explicit safety policies
  audit/                    # append-only event store
  api/                      # orchestration endpoints
dashboard/                  # Streamlit UI
experiments/                # deterministic benchmark runner
tests/                      # unit and integration tests
docs/                       # architecture, decisions, safety
```

## Milestones and definition of done

1. **Contracts and boundaries:** typed status, evidence, decision models; tests for unknown/ambiguous states.
2. **Persisted order service:** migrations, optimistic locking, idempotency, injected faults, integration tests.
3. **Execution + audit:** correlated traces, durable evidence, no duplicate writes under timeout.
4. **Operator experience:** dashboard for scenarios, observed state, reasons and manual escalation.
5. **Evaluation:** predeclared metrics (verified success, false success, duplicate side effects, cost, latency), seeded reproducibility, baselines and holdout.

Do not claim production safety without authentication, authorization, rate limiting, secrets handling, retention policy, load tests, observability and threat modeling.
