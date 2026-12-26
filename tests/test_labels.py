"""Labels must not be able to reach an estimator."""

import dataclasses

import numpy as np
import pytest

from phantom_logins.methods import hs19, oracle
from phantom_logins.observed import Observed, Window
from phantom_logins.sim.simple import Config, simulate

SMALL = Config(users=20_000, attack_ratio=0.25)


def test_observed_holds_only_counts():
    assert [f.name for f in dataclasses.fields(Observed)] == ["ranking", "estimation"]
    assert [f.name for f in dataclasses.fields(Window)] == ["successes", "failures"]


@pytest.mark.parametrize("call", [hs19.estimate, lambda d: oracle.estimate(d, 0.08)])
def test_estimators_reject_labelled_data(call):
    site = simulate(SMALL, 1)
    for labelled in (site, site.estimation_labels):
        with pytest.raises(TypeError):
            call(labelled)


def test_estimators_reject_subclass_carrying_labels():
    class Sneaky(Observed):
        pass

    o = simulate(SMALL, 1).observed
    with pytest.raises(TypeError):
        hs19.estimate(Sneaky(o.ranking, o.estimation))


def test_same_counts_give_same_answer_whatever_the_truth():
    # Rebuild the counts from scratch, with no link to the site that made them.
    o = simulate(SMALL, 1).observed
    copy = Observed(*(Window(w.successes.copy(), w.failures.copy()) for w in (o.ranking, o.estimation)))
    settings = hs19.Settings(max_half_width=0.5)
    assert hs19.estimate(copy, settings).ratio == hs19.estimate(o, settings).ratio


def test_method_code_does_not_import_the_simulator():
    import ast
    import pathlib

    import phantom_logins.methods as m

    for path in pathlib.Path(m.__path__[0]).glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            names = []
            if isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            assert not any("sim" in n.split(".") or "score" in n.split(".") for n in names), path
