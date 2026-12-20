# Minimal deterministic postcondition decorator

This is a small reusable alternative to adding another interactive lab. `rescue.postcondition.verify_postcondition` wraps a synchronous state-changing function with two authoritative reads and a deterministic predicate. It does not use an LLM.

```python
from rescue.postcondition import verify_postcondition

orders = {'1234': 'Warsaw'}

def read_order(order_id, new_address):
    return orders[order_id]

@verify_postcondition(read_order, lambda observed: observed == 'Krakow')
def change_address(order_id, new_address):
    orders[order_id] = new_address

result = change_address('1234', 'Krakow')
assert result.verdict.value == 'verified'
```

For dynamic targets, build the decorator with a predicate bound to the intended target (for example via a factory); the example deliberately fixes one target to keep the contract obvious.

## Outcomes

- `VERIFIED`: authoritative state satisfies the predicate, whether before execution or after one attempted write.
- `FAILED`: write returned normally but the authoritative postcondition is false.
- `UNKNOWN`: read unavailable or write raised a configured ambiguous transport exception and the postcondition was not confirmed.

No automatic retry is attempted. Unexpected exceptions propagate. The caller must not treat `UNKNOWN` as a safe-to-retry signal.

## What it does not guarantee

This decorator does **not** provide exactly-once execution or durable idempotency across concurrent processes, crashes, or repeated calls after intervening state changes. For production use, the backend must enforce idempotency keys, atomic constraints/transactions and concurrency control. The predicate must be authoritative and operation-specific; checking a coincidentally matching field is not proof that this particular operation committed. A verified final state is not an audit record of causal execution.

Run focused tests with `python -m unittest tests.test_postcondition -v` or the full suite with `python -m unittest discover -s tests -v`.
