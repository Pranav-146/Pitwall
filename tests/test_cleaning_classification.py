import numpy as np
import pandas as pd

from pitwall.cleaning import align_to_classification

T0 = pd.Timestamp("2024-01-01 12:00", tz="UTC")


def car_laps(car, times, stint=1):
    starts = T0 + pd.to_timedelta(np.r_[0, np.cumsum(times[:-1])], unit="s")
    return pd.DataFrame({"DriverNumber": car, "LapNumber": np.arange(1, len(times) + 1), "LapTimeSeconds": times,
                         "LapStart": starts, "Stint": stint, "TyreLife": np.arange(1, len(times) + 1),
                         "PitIn": False, "PitOut": False})


def test_trailing_untimed_rows_go_and_timed_rows_stay():
    a = car_laps(1, [90.0, 91.0, 92.0])
    trail = car_laps(1, [90.0, 91.0, 92.0, np.nan]).iloc[[3]]
    b = car_laps(2, [95.0, 96.0, 97.0, 98.0])  # official 0 laps but timed: kept
    out = align_to_classification(pd.concat([a, trail, b]), pd.Series({1: 3, 2: 0}), pd.Series(dtype=float))
    assert out.loc[out.DriverNumber == 1, "LapNumber"].tolist() == [1, 2, 3]
    assert len(out[out.DriverNumber == 2]) == 4
    assert out.attrs["corrections"] == [{"kind": "dropped_trailing_row", "driver_number": 1, "lap": 4}]
    assert not out["is_restored"].any()


def test_a_lost_final_lap_is_restored_only_when_jolpica_shows_the_shift():
    # Truth: laps 90, 91, 92, 93. OpenF1 lost lap 3 and put lap 4's time on row 3.
    shifted = car_laps(7, [90.0, 91.0, 93.0])
    jolpica = pd.Series({(7, 1): 90.0, (7, 2): 91.0, (7, 3): 92.0, (7, 4): 93.0})
    out = align_to_classification(shifted, pd.Series({7: 4}), jolpica)
    car = out.set_index("LapNumber")
    assert car["LapTimeSeconds"].tolist() == [90.0, 91.0, 92.0, 93.0]
    assert car.loc[4, "LapStart"] == T0 + pd.Timedelta(seconds=90 + 91 + 92)
    assert car.loc[4, "TyreLife"] == 4 and car.loc[4, "Stint"] == 1 and not car.loc[4, "PitIn"]
    assert car["is_restored"].tolist() == [False, False, True, True]
    # Without the shift evidence (row 3 already holds Jolpica's lap 3), nothing is invented.
    plain = car_laps(7, [90.0, 91.0, 92.0])
    kept = align_to_classification(plain, pd.Series({7: 4}), jolpica)
    assert len(kept) == 3 and not kept["is_restored"].any()
    # Nor without a source.
    assert len(align_to_classification(shifted, pd.Series({7: 4}), pd.Series(dtype=float))) == 3
