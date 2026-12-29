"""Compare predictions with and without cup-to-disc change (docs/STUDY_DESIGN.md)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.grape.data import EYE

MIN_GAP_YEARS = 0.5
MODEL_A = ["ms_second", "years_ahead", "age", "vcdr_first"]
MODEL_B = MODEL_A + ["vcdr_per_year"]


def build_pairs(eyes: pd.DataFrame, visits: pd.DataFrame, cdr: pd.Series,
                min_gap: float = MIN_GAP_YEARS) -> pd.DataFrame:
    """One row per usable eye: two photo visits, then a later field test."""
    visits = visits.assign(vcdr=visits["photo"].map(cdr))
    info = eyes.set_index(EYE)
    rows = []
    for key, eye in visits.groupby(EYE):
        eye = eye.sort_values("years")
        fields = eye[eye["ms"].notna()]
        photos = eye[eye["vcdr"].notna()]
        if fields.empty or photos.empty:
            continue
        first, last = photos.iloc[0], fields.iloc[-1]
        second = photos[(photos["years"] - first["years"] >= min_gap)
                        & (last["years"] - photos["years"] >= min_gap)
                        & photos["ms"].notna()]
        if second.empty:
            continue
        second = second.iloc[0]
        gap = second["years"] - first["years"]
        rows.append({
            "subject": key[0], "eye": key[1],
            "age": info.loc[key, "age"], "plr2": info.loc[key, "plr2"],
            "vcdr_first": first["vcdr"],
            "vcdr_per_year": (second["vcdr"] - first["vcdr"]) / gap,
            "ms_second": second["ms"],
            "years_ahead": last["years"] - second["years"],
            "ms_last": last["ms"],
            "same_camera": first["camera"] == second["camera"],
        })
    return pd.DataFrame(rows)


def out_of_fold_errors(pairs: pd.DataFrame, features: list[str], folds: int = 5,
                       repeats: int = 20, seed: int = 0) -> np.ndarray:
    """Absolute error (dB) per eye, averaged over repeated patient-level folds."""
    x, y = pairs[features].to_numpy(float), pairs["ms_last"].to_numpy(float)
    groups = pairs["subject"].to_numpy()
    total = np.zeros(len(pairs))
    for repeat in range(repeats):
        splitter = GroupKFold(folds, shuffle=True, random_state=seed + repeat)
        for train, test in splitter.split(x, y, groups):
            model = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
            total[test] += np.abs(model.fit(x[train], y[train]).predict(x[test]) - y[test])
    return total / repeats


def patient_interval(pairs: pd.DataFrame, statistic, draws: int = 2000,
                     seed: int = 0) -> tuple[float, float]:
    """95% interval from resampling patients. ``statistic`` takes row positions."""
    rng = np.random.default_rng(seed)
    members = list(pairs.groupby("subject").indices.values())
    values = []
    for _ in range(draws):
        picked = rng.integers(len(members), size=len(members))
        values.append(statistic(np.concatenate([members[i] for i in picked])))
    low, high = np.nanpercentile(values, [2.5, 97.5])
    return float(low), float(high)


def compare(pairs: pd.DataFrame, seed: int = 0) -> dict:
    """Drop in error from model A to model B. Above zero means B is better."""
    error_a = out_of_fold_errors(pairs, MODEL_A, seed=seed)
    error_b = out_of_fold_errors(pairs, MODEL_B, seed=seed)
    gain = error_a - error_b
    low, high = patient_interval(pairs, lambda rows: gain[rows].mean(), seed=seed)
    return {
        "eyes": len(pairs), "patients": int(pairs["subject"].nunique()),
        "mae_a_db": float(error_a.mean()), "mae_b_db": float(error_b.mean()),
        "gain_db": float(gain.mean()), "gain_ci95": [low, high],
        "change_helps": low > 0,
    }


def label_association(pairs: pd.DataFrame, seed: int = 0) -> dict:
    """AUC of vCDR change for the published label. An association, not a prediction."""
    known = pairs[pairs["plr2"].notna()].reset_index(drop=True)
    label, change = known["plr2"].to_numpy(int), known["vcdr_per_year"].to_numpy()

    def auc(rows):
        if len(np.unique(label[rows])) < 2:
            return np.nan
        return roc_auc_score(label[rows], change[rows])

    everyone = np.arange(len(known))
    return {"eyes": len(known), "progressed": int(label.sum()),
            "auc": float(auc(everyone)),
            "auc_ci95": list(patient_interval(known, auc, seed=seed))}
