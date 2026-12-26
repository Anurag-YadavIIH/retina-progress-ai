"""Tests for the steadiness study, on made-up data only."""

import numpy as np
import pandas as pd
import pytest

from src.grape.masks import cdr_from_mask
from src.grape.steadiness import compare_steadiness, consecutive_pairs, icc


def mask(cup=(110, 140), disc=(100, 160)):
    classes = np.zeros((300, 300), np.uint8)
    classes[disc[0]:disc[1], 100:160] = 1
    classes[cup[0]:cup[1], 110:140] = 2
    return classes


def test_ratio_counts_the_cup_as_part_of_the_disc():
    assert cdr_from_mask(mask()) == (0.5, "")


def test_stray_specks_do_not_change_the_ratio():
    classes = mask()
    classes[5:8, 5:8] = 1
    classes[290:293, 5:8] = 2
    assert cdr_from_mask(classes) == (0.5, "")


@pytest.mark.parametrize("classes, reason", [
    (np.zeros((300, 300), np.uint8), "no disc"),
    (np.where(mask() == 2, 1, mask()), "no cup"),
    (mask(disc=(50, 200)), "disc too large"),
    (mask(cup=(100, 160)), "cup not smaller than disc"),
])
def test_unusable_masks_give_a_reason(classes, reason):
    value, problem = cdr_from_mask(classes)
    assert np.isnan(value) and problem == reason


def test_icc_is_one_for_perfect_repeats_and_near_zero_for_unrelated_values():
    rng = np.random.default_rng(0)
    a, b = rng.normal(size=(2, 5000))
    assert icc(a, a) == pytest.approx(1)
    assert abs(icc(a, b)) < 0.05


def test_pairs_need_both_methods_on_both_photos_of_one_eye():
    visits = pd.DataFrame({
        "subject": [1, 1, 1, 1, 2], "eye": "OD", "years": [0, 1, 2, 3, 0],
        "photo": ["a", "b", "c", "d", "e"], "camera": ["X", "X", "Y", "Y", "Y"]})
    hand = pd.Series({"a": .5, "b": .6, "c": .7, "d": .8, "e": .9})
    pairs = consecutive_pairs(visits, {"hand": hand, "auto": hand.drop("d")})
    assert pairs[["hand_1", "hand_2"]].values.tolist() == [[.5, .6], [.6, .7]]
    assert pairs["same_camera"].tolist() == [True, False]


def made_up(hand_noise, auto_noise, squeeze=1.0, seed=0):
    rng = np.random.default_rng(seed)
    truth = np.repeat(rng.normal(.5, .15, 80), 2)
    pairs = pd.DataFrame({"subject": np.repeat(range(80), 2)})
    for name, noise, scale in (("hand", hand_noise, 1), ("auto", auto_noise, squeeze)):
        for time in (1, 2):
            pairs[f"{name}_{time}"] = .5 + scale * (truth - .5) + rng.normal(0, noise, 160)
    return pairs


def test_a_steadier_method_is_recognised():
    assert compare_steadiness(made_up(.09, .03), "hand", "auto")["automatic_is_steadier"]


def test_a_method_that_barely_varies_is_not_called_steadier():
    result = compare_steadiness(made_up(.09, .03, squeeze=.1), "hand", "auto")
    assert result["auto"]["sd_of_change"] < result["hand"]["sd_of_change"]
    assert not result["automatic_is_steadier"]
