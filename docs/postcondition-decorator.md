# Minimal `@verified` API

A deterministic, synchronous postcondition guard for state-changing operations. No LLM, database, implicit retry, or agent framework is required.

```python
from rescue import verified, Status

orders = {'1234': {'address': 'Warsaw'}}

def get_order(order_id):
    return orders[order_id].copy()

@verified(
    read=lambda args: get_order(args['order_id']),
    postcondition=lambda state, args: state['address'] == args['address'],
)
def update_address(order_id: str, address: str):
    orders[order_id]['address'] = address

result = update_address('1234', 'Krakow')
assert result.status == Status.VERIFIED
```

Required parameters: `read(args)` obtains authoritative state; `postcondition(state, args)` checks the intended final state. `args` is a mapping of bound function arguments, including defaults. The optional `errors` tuple specifies ambiguous transport exceptions (default: `TimeoutError`, `ConnectionError`).

Return value: `VerificationResult(status, executed, reason)` where `status` is `VERIFIED`, `FAILED` or `UNKNOWN`. An already satisfied precondition skips the write. Otherwise the wrapped function runs **at most once**. The return value of the wrapped function is not returned; this API reports verification only.

`UNKNOWN` is never an instruction to retry. Unexpected exceptions propagate. The decorator does not guarantee exactly-once behavior across crashes, concurrent callers or intervening writes. Enforce durable idempotency keys, concurrency control and atomicity in the underlying service. A matching state alone does not prove which caller caused it.

Run: `python -m unittest tests.test_postcondition -v`.
