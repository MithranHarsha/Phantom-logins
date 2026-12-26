"""Every method must first pass a case it should handle."""

import copy

import numpy as np
import pytest

from phantom_logins.methods import hs19, pros, request_odds
from phantom_logins.methods.alarms import ALARMS, Cusum
from phantom_logins.observed import Day
from phantom_logins.score.ranking import summarise
from phantom_logins.sim import twins
from phantom_logins.sim.stream import Attack, Stream, StreamConfig


@pytest.fixture(scope="module")
def stream():
    return Stream(StreamConfig(days=16), 1)


# --- twins

def test_twin_rates_by_hand():
    # p=0.28, q=0.1: own rate 0.72/0.9 = 0.8, attack 0.18/0.9 = 0.2.
    own, attack = twins.twin_rates(0.28, 0.1)
    assert (own, attack) == (pytest.approx(0.8), pytest.approx(0.2))
    assert own * 0.9 == pytest.approx(0.72)  # same successes
    assert own * 0.1 + attack == pytest.approx(0.28)  # same failures


def test_twins_have_the_same_counts_but_different_truth():
    p = 0.02 + 0.98 * np.random.default_rng(0).beta(0.5, 7.5, 300_000)
    a = twins.simulate(p, p, 2, (7, 7), 1)
    b = twins.simulate(p, np.full_like(p, 0.02), 2, (7, 7), 2)
    assert a.estimation_labels.attack_ratio == 0
    assert b.estimation_labels.attack_ratio == pytest.approx((p.mean() - 0.02) / (1 - p.mean()), rel=0.02)
    for x, y in ((a.observed.estimation, b.observed.estimation), (a.observed.ranking, b.observed.ranking)):
        for f in ("successes", "failures"):
            u, v = getattr(x, f), getattr(y, f)
            assert u.mean() == pytest.approx(v.mean(), rel=0.01)
            assert u.var() == pytest.approx(v.var(), rel=0.03)


def test_twin_needs_q_below_p():
    with pytest.raises(ValueError):
        twins.twin_rates(0.05, 0.06)


# --- daily traffic

def test_day_counts_agree(stream):
    d, attacks = stream.observe(3, Attack(0.25))
    assert d.failures.sum() == d.account_failures.sum() == d.address_failures.sum()
    assert d.successes.sum() == d.account_successes.sum()
    total = d.failures.sum() + d.successes.sum()
    assert d.events.size == total // 100
    assert attacks.sum() == pytest.approx(0.25 * stream.daily_requests, rel=0.05)
    quiet, none = stream.observe(3)
    assert none.sum() == 0
    assert total - quiet.failures.sum() - quiet.successes.sum() == attacks.sum()


def test_alarms_reject_anything_but_days(stream):
    for make in ALARMS.values():
        with pytest.raises(TypeError):
            make().fit([stream.observe(0)])


# --- each alarm on a case it should handle

@pytest.mark.parametrize("name", list(ALARMS))
def test_alarm_rises_for_a_large_attack(stream, name):
    # Per-address counting is meant for few sources; the rest for a large spread-out attack.
    attack = Attack(0.25, addresses=5) if name == "failures per address" else Attack(0.25)
    alarm = ALARMS[name]().fit([stream.observe(i)[0] for i in range(14)])
    quiet = copy.deepcopy(alarm).score(stream.observe(14)[0])
    loud = copy.deepcopy(alarm).score(stream.observe(14, attack)[0])
    assert loud > 1.5 * max(quiet, 0.01)


def test_cusum_by_hand():
    def day(events):
        z = np.zeros((1, 1))
        return Day(np.array(events), np.array([0]), z, z, z, z)

    alarm = Cusum(k=1).fit([day([5, 5])])  # mean 5, so each event adds failures - 6
    # 10,4,9 -> 4, 2, 5
    assert alarm.score(day([10, 4, 9])) == 5
    # carries over: 5-6=-1 -> 4, then 0 -> max(4-6,0)=0
    assert alarm.score(day([5, 0])) == 4
    assert alarm.s == 0


# --- PROS

def test_divergence_by_hand():
    assert pros.divergence(np.array([1, 3]), np.array([10, 30])) == pytest.approx(0)
    assert pros.divergence(np.array([1, 0]), np.array([0, 1])) == pytest.approx(np.log(2))


def expected_table(ratio, bad_regions, bad_browsers):
    region, browser = np.arange(1, 26) / 325, np.r_[np.full(25, 0.7 / 25), np.full(15, 0.3 / 15)]
    legit = 1e6 * np.outer(region, browser)
    p = np.zeros_like(legit)
    p[np.ix_(bad_regions, bad_browsers)] = 1
    return legit, 1e6 * ratio * p / p.sum()


def test_pros_finds_clean_shape_and_never_overstates():
    legit, attack = expected_table(0.25, range(5), [0, 1, 26])
    seen = legit + attack
    clean = pros.fit(seen, 1e-6)
    for cols, p0 in zip(pros.DEVICE_COLUMNS, clean):
        assert np.allclose(p0, legit[:, cols] / legit[:, cols].sum())
    assert 0.15 < pros.attack_ratio_bound(seen, clean) <= 0.25
    auc, _ = summarise(pros.odds(seen, clean), attack, legit)
    assert auc > 0.95


def test_pros_reports_nothing_on_a_clean_table():
    legit, _ = expected_table(0, range(5), [0])
    assert pros.attack_ratio_bound(legit, pros.fit(legit, 1e-6)) == pytest.approx(0, abs=1e-9)


# --- HS19 per-request odds

def test_hs19_odds_match_the_truth_when_assumptions_hold():
    legit, attack = expected_table(0.25, range(5), [0, 1, 26])
    got = request_odds.odds(legit * 0.95, legit * 0.05 + attack)
    hit = attack > 0
    assert np.allclose(got[hit], attack[hit] / legit[hit])
    assert np.allclose(got[~hit], 0, atol=1e-6)


# --- ranking score

def test_ranking_score_by_hand():
    # Attack above all legit: AUC 1. All tied: AUC 0.5 and 1% caught at 1% false alarms.
    assert summarise([2, 1], [5, 0], [0, 5]) == (1.0, 1.0)
    assert summarise([1, 1], [5, 0], [0, 5]) == (pytest.approx(0.5), pytest.approx(0.01))
