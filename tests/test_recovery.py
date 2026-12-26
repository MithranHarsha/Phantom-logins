"""The gate: HS19 must recover the truth where its assumptions hold and data is ample.

Identical users satisfy A2, 0.1% attack success satisfies A1, a fifth of accounts are
never attacked, and 28 days of ranking is enough to find them.
"""

import numpy as np
import pytest

from phantom_logins.methods import hs19, oracle
from phantom_logins.score.phantom import phantom_ratio, predicted_lowest_rate
from phantom_logins.sim.simple import Config, simulate


@pytest.mark.parametrize("true", [0.25, 0.5])
def test_recovers_truth_when_assumptions_hold(true):
    config = Config(users=1_000_000, concentration=None, ranking_days=28, attack_ratio=true)
    errors = []
    for seed in range(3):
        s = simulate(config, seed)
        errors.append(hs19.estimate(s.observed, seed=seed).ratio - s.estimation_labels.attack_ratio)
    assert abs(np.mean(errors)) < 0.01


def test_reports_almost_nothing_for_identical_users_without_attack():
    s = simulate(Config(users=1_000_000, concentration=None), 1)
    assert 0 <= hs19.estimate(s.observed).ratio < 0.005


@pytest.mark.parametrize("true", [0.0, 0.05, 0.25])
def test_oracle_recovers_truth_even_with_realistic_users(true):
    s = simulate(Config(users=1_000_000, attack_ratio=true), 2)
    got = oracle.estimate(s.observed, s.estimation_labels.failure_rate)
    assert got == pytest.approx(s.estimation_labels.attack_ratio, abs=0.002)


def test_theory_matches_simulated_lowest_group():
    s = simulate(Config(users=1_000_000), 3)
    e = hs19.estimate(s.observed)
    p_min = predicted_lowest_rate(0.08, 8.0, 14)
    assert e.c_hat / (1 + e.c_hat) == pytest.approx(p_min, abs=0.002)
    assert e.ratio == pytest.approx(phantom_ratio(0.08, p_min), abs=0.004)


def test_theory_declines_where_it_does_not_apply():
    # Nearly everyone fails at least once, so the lowest group is not all-clean.
    assert np.isnan(predicted_lowest_rate(0.5, 200, 56))
