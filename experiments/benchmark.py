"""Deterministic synthetic fault benchmark. Run: python -m experiments.benchmark"""
import json
from dataclasses import asdict, dataclass
from time import perf_counter_ns
from rescue import Status, verified

SCENARIOS = ('normal', 'silent_noop', 'timeout_before', 'timeout_after')
STRATEGIES = ('plain', 'retry', 'verified')


class FakeService:
    def __init__(self, fault):
        self.fault = fault
        self.value = 0
        self.writes = 0
        self.calls = 0
        self.reads = 0

    def read(self):
        self.reads += 1
        return self.value

    def write(self, target):
        self.calls += 1
        if self.fault == 'timeout_before':
            raise TimeoutError('before commit')
        if self.fault != 'silent_noop':
            self.value = target
            self.writes += 1
        if self.fault == 'timeout_after':
            raise TimeoutError('after commit')
        return {'ok': True}


@dataclass(frozen=True)
class Row:
    strategy: str
    scenario: str
    reported_success: bool
    actual_success: bool
    false_success: bool
    duplicate_writes: int
    write_calls: int
    read_calls: int
    elapsed_ns: int


def run_case(strategy, scenario):
    if strategy not in STRATEGIES or scenario not in SCENARIOS:
        raise ValueError('unknown strategy or scenario')
    service = FakeService(scenario)
    start = perf_counter_ns()
    if strategy == 'verified':
        @verified(read=lambda args: service.read(),
                  postcondition=lambda state, args: state == args['target'])
        def write(target):
            return service.write(target)
        result = write(1)
        reported = result.status == Status.VERIFIED
    else:
        reported = False
        for _ in range(2 if strategy == 'retry' else 1):
            try:
                reported = bool(service.write(1)['ok'])
                break
            except TimeoutError:
                pass
    elapsed = perf_counter_ns() - start
    actual = service.value == 1
    return Row(strategy, scenario, reported, actual,
               reported and not actual, max(0, service.writes - 1),
               service.calls, service.reads, elapsed)


def run_benchmark():
    return [run_case(strategy, scenario) for strategy in STRATEGIES
            for scenario in SCENARIOS]


if __name__ == '__main__':
    print(json.dumps([asdict(row) for row in run_benchmark()], indent=2))
