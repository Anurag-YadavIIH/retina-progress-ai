"""Is a change in the cup-to-disc ratio bigger than measurement noise? (docs/TRACKER.md)

The limits come from scripts/make_noise_limits.py and are kept in noise_limits.json, so
the app does not need the GRAPE dataset.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

LIMITS_FILE = Path(__file__).with_name("noise_limits.json")
COVERAGE = 0.95


def load_limits() -> dict:
    return json.loads(LIMITS_FILE.read_text(encoding="utf-8"))


def noise_limit(changes) -> float:
    """The size that 95% of changes stay within, rounded up to the next 0.01."""
    size = np.quantile(np.abs(np.asarray(changes, dtype=float)), COVERAGE)
    return float(np.ceil(round(size * 100, 6)) / 100)


def change_between(first: float, later: float) -> float:
    """Change after rounding each ratio to 0.01, so it always matches the numbers shown."""
    return round(round(later, 2) - round(first, 2), 2)


def limit_for(camera_a: str, camera_b: str, limits: dict) -> float:
    """The smaller limit applies only when both cameras are named and are the same."""
    a, b = (" ".join((c or "").split()).casefold() for c in (camera_a, camera_b))
    return limits["same_camera" if a and a == b else "different_camera"]["limit"]


@dataclass
class Result:
    status: str              # "too_few", "within", "once" or "repeated"
    change: float | None = None
    limit: float | None = None
    outside_range: bool = False


def judge(visits: list[dict], limits: dict) -> Result:
    """Compare the latest visit with the first.

    ``visits`` are in time order and usable, each with ``vcdr`` and ``camera``.
    A change is "repeated" when the visit before the latest is also beyond its limit in
    the same direction.
    """
    if len(visits) < 2:
        return Result("too_few")
    first = visits[0]

    def compare(visit):
        change = change_between(first["vcdr"], visit["vcdr"])
        limit = limit_for(first["camera"], visit["camera"], limits)
        return change, limit, abs(change) > limit

    change, limit, beyond = compare(visits[-1])
    low, high = limits["ratio_range"]
    outside = any(not low <= v["vcdr"] <= high for v in (first, visits[-1]))
    status = "within"
    if beyond:
        status = "once"
        if len(visits) > 2:
            before, _, also_beyond = compare(visits[-2])
            if also_beyond and before * change > 0:
                status = "repeated"
    return Result(status, change, limit, outside)
