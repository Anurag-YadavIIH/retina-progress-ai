"""Tests for the limitation figures, on made-up data only."""

import numpy as np
import pytest

from src.grape.limits import auc_error, auc_precision, chance_labels, progression

YEARS = np.array([0.0, 1.0, 2.0, 3.0])


def falling(points, noise=0.05, seed=0):
    """Ten test points over four visits, of which ``points`` lose 2 dB a year."""
    field = 25 + np.random.default_rng(seed).normal(0, noise, (4, 10))
    field[:, :points] -= 2 * YEARS[:, None]
    return field


def test_rules_count_falling_points_only():
    assert progression(YEARS[None], falling(2))[0].tolist()[:2] == [True, False]
    assert progression(YEARS[None], falling(3))[0].tolist() == [True, True, True]
    rising = 50 - falling(10)
    assert not progression(YEARS[None], rising)[0].any()


def test_two_sided_rule_is_stricter():
    rng = np.random.default_rng(2)
    eyes = [rng.normal(25, 2, (4, 59)) for _ in range(500)]
    one, two = (np.array([progression(YEARS[None], eye, sides)[0] for eye in eyes])
                for sides in (1, 2))
    assert not (two & ~one).any()
    assert two.sum() < one.sum()


def test_points_that_never_change_are_not_worse():
    assert not progression(YEARS[None], np.full((4, 10), 20.0))[0].any()


def test_pure_noise_is_labelled_at_the_rate_theory_gives():
    # 59 independent points at 0.01 each: 11.8% of eyes have two or more, 2.1% three or
    # more. The MD rule is one test at 0.05.
    none, one = 0.99 ** 59, 59 * 0.01 * 0.99 ** 58
    two = 59 * 58 / 2 * 0.01 ** 2 * 0.99 ** 57
    theory = np.array([1 - none - one, 1 - none - one - two, 0.05])
    rng = np.random.default_rng(1)
    eyes = [rng.normal(25, 2, (4, 59)) for _ in range(4000)]

    real = np.mean([progression(YEARS[None], eye)[0] for eye in eyes], axis=0)
    assert np.all(np.abs(real - theory) < 4 * np.sqrt(theory * (1 - theory) / len(eyes)))

    result = chance_labels([(YEARS, eye) for eye in eyes[:1000]], shuffles=50)
    shuffled = np.array([result[rule]["by_chance"] for rule in ("plr2", "plr3", "md")]) / 1000
    assert shuffled == pytest.approx(theory, abs=0.015)
    # Chance alone falls inside the reported range on average, so the range is not too low.
    low, high = result["plr2"]["by_chance_95"]
    assert low < 1000 * theory[0] < high


def test_real_worsening_stands_out_from_chance():
    series = [(YEARS, falling(5, seed=s)) for s in range(30)]
    result = chance_labels(series, shuffles=200)
    assert result["plr2"]["rebuilt"] == 30
    assert result["plr2"]["by_chance"] < 10


def test_auc_error_matches_the_rank_test_when_there_is_no_signal():
    # At AUC 0.5 the formula reduces to the exact Mann-Whitney variance.
    assert auc_error(0.5, 15, 112) == pytest.approx(np.sqrt(128 / (12 * 15 * 112)))


def test_more_worsening_eyes_give_a_tighter_answer():
    small, large = auc_precision(15, 112), auc_precision(150, 1120)
    assert large["margin"] < small["margin"]
    assert 0.5 < large["smallest_auc_found"] < small["smallest_auc_found"] < 1
