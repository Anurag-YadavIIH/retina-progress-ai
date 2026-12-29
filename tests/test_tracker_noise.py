import numpy as np
import pytest

from src.tracker.noise import judge, limit_for, load_limits, noise_limit

LIMITS = {"same_camera": {"limit": 0.06}, "different_camera": {"limit": 0.08},
          "ratio_range": [0.3, 0.9]}


def visits(*ratios, cameras=None):
    cameras = cameras or ["A"] * len(ratios)
    return [{"vcdr": r, "camera": c} for r, c in zip(ratios, cameras)]


def test_limit_covers_95_percent_and_rounds_up():
    assert noise_limit(np.linspace(-0.1, 0.1, 2001)) == pytest.approx(0.10)
    assert noise_limit([0.05] * 100) == pytest.approx(0.05)
    assert noise_limit([-0.051] * 100) == pytest.approx(0.06)


def test_noise_alone_is_rarely_flagged():
    rng = np.random.default_rng(0)
    readings = 0.5 + rng.normal(0, 0.02, (20000, 2))
    limits = {**LIMITS, "same_camera": {"limit": noise_limit(np.diff(readings[:10000]))}}
    flagged = np.mean([judge(visits(*r), limits).status != "within" for r in readings[10000:]])
    assert flagged <= 0.055


@pytest.mark.parametrize("a,b,expected", [
    ("Canon CR-2", " canon  cr-2 ", 0.06), ("Canon", "Topcon", 0.08),
    ("", "", 0.08), (None, "Canon", 0.08)])
def test_unknown_or_different_cameras_get_the_wider_limit(a, b, expected):
    assert limit_for(a, b, LIMITS) == expected


@pytest.mark.parametrize("ratios,status", [
    ((0.5,), "too_few"), ((), "too_few"),
    ((0.50, 0.56), "within"),            # exactly on the limit
    ((0.50, 0.57), "once"),
    ((0.496, 0.564), "within"),          # shown as 0.50 and 0.56
    ((0.50, 0.44, 0.57), "once"),
    ((0.50, 0.60, 0.61), "repeated"),
    ((0.50, 0.40, 0.39), "repeated"),
    ((0.50, 0.40, 0.60), "once"),        # opposite directions
    ((0.50, 0.70, 0.51), "within"),      # an odd middle photo
])
def test_judge(ratios, status):
    assert judge(visits(*ratios), LIMITS).status == status


def test_camera_change_and_range():
    assert judge(visits(0.5, 0.57, cameras=["A", "B"]), LIMITS).status == "within"
    assert judge(visits(0.2, 0.21), LIMITS).outside_range
    assert not judge(visits(0.5, 0.51), LIMITS).outside_range


def test_saved_limits_are_usable():
    limits = load_limits()
    assert 0 < limits["same_camera"]["limit"] <= limits["different_camera"]["limit"] < 0.2
