"""Compare how repeatable two vCDR measurements are (docs/STEADINESS_DESIGN.md)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.grape.analysis import patient_interval
from src.grape.data import EYE


def consecutive_pairs(visits: pd.DataFrame, methods: dict[str, pd.Series]) -> pd.DataFrame:
    """Consecutive photos of each eye that every method could measure."""
    photos = visits[visits["photo"].notna()].copy()
    for name, values in methods.items():
        photos[name] = photos["photo"].map(values)
    photos = photos.sort_values(EYE + ["years"])
    later = photos.groupby(EYE).shift(-1)
    pairs = photos[EYE].copy()
    pairs["same_camera"] = photos["camera"] == later["camera"]
    pairs["gap_years"] = later["years"] - photos["years"]
    for name in methods:
        pairs[f"{name}_1"], pairs[f"{name}_2"] = photos[name], later[name]
    return pairs.dropna().reset_index(drop=True)


def icc(first: np.ndarray, second: np.ndarray) -> float:
    """One-way intraclass correlation for pairs of measurements."""
    means = (first + second) / 2
    between = 2 * np.sum((means - means.mean()) ** 2) / (len(means) - 1)
    within = np.mean((first - second) ** 2) / 2
    return float((between - within) / (between + within))


def compare_steadiness(pairs: pd.DataFrame, hand: str, auto: str, seed: int = 0) -> dict:
    def value(name, rows):
        return icc(pairs[f"{name}_1"].to_numpy()[rows], pairs[f"{name}_2"].to_numpy()[rows])

    def difference(rows):
        return value(auto, rows) - value(hand, rows)

    everyone = np.arange(len(pairs))
    low, high = patient_interval(pairs, difference, seed=seed)
    result = {"pairs": len(pairs), "patients": int(pairs["subject"].nunique())}
    for name in (hand, auto):
        change = pairs[f"{name}_2"] - pairs[f"{name}_1"]
        result[name] = {
            "icc": value(name, everyone),
            "icc_ci95": list(patient_interval(pairs, lambda r, n=name: value(n, r), seed=seed)),
            "sd_of_change": float(change.std()), "mean_change": float(change.mean()),
            "share_falling": float((change < 0).mean()),
        }
    result.update(icc_gain=difference(everyone), icc_gain_ci95=[low, high],
                  automatic_is_steadier=low > 0)
    return result


def correlation(table: pd.DataFrame, a: str, b: str, seed: int = 0) -> dict:
    """Spearman correlation, with an interval from resampling patients."""
    table = table.dropna(subset=[a, b]).reset_index(drop=True)
    x, y = table[a].to_numpy(float), table[b].to_numpy(float)

    def rho(rows):
        ranks = [pd.Series(v[rows]).rank().to_numpy() for v in (x, y)]
        return np.corrcoef(*ranks)[0, 1]

    return {"eyes_or_photos": len(table), "rho": float(rho(np.arange(len(table)))),
            "ci95": list(patient_interval(table, rho, seed=seed))}
