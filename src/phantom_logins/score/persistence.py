"""How much of the difference between users' failure rates carries over to a later period?"""

import numpy as np


def products(Fa, Na, Fb, Nb):
    """Per user: numerator and denominator of the shared variance of failure rates."""
    pa, pb = Fa.sum() / Na.sum(), Fb.sum() / Nb.sum()
    return (Fa - pa * Na) * (Fb - pb * Nb), Na.astype(float) * Nb


def shared_variance(Fa, Na, Fb, Nb, resamples=0, seed=0):
    """Estimate, and a 95% interval from resampling users if asked."""
    top, bottom = products(Fa, Na, Fb, Nb)
    some = bottom > 0
    top, bottom = top[some], bottom[some]
    if bottom.size == 0:
        return np.nan, np.nan, np.nan
    estimate = top.sum() / bottom.sum()
    if not resamples:
        return estimate, np.nan, np.nan
    rng = np.random.default_rng(seed)
    # Poisson weights are the usual shortcut for resampling many users.
    draws = []
    for _ in range(resamples):
        w = rng.poisson(1.0, top.size)
        draws.append((w @ top) / (w @ bottom))
    return estimate, *np.percentile(draws, [2.5, 97.5])
