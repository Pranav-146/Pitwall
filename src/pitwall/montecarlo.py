"""Phase 2 stage B: Monte Carlo around the A2 replay, hindsight mode.

Hindsight mode keeps the actual stops, compounds, tyre ages and SC/VSC/red timeline. Each run
adds random components to the deterministic A2 replay (`pitwall.replay`):

- noise:   lap-to-lap noise, block windows from a pool of residuals with no pace shift
- shift:   one driver pace shift per car, variance tau2 + the car's pre-cut estimation error
- slope:   one race wear-slope shift per run, then the non-decreasing wear constraint
- pit:     a residual on each stop's loss
- passing: pass draws with probability p instead of the deterministic cumulative rule
- retire:  a pooled retirement hazard per car-lap

All runs are simulated at once as (runs x cars) arrays. With every component off the result is
the A2 replay (tested). `prepare` reads the race exactly as `replay` does: from the cut lap on,
only the hindsight plan columns and the cut's LapStart.
"""

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from pitwall import evaluation as ev
from pitwall import replay as rp

COMPONENTS = ("noise", "shift", "slope", "pit", "passing", "retire")
NOT_RETIRED = ("Finished", "Lapped", "Disqualified", "Did not start", "Withdrew")
NOISE_KINDS = ("GREEN", "VSC")  # leader-lap statuses that get lap noise
MIN_POST_LAPS = 5
LEVELS = (0.5, 0.8, 0.95)
PRE_DRAWS = 2000
DRAWS = ("stint", "lap")  # stage B: noise per stint, pit residual per lap; stage C: per car by lap, per stop
MAX_STOPS = 8  # pit residuals drawn per run for each car's 1st..8th stop after the cut ("lap" draws)


def _seed(seed, *extra) -> list[int]:
    """A flat SeedSequence entropy list from an int or list seed plus stream ids."""
    return [int(x) for x in np.atleast_1d(seed)] + [int(x) for x in extra]


def is_retirement(status: pd.Series) -> pd.Series:
    return ~status.isin(NOT_RETIRED)


@dataclass
class Spread:
    """Fitted random components for one fold, and which are switched on."""
    pool: np.ndarray = field(default_factory=lambda: np.zeros(0))  # lap-noise stream
    tau2: float = 0.0  # driver pace shift variance beyond the pre-cut estimation error
    slope_var: float = 0.0  # race wear-slope shift variance (s/lap per lap of age, squared)
    pit_resid: np.ndarray = field(default_factory=lambda: np.zeros(0))
    hazard: float = 0.0  # retirements per car-lap
    on: tuple = COMPONENTS
    # Stage B fix (both unset = the first stage B version):
    s2: float | None = None  # between-driver variance of true pace: shrink offsets towards the field mean
    pit_race: np.ndarray = field(default_factory=lambda: np.zeros(0))  # race-level pit-loss errors, one per run

    def only(self, *names: str) -> "Spread":
        return replace(self, on=tuple(names))


ZERO = Spread(on=())


# --- Lap noise ------------------------------------------------------------------------------

def noise_residuals(laps: pd.DataFrame, model, costs: tuple[float, float]) -> pd.DataFrame:
    """Usable-lap residuals with no pace shift: lap time - tyre curve - the race's full-race
    wear slope x age - traffic cost, centred by race-lap and by driver-race. Ordered by race,
    driver, stint and lap."""
    frames = []
    for race, rl in laps.groupby("RaceId"):
        curve = model.curve(rl)
        g, _ = ev.inrace_slope(rl, curve, int(rl["LapNumber"].max()) + 1, 0.0, False)
        use = rl[ev.usable(rl)]
        cost = rp.traffic_cost(rp.gap_ahead(rl).loc[use.index], costs)
        r = use["LapTimeSeconds"] - curve.loc[use.index] - g * use["TyreLife"] - cost
        frames.append(use[["RaceId", "DriverNumber", "Driver", "Stint", "LapNumber"]].assign(Noise=r))
    out = pd.concat(frames).dropna(subset=["Noise"])
    groups = [pd.factorize(pd.MultiIndex.from_frame(out[["RaceId", "LapNumber"]]))[0],
              pd.factorize(pd.MultiIndex.from_frame(out[["RaceId", "DriverNumber"]]))[0]]
    out["Noise"] = ev.demean(out["Noise"].to_numpy(), groups)
    return out.sort_values(["RaceId", "DriverNumber", "Stint", "LapNumber"], ignore_index=True)


def windows(pool: np.ndarray, length: int, size: int, rng: np.random.Generator) -> np.ndarray:
    """`size` windows of `length` consecutive pool values, from random starts."""
    start = rng.integers(0, len(pool) - length + 1, size=size)
    return pool[start[:, None] + np.arange(length)]


def layout_noise(pool: np.ndarray, layout: pd.DataFrame, runs: int, rng: np.random.Generator) -> np.ndarray:
    """Noise for each row of `layout` (DriverNumber, Stint, LapNumber): one window per
    driver-stint over its lap span. Returns (runs, rows)."""
    out = np.zeros((runs, len(layout)))
    lapno = layout["LapNumber"].to_numpy()
    for idx in layout.groupby(["DriverNumber", "Stint"], sort=True).indices.values():
        ln = lapno[idx]
        lo = ln.min()
        out[:, idx] = windows(pool, int(ln.max() - lo + 1), runs, rng)[:, ln - lo]
    return out


def pre_cut_error(pool: np.ndarray, laps: pd.DataFrame, cut: int, cars: list, rng: np.random.Generator,
                  draws: int = PRE_DRAWS) -> pd.Series:
    """Variance of the noise-pool mean over each car's usable laps before the cut, drawn by
    stint (so serial correlation counts): the estimation error of its offset."""
    pre = laps[(laps["LapNumber"] < cut) & laps["DriverNumber"].isin(cars)].sort_values(["DriverNumber", "LapNumber"])
    use = ev.usable(pre).to_numpy()
    noise = layout_noise(pool, pre, draws, rng)
    out = {}
    for car, idx in pre.groupby("DriverNumber").indices.items():
        keep = idx[use[idx]]
        out[car] = float(noise[:, keep].mean(axis=1).var()) if len(keep) else np.nan
    v = pd.Series(out).reindex(cars)
    return v.fillna(float(pool.var()) if v.isna().all() else v.max())


# --- Post-cut pace regression (shift and slope measurement) ---------------------------------

def post_cut_fit(e: np.ndarray, codes: np.ndarray, age: np.ndarray, min_laps: int = MIN_POST_LAPS):
    """Regress e (runs x laps, or laps) on a driver effect and one shared age slope. Returns
    the driver effects centred over drivers with at least `min_laps` laps (NaN for the rest),
    shape (runs, drivers), and the slope, shape (runs,)."""
    E = np.atleast_2d(np.asarray(e, dtype=float))
    n = len(codes)
    G = int(codes.max()) + 1
    cnt = np.bincount(codes, minlength=G)
    M = np.zeros((G, n))
    M[codes, np.arange(n)] = 1.0 / cnt[codes]
    age_mean = M @ age
    at = age - age_mean[codes]
    Em = E @ M.T
    ss = float(at @ at)
    delta = (E - Em[:, codes]) @ at / ss if ss > 0 else np.zeros(len(E))
    d = Em - delta[:, None] * age_mean[None, :]
    keep = cnt >= min_laps
    d = d - d[:, keep].mean(axis=1, keepdims=True)
    d[:, ~keep] = np.nan
    return d, delta


# --- Simulation -----------------------------------------------------------------------------

def prepare(laps: pd.DataFrame, cut: int, model, comps: rp.Components, timeline: pd.Series, traffic: rp.Traffic,
            vsc_periods: list | None, spread: Spread, seed=0, compounds: rp.Compounds | None = None,
            draws: str = "stint") -> dict:
    """The A2 replay's inputs plus what the random components need: tyre-age and wear grids
    for the slope shift, the noise layout and mask, and each car's pre-cut offset error.

    `compounds`: stage C compound assumptions (`rp.Compounds`; None = the Phase 1 curve).
    `draws="lap"` (stage C): each car's lap noise is one window over the laps from the cut,
    by lap number, and pit residuals attach to a car's 1st, 2nd... stop after the cut, so a
    plan that moves a stop keeps every draw. `draws="stint"` is stage B."""
    if draws not in DRAWS:
        raise ValueError(draws)
    inp = rp.replay_inputs(laps, cut, model, comps, timeline, "model", True, "costed", traffic, vsc_periods,
                           compounds)
    frame, future, cars = inp["frame"], inp["future"], inp["cars"]
    lap_index = inp["grids"]["Base"].index

    # Wear grids as in rp.monotone_wear, before the constraint, with the in-race update.
    curve = model.curve(frame)
    g0, s = ev.inrace_slope(frame, curve, cut, 0.0, False)
    g = 0.0 if s == 0 else g0 * s / (s + rp.SHRINK)
    keys = ["RaceId", "Track", "Compound", "CNumber"]
    ages = np.arange(0, int(frame["TyreLife"].max()) + 1)
    combo_key = future[keys].astype(str).agg("|".join, axis=1)
    codes, uniques = pd.factorize(combo_key)
    wear, factor = [], []
    for u in uniques:
        row = future.loc[combo_key == u, keys].iloc[0]
        grid = pd.DataFrame({k: [row[k]] * len(ages) for k in keys}).assign(TyreLife=ages)
        f = 1.0 if compounds is None else compounds.factor(row["Compound"])
        wear.append(rp.scale_wear((model.wear(grid) + g * ages).to_numpy(), f))
        factor.append(f)

    def grid(values):
        return (pd.DataFrame({"DriverNumber": future["DriverNumber"], "LapNumber": future["LapNumber"], "V": values})
                .pivot(index="LapNumber", columns="DriverNumber", values="V").reindex(index=lap_index, columns=cars))

    kind = future["LapNumber"].map(timeline).fillna("GREEN")
    noisy = kind.isin(NOISE_KINDS).to_numpy() & ~future["PitIn"].to_numpy() & ~future["PitOut"].to_numpy()
    layout = future[["DriverNumber", "Stint", "LapNumber"]].reset_index(drop=True)
    if draws == "lap":
        layout["Stint"] = 0  # one window per car, indexed by lap number
    pos = pd.Series(np.arange(len(layout)))
    stop_no = future.groupby("DriverNumber")["PitIn"].cumsum().to_numpy() - 1
    v_pre = (pre_cut_error(spread.pool, laps, cut, cars, np.random.default_rng(_seed(seed, 99)))
             if "shift" in spread.on and len(spread.pool) else pd.Series(0.0, index=cars))
    offset = cut_offsets(inp, model, cut, g, compounds)
    return {**inp, "lap_index": lap_index, "ages": ages, "wear": wear, "wear_factor": factor, "draws": draws,
            "stop_no": grid(stop_no).fillna(0).clip(lower=0).to_numpy(dtype=int),
            # A lap missing from a car's plan (a data gap) is NaN in the replay's grids; here it gets
            # no noise and age 0, and its lap time stays NaN as in the replay.
            "combo": grid(codes).fillna(0).to_numpy(dtype=int),
            "age": grid(future["TyreLife"].to_numpy()).fillna(0).to_numpy(dtype=int),
            "noisy": grid(noisy).fillna(False).to_numpy(dtype=bool), "layout": layout,
            "slot": grid(pos.to_numpy()).fillna(0).to_numpy(dtype=int),
            "v_pre": v_pre.to_numpy(dtype=float), "offset": offset.reindex(cars).to_numpy(dtype=float),
            "timeline": timeline}


def cut_offsets(inp: dict, model, cut: int, g: float | None = None,
                compounds: rp.Compounds | None = None) -> pd.Series:
    """Each car's pre-cut offset as the A2 replay uses it: its green-lap prediction minus the
    constrained tyre curve (with the in-race update and fuel), by car number."""
    frame, future = inp["frame"], inp["future"]
    if g is None:
        curve = model.curve(frame)
        g0, s = ev.inrace_slope(frame, curve, cut, 0.0, False)
        g = 0.0 if s == 0 else g0 * s / (s + rp.SHRINK)
    shifted = rp.monotone_wear(model, frame, g, compounds) - model.fuel_seconds * frame["LapNumber"] / frame["TotalLaps"]
    if compounds is not None and compounds.gap != 0.0:
        shifted = shifted + frame["Compound"].map(compounds.pace).fillna(0.0)
    return (future["Green"] - shifted.loc[future.index]).groupby(future["DriverNumber"]).mean()


def shift_moments(offset: np.ndarray, v_pre: np.ndarray, tau2: float, s2: float | None):
    """Mean and variance of each car's pace shift. Without s2: mean 0, variance tau2 + v_pre.
    With s2: the offset is shrunk towards the field mean, lambda = s2 / (s2 + v_pre); mean
    -(1 - lambda)(offset - field mean), variance lambda * v_pre + tau2."""
    if s2 is None:
        return np.zeros_like(v_pre), tau2 + v_pre
    lam = s2 / (s2 + v_pre)
    centred = offset - np.nanmean(offset)
    return np.nan_to_num(-(1 - lam) * centred), lam * v_pre + tau2


def simulate(prep: dict, comps: rp.Components, traffic: rp.Traffic, spread: Spread, runs: int, seed=0,
             history: bool = False) -> dict:
    """`runs` races from the cut. Returns final clocks (inf if retired), retirement lap (inf
    if none), the clock when each retired car stopped, passes per run (green laps before the
    final lap) and, with `history`, every lap's end times."""
    on = set(spread.on)
    rng = {name: np.random.default_rng(_seed(seed, i)) for i, name in enumerate(COMPONENTS)}
    g = prep["grids"]
    lap_index = list(prep["lap_index"])
    L, C, R = len(lap_index), len(prep["cars"]), runs
    green, ratio, base_det = (g[k].to_numpy(dtype=float) for k in ("Green", "Ratio", "Base"))
    loss_det, pit_in, pit_out = g["Loss"].to_numpy(dtype=float), g["PitIn"].to_numpy() > 0, g["PitOut"].to_numpy() > 0
    timeline, track, vsc = prep["timeline"], prep["track"], prep["vsc"]
    total = int(prep["frame"]["TotalLaps"].iloc[0])

    if "shift" in on:
        mean, var = shift_moments(prep["offset"], prep["v_pre"], spread.tau2, spread.s2)
        shift = mean + rng["shift"].normal(size=(R, C)) * np.sqrt(var)
    else:
        shift = np.zeros((R, C))
    pace = np.broadcast_to(green, (R, L, C)) + shift[:, None, :]
    if "slope" in on and spread.slope_var > 0:
        delta = rng["slope"].normal(size=R) * np.sqrt(spread.slope_var)
        add = np.zeros((R, L, C))
        factors = prep.get("wear_factor") or [1.0] * len(prep["wear"])
        for m, (w, f) in enumerate(zip(prep["wear"], factors)):
            ages = prep["ages"]
            # The slope shift is part of the wear, so a compound's factor scales it too.
            d = np.maximum.accumulate(w[None, :] + (f * delta)[:, None] * ages[None, :], axis=1) - np.maximum.accumulate(w)
            mask = prep["combo"] == m
            add[:, mask] = d[:, prep["age"][mask]]
        pace = pace + add
    noise = None
    if "noise" in on and len(spread.pool):
        flat = layout_noise(spread.pool, prep["layout"], R, rng["noise"])
        noise = flat[:, prep["slot"]] * prep["noisy"][None]
    pit = None
    if "pit" in on and len(spread.pit_resid):
        by_stop = prep.get("draws") == "lap"
        draws = rng["pit"].choice(spread.pit_resid, size=(R, MAX_STOPS if by_stop else L, C))
        if by_stop:  # a car's k-th stop after the cut gets its k-th draw, whatever its lap
            if prep["stop_no"].max() >= MAX_STOPS:
                raise ValueError("more stops after the cut than MAX_STOPS")
            draws = draws[:, prep["stop_no"], np.arange(C)[None, :]]
        if len(spread.pit_race):  # one shared race-level error per run
            draws = draws + rng["pit"].choice(spread.pit_race, size=R)[:, None, None]
        pit = np.where(pit_in[None], draws, 0.0)
    retire_at = np.full((R, C), np.inf)
    if "retire" in on and spread.hazard > 0:
        hit = rng["retire"].random((R, L, C)) < spread.hazard
        first = hit.argmax(axis=1).astype(float)
        retire_at = np.where(hit.any(axis=1), np.asarray(lap_index, dtype=float)[first.astype(int)], np.inf)
    random_pass = "passing" in on
    pass_u = rng["passing"].random((R, L, max(C - 1, 1))) if random_pass else None

    rows = np.arange(R)
    clock = np.broadcast_to(prep["t0"].to_numpy(dtype=float), (R, C)).copy()
    ret_clock = np.full((R, C), np.nan)
    behind = np.full((R, C), -1)
    survive = np.ones((R, C))
    passes = np.zeros(R, dtype=int)
    ends = {}
    for li, lap in enumerate(lap_index):
        out_now = retire_at == lap
        ret_clock[out_now] = clock[out_now]
        clock[out_now] = np.inf
        start = clock.copy()
        expected = pace[:, li, :] * ratio[li]
        lap_time = expected + noise[:, li, :] if noise is not None else expected
        lap_loss = np.where(pit_in[li], loss_det[li] + (pit[:, li, :] if pit is not None else 0.0), 0.0)
        share = np.zeros((R, C))
        if vsc:
            with np.errstate(invalid="ignore"):
                share = rp._overlap(start, start + lap_time, vsc) / lap_time
            share = np.nan_to_num(share)
            lap_time = lap_time * (1 + comps.vsc_slope * share)
            expected = expected * (1 + comps.vsc_slope * share)
            lap_loss = np.where(pit_in[li], lap_loss - comps.vsc_loss_drop * share, 0.0)
        end = start + lap_time + lap_loss
        if traffic is not None and timeline.get(lap) == "GREEN":
            busy = pit_in[li] | pit_out[li]
            order = np.argsort(start, axis=1)
            following = np.zeros((R, C), dtype=bool)
            for k in range(C - 1):
                a, i = order[:, k], order[:, k + 1]
                s_i, s_a = start[rows, i], start[rows, a]
                with np.errstate(invalid="ignore"):
                    active = (np.isfinite(s_i) & ~busy[i] & ~busy[a] & ~(share[rows, i] > 0)
                              & (s_i - s_a < traffic.window))
                adv = expected[rows, a] - expected[rows, i]
                p = np.where(adv > 0, traffic.p_pass(np.where(adv > 0, adv, 0.0), track), 0.0)
                if random_pass:
                    passed = active & (pass_u[:, li, k] < p)
                else:
                    surv = np.where(active & (behind[rows, i] != a), 1.0, survive[rows, i])
                    surv = np.where(active, surv * (1 - p), surv)
                    survive[rows, i] = surv
                    passed = active & (1 - surv >= 0.5)
                held = active & ~passed
                e_i, e_a = end[rows, i], end[rows, a]
                end[rows, i] = np.where(passed, py_min(e_i, e_a - rp.PASS_MARGIN),
                                        np.where(held, py_max(e_i + traffic.dirty_air, e_a + traffic.min_gap), e_i))
                behind[rows, i] = np.where(held, a, behind[rows, i])
                following[rows, i] |= held
                if lap < total:
                    passes += passed
            behind = np.where(following, behind, -1)
            survive = np.where(following, survive, 1.0)
        elif traffic is not None:
            behind[:], survive[:] = -1, 1.0
        clock = end
        if timeline.get(lap) == "SC" and timeline.get(lap + 1, "GREEN") != "SC":
            clock = bunch(clock, comps.spacing, np.nanmedian(base_det[li]))
        if history:
            ends[lap] = clock.copy()
    return {"final": clock, "retired": retire_at, "ret_clock": ret_clock, "passes": passes, "history": ends}


def bunch(clock: np.ndarray, spacing: float, lap_time: float) -> np.ndarray:
    """`rp._bunch` for every run at once: close up the lead-lap train behind the safety car;
    lapped and retired (inf) cars keep their place."""
    R, C = clock.shape
    rows = np.arange(R)
    order = np.argsort(clock, axis=1)
    new = clock.copy()
    leader = clock[rows, order[:, 0]]
    prev = np.full(R, np.nan)
    has_prev = np.zeros(R, dtype=bool)
    for k in range(C):
        i = order[:, k]
        c = clock[rows, i]
        with np.errstate(invalid="ignore"):
            train = ~(c - leader >= lap_time)
        moved = np.where(has_prev, py_min(c, prev + spacing), c)
        new[rows, i] = np.where(train, moved, c)
        prev = np.where(train, new[rows, i], prev)
        has_prev |= train
    return new


def py_max(a, b):
    """Python's max(a, b) elementwise: a NaN in b is ignored, a NaN in a is kept (as the A2
    replay's scalar loop does for a car with a missing plan lap)."""
    with np.errstate(invalid="ignore"):
        return np.where(b > a, b, a)


def py_min(a, b):
    with np.errstate(invalid="ignore"):
        return np.where(b < a, b, a)


def history_frame(sim: dict, cars: list, run: int = 0) -> pd.DataFrame:
    out = pd.DataFrame({lap: v[run] for lap, v in sim["history"].items()}, index=cars).T
    out.index.name = "LapNumber"
    return out


# --- Classification and scores --------------------------------------------------------------

def order_keys(sim: dict) -> np.ndarray:
    """Sort keys for the classification: finishers by time, then retirements, later first,
    then by the clock when they stopped."""
    ret = sim["retired"]
    return np.where(np.isfinite(ret), 1e9 + (1e4 - np.nan_to_num(ret, posinf=0.0)) * 1e5 + np.nan_to_num(sim["ret_clock"]),
                    sim["final"])


def ranks(keys: np.ndarray) -> np.ndarray:
    return np.argsort(np.argsort(keys, axis=1, kind="stable"), axis=1, kind="stable") + 1


def gaps(sim: dict, cols: np.ndarray) -> np.ndarray:
    """Gap of each column car to the first of the column cars still running in that run (NaN
    for a car that retired)."""
    f = sim["final"][:, cols]
    ref = np.min(np.where(np.isfinite(f), f, np.inf), axis=1, keepdims=True)
    with np.errstate(invalid="ignore"):
        out = f - ref
    return np.where(np.isfinite(out), out, np.nan)


def crps(samples: np.ndarray, y: float) -> float:
    x = np.sort(samples[~np.isnan(samples)])
    n = len(x)
    if n == 0:
        return np.nan
    spread = 2.0 / n**2 * float((2 * np.arange(1, n + 1) - n - 1) @ x)
    return float(np.abs(x - y).mean() - 0.5 * spread)


def position_probs(samples: np.ndarray, K: int) -> np.ndarray:
    """Position distribution over 1..K from integer samples (one row per car)."""
    s = np.atleast_2d(samples)
    return np.stack([np.bincount(r.astype(int), minlength=K + 1)[1:K + 1] / len(r) for r in s])


def rps(probs: np.ndarray, y: int) -> float:
    K = len(probs)
    if K < 2:
        return 0.0
    F = np.cumsum(probs)[:-1]
    O = (np.arange(1, K) >= y).astype(float)
    return float(((F - O) ** 2).sum() / (K - 1))


def randomised_pit(probs: np.ndarray, y: int, u: float) -> float:
    F = np.concatenate([[0.0], np.cumsum(probs)])
    return float(F[y - 1] + u * (F[y] - F[y - 1]))


def raw_interval(probs: np.ndarray, level: float) -> tuple[int, int]:
    """Central interval of an integer distribution: from the first position whose CDF reaches
    (1 - level)/2 to the first reaching (1 + level)/2."""
    F = np.cumsum(probs)
    lo = int(np.searchsorted(F, (1 - level) / 2 - 1e-12) + 1)
    hi = int(np.searchsorted(F, (1 + level) / 2 - 1e-12) + 1)
    return lo, min(hi, len(probs))


def actual_classification(laps: pd.DataFrame, results: pd.DataFrame, cut: int, timeline: pd.Series) -> pd.DataFrame:
    """Every car running at the cut except disqualified ones: its real place (retirements at
    the back) and whether it retired after the cut, up to the lap before any red flag."""
    running = sorted(laps.loc[(laps["LapNumber"] == cut) & laps["LapStart"].notna(), "DriverNumber"])
    res = results.set_index("DriverNumber").reindex(running)
    keep = [c for c in running if res.loc[c, "Status"] != "Disqualified"]
    red = [l for l in timeline.index[timeline == "RED"] if l >= cut]
    if red:
        at = laps[(laps["LapNumber"] == min(red)) & laps["LapStart"].notna()].set_index("DriverNumber")["LapStart"]
        last = laps[laps["LapStart"].notna()].groupby("DriverNumber")["LapNumber"].max()
        rows = [(c, 0, (at[c] - at.min()).total_seconds()) if c in at.index else (c, 1, -float(last.get(c, 0))) for c in keep]
    else:
        rows = [(c, int(is_retirement(pd.Series([res.loc[c, "Status"]])).iloc[0]), float(res.loc[c, "Position"])) for c in keep]
    out = pd.DataFrame(rows, columns=["DriverNumber", "Retired", "Key"]).sort_values(["Retired", "Key"])
    out["Place"] = np.arange(1, len(out) + 1)
    return out.set_index("DriverNumber")


def coverage_table(pits: dict[str, np.ndarray]) -> pd.DataFrame:
    """Share of PIT-type values in the central 50/80/95%."""
    rows = []
    for name, v in pits.items():
        v = np.asarray(v, dtype=float)
        v = v[~np.isnan(v)]
        rows.append({"Check": name, "N": len(v),
                     **{f"{int(l * 100)}%": float(((v >= (1 - l) / 2) & (v <= (1 + l) / 2)).mean()) for l in LEVELS}})
    return pd.DataFrame(rows).set_index("Check")


def quantile_pit(samples: np.ndarray, y: float) -> float:
    """Where y falls in the sample distribution (mid-rank for ties)."""
    s = samples[~np.isnan(samples)]
    if len(s) == 0:
        return np.nan
    return float(((s < y).sum() + 0.5 * (s == y).sum()) / len(s))
