import numpy as np
import pytest

from phantom_logins.methods import repairs
from phantom_logins.observed import LinkedWindow, Window
from phantom_logins.sim.linked import LinkedConfig, LinkedSite
from phantom_logins.sim.stream import Attack, Stream, StreamConfig

SMALL = LinkedConfig(users=20_000, warmup_days=5, days=(7, 7, 7))


def w(L, F, U):
    return LinkedWindow(*(np.array(x) for x in (L, F, U)))


def test_by_hand():
    past, now = w([80, 20], [5, 5], [1, 1]), w([80, 20], [20, 10], [15, 7])
    # c = 10/100. Attack = 30 - 10 = 20 of 130, so 20 per 110.
    assert repairs.against_past(past, now) == pytest.approx(20 / 110)
    assert repairs.unresolved(now) == pytest.approx(22 / 108)
    # Past gives 2 unresolved per 100 successes, so 20 are extra.
    assert repairs.unresolved_against_past(past, now) == pytest.approx(20 / 110)


def test_unresolved_is_a_ceiling_on_failed_guesses():
    site = LinkedSite(SMALL, 1)
    for ratio in (0.0, 0.05, 0.25):
        (_, _, now), true = site.observe(ratio, success=0.0)
        assert repairs.unresolved(now) >= true


def test_linked_counts_are_consistent():
    site = LinkedSite(SMALL, 2)
    for L, F, U in site.quiet:
        assert (U <= F).all() and U.sum() < F.sum()
    none = LinkedSite(LinkedConfig(users=20_000, warmup_days=5, days=(7, 7, 7), unlinked=1.0), 2)
    for (L, F, U), (L2, F2, _) in zip(none.quiet, site.quiet):
        assert (U == F).all() and (L == L2).all() and (F == F2).all()


def test_attack_starts_when_told():
    site = LinkedSite(SMALL, 3)
    quiet, _ = site.observe()
    late, true = site.observe(0.25, since=2)
    assert (late[0].failures == quiet[0].failures).all() and (late[1].failures == quiet[1].failures).all()
    assert true == pytest.approx(0.25, rel=0.05)
    assert late[2].failures.sum() > quiet[2].failures.sum()


def test_repairs_refuse_other_types():
    plain = Window(np.array([1]), np.array([1]))
    for f in (repairs.unresolved, lambda x: repairs.against_past(x, x), lambda x: repairs.unresolved_hs19(x, x)):
        with pytest.raises(TypeError):
            f(plain)


def test_daily_unresolved_failures():
    s = Stream(StreamConfig(users=20_000, days=2), 4)
    quiet, _ = s.observe(1)
    hit, attack = s.observe(1, Attack(0.25, success=0.0))
    assert 0 < quiet.unresolved < quiet.failures.sum()
    assert hit.unresolved - quiet.unresolved == attack.sum()
