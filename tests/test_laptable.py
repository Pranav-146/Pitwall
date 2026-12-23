import pandas as pd
import pytest

from pitwall.laptable import CACHE_DIR, CAUSAL_FLAGS, slow_trailing


def laps(times, stints=None, flags=None):
    n = len(times)
    table = pd.DataFrame(
        {
            "RaceId": 1, "DriverNumber": 1, "LapNumber": range(1, n + 1),
            "LapTimeSeconds": times, "Stint": stints or [1] * n,
        }
    )
    for flag in CAUSAL_FLAGS:
        table[flag] = False
    for lap, flag in (flags or []):
        table.loc[table["LapNumber"] == lap, flag] = True
    return table


def test_a_slow_lap_is_flagged_against_earlier_laps():
    assert slow_trailing(laps([90, 90, 90, 93, 90])).tolist() == [False, False, False, True, False]


def test_flags_never_depend_on_later_laps():
    base = [90, 90, 90, 92, 90, 90]
    later_changed = [90, 90, 90, 92, 70, 120]
    assert slow_trailing(laps(base))[:4].tolist() == slow_trailing(laps(later_changed))[:4].tolist()


def test_the_first_lap_of_a_stint_can_be_flagged():
    flagged = slow_trailing(laps([90, 90, 90, 93], stints=[1, 1, 1, 2]))
    assert flagged.tolist() == [False, False, False, True]


def test_neutralised_laps_are_not_history():
    # Laps 2-3 under SC are slow but don't count; lap 4 is judged against lap 1 only... which is too
    # little history, so it is not flagged.
    table = laps([90, 130, 130, 93], flags=[(2, "is_sc_vsc_red"), (3, "is_sc_vsc_red")])
    assert slow_trailing(table).tolist() == [False, False, False, False]


def test_cached_training_table_has_c_numbers_on_every_dry_lap():
    path = CACHE_DIR / "laps_train.parquet"
    if not path.exists():
        pytest.skip("data/processed/laps_train.parquet missing: run scripts/phase1_cv.py")
    table = pd.read_parquet(path)
    missing = table[table["CNumber"].isna()]
    assert set(missing["Compound"]) <= {"INTERMEDIATE", "WET"}
    assert table["RaceId"].nunique() == 35


def test_start_weather_is_the_last_reading_before_the_start():
    from pitwall.laptable import start_weather

    t = pd.Timestamp("2024-05-26T13:00:00+00:00")
    weather = pd.DataFrame(
        {
            "date": [t - pd.Timedelta(minutes=2), t - pd.Timedelta(minutes=1), t + pd.Timedelta(minutes=1)],
            "track_temperature": [40.0, 41.0, 50.0],
            "air_temperature": [20.0, 21.0, 25.0],
        }
    )
    assert start_weather(weather, t).tolist() == [41.0, 21.0]
    assert start_weather(weather, t - pd.Timedelta(hours=1)).tolist() == [40.0, 20.0]
