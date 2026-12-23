import numpy as np
import pandas as pd
import pytest

from pitwall import evaluation as ev
from synthetic import synthetic_race


def stint_laps(times, ages=None, stint=1, start=1, ok=None, race=1, driver=1, total=50):
    n = len(times)
    return pd.DataFrame(
        {
            "RaceId": race, "DriverNumber": driver, "Driver": f"D{driver}", "Stint": stint,
            "LapNumber": range(start, start + n), "TotalLaps": total,
            "TyreLife": ages if ages is not None else range(1, n + 1),
            "LapTimeSeconds": times, "Compound": "MEDIUM",
            "input_ok": ok if ok is not None else [True] * n,
            "score_ok": ok if ok is not None else [True] * n,
            "rain_ok": True,
        }
    )


def test_cut_lap_rounds_up():
    assert ev.cut_lap(57, 0.25) == 15
    assert ev.cut_lap(pd.Series([50, 57]), 0.5).tolist() == [25, 29]


def test_baseline_is_the_first_three_usable_laps():
    laps = stint_laps([91, 90, 99, 89, 88, 87], ok=[False, True, False, True, True, True])
    assert laps.loc[ev.baseline_rows(laps), "LapNumber"].tolist() == [2, 4, 5]


def test_stint_with_fewer_than_three_usable_laps_has_no_baseline():
    laps = stint_laps([90, 90, 90], ok=[True, False, True])
    assert not ev.baseline_rows(laps).any()
    assert ev.degradation_frame(laps).empty


def test_degradation_frame_scores_laps_after_the_baseline_and_the_cut():
    laps = stint_laps([90.0, 90.2, 90.4, 90.6, 90.8, 91.0, 91.2, 91.4], total=12)
    frame = ev.degradation_frame(laps)
    assert frame["LapNumber"].tolist() == [4, 5, 6, 7, 8]
    assert frame["Delta"].round(6).tolist() == [0.4, 0.6, 0.8, 1.0, 1.2]
    assert ev.degradation_frame(laps, cut=0.5)["LapNumber"].tolist() == [6, 7, 8]


def test_predicted_delta_is_relative_to_the_curve_over_the_baseline_laps():
    laps = stint_laps([90.0] * 8)
    curve = 0.1 * laps["TyreLife"].astype(float)
    frame = ev.degradation_frame(laps)
    # baseline ages 1-3, mean curve 0.2
    assert ev.predicted_delta(laps, frame, curve).round(6).tolist() == [0.2, 0.3, 0.4, 0.5, 0.6]


def test_stop_windows_skip_in_and_out_laps_and_need_full_windows():
    old = stint_laps([90.0] * 10, ok=[True] * 9 + [False])  # lap 10 is the in-lap
    new = stint_laps([89.0] * 10, stint=2, start=11, ok=[False] + [True] * 9)  # out-lap 11
    windows = ev.stop_windows(pd.concat([old, new], ignore_index=True))
    assert windows[windows["Side"] == "old"]["LapNumber"].tolist() == [7, 8, 9]
    assert windows[windows["Side"] == "new"]["LapNumber"].tolist() == [12, 13, 14]

    # Too few usable laps near the stop: skipped.
    sparse = stint_laps([90.0] * 10, ok=[True] * 5 + [False] * 5)
    assert ev.stop_windows(pd.concat([sparse, new], ignore_index=True)).empty


def test_fuel_correction_cancels_a_pure_fuel_effect():
    total = 60
    laps = []
    for stint, (start, end) in enumerate([(1, 20), (21, 60)], start=1):
        lap = np.arange(start, end + 1)
        laps.append(
            stint_laps(90 - ev.FUEL_EFFECT_SECONDS * lap / total, stint=stint, start=start, total=total)
        )
    steps = ev.stop_steps(ev.stop_windows(pd.concat(laps, ignore_index=True)))
    raw = steps["Step"].iloc[0]
    assert raw < 0  # the new stint is faster on fuel alone
    assert raw + steps["FuelCorrection"].iloc[0] == pytest.approx(0.0, abs=1e-9)


def test_inrace_slope_recovers_a_wear_slope_and_shrinks():
    flat = {2: 0.0, 3: 0.0, 4: 0.0}
    laps = synthetic_race(1, offsets=flat, slopes={2: 0.05, 3: 0.05, 4: 0.05}, fuel=0.0)
    curve = pd.Series(0.0, index=laps.index)
    for same_lap in (False, True):
        g, s = ev.inrace_slope(laps, curve, before=51, shrink=0.0, same_lap=same_lap)
        assert g == pytest.approx(0.05, abs=1e-6)
        shrunk, _ = ev.inrace_slope(laps, curve, before=51, shrink=s, same_lap=same_lap)
        assert shrunk == pytest.approx(0.05 / 2, abs=1e-6)
    assert ev.inrace_slope(laps, curve, before=51, shrink=float("inf"))[0] == 0.0


def test_same_lap_slope_separates_fuel_from_wear():
    # No wear at all, strong fuel burn: within one stint the two can't be told apart.
    flat = {2: 0.0, 3: 0.0, 4: 0.0}
    laps = synthetic_race(1, offsets=flat, slopes=flat, fuel=4.0)
    curve = pd.Series(0.0, index=laps.index)
    within, _ = ev.inrace_slope(laps, curve, before=51, shrink=0.0)
    same_lap, _ = ev.inrace_slope(laps, curve, before=51, shrink=0.0, same_lap=True)
    assert within == pytest.approx(-4.0 / 50, abs=1e-6)
    assert same_lap == pytest.approx(0.0, abs=1e-6)


def test_inrace_slope_never_sees_laps_from_the_cut_on():
    laps = synthetic_race(1, noise=0.2)
    curve = pd.Series(0.0, index=laps.index)
    changed = laps.copy()
    changed.loc[changed["LapNumber"] >= 20, "LapTimeSeconds"] += np.random.default_rng(1).normal(0, 5, (changed["LapNumber"] >= 20).sum())
    assert ev.inrace_slope(laps, curve, 20, 10.0) == ev.inrace_slope(changed, curve, 20, 10.0)


def test_summarise_reports_pooled_and_per_race_mae():
    errors = pd.DataFrame({"RaceId": [1, 1, 2], "Error": [1.0, -3.0, 1.0]})
    row = ev.summarise(errors).iloc[0]
    assert row["MAE"] == pytest.approx(5 / 3)
    assert row["RaceMAE"] == pytest.approx(1.5)
    assert row["Laps"] == 3 and row["Races"] == 2


def test_stint_and_lap_effects_cannot_identify_age():
    # Why same_lap uses driver effects: age is lap minus stint start, a sum of the two effects.
    laps = synthetic_race(1)
    age = laps["TyreLife"].to_numpy(dtype=float)
    stint = pd.factorize(pd.MultiIndex.from_frame(laps[ev.STINT]))[0]
    lap = pd.factorize(laps["LapNumber"])[0]
    assert np.abs(ev.demean(age, [stint, lap], iterations=2000)).max() < 1e-3
