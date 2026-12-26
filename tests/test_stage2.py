import numpy as np
import pytest

from phantom_logins.methods import grouped, hs19
from phantom_logins.observed import Observed, Window
from phantom_logins.score.phantom import phantom_ratio, predicted_lowest_rate
from phantom_logins.sim import behavioural as b
from phantom_logins.sim import simple
from phantom_logins.sim.traffic import Attacker


def window(s, f):
    return Window(np.array(s), np.array(f))


@pytest.fixture(scope="module")
def site_b():
    return b.simulate(b.Config(users=50_000, attacker=Attacker(ratio=0.25)), 1)


def test_browser_estimate_by_hand():
    # c = 1/9 from the first browser. 27000 successes imply 3000 legitimate failures;
    # 9000 seen, so 6000 attacks against 30000 legitimate requests.
    w = window([9000] * 3, [1000, 3000, 5000])
    e = grouped.each_category(Observed(w, w))
    assert (e.lowest_group, e.ratio) == (0, pytest.approx(0.2))


def test_tiny_category_with_no_failures_is_not_trusted():
    w = window([5, 9000, 9000], [0, 1000, 1000])
    assert grouped.each_category(Observed(w, w)).lowest_group == 1


def test_devices_apart_by_hand():
    # Desktop: c=1/9, 1800 successes, 300 failures: 100 attacks, 2000 legitimate.
    # Mobile:  c=1/4, 800 successes, 300 failures: 100 attacks, 1000 legitimate.
    views = [Observed(w, w) for w in (window([1800], [300]), window([800], [300]))]
    est = [hs19.Estimate(0, c, 0, None, 0, None, None) for c in (1 / 9, 1 / 4)]
    assert grouped.devices_apart(est, views) == pytest.approx(200 / 3000)


def test_groupings_reject_labelled_data(site_b):
    with pytest.raises(TypeError):
        grouped.all_groupings({"account": site_b})


def check_views(site):
    for period, labels in (("ranking", site.ranking_labels), ("estimation", site.estimation_labels)):
        L = labels.legit_successes.sum() + labels.attack_successes.sum()
        F = labels.legit_failures.sum() + labels.attack_failures.sum()
        v = {k: getattr(o, period) for k, o in site.views.items()}
        for names in (["account"], ["ip"], ["browser"], ["account_desktop", "account_mobile"],
                      ["browser_desktop", "browser_mobile"]):
            assert sum(v[n].successes.sum() for n in names) == L
            assert sum(v[n].failures.sum() for n in names) == F
        assert np.array_equal(
            v["account_desktop"].failures + v["account_mobile"].failures, v["account"].failures
        )


def test_every_view_counts_the_same_traffic(site_b):
    check_views(site_b)
    check_views(simple.simulate(simple.Config(users=20_000, attack_ratio=0.2, attacker=Attacker()), 1))


def test_views_do_not_change_stage_1_counts():
    plain = simple.simulate(simple.Config(users=5_000, attack_ratio=0.2), 3)
    views = simple.simulate(simple.Config(users=5_000, attack_ratio=0.2, attacker=Attacker()), 3)
    assert np.array_equal(plain.observed.estimation.failures, views.observed.estimation.failures)


def test_behavioural_attack_ratio_and_repeatability(site_b):
    assert site_b.estimation_labels.attack_ratio == pytest.approx(0.25, rel=0.03)
    again = b.simulate(b.Config(users=50_000, attacker=Attacker(ratio=0.25)), 1)
    assert np.array_equal(again.observed.estimation.failures, site_b.observed.estimation.failures)


def test_session_arithmetic_matches_request_by_request():
    """The shortcut for typo sessions against a literal attempt-by-attempt loop."""
    slip = 0.3
    behaviour = b.Behaviour.identical(sessions_per_day=1.0, typo=slip, forget_per_day=0.0)
    people = b.People(100_000, behaviour, np.random.default_rng(1))
    L, F = people.period(2)
    rng = np.random.default_rng(2)
    wins = fails = 0
    for _ in range(100_000):
        while True:
            if rng.random() >= slip:
                wins += 1
                break
            fails += 1
            if rng.random() < behaviour.quit_after_typo:
                break
    assert L.sum() / 200_000 == pytest.approx(wins / 100_000, abs=0.01)
    assert F.sum() / 200_000 == pytest.approx(fails / 100_000, abs=0.01)


def test_behavioural_failures_match_fitted_figures():
    p = b.People(100_000, b.Behaviour(), np.random.default_rng(5))
    p.period(30)
    L, F = p.period(60)
    assert F.sum() / (L + F).sum() == pytest.approx(0.0501, abs=0.004)
    assert F[1].sum() < F[0].sum()


def test_identical_behaviour_recovers_truth_with_ample_data():
    """The gate, on simulator B: no lasting differences and plenty of data."""
    behaviour = b.Behaviour.identical(sessions_per_day=2.0, forget_per_day=0.0, typo=0.05)
    config = b.Config(users=300_000, behaviour=behaviour, attacker=Attacker(ratio=0.25))
    s = b.simulate(config, 2)
    assert hs19.estimate(s.observed).ratio == pytest.approx(0.25, abs=0.01)


def test_ip_and_browser_recover_truth_when_failures_ignore_them():
    config = simple.Config(users=1_000_000, attack_ratio=0.25, estimation_days=7, attacker=Attacker())
    got = grouped.all_groupings(simple.simulate(config, 4).views)
    for name in ("ip range", "browser", "browser, devices apart"):
        assert got[name] == pytest.approx(0.25, abs=0.015), name


def test_persistence_scales_the_invented_attack():
    full = phantom_ratio(0.08, predicted_lowest_rate(0.08, 8.0, 14))
    for share in (0.0, 0.5):
        s = simple.simulate(simple.Config(users=1_000_000, persistence=share), 6)
        assert hs19.estimate(s.observed).ratio == pytest.approx(share * full, abs=0.004)
