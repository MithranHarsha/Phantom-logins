"""HS19 per-request odds (equations 7, 9, 11, 12), by region with browser as the feature."""

import numpy as np

from phantom_logins.methods.hs19 import attack_ratio, half_width
from phantom_logins.layout import DEVICE_COLUMNS


def odds(successes, failures, max_half_width=0.25):
    """Odds that a request in each [region, browser] cell is malicious, devices apart."""
    out = np.full(successes.shape, np.nan)
    for cols in DEVICE_COLUMNS:
        L, F = successes[:, cols].astype(float), failures[:, cols].astype(float)
        gL, gF = L.sum(1), F.sum(1)
        if gL.sum() == 0:
            continue
        rate = gF.sum() / (gF.sum() + gL.sum())
        ok = np.flatnonzero((gL > 0) & (gF + gL > 0))
        ok = ok[half_width(gF[ok], gL[ok]) <= max_half_width * rate]
        if ok.size == 0:
            continue
        k0 = ok[np.argmin(gF[ok] / gL[ok])]
        c = gF[k0] / gL[k0]
        requests = L + F
        clean = requests[k0] / requests[k0].sum()  # equation 9
        psi = np.full(gL.size, np.nan)
        some = gL > 0
        psi[some] = np.maximum(attack_ratio(gF[some], gL[some], c), 0)  # equation 7
        alpha = 1 / (1 + psi)  # equation 11
        with np.errstate(divide="ignore", invalid="ignore"):
            p = requests / requests.sum(1, keepdims=True)
            # Equation 12 times psi. With psi = (1 - alpha) / alpha this is p/(alpha*clean) - 1,
            # which avoids 0/0 when a region has almost no attack.
            score = np.maximum(p / (alpha[:, None] * clean) - 1, 0)
        # Browsers never seen in the clean region: infinite odds by equation 12.
        out[:, cols] = np.where((clean == 0) & (requests > 0) & (psi[:, None] > 0), np.inf, score)
    return out
