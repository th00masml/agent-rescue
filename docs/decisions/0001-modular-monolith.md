# ADR 0001: Modular monolith for the first vertical slice

**Status:** Accepted for MVP

## Context

The central research question concerns whether independent verification and risk-aware recovery improve reliability. Microservices, queues and Kubernetes would obscure that question and expand the failure surface.

## Decision

Use one Python codebase with explicit domain boundaries. Start with FastAPI + SQLite for the order simulation and API, Streamlit as a separate thin UI process, and pure Python verification/recovery functions. Keep the existing dependency-free reference implementation operational while migrating behavior behind tests.

## Consequences

- Fast local iteration, deterministic fault injection, simpler debugging.
- SQLite is a demo persistence choice, not a claim about deployment scale.
- Domain contracts must not depend on FastAPI, Streamlit or a particular LLM provider.
- An LLM adapter is optional for the initial correctness experiments.

## Revisit when

Concurrent load, real integrations or independent deployment requirements are measured and justify a different architecture.
