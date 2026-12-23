"""Phase 2 stage A: deterministic replay of a race from a cut lap, in hindsight mode.

Hindsight mode takes the actual stops, compounds, tyre ages and the actual SC/VSC/red
timeline after the cut. Everything else after the cut is predicted: lap times from the Phase 1
tyre model with driver offsets from laps before the cut, pit loss and neutralised-lap pace from
components fitted on other races, and safety-car bunching. No traffic, no randomness.

What `replay` may read from laps at or after the cut lap L is exactly `PLAN_COLUMNS` (plus
`LapStart` of lap L itself, the moment the cut is made) and the timeline passed in. A test
fills everything else from L on with garbage and checks the output doesn't change.
"""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from pitwall import evaluation as ev
from pitwall.cleaning import typed_periods
from pitwall.models import Linear, absolute_predictions

PLAN_COLUMNS = [
    "RaceId", "Year", "Round", "Track", "TotalLaps", "DriverNumber", "Driver", "Team", "LapNumber",
    "Stint", "Compound", "CNumber", "TyreLife", "PitIn", "PitOut", "StartTrackTemp", "StartAirTemp",
]
NEUTRAL = ("SC", "VSC", "RESTART")
SHRINK = 10000.0
FINAL_MODEL = dict(compounds="none", quadratic=True, include_rain=False, race_ridge=3000.0, track_weight=1.0)


# --- Timeline -------------------------------------------------------------------------------

def lap_status(laps: pd.DataFrame, race_control: pd.DataFrame) -> pd.Series:
    """Status of each race lap, from the leader's lap windows: "RED", "SC", "VSC", "RESTART"
    (the first lap after an SC) or "GREEN". Index is the lap number 1..N."""
    starts = laps.groupby("LapNumber")["LapStart"].min().sort_index()
    total = int(laps["LapNumber"].max())
    ends = starts.shift(-1)
    last_end = (laps.loc[laps["LapNumber"] == total, "LapStart"]
                + pd.to_timedelta(laps.loc[laps["LapNumber"] == total, "LapTimeSeconds"], unit="s")).min()
    ends.iloc[-1] = last_end if pd.notna(last_end) else starts.iloc[-1] + pd.Timedelta(seconds=120)
    end_of_race = ends.iloc[-1]
    rank = {"GREEN": 0, "VSC": 1, "SC": 2, "RED": 3}
    status = pd.Series("GREEN", index=starts.index, dtype=object)
    for a, b, kind in typed_periods(race_control, end_of_race):
        hit = (starts < b) & (ends > a)
        better = status.map(rank) < rank[kind]
        status[hit & better] = kind
    after_sc = (status.shift(1) == "SC") & (status == "GREEN")
    status[after_sc] = "RESTART"
    return status.reindex(range(1, total + 1), fill_value="GREEN")


def race_timelines(table: pd.DataFrame) -> dict[int, pd.Series]:
    from pitwall.openf1 import load_race_control, race_calendar

    out = {}
    for race, laps in table.groupby("RaceId"):
        year, rnd = int(laps["Year"].iloc[0]), int(laps["Round"].iloc[0])
        key = int(race_calendar(year).set_index("Round").loc[rnd, "SessionKey"])
        out[race] = lap_status(laps, load_race_control(key))
    return out


# --- Components -----------------------------------------------------------------------------

def _clean_median(laps: pd.DataFrame) -> pd.Series:
    clean = laps[ev.scored(laps)]
    return clean.groupby(["RaceId", "DriverNumber"])["LapTimeSeconds"].median()


def _stops(laps: pd.DataFrame) -> pd.DataFrame:
    """In-lap and out-lap rows of every stop: the in-lap is followed by a higher stint."""
    ordered = laps.sort_values(["RaceId", "DriverNumber", "LapNumber"])
    nxt = ordered.groupby(["RaceId", "DriverNumber"]).shift(-1)
    is_stop = (nxt["Stint"] > ordered["Stint"]) & (nxt["LapNumber"] == ordered["LapNumber"] + 1)
    stops = ordered[is_stop][["RaceId", "Track", "DriverNumber", "LapNumber", "LapTimeSeconds"]].copy()
    stops["OutTime"] = nxt.loc[stops.index, "LapTimeSeconds"].to_numpy()
    return stops.rename(columns={"LapNumber": "InLap", "LapTimeSeconds": "InTime"})


@dataclass
class Components:
    track_loss: dict = field(default_factory=dict)
    pooled_loss: float = 20.0
    neutral_loss: dict = field(default_factory=dict)  # stops with the in-lap under SC or VSC
    ratio: dict = field(default_factory=dict)  # neutralised lap time / driver's green median
    spacing: float = 1.0  # gap to the car ahead after SC bunching

    def loss(self, track: str, kind: str) -> float:
        if kind in ("SC", "VSC"):
            return self.neutral_loss.get(kind, self.pooled_loss)
        return self.track_loss.get(track, self.pooled_loss)


def fit_components(laps: pd.DataFrame, timelines: dict[int, pd.Series]) -> Components:
    """Pit loss, neutralised-lap pace and SC spacing from the races in `laps` (which must not
    include the race being replayed)."""
    med = _clean_median(laps)
    kind = pd.Series(
        [timelines[r].get(l, "GREEN") for r, l in zip(laps["RaceId"], laps["LapNumber"])], index=laps.index
    )
    base = pd.Series(med.reindex(pd.MultiIndex.from_frame(laps[["RaceId", "DriverNumber"]])).to_numpy(), index=laps.index)

    ratio = {}
    plain = laps["LapTimeSeconds"].notna() & ~laps["PitIn"] & ~laps["PitOut"] & (laps["LapNumber"] > 1) & laps["rain_ok"]
    for k in NEUTRAL:
        rows = plain & (kind == k) & base.notna()
        ratio[k] = float((laps.loc[rows, "LapTimeSeconds"] / base[rows]).median()) if rows.any() else 1.0
    ratio["GREEN"] = 1.0

    stops = _stops(laps)
    stops["InKind"] = [timelines[r].get(l, "GREEN") for r, l in zip(stops["RaceId"], stops["InLap"])]
    stops["OutKind"] = [timelines[r].get(l + 1, "GREEN") for r, l in zip(stops["RaceId"], stops["InLap"])]
    stops["Base"] = med.reindex(pd.MultiIndex.from_frame(stops[["RaceId", "DriverNumber"]])).to_numpy()
    stops = stops.dropna(subset=["InTime", "OutTime", "Base"])
    stops = stops[(stops["InKind"] != "RED") & (stops["OutKind"] != "RED") & (stops["InLap"] > 1)]
    expected = stops["Base"] * (stops["InKind"].map(ratio) + stops["OutKind"].map(ratio))
    stops["Loss"] = stops["InTime"] + stops["OutTime"] - expected
    green = stops[(stops["InKind"] == "GREEN") & (stops["OutKind"] == "GREEN")]
    neutral = {k: float(g["Loss"].median()) for k, g in stops[stops["InKind"].isin(["SC", "VSC"])].groupby("InKind")}

    gaps = []
    for race, tl in timelines.items():
        if race not in set(laps["RaceId"]):
            continue
        rl = laps[laps["RaceId"] == race]
        for lap in tl.index[tl == "RESTART"]:
            starts = rl.loc[rl["LapNumber"] == lap, "LapStart"].dropna().sort_values()
            d = starts.diff().dt.total_seconds().dropna()
            gaps += list(d[d < 5.0])  # lead-lap train only
    return Components(
        track_loss=green.groupby("Track")["Loss"].median().to_dict(),
        pooled_loss=float(green["Loss"].median()),
        neutral_loss=neutral,
        ratio=ratio,
        spacing=float(np.median(gaps)) if gaps else 1.0,
    )


# --- Replay ---------------------------------------------------------------------------------

def _plan(laps: pd.DataFrame, cut: int, cars: list[int]) -> pd.DataFrame:
    """Rows from the cut to the end for each car, from PLAN_COLUMNS only. A car whose rows end
    early (retired or lapped) continues its last stint with no more stops."""
    total = int(laps["TotalLaps"].iloc[0])
    future = laps.loc[(laps["LapNumber"] >= cut) & laps["DriverNumber"].isin(cars), PLAN_COLUMNS]
    frames = []
    for car, rows in future.groupby("DriverNumber"):
        rows = rows.sort_values("LapNumber")
        last = rows.iloc[-1]
        missing = range(int(last["LapNumber"]) + 1, total + 1)
        if len(missing):
            extra = pd.DataFrame([last] * len(missing))
            extra["LapNumber"] = list(missing)
            extra["TyreLife"] = int(last["TyreLife"]) + np.arange(1, len(missing) + 1)
            extra["PitIn"], extra["PitOut"] = False, False
            rows = pd.concat([rows, extra])
        frames.append(rows)
    return pd.concat(frames, ignore_index=True)


def monotone_wear(model: Linear, laps: pd.DataFrame, g: float) -> pd.Series:
    """The model's wear plus g * age, made non-decreasing in tyre age: at each age, the running
    maximum of that wear over ages 0..age. Fuel trend not included."""
    keys = ["RaceId", "Track", "Compound", "CNumber"]
    combos = laps[keys].drop_duplicates()
    top = int(laps["TyreLife"].max())
    ages = np.arange(0, top + 1)
    out = pd.Series(np.nan, index=laps.index)
    for combo in combos.itertuples(index=False):
        grid = pd.DataFrame({k: [v] * len(ages) for k, v in zip(keys, combo)}).assign(TyreLife=ages)
        wear = (model.wear(grid) + g * ages).to_numpy()
        lookup = pd.Series(np.maximum.accumulate(wear), index=ages)
        rows = np.ones(len(laps), dtype=bool)
        for k, v in zip(keys, combo):
            rows &= (laps[k].isna() & pd.isna(v)).to_numpy() | (laps[k] == v).to_numpy()
        out[rows] = laps.loc[rows, "TyreLife"].map(lookup).to_numpy()
    return out


def lap_predictions(laps: pd.DataFrame, cut: int, model: Linear, pace: str = "model",
                    monotone: bool = False) -> pd.Series:
    """Green-flag lap time for every row of `laps` (whose rows from the cut on hold PLAN_COLUMNS
    only). pace="model": Phase 1 curve with the in-race wear update and offsets from laps before
    the cut; with `monotone`, total wear (after the update) never falls as tyre age rises, and
    the offsets are fitted against that curve. pace="median": each driver's median usable lap
    before the cut."""
    before = laps[ev.usable(laps) & (laps["LapNumber"] < cut)]
    if pace == "median":
        med = before.groupby("Driver")["LapTimeSeconds"].median()
        return laps["Driver"].map(med).fillna(before["LapTimeSeconds"].median())
    curve = model.curve(laps)
    g0, s = ev.inrace_slope(laps, curve, cut, 0.0, False)
    g = 0.0 if s == 0 else g0 * s / (s + SHRINK)
    shifted = curve + g * laps["TyreLife"].astype(float)
    if monotone:
        fuel = model.fuel_seconds * laps["LapNumber"] / laps["TotalLaps"]
        shifted = monotone_wear(model, laps, g) - fuel
    priors = pd.DataFrame({"Driver": pd.Series(dtype=object), "Prior": pd.Series(dtype=float)})
    pred = absolute_predictions(laps, shifted, cut, priors, 0.0)
    return pred.fillna(shifted + (pred - shifted).median())


def replay(laps: pd.DataFrame, cut: int, model: Linear | None, comps: Components, timeline: pd.Series,
           pace: str = "model", monotone: bool = False) -> pd.DataFrame:
    """Predicted end time (seconds on the race clock) of every lap from the cut for each car
    running at the cut. Ends at the lap before the first red flag after the cut."""
    laps = laps.sort_values(["DriverNumber", "LapNumber"])
    at_cut = laps[(laps["LapNumber"] == cut) & laps["LapStart"].notna()]
    cars = sorted(at_cut["DriverNumber"])
    clock0 = at_cut["LapStart"].min()
    t0 = ((at_cut.set_index("DriverNumber")["LapStart"] - clock0).dt.total_seconds()).reindex(cars)

    known = laps[laps["LapNumber"] < cut]
    frame = pd.concat([known, _plan(laps, cut, cars)], ignore_index=True)
    green = lap_predictions(frame, cut, model, pace, monotone)
    future = frame[frame["LapNumber"] >= cut].assign(Green=green)
    red = [l for l in timeline.index[timeline == "RED"] if l >= cut]
    last = (min(red) - 1) if red else int(laps["TotalLaps"].iloc[0])
    future = future[future["LapNumber"] <= last]

    kind = future["LapNumber"].map(timeline).fillna("GREEN")
    lap_time = future["Green"] * kind.map(comps.ratio).fillna(1.0)
    track = str(laps["Track"].iloc[0])
    lap_time += np.where(future["PitIn"], [comps.loss(track, k) for k in kind], 0.0)
    times = pd.DataFrame({"DriverNumber": future["DriverNumber"], "LapNumber": future["LapNumber"], "Time": lap_time})
    grid = times.pivot(index="LapNumber", columns="DriverNumber", values="Time").reindex(columns=cars)

    clock = t0.to_numpy(dtype=float).copy()
    ends = {}
    for lap in grid.index:
        clock = clock + grid.loc[lap].to_numpy(dtype=float)
        if timeline.get(lap) == "SC" and timeline.get(lap + 1, "GREEN") != "SC":
            clock = _bunch(clock, comps.spacing, np.nanmedian(grid.loc[lap].to_numpy(dtype=float)))
        ends[lap] = clock.copy()
    out = pd.DataFrame(ends, index=cars).T
    out.index.name = "LapNumber"
    return out


def _bunch(clock: np.ndarray, spacing: float, lap_time: float) -> np.ndarray:
    """Close up the lead-lap train behind the safety car; lapped cars keep their place."""
    order = np.argsort(clock)
    new = clock.copy()
    leader = clock[order[0]]
    prev = None
    for i in order:
        if clock[i] - leader >= lap_time:  # a lap down: not part of the train
            continue
        if prev is not None:
            new[i] = min(clock[i], new[prev] + spacing)
        prev = i
    return new


# --- Baselines and scoring ------------------------------------------------------------------

def carry_forward(laps: pd.DataFrame, cut: int, timeline: pd.Series) -> pd.DataFrame:
    """Order and gaps at the cut, unchanged to the end (same red-flag cut-off as the replay)."""
    at_cut = laps[(laps["LapNumber"] == cut) & laps["LapStart"].notna()]
    clock0 = at_cut["LapStart"].min()
    t0 = (at_cut.set_index("DriverNumber")["LapStart"] - clock0).dt.total_seconds().sort_index()
    red = [l for l in timeline.index[timeline == "RED"] if l >= cut]
    last = (min(red) - 1) if red else int(laps["TotalLaps"].iloc[0])
    out = pd.DataFrame({lap: t0.to_numpy() for lap in range(cut, last + 1)}, index=t0.index).T
    out.index.name = "LapNumber"
    return out


def actual_state(laps: pd.DataFrame, results: pd.DataFrame, cut: int, timeline: pd.Series) -> dict:
    """What actually happened, for scoring only: finish order and gaps (or at the red flag), and
    gaps at 75% distance."""
    total = int(laps["TotalLaps"].iloc[0])
    clock0 = laps.loc[(laps["LapNumber"] == cut), "LapStart"].min()
    running = set(laps.loc[(laps["LapNumber"] == cut) & laps["LapStart"].notna(), "DriverNumber"])
    red = [l for l in timeline.index[timeline == "RED"] if l >= cut]

    def starts_at(lap):
        s = laps[(laps["LapNumber"] == lap) & laps["DriverNumber"].isin(running)].set_index("DriverNumber")["LapStart"]
        return (s.dropna() - clock0).dt.total_seconds()

    if red:
        at = starts_at(min(red))
        finish = {"Lap": min(red) - 1, "Order": at.rank(method="first"), "Time": at, "LeadLap": at}
    else:
        res = results[results["DriverNumber"].isin(running) & results["Status"].isin(["Finished", "Lapped"])]
        order = res.set_index("DriverNumber")["Position"].rank(method="first")
        lead = res[res["Status"] == "Finished"].set_index("DriverNumber")["TotalTimeSeconds"].dropna()
        finish = {"Lap": total, "Order": order, "Time": None, "LeadLap": lead}
    k = ev.cut_lap(total, 0.75)
    mid = starts_at(k) if (not red or k < min(red)) and k > cut else None
    return {"finish": finish, "mid_lap": k - 1, "mid": mid}


def score(pred: pd.DataFrame, actual: dict) -> dict:
    """Finishing position MAE, finish gap MAE (lead-lap finishers) and 75% gap MAE."""
    f = actual["finish"]
    end = pred.loc[f["Lap"]] if f["Lap"] in pred.index else pred.iloc[-1]
    cars = f["Order"].index.intersection(end.dropna().index)
    pos_pred = end[cars].rank(method="first")
    pos_act = f["Order"][cars].rank(method="first")
    lead = f["LeadLap"].index.intersection(end.dropna().index)
    gap_pred = end[lead] - end[lead].min()
    gap_act = f["LeadLap"][lead] - f["LeadLap"][lead].min()
    out = {
        "PosMAE": float((pos_pred - pos_act).abs().mean()),
        "Spearman": float(pos_pred.corr(pos_act, method="spearman")) if len(cars) > 2 else np.nan,
        "GapMAE": float((gap_pred - gap_act).abs().mean()),
        "Cars": len(cars), "LeadLapCars": len(lead),
    }
    if actual["mid"] is not None and actual["mid_lap"] in pred.index:
        mid = actual["mid"]
        p = pred.loc[actual["mid_lap"]]
        both = mid.index.intersection(p.dropna().index)
        out["MidGapMAE"] = float(((p[both] - p[both].min()) - (mid[both] - mid[both].min())).abs().mean())
    else:
        out["MidGapMAE"] = np.nan
    return out
