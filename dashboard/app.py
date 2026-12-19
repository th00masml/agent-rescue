"""Thin Streamlit operator UI for the local AgentRescue API."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from uuid import uuid4
import pandas as pd
import streamlit as st
from dashboard.metrics import summarize

API_URL = os.getenv('AGENT_RESCUE_API', 'http://<scrubbed-url-domain>').rstrip('/')
SCENARIOS = {
    'Normal operation': 'normal',
    'HTTP success, no write': 'silent_noop',
    'Timeout before write': 'timeout_before_write',
    'Timeout after committed write': 'timeout_after_write',
}


def api(method, path, payload=None):
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    request = Request(API_URL + path, data=data, method=method,
                      headers={'Content-Type': 'application/json'} if data is not None else {})
    try:
        with urlopen(request, timeout=8) as response:
            return response.status, json.loads(response.read().decode('utf-8'))
    except HTTPError as exc:
        try:
            body = json.loads(exc.read().decode('utf-8'))
        except (ValueError, UnicodeError):
            body = {'detail': 'HTTP request failed'}
        return exc.code, body
    except (URLError, TimeoutError, OSError) as exc:
        return 0, {'detail': f'API unavailable: {type(exc).__name__}'}
    except (ValueError, UnicodeError):
        return 0, {'detail': 'Invalid JSON response from API'}


st.set_page_config(page_title='AgentRescue', page_icon='🛡️', layout='wide')
st.title('AgentRescue | Operator Console')
st.caption('Local demonstration only. No authentication. Do not expose to the internet.')
status, health = api('GET', '/health')
if status != 200:
    st.error(f'API offline: {health.get("detail", "unknown error")}. Start FastAPI on {API_URL}.')
    st.stop()

with st.sidebar:
    st.success('API connected')
    order_id = st.text_input('Order ID', '1234').strip()
    if not order_id:
        st.warning('Enter an order ID')
        st.stop()
    order_path = quote(order_id, safe='')
    if st.button('Refresh order'):
        st.rerun()

status, order = api('GET', f'/orders/{order_path}')
if status == 200:
    a, b, c = st.columns(3)
    a.metric('Order', order['id'])
    b.metric('Address', order['address'])
    c.metric('Version', order['version'])
else:
    st.warning(f'Order unavailable: {order.get("detail", "unknown")}')

if 'operation_id' not in st.session_state:
    st.session_state.operation_id = str(uuid4())
if 'scenario_results' not in st.session_state:
    st.session_state.scenario_results = []

tab_execute, tab_results, tab_recovery, tab_audit = st.tabs(['Guarded execution', 'Scenario results', 'Read-only recovery', 'Audit trail'])
with tab_execute:
    st.subheader('Run a guarded tool call')
    faults_enabled = bool(health.get('fault_demo_enabled', False))
    if faults_enabled:
        st.warning('Fault injection is enabled. Scenarios affect the local demo database only.')
    else:
        st.info('Fault injection is disabled. Set AGENT_RESCUE_ENABLE_FAULTS=1 on the API process to enable the selector.')
    with st.form('execute'):
        scenario_label = st.selectbox('Failure scenario', list(SCENARIOS), disabled=not faults_enabled)
        target = st.text_input('Target address', 'Krakow')
        operation_id = st.text_input('Operation ID (keep for replay)', key='operation_id')
        submitted = st.form_submit_button('Execute scenario', type='primary')
    if submitted:
        if not target.strip() or not operation_id.strip():
            st.error('Address and operation ID are required.')
        else:
            payload = {'address': target, 'operation_id': operation_id}
            if faults_enabled:
                payload['scenario'] = SCENARIOS[scenario_label]
                path = f'/demo/orders/{order_path}/address'
            else:
                path = f'/guarded/orders/{order_path}/address'
            code, result = api('POST', path, payload)
            if code == 200:
                st.success(f'Outcome: {result["outcome"].upper()} | Recommended action: {result["recovery"]}')
                st.json(result)
                scenario = SCENARIOS[scenario_label] if faults_enabled else 'normal'
                st.session_state.scenario_results.append({'scenario': scenario, 'outcome': result['outcome'], 'operation_id': operation_id})
                st.caption('Inspect Scenario results and Audit trail for this operation.')
            else:
                st.error(f'Execution failed ({code}): {result.get("detail", "unknown")}')
    if st.button('Generate new operation ID'):
        st.session_state.operation_id = str(uuid4())
        st.rerun()

with tab_results:
    st.subheader('Observed outcomes by failure scenario')
    st.caption('Counts from successful API responses in this browser session only. Not benchmark statistics or historical audit totals.')
    rows = summarize(st.session_state.scenario_results)
    if not rows:
        st.info('No observed scenario runs yet. Execute a scenario to populate the chart.')
    else:
        frame = pd.DataFrame(rows).set_index('scenario')
        st.bar_chart(frame[['verified', 'failed', 'unknown']], stack=True)
        st.dataframe(frame, use_container_width=True)
        st.metric('Recorded runs', len(st.session_state.scenario_results))
        if st.button('Clear session chart'):
            st.session_state.scenario_results = []
            st.rerun()

with tab_recovery:
    st.subheader('Reconcile without repeating the write')
    with st.form('recovery'):
        recovery_id = st.text_input('Operation ID', value=st.session_state.operation_id)
        recovery_target = st.text_input('Expected address', 'Krakow')
        expected_version = st.number_input('Original version (0 = unknown)', min_value=0, step=1, value=0)
        reconcile = st.form_submit_button('Check authoritative state')
    if reconcile:
        if not recovery_id.strip() or not recovery_target.strip():
            st.error('Operation ID and expected address are required.')
        else:
            payload = {'operation_id': recovery_id, 'address': recovery_target}
            if expected_version:
                payload['expected_version'] = int(expected_version)
            code, result = api('POST', f'/recovery/orders/{order_path}/address', payload)
            if code == 200:
                st.write(f'**{result["state"].upper()}**: {result["reason"]}')
                st.json(result)
            else:
                st.error(f'Reconciliation failed ({code}): {result.get("detail", "unknown")}')

with tab_audit:
    st.subheader('Execution timeline')
    audit_id = st.text_input('Operation ID to inspect', value=st.session_state.operation_id)
    if st.button('Load events'):
        if not audit_id.strip():
            st.error('Operation ID is required.')
        else:
            code, result = api('GET', f'/operations/{quote(audit_id, safe="")}/events')
            if code == 200:
                events = result.get('events', [])
                if events:
                    for event in events:
                        with st.expander(f'{event["recorded_at"]} | {event["event_type"]}'):
                            st.json(event['details'])
                else:
                    st.info('No events found for this operation.')
            else:
                st.error(f'Audit request failed ({code}): {result.get("detail", "unknown")}')
