"""Compare AutoMorph with the hand outlines on the same photos.

Run after scripts.measure_automorph and scripts.measure_crops.

Usage: python -m scripts.run_agreement_check
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from src.grape.agreement import cup_or_disc, limits, slope_with_size
from src.grape.data import EYE, load_visits
from src.grape.masks import heights_from_mask
from src.grape.outlines import load_cdr, read_outlines

ROOT = Path(__file__).resolve().parents[1]


def build_table(data: Path, out: Path) -> pd.DataFrame:
    """One row per photo that both methods could measure, heights in original pixels."""
    _, visits = load_visits(data / "VF and clinical information.xlsx")
    photos = visits.loc[visits["photo"].notna(), EYE + ["photo", "years", "camera"]]
    crops = pd.read_csv(out / "automorph_crops.csv").set_index("photo")
    hand, _ = load_cdr(data / "json")
    outlines = {path.stem: path for path in (data / "json").rglob("*.json")}
    rows = []
    for photo in photos["photo"]:
        mask = np.asarray(Image.open(out / "automorph_masks" / f"{photo}.png"))
        cup, disc, problem = heights_from_mask(mask)
        if problem or photo not in hand.index:
            continue
        scale = crops.loc[photo, "side"] / mask.shape[0]
        drawn_disc, drawn_cup = read_outlines(outlines[photo])
        rows.append({"photo": photo, "auto_cup": cup * scale, "auto_disc": disc * scale,
                     "hand_cup": np.ptp(drawn_cup[:, 1]), "hand_disc": np.ptp(drawn_disc[:, 1])})
    table = photos.merge(pd.DataFrame(rows), on="photo")
    table["hand"] = table["hand_cup"] / table["hand_disc"]
    table["auto"] = table["auto_cup"] / table["auto_disc"]
    table["difference"] = table["auto"] - table["hand"]
    return table


def run(data: Path, out: Path) -> dict:
    table = build_table(data, out)
    size = pd.qcut((table["hand"] + table["auto"]) / 2, 3, labels=["small", "medium", "large"])
    first = table.sort_values("years").groupby(EYE).head(1)
    result = {
        "overall": limits(table), "first_photo_of_each_eye": limits(first),
        "cup_or_disc": cup_or_disc(table),
        "by_camera": {name: {**limits(rows), "cup_or_disc": cup_or_disc(rows)}
                      for name, rows in table.groupby("camera")},
        "by_size": {name: limits(rows) for name, rows in table.groupby(size, observed=True)},
        "slope_with_size": slope_with_size(table),
    }
    order = table["difference"].abs().sort_values(ascending=False).index
    table.loc[order].to_csv(out / "agreement.csv", index=False)
    (out / "agreement.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/GRAPE")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs/grape")
    args = parser.parse_args()
    print(json.dumps(run(args.data, args.out), indent=2))
