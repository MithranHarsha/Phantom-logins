"""Is an attack happening? Each alarm learns from past days, then scores each new day.

Higher means more suspicious. Where to raise the alarm is set outside, so that all
methods can be compared at the same false-alarm rate. nan means the method declined.
"""

import numpy as np

from phantom_logins.methods import grouped, hs19, pros
from phantom_logins.observed import Observed, Window, require_days
from phantom_logins.layout import DEVICE_COLUMNS


class Alarm:
    def fit(self, history):
        require_days(history)
        self.learn(history)
        return self

    def score(self, day):
        require_days([day])
        return float(self.rate(day))

    def learn(self, history):
        pass


class AddressFailures(Alarm):
    """Most failures from any one IP address in the day."""

    def rate(self, day):
        return day.address_failures.max(initial=0)


class SiteFailureRate(Alarm):
    def rate(self, day):
        return day.failures.sum() / (day.failures.sum() + day.successes.sum())


class RelativeFailureRate(SiteFailureRate):
    """Today's failure rate against this site's own past average."""

    def learn(self, history):
        self.past = np.mean([super(RelativeFailureRate, self).rate(d) for d in history])

    def rate(self, day):
        return super().rate(day) / self.past


class Cusum(Alarm):
    """Javed and Paxson 2013, first stage only, without dropping single-source attacks."""

    def __init__(self, k=5.0):
        self.k = k

    def learn(self, history):
        self.mu = np.concatenate([d.events for d in history]).mean()
        self.s = 0.0

    def rate(self, day):
        c = np.cumsum(day.events - self.mu - self.k)
        s = np.maximum(self.s + c, c - np.minimum.accumulate(c))
        self.s = max(float(s[-1]), 0.0)
        return max(s.max(), 0.0)


class HS19Accounts(Alarm):
    settings = hs19.Settings(max_half_width=0.25)

    def learn(self, history):
        self.ranking = Window(
            sum(d.account_successes for d in history), sum(d.account_failures for d in history)
        )

    def rate(self, day):
        today = Window(day.account_successes, day.account_failures)
        return hs19.estimate(Observed(self.ranking, today), self.settings).ratio


class HS19Browsers(Alarm):
    """Browser groups with devices apart, the safest grouping in Stage 2."""

    settings = hs19.Settings(max_half_width=0.5)

    def rate(self, day):
        views = []
        for cols in DEVICE_COLUMNS:
            w = Window(day.successes[:, cols].sum(0), day.failures[:, cols].sum(0))
            views.append(Observed(w, w))
        return grouped.devices_apart([grouped.each_category(v, self.settings) for v in views], views)


class ProsShare(Alarm):
    """PROS attack-share floor. Using it as an alarm is our adaptation."""

    def learn(self, history):
        self.clean = pros.fit(sum(d.successes + d.failures for d in history))

    def rate(self, day):
        return pros.attack_ratio_bound(day.successes + day.failures, self.clean)


ALARMS = {
    "failures per address": AddressFailures,
    "site failure rate": SiteFailureRate,
    "failure rate against own past": RelativeFailureRate,
    "CUSUM, published step": Cusum,
    "CUSUM, small step": lambda: Cusum(k=0.5),
    "HS19, accounts": HS19Accounts,
    "HS19, browsers": HS19Browsers,
    "PROS": ProsShare,
}
