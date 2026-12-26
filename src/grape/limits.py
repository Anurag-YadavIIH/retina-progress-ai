"""What the study is too small, or its labels too uncertain, to show."""

from __future__ import annotations

from math import sqrt
from statistics import NormalDist

import numpy as np
from scipy.special import stdtr

RULES = ["plr2", "plr3", "md"]


def _falls(times: np.ndarray, values: np.ndarray, p: float) -> np.ndarray:
    """One-sided test for a downward straight line, per row of times and column of values."""
    n = times.shape[1]
    x = times - times.mean(axis=1, keepdims=True)
    sxx = (x ** 2).sum(axis=1, keepdims=True)
    y = values - values.mean(axis=0)
    slope = x @ y / sxx
    # The floor stops points that never change from dividing by zero.
    left_over = np.maximum((y ** 2).sum(axis=0) - slope ** 2 * sxx, 1e-12)
    return stdtr(n - 2, slope / np.sqrt(left_over / (n - 2) / sxx)) < p


def progression(times: np.ndarray, field: np.ndarray, sides: int = 1) -> np.ndarray:
    """GRAPE's three rules (PLR2, PLR3, MD) for each row of ``times``.

    ``field`` has one row per visit and one column per test point. The dataset paper
    gives the P values (0.01 per point, 0.05 for the average) but not the direction of
    the test. One-sided tests bring back all 40 of its PLR2 eyes, two-sided only 14.
    """
    points = _falls(times, field, 0.01 / sides).sum(axis=1)
    average = _falls(times, field.mean(axis=1, keepdims=True), 0.05 / sides)[:, 0]
    return np.stack([points >= 2, points >= 3, average], axis=1)


def chance_labels(series: list[tuple[np.ndarray, np.ndarray]], shuffles: int = 1000,
                  seed: int = 0) -> dict:
    """Eyes labelled as worse in the real visit order, and with the order shuffled.

    Shuffling removes any real trend but keeps each eye's own noise and the links
    between neighbouring points, so what is left is labelled by chance.
    """
    rng = np.random.default_rng(seed)
    real, shuffled = np.zeros(3, int), np.zeros((shuffles, 3))
    for times, field in series:
        real += progression(times[None], field)[0]
        orders = rng.permuted(np.tile(times, (shuffles, 1)), axis=1)
        shuffled += progression(orders, field)
    low, high = np.percentile(shuffled, [2.5, 97.5], axis=0)
    return {rule: {"rebuilt": int(real[i]), "by_chance": float(shuffled[:, i].mean()),
                   "by_chance_95": [float(low[i]), float(high[i])]}
            for i, rule in enumerate(RULES)}


def auc_error(auc: float, worse: int, stable: int) -> float:
    """Standard error of an AUC (Hanley and McNeil, 1982), treating eyes as independent."""
    q1, q2 = auc / (2 - auc), 2 * auc ** 2 / (1 + auc)
    return sqrt((auc * (1 - auc) + (worse - 1) * (q1 - auc ** 2)
                 + (stable - 1) * (q2 - auc ** 2)) / (worse * stable))


def auc_precision(worse: int, stable: int, power: float = 0.8) -> dict:
    """The 95% margin at AUC 0.5, and the smallest true AUC found with ``power``."""
    z, z_power = NormalDist().inv_cdf(0.975), NormalDist().inv_cdf(power)
    margin = z * auc_error(0.5, worse, stable)
    low, high = 0.5, 0.999
    for _ in range(60):
        middle = (low + high) / 2
        if middle - 0.5 >= margin + z_power * auc_error(middle, worse, stable):
            high = middle
        else:
            low = middle
    return {"worse": worse, "stable": stable, "margin": margin, "smallest_auc_found": high}
