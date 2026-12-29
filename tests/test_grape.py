"""Tests for the GRAPE study, on made-up data only."""

import json

import numpy as np
import pandas as pd
import pytest

from scripts.run_grape_study import run
from src.grape.analysis import MODEL_B, build_pairs, compare, out_of_fold_errors
from src.grape.data import N_VF, VF_COLUMNS, load_visits, mean_sensitivity
from src.grape.outlines import load_cdr, read_outlines, vertical_cdr

BLIND = [20, 40]


def field(level):
    values = np.full(N_VF, float(level))
    values[BLIND] = -1
    return list(values)


def ellipse(height, points=200):
    t = np.linspace(0, 2 * np.pi, points, endpoint=False)
    return np.column_stack([200 + height * 0.45 * np.cos(t), 200 + height / 2 * np.sin(t)])


def outline_file(path, cdr):
    shapes = [{"label": name, "points": ellipse(size).tolist(), "shape_type": "polygon"}
              for name, size in (("OD", 100), ("OC", 100 * cdr))]
    path.write_text(json.dumps({"shapes": shapes}), encoding="utf-8")


def make_dataset(folder, effect, patients=60, repeat_first=True, seed=0):
    """Both eyes of each patient, four yearly visits. ``effect`` is how many dB are
    lost by the last visit per 0.1 of yearly vCDR growth."""
    rng = np.random.default_rng(seed)
    (folder / "json").mkdir()
    baseline, followup = [], []
    for subject in range(1, patients + 1):
        for eye in ("OD", "OS"):
            start, growth, level = rng.uniform(.4, .6), rng.uniform(0, .1), rng.uniform(15, 28)
            for visit in range(4):
                photo = f"{subject}_{eye}_{visit}"
                seen = level - (effect * growth * 10 if visit == 3 else 0) + rng.normal(0, .3)
                if visit < 2:
                    outline_file(folder / "json" / f"{photo}.json", start + growth * visit)
                name = f"{photo}.jpg" if visit < 2 else "/"
                shared = [name, "CR-2", "1611x1611"] + field(seen)
                if visit == 0:
                    baseline.append([subject, eye, 50, "F", 15, 540, 4, int(growth > .07), 0, 0,
                                     "OAG", 90, 100, 70, 110, 60] + shared)
                if visit > 0 or repeat_first:
                    followup.append([subject, eye, visit, float(visit), 15] + shared)
    with pd.ExcelWriter(folder / "VF and clinical information.xlsx") as book:
        for sheet, rows in (("Baseline", baseline), ("Follow-up", followup)):
            header = [["Subject Number"] + ["x"] * (len(rows[0]) - 1)]
            pd.DataFrame(header + rows).to_excel(book, sheet_name=sheet, header=False, index=False)
    return folder


def test_vertical_cdr_uses_height_not_width():
    disc = np.array([[0, 0], [300, 0], [300, 100], [0, 100]])
    cup = np.array([[0, 20], [10, 20], [10, 80], [0, 80]])
    assert vertical_cdr(disc, cup) == pytest.approx(0.6)


def test_swapped_outlines_are_rejected():
    with pytest.raises(ValueError):
        vertical_cdr(ellipse(50), ellipse(100))


def test_bad_outline_files_are_listed_not_hidden(tmp_path):
    outline_file(tmp_path / "1_OD_1.json", 0.5)
    (tmp_path / "1_OS_1.json").write_text(json.dumps({"shapes": []}))
    cdr, problems = load_cdr(tmp_path)
    assert cdr["1_OD_1"] == pytest.approx(0.5, abs=0.01)
    assert list(problems) == ["1_OS_1"]


def test_cup_listed_first_is_read_correctly(tmp_path):
    path = tmp_path / "66_OD_1.json"
    outline_file(path, 0.4)
    content = json.loads(path.read_text())
    content["shapes"].reverse()
    path.write_text(json.dumps(content))
    assert vertical_cdr(*read_outlines(path)) == pytest.approx(0.4, abs=0.01)


def test_unknown_label_is_an_error(tmp_path):
    path = tmp_path / "a.json"
    path.write_text(json.dumps({"shapes": [{"label": "vessel", "points": [[0, 0]]}]}))
    with pytest.raises(ValueError):
        read_outlines(path)


def test_mean_sensitivity_drops_blind_spot_and_counts_unseen_as_zero():
    rows = [field(20), field(20)]
    rows[0][0] = -1
    result = mean_sensitivity(pd.DataFrame(rows, columns=VF_COLUMNS))
    assert result.tolist() == pytest.approx([20 * 58 / 59, 20])


@pytest.mark.parametrize("repeat_first", [True, False])
def test_first_visit_is_counted_once(tmp_path, repeat_first):
    eyes, visits = load_visits(
        make_dataset(tmp_path, 0, patients=5, repeat_first=repeat_first)
        / "VF and clinical information.xlsx")
    assert (len(eyes), len(visits)) == (10, 40)
    assert (visits.groupby(["subject", "eye"])["years"].min() == 0).all()


def test_pairs_only_use_information_from_before_the_outcome():
    visits = pd.DataFrame({
        "subject": 1, "eye": "OD", "years": [0.0, 0.3, 1.0, 2.0],
        "photo": ["a", "b", "c", "d"], "camera": "X", "ms": [25.0, 25.0, 24.0, 20.0]})
    eyes = pd.DataFrame({"subject": [1], "eye": ["OD"], "age": [50], "plr2": [1]})
    cdr = pd.Series({"a": .5, "b": .9, "c": .6, "d": .9})
    pair = build_pairs(eyes, visits, cdr).iloc[0]
    # b is too soon after a, and d is the outcome visit itself.
    assert pair["vcdr_per_year"] == pytest.approx(0.1)
    assert (pair["ms_second"], pair["ms_last"], pair["years_ahead"]) == (24, 20, 1)


def test_eye_without_a_later_field_test_is_left_out():
    visits = pd.DataFrame({"subject": 1, "eye": "OD", "years": [0.0, 1.0],
                           "photo": ["a", "b"], "camera": "X", "ms": [25.0, 24.0]})
    eyes = pd.DataFrame({"subject": [1], "eye": ["OD"], "age": [50], "plr2": [0]})
    assert build_pairs(eyes, visits, pd.Series({"a": .5, "b": .6})).empty


def test_both_eyes_of_a_patient_stay_in_the_same_fold(monkeypatch):
    seen = []

    class Spy:
        def fit(self, x, y):
            self.train = set(x[:, 0])
            return self

        def predict(self, x):
            seen.append(self.train & set(x[:, 0]))
            return np.zeros(len(x))

    monkeypatch.setattr("src.grape.analysis.make_pipeline", lambda *steps: Spy())
    pairs = pd.DataFrame({"subject": np.repeat(range(20), 2), "ms_last": 1.0})
    out_of_fold_errors(pairs, ["subject"], repeats=2)
    assert len(seen) == 10 and not any(seen)


def test_whole_run_finds_a_real_effect(tmp_path):
    result = run(make_dataset(tmp_path, effect=5), tmp_path / "out")
    assert result["data"]["eyes_used"] == 120
    assert result["main"]["change_helps"] and result["main"]["gain_db"] > 0.5
    assert (tmp_path / "out" / "results.json").exists()


def test_false_alarms_are_rare_when_change_is_only_noise():
    rng = np.random.default_rng(1)
    alarms = 0
    for seed in range(20):
        pairs = pd.DataFrame(rng.normal(size=(120, len(MODEL_B))), columns=MODEL_B)
        pairs["subject"] = np.repeat(range(60), 2)
        pairs["ms_last"] = pairs["ms_second"] + rng.normal(size=120)
        alarms += compare(pairs, seed=seed)["change_helps"]
    assert alarms <= 2
