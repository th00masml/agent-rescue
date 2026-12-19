from rescue import AgentRescue, SimulatedOrders

for fault in (None, 'silent_noop', 'timeout_after_write', 'error_before_write'):
    api = SimulatedOrders()
    api.next_fault = fault
    result = AgentRescue(api).change_address('1234', 'Krakow')
    print(f'fault={fault!r} result={result.status.value} reason={result.reason} writes={api.writes}')
