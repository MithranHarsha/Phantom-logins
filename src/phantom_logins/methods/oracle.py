"""HS19 equation 7 given the true legitimate failure rate. A benchmark, not a method.

The rate is passed in as one number by the scoring code. Nothing else true is visible.
"""

from phantom_logins.methods.hs19 import attack_ratio
from phantom_logins.observed import Observed, require_observed


def estimate(data: Observed, true_failure_rate: float) -> float:
    require_observed(data)
    if not 0 <= true_failure_rate < 1:
        raise ValueError("failure rate must be in [0, 1)")
    c = true_failure_rate / (1 - true_failure_rate)
    e = data.estimation
    return float(attack_ratio(e.failures.sum(), e.successes.sum(), c))
