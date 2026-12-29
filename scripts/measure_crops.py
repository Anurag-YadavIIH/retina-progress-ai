"""Record how AutoMorph crops each photo, so its masks can be put back on the original.

Run it in AutoMorph's own environment.

Usage: python -m scripts.measure_crops --automorph ../AutoMorph
"""

import argparse
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def crop(path: Path, automorph: Path) -> list:
    """Photo name, then the top, left and side (original pixels) of the square used."""
    if str(automorph / "M0_Preprocess") not in sys.path:
        sys.path.insert(0, str(automorph / "M0_Preprocess"))
    import fundus_prep
    _, (top, left, height, width), _, _ = fundus_prep.get_mask(fundus_prep.imread(str(path)))
    side = max(height, width)
    # AutoMorph pads the shorter side with black, half on each side.
    return [path.stem, top - int(side / 2 - height / 2), left - int(side / 2 - width / 2), side]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--automorph", type=Path, required=True)
    parser.add_argument("--photos", type=Path, default=ROOT / "data/raw/GRAPE/CFPs")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs/grape")
    args = parser.parse_args()
    photos = sorted(args.photos.glob("*.jpg"))
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(partial(crop, automorph=args.automorph.resolve()), photos,
                             chunksize=20))
    with open(args.out / "automorph_crops.csv", "w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows([["photo", "top", "left", "side"], *rows])
    print(f"{len(rows)} photos")
