"""Draw the README's charts and the strip of outlined photos from the saved results.

Usage: python -m scripts.plot_readme   (after the study scripts have run)
"""

import argparse
import csv
import json
import tempfile
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from PIL import Image

from src.grape.data import load_visits
from src.grape.steadiness import consecutive_pairs
from src.tracker.noise import change_between, load_limits
from src.tracker.outlines import close_up, markings, path_points

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SURFACE, INK, MUTED, GRID = "#ffffff", "#191919", "#666666", "#e7e7e7"
# Blue is always the hand outlines and orange always AutoMorph, as in steadiness.png.
HAND, AUTO = "#257de0", "#f47230"
# Both AutoMorph and the ophthalmologist's outlines show this eye's ratio rising.
EXAMPLE = (4, "OS")


def clean(axis, grid: str) -> None:
    axis.set_facecolor(SURFACE)
    axis.grid(axis=grid, color=GRID, linewidth=.8)
    axis.set_axisbelow(True)
    axis.tick_params(colors=MUTED, length=0)
    for side in axis.spines.values():
        side.set_visible(False)


def save(figure, path: Path) -> None:
    figure.savefig(path, dpi=150, facecolor=SURFACE, bbox_inches="tight", pad_inches=.12)
    plt.close(figure)


def noise(pairs: pd.DataFrame, limits: dict, path: Path) -> None:
    """How much the ratio changes between two photos in a row, with the limits."""
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharex=True, sharey=True)
    panels = (("same_camera", "Same camera", True), ("different_camera", "Different cameras", False))
    for axis, (key, title, same) in zip(axes, panels):
        rows = pairs[pairs["same_camera"] == same]
        change = [change_between(a, b) for a, b in zip(rows["m_1"], rows["m_2"])]
        steps, counts = np.unique(np.round(np.array(change) * 100).astype(int), return_counts=True)
        limit = limits[key]["limit"]
        beyond = np.abs(steps) > round(limit * 100)
        axis.axvspan(-limit - .005, limit + .005, color="#f3f2ee", zorder=0)
        axis.bar(steps / 100, counts, width=.0085,
                 color=np.where(beyond, AUTO, "#8f8d87"), zorder=2)
        inside = counts[~beyond].sum() / counts.sum()
        axis.set_title(f"{title}\n{inside:.0%} of {counts.sum()} changes are within {limit}",
                       loc="left", fontsize=13)
        axis.set_xlabel("Change in ratio from one photo to the next", color=MUTED)
        axis.set_xlim(-.235, .235)
        axis.tick_params(labelleft=True)
        clean(axis, "y")
    axes[0].set_ylabel("Pairs of photos", color=MUTED)
    # Point at one of the coloured bars, so colour is not the only sign.
    axes[1].annotate("beyond the limit", xy=(.175, 1.4), xytext=(.155, 8), color=MUTED,
                     ha="center", arrowprops={"arrowstyle": "-", "color": MUTED})
    figure.tight_layout(w_pad=3)
    save(figure, path)


def prediction(rows: list[tuple[str, str, dict]], path: Path) -> None:
    """Average error of the two models, from zero, for each way of measuring."""
    figure, axis = plt.subplots(figsize=(10, 3.7))
    names, place = [], 0.0
    for title, colour, result in rows:
        pale = 1 - .4 * (1 - np.array(to_rgb(colour)))
        for label, key, shade in (("without the change", "mae_a_db", pale),
                                  ("with the change", "mae_b_db", colour)):
            axis.barh(place, result[key], height=.62, color=[shade], zorder=2)
            axis.text(result[key] + .02, place, f"{result[key]:.3f} dB", va="center")
            names.append((place, f"{title}, {label}"))
            place += .72
        place += .45
    axis.set_yticks([p for p, _ in names], [n for _, n in names])
    axis.invert_yaxis()
    axis.set_xlim(0, 1.95)
    axis.set_xticks([0, .5, 1, 1.5])
    axis.set_xlabel("Average error when predicting later vision (lower is better)", color=MUTED)
    axis.set_title("Knowing how the ratio changed did not make the prediction better",
                   loc="left", fontsize=13, pad=12)
    clean(axis, "x")
    axis.tick_params(axis="y", colors=INK)
    figure.tight_layout()
    save(figure, path)


def agreement(table: pd.DataFrame, overall: dict, path: Path) -> None:
    """Difference between the methods against their average, one dot per photo."""
    figure, axis = plt.subplots(figsize=(10, 5))
    low, middle, high = (overall[k]["value"] for k in
                         ("lower_limit", "mean_difference", "upper_limit"))
    axis.axhspan(low, high, color="#f3f2ee", zorder=0)
    axis.scatter((table["hand"] + table["auto"]) / 2, table["difference"], s=34,
                 color="#6a4ce2", alpha=.55, edgecolors=SURFACE, linewidths=.6, zorder=3)
    axis.axhline(0, color=MUTED, linewidth=1, zorder=2)
    right = 1.0
    for value, text in ((high, f"{high:+.2f}"), (middle, f"average {middle:+.2f}"),
                        (low, f"{low:+.2f}".replace("-", "\u2212"))):
        axis.axhline(value, color=INK, linewidth=1.2, linestyle="--", zorder=2)
        axis.text(right + .005, value, text, va="center")
    axis.text(right + .005, -.006, "no difference", va="top", color=MUTED)
    axis.set_xlim(.15, right)
    axis.set_xlabel("Average of the two ratios", color=MUTED)
    axis.set_ylabel("AutoMorph minus hand", color=MUTED)
    axis.set_title(f"The two methods can differ by 0.2 on the same photo ({len(table)} photos)",
                   loc="left", fontsize=13, pad=12)
    clean(axis, "y")
    figure.tight_layout()
    save(figure, path)


def strip(photos: Path, measured: Path, visits: pd.DataFrame, ratio: pd.Series,
          path: Path) -> None:
    """The example eye at each visit, with the outlines the tracker shows."""
    with open(measured / "automorph_crops.csv", encoding="utf-8") as handle:
        crops = {r["photo"]: [int(r[k]) for k in ("top", "left", "side")]
                 for r in csv.DictReader(handle)}
    eye = visits[(visits["subject"] == EXAMPLE[0]) & (visits["eye"] == EXAMPLE[1])]
    years = eye.dropna(subset=["photo"]).set_index("photo")["years"].sort_values()
    figure, axes = plt.subplots(1, len(years), figsize=(10, 3.95))
    for axis, (photo, year) in zip(axes, years.items()):
        mask = np.asarray(Image.open(measured / f"automorph_masks/{photo}.png"))
        with tempfile.TemporaryDirectory() as folder:
            view = Path(folder) / "view.jpg"
            paths = close_up(photos / f"{photo}.jpg", mask, crops[photo], view)
            axis.imshow(np.asarray(Image.open(view)))
        colours = {"disc": "#ffffff", "cup": "#7df9ff"}
        marks = markings(paths["disc"], paths["cup"], True)
        for name, outline in marks["lines"]:
            line = path_points(outline)
            if name == "disc":
                axis.fill(*line.T, fill=False, edgecolor=colours[name], linewidth=1.1)
            else:
                axis.plot(*line[::4].T, ".", color=colours[name], markersize=2.8,
                          markeredgewidth=0)
        for name, x, top, bottom in marks["bars"]:
            axis.plot([x - 5, x + 5, x, x, x - 5, x + 5], [top, top, top, bottom, bottom, bottom],
                      color=colours[name], linewidth=1.1)
        when = f"{year:.1f} years later" if year else "First visit"
        axis.set_title(f"{when}\nratio {ratio[photo]:.2f}",
                       loc="left", fontsize=13)
        axis.set_axis_off()
    figure.tight_layout(w_pad=1.2)
    save(figure, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/GRAPE")
    parser.add_argument("--measured", type=Path, default=ROOT / "outputs/grape")
    parser.add_argument("--out", type=Path, default=ROOT / "docs/images")
    args = parser.parse_args()
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "text.color": INK})

    def read(name):
        return json.loads((args.measured / name).read_text(encoding="utf-8"))

    _, visits = load_visits(args.data / "VF and clinical information.xlsx")
    ratio = pd.read_csv(args.measured / "automorph_cdr.csv").set_index("photo")["vcdr"].dropna()
    noise(consecutive_pairs(visits, {"m": ratio}), load_limits(), args.out / "noise.png")
    prediction([("By hand", HAND, read("results.json")["main"]),
                ("By AutoMorph", AUTO,
                 read("steadiness.json")["exploratory_repeat_of_first_study"]["main"])],
               args.out / "prediction.png")
    agreement(pd.read_csv(args.measured / "agreement.csv"), read("agreement.json")["overall"],
              args.out / "agreement.png")
    strip(args.data / "CFPs", args.measured, visits, ratio, args.out / "outlines.png")
    print(f"Four pictures drawn in {args.out}")
