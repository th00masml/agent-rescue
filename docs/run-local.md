# Run the local API

Python 3.10+ recommended. From the repository root:

```bash
python -m pip install -e '.[test]'
python -m unittest discover -s tests -v
uvicorn rescue.api.app:app --host 127.0.0.1 --port 8000
```

Open `/docs` on the local server to inspect the interactive API. `GET /orders/1234` reads the seeded order; `POST /orders/1234/address` takes JSON containing `address`, `expected_version`, `operation_id`. Repeating the same operation ID and payload returns the stored result without a second write. This is a local unauthenticated demo: **do not expose the API to the internet**.

`AGENT_RESCUE_DB` controls the SQLite file path. The legacy `python demo.py` still demonstrates in-memory faults; the persistent API is not yet connected to a fault-injection runner or a dashboard.
