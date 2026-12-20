# AgentRescue

### Your agent says it succeeded. Did the world actually change?

![Four large colorful illustrated fruit mascots](docs/assets/fruit-characters.png)

**A small, deterministic demo of postcondition verification for AI-agent tool calls.** Built to illustrate one practical failure mode, not to claim production readiness or introduce another agent framework.

An API can return success without changing the underlying state. A timeout can also happen *after* a successful commit. AgentRescue checks the actual postcondition instead of trusting the tool response.

## The idea in 15 seconds

| Injected scenario | Naive interpretation | `@verified` |
|---|---|---|
| Normal write | Success | `VERIFIED` |
| HTTP success, no write | False success | `FAILED` |
| Timeout before write | Unclear | `UNKNOWN` |
| Timeout after commit | Often treated as failure | `VERIFIED` after read |

`VERIFIED` means the desired state was observed, **not** proof that this particular call caused it. `UNKNOWN` is not permission to retry.

## Minimal Python API

```python
from rescue import verified

@verified(
    read=lambda args: get_order(args['order_id']),
    postcondition=lambda state, args: state['address'] == args['address'],
    version=lambda state: state['version'],  # optional optimistic locking
)
def update_address(order_id, address, *, expected_version=None):
    # Backend must enforce expected_version atomically.
    return update_if_version(order_id, address, expected_version)

result = update_address('1234', 'Krakow')
print(result.status)  # VERIFIED, FAILED, or UNKNOWN
```

The decorator does not retry writes. Optimistic locking works only when the backend enforces an atomic version check. See [locking contract](docs/optimistic-locking.md) and [API details](docs/postcondition-decorator.md).

## Try the deterministic comparison

```bash
python -m pip install -e '.[test]'
python -m experiments.benchmark
python -m unittest discover -s tests -v
```

The benchmark compares **plain API**, **one retry**, and **`@verified`** under four synthetic fault scenarios. It reports declared vs actual success, false success, duplicate writes, call counts and local timing. Timing is illustrative only: this is an in-memory demo, not a real-world performance study. [Benchmark methodology](docs/benchmark.md).

<details><summary><strong>Optional: open the original Streamlit demo</strong></summary>

The larger dashboard remains in this repository as an optional visualization, but is not the main point of the project. Use only disposable local data.

Terminal 1:

```bash
python -m pip install -e '.[dashboard,test]'
AGENT_RESCUE_ENABLE_FAULTS=1 uvicorn rescue.api.app:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```bash
streamlit run dashboard/app.py --server.address 127.0.0.1
```

Choose a scenario under **Guarded execution**, use a new operation ID and a changed target address, then inspect **Scenario results** and **Audit trail**.

</details>

## Scope and limitations

- **Purpose:** a portfolio/LinkedIn demonstration of deterministic postcondition checks, not a published research result or production-ready package.
- **Verification:** unit, concurrency and HTTP integration-style tests are included; GitHub Actions runs the suite. A green run validates only the checks in that run.
- **No exactly-once guarantee:** matching state does not prove causality. Concurrent writes need atomic compare-and-swap; durable idempotency needs backend support.
- **No production validation:** no independent security audit, external replication, real LLM integration or representative production latency measurements are claimed. The demo API is unauthenticated and intended for localhost only.

## AI assistance and authorship

**Project ownership and direction:** AgentRescue is a project by **Bartłomiej Nawara**. The underlying idea, motivation, direction, key decisions and majority of the work are his.

**Use of AI:** Microsoft Copilot assisted with code implementation, tests, documentation, technical writing and README presentation. Some code and text were AI-generated or AI-assisted.

**Scope of verification:** automated checks cover selected behaviors, including state verification, faults, concurrency and API flows; controlled scenarios do not establish production reliability. Project direction and acceptance remain under the owner's control, but not every AI-assisted line is claimed to have documented manual review. There has been no independent security audit or production validation. Passing CI does not replace human review or testing in representative environments.

*Visual in this file was generated with Microsoft Copilot.*
