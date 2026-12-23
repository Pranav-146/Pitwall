"""Leave-one-race-out cross-validation over the training races.

For each held-out race every model is refitted on the other training races only. Anything
built from other races (track slopes, driver priors) comes from that fold's fit, so a
held-out race's laps never feed another race's features in its own fold. Driver priors use
only races before the held-out race in time.

Errors are stored as sums per held-out race, so per-race MAE, pooled MAE and their spread can
all be rebuilt without keeping every lap.
"""

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from pitwall import evaluation as ev
from pitwall.models import absolute_predictions, driver_priors

SHRINKS = (0.0, 100.0, 300.0, 1000.0, 3000.0, 10000.0, 30000.0, 100000.0, float("inf"))
ABS_SHRINKS = (1000.0, 10000.0, float("inf"))
PRIOR_LAPS = (0.0, 10.0, 30.0)
NAIVE_LAPS = 5
WET_PRIOR_SHARE = 0.5  # races with more inter/wet laps than this never feed driver priors


@dataclass
class Spec:
    name: str
    make: Callable[[], object]
    settings: dict = field(default_factory=dict)  # applied after fitting, e.g. track_weight
    absolute: bool = False  # also score absolute lap times


def _record(out, base, frame_or_index, errors, compounds):
    errors = pd.Series(np.asarray(errors, dtype=float))
    table = pd.DataFrame({"Compound": np.asarray(compounds), "Abs": errors.abs().to_numpy()})
    for compound, group in table.groupby("Compound"):
        out.append({**base, "Compound": compound, "SumAbs": group["Abs"].sum(), "Laps": len(group)})


def naive_absolute(laps: pd.DataFrame, before: int, fuel: bool = False) -> pd.Series:
    """Each driver's median of their last 5 usable laps before the cut. With `fuel`, later laps
    are made faster at the fixed FUEL_EFFECT_SECONDS per race, from the mean lap of those 5."""
    inputs = laps[ev.usable(laps) & (laps["LapNumber"] < before)].sort_values("LapNumber")
    recent = inputs.groupby("Driver").tail(NAIVE_LAPS)
    median = laps["Driver"].map(recent.groupby("Driver")["LapTimeSeconds"].median())
    if not fuel:
        return median
    since = laps["LapNumber"] - laps["Driver"].map(recent.groupby("Driver")["LapNumber"].mean())
    return median - ev.FUEL_EFFECT_SECONDS / laps["TotalLaps"] * since


def fold(train: pd.DataFrame, held: pd.DataFrame, specs: list[Spec], skip_prior: set[int]) -> list[dict]:
    race = int(held["RaceId"].iloc[0])
    out = []
    windows = ev.stop_windows(held)
    has_stops = not windows.empty
    actual_steps = ev.stop_steps(windows) if has_stops else None
    deg_all = ev.degradation_frame(held)
    cuts = {c: ev.cut_lap(int(held["TotalLaps"].iloc[0]), c) for c in ev.CUTS}
    deg_cut = {c: ev.degradation_frame(held, c) for c in ev.CUTS}
    drivers = held.groupby("Driver")["Team"].first().reset_index()

    # Naive absolute, and the common set of scored laps every absolute model is judged on.
    abs_rows = {}
    for c, before in cuts.items():
        rows = held[ev.scored(held) & (held["LapNumber"] >= before)]
        naive = naive_absolute(held, before).loc[rows.index]
        rows = rows[naive.notna()]
        abs_rows[c] = rows
        for name, fuel in (("naive", False), ("naive_fuel", True)):
            pred = naive_absolute(held, before, fuel).loc[rows.index]
            base = {"RaceId": race, "Metric": "absolute", "Model": name, "Mode": "in", "Cut": c}
            _record(out, base, rows.index, pred - rows["LapTimeSeconds"], rows["Compound"])
    # Both corrections below are linear in the in-race slope g, so g's effect is g times these.
    age = held["TyreLife"].astype(float)
    deg_age = {c: ev.predicted_delta(held, deg_cut[c], age) for c in ev.CUTS}
    step_age = ev.stop_steps(windows, age)["Step"] if has_stops else None

    fitted = {}
    for spec in specs:
        fresh = spec.make()
        key = (type(fresh).__name__, repr(sorted(vars(fresh).items())))
        if key not in fitted:
            fitted[key] = fresh.fit(train)
        model = fitted[key]
        for name, value in spec.settings.items():
            setattr(model, name, value)
        curve, wear = model.curve(held), model.wear(held)
        tag = {"RaceId": race, "Model": spec.name}

        err = ev.predicted_delta(held, deg_all, curve) - deg_all["Delta"]
        _record(out, {**tag, "Metric": "degradation", "Mode": "pre", "Cut": "all"}, None, err, deg_all["Compound"])

        if has_stops:
            steps = ev.stop_steps(windows, wear)
            step_err = steps["Step"] - (actual_steps["Step"] + actual_steps["FuelCorrection"])
            step_kind = actual_steps["From"] + ">" + actual_steps["To"]
            _record(out, {**tag, "Metric": "step", "Mode": "pre", "Cut": "all"}, None, step_err, step_kind)
        priors = driver_priors(model.driver_effects, race, drivers, skip_prior) if spec.absolute else None

        for c, before in cuts.items():
            frame = deg_cut[c]
            pre = ev.predicted_delta(held, frame, curve) - frame["Delta"]
            step_pre = step_err if has_stops else None
            _record(out, {**tag, "Metric": "degradation", "Mode": "pre", "Cut": c}, None, pre, frame["Compound"])
            if has_stops:
                first_old = windows[windows["Side"] == "old"].groupby("StopId")["LapNumber"].min()
                late = actual_steps.index[first_old.reindex(actual_steps.index) >= before]
                _record(out, {**tag, "Metric": "step", "Mode": "pre", "Cut": c}, None, step_err.loc[late], step_kind.loc[late])

            for same_lap in (False, True):
                g0, s = ev.inrace_slope(held, curve, before, 0.0, same_lap)
                for k in SHRINKS:
                    g = 0.0 if np.isinf(k) or s == 0 else g0 * s / (s + k)
                    mode = {"Mode": "in", "Cut": c, "Shrink": k, "SameLap": same_lap}
                    e = pre + g * deg_age[c]
                    _record(out, {**tag, "Metric": "degradation", **mode}, None, e, frame["Compound"])
                    if has_stops:
                        st = step_pre + g * step_age
                        _record(out, {**tag, "Metric": "step", **mode}, None, st.loc[late], step_kind.loc[late])
                    if spec.absolute and not same_lap and k in ABS_SHRINKS:
                        shifted = curve + g * age
                        rows = abs_rows[c]
                        for n0 in PRIOR_LAPS:
                            pred = absolute_predictions(held, shifted, before, priors, n0).loc[rows.index]
                            _record(
                                out, {**tag, "Metric": "absolute", **mode, "PriorLaps": n0}, None,
                                pred - rows["LapTimeSeconds"], rows["Compound"],
                            )
    return out


def run(table: pd.DataFrame, specs: list[Spec], races: list[int] | None = None) -> pd.DataFrame:
    """Leave-one-race-out over `races` (default: every race in the table)."""
    races = sorted(table["RaceId"].unique()) if races is None else races
    table = table[table["RaceId"].isin(races)]
    wet_share = table.groupby("RaceId")["is_wet"].mean()
    skip_prior = set(wet_share.index[wet_share > WET_PRIOR_SHARE])
    rows = []
    for race in races:
        rows += fold(table[table["RaceId"] != race], table[table["RaceId"] == race], specs, skip_prior)
    result = pd.DataFrame(rows)
    result["Cut"] = result["Cut"].astype(str)  # "all", "0.25" or "0.5"
    for column, default in (("Shrink", np.nan), ("SameLap", np.nan), ("PriorLaps", np.nan)):
        if column not in result:
            result[column] = default
    return result


SETTINGS = ["Metric", "Model", "Mode", "Cut", "Shrink", "SameLap", "PriorLaps"]


def per_race(result: pd.DataFrame, by: list[str] | None = None) -> pd.DataFrame:
    keys = SETTINGS + (by or []) + ["RaceId"]
    grouped = result.fillna({"Shrink": -1, "SameLap": -1, "PriorLaps": -1})
    races = grouped.groupby(keys, dropna=False)[["SumAbs", "Laps"]].sum().reset_index()
    races["MAE"] = races["SumAbs"] / races["Laps"]
    return races


def summary(result: pd.DataFrame, by: list[str] | None = None, races: set[int] | None = None) -> pd.DataFrame:
    """Per setting: mean per-race MAE with its standard error, pooled MAE, laps and races."""
    table = per_race(result, by)
    if races is not None:
        table = table[table["RaceId"].isin(races)]
    keys = SETTINGS + (by or [])
    return table.groupby(keys, dropna=False).apply(
        lambda g: pd.Series(
            {
                "RaceMAE": g["MAE"].mean(),
                "SE": g["MAE"].std(ddof=1) / np.sqrt(len(g)) if len(g) > 1 else np.nan,
                "PooledMAE": g["SumAbs"].sum() / g["Laps"].sum(),
                "Laps": int(g["Laps"].sum()),
                "Races": len(g),
            }
        ),
        include_groups=False,
    ).reset_index()
