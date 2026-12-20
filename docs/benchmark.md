# Deterministic fault benchmark

Run from the repository root:

```bash
python -m experiments.benchmark
python -m unittest tests.test_benchmark -v
```

This is a **synthetic, deterministic** four-scenario comparison of `plain`, `retry` (one retry on timeout), and `verified` (no retry). Every strategy starts with a fresh fake service. The scenarios are `normal`, `silent_noop`, `timeout_before`, and `timeout_after`. Output is JSON, one row per strategy/scenario.

Fields: `reported_success` is the strategy's declared success; `actual_success` is the final target state; `false_success` means success reported despite an unmet target; `duplicate_writes` counts commits beyond the first; `write_calls` and `read_calls` are API call counts. `elapsed_ns` is a local wall-clock measurement of each in-memory case and is **not** a meaningful production latency benchmark; compare call counts instead.

No external API, database, network, real LLM, concurrency or statistical sampling is used. The benchmark is a reproducible illustration of failure semantics, not evidence of production reliability or a measured improvement on real workloads. A matching final state does not establish which operation caused it.
