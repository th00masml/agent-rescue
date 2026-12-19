"""Pure aggregation for dashboard session results (no synthetic observations)."""
from collections import Counter

OUTCOMES = ('verified', 'failed', 'unknown')
SCENARIOS = ('normal', 'silent_noop', 'timeout_before_write', 'timeout_after_write')


def summarize(results):
    """Return chart rows with only observed scenario/outcome combinations."""
    counts = Counter()
    for item in results:
        scenario = item.get('scenario')
        outcome = item.get('outcome')
        if scenario in SCENARIOS and outcome in OUTCOMES:
            counts[(scenario, outcome)] += 1
    return [{'scenario': scenario, **{outcome: counts[(scenario, outcome)] for outcome in OUTCOMES}}
            for scenario in SCENARIOS if any(counts[(scenario, outcome)] for outcome in OUTCOMES)]
