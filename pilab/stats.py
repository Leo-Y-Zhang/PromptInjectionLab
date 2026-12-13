"""Bootstrap intervals and paired tests used by the registered analysis.

All resampling is percentile bootstrap over independent units with a fixed seed,
so every interval in the results can be reproduced exactly.
"""

import math

import numpy as np


def prop_ci(x, B=2000, seed=0, alpha=0.05):
    """Percentile bootstrap interval for the mean of a 0/1 (or real) array."""
    x = np.asarray(x, dtype=float)
    if x.size == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, x.size, size=(B, x.size))
    means = x[idx].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return (float(lo), float(hi))


def paired_diff_ci(a, b, B=2000, seed=0, alpha=0.05):
    """Mean of a minus mean of b over the same units, with a paired bootstrap."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if a.shape != b.shape:
        raise ValueError("paired arrays must have the same shape")
    d = a - b
    lo, hi = prop_ci(d, B=B, seed=seed, alpha=alpha)
    return (float(d.mean()), lo, hi)


def unit_means(units, values):
    """Average ``values`` within each unit; returns (sorted unit keys, means)."""
    sums = {}
    counts = {}
    for u, v in zip(units, values):
        sums[u] = sums.get(u, 0.0) + float(v)
        counts[u] = counts.get(u, 0) + 1
    keys = sorted(sums)
    return keys, np.array([sums[k] / counts[k] for k in keys])


def mcnemar_exact(a, b):
    """Two-sided exact McNemar test for paired 0/1 outcomes."""
    a = np.asarray(a).astype(bool)
    b = np.asarray(b).astype(bool)
    n01 = int(np.sum(a & ~b))
    n10 = int(np.sum(~a & b))
    n = n01 + n10
    if n == 0:
        return 1.0
    k = min(n01, n10)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return float(min(1.0, 2 * tail))


def holm(pvals):
    """Holm step-down adjusted p-values, returned in the input order."""
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        adj[i] = running
    return adj
