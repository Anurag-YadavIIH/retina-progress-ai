"""Measure vCDR on every GRAPE photo with AutoMorph's disc and cup models.

Run it in AutoMorph's own environment. It only reads from the AutoMorph folder, can be
stopped, and carries on where it left off.

Usage: python -m scripts.measure_automorph --automorph ../AutoMorph [--device cpu]
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from src.grape.masks import cdr_from_mask

ROOT = Path(__file__).resolve().parents[1]
MODELS = (28, 30, 32, 34, 36, 38, 40, 42)
SIZE = 512


def load_models(automorph: Path, device: str) -> list:
    sys.path.insert(0, str(automorph / "M2_lwnet_disc_cup"))
    from models.get_model import get_arch
    models = []
    for number in MODELS:
        path = (automorph / "M2_lwnet_disc_cup/experiments/wnet_All_three_1024_disc_cup"
                / str(number) / "model_checkpoint.pth")
        model = get_arch("wnet", n_classes=3)
        model.load_state_dict(torch.load(path, map_location="cpu")["model_state_dict"])
        models.append(model.to(device).eval())
    return models


def load_photo(path: Path, automorph: Path) -> torch.Tensor:
    """Crop to the eye with AutoMorph's code, then resize as its loader does."""
    if str(automorph / "M0_Preprocess") not in sys.path:
        sys.path.insert(0, str(automorph / "M0_Preprocess"))
    import fundus_prep
    image = fundus_prep.imread(str(path))
    image = fundus_prep.process_without_gb(image, image, [], [], [])[0]
    image = Image.fromarray(image).resize((SIZE, SIZE), Image.BILINEAR)
    return torch.from_numpy(np.asarray(image).copy()).permute(2, 0, 1).float() / 255


@torch.no_grad()
def predict(models: list, photo: torch.Tensor, device: str) -> np.ndarray:
    batch = photo[None].to(device)
    average = sum(torch.softmax(model(batch)[1], dim=1) for model in models) / len(models)
    return average.argmax(dim=1)[0].cpu().numpy().astype(np.uint8)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--automorph", type=Path, required=True)
    parser.add_argument("--photos", type=Path, default=ROOT / "data/raw/GRAPE/CFPs")
    parser.add_argument("--out", type=Path, default=ROOT / "outputs/grape")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    masks = args.out / "automorph_masks"
    masks.mkdir(parents=True, exist_ok=True)
    photos = sorted(args.photos.glob("*.jpg"))[:args.limit]
    todo = [p for p in photos if not (masks / f"{p.stem}.png").exists()]
    print(f"{len(photos)} photos, {len(todo)} still to measure", flush=True)
    models = load_models(args.automorph.resolve(), args.device) if todo else []
    for count, path in enumerate(todo, 1):
        mask = predict(models, load_photo(path, args.automorph.resolve()), args.device)
        part = masks / f"{path.stem}.part"
        Image.fromarray(mask).save(part, format="PNG")
        part.replace(masks / f"{path.stem}.png")
        if count % 25 == 0:
            print(f"{count}/{len(todo)}", flush=True)

    with open(args.out / "automorph_cdr.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["photo", "vcdr", "problem"])
        for path in photos:
            value, problem = cdr_from_mask(np.asarray(Image.open(masks / f"{path.stem}.png")))
            writer.writerow([path.stem, value, problem])


if __name__ == "__main__":
    main()
