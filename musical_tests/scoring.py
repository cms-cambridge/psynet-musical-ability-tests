"""Dichotomous four-parameter logistic scoring on catR's default logistic scale."""

import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.special import expit, softmax

METHODS = ("ML", "BM", "EAP", "WL")
GRID = np.linspace(-4, 4, 33)


def _bounded_root(score):
    """Find an interior score zero or use the corresponding catR range limit."""
    lo, hi = -4.0, 4.0
    if score(lo) * score(hi) <= 0:
        return brentq(score, lo, hi)
    # With guessing or lapses, same-sign endpoints can conceal an interior root.
    minimum = minimize_scalar(score, bounds=(lo, hi), method="bounded")
    if minimum.fun > 0:
        return hi
    maximum = minimize_scalar(lambda t: -score(t), bounds=(lo, hi), method="bounded")
    if maximum.fun > 0:
        return lo
    return brentq(score, *sorted([minimum.x, maximum.x]))


def estimate_all(items, responses):
    """Return all four ability estimates and SEMs for one non-empty response history.

    Each item row is (discrimination, difficulty, lower asymptote, upper asymptote).
    ability_EAP_sem matches the historical psychTestRCAT export. The additional
    ability_EAP_posterior_sd conditions the uncertainty on the observed responses.
    """
    items = np.asarray(items, dtype=float)
    x = np.asarray(responses)
    if items.shape != (x.size, 4) or x.ndim != 1 or not x.size:
        raise ValueError("Expected one four-parameter item per binary response")
    a, b, c, d = items.T
    if not (
        np.isfinite(items).all()
        and (a > 0).all()
        and ((0 <= c) & (c < d) & (d <= 1)).all()
        and np.isin(x, [0, 1]).all()
    ):
        raise ValueError("Invalid item parameters or non-binary response")

    def curve(theta):
        z = a * (theta - b)
        up, down = expit(z), expit(-z)
        span = d - c
        p = c + span * up
        q = (1 - d) + span * down
        slope = span * a * up * down
        return p, q, slope, a * (down - up)

    def components(theta):
        p, q, slope, curvature_ratio = curve(theta)
        info = slope**2 / (p * q)
        score = np.where(x, slope / p, -slope / q).sum()
        warm = (info * curvature_ratio).sum() / (2 * info.sum())
        return score, info.sum(), warm

    def equation(theta, method):
        score, _, warm = components(theta)
        if method == "BM":
            return score - theta
        if method == "WL":
            return score + warm
        return score

    results = {}
    for method in ("ML", "BM", "WL"):
        theta = _bounded_root(lambda t, m=method: equation(t, m))
        info = components(theta)[1] + (method == "BM")
        results[f"ability_{method}"] = float(theta)
        results[f"ability_{method}_sem"] = float(1 / np.sqrt(info))

    p, q, _, _ = curve(GRID[:, None])
    log_prior = -(GRID**2) / 2
    # Trapezoidal quadrature gives the two endpoints half weight.
    log_prior[[0, -1]] -= np.log(2)
    weights = softmax(log_prior + np.log(np.where(x, p, q)).sum(axis=1))
    theta = float(weights @ GRID)
    square_error = (GRID - theta) ** 2
    results["ability_EAP"] = theta
    results["ability_EAP_posterior_sd"] = float(np.sqrt(weights @ square_error))
    # psychTestRCAT calls semTheta without x, yielding prior-weighted error.
    results["ability_EAP_sem"] = float(np.sqrt(softmax(log_prior) @ square_error))
    return results
