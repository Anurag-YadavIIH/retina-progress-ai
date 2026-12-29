"""Vertical cup-to-disc ratio from a predicted mask (docs/STEADINESS_DESIGN.md).

Only needs NumPy and scikit-image, so it also runs in AutoMorph's environment.
"""

from __future__ import annotations

import numpy as np
from skimage.measure import label, regionprops

RIM, CUP = 1, 2


def heights_from_mask(classes: np.ndarray) -> tuple[float, float, str]:
    """Return ``(cup height, disc height, "")``, or NaNs and the reason if not usable.

    ``classes`` holds 0 for background, 1 for the rim and 2 for the cup.
    """
    boxes = {}
    for name, region in (("disc", classes > 0), ("cup", classes == CUP)):
        found = regionprops(label(region))
        if not found:
            return np.nan, np.nan, f"no {name}"
        largest = max(found, key=lambda r: r.area)
        top, left, bottom, right = largest.bbox
        boxes[name] = (bottom - top, right - left, largest.bbox, largest.centroid)
    disc_h, disc_w, (top, left, bottom, right), _ = boxes["disc"]
    cup_h, cup_w, _, (row, col) = boxes["cup"]
    if disc_h >= classes.shape[0] / 3 or disc_w >= classes.shape[1] / 3:
        return np.nan, np.nan, "disc too large"
    if not (top <= row < bottom and left <= col < right):
        return np.nan, np.nan, "cup outside disc"
    if cup_h >= disc_h or cup_w >= disc_w:
        return np.nan, np.nan, "cup not smaller than disc"
    return cup_h, disc_h, ""


def cdr_from_mask(classes: np.ndarray) -> tuple[float, str]:
    """Return ``(vCDR, "")``, or ``(nan, reason)`` when the mask is not usable."""
    cup, disc, problem = heights_from_mask(classes)
    return cup / disc, problem
