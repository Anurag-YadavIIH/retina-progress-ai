"""The figures behind the limitations section. Run after the two studies.

Usage: python -m scripts.check_limits
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.grape.data import EYE, FOLLOWUP_COLUMNS, VF_COLUMNS, _read_sheet, load_visits
from src.grape.limits import RULES, auc_precision, chance_labels, progression
from src.grape.outlines import load_cdr

ROOT = Path(__file__).resolve().parents[1]


def field_series(book: Path) -> dict:
    """Visit times and point values for every eye, without the two blind-spot points."""
    visits = _read_sheet(book, "Follow-up", FOLLOWUP_COLUMNS)
    visits["years"] = pd.to_numeric(visits["years"])
    points = [c for c in VF_COLUMNS if not (visits[c] == -1).all()]
    return {eye: (rows["years"].to_numpy(float), rows[points].to_numpy(float))
            for eye, rows in visits.groupby(EYE)}


def run(data: Path, out: Path) -> dict:
    book = data / "VF and clinical information.xlsx"
    eyes, visits = load_visits(book)
    eyes = eyes.set_index(EYE)
    series = field_series(book)
    pairs = pd.read_csv(out / "pairs.csv")
    study = list(zip(pairs["subject"], pairs["eye"]))
    photos = visits[visits["photo"].notna()].groupby(EYE)
    two_photos = photos.size()[lambda n: n >= 2].index

    hand, _ = load_cdr(data / "json")
    auto = pd.read_csv(out / "automorph_cdr.csv").set_index("photo")["vcdr"]
    first_two = [photos.get_group(eye).sort_values("years").head(2) for eye in study]
    change = {name: [np.diff(rows["photo"].map(cdr))[0] for rows in first_two]
              for name, cdr in (("hand", hand), ("automorph", auto))}

    def published(index):
        return {rule: int(eyes.loc[index, rule].sum()) for rule in RULES}

    # Which direction of test gives back the published labels?
    direction = {}
    for name, sides in (("one_sided", 1), ("two_sided", 2)):
        ours = np.array([progression(times[None], field, sides)[0]
                         for times, field in series.values()])
        theirs = eyes.loc[list(series), RULES].to_numpy() == 1
        direction[name] = {rule: {"rebuilt": int(ours[:, i].sum()),
                                  "also_published": int((ours & theirs)[:, i].sum())}
                           for i, rule in enumerate(RULES)}

    worse = published(study)["plr2"]
    result = {
        "published_labels": {"all": published(eyes.index), "two_photos": published(two_photos),
                             "study": published(study)},
        "eyes": {"all": len(eyes), "two_photos": len(two_photos), "study": len(study)},
        "test_direction": direction,
        "chance_labels": {"all": chance_labels(list(series.values())),
                          "study": chance_labels([series[eye] for eye in study])},
        "auc_precision": auc_precision(worse, len(study) - worse),
        "median_years": {
            "between_photos": float(np.median([np.diff(r["years"])[0] for r in first_two])),
            "second_photo_to_later_field": float(pairs["years_ahead"].median())},
        "sd_of_change_in_study_eyes": {k: float(np.std(v, ddof=1)) for k, v in change.items()},
    }
    (out / "limits.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/GRAPE")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs/grape")
    args = parser.parse_args()
    print(json.dumps(run(args.data, args.out), indent=2))
