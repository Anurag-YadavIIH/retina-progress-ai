"""Read the GRAPE spreadsheet into one row per visit.

Columns are read by position, in the order given in the dataset paper
(https://doi.org/10.1038/s41597-023-02424-4), and the counts are checked, so a
different layout stops with an error instead of shifting values silently.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

N_VF = 61
VF_COLUMNS = [f"vf_{i}" for i in range(N_VF)]
BASELINE_COLUMNS = [
    "subject", "eye", "age", "gender", "iop", "cct", "total_visits",
    "plr2", "plr3", "md", "category",
    "rnfl_mean", "rnfl_s", "rnfl_n", "rnfl_i", "rnfl_t",
    "photo", "camera", "resolution",
] + VF_COLUMNS
FOLLOWUP_COLUMNS = [
    "subject", "eye", "visit", "years", "iop", "photo", "camera", "resolution",
] + VF_COLUMNS
EYE = ["subject", "eye"]


def _read_sheet(path: Path, sheet: str, columns: list[str]) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name=sheet, header=None)
    # Data rows start with a subject number; header rows do not.
    raw = raw[pd.to_numeric(raw[0], errors="coerce").notna()]
    if raw.shape[1] != len(columns):
        raise ValueError(
            f"Sheet {sheet!r} has {raw.shape[1]} columns, expected {len(columns)}")
    raw.columns = columns
    raw = raw.replace("/", np.nan).reset_index(drop=True)
    raw["subject"] = raw["subject"].astype(int)
    raw["eye"] = raw["eye"].astype(str).str.strip().str.upper()
    if not raw["eye"].isin(["OD", "OS"]).all():
        raise ValueError(f"Sheet {sheet!r}: laterality must be OD or OS")
    raw[VF_COLUMNS] = raw[VF_COLUMNS].apply(pd.to_numeric)
    # Photo names are matched to outline files without their extension.
    raw["photo"] = raw["photo"].map(
        lambda p: Path(str(p).strip()).stem if pd.notna(p) else np.nan)
    return raw


def mean_sensitivity(vf: pd.DataFrame) -> pd.Series:
    """Mean light sensitivity (dB) over the 59 points outside the blind spot.

    The dataset stores -1 both for the two blind-spot points and for points where
    the eye saw nothing. Blind-spot columns are -1 in every row and are dropped;
    any other -1 is counted as 0 dB.
    """
    blind = (vf == -1).all(axis=0)
    if blind.sum() != 2:
        raise ValueError(f"Expected 2 blind-spot columns, found {blind.sum()}")
    return vf.loc[:, ~blind].clip(lower=0).mean(axis=1, skipna=False)


def load_visits(path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return ``(eyes, visits)``: one row per eye, and one row per visit."""
    path = Path(path)
    eyes = _read_sheet(path, "Baseline", BASELINE_COLUMNS)
    visits = _read_sheet(path, "Follow-up", FOLLOWUP_COLUMNS)
    if eyes.duplicated(EYE).any():
        raise ValueError("Baseline sheet lists an eye more than once")
    for column in ("visit", "years"):
        visits[column] = pd.to_numeric(visits[column])

    # The paper does not say whether the follow-up sheet repeats the first visit.
    first = visits.groupby(EYE)["years"].min().reindex(
        pd.MultiIndex.from_frame(eyes[EYE]))
    if (first == 0).all():
        pass
    elif (first.isna() | (first > 0)).all():
        start = eyes[EYE + ["iop", "photo", "camera", "resolution"] + VF_COLUMNS]
        visits = pd.concat([start.assign(visit=0, years=0.0), visits])
    else:
        raise ValueError("Only some eyes have their first visit in the follow-up sheet")

    if visits.duplicated(EYE + ["years"]).any():
        raise ValueError("An eye has two visits at the same time")
    if not set(map(tuple, visits[EYE].values)) <= set(map(tuple, eyes[EYE].values)):
        raise ValueError("Follow-up sheet has an eye that is missing from Baseline")
    visits = visits.sort_values(EYE + ["years"]).reset_index(drop=True)
    visits["ms"] = mean_sensitivity(visits[VF_COLUMNS])
    for column in ("age", "plr2", "plr3", "md"):
        eyes[column] = pd.to_numeric(eyes[column])
    return eyes.drop(columns=VF_COLUMNS), visits.drop(columns=VF_COLUMNS)
