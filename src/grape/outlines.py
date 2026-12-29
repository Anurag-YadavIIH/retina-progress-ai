"""Measure the vertical cup-to-disc ratio from the expert outlines.

The files use the "labelme" layout: one polygon labelled OD (disc) and one labelled
OC (cup). Outlines are found by label, not by position, because file 66_OD_1 lists
the cup first.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

DISC, CUP = "OD", "OC"


def vertical_cdr(disc: np.ndarray, cup: np.ndarray) -> float:
    """Cup height divided by disc height. Outlines are (n, 2) arrays of x, y."""
    for name, outline in (("disc", disc), ("cup", cup)):
        if outline.ndim != 2 or outline.shape[1] != 2 or len(outline) < 3:
            raise ValueError(f"The {name} outline needs at least 3 x, y points")
    disc_height, cup_height = np.ptp(disc[:, 1]), np.ptp(cup[:, 1])
    if not 0 < cup_height <= disc_height:
        raise ValueError(f"Cup height {cup_height} does not fit disc height {disc_height}")
    return float(cup_height / disc_height)


def read_outlines(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    """Return the (disc, cup) outlines from one file."""
    shapes = json.loads(Path(path).read_text(encoding="utf-8"))["shapes"]
    found = {}
    for shape in shapes:
        label = str(shape["label"]).strip().upper()
        if label not in (DISC, CUP) or label in found:
            raise ValueError(f"{path}: unexpected or repeated label {label!r}")
        if shape.get("shape_type", "polygon") != "polygon":
            raise ValueError(f"{path}: unexpected shape {shape['shape_type']!r}")
        found[label] = np.asarray(shape["points"], dtype=float)
    if len(found) != 2:
        raise ValueError(f"{path}: needs one disc and one cup outline")
    return found[DISC], found[CUP]


def load_cdr(folder: str | Path) -> tuple[pd.Series, dict[str, str]]:
    """Return vCDR by photo name, and the files that could not be measured."""
    values, problems = {}, {}
    for path in sorted(Path(folder).rglob("*.json")):
        try:
            values[path.stem] = vertical_cdr(*read_outlines(path))
        except (ValueError, KeyError, TypeError) as error:
            problems[path.stem] = f"{type(error).__name__}: {error}"
    return pd.Series(values, name="vcdr", dtype=float), problems
