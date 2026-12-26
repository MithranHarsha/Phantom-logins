import numpy as np
import pytest

from phantom_logins.sim.nulls import break_persistence, shuffle_failures
from phantom_logins.sim.simple import Config, simulate


def test_counts_add_up():
    s = simulate(Config(users=20_000, attack_ratio=0.25), 3)
    for w, t in ((s.observed.ranking, s.ranking_labels), (s.observed.estimation, s.estimation_labels)):
        assert np.array_equal(w.successes, t.legit_successes + t.attack_successes)
        assert np.array_equal(w.failures, t.legit_failures + t.attack_failures)


def test_settings_are_reproduced():
    s = simulate(Config(users=300_000, attack_ratio=0.25), 4)
    t = s.ranking_labels
    assert t.attack_ratio == pytest.approx(0.25, rel=0.01)
    assert t.failure_rate == pytest.approx(0.08, rel=0.02)
    assert t.legit_requests / 300_000 / 7 == pytest.approx(2, rel=0.01)
    guessed = (t.attack_failures + t.attack_successes) > 0
    # 80% targeted, each hit at least once with probability 1 - exp(-4.375)
    assert guessed.mean() == pytest.approx(0.8 * (1 - np.exp(-4.375)), abs=0.005)


def test_no_attack_means_no_attack():
    s = simulate(Config(users=10_000), 5)
    assert s.ranking_labels.attack_requests == s.estimation_labels.attack_requests == 0


def test_same_seed_same_site():
    a, b = (simulate(Config(users=5_000, attack_ratio=0.1), 6).observed for _ in range(2))
    assert np.array_equal(a.estimation.failures, b.estimation.failures)


def test_default_users_match_published_spread():
    # Hastings et al. 2024: mean 8%, best 10% at 0.4%, worst 10% over 20%.
    p = simulate(Config(users=300_000), 7).user_failure_rate
    assert p.mean() == pytest.approx(0.08, abs=0.002)
    assert np.quantile(p, 0.1) == pytest.approx(0.004, abs=0.002)
    assert np.quantile(p, 0.9) == pytest.approx(0.20, abs=0.02)


def test_shuffle_keeps_requests_and_totals_but_removes_differences():
    o = simulate(Config(users=50_000), 8).observed
    s = shuffle_failures(o, 9)
    for before, after in ((o.ranking, s.ranking), (o.estimation, s.estimation)):
        assert np.array_equal(before.successes + before.failures, after.successes + after.failures)
        assert before.failures.sum() == after.failures.sum()

    def link(x):
        return np.corrcoef(x.ranking.failures, x.estimation.failures)[0, 1]

    assert link(o) > 0.3
    assert abs(link(s)) < 0.02


def test_break_persistence_keeps_each_period_intact():
    o = simulate(Config(users=50_000), 8).observed
    b = break_persistence(o, 9)
    assert b.ranking is o.ranking
    assert np.array_equal(np.sort(b.estimation.failures), np.sort(o.estimation.failures))
    assert abs(np.corrcoef(b.ranking.failures, b.estimation.failures)[0, 1]) < 0.02
