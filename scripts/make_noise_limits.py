"""Work out the tracker's noise limits from GRAPE, and check them on held-out patients.

Usage: python -m scripts.make_noise_limits
"""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from src.grape.data import EYE, load_visits
from src.grape.steadiness import consecutive_pairs
from src.tracker.noise import LIMITS_FILE, change_between, judge, noise_limit

ROOT = Path(__file__).resolve().parents[1]


def held_out_rate(pairs: pd.DataFrame, repeats: int = 20) -> float:
    """Share of changes beyond the limit when the limit comes from other patients."""
    rates = []
    for seed in range(repeats):
        folds = GroupKFold(n_splits=5, shuffle=True, random_state=seed)
        beyond = 0
        for train, test in folds.split(pairs, groups=pairs["subject"]):
            beyond += (pairs["change"].iloc[test].abs().round(6)
                       > noise_limit(pairs["change"].iloc[train])).sum()
        rates.append(beyond / len(pairs))
    return float(np.mean(rates))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/GRAPE")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs/grape")
    args = parser.parse_args()
    _, visits = load_visits(args.data / "VF and clinical information.xlsx")
    ratio = pd.read_csv(args.out / "automorph_cdr.csv").set_index("photo")["vcdr"].dropna()
    pairs = consecutive_pairs(visits, {"m": ratio})
    pairs["change"] = [change_between(a, b) for a, b in zip(pairs["m_1"], pairs["m_2"])]

    limits = {"source": "AutoMorph on consecutive GRAPE photos",
              "coverage": 0.95,
              "ratio_range": [float(np.floor(ratio.min() * 100) / 100),
                              float(np.ceil(ratio.max() * 100) / 100)]}
    for name, rows in (("same_camera", pairs[pairs["same_camera"]]),
                       ("different_camera", pairs[~pairs["same_camera"]])):
        limits[name] = {"limit": noise_limit(rows["change"]), "pairs": len(rows),
                        "patients": int(rows["subject"].nunique()),
                        "held_out_share_beyond": round(held_out_rate(rows), 3)}
    LIMITS_FILE.write_text(json.dumps(limits, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(limits, indent=2))

    photos = visits[visits["photo"].notna()].assign(vcdr=lambda v: v["photo"].map(ratio))
    photos = photos.dropna(subset=["vcdr"]).sort_values(EYE + ["years"])
    found = Counter()
    for _, eye in photos.groupby(EYE):
        result = judge(eye[["vcdr", "camera"]].to_dict("records"), limits)
        found[result.status, "" if not result.change else
              "larger" if result.change > 0 else "smaller"] += 1
        found["eyes with 3 or more photos", ""] += len(eye) > 2
    print("What the rule says about the GRAPE eyes:")
    for (status, direction), count in sorted(found.items()):
        print(f"  {status} {direction}: {count}")


if __name__ == "__main__":
    main()
