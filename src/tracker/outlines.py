"""Turn a predicted mask into a close-up of the disc with cup and disc outlines."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from skimage.measure import find_contours, label, regionprops

from src.grape.masks import CUP

VIEW = 480          # size of the close-up in pixels
MARGIN = 1.7        # width of the close-up, in disc heights


def largest(region: np.ndarray) -> np.ndarray:
    """Only the largest connected part, which is the part that is measured."""
    labels = label(region)
    if labels.max() == 0:
        return np.zeros_like(region, dtype=bool)
    return labels == 1 + np.bincount(labels.ravel())[1:].argmax()


def outline_path(region: np.ndarray, to_view) -> str:
    """SVG path around the largest part of a region."""
    padded = np.pad(largest(region), 1).astype(float)
    lines = find_contours(padded, 0.5)
    if not lines:
        return ""
    line = max(lines, key=len) - 1
    points = [to_view(row, col) for row, col in line]
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points) + "Z"


def close_up(photo: Path, mask: np.ndarray | None, crop: list | None, out: Path) -> dict:
    """Save the close-up and return its outlines, or the whole photo if there is no disc."""
    image = Image.open(photo).convert("RGB")
    if mask is None or crop is None or not (mask > 0).any():
        image.thumbnail((VIEW, VIEW))
        square = Image.new("RGB", (VIEW, VIEW))
        square.paste(image, ((VIEW - image.width) // 2, (VIEW - image.height) // 2))
        square.save(out, quality=90)
        return {"disc": "", "cup": ""}
    top, left, side = crop
    scale = side / mask.shape[0]                    # mask pixels to photo pixels
    r0, c0, r1, c1 = regionprops(largest(mask > 0).astype(np.uint8))[0].bbox
    width = MARGIN * max(r1 - r0, c1 - c0) * scale
    x0 = left + (c0 + c1) / 2 * scale - width / 2
    y0 = top + (r0 + r1) / 2 * scale - width / 2
    # PIL fills anything outside the photo with black.
    view = image.transform((VIEW, VIEW), Image.Transform.AFFINE,
                           (width / VIEW, 0, x0, 0, width / VIEW, y0),
                           Image.Resampling.BICUBIC)
    view.save(out, quality=90)

    def to_view(row, col):
        return ((left + (col + 0.5) * scale - x0) * VIEW / width,
                (top + (row + 0.5) * scale - y0) * VIEW / width)

    return {"disc": outline_path(mask > 0, to_view), "cup": outline_path(mask == CUP, to_view)}
