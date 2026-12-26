"""How well do scores put attack requests above legitimate ones?"""

import numpy as np


def roc(scores, attack, legit):
    """Points of the ROC curve from counts per score. Ties are joined by straight lines."""
    s = np.nan_to_num(np.ravel(scores).astype(float), nan=-np.inf, posinf=np.inf, neginf=-np.inf)
    values, where = np.unique(-s, return_inverse=True)
    a = np.bincount(where, np.ravel(attack), values.size)
    b = np.bincount(where, np.ravel(legit), values.size)
    return np.r_[0, np.cumsum(b) / b.sum()], np.r_[0, np.cumsum(a) / a.sum()]


def summarise(scores, attack, legit, false_alarms=0.01):
    x, y = roc(scores, attack, legit)
    return float(np.trapezoid(y, x)), float(np.interp(false_alarms, x, y))
