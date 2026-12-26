"""Attempts to repair HS19. Ours, not from the paper.

Counts alone cannot work (sim/twins.py), so each one brings in something else.
"""

import numpy as np

from phantom_logins.methods import hs19
from phantom_logins.methods.alarms import Alarm
from phantom_logins.observed import Observed, Window, require_linked


def against_past(past, now):
    """The site's own past failure rate replaces the lowest group's. Sees only what changed."""
    require_linked(past, now)
    c = past.failures.sum() / past.successes.sum()
    return float(hs19.attack_ratio(now.failures.sum(), now.successes.sum(), c))


def as_ratio(attack, window):
    return float(attack / (window.successes.sum() + window.failures.sum() - attack))


def unresolved(now):
    """Count every unresolved failure as an attack. High by however often real users give up."""
    require_linked(now)
    return as_ratio(now.unresolved.sum(), now)


def unresolved_hs19(ranking, now, settings=hs19.Settings(), seed=0):
    """HS19 on unresolved failures only: the lowest group shows how often real users give up."""
    require_linked(ranking, now)
    data = Observed(Window(ranking.successes, ranking.unresolved), Window(now.successes, now.unresolved))
    c = hs19.estimate(data, settings, seed).c_hat
    return as_ratio(now.unresolved.sum() - c * now.successes.sum(), now)


def unresolved_against_past(past, now):
    """Unresolved failures beyond the site's own past rate. Sees only what changed."""
    require_linked(past, now)
    c = past.unresolved.sum() / past.successes.sum()
    return as_ratio(now.unresolved.sum() - c * now.successes.sum(), now)


class UnresolvedRate(Alarm):
    """Unresolved failures as a share of the day's requests."""

    def rate(self, day):
        return day.unresolved / (day.successes.sum() + day.failures.sum())


class RelativeUnresolvedRate(UnresolvedRate):
    def learn(self, history):
        self.past = np.mean([super(RelativeUnresolvedRate, self).rate(d) for d in history])

    def rate(self, day):
        return super().rate(day) / self.past


REPAIR_ALARMS = {
    "unresolved failures": UnresolvedRate,
    "unresolved failures against own past": RelativeUnresolvedRate,
}
