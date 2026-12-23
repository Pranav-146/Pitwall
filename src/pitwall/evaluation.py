"""Phase 1 metrics. Models are judged on three things the strategy questions depend on.

1. Degradation error: lap time minus the stint's baseline (mean of its first 3 usable laps),
   predicted vs actual, on later scored laps of the stint. Base pace and driver pace cancel.
2. Stop step: for one driver across a pit stop, the pace change from the end of the old stint
   to the start of the new one, fuel-corrected. Catches compound pace gaps, which (1) cancels.
3. Absolute lap time after a cut lap L, using laps before L for the race and driver offsets.
   Conditional on the actual stops and compounds after L.

A model gives `curve(laps)`: its predicted lap time up to a constant per driver and race,
i.e. compound offset + wear + fuel/evolution trend. `wear(laps)` is the same without the
fuel/evolution trend, used for stop steps.

Information rules: baselines, offsets and in-race updates use `input_ok` laps only. In-race
inputs are laps before L. Scored laps are `score_ok` laps. Rain-reported laps are never scored.
"""

import math

import numpy as np
import pandas as pd

STINT = ["RaceId", "DriverNumber", "Stint"]
BASELINE_LAPS = 3
STEP_WINDOW = 3  # usable laps averaged on each side of a stop
STEP_REACH = 6  # those laps must sit within this many laps of the stop
FUEL_EFFECT_SECONDS = 3.0  # fixed fuel correction for actual stop steps, over a full race
CUTS = (0.25, 0.5)


def cut_lap(total_laps: pd.Series | int, fraction: float):
    """First lap after the cut: laps before it are known, laps from it on are predicted."""
    if isinstance(total_laps, pd.Series):
        return np.ceil(total_laps * fraction).astype(int)
    return math.ceil(total_laps * fraction)


def usable(laps: pd.DataFrame) -> pd.Series:
    return laps["input_ok"] & laps["rain_ok"]


def scored(laps: pd.DataFrame) -> pd.Series:
    return laps["score_ok"] & laps["rain_ok"]


def baseline_rows(laps: pd.DataFrame) -> pd.Series:
    """True on the first 3 usable laps of each stint that has at least 3."""
    use = laps[usable(laps)].sort_values(["RaceId", "DriverNumber", "LapNumber"])
    first = use.groupby(STINT).head(BASELINE_LAPS)
    full = first.groupby(STINT)["LapNumber"].transform("size") == BASELINE_LAPS
    return pd.Series(laps.index.isin(first.index[full]), index=laps.index)


def degradation_frame(laps: pd.DataFrame, cut: float | None = None) -> pd.DataFrame:
    """Scored laps with their stint baseline. `cut` keeps only laps from the cut lap on."""
    base = laps[baseline_rows(laps)].groupby(STINT).agg(
        BaseTime=("LapTimeSeconds", "mean"),
        BaseAge=("TyreLife", "mean"),
        BaseLap=("LapNumber", "mean"),
        BaseEnd=("LapNumber", "max"),
    )
    frame = laps[scored(laps)].join(base, on=STINT, how="inner")
    frame = frame[frame["LapNumber"] > frame["BaseEnd"]]
    if cut is not None:
        frame = frame[frame["LapNumber"] >= cut_lap(frame["TotalLaps"], cut)]
    return frame.assign(Delta=frame["LapTimeSeconds"] - frame["BaseTime"])


def predicted_delta(laps: pd.DataFrame, frame: pd.DataFrame, curve: pd.Series) -> pd.Series:
    """A curve's predicted lap time minus its own mean over the stint's baseline laps."""
    base = curve[baseline_rows(laps)].groupby([laps[k] for k in STINT]).mean()
    keys = pd.MultiIndex.from_frame(frame[STINT])
    return curve.loc[frame.index] - base.reindex(keys).to_numpy()


def stop_windows(laps: pd.DataFrame) -> pd.DataFrame:
    """Usable laps either side of each pit stop: `Side` is old or new, `StopId` pairs them.

    The old window is the last 3 usable laps of a stint, all within its last 6 laps; the new
    window is the first 3 of the next stint, within its first 6. In- and out-laps are never
    usable. Stops without both full windows, or onto or off wet tyres, are skipped.
    """
    ordered = laps.sort_values(["RaceId", "DriverNumber", "LapNumber"])
    span = ordered.groupby(STINT)["LapNumber"].agg(["min", "max"])
    by_driver = dict(list(ordered[usable(ordered)].groupby(["RaceId", "DriverNumber"])))
    windows = []
    for (race, driver), stints in span.groupby(level=[0, 1]):
        numbers = stints.index.get_level_values(2).tolist()
        mine = by_driver.get((race, driver))
        if mine is None:
            continue
        for old, new in zip(numbers, numbers[1:]):
            old_end, new_start = stints.loc[(race, driver, old), "max"], stints.loc[(race, driver, new), "min"]
            before = mine[(mine["Stint"] == old) & (mine["LapNumber"] > old_end - STEP_REACH)]
            after = mine[(mine["Stint"] == new) & (mine["LapNumber"] < new_start + STEP_REACH)]
            before, after = before.tail(STEP_WINDOW), after.head(STEP_WINDOW)
            if len(before) < STEP_WINDOW or len(after) < STEP_WINDOW:
                continue
            stop = f"{race}-{driver}-{old}"
            windows += [before.assign(StopId=stop, Side="old"), after.assign(StopId=stop, Side="new")]
    if not windows:
        return ordered.iloc[:0].assign(StopId=pd.Series(dtype=object), Side=pd.Series(dtype=object))
    return pd.concat(windows)


def stop_steps(windows: pd.DataFrame, values: pd.Series | None = None) -> pd.DataFrame:
    """Per stop: new-window mean minus old-window mean of `values` (default: lap time),
    plus the fixed fuel correction FUEL_EFFECT_SECONDS / TotalLaps per lap of separation."""
    values = windows["LapTimeSeconds"] if values is None else values.loc[windows.index]
    side = windows.assign(Value=values.to_numpy())
    means = side.groupby(["StopId", "Side"]).agg(
        Value=("Value", "mean"), Lap=("LapNumber", "mean"), Total=("TotalLaps", "first"),
        Race=("RaceId", "first"), Compound=("Compound", "first"),
    ).unstack("Side")
    step = means[("Value", "new")] - means[("Value", "old")]
    fuel = FUEL_EFFECT_SECONDS / means[("Total", "old")] * (means[("Lap", "new")] - means[("Lap", "old")])
    return pd.DataFrame(
        {
            "RaceId": means[("Race", "old")],
            "From": means[("Compound", "old")],
            "To": means[("Compound", "new")],
            "OldEndLap": means[("Lap", "old")],
            "Step": step,
            "FuelCorrection": fuel,
        }
    )


def inrace_slope(
    laps: pd.DataFrame, curve: pd.Series, before: int, shrink: float, same_lap: bool = False
) -> tuple[float, float]:
    """Wear slope correction for one race from its usable laps before lap `before`.

    Default: residuals from the curve are regressed on tyre age within each stint, which
    removes driver and base pace. Within one stint age and lap rise together, so this slope
    also absorbs any fuel/evolution error.

    With `same_lap`, residuals are demeaned by driver and by lap instead. Stint and lap
    effects together can't be used: age = lap - stint start + constant, so they absorb age
    completely. With driver effects the slope comes from stops resetting age while laps go
    on, which separates wear from fuel/evolution but picks up any error in the curve's
    compound offsets.
    Shrunk as g * S / (S + shrink), S = sum of squared demeaned ages. Returns (g, S).
    """
    rows = laps[usable(laps) & (laps["LapNumber"] < before)]
    if len(rows) < 2 or math.isinf(shrink):
        return 0.0, 0.0
    resid = (rows["LapTimeSeconds"] - curve.loc[rows.index]).to_numpy()
    age = rows["TyreLife"].to_numpy(dtype=float)
    if same_lap:
        groups = [
            pd.factorize(pd.MultiIndex.from_frame(rows[["RaceId", "DriverNumber"]]))[0],
            pd.factorize(rows["LapNumber"])[0],
        ]
    else:
        groups = [pd.factorize(pd.MultiIndex.from_frame(rows[STINT]))[0]]
    resid, age = demean(resid, groups), demean(age, groups)
    s = float((age**2).sum())
    if s == 0:
        return 0.0, 0.0
    return float((age * resid).sum() / s * s / (s + shrink)), s


def demean(values: np.ndarray, groups: list[np.ndarray], iterations: int = 100) -> np.ndarray:
    """Remove group means for one or more groupings (alternating projections)."""
    out = values.astype(float).copy()
    for _ in range(iterations if len(groups) > 1 else 1):
        previous = out.copy()
        for g in groups:
            out -= (np.bincount(g, out) / np.bincount(g))[g]
        if len(groups) > 1 and np.abs(out - previous).max() < 1e-9:
            break
    return out


def summarise(errors: pd.DataFrame, by: list[str] | None = None) -> pd.DataFrame:
    """MAE pooled over laps, mean of per-race MAE, its standard error and counts.
    `errors` needs RaceId and Error columns."""
    def one(group: pd.DataFrame) -> pd.Series:
        per_race = group.groupby("RaceId")["Error"].apply(lambda e: e.abs().mean())
        return pd.Series(
            {
                "MAE": group["Error"].abs().mean(),
                "RaceMAE": per_race.mean(),
                "RaceSE": per_race.std(ddof=1) / np.sqrt(len(per_race)) if len(per_race) > 1 else np.nan,
                "Laps": len(group),
                "Races": len(per_race),
            }
        )
    if not by:
        return one(errors).to_frame().T
    return errors.groupby(by).apply(one, include_groups=False)
