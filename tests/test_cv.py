import pandas as pd
import pytest

from pitwall import cv
from pitwall.models import Flat, Linear
from synthetic import synthetic_race


def races(noise=0.0):
    return pd.concat(
        [synthetic_race(r, track=f"T{r % 2}", noise=noise, seed=r) for r in (1, 2, 3, 4)],
        ignore_index=True,
    )


SPECS = [cv.Spec("flat", Flat), cv.Spec("linear", lambda: Linear(quadratic=False), absolute=True)]


def test_linear_is_exact_on_noise_free_races_and_flat_is_not():
    result = cv.run(races(), SPECS)
    summary = cv.summary(result)
    pre = summary[(summary["Metric"] == "degradation") & (summary["Mode"] == "pre") & (summary["Cut"] == "all")]
    mae = pre.set_index("Model")["RaceMAE"]
    assert mae["linear"] == pytest.approx(0.0, abs=1e-6)
    assert mae["flat"] > 0.1
    steps = summary[(summary["Metric"] == "step") & (summary["Mode"] == "pre") & (summary["Cut"] == "all")]
    # Synthetic fuel is exactly the fixed 3s, so the fuel-free linear step is exact too.
    assert steps.set_index("Model")["RaceMAE"]["linear"] == pytest.approx(0.0, abs=1e-6)


def test_a_held_out_race_never_feeds_its_own_fold():
    table = races(noise=0.2)
    changed = table.copy()
    changed.loc[changed["RaceId"] == 1, "LapTimeSeconds"] += 7.0  # held-out race 1 shifted
    fold_a = cv.fold(table[table["RaceId"] != 1], table[table["RaceId"] == 1], SPECS, set())
    fold_b = cv.fold(changed[changed["RaceId"] != 1], changed[changed["RaceId"] == 1], SPECS, set())
    # Degradation and steps are relative, so a constant shift of the held-out race changes nothing.
    a = pd.DataFrame(fold_a).query("Metric != 'absolute'")["SumAbs"]
    b = pd.DataFrame(fold_b).query("Metric != 'absolute'")["SumAbs"]
    assert a.round(9).tolist() == b.round(9).tolist()


def test_every_result_row_names_its_race_and_setting():
    result = cv.run(races(noise=0.1), SPECS)
    assert set(result["RaceId"]) == {1, 2, 3, 4}
    assert set(result["Cut"]) == {"all", "0.25", "0.5"}
    assert {"degradation", "step", "absolute"} <= set(result["Metric"])
