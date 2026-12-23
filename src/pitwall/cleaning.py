"""Flag laps that do not reflect normal racing pace. Nothing is ever dropped.

Each rule gets its own boolean column, so every model chooses what to exclude. Race
control and weather are matched to laps by time, not lap number: race control lap
numbers follow the leader, so they are wrong for lapped cars.
"""

import pandas as pd

FLAG_COLUMNS = [
    "is_lap1",
    "is_inlap",
    "is_outlap",
    "is_sc_vsc_red",
    "is_slow_outlier",
    "is_blue_flag",
    "is_wet",
]
# Informational only: models keep these laps unless they choose otherwise.
INFO_COLUMNS = ["is_rain_reported"]
WET_COMPOUNDS = {"INTERMEDIATE", "WET"}
SLOW_THRESHOLD_SECONDS = 1.5
ROLLING_WINDOW_LAPS = 5


def lap_intervals(laps: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Start and end time of each lap, filling the gaps OpenF1 leaves.

    Laps must be sorted by driver and lap number.
    """
    by_driver = laps.groupby("DriverNumber")["LapStart"]
    duration = pd.to_timedelta(laps["LapTimeSeconds"], unit="s")
    typical = pd.to_timedelta(laps["LapTimeSeconds"].median(), unit="s")

    end = by_driver.shift(-1).fillna(laps["LapStart"] + duration)
    end = end.fillna(laps["LapStart"] + typical)
    start = laps["LapStart"].fillna(end.groupby(laps["DriverNumber"]).shift(1))
    start = start.where(laps["LapNumber"] != 1, start.fillna(laps["LapStart"].min()))
    return start, end.fillna(start + typical)


def race_messages(race_control: pd.DataFrame) -> pd.DataFrame:
    """Race control messages in time order, up to the first chequered flag.

    Flags after it don't neutralise the race: Australia 2023 shows a RED a minute after the
    chequered flag, while cars were on the slowing-down lap.
    """
    ordered = race_control.sort_values("date", kind="stable")
    chequered = (ordered["flag"] == "CHEQUERED").to_numpy()
    return ordered.iloc[: chequered.argmax()] if chequered.any() else ordered


def neutralised_periods(
    race_control: pd.DataFrame, race_end: pd.Timestamp
) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Time spans under SC, VSC or red flag before the chequered flag. A VSC that becomes an
    SC is one span."""
    periods, opened, red = [], None, False
    for row in race_messages(race_control).itertuples():
        message = row.message
        is_red = row.flag == "RED"  # exact match: CHEQUERED contains "RED"
        if is_red or message in ("SAFETY CAR DEPLOYED", "VIRTUAL SAFETY CAR DEPLOYED"):
            opened = row.date if opened is None else opened
            red = red or is_red
        elif opened is not None:
            sc_over = message in ("SAFETY CAR IN THIS LAP", "VIRTUAL SAFETY CAR ENDING")
            if (sc_over and not red) or (red and message == "SESSION STARTED"):
                periods.append((opened, row.date))
                opened, red = None, False
    if opened is not None:  # the race finished under neutralisation
        periods.append((opened, race_end))
    return periods


def typed_periods(race_control: pd.DataFrame, race_end: pd.Timestamp) -> list[tuple[pd.Timestamp, pd.Timestamp, str]]:
    """Like `neutralised_periods`, with each span's kind: "RED" if a red flag was shown in it,
    else "SC" if a safety car was deployed (a VSC that becomes an SC is an SC), else "VSC"."""
    periods, opened, kind = [], None, None
    rank = {"VSC": 0, "SC": 1, "RED": 2}
    for row in race_messages(race_control).itertuples():
        message = row.message
        new = "RED" if row.flag == "RED" else {"SAFETY CAR DEPLOYED": "SC", "VIRTUAL SAFETY CAR DEPLOYED": "VSC"}.get(message)
        if new is not None:
            opened = row.date if opened is None else opened
            kind = new if kind is None or rank[new] > rank[kind] else kind
        elif opened is not None:
            sc_over = message in ("SAFETY CAR IN THIS LAP", "VIRTUAL SAFETY CAR ENDING")
            if (sc_over and kind != "RED") or (kind == "RED" and message == "SESSION STARTED"):
                periods.append((opened, row.date, kind))
                opened, kind = None, None
    if opened is not None:
        periods.append((opened, race_end, kind))
    return periods


def red_flag_periods(race_control: pd.DataFrame) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Time spans under a red flag before the chequered flag, each ending when the session
    restarts."""
    periods, opened = [], None
    for row in race_messages(race_control).itertuples():
        if row.flag == "RED" and opened is None:
            opened = row.date
        elif opened is not None and row.message == "SESSION STARTED":
            periods.append((opened, row.date))
            opened = None
    if opened is not None:  # the race ended under the red flag
        periods.append((opened, race_control["date"].max()))
    return periods


def _during(times: pd.Series, start: pd.Series, end: pd.Series) -> pd.Series:
    """True for laps whose [start, end) contains at least one of the given times."""
    ordered = times.sort_values().to_numpy()
    first = ordered.searchsorted(start.to_numpy(), side="left")
    last = ordered.searchsorted(end.to_numpy(), side="left")
    return pd.Series(last > first, index=start.index)


def _confirmed_rain(weather: pd.DataFrame) -> pd.Series:
    """Times of rain samples with a rain sample next to them. One alone is a false alarm."""
    ordered = weather.sort_values("date", kind="stable")
    rain = ordered["rainfall"] > 0
    paired = rain & (rain.shift(1, fill_value=False) | rain.shift(-1, fill_value=False))
    return ordered.loc[paired, "date"]


def _slow_outliers(laps: pd.DataFrame, threshold: float) -> pd.Series:
    """Laps slower than the rolling median of their own stint by more than threshold."""
    excluded = laps[["is_lap1", "is_inlap", "is_outlap", "is_sc_vsc_red"]].any(axis=1)
    racing = laps[~excluded & laps["LapTimeSeconds"].notna()]
    median = racing.groupby(["DriverNumber", "Stint"])["LapTimeSeconds"].transform(
        lambda times: times.rolling(ROLLING_WINDOW_LAPS, center=True, min_periods=3).median()
    )
    slow = racing["LapTimeSeconds"] - median > threshold
    return slow.reindex(laps.index, fill_value=False)


def flag_laps(
    laps: pd.DataFrame,
    race_control: pd.DataFrame,
    weather: pd.DataFrame,
    slow_threshold: float = SLOW_THRESHOLD_SECONDS,
) -> pd.DataFrame:
    """Return laps plus one boolean column per rule, with every input row kept."""
    flagged = laps.sort_values(["DriverNumber", "LapNumber"], ignore_index=True)
    start, end = lap_intervals(flagged)

    flagged["is_lap1"] = flagged["LapNumber"] == 1
    flagged["is_inlap"] = flagged["PitIn"]
    # OpenF1 marks lap 1 as a pit-out lap for every car in some races, Canada 2024 included.
    flagged["is_outlap"] = flagged["PitOut"] & ~flagged["is_lap1"]

    neutralised = pd.Series(False, index=flagged.index)
    for period_start, period_end in neutralised_periods(race_control, end.max()):
        neutralised |= (start < period_end) & (end > period_start)
    lap_after = neutralised.groupby(flagged["DriverNumber"]).shift(1, fill_value=False)
    flagged["is_sc_vsc_red"] = neutralised | lap_after

    flagged["is_slow_outlier"] = _slow_outliers(flagged, slow_threshold)

    blue = race_control[(race_control["flag"] == "BLUE") & race_control["driver_number"].notna()]
    flagged["is_blue_flag"] = False
    for number, messages in blue.groupby("driver_number"):
        rows = flagged["DriverNumber"] == number
        flagged.loc[rows, "is_blue_flag"] = _during(messages["date"], start[rows], end[rows])

    flagged["is_wet"] = flagged["Compound"].isin(WET_COMPOUNDS)
    flagged["is_rain_reported"] = _during(_confirmed_rain(weather), start, end)
    return flagged


RESTORE_MATCH_SECONDS = 0.005  # OpenF1 and Jolpica lap times agree to the millisecond


def align_to_classification(laps: pd.DataFrame, official: pd.Series, jolpica: pd.Series) -> pd.DataFrame:
    """Make each car's laps agree with the official classification.

    `official`: laps completed per DriverNumber (Jolpica results). `jolpica`: lap times from
    Jolpica, indexed by (DriverNumber, LapNumber).

    1. Drop untimed rows past a car's official lap count (OpenF1 adds a row after the
       chequered flag). Timed rows are never dropped.
    2. Restore a missing final lap only when a source gives it: the car's last row is lap
       L - 1 of its official L, and that row's time equals Jolpica's lap L while Jolpica's
       lap L - 1 differs (OpenF1 put lap L's time on lap L - 1's row and lost a lap). Then
       lap L - 1 gets Jolpica's L - 1 time and a lap L row is added, starting when lap L - 1
       ends, with Jolpica's L time, the same stint and the tyre one lap older. Both rows are
       marked `is_restored` and are kept out of model inputs and scoring.
    The applied changes are in `out.attrs["corrections"]`.
    """
    laps = laps.sort_values(["DriverNumber", "LapNumber"]).copy()
    laps["is_restored"] = False
    cap = laps["DriverNumber"].map(official)
    trailing = (laps["LapNumber"] > cap) & laps["LapTimeSeconds"].isna()
    log = [{"kind": "dropped_trailing_row", "driver_number": int(d), "lap": int(l)}
           for d, l in zip(laps.loc[trailing, "DriverNumber"], laps.loc[trailing, "LapNumber"])]
    laps = laps[~trailing]
    added = []
    for car, rows in laps.groupby("DriverNumber"):
        total = int(official.get(car, 0))
        if total < 2 or rows["LapNumber"].max() != total - 1 or total in set(rows["LapNumber"]):
            continue
        last = rows[rows["LapNumber"] == total - 1].iloc[0]
        j_prev, j_last = jolpica.get((car, total - 1)), jolpica.get((car, total))
        if j_prev is None or j_last is None or pd.isna(last["LapTimeSeconds"]):
            continue
        if abs(last["LapTimeSeconds"] - j_last) > RESTORE_MATCH_SECONDS or abs(last["LapTimeSeconds"] - j_prev) <= RESTORE_MATCH_SECONDS:
            continue
        idx = last.name
        laps.loc[idx, "LapTimeSeconds"] = j_prev
        laps.loc[idx, "is_restored"] = True
        new = last.copy()
        new["LapNumber"] = total
        new["LapStart"] = last["LapStart"] + pd.Timedelta(seconds=float(j_prev))
        new["LapTimeSeconds"] = j_last
        new["TyreLife"] = last["TyreLife"] + 1
        new["PitIn"], new["PitOut"], new["is_restored"] = False, False, True
        added.append(new)
        log.append({"kind": "restored_final_lap", "driver_number": int(car), "lap": total})
    if added:
        laps = pd.concat([laps, pd.DataFrame(added)], ignore_index=True)
    out = laps.sort_values(["DriverNumber", "LapNumber"], ignore_index=True)
    out.attrs["corrections"] = log
    return out
