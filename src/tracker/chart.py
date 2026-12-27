"""Small line charts as SVG, so the page and the printed report show the same thing."""

from __future__ import annotations

import math

from markupsafe import Markup, escape

W, H = 680, 230
LEFT, RIGHT, TOP, BOTTOM = 48, 24, 26, 34


def ticks(low: float, high: float, wanted: int = 4) -> list[float]:
    raw = (high - low) / wanted
    power = 10 ** math.floor(math.log10(raw))
    step = next(m * power for m in (1, 2, 2.5, 5, 10) if m * power >= raw)
    first = math.ceil(low / step - 1e-9)
    return [round(i * step, 6) for i in range(first, math.floor(high / step + 1e-9) + 1)]


def chart(points: list[tuple[float, float, str]], *, title: str, decimals: int,
          band: list[tuple[float, float]] | None = None, least_span: float) -> Markup:
    """``points`` are (years, value, label). ``band`` holds (years, limit) around the first."""
    if not points:
        return Markup("")
    values = [p[1] for p in points]
    if band:
        values += [points[0][1] + s * limit for _, limit in band for s in (-1, 1)]
    middle, span = (min(values) + max(values)) / 2, max(max(values) - min(values), least_span)
    low, high = middle - span * 0.6, middle + span * 0.6
    end = max(points[-1][0], *(b[0] for b in band or [(0, 0)]), 0.25)

    def x(years):
        return LEFT + 14 + years / end * (W - LEFT - RIGHT - 28)

    def y(value):
        return TOP + (high - value) / (high - low) * (H - TOP - BOTTOM)

    parts = []
    if band:
        first = points[0][1]
        edge = [f"{x(t):.1f},{y(first + limit):.1f}" for t, limit in band]
        edge += [f"{x(t):.1f},{y(first - limit):.1f}" for t, limit in reversed(band)]
        parts.append(f'<polygon class="band" points="{" ".join(edge)}"/>')
    for tick in ticks(low, high):
        parts.append(f'<line class="grid" x1="{LEFT}" x2="{W - RIGHT}" y1="{y(tick):.1f}" '
                     f'y2="{y(tick):.1f}"/><text class="tick" x="{LEFT - 8}" '
                     f'y="{y(tick) + 4:.1f}" text-anchor="end">{tick:g}</text>')
    for tick in ticks(0, end + 0.02, 5):
        parts.append(f'<text class="tick" x="{x(tick):.1f}" y="{H - 12}" '
                     f'text-anchor="middle">{tick:g}</text>')
    if len(points) > 1:
        line = " ".join(f"{x(t):.1f},{y(v):.1f}" for t, v, _ in points)
        parts.append(f'<polyline class="line" points="{line}"/>')
    for number, (t, value, label) in enumerate(points):
        text = f"{label}: {value:.{decimals}f}"
        parts.append(f'<g class="dot" tabindex="0" data-tip="{escape(text)}">'
                     f'<circle class="hit" cx="{x(t):.1f}" cy="{y(value):.1f}" r="14"/>'
                     f'<circle class="mark" cx="{x(t):.1f}" cy="{y(value):.1f}" r="5"/></g>')
        if number in (0, len(points) - 1):
            # The outer labels lean inwards, clear of the axis and the edge.
            side, anchor = (-6, "start") if number == 0 else (6, "end")
            shown = f"{value:.{decimals}f}".replace("-", "\u2212")
            parts.append(f'<text class="value" x="{x(t) + side:.1f}" y="{y(value) - 12:.1f}" '
                         f'text-anchor="{anchor}">{shown}</text>')
    summary = f"{title}. " + "; ".join(f"{p[2]}: {p[1]:.{decimals}f}" for p in points)
    return Markup(f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" '
                  f'aria-label="{escape(summary)}">{"".join(parts)}</svg>')
