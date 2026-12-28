import numpy as np
import pytest

from phantom_logins.methods import grouped, several
from phantom_logins.observed import Observed, Window
from phantom_logins.sim import behavioural as b
from phantom_logins.sim.traffic import Attacker


def view(s, f):
    w = Window(np.array(s), np.array(f))
    return Observed(w, w)


@pytest.fixture(scope="module")
def site():
    return b.simulate(b.Config(users=50_000, attacker=Attacker(ratio=0.25)), 1)


def test_two_features_by_hand():
    # 27000 successes and 9000 failures. The best group is region 0, with 90% succeeding, so
    # 27000 / 0.9 = 30000 requests are legitimate and 6000 are attacks.
    browser = view([13500, 13500], [4000, 5000])
    region = view([9000, 18000], [1000, 8000])
    e = several.estimate({"browser": browser, "region": region}, browser)
    assert (e.ratio, e.feature, e.groups_used) == (pytest.approx(0.2), "region", 4)


def test_one_feature_equals_hs19(site):
    v = site.views["browser"]
    assert several.estimate({"browser": v}, v).ratio == pytest.approx(grouped.each_category(v).ratio)


def test_adding_a_feature_never_lowers_the_estimate(site):
    v = site.views
    one = several.estimate({"browser": v["browser"]}, v["browser"]).ratio
    two = several.estimate({"browser": v["browser"], "ip": v["ip"]}, v["browser"]).ratio
    assert two >= one


def test_small_groups_are_ignored():
    big, small = view([9000, 9000], [1000, 1000]), view([5, 17995], [0, 2000])
    assert several.estimate({"big": big, "small": small}, big).ratio == pytest.approx(0, abs=1e-3)


def test_account_groups_keep_all_ranked_traffic(site):
    a = site.views["account"]
    g = several.account_groups(a).estimation
    ranked = (a.ranking.successes + a.ranking.failures) > 0
    assert g.successes.sum() == a.estimation.successes[ranked].sum()
    assert g.failures.size == 20


def test_declines_and_rejects_labels(site):
    tiny = view([5], [1])
    assert np.isnan(several.estimate({"x": tiny}, tiny).ratio)
    with pytest.raises(TypeError):
        several.estimate({"x": site}, tiny)
    with pytest.raises(TypeError):
        several.estimate({"x": tiny}, site)
