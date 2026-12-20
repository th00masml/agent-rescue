# Optional optimistic locking in `@verified`

```python
from rescue import verified, VersionConflict

@verified(
    read=lambda args: db.get_order(args['order_id']),
    postcondition=lambda state, args: state['address'] == args['address'],
    version=lambda state: state['version'],
)
def update_address(order_id, address, *, expected_version=None):
    # `db.update_if_version` MUST atomically compare expected_version and update.
    updated = db.update_if_version(order_id, expected_version, address)
    if not updated:
        raise VersionConflict()
```

The `version` parameter is optional. If provided, the decorated function must declare `expected_version`; the decorator supplies it from the initial authoritative read. A backend `VersionConflict` returns `UNKNOWN` after a final read and **never retries**. This status is deliberately conservative even if another writer reached the same target state.

The decorator does not implement compare-and-swap itself. The backing service must atomically enforce the version check (for example, `UPDATE ... WHERE id = ? AND version = ?` and check affected rows). Without that guarantee, passing a version argument does not prevent concurrent writes. The decorator cannot guarantee exactly-once or causal ownership of a final state.

Run `python -m unittest tests.test_optimistic_locking -v` and `python -m unittest discover -s tests -v`.
