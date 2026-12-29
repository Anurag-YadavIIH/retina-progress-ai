"""Example eyes from GRAPE, for anyone who has downloaded it and run the AutoMorph steps."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from src.grape.masks import cdr_from_mask
from src.tracker.store import Store


def prepare(data: Path, measured: Path, cache: Path) -> list[dict]:
    """GRAPE eyes with three or more photos. Reads the spreadsheet only the first time."""
    if not (measured / "automorph_crops.csv").exists() or not (data / "CFPs").is_dir():
        return []
    if not cache.exists():
        from src.grape.data import EYE, load_visits
        print("Preparing the example eyes. This happens once.", flush=True)
        _, visits = load_visits(data / "VF and clinical information.xlsx")
        photos = visits[visits["photo"].notna()].sort_values(EYE + ["years"])
        found = [{"key": f"{subject}_{side}", "patient": int(subject),
                  "side": "Right" if side == "OD" else "Left",
                  "visits": [{"photo": v.photo, "years": float(v.years),
                              "camera": v.camera.split(" (")[0], "vision": round(v.ms, 2)}
                             for v in eye.itertuples()]}
                 for (subject, side), eye in photos.groupby(EYE) if len(eye) > 2]
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(found), encoding="utf-8")
    return json.loads(cache.read_text(encoding="utf-8"))


def open_example(example: dict, store: Store, data: Path, measured: Path) -> str:
    """Copy one example into the store with its saved measurements, and return its id."""
    already = next((e for e in store.eyes() if e["example"] == example["key"]), None)
    if already:
        return already["id"]
    with open(measured / "automorph_crops.csv", encoding="utf-8") as handle:
        crops = {row["photo"]: [int(row[k]) for k in ("top", "left", "side")]
                 for row in csv.DictReader(handle)}
    eye = store.create(f"GRAPE patient {example['patient']}", example["side"],
                       vision_label="Mean sensitivity", example=example["key"])
    try:
        for v in example["visits"]:
            visit = store.add_visit(eye["id"], (data / "CFPs" / f"{v['photo']}.jpg").read_bytes(),
                                    years=v["years"], camera=v["camera"], vision=v["vision"])
            source = measured / "automorph_masks" / f"{v['photo']}.png"
            shutil.copy(source, store.path(eye["id"]) / f"{visit['id']}.mask.png")
            value, problem = cdr_from_mask(np.asarray(Image.open(source)))
            store.finish(eye["id"], visit["id"], {
                "vcdr": None if np.isnan(value) else float(value), "problem": problem,
                "crop": crops[v["photo"]]})
    except Exception:
        store.delete_eye(eye["id"])
        raise
    return eye["id"]
