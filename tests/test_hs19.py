import numpy as np
import pytest

from phantom_logins.methods import hs19, oracle
from phantom_logins.observed import Observed, Window


def window(successes, failures):
    return Window(np.array(successes), np.array(failures))


def test_equation_7_by_hand():
    # c = 1/9 (10% legitimate failures). 900 successes imply 100 legitimate failures,
    # so 350 failures contain 250 attacks against 1000 legitimate requests.
    assert hs19.attack_ratio(350, 900, 1 / 9) == pytest.approx(0.25)


def test_equation_4_by_hand():
    # p = 0.1, n = 900: 1.96 * sqrt(0.09 / 900) = 0.0196
    assert hs19.half_width(90, 810) == pytest.approx(0.0196)


def test_full_estimate_by_hand():
    # Lowest group: 1000 failures / 9000 successes, c = 1/9.
    # Site: 27000 successes imply 3000 legitimate failures; 9000 seen, so 6000 attacks
    # against 30000 legitimate requests.
    data = Observed(window([10, 10, 10], [0, 1, 2]), window([9000] * 3, [1000, 3000, 5000]))
    e = hs19.estimate(data, hs19.Settings(groups=3))
    assert e.lowest_group == 0
    assert e.c_hat == pytest.approx(1 / 9)
    assert e.ratio == pytest.approx(0.2)
    assert e.groups_agree is False


def test_ranking_uses_ranking_period_only():
    ranking = window([10, 10, 10], [2, 1, 0])
    e = hs19.estimate(
        Observed(ranking, window([9000] * 3, [1000, 3000, 5000])), hs19.Settings(groups=3)
    )
    assert list(e.group_failures) == [5000, 3000, 1000]


def test_accounts_with_no_success_or_no_requests():
    w = window([0, 5, 0, 5], [3, 1, 0, 0])
    assert list(hs19.rank_accounts(w, hs19.Settings(), 0)) == [3, 1, 0]
    assert list(hs19.rank_accounts(w, hs19.Settings(no_success="drop"), 0)) == [3, 1]


def test_volume_ties_put_busiest_first():
    w = window([1, 9, 5], [0, 0, 0])
    assert list(hs19.rank_accounts(w, hs19.Settings(ties="volume"), 0)) == [1, 2, 0]


def test_declines_when_groups_too_small():
    data = Observed(window([10] * 3, [0, 1, 2]), window([9] * 3, [1, 3, 5]))
    assert np.isnan(hs19.estimate(data, hs19.Settings(groups=3)).ratio)


def test_declines_on_disagreement_when_asked():
    data = Observed(window([10] * 3, [0, 1, 2]), window([9000] * 3, [1000, 3000, 5000]))
    assert np.isnan(hs19.estimate(data, hs19.Settings(groups=3, require_agreement=True)).ratio)


def test_no_attack_identity():
    # With no attack: ratio = (p - p_min) / (1 - p) exactly.
    data = Observed(window([10] * 3, [0, 1, 2]), window([9800, 9000, 8200], [200, 1000, 1800]))
    e = hs19.estimate(data, hs19.Settings(groups=3))
    assert e.ratio == pytest.approx((0.10 - 0.02) / (1 - 0.10))


def test_oracle_by_hand():
    data = Observed(window([1], [0]), window([900], [350]))
    assert oracle.estimate(data, 0.1) == pytest.approx(0.25)
