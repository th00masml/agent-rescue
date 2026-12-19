# AgentRescue Streamlit dashboard

From the repository root, install and start the local API (terminal 1):

```bash
python -m pip install -e '.[dashboard,test]'
AGENT_RESCUE_ENABLE_FAULTS=1 uvicorn rescue.api.app:app --host 127.0.0.1 --port 8000
```

On Windows PowerShell, set `$env:AGENT_RESCUE_ENABLE_FAULTS='1'` before running uvicorn.

Start Streamlit in terminal 2:

```bash
streamlit run dashboard/app.py --server.address 127.0.0.1
```

In **Guarded execution**, select normal, silent no-op, timeout before write or timeout after write. Each invocation uses the chosen scenario for a single request; the scenario is not stored globally. Select a fresh operation ID and a target address different from the current order address for meaningful comparisons. Inspect the outcome and the Audit trail. **Read-only recovery** can reconcile without repeating a write.

Fault injection is **off by default** and requires `AGENT_RESCUE_ENABLE_FAULTS=1` on the API. This is a deliberately unauthenticated local demo. Keep both processes bound to `127.0.0.1`, use disposable data, and never enable fault injection against real systems.
