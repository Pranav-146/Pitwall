"""Forecast mode, step 1: when does each car stop next, from what is known at the cut?

Rules in notes/phase2_forecast_step1.md, fixed before the model was fitted on real races. A
logistic model gives the chance of a stop on each lap; `forecast` simulates it forward with
drawn safety cars. The baselines (the plan's fixed rule, the other races' median next stop, the
other races' share of cars stopping again) are here too. `fit` never sees the race left out;
`state_at_cut` and `open_neutral` read nothing after the start of the cut lap.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from pitwall import evaluation as ev
from pitwall import replay as rp
from pitwall import strategy as sg
from pitwall.cleaning import typed_periods

DRY = ("SOFT", "MEDIUM", "HARD")
FEATURES = ("age ratio", "age ratio squared", "reach", "laps left share", "last ten laps", "SC", "VSC",
            "needs compound", "needs compound x distance done")
RIDGE = 1.0  # on standardised inputs, intercept free; fixed, not chosen
TRACK_WEIGHT = 1.0  # the pooled share counts as this many races when shrinking a track's value
RATIO_CAP, REACH_CAP = 2.0, 4.0
LONG_QUANTILE = 0.9  # fixed rule: "longest typical stint"
MAX_K = 20


# --- One race's facts (for fitting and for the truth) ----------------------------------------

def _is_red(timeline, lap):
    return timeline.get(lap) == "RED" or timeline.get(lap + 1) == "RED"


def neutral_runs(timeline: pd.Series) -> list[tuple[str, int, int]]:
    """(kind, first lap, laps) of each SC or VSC, in leader laps."""
    out, prev = [], None
    for lap, kind in timeline.sort_index().items():
        if kind in ("SC", "VSC"):
            if kind != prev:
                out.append([kind, int(lap), 0])
            out[-1][2] += 1
        prev = kind
    return [tuple(x) for x in out]


def next_stops(laps: pd.DataFrame, cut: int, timeline: pd.Series) -> pd.DataFrame:
    """The truth for every car running at the cut. Next: in-lap of its first stop from the cut on
    (NaN if none seen). CutOff: None, "retired" or "red flag" if the car stopped being observed
    before any stop; then Seen is the last lap known to have had no stop. A stop with a red in-
    or out-lap is not a stop: the car is cut off there."""
    stops = rp._stops(laps)
    cars = sorted(laps.loc[(laps["LapNumber"] == cut) & laps["LapStart"].notna(), "DriverNumber"])
    red = min((l for l in timeline.index if l >= cut and timeline[l] == "RED"), default=None)
    rows = []
    for car in cars:
        mine = stops.loc[(stops["DriverNumber"] == car) & (stops["InLap"] >= cut), "InLap"]
        n = int(mine.min()) if len(mine) else None
        last = int(laps.loc[laps["DriverNumber"] == car, "LapNumber"].max())
        row = {"Car": int(car), "Next": np.nan, "Kind": None, "CutOff": None, "Seen": np.nan}
        if n is not None and (red is None or n + 1 < red):
            a, b = timeline.get(n), timeline.get(n + 1)
            kind = a if a in ("SC", "VSC") else "GREEN" if (a == "GREEN" and b == "GREEN") else "MIXED"
            row.update(Next=n, Kind=kind)
        elif red is not None and last >= red - 1:
            row.update(CutOff="red flag", Seen=max(red - 2, cut - 1))
        elif not sg.ran_to_the_end(laps, car):
            row.update(CutOff="retired", Seen=max(last - 1, cut - 1))
        rows.append(row)
    return pd.DataFrame(rows).set_index("Car")


def race_facts(laps: pd.DataFrame, timeline: pd.Series, swapped: dict | None = None) -> dict:
    """Everything `fit` uses from one race. `swapped`: compounds a car used on lap 1 before a
    red-flag tyre change that the lap table doesn't show (Monaco 2024)."""
    swapped = swapped or {}
    total, track = int(laps["TotalLaps"].iloc[0]), str(laps["Track"].iloc[0])
    laps = laps.sort_values(["DriverNumber", "LapNumber"])
    stops = rp._stops(laps)
    key = laps.set_index(["DriverNumber", "LapNumber"])
    first = ev.cut_lap(total, min(ev.CUTS))
    srows, ends, risk = [], [], []
    for car, rows in laps.groupby("DriverNumber"):
        inlaps = set(stops.loc[stops["DriverNumber"] == car, "InLap"].astype(int))
        for a in sorted(inlaps):
            if _is_red(timeline, a):
                continue
            before, after = key.loc[(car, a)], key.loc[(car, a + 1)]
            green = timeline.get(a) == "GREEN" and timeline.get(a + 1) == "GREEN"
            srows.append({"InLap": a, "Compound": before["Compound"], "To": after["Compound"],
                          "Age": int(before["TyreLife"]), "Green": green})
            ends.append({"Compound": before["Compound"], "Age": int(before["TyreLife"])})
        done = sg.ran_to_the_end(laps, car)
        last = rows.iloc[-1]
        if done:
            ends.append({"Compound": last["Compound"], "Age": int(last["TyreLife"])})
        used = set(swapped.get(car, ()))
        top = min(int(last["LapNumber"]) - (0 if done else 1), total - 1)
        for r in rows[["LapNumber", "Compound", "TyreLife"]].itertuples(index=False):
            used.add(r.Compound)
            lap = int(r.LapNumber)
            if lap < first or lap > top or _is_red(timeline, lap):
                continue
            kind = timeline.get(lap)
            risk.append({"Lap": lap, "Compound": r.Compound, "Age": float(r.TyreLife), "SC": kind == "SC",
                         "VSC": kind == "VSC", "Needs": len(used & set(DRY)) < 2, "Stop": lap in inlaps})
    runs = [x for x in neutral_runs(timeline) if x[1] >= 2]
    quiet = sum(1 for lap in range(2, total + 1) if timeline.get(lap) in ("GREEN", "RESTART"))
    return {"total": total, "track": track, "stops": pd.DataFrame(srows, columns=["InLap", "Compound", "To", "Age", "Green"]),
            "ends": pd.DataFrame(ends, columns=["Compound", "Age"]), "risk": pd.DataFrame(risk), "runs": runs, "quiet": quiet,
            "truth": {f: next_stops(laps, ev.cut_lap(total, f), timeline) for f in ev.CUTS}}


# --- What is known at the cut ----------------------------------------------------------------

def state_at_cut(laps: pd.DataFrame, cut: int, swapped: dict | None = None) -> dict:
    """Each running car's tyre at the start of the cut lap and the compounds it has used."""
    known = laps[laps["LapNumber"] <= cut]
    at = known[(known["LapNumber"] == cut) & known["LapStart"].notna()].sort_values("DriverNumber")
    used = known.groupby("DriverNumber")["Compound"].agg(set)
    cars = [int(c) for c in at["DriverNumber"]]
    return {"cars": cars, "cut": int(cut), "total": int(at["TotalLaps"].iloc[0]), "track": str(at["Track"].iloc[0]),
            "compound": at["Compound"].to_numpy(dtype=object), "age": at["TyreLife"].to_numpy(dtype=float),
            "needs": np.array([len((used[c] | set((swapped or {}).get(c, ()))) & set(DRY)) < 2 for c in cars])}


def open_neutral(race_control: pd.DataFrame, laps: pd.DataFrame, cut: int) -> tuple[str, int] | None:
    """(kind, laps already run) of an SC or VSC out at the start of the cut lap, from messages up
    to that moment only."""
    starts = laps[laps["LapNumber"] <= cut].groupby("LapNumber")["LapStart"].min()
    now = starts[cut]
    periods = typed_periods(race_control[race_control["date"] <= now], now)
    if not periods or periods[-1][1] != now or periods[-1][2] not in ("SC", "VSC"):
        return None
    before = starts.index[(starts <= periods[-1][0]).to_numpy()]
    return periods[-1][2], int(cut - (before.max() if len(before) else 1))


# --- Fit -------------------------------------------------------------------------------------

def shrunk_share(d: pd.DataFrame, track: str, quantile: float = 0.5) -> dict:
    """Per compound: that quantile of tyre age as a share of race distance, the track's own value
    shrunk towards the pooled one. `d`: columns RaceId, Track, Compound, Share."""
    out = {}
    for c in DRY:
        g = d[d["Compound"] == c]
        pooled = g if len(g) else d
        value = float(pooled["Share"].quantile(quantile))
        own = g[g["Track"] == track]
        n = own["RaceId"].nunique()
        out[c] = (n * float(own["Share"].quantile(quantile)) + TRACK_WEIGHT * value) / (n + TRACK_WEIGHT) if n else value
    return out


def design(compound, age, lap, total, sc, vsc, needs, typical) -> np.ndarray:
    """The model's inputs. `typical`: typical tyre age at a stop, in laps, for each row."""
    left = total - lap
    ratio = np.minimum(age / typical, RATIO_CAP)
    share = left / total
    return np.stack(np.broadcast_arrays(ratio, ratio**2, np.minimum((age + left) / typical, REACH_CAP), share,
                                        np.minimum(left, 10) / 10, sc, vsc, needs, needs * (1 - share)), axis=-1).astype(float)


def ridge_logistic(X: np.ndarray, y: np.ndarray, ridge: float = RIDGE) -> tuple:
    mu, sd = X.mean(axis=0), X.std(axis=0)
    sd = np.where(sd > 0, sd, 1.0)
    Z = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    pen = np.r_[0.0, np.full(X.shape[1], ridge)]
    beta = np.zeros(Z.shape[1])
    beta[0] = np.log(y.mean() / (1 - y.mean()))
    for _ in range(100):
        p = 1 / (1 + np.exp(-Z @ beta))
        step = np.linalg.solve((Z * (p * (1 - p))[:, None]).T @ Z + np.diag(pen), Z.T @ (y - p) - pen * beta)
        beta = beta + step
        if np.abs(step).max() < 1e-9:
            break
    return beta, mu, sd


@dataclass
class StopFit:
    races: tuple  # the races used
    track: str
    typical: dict  # compound -> share of distance
    longest: float  # share of distance (fixed rule)
    beta: np.ndarray
    mu: np.ndarray
    sd: np.ndarray
    moves: dict  # compound -> probabilities of the next compound, in DRY order
    start: dict  # "SC"/"VSC" -> chance of starting on a quiet lap
    length: dict  # "SC"/"VSC" -> observed lengths
    next_share: dict  # cut fraction -> baseline B, share of distance
    again: dict  # cut fraction -> share of cars stopping again
    k: int  # fixed rule: bring a stop forward by up to k laps under an SC/VSC


def _stack(facts, races, name):
    return pd.concat([facts[r][name].assign(RaceId=r, Track=facts[r]["track"], Total=facts[r]["total"]) for r in races],
                     ignore_index=True)


def fit(facts: dict, leave_out: int, track: str, model: bool = True) -> StopFit:
    """Everything fitted without race `leave_out`. `track` is where the forecast is made (known
    beforehand); the race's own facts are never read. `model=False` skips the logistic model (for
    the baselines alone)."""
    races = tuple(r for r in sorted(facts) if r != leave_out)
    stops = _stack(facts, races, "stops")
    stops["Share"] = stops["Age"] / stops["Total"]
    green = stops[stops["Green"]]
    ends = _stack(facts, races, "ends")
    ends["Share"] = ends["Age"] / ends["Total"]

    X, y = [], []
    beta = mu = sd = None
    for r in races if model else ():  # a training race's typical stints leave that race out as well
        risk = facts[r]["risk"]
        typ = shrunk_share(green[green["RaceId"] != r], facts[r]["track"])
        total = facts[r]["total"]
        X.append(design(risk["Compound"], risk["Age"].to_numpy(), risk["Lap"].to_numpy(), total, risk["SC"].to_numpy(),
                        risk["VSC"].to_numpy(), risk["Needs"].to_numpy(), risk["Compound"].map(typ).to_numpy() * total))
        y.append(risk["Stop"].to_numpy(dtype=float))
    if model:
        beta, mu, sd = ridge_logistic(np.concatenate(X), np.concatenate(y))

    moves = {}
    for c in DRY:
        n = np.array([((stops["Compound"] == c) & (stops["To"] == t)).sum() + 1.0 for t in DRY])
        moves[c] = n / n.sum()
    quiet = sum(facts[r]["quiet"] for r in races)
    runs = [x for r in races for x in facts[r]["runs"]]
    length = {k: np.array([n for kind, _, n in runs if kind == k] or [1]) for k in ("SC", "VSC")}
    start = {k: sum(kind == k for kind, _, _ in runs) / quiet for k in ("SC", "VSC")}

    next_share, again = {}, {}
    for f in ev.CUTS:
        t = pd.concat([facts[r]["truth"][f].assign(RaceId=r, Track=facts[r]["track"], Total=facts[r]["total"]) for r in races])
        g = t[t["Kind"] == "GREEN"]
        own = g[g["Track"] == track]
        pick = own if len(own) else g
        next_share[f] = float((pick["Next"] / pick["Total"]).median())
        seen = t[t["CutOff"].isna()]
        again[f] = float(seen["Next"].notna().groupby(seen["RaceId"]).mean().mean())
    out = StopFit(races, track, shrunk_share(green, track), max(shrunk_share(ends, track, LONG_QUANTILE).values()),
                  beta, mu, sd, moves, start, length, next_share, again, 0)
    out.k = _fit_k(facts, races, green)
    return out


def _fit_k(facts, races, green) -> int:
    """k for the fixed rule: on the first lap of each SC/VSC in the training races, the k in
    0..MAX_K that gets the most stop / no stop decisions right (ties: the smallest)."""
    ahead, stopped = [], []
    for r in races:
        typ = shrunk_share(green[green["RaceId"] != r], facts[r]["track"])
        risk, total = facts[r]["risk"], facts[r]["total"]
        at = risk[risk["Lap"].isin([lap for _, lap, _ in facts[r]["runs"]])]
        ahead.append(np.maximum(np.round(at["Compound"].map(typ) * total) - at["Age"], 0).to_numpy())
        stopped.append(at["Stop"].to_numpy(dtype=bool))
    ahead, stopped = np.concatenate(ahead), np.concatenate(stopped)
    if not len(ahead):
        return 0
    return int(np.argmax([((ahead <= k) == stopped).sum() for k in range(MAX_K + 1)]))


# --- Predictions -----------------------------------------------------------------------------

def neutral_paths(f: StopFit, cut: int, total: int, runs: int, rng, now: tuple | None = None) -> np.ndarray:
    """(runs, laps) statuses from the cut to the last lap: 0 quiet, 1 SC, 2 VSC. `now`: from
    `open_neutral`; its remaining length comes from lengths longer than it has already run."""
    L = total - cut + 1
    out = np.zeros((runs, L), dtype=np.int8)
    left, kind = np.zeros(runs, dtype=int), np.zeros(runs, dtype=np.int8)
    if now is not None:
        longer = f.length[now[0]][f.length[now[0]] > now[1]] - now[1]
        left[:] = rng.choice(longer if len(longer) else np.array([1]), size=runs)
        kind[:] = 1 if now[0] == "SC" else 2
    for i in range(L):
        u = rng.random(runs)
        d_sc, d_vsc = rng.choice(f.length["SC"], runs), rng.choice(f.length["VSC"], runs)
        quiet = left == 0
        sc, vsc = quiet & (u < f.start["SC"]), quiet & (u >= f.start["SC"]) & (u < f.start["SC"] + f.start["VSC"])
        kind = np.where(sc, 1, np.where(vsc, 2, np.where(quiet, 0, kind))).astype(np.int8)
        left = np.where(sc, d_sc, np.where(vsc, d_vsc, left))
        out[:, i] = kind
        left = np.maximum(left - 1, 0)
    return out


def forecast(f: StopFit, state: dict, runs: int, seed, now: tuple | None = None) -> dict:
    """Simulated stops from the cut on, given that the car keeps running and there is no red flag.
    Returns (runs x cars) arrays: Next (the in-lap; total = no further stop), Kind (status on it),
    Stops, Neutral (stops under an SC or VSC), and Needs (still one compound at the end)."""
    rng = np.random.default_rng(seed)
    cut, total, C = state["cut"], state["total"], len(state["cars"])
    status = neutral_paths(f, cut, total, runs, rng, now)
    typical = np.array([f.typical[c] * total for c in DRY])
    moves = np.stack([f.moves[c] for c in DRY])
    tyre = np.broadcast_to([DRY.index(c) for c in state["compound"]], (runs, C)).copy()
    age = np.broadcast_to(state["age"], (runs, C)).copy()
    needs = np.broadcast_to(state["needs"], (runs, C)).copy()
    nxt, kind = np.full((runs, C), total), np.zeros((runs, C), dtype=np.int8)
    stops, neutral = np.zeros((runs, C), dtype=int), np.zeros((runs, C), dtype=int)
    for lap in range(cut, total):
        s = np.broadcast_to(status[:, lap - cut][:, None], (runs, C))
        X = design(None, age, lap, total, s == 1, s == 2, needs, typical[tyre])
        p = 1 / (1 + np.exp(-(f.beta[0] + ((X - f.mu) / f.sd) @ f.beta[1:])))
        stop = rng.random((runs, C)) < p
        if lap == total - 1:
            stop |= needs  # the two-compound rule: last chance to stop
        prob = moves[tyre]
        prob = np.where(needs[..., None] & (np.arange(3) == tyre[..., None]), 0.0, prob)
        cum = np.cumsum(prob / prob.sum(axis=-1, keepdims=True), axis=-1)
        new = np.minimum((rng.random((runs, C))[..., None] > cum).sum(axis=-1), 2)
        first = stop & (nxt == total)
        nxt, kind = np.where(first, lap, nxt), np.where(first, s, kind)
        stops, neutral = stops + stop, neutral + (stop & (s > 0))
        needs = needs & ~stop
        tyre, age = np.where(stop, new, tyre), np.where(stop, 1.0, age + 1)
    return {"Next": nxt, "Kind": kind, "Stops": stops, "Neutral": neutral, "Needs": needs}


def median_next(nxt: np.ndarray, total: int) -> np.ndarray:
    """The model's single prediction: per car, the median next in-lap over the runs in which it
    stops again (NaN if it never does)."""
    return np.array([np.median(v[v < total]) if (v < total).any() else np.nan for v in nxt.T])


def fixed_rule(f: StopFit, state: dict, now: tuple | None = None) -> tuple[np.ndarray, np.ndarray]:
    """The plan's fixed stop rule (phase2_plan.md section 4). Returns each car's next in-lap, given
    that it stops again, and its number of remaining stops. No SC/VSC after the cut is known, so
    only one already out at the cut can bring a stop forward."""
    cut, total = state["cut"], state["total"]
    longest = f.longest * total
    lap, count = [], []
    for c, age, needs in zip(state["compound"], state["age"], state["needs"]):
        p = float(np.clip(cut + round(f.typical[c] * total) - age, cut, total - 1))
        if now is not None and p - cut <= f.k:
            p = float(cut)
        n = 0
        if needs or age + total - cut > longest:
            at, tyre, n = p, c, 1
            while total - at > longest and n < 10:
                tyre = DRY[int(np.argmax(f.moves[tyre]))]
                at, n = at + max(round(f.typical[tyre] * total), 1), n + 1
        lap.append(p)
        count.append(n)
    return np.array(lap), np.array(count)


def median_rule(f: StopFit, state: dict, frac: float) -> float:
    """Baseline B: the median next green stop after the same cut in the other races (same track if
    there is one, otherwise pooled), as a share of distance."""
    return float(np.clip(round(f.next_share[frac] * state["total"]), state["cut"], state["total"] - 1))


# --- Coverage --------------------------------------------------------------------------------

def pit_value(nxt: np.ndarray, total: int, row, u: float) -> float:
    """Randomised PIT of one car. Outcomes are ordered cut, ..., total - 1, then "no further stop"
    (value `total`) last. A car cut off after lap Seen is only known to lie beyond it: its value
    is drawn uniformly between P(Next <= Seen) and 1."""
    if isinstance(row.CutOff, str):  # None may arrive as NaN
        lo = float((nxt <= row.Seen).mean())
        return lo + u * (1 - lo)
    y = total if np.isnan(row.Next) else row.Next
    return float((nxt < y).mean() + u * (nxt == y).mean())
