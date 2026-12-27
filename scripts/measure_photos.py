"""Measure photos for the tracker. The app runs this in AutoMorph's environment.

It loads the models once, then reads one photo path per line until its input is closed.
For each photo it writes <name>.mask.png and <name>.json beside it.

Usage: python -m scripts.measure_photos --automorph ../AutoMorph
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from scripts.measure_automorph import load_models, load_photo, predict
from scripts.measure_crops import crop
from src.grape.masks import cdr_from_mask


def measure(path: Path, automorph: Path, models: list, device: str) -> dict:
    try:
        _, top, left, side = crop(path, automorph)
        mask = predict(models, load_photo(path, automorph), device)
    except torch.cuda.OutOfMemoryError:
        raise                           # the app starts again on the processor
    except Exception as error:          # one unreadable photo must not stop the others
        return {"vcdr": None, "problem": f"could not be read ({type(error).__name__})"}
    value, problem = cdr_from_mask(mask)
    Image.fromarray(mask).save(path.with_suffix(".mask.png"))
    return {"vcdr": None if np.isnan(value) else float(value), "problem": problem,
            "crop": [int(top), int(left), int(side)]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--automorph", type=Path, required=True)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = parser.parse_args()
    automorph = args.automorph.resolve()
    models = load_models(automorph, args.device)
    print("#ready", flush=True)
    for line in sys.stdin:
        path = Path(json.loads(line))
        result = measure(path, automorph, models, args.device)
        part = path.with_suffix(".part")
        part.write_text(json.dumps(result), encoding="utf-8")
        part.replace(path.with_suffix(".json"))
        print("#done", flush=True)


if __name__ == "__main__":
    main()
