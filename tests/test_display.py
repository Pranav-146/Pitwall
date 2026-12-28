import subprocess

import pandas as pd
import pytest

from pitwall import display as dp
from pitwall.data import REPO_ROOT

FOLDER = REPO_ROOT / "app" / "data"
T1, T2, H = 202301, 202411, 202502


def files():
    """A small valid set: one training race with an answered and an unanswered stop, one 2025 race."""
    races = pd.DataFrame({"race_id": [T1, T2, H], "set": [dp.TRAINING, dp.TRAINING, dp.HOLDOUT], "year": [2023, 2024, 2025], "laps": [57, 71, 56]})
    cov = pd.DataFrame([(s, c, q, lv) for s in dp.SET_LABELS for c in ("all", "25%", "50%") for q in ("position", "finish gap") for lv in dp.LEVELS],
                       columns=["set", "cut", "quantity", "level"])
    base = ";".join(dp.ALWAYS)
    stops = pd.DataFrame([
        [T1, 1, 30, dp.ANSWERED, None, True, 22, "b", None, 0, False, base],
        [T1, 4, 36, dp.ANSWERED, None, True, 28, "c", None, 2, True, base + ";safety_car;lapped_cars"],
        [T2, 14, 68, dp.ANSWERED, None, True, 36, "a", 65, 1, True, base + ";safety_car;lapped_cars;fastest_lap"],
        [T1, 2, 20, dp.CANT, "traffic", None, None, None, None, None, None, None],
    ], columns=["race_id", "car", "in_lap", "status", "reason", "clear_air", "cut_lap", "verdict", "better_lap", "neutral_laps", "lapped_near", "caveats"])
    gains = stops.loc[stops["status"] == dp.ANSWERED, ["race_id", "car", "in_lap"]].assign(gain=0.1)
    return {"races": races, "replay": pd.DataFrame({"race_id": [T1, H]}), "coverage": cov, "stops": stops, "stop_gains": gains}


def test_valid_files_have_no_problems():
    assert dp.problems(files()) == []


def test_a_2025_stop_is_caught():
    d = files()
    d["stops"].loc[0, "race_id"] = H
    assert any("2025 stop" in p for p in dp.problems(d))
    d = files()
    d["stop_gains"].loc[0, "race_id"] = H
    assert any("stop_gains: a 2025 stop" in p for p in dp.problems(d))


def test_an_unanswered_2025_stop_is_caught_too():
    d = files()
    d["stops"].loc[3, "race_id"] = H
    assert any("2025 stop" in p for p in dp.problems(d))


@pytest.mark.parametrize("col,value,word", [
    ("cut_lap", 40, "outside the 25-50% cuts"),   # after 50% of 57 laps
    ("cut_lap", 10, "outside the 25-50% cuts"),
    ("in_lap", 9, "outside the 25-50% cuts"),
    ("clear_air", False, "without clear air"),
    ("verdict", None, "without a verdict"),
    ("better_lap", 25, "better lap without verdict a"),
])
def test_an_answer_outside_the_limits_is_caught(col, value, word):
    d = files()
    d["stops"][col] = d["stops"][col].astype(object)
    d["stops"].loc[0, col] = value
    assert any(word in p for p in dp.problems(d))


def test_an_unanswered_stop_cant_carry_an_answer():
    for col, value in (("verdict", "b"), ("better_lap", 25), ("caveats", "hindsight")):
        d = files()
        d["stops"][col] = d["stops"][col].astype(object)
        d["stops"].loc[3, col] = value
        assert any("carries an answer" in p for p in dp.problems(d))
    d = files()
    d["stop_gains"] = pd.concat([d["stop_gains"], pd.DataFrame({"race_id": [T1], "car": [2], "in_lap": [20], "gain": [1.0]})])
    assert any("not exactly the answered stops" in p for p in dp.problems(d))


@pytest.mark.parametrize("row", [0, 1, 2])
def test_every_missing_caveat_is_caught(row):
    codes = files()["stops"].loc[row, "caveats"].split(";")
    for gone in codes:
        d = files()
        d["stops"].loc[row, "caveats"] = ";".join(x for x in codes if x != gone)
        assert any("has caveats" in p for p in dp.problems(d)), gone


def test_caveat_rules_and_texts():
    assert dp.caveats_for(1, 1, 1, 0, False) == "hindsight;not_confirmed_2025"
    assert dp.caveats_for(1, 1, 1, 3, True).split(";")[2:] == ["safety_car", "lapped_cars"]
    assert dp.caveats_for(202411, 14, 68, 0, False).endswith("fastest_lap")
    assert "Not confirmed on 2025" in dp.CAVEATS["not_confirmed_2025"] and "80%" in dp.NOT_CONFIRMED and "INCONCLUSIVE" in dp.NOT_CONFIRMED
    assert "not a race forecast" in dp.HINDSIGHT
    assert not any("validated" in x.lower() for x in (*dp.CAVEATS.values(), *dp.SET_LABELS.values(), dp.RANGE_NOTE))


def test_wrong_labels_and_missing_coverage_are_caught():
    d = files()
    d["races"].loc[2, "set"] = dp.TRAINING
    assert any("label doesn't match" in p for p in dp.problems(d))
    d = files()
    d["coverage"] = d["coverage"].iloc[1:]
    assert any("coverage: missing" in p for p in dp.problems(d))


def test_only_the_listed_files_and_size(tmp_path):
    for f in dp.FILES:
        (tmp_path / f).write_text("x\n")
    (tmp_path / "runs.pkl").write_text("x")
    (tmp_path / dp.FILES[0]).unlink()
    found = dp.file_problems(tmp_path)
    assert "unlisted file: runs.pkl" in found and f"missing file: {dp.FILES[0]}" in found


def test_git_ignores_everything_else_in_app_data():
    def ignored(name):
        return subprocess.run(["git", "check-ignore", "-q", "--no-index", name], cwd=REPO_ROOT).returncode == 0
    assert not any(ignored(f"app/data/{f}") for f in dp.FILES)
    assert all(ignored(p) for p in ("app/data/other.csv", "app/data/runs.pkl", "app/data/laps.parquet", "data/raw/x.parquet", "data/processed/x.pkl"))


@pytest.mark.skipif(not FOLDER.exists(), reason="app/data hasn't been built")
def test_the_real_files():
    assert dp.file_problems(FOLDER) == []
    d = dp.load(FOLDER)
    assert (d["stops"]["status"] == dp.ANSWERED).sum() == 41
    assert not any("lap_time" in c.lower() or "laptime" in c.lower() for t in d.values() for c in t.columns)
