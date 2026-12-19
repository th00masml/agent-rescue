"""Local demonstration API. No authentication: bind to loopback only."""
import os
from functools import lru_cache
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from rescue.order_service import OrderStore, IdempotencyConflict
from rescue.audit import AuditJournal
from rescue.execution import ExecutionEngine
from rescue.recovery import RecoveryEngine
from rescue.api.faults import FaultScenario, FaultInjectedStore

app = FastAPI(title='AgentRescue Demo API', version='0.1.0')


class UpdateAddress(BaseModel):
    address: str = Field(min_length=1, max_length=300)
    expected_version: int = Field(ge=1)
    operation_id: str = Field(min_length=1, max_length=128)


class GuardedAddress(BaseModel):
    address: str = Field(min_length=1, max_length=300)
    operation_id: str = Field(min_length=1, max_length=128)


class FaultAddress(GuardedAddress):
    scenario: FaultScenario


class ReconcileAddress(GuardedAddress):
    expected_version: int | None = Field(default=None, ge=1)


@lru_cache(maxsize=1)
def get_store():
    return OrderStore(os.environ.get('AGENT_RESCUE_DB', 'agent_rescue.sqlite3'))


@lru_cache(maxsize=1)
def get_journal():
    return AuditJournal(os.environ.get('AGENT_RESCUE_DB', 'agent_rescue.sqlite3'))


@app.get('/health')
def health():
    return {'status': 'ok', 'fault_demo_enabled': os.environ.get('AGENT_RESCUE_ENABLE_FAULTS') == '1'}


@app.get('/orders/{order_id}')
def read_order(order_id: str):
    order = get_store().read(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail='order not found')
    return order


@app.post('/orders/{order_id}/address')
def change_address(order_id: str, request: UpdateAddress):
    try:
        result = get_store().update(order_id, request.address, request.expected_version, request.operation_id)
    except IdempotencyConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if result['status'] == 'not_found':
        raise HTTPException(status_code=404, detail='order not found')
    if result['status'] == 'conflict':
        raise HTTPException(status_code=409, detail='stale version')
    return result


def serialize_execution(result):
    return {'operation_id': result.operation_id, 'outcome': result.outcome.value, 'recovery': result.recovery.value, 'reason': result.reason, 'observed_version': result.observed_version}


@app.post('/guarded/orders/{order_id}/address')
def guarded_change(order_id: str, request: GuardedAddress):
    result = ExecutionEngine(get_store(), get_journal()).change_address(order_id, request.address, request.operation_id)
    return serialize_execution(result)


@app.post('/demo/orders/{order_id}/address')
def fault_demo(order_id: str, request: FaultAddress):
    if os.environ.get('AGENT_RESCUE_ENABLE_FAULTS') != '1':
        raise HTTPException(status_code=404, detail='fault demo disabled')
    store = FaultInjectedStore(get_store(), request.scenario)
    result = ExecutionEngine(store, get_journal()).change_address(order_id, request.address, request.operation_id)
    return {'scenario': request.scenario.value, **serialize_execution(result)}


@app.post('/recovery/orders/{order_id}/address')
def reconcile(order_id: str, request: ReconcileAddress):
    report = RecoveryEngine(get_store(), get_journal()).reconcile_address(order_id, request.address, request.operation_id, expected_version=request.expected_version)
    return {'operation_id': report.operation_id, 'state': report.state.value, 'outcome': report.outcome.value, 'next_action': report.next_action.value, 'reason': report.reason, 'reads': report.reads, 'observed_version': report.observed_version}


@app.get('/operations/{operation_id}/events')
def operation_events(operation_id: str):
    return {'operation_id': operation_id, 'events': get_journal().list_events(operation_id)}
