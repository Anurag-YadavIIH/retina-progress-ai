"""How far apart two measurements of the same photo are (docs/AGREEMENT_DESIGN.md).

Tables have one row per photo, with ``subject`` and, for each method, a cup height and a
disc height in the same units: ``hand_cup``, ``hand_disc``, ``auto_cup``, ``auto_disc``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.grape.analysis import patient_interval

MEANINGFUL = 0.2


def absolute_icc(a: np.ndarray, b: np.ndarray) -> float:
    """Two-way ICC for absolute agreement of single values, ICC(2,1)."""
    values = np.column_stack([a, b])
    n, k = values.shape
    grand = values.mean()
    rows = k * np.sum((values.mean(axis=1) - grand) ** 2) / (n - 1)
    methods = n * np.sum((values.mean(axis=0) - grand) ** 2) / (k - 1)
    total = np.sum((values - grand) ** 2)
    error = (total - rows * (n - 1) - methods * (k - 1)) / ((n - 1) * (k - 1))
    return float((rows - error) / (rows + (k - 1) * error + k * (methods - error) / n))


def _with_interval(table: pd.DataFrame, statistic, seed: int) -> dict:
    return {"value": float(statistic(np.arange(len(table)))),
            "ci95": list(patient_interval(table, statistic, seed=seed))}


def limits(table: pd.DataFrame, seed: int = 0) -> dict:
    """Average difference (AutoMorph minus hand), limits of agreement and absolute ICC."""
    table = table.reset_index(drop=True)
    hand = (table["hand_cup"] / table["hand_disc"]).to_numpy(float)
    auto = (table["auto_cup"] / table["auto_disc"]).to_numpy(float)
    gap = auto - hand

    def edge(rows, side):
        return gap[rows].mean() + side * 1.96 * gap[rows].std(ddof=1)

    result = {
        "photos": len(table), "patients": int(table["subject"].nunique()),
        "mean_difference": _with_interval(table, lambda r: gap[r].mean(), seed),
        "sd_of_difference": float(gap.std(ddof=1)),
        "lower_limit": _with_interval(table, lambda r: edge(r, -1), seed),
        "upper_limit": _with_interval(table, lambda r: edge(r, 1), seed),
        "icc": _with_interval(table, lambda r: absolute_icc(hand[r], auto[r]), seed),
        "share_beyond_meaningful": float((np.abs(gap) >= MEANINGFUL).mean()),
    }
    result["interchangeable"] = (result["lower_limit"]["ci95"][0] > -MEANINGFUL
                                 and result["upper_limit"]["ci95"][1] < MEANINGFUL)
    return result


def cup_or_disc(table: pd.DataFrame, seed: int = 0) -> dict:
    """Which height the disagreement comes from.

    log(ratio gap) = log(cup gap) - log(disc gap), so the spread of the left side splits
    exactly into the covariance of each part with the whole.
    """
    table = table.reset_index(drop=True)
    cup = np.log((table["auto_cup"] / table["hand_cup"]).to_numpy(float))
    disc = np.log((table["auto_disc"] / table["hand_disc"]).to_numpy(float))
    whole = cup - disc

    def cup_share(rows):
        both = np.cov(cup[rows], whole[rows])
        return both[0, 1] / both[1, 1]

    share = _with_interval(table, cup_share, seed)
    low, high = share["ci95"]
    return {
        "cup_height_ratio": _with_interval(table, lambda r: np.exp(cup[r].mean()), seed),
        "disc_height_ratio": _with_interval(table, lambda r: np.exp(disc[r].mean()), seed),
        "cup_share_of_spread": share,
        "main_source": "cup" if low > 0.5 else "disc" if high < 0.5 else "unclear",
    }


def slope_with_size(table: pd.DataFrame, seed: int = 0) -> dict:
    """Change in the difference for each 1.0 of the two methods' average ratio."""
    table = table.reset_index(drop=True)
    hand = (table["hand_cup"] / table["hand_disc"]).to_numpy(float)
    auto = (table["auto_cup"] / table["auto_disc"]).to_numpy(float)
    middle, gap = (hand + auto) / 2, auto - hand
    return _with_interval(table, lambda r: np.polyfit(middle[r], gap[r], 1)[0], seed)
