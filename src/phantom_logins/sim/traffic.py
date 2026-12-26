"""IP ranges, browsers and the attacker, shared by both simulators."""

from dataclasses import dataclass

import numpy as np

from phantom_logins.observed import Window

DESKTOP, MOBILE = 0, 1
HOME_RANGES, CARRIERS = 2000, 50
DESKTOP_BROWSERS, MOBILE_BROWSERS = 25, 15
IPS = HOME_RANGES + CARRIERS
BROWSERS = DESKTOP_BROWSERS + MOBILE_BROWSERS


@dataclass(frozen=True)
class Attacker:
    ratio: float = 0.0  # attack requests per legitimate request
    targeted_share: float = 0.8
    success: float = 0.001
    ip_share: float = 0.5  # share of IP ranges it can send from
    browsers: int | None = 5  # how many browser versions it claims; None copies real users

    def __post_init__(self):
        if self.ratio < 0 or not 0 < self.targeted_share <= 1 or not 0 < self.ip_share <= 1:
            raise ValueError("attack settings out of range")


def _popularity(n):
    w = 1 / (np.arange(n) + 5.0)
    return w / w.sum()


@dataclass(frozen=True)
class Features:
    """Where each user connects from, as [device, user] arrays."""

    ip: np.ndarray
    browser: np.ndarray


def assign_features(users, rng, managed=None):
    """Features are unrelated to how often a user fails, except through the device.

    managed: optional mask of users who all sit in their own small set of IP ranges.
    """
    home = rng.choice(HOME_RANGES, users, p=_popularity(HOME_RANGES))
    if managed is not None:
        offices = HOME_RANGES // 10
        home = np.where(managed, home % offices, offices + home % (HOME_RANGES - offices))
    carrier = HOME_RANGES + rng.choice(CARRIERS, users, p=_popularity(CARRIERS))
    desktop = rng.choice(DESKTOP_BROWSERS, users, p=_popularity(DESKTOP_BROWSERS))
    mobile = DESKTOP_BROWSERS + rng.choice(MOBILE_BROWSERS, users, p=_popularity(MOBILE_BROWSERS))
    return Features(np.stack([home, carrier]), np.stack([desktop, mobile]))


def attack_profile(attacker, features, rng):
    """Probability of each IP range and browser for an attack request."""
    ip = np.bincount(features.ip.ravel(), minlength=IPS).astype(float)
    if attacker.ip_share < 1:
        ip = (rng.random(IPS) < attacker.ip_share).astype(float)
    browser = np.bincount(features.browser.ravel(), minlength=BROWSERS).astype(float)
    if attacker.browsers is not None:
        browser = np.zeros(BROWSERS)
        browser[rng.choice(BROWSERS, attacker.browsers, replace=False)] = 1
    return ip / ip.sum(), browser / browser.sum()


def build_views(successes, failures, hits, misses, features, profile, rng):
    """Observed counts by account, IP range and browser.

    successes, failures: legitimate, [device, user]. hits, misses: attack, [user].
    """
    ip_p, browser_p = profile
    mobile_share = browser_p[DESKTOP_BROWSERS:].sum()

    def by(ids, size, legit, attack, p):
        count = np.bincount(ids.ravel(), weights=legit.ravel(), minlength=size)
        return count.astype(np.int64) + rng.multinomial(int(attack.sum()), p)

    hits_mobile, misses_mobile = rng.binomial(hits, mobile_share), rng.binomial(misses, mobile_share)
    browser = Window(
        by(features.browser, BROWSERS, successes, hits, browser_p),
        by(features.browser, BROWSERS, failures, misses, browser_p),
    )
    cut = DESKTOP_BROWSERS
    return {
        "account": Window(successes.sum(0) + hits, failures.sum(0) + misses),
        "ip": Window(
            by(features.ip, IPS, successes, hits, ip_p),
            by(features.ip, IPS, failures, misses, ip_p),
        ),
        "browser": browser,
        "account_desktop": Window(
            successes[DESKTOP] + hits - hits_mobile, failures[DESKTOP] + misses - misses_mobile
        ),
        "account_mobile": Window(successes[MOBILE] + hits_mobile, failures[MOBILE] + misses_mobile),
        "browser_desktop": Window(browser.successes[:cut], browser.failures[:cut]),
        "browser_mobile": Window(browser.successes[cut:], browser.failures[cut:]),
    }
