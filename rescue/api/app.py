"""Local demonstration API. No authentication: bind to loopback only."""
import os
from functools import lru_cache
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from rescue.order_service import OrderStore, IdempotencyConflict

app = FastAPI(title='AgentRescue Demo API', version='0.1.0')


class UpdateAddress(BaseModel):
    address: str = Field(min_length=1, max_length=300)
    expected_version: int = Field(ge=1)
    operation_id: str = Field(min_length=1, max_length=128)


@lru_cache(maxsize=1)
def get_store():
    return OrderStore(os.environ.get('AGENT_RESCUE_DB', 'agent_rescue.sqlite3'))


@app.get('/health')
def health():
    return {'status': 'ok'}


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
