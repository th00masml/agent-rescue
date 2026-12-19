# Streamlit operator console

Run the API and UI in separate terminals from the repository root:

```bash
python -m pip install -e '.[dashboard]'
uvicorn rescue.api.app:app --host 127.0.0.1 --port 8000
```

```bash
streamlit run dashboard/app.py --server.address 127.0.0.1
```

Optional `AGENT_RESCUE_API` sets the base API URL (default `<scrubbed-url-domain>).

Tabs:
- **Guarded execution**: run a local order-address mutation, view verification outcome and suggested recovery.
- **Read-only recovery**: inspect authoritative state without reissuing a write.
- **Audit trail**: inspect recorded events by operation ID.

This UI makes real writes to the local demonstration database, not a fake preview. It does not provide fault injection, login, access controls, or safe deployment beyond localhost. The recovery button only reads state. Do not expose either process publicly.
