# AgentRescue

**Your agent says it succeeded. Verify the state.**

An early, dependency-free prototype of a reliability boundary for state-changing LLM tool calls. This is **not yet** a production service, an LLM agent, or a general recovery engine.

## Quickstart

Python 3.10+:

```bash
python demo.py
python -m unittest discover -s tests -v
```

## First vertical slice

A simulated order API exposes a `change_address` action. Fault injection supports: normal success, HTTP-like success without mutation (`silent_noop`), timeout after a committed write, and failure before a write. `AgentRescue` checks the postcondition independently of the tool's reported success. It returns `verified`, `failed`, or `unknown` and never blindly retries ambiguous writes.

## Safety semantics

- `verified`: desired state observed after the operation (not proof of causality).
- `failed`: postcondition false with a non-ambiguous response.
- `unknown`: outcome ambiguous; no automatic retry; manual review or reconciliation needed.
- Real integrations need authenticated reads, idempotency keys, concurrency control, durable execution records, authorization and explicit retry policies.

## Research direction

Compare vanilla execution, blind retry, reflection, and verification-based recovery under identical deterministic fault schedules. Report task success, false-success claims, duplicate side effects, cost, and latency. Pre-register definitions and test an independent holdout fault distribution.

Inspired by [PALADIN](https://<scrubbed-url-domain>/abs/2509.25238) and [AgentDebug](https://<scrubbed-url-domain>/abs/2509.25370). The approach is deliberately narrower than either paper.

## Roadmap

1. Replace simulated store with a FastAPI + SQLite order service and persisted audit log.
2. Add read failures, concurrent writes, idempotency keys, and reconciliation policies.
3. Implement a tool-call adapter and a tiny operator dashboard.
4. Build baselines, fault matrix, and reproducible experiment runner.

Private prototype. No production readiness claims.
