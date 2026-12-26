"""Run the GRAPE study and save the results.

Usage: python -m scripts.run_grape_study
"""

import argparse
import json
from pathlib import Path

from src.grape.analysis import build_pairs, compare, label_association
from src.grape.data import load_visits
from src.grape.outlines import load_cdr

ROOT = Path(__file__).resolve().parents[1]


def run(data: Path, out: Path) -> dict:
    eyes, visits = load_visits(data / "VF and clinical information.xlsx")
    cdr, problems = load_cdr(data / "json")
    named = set(visits["photo"].dropna())
    pairs = build_pairs(eyes, visits, cdr)
    if pairs.empty:
        raise SystemExit("No eye has two measured photos and a later field test.")
    result = {
        "data": {
            "eyes": len(eyes), "visits": len(visits), "photos_listed": len(named),
            "photos_measured": len(cdr), "outline_files_rejected": problems,
            "photos_without_outline": sorted(named - set(cdr.index)),
            "eyes_used": len(pairs), "eyes_left_out": len(eyes) - len(pairs),
        },
        "main": compare(pairs),
        "same_camera_only": compare(pairs[pairs["same_camera"]].reset_index(drop=True)),
        "association_with_plr2": label_association(pairs),
        "share_of_eyes_with_falling_vcdr": float((pairs["vcdr_per_year"] < 0).mean()),
    }
    out.mkdir(parents=True, exist_ok=True)
    pairs.to_csv(out / "pairs.csv", index=False)
    (out / "results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/GRAPE")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs/grape")
    args = parser.parse_args()
    print(json.dumps(run(args.data, args.out), indent=2))
