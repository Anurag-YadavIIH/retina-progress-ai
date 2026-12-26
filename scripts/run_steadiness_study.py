"""Compare hand-drawn and AutoMorph vCDR, after scripts.measure_automorph has run.

Usage: python -m scripts.run_steadiness_study
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from src.grape.analysis import build_pairs, compare, label_association
from src.grape.data import EYE, load_visits
from src.grape.outlines import load_cdr
from src.grape.steadiness import compare_steadiness, consecutive_pairs, correlation

ROOT = Path(__file__).resolve().parents[1]


def run(data: Path, out: Path) -> dict:
    eyes, visits = load_visits(data / "VF and clinical information.xlsx")
    hand, _ = load_cdr(data / "json")
    table = pd.read_csv(out / "automorph_cdr.csv", keep_default_na=True).set_index("photo")
    auto = table["vcdr"].dropna()
    missing = set(visits["photo"].dropna()) - set(table.index)
    if missing:
        raise SystemExit(f"{len(missing)} photos have not been measured yet.")

    pairs = consecutive_pairs(visits, {"hand": hand, "automorph": auto})
    photos = visits[visits["photo"].notna()].assign(
        hand=lambda v: v["photo"].map(hand), automorph=lambda v: v["photo"].map(auto))
    first = photos.sort_values("years").groupby(EYE).head(1).merge(
        eyes[EYE + ["rnfl_mean"]], on=EYE)
    first["rnfl_mean"] = pd.to_numeric(first["rnfl_mean"])
    # The scan was taken at the first visit, and both methods are judged on the same eyes.
    first = first[first["years"] == 0].dropna(subset=["hand", "automorph", "rnfl_mean"])

    result = {
        "photos": len(table), "failed": table["problem"].dropna().value_counts().to_dict(),
        "steadiness": compare_steadiness(pairs, "hand", "automorph"),
        "steadiness_same_camera": compare_steadiness(
            pairs[pairs["same_camera"]].reset_index(drop=True), "hand", "automorph"),
        "agreement_with_hand": correlation(photos, "hand", "automorph"),
        "nerve_layer": {name: correlation(first, name, "rnfl_mean")
                        for name in ("hand", "automorph")},
    }
    if result["steadiness"]["automatic_is_steadier"]:
        repeat = build_pairs(eyes, visits, auto)
        result["exploratory_repeat_of_first_study"] = {
            "main": compare(repeat),
            "same_camera_only": compare(repeat[repeat["same_camera"]].reset_index(drop=True)),
            "association_with_plr2": label_association(repeat),
        }
    (out / "steadiness.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/GRAPE")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs/grape")
    args = parser.parse_args()
    print(json.dumps(run(args.data, args.out), indent=2))
