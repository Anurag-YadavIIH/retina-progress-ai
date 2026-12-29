"""Draw the README figure: each eye's ratio on one photo against its next photo.

Usage: python -m scripts.plot_steadiness   (after scripts.measure_automorph)
"""

import argparse
from pathlib import Path

import matplotlib
import pandas as pd

from src.grape.data import load_visits
from src.grape.outlines import load_cdr
from src.grape.steadiness import consecutive_pairs, icc

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SURFACE, INK, MUTED, GRID = "#ffffff", "#191919", "#666666", "#e7e7e7"
PANELS = (("hand", "Outlined by hand", "#257de0"), ("automorph", "Measured by AutoMorph", "#f47230"))


def draw(pairs: pd.DataFrame, path: Path) -> None:
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "text.color": INK})
    figure, axes = plt.subplots(1, 2, figsize=(10, 5.6), sharex=True, sharey=True,
                                facecolor=SURFACE)
    for axis, (name, title, colour) in zip(axes, PANELS):
        first, second = pairs[f"{name}_1"], pairs[f"{name}_2"]
        axis.set_facecolor(SURFACE)
        axis.plot([.15, 1], [.15, 1], color=MUTED, linewidth=1, zorder=1)
        axis.scatter(first, second, s=52, color=colour, edgecolors=SURFACE, linewidths=1.2,
                     zorder=2)
        axis.set_title(f"{title}\nrepeatability {icc(first.to_numpy(), second.to_numpy()):.2f}",
                       loc="left", fontsize=13, color=INK)
        axis.set(xlim=(.15, 1), ylim=(.15, 1), aspect="equal")
        axis.set_xlabel("Cup-to-disc ratio on one photo", color=MUTED)
        axis.grid(color=GRID, linewidth=.8)
        axis.set_axisbelow(True)
        axis.tick_params(colors=MUTED, length=0, labelleft=True)
        for side in axis.spines.values():
            side.set_visible(False)
    axes[0].set_ylabel("Same eye, next photo", color=MUTED)
    axes[1].text(.175, .185, "line = no change", color=MUTED, fontsize=10, rotation=45,
                 rotation_mode="anchor", va="bottom")
    figure.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=150, facecolor=SURFACE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/GRAPE")
    parser.add_argument("--measured", type=Path, default=ROOT / "outputs/grape/automorph_cdr.csv")
    parser.add_argument("--out", type=Path, default=ROOT / "docs/images/steadiness.png")
    args = parser.parse_args()
    _, visits = load_visits(args.data / "VF and clinical information.xlsx")
    automorph = pd.read_csv(args.measured).set_index("photo")["vcdr"].dropna()
    pairs = consecutive_pairs(visits, {"hand": load_cdr(args.data / "json")[0],
                                       "automorph": automorph})
    draw(pairs, args.out)
    print(f"{len(pairs)} pairs drawn in {args.out}")
