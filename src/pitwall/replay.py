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
COMPOUND_STEP = {"HARD": 1, "MEDIUM": 0, "SOFT": -1}  # steps from medium, softer = negative


@dataclass(frozen=True)
class Compounds:
    """Compound assumptions (Phase 2 plan sections 6 and 7). The Phase 1 curve is anchored at
    medium: hard wears fitted / m, soft fitted x m. Fresh-tyre pace: `gap` s/lap per
    hard/medium/soft step, softer faster. `wear_scale` multiplies every compound's wear;
    `fuel_only` drops tyre wear (the fuel/evolution trend alone). Offsets are fitted against
    the adjusted curve, so a gap or multiplier counts only relative to the compound a driver ran
    before the cut. The default changes nothing."""
    m: float = 1.0
    gap: float = 0.0
    wear_scale: float = 1.0
    fuel_only: bool = False

    def factor(self, compound) -> float:
        if self.fuel_only:
            return 0.0
        step = COMPOUND_STEP.get(compound)
        return self.wear_scale * (1.0 if step is None else self.m ** (-step))

    def pace(self, compound) -> float:
        return self.gap * COMPOUND_STEP.get(compound, 0)

    @property
    def neutral(self) -> bool:
        return self == Compounds()


def scale_wear(wear: np.ndarray, factor: float) -> np.ndarray:
    """Wear over ages 0.. scaled by `factor` about its age-0 value (unchanged at 1)."""
    return wear if factor == 1.0 else wear[0] + factor * (wear - wear[0])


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
    vsc_slope: float = 0.0  # lap time x (1 + vsc_slope * share of the lap under VSC)
    vsc_loss_drop: float = 0.0  # stop loss falls by this times the in-lap's VSC share

    def loss(self, track: str, kind: str) -> float:
        if kind in ("SC", "VSC"):
            return self.neutral_loss.get(kind, self.pooled_loss)
        return self.track_loss.get(track, self.pooled_loss)


def stop_losses(laps: pd.DataFrame, timelines: dict[int, pd.Series]) -> tuple[pd.DataFrame, dict]:
    """Every stop in `laps` (in-lap after lap 1, no red flag on its in- or out-lap) with its
    loss: in-lap + out-lap minus the driver's green median times the neutralised-lap ratios.
    Returns the stops and the ratios."""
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
    return stops, ratio


def fit_components(laps: pd.DataFrame, timelines: dict[int, pd.Series]) -> Components:
    """Pit loss, neutralised-lap pace and SC spacing from the races in `laps` (which must not
    include the race being replayed)."""
    stops, ratio = stop_losses(laps, timelines)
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


def race_periods(table: pd.DataFrame) -> dict[int, list]:
    """The actual neutralised spans of each race, (start, end, kind) in UTC."""
    from pitwall.cleaning import lap_intervals
    from pitwall.openf1 import load_race_control, race_calendar

    out = {}
    for race, laps in table.groupby("RaceId"):
        year, rnd = int(laps["Year"].iloc[0]), int(laps["Round"].iloc[0])
        key = int(race_calendar(year).set_index("Round").loc[rnd, "SessionKey"])
        _, end = lap_intervals(laps.sort_values(["DriverNumber", "LapNumber"]))
        out[race] = typed_periods(load_race_control(key), end.max())
    return out


def neutral_shares(laps: pd.DataFrame, periods: dict[int, list]) -> pd.DataFrame:
    """Share of each car's own lap under VSC, SC and red flag."""
    from pitwall.cleaning import lap_intervals

    frames = []
    for race, rl in laps.groupby("RaceId"):
        rl = rl.sort_values(["DriverNumber", "LapNumber"])
        start, end = lap_intervals(rl)
        dur = (end - start).dt.total_seconds()
        out = pd.DataFrame(index=rl.index)
        for kind in ("VSC", "SC", "RED"):
            spans = [(a, b) for a, b, k in periods.get(race, []) if k == kind]
            ov = sum(((np.minimum(end, b) - np.maximum(start, a)).dt.total_seconds().clip(lower=0)) for a, b in spans) if spans else 0.0
            out[f"f{kind}"] = (ov / dur).clip(0, 1) if spans else 0.0
        frames.append(out)
    return pd.concat(frames).reindex(laps.index)


def fit_vsc(laps: pd.DataFrame, periods: dict[int, list], comps: Components) -> Components:
    """Time-based VSC component: pace slope in the VSC share of a lap (through the origin), and
    how much less a stop costs when its in-lap is under VSC (green median minus the median of
    stops with the in-lap at least half under VSC; 0 with fewer than 3 such stops)."""
    shares = neutral_shares(laps, periods)
    med = _clean_median(laps)
    base = pd.Series(med.reindex(pd.MultiIndex.from_frame(laps[["RaceId", "DriverNumber"]])).to_numpy(), index=laps.index)
    plain = (laps["LapTimeSeconds"].notna() & ~laps["PitIn"] & ~laps["PitOut"] & (laps["LapNumber"] > 1) & laps["rain_ok"]
             & (shares["fSC"] == 0) & (shares["fRED"] == 0) & (shares["fVSC"] > 0) & base.notna())
    f, ratio = shares.loc[plain, "fVSC"], laps.loc[plain, "LapTimeSeconds"] / base[plain]
    slope = float((f * (ratio - 1)).sum() / (f * f).sum()) if plain.any() else 0.0

    ordered = laps.sort_values(["RaceId", "DriverNumber", "LapNumber"])
    nxt = ordered.groupby(["RaceId", "DriverNumber"]).shift(-1)
    stop = (nxt["Stint"] > ordered["Stint"]) & (nxt["LapNumber"] == ordered["LapNumber"] + 1) & (ordered["LapNumber"] > 1)
    st = ordered[stop]
    out_idx = nxt.loc[st.index]
    f_in = shares.loc[st.index, "fVSC"].to_numpy()
    # The out-lap is the next row of the same driver.
    out_rows = ordered.index.to_series().groupby([ordered["RaceId"], ordered["DriverNumber"]]).shift(-1).loc[st.index]
    f_out = shares.reindex(out_rows.to_numpy())["fVSC"].to_numpy()
    neutral = (shares.loc[st.index, ["fSC", "fRED"]].sum(axis=1).to_numpy()
               + shares.reindex(out_rows.to_numpy())[["fSC", "fRED"]].sum(axis=1).to_numpy())
    b = base.loc[st.index].to_numpy()
    lost = st["LapTimeSeconds"].to_numpy() + out_idx["LapTimeSeconds"].to_numpy() - b * (2 + slope * (f_in + f_out))
    ok = ~np.isnan(lost) & (neutral == 0)
    green = ok & (f_in == 0) & (f_out == 0)
    vsc = ok & (f_in >= 0.5)
    drop = float(np.median(lost[green]) - np.median(lost[vsc])) if vsc.sum() >= 3 and green.any() else 0.0
    return Components(**{**comps.__dict__, "vsc_slope": slope, "vsc_loss_drop": drop})


# --- Traffic --------------------------------------------------------------------------------

TRAFFIC_WINDOW = 1.0  # a car starting a lap within this of the car ahead is in traffic
PASS_MARGIN = 0.1  # cumulative rule: a passing car ends the lap at least this far ahead


@dataclass
class Traffic:
    intercept: float = -3.0
    slope: float = 1.0  # per second of pace advantage over the car ahead
    track: dict = field(default_factory=dict)
    dirty_air: float = 0.0  # extra time per lap within the window of the car ahead
    min_gap: float = 0.5  # closest a held car sits behind the car ahead
    window: float = TRAFFIC_WINDOW
    rule: str = "threshold"  # "threshold": pass if P >= 0.5 this lap; "cumulative": see replay
    costs: tuple = (0.0, 0.0)  # traffic costs for cleaning the offsets only (<1s, 1-2s)

    def p_pass(self, advantage, track: str):
        z = self.intercept + self.slope * np.asarray(advantage, dtype=float) + self.track.get(track, 0.0)
        return 1 / (1 + np.exp(-z))

    def passes(self, advantage: float, track: str) -> bool:
        return bool(self.p_pass(advantage, track) >= 0.5)


def following_laps(laps: pd.DataFrame, model: Linear, timelines: dict[int, pd.Series]) -> pd.DataFrame:
    """Green laps starting within the traffic window of the car ahead, from whole races (for
    fitting and checking the traffic component). Advantage = the car ahead's expected lap time
    minus the follower's, from the tyre model plus clean-air driver levels over the whole race.
    Passed = ahead of that car at the start of the next lap."""
    laps = laps.sort_values(["RaceId", "LapNumber", "LapStart"]).copy()
    curve = model.curve(laps)
    resid = laps["LapTimeSeconds"] - curve
    gap = gap_ahead(laps)
    use = ev.usable(laps)
    clean = use & (gap.isna() | (gap >= CLEAN_GAP))
    lvl_clean = resid[clean].groupby([laps.loc[clean, "RaceId"], laps.loc[clean, "DriverNumber"]]).agg(["mean", "size"])
    lvl_all = resid[use].groupby([laps.loc[use, "RaceId"], laps.loc[use, "DriverNumber"]]).mean()
    level = lvl_clean["mean"].reindex(lvl_all.index).where(lvl_clean["size"].reindex(lvl_all.index).fillna(0) >= MIN_CLEAN_LAPS, lvl_all)
    key = pd.MultiIndex.from_frame(laps[["RaceId", "DriverNumber"]])
    laps["Expected"] = curve + level.reindex(key).to_numpy()
    laps["Gap"] = gap
    status = pd.Series([timelines.get(r, pd.Series(dtype=object)).get(l, "GREEN") for r, l in zip(laps["RaceId"], laps["LapNumber"])], index=laps.index)
    busy = laps["PitIn"] | laps["PitOut"]
    grp = laps.groupby(["RaceId", "LapNumber"])
    laps["AheadCar"] = grp["DriverNumber"].shift(1)
    laps["AheadExpected"] = grp["Expected"].shift(1)
    laps["AheadBusy"] = grp["PitIn"].shift(1).fillna(False).astype(bool) | grp["PitOut"].shift(1).fillna(False).astype(bool)
    seconds = (laps["LapStart"] - pd.Timestamp("2000-01-01", tz="UTC")).dt.total_seconds()
    nxt = pd.Series(seconds.to_numpy(), index=pd.MultiIndex.from_frame(laps[["RaceId", "LapNumber", "DriverNumber"]]))
    rows = laps[(status == "GREEN") & (laps["Gap"] < TRAFFIC_WINDOW) & ~busy & ~laps["AheadBusy"]
                & (laps["LapNumber"] > 1) & laps["LapTimeSeconds"].notna() & laps["Expected"].notna()
                & laps["AheadExpected"].notna()].copy()
    me = pd.MultiIndex.from_arrays([rows["RaceId"], rows["LapNumber"] + 1, rows["DriverNumber"]])
    them = pd.MultiIndex.from_arrays([rows["RaceId"], rows["LapNumber"] + 1, rows["AheadCar"].astype(int)])
    t_me = nxt.reindex(me).to_numpy(dtype=float)
    t_them = nxt.reindex(them).to_numpy(dtype=float)
    rows["Passed"] = t_me < t_them
    rows["NextGap"] = t_me - t_them
    rows = rows[~np.isnan(t_me) & ~np.isnan(t_them)]
    rows["Advantage"] = rows["AheadExpected"] - rows["Expected"]
    rows["Excess"] = rows["LapTimeSeconds"] - rows["Expected"]
    return rows[["RaceId", "Track", "LapNumber", "DriverNumber", "AheadCar", "Gap", "Advantage", "Passed", "NextGap", "Excess"]]


def fit_traffic(rows: pd.DataFrame, track_ridge: float = 20.0) -> Traffic:
    """Logistic pass model (intercept + advantage + ridge-shrunk track terms, by Newton's
    method); dirty-air loss = median excess lap time when following a car expected to be at
    least as fast and not passing; min gap = median gap behind a car that holds a faster one."""
    tracks = sorted(rows["Track"].unique())
    X = np.column_stack([np.ones(len(rows)), rows["Advantage"].to_numpy()] + [(rows["Track"] == t).to_numpy(float) for t in tracks])
    y = rows["Passed"].to_numpy(float)
    pen = np.r_[0.0, 0.0, np.full(len(tracks), track_ridge)]
    beta = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ beta))
        grad = X.T @ (y - p) - pen * beta
        hess = (X * (p * (1 - p))[:, None]).T @ X + np.diag(pen)
        step = np.linalg.solve(hess, grad)
        beta += step
        if np.abs(step).max() < 1e-8:
            break
    unforced = rows[(rows["Advantage"] <= 0) & ~rows["Passed"]]
    held = rows[(rows["Advantage"] > 0) & ~rows["Passed"]]
    return Traffic(
        intercept=float(beta[0]), slope=float(beta[1]), track=dict(zip(tracks, beta[2:].tolist())),
        dirty_air=float(unforced["Excess"].median()) if len(unforced) else 0.0,
        min_gap=float(held["NextGap"].median()) if len(held) else 0.5,
    )


def fit_traffic_costs(laps: pd.DataFrame, model: Linear) -> tuple[float, float]:
    """Cost of a lap starting within 1s, and 1-2s, of the car ahead: usable-lap residuals from
    the tyre model regressed on the two indicators with race-lap and driver-within-race
    effects (both projected out)."""
    use = laps[ev.usable(laps)].copy()
    use["Gap"] = gap_ahead(laps).loc[use.index]
    use["Resid"] = use["LapTimeSeconds"] - model.curve(laps).loc[use.index]
    use = use[use["Resid"].notna()]
    X = np.column_stack([(use["Gap"] < TRAFFIC_WINDOW).to_numpy(float),
                         ((use["Gap"] >= TRAFFIC_WINDOW) & (use["Gap"] < CLEAN_GAP)).to_numpy(float)])
    groups = [pd.factorize(pd.MultiIndex.from_frame(use[["RaceId", "LapNumber"]]))[0],
              pd.factorize(pd.MultiIndex.from_frame(use[["RaceId", "DriverNumber"]]))[0]]
    Xt = np.column_stack([ev.demean(X[:, j], groups) for j in range(2)])
    yt = ev.demean(use["Resid"].to_numpy(), groups)
    b = np.linalg.lstsq(Xt, yt, rcond=None)[0]
    return float(b[0]), float(b[1])


def predicted_passes(rows: pd.DataFrame, traffic: Traffic, rule: str) -> pd.DataFrame:
    """Apply a pass rule to the actual following episodes (consecutive laps behind the same car
    inside the window). Per episode: whether the rule passes within it, and whether the car
    actually passed."""
    out = []
    rows = rows.sort_values(["RaceId", "DriverNumber", "LapNumber"])
    for (race, car), g in rows.groupby(["RaceId", "DriverNumber"]):
        new = (g["AheadCar"] != g["AheadCar"].shift()) | (g["LapNumber"] != g["LapNumber"].shift() + 1)
        for _, ep in g.groupby(new.cumsum()):
            survive, predicted = 1.0, False
            for row in ep.itertuples():
                p = float(traffic.p_pass(row.Advantage, row.Track))
                if rule == "threshold":
                    predicted |= p >= 0.5
                else:
                    survive *= 1 - (p if row.Advantage > 0 else 0.0)
                    predicted |= 1 - survive >= 0.5
                if predicted:
                    break
            out.append({"RaceId": race, "Predicted": predicted, "Actual": bool(ep["Passed"].any())})
    return pd.DataFrame(out)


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


def monotone_wear(model: Linear, laps: pd.DataFrame, g: float, compounds: Compounds | None = None) -> pd.Series:
    """The model's wear plus g * age, made non-decreasing in tyre age: at each age, the running
    maximum of that wear over ages 0..age. Fuel trend not included. With `compounds`, each
    compound's wear (with the update) is first scaled by its factor."""
    keys = ["RaceId", "Track", "Compound", "CNumber"]
    combos = laps[keys].drop_duplicates()
    top = int(laps["TyreLife"].max())
    ages = np.arange(0, top + 1)
    out = pd.Series(np.nan, index=laps.index)
    for combo in combos.itertuples(index=False):
        grid = pd.DataFrame({k: [v] * len(ages) for k, v in zip(keys, combo)}).assign(TyreLife=ages)
        wear = (model.wear(grid) + g * ages).to_numpy()
        if compounds is not None:
            wear = scale_wear(wear, compounds.factor(combo[2]))
        lookup = pd.Series(np.maximum.accumulate(wear), index=ages)
        rows = np.ones(len(laps), dtype=bool)
        for k, v in zip(keys, combo):
            rows &= (laps[k].isna() & pd.isna(v)).to_numpy() | (laps[k] == v).to_numpy()
        out[rows] = laps.loc[rows, "TyreLife"].map(lookup).to_numpy()
    return out


CLEAN_GAP = 2.0  # a lap is in clean air if it starts at least this far behind the car ahead
MIN_CLEAN_LAPS = 5


def gap_ahead(laps: pd.DataFrame) -> pd.Series:
    """Seconds to the car ahead on the same lap at the start of each lap (NaN for the leader)."""
    order = laps.sort_values(["RaceId", "LapNumber", "LapStart"])
    gaps = order.groupby(["RaceId", "LapNumber"])["LapStart"].diff().dt.total_seconds()
    return gaps.reindex(laps.index)


def traffic_cost(gap: pd.Series, costs: tuple[float, float]) -> np.ndarray:
    """Fitted time cost of a lap starting within 1s, or 1-2s, of the car ahead."""
    near = (gap < TRAFFIC_WINDOW).to_numpy()
    mid = ((gap >= TRAFFIC_WINDOW) & (gap < CLEAN_GAP)).to_numpy()
    return np.where(near, costs[0], np.where(mid, costs[1], 0.0))


def _driver_level(resid: pd.Series, laps: pd.DataFrame, cut: int, offsets: str, dirty_air: float,
                  costs: tuple[float, float] = (0.0, 0.0)) -> pd.Series:
    """Each driver's mean residual over usable laps before the cut. offsets="clean": over laps
    starting at least CLEAN_GAP behind the car ahead when the driver has MIN_CLEAN_LAPS of them;
    otherwise (fallback) over all usable laps, with `dirty_air` taken off laps that start
    within the traffic window (1s) of the car ahead."""
    rows = laps[ev.usable(laps) & (laps["LapNumber"] < cut)]
    r = resid.loc[rows.index]
    if offsets == "all":
        return r.groupby(rows["Driver"]).mean()
    gap = gap_ahead(laps[laps["LapNumber"] < cut]).loc[rows.index]
    if offsets == "costed":
        return (r - traffic_cost(gap, costs)).groupby(rows["Driver"]).mean()
    clean = gap.isna() | (gap >= CLEAN_GAP)
    by_clean = r[clean].groupby(rows.loc[clean, "Driver"]).agg(["mean", "size"])
    corrected = r - np.where(gap < TRAFFIC_WINDOW, dirty_air, 0.0)
    fallback = corrected.groupby(rows["Driver"]).mean()
    use_clean = by_clean["size"].reindex(fallback.index).fillna(0) >= MIN_CLEAN_LAPS
    return by_clean["mean"].reindex(fallback.index).where(use_clean, fallback)


def lap_predictions(laps: pd.DataFrame, cut: int, model: Linear, pace: str = "model",
                    monotone: bool = False, offsets: str = "all", dirty_air: float = 0.0,
                    costs: tuple[float, float] = (0.0, 0.0), compounds: Compounds | None = None) -> pd.Series:
    """Green-flag lap time for every row of `laps` (whose rows from the cut on hold PLAN_COLUMNS
    only). pace="model": Phase 1 curve with the in-race wear update and offsets from laps before
    the cut; with `monotone`, total wear (after the update) never falls as tyre age rises, and
    the offsets are fitted against that curve. pace="median": each driver's median usable lap
    before the cut. offsets="clean": offsets (or medians) from clean-air laps (see
    `_driver_level`). offsets="costed": all usable laps before the cut, each with its fitted
    traffic cost (`costs`, for laps within 1s and 1-2s of the car ahead) taken off.
    `compounds` (monotone only): wear factors and pace gaps by compound, see `Compounds`."""
    before = laps[ev.usable(laps) & (laps["LapNumber"] < cut)]
    if pace == "median":
        if offsets == "all":
            med = before.groupby("Driver")["LapTimeSeconds"].median()
        elif offsets == "costed":
            gap = gap_ahead(laps[laps["LapNumber"] < cut]).loc[before.index]
            med = (before["LapTimeSeconds"] - traffic_cost(gap, costs)).groupby(before["Driver"]).median()
        else:
            gap = gap_ahead(laps[laps["LapNumber"] < cut]).loc[before.index]
            clean = gap.isna() | (gap >= CLEAN_GAP)
            by_clean = before[clean].groupby("Driver")["LapTimeSeconds"].agg(["median", "size"])
            corrected = before["LapTimeSeconds"] - np.where(gap < TRAFFIC_WINDOW, dirty_air, 0.0)
            fallback = corrected.groupby(before["Driver"]).median()
            use = by_clean["size"].reindex(fallback.index).fillna(0) >= MIN_CLEAN_LAPS
            med = by_clean["median"].reindex(fallback.index).where(use, fallback)
        return laps["Driver"].map(med).fillna(before["LapTimeSeconds"].median())
    curve = model.curve(laps)
    g0, s = ev.inrace_slope(laps, curve, cut, 0.0, False)
    g = 0.0 if s == 0 else g0 * s / (s + SHRINK)
    shifted = curve + g * laps["TyreLife"].astype(float)
    if monotone:
        fuel = model.fuel_seconds * laps["LapNumber"] / laps["TotalLaps"]
        shifted = monotone_wear(model, laps, g, compounds) - fuel
        if compounds is not None and compounds.gap != 0.0:
            shifted = shifted + laps["Compound"].map(compounds.pace).fillna(0.0)
    if offsets == "all":
        priors = pd.DataFrame({"Driver": pd.Series(dtype=object), "Prior": pd.Series(dtype=float)})
        pred = absolute_predictions(laps, shifted, cut, priors, 0.0)
        return pred.fillna(shifted + (pred - shifted).median())
    level = _driver_level(laps["LapTimeSeconds"] - shifted, laps, cut, offsets, dirty_air, costs)
    return shifted + laps["Driver"].map(level).fillna(level.median())


def _overlap(start: np.ndarray, end: np.ndarray, periods: list[tuple[float, float]]) -> np.ndarray:
    total = np.zeros_like(start)
    for a, b in periods:
        total += np.clip(np.minimum(end, b) - np.maximum(start, a), 0, None)
    return total


def replay_inputs(laps: pd.DataFrame, cut: int, model: Linear | None, comps: Components, timeline: pd.Series,
                  pace: str = "model", monotone: bool = False, offsets: str = "all",
                  traffic: "Traffic | None" = None, vsc_periods: list | None = None,
                  compounds: Compounds | None = None) -> dict:
    """Everything the replay loop needs, as lap x car grids (see `replay`)."""
    laps = laps.sort_values(["DriverNumber", "LapNumber"])
    at_cut = laps[(laps["LapNumber"] == cut) & laps["LapStart"].notna()]
    cars = sorted(at_cut["DriverNumber"])
    clock0 = at_cut["LapStart"].min()
    t0 = ((at_cut.set_index("DriverNumber")["LapStart"] - clock0).dt.total_seconds()).reindex(cars)

    known = laps[laps["LapNumber"] < cut]
    frame = pd.concat([known, _plan(laps, cut, cars)], ignore_index=True)
    dirty = traffic.dirty_air if traffic is not None else 0.0
    costs = tuple(traffic.costs) if traffic is not None else (0.0, 0.0)
    green = lap_predictions(frame, cut, model, pace, monotone, offsets, dirty, costs, compounds)
    future = frame[frame["LapNumber"] >= cut].assign(Green=green)
    red = [l for l in timeline.index[timeline == "RED"] if l >= cut]
    last = (min(red) - 1) if red else int(laps["TotalLaps"].iloc[0])
    future = future[future["LapNumber"] <= last]

    kind = future["LapNumber"].map(timeline).fillna("GREEN")
    if vsc_periods is not None:
        kind = kind.replace("VSC", "GREEN")  # handled by time below
    track = str(laps["Track"].iloc[0])
    ratio = kind.map(comps.ratio).fillna(1.0)
    base = future["Green"] * ratio
    loss = np.where(future["PitIn"], [comps.loss(track, k) for k in kind], 0.0)
    cols = {"Base": base, "Loss": loss, "PitIn": future["PitIn"].astype(float), "PitOut": future["PitOut"].astype(float),
            "Green": future["Green"], "Ratio": ratio}
    grids = {
        name: pd.DataFrame({"DriverNumber": future["DriverNumber"], "LapNumber": future["LapNumber"], "V": values})
        .pivot(index="LapNumber", columns="DriverNumber", values="V").reindex(columns=cars)
        for name, values in cols.items()
    }
    vsc = [((a - clock0).total_seconds(), (b - clock0).total_seconds()) for a, b in (vsc_periods or [])]
    return {"cars": cars, "t0": t0, "clock0": clock0, "frame": frame, "future": future, "grids": grids,
            "vsc": vsc, "track": track, "last": last}


def replay(laps: pd.DataFrame, cut: int, model: Linear | None, comps: Components, timeline: pd.Series,
           pace: str = "model", monotone: bool = False, offsets: str = "all",
           traffic: "Traffic | None" = None, vsc_periods: list | None = None) -> pd.DataFrame:
    """Predicted end time (seconds on the race clock) of every lap from the cut for each car
    running at the cut. Ends at the lap before the first red flag after the cut.

    With `vsc_periods` (hindsight: the actual VSC spans as UTC timestamps), each car's lap is
    slowed by the share of it actually under VSC (`comps.vsc_slope`), and a stop's loss falls
    by `comps.vsc_loss_drop` times the in-lap's VSC share; otherwise VSC is a whole-lap ratio
    by the leader's lap. With `traffic`, a car starting a green lap within the traffic window
    of the car ahead either passes it (pass model) or is held behind it."""
    inp = replay_inputs(laps, cut, model, comps, timeline, pace, monotone, offsets, traffic, vsc_periods)
    cars, t0, grids, vsc, track = inp["cars"], inp["t0"], inp["grids"], inp["vsc"], inp["track"]

    clock = t0.to_numpy(dtype=float).copy()
    behind = np.full(len(cars), -1)  # car each car is held behind (cumulative rule)
    survive = np.ones(len(cars))  # running product of (1 - p) while behind it
    ends = {}
    for lap in grids["Base"].index:
        start = clock.copy()
        lap_time = grids["Base"].loc[lap].to_numpy(dtype=float)
        lap_loss = grids["Loss"].loc[lap].to_numpy(dtype=float)
        share = np.zeros_like(start)
        if vsc:
            share = _overlap(start, start + lap_time, vsc) / lap_time
            lap_time = lap_time * (1 + comps.vsc_slope * share)
            lap_loss = np.where(lap_loss > 0, lap_loss - comps.vsc_loss_drop * share, 0.0)
        end = start + lap_time + lap_loss
        if traffic is not None and timeline.get(lap) == "GREEN":
            busy = (grids["PitIn"].loc[lap].to_numpy() + grids["PitOut"].loc[lap].to_numpy()) > 0
            order = [i for i in np.argsort(start) if not np.isnan(start[i])]
            following = set()
            for ahead, i in zip(order, order[1:]):
                if busy[i] or busy[ahead] or share[i] > 0 or start[i] - start[ahead] >= traffic.window:
                    continue
                advantage = lap_time[ahead] - lap_time[i]
                if traffic.rule == "cumulative":
                    # Accumulate 1 - prod(1 - p) while behind the same car inside the window;
                    # pass once it reaches 0.5. No pace advantage, no pass.
                    if behind[i] != ahead:
                        survive[i] = 1.0
                    p = float(traffic.p_pass(advantage, track)) if advantage > 0 else 0.0
                    survive[i] *= 1 - p
                    if 1 - survive[i] >= 0.5:
                        end[i] = min(end[i], end[ahead] - PASS_MARGIN)  # the pass completes this lap
                        continue
                    behind[i] = ahead
                    following.add(i)
                elif traffic.passes(advantage, track):
                    continue
                end[i] = max(end[i] + traffic.dirty_air, end[ahead] + traffic.min_gap)
            for i in range(len(start)):
                if i not in following:
                    behind[i], survive[i] = -1, 1.0
        elif traffic is not None:
            behind[:], survive[:] = -1, 1.0
        clock = end
        if timeline.get(lap) == "SC" and timeline.get(lap + 1, "GREEN") != "SC":
            clock = _bunch(clock, comps.spacing, np.nanmedian(grids["Base"].loc[lap].to_numpy(dtype=float)))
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
