import numpy as np
import pytest

from phantom_logins.score.persistence import shared_variance


def periods(first, second, seed):
    rng = np.random.default_rng(seed)
    Na, Nb = rng.poisson(4, (2, first.size))
    return rng.binomial(Na, first), Na, rng.binomial(Nb, second), Nb


def test_recovers_lasting_variance():
    p = np.random.default_rng(0).beta(0.8, 9.2, 300_000)
    estimate, low, high = shared_variance(*periods(p, p, 1), resamples=100)
    assert estimate == pytest.approx(p.var(), rel=0.05)
    assert low < p.var() < high


def test_zero_when_differences_do_not_last():
    rng = np.random.default_rng(2)
    p = rng.beta(0.8, 9.2, 300_000)
    estimate, low, high = shared_variance(*periods(p, rng.permutation(p), 3), resamples=100)
    assert low < 0 < high
    assert abs(estimate) < 0.03 * p.var()


def test_half_when_half_the_users_change():
    rng = np.random.default_rng(4)
    p = rng.beta(0.8, 9.2, 400_000)
    q = np.where(rng.random(p.size) < 0.5, rng.permutation(p), p)
    assert shared_variance(*periods(p, q, 5))[0] == pytest.approx(p.var() / 2, rel=0.08)
