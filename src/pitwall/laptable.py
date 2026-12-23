"""One lap table for Phase 1: every lap of a split group, with C-numbers and lap masks.

Two lap masks, because they answer different questions:

- `input_ok`: laps a model may use as inputs (baselines, offsets, priors, in-race updates).
  Built only from information available at the end of that lap: the centred
  `is_slow_outlier` is replaced by `is_slow_trailing`, which looks only at earlier laps.
- `score_ok`: laps that get scored. Uses the full flag set, centred slow outliers included,
  since choosing which laps to score is not a model input.

Rain-reported laps are in neither by default; `rain_ok` lets the ablation add them back.
"""

import pandas as pd

from pitwall.cleaning import FLAG_COLUMNS, SLOW_THRESHOLD_SECONDS
from pitwall.data import REPO_ROOT
from pitwall.openf1 import load_weather, race_calendar
from pitwall.quality import load_model_laps
from pitwall.splits import load_splits

CACHE_DIR = REPO_ROOT / "data" / "processed"
ALLOCATION = REPO_ROOT / "reference" / "pirelli_allocation.csv"
DRY_COMPOUNDS = ["SOFT", "MEDIUM", "HARD"]
TRAILING_LAPS = 5
# Flags known at the end of a lap, without looking ahead.
CAUSAL_FLAGS = ["is_lap1", "is_inlap", "is_outlap", "is_sc_vsc_red", "is_blue_flag", "is_wet"]


def slow_trailing(laps: pd.DataFrame, threshold: float = SLOW_THRESHOLD_SECONDS) -> pd.Series:
    """True for a lap slower than the median of the driver's previous few usable laps.

    Only earlier laps of the same driver and race count, across stints, so a stint's first
    laps can be checked too. A lap with fewer than 2 earlier usable laps is never flagged.
    Laps must be sorted by race, driver and lap number.
    """
    racing = ~laps[CAUSAL_FLAGS].any(axis=1) & laps["LapTimeSeconds"].notna()
    times = laps["LapTimeSeconds"].where(racing)
    keys = [laps["RaceId"], laps["DriverNumber"]]
    previous = times.groupby(keys).transform(
        lambda t: t.shift(1).rolling(TRAILING_LAPS, min_periods=1).median()
    )
    count = times.groupby(keys).transform(
        lambda t: t.shift(1).rolling(TRAILING_LAPS, min_periods=1).count()
    )
    slow = (times - previous > threshold) & (count >= 2)
    # A slow lap is left out of later laps' history too.
    return slow.fillna(False).astype(bool)


def _allocation() -> pd.DataFrame:
    table = pd.read_csv(ALLOCATION)
    long = table.melt(
        id_vars=["year", "round"], value_vars=["hard", "medium", "soft"],
        var_name="Compound", value_name="CNumber",
    )
    return long.assign(
        Compound=long["Compound"].str.upper(), CNumber=long["CNumber"].str[1].astype(int)
    ).rename(columns={"year": "Year", "round": "Round"})


def start_weather(weather: pd.DataFrame, start: pd.Timestamp) -> pd.Series:
    """The last weather reading at or before the race start (the first one if none is)."""
    ordered = weather.sort_values("date")
    before = ordered[ordered["date"] <= start]
    row = before.iloc[-1] if len(before) else ordered.iloc[0]
    return pd.Series({"StartTrackTemp": row["track_temperature"], "StartAirTemp": row["air_temperature"]})


def build_lap_table(races: list[dict]) -> pd.DataFrame:
    frames = []
    for race in races:
        laps = load_model_laps(race["year"], race["round"])
        key = race_calendar(race["year"]).set_index("Round").loc[race["round"], "SessionKey"]
        weather = start_weather(load_weather(int(key)), laps["LapStart"].min())
        frames.append(
            laps.assign(
                TotalLaps=laps.attrs["official_laps"],  # the official race distance
                Year=race["year"],
                Round=race["round"],
                Track=race["race"],
                RaceId=race["year"] * 100 + race["round"],
                **weather.to_dict(),
            )
        )
    table = pd.concat(frames, ignore_index=True)
    table = table.merge(_allocation(), on=["Year", "Round", "Compound"], how="left")
    table = table.sort_values(["RaceId", "DriverNumber", "LapNumber"], ignore_index=True)

    table["is_slow_trailing"] = slow_trailing(table)
    timed = table["LapTimeSeconds"].notna()
    dry = table["Compound"].isin(DRY_COMPOUNDS)
    restored = table["is_restored"].fillna(False).astype(bool)  # laps restored from Jolpica: not model inputs
    table["input_ok"] = timed & dry & ~restored & ~table[CAUSAL_FLAGS + ["is_slow_trailing"]].any(axis=1)
    table["score_ok"] = timed & dry & ~restored & ~table[FLAG_COLUMNS].any(axis=1)
    table["rain_ok"] = ~table["is_rain_reported"]
    return table


def load_lap_table(group: str, refresh: bool = False) -> pd.DataFrame:
    """Lap table for a split group, cached. Never call with "test" before final scoring."""
    path = CACHE_DIR / f"laps_{group}.parquet"
    if path.exists() and not refresh:
        table = pd.read_parquet(path)
        if "is_restored" not in table.columns:
            raise RuntimeError(
                f"{path} predates the lap-count correction (2026-12-23); rebuild it with refresh=True"
            )
        return table
    table = build_lap_table(load_splits()[group])
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(path, index=False)
    return table
