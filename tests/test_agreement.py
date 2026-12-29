"""Tests for the agreement check, on made-up data only."""

import numpy as np
import pandas as pd
import pytest

from src.grape.agreement import absolute_icc, cup_or_disc, limits, slope_with_size
from src.grape.masks import heights_from_mask


def photos(cup_noise=0.0, disc_noise=0.0, cup_scale=1.0, disc_scale=1.0, patients=150, seed=0):
    """Two photos per patient. Noise and scale act on AutoMorph's heights only."""
    rng = np.random.default_rng(seed)
    n = 2 * patients
    disc = rng.normal(200, 15, n)
    cup = disc * rng.uniform(.3, .7, n)
    return pd.DataFrame({
        "subject": np.repeat(range(patients), 2), "hand_cup": cup, "hand_disc": disc,
        "auto_cup": cup * cup_scale * np.exp(rng.normal(0, cup_noise, n)),
        "auto_disc": disc * disc_scale * np.exp(rng.normal(0, disc_noise, n))})


def test_absolute_icc_matches_the_published_example():
    # Two columns with a constant gap: perfectly correlated, but not in agreement.
    a = np.array([1.0, 2, 3, 4, 5])
    assert absolute_icc(a, a) == pytest.approx(1)
    # Mean squares are 5 (rows), 2.5 (methods) and 0 (error): 5 / (5 + 2 * 2.5 / 5).
    assert absolute_icc(a, a + 1) == pytest.approx(5 / 6)


def test_known_gap_and_limits_are_recovered():
    result = limits(photos(cup_scale=1.1))
    table = photos(cup_scale=1.1)
    gap = 0.1 * table["hand_cup"] / table["hand_disc"]
    assert result["mean_difference"]["value"] == pytest.approx(gap.mean())
    assert result["upper_limit"]["value"] == pytest.approx(gap.mean() + 1.96 * gap.std())


def test_only_close_methods_are_interchangeable():
    assert limits(photos(cup_noise=.05))["interchangeable"]
    assert not limits(photos(cup_noise=.4))["interchangeable"]
    assert not limits(photos(cup_scale=1.5))["interchangeable"]


@pytest.mark.parametrize("noise, source", [
    ({"cup_noise": .15, "disc_noise": .03}, "cup"),
    ({"cup_noise": .03, "disc_noise": .15}, "disc"),
    ({"cup_noise": .1, "disc_noise": .1}, "unclear"),
])
def test_the_noisy_height_is_named(noise, source):
    assert cup_or_disc(photos(**noise))["main_source"] == source


def test_average_height_gaps_are_separated():
    result = cup_or_disc(photos(cup_noise=.05, disc_scale=.9))
    assert result["disc_height_ratio"]["value"] == pytest.approx(.9)
    assert result["cup_height_ratio"]["value"] == pytest.approx(1, abs=.02)


def test_slope_shows_a_squeezed_range():
    table = photos()
    ratio = table["hand_cup"] / table["hand_disc"]
    table["auto_cup"] = (.5 + .5 * (ratio - .5)) * table["auto_disc"]
    # Halving the spread around 0.5 gives a slope of (0.5 - 1) / 0.75.
    assert slope_with_size(table)["value"] == pytest.approx(-2 / 3)


def test_mask_heights_are_in_mask_pixels():
    classes = np.zeros((300, 300), np.uint8)
    classes[100:160, 100:160] = 1
    classes[110:140, 110:140] = 2
    assert heights_from_mask(classes) == (30, 60, "")
