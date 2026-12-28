"""Phase 2 stage C: one driver's stop lap moved, everything else as it happened (hindsight).

Rules in notes/phase2_stage_c.md and notes/decisions.md (2026-12-23), fixed before any scored
run. An option is the actual laps with one stop moved (`move_stop`); only `PLAN_COLUMNS` of
laps from the cut on change, so the replay's leakage guarantee carries over. Every option of a
comparison runs on the same draws (`montecarlo.prepare(..., draws="lap")`, same seed).
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from pitwall import evaluation as ev
from pitwall import replay as rp

WINDOW = 8  # options: the actual in-lap +-8 laps
MIN_STINT = 3
CLEAR_P, CLEAR_GAIN = 0.8, 1.0  # "clearly better": beats the actual stop in >= 80% of runs, mean gain >= 1.0s
QATAR_2023 = 202317  # 18-lap stint limit: out of all strategy evaluation (plan section 5)
# Cuts with checked coverage: 25%, 37.5% and 50% pass. Narrowed from 25-65% after the 65% recheck
# failed (decisions.md, 2026-12-23); late stops use the 50% cut.
CUT_RANGE = (0.25, 0.5)
CHECKED_CUTS = (0.25, 0.375, 0.5)  # each must pass before any answer
CLEAR_AIR = 3.0  # s: no car this close ahead or behind at the start of any lap in the option window

BASE = rp.Compounds(m=1.2, gap=0.1)
REQUIRED = {  # each changes one assumption from BASE; a verdict must hold in all of them
    "m 1.0": rp.Compounds(m=1.0, gap=0.1),
    "m 1.5": rp.Compounds(m=1.5, gap=0.1),
    "gap 0.0": rp.Compounds(m=1.2, gap=0.0),
    "gap 0.4": rp.Compounds(m=1.2, gap=0.4),
    "wear x0.75": rp.Compounds(m=1.2, gap=0.1, wear_scale=0.75),
    "wear x1.25": rp.Compounds(m=1.2, gap=0.1, wear_scale=1.25),
}
FUEL_ONLY = rp.Compounds(m=1.2, gap=0.1, fuel_only=True)  # reported separately, not required
SETTINGS = {"base": BASE, **REQUIRED, "fuel only": FUEL_ONLY}


# --- Cuts and variances ---------------------------------------------------------------------

def cut_weight(total: int, cut: int) -> float:
    """Weight on the 50% values when a variance fitted at the 25% and 50% cuts is needed at
    another cut: linear in the cut lap between the two stage B cut laps, held outside."""
    lo, hi = ev.cut_lap(total, 0.25), ev.cut_lap(total, 0.5)
    return float(np.clip((cut - lo) / (hi - lo), 0.0, 1.0))


def in_range(total: int, cut: int, cut_range: tuple[float, float] | None = None) -> bool:
    lo, hi = cut_range or CUT_RANGE
    return ev.cut_lap(total, lo) <= cut <= ev.cut_lap(total, hi)


def range_guard(passed: dict[float, bool]) -> tuple[bool, str]:
    """Stage C answers need a pass at every checked cut in CUT_RANGE (25%, 37.5%, 50%). A cut
    outside the range (65%) is reported but doesn't block."""
    need = [c for c in CHECKED_CUTS if CUT_RANGE[0] <= c <= CUT_RANGE[1]]
    missing = [c for c in need if c not in passed]
    failed = [c for c in need if c in passed and not passed[c]]
    if missing or failed:
        return False, f"checked cuts missing {missing}, failed {failed}"
    return True, "ok"


# --- Plans ----------------------------------------------------------------------------------

def car_stops(laps: pd.DataFrame, car: int) -> pd.DataFrame:
    """A car's stops in one race: in-lap, stint before and after, from `rp._stops`."""
    rows = laps[laps["DriverNumber"] == car]
    st = rp._stops(rows).sort_values("InLap").reset_index(drop=True)
    stint = rows.set_index("LapNumber")["Stint"]
    st["Before"] = st["InLap"].map(stint).astype(int)
    st["After"] = (st["InLap"] + 1).map(stint).astype(int)
    return st


def move_stop(laps: pd.DataFrame, car: int, in_lap: int, new_lap: int) -> pd.DataFrame:
    """The race's laps with `car`'s stop on `in_lap` moved to `new_lap`: same compounds and tyre
    sets, the new set fitted at the age the actual one had on its out-lap. Rebuilds that car's
    PLAN_COLUMNS between the previous stop and the next one; nothing else changes. With
    new_lap == in_lap it rebuilds the actual plan exactly (tested)."""
    out = laps.copy()
    rows = out[out["DriverNumber"] == car].sort_values("LapNumber")
    by_lap = rows.set_index("LapNumber")
    st = car_stops(laps, car)
    k = int(np.flatnonzero(st["InLap"].to_numpy() == in_lap)[0])
    nxt = int(st["InLap"].iloc[k + 1]) if k + 1 < len(st) else int(rows["LapNumber"].max())
    before, after = by_lap.loc[in_lap], by_lap.loc[in_lap + 1]
    start, end = min(in_lap, new_lap), nxt  # laps whose plan can change
    span = rows["LapNumber"].between(start, end)
    idx = rows.index[span]
    lapno = rows.loc[idx, "LapNumber"].to_numpy()
    first = lapno <= new_lap
    for col in ("Stint", "Compound", "CNumber"):
        out.loc[idx, col] = np.where(first, before[col], after[col])
    age = np.where(first, before["TyreLife"] + (lapno - in_lap), after["TyreLife"] + (lapno - new_lap - 1))
    out.loc[idx, "TyreLife"] = age.astype(out["TyreLife"].dtype)
    next_stop = (lapno == nxt) & (k + 1 < len(st))
    out.loc[idx, "PitIn"] = (lapno == new_lap) | next_stop
    prev_out = int(st["InLap"].iloc[k - 1]) + 1 if k > 0 else -1  # the previous stop's out-lap keeps its flag
    out.loc[idx, "PitOut"] = (lapno == new_lap + 1) | (lapno == prev_out)
    return out


def longest_stints(table: pd.DataFrame) -> pd.Series:
    """Longest stint (laps) on each compound at each track, over the training races given."""
    n = table.groupby(["RaceId", "Track", "DriverNumber", "Stint", "Compound"]).size()
    return n.groupby(["Track", "Compound"]).max()


def options(laps: pd.DataFrame, car: int, in_lap: int, timeline: pd.Series, longest: pd.Series,
            first: int, last: int) -> list[int]:
    """Feasible in-laps for one stop, from max(first, in_lap - WINDOW) to in_lap + WINDOW:
    both stints at least MIN_STINT laps and no longer than the longest seen on that compound at
    that track, the stop stays between the car's other stops, neither in- nor out-lap is red,
    and the out-lap is before `last` (the replay's last lap)."""
    rows = laps[laps["DriverNumber"] == car].set_index("LapNumber")
    st = car_stops(laps, car)
    k = int(np.flatnonzero(st["InLap"].to_numpy() == in_lap)[0])
    prev_out = int(st["InLap"].iloc[k - 1]) + 1 if k > 0 else 1
    total = int(laps["TotalLaps"].iloc[0])
    nxt = int(st["InLap"].iloc[k + 1]) if k + 1 < len(st) else total
    track = str(laps["Track"].iloc[0])
    c_before, c_after = rows.loc[in_lap, "Compound"], rows.loc[in_lap + 1, "Compound"]
    cap_before = longest.get((track, c_before), np.inf)
    cap_after = longest.get((track, c_after), np.inf)
    out = []
    for b in range(max(first, in_lap - WINDOW), in_lap + WINDOW + 1):
        len_before = b - prev_out + 1
        len_after = (nxt - b) if k + 1 < len(st) else (total - b)
        if len_before < MIN_STINT or len_after < MIN_STINT or b + 1 > last or b < 2:
            continue
        if b != in_lap and (len_before > cap_before or len_after > cap_after):
            continue
        if timeline.get(b) == "RED" or timeline.get(b + 1) == "RED":
            continue
        out.append(b)
    return out


def stop_cut(total: int, in_lap: int, cut_range: tuple[float, float] | None = None) -> int | None:
    """The cut for a stop: the lap of the earliest option (in_lap - WINDOW), moved up to the
    lowest checked cut and down to the highest (50%: a late stop then has more than WINDOW
    simulated laps before it). None if the actual stop is before the range."""
    cut_range = cut_range or CUT_RANGE
    lo, hi = ev.cut_lap(total, cut_range[0]), ev.cut_lap(total, cut_range[1])
    if in_lap < lo:
        return None
    return int(min(max(in_lap - WINDOW, lo), hi))


def ran_to_the_end(laps: pd.DataFrame, car: int) -> bool:
    """Was `car` still running at the end of the race, on the lead lap or lapped? True if it
    completed the official distance, or if its last timed lap ended at or after the moment the
    first car completed the distance (a lapped car taking the flag). Decided from lap times, never
    from the result status: a car classified "Lapped" may have retired (Norris, Austria 2024),
    and a disqualified car may have run to the flag."""
    total = int(laps["TotalLaps"].iloc[0])
    end = laps["LapStart"] + pd.to_timedelta(laps["LapTimeSeconds"], unit="s")
    own = end[laps["DriverNumber"] == car].dropna()
    if not len(own):
        return False
    if laps.loc[own.index, "LapNumber"].max() >= total:
        return True
    flag = end[laps["LapNumber"] == total].min()
    return bool(pd.notna(flag) and own.max() >= flag)


def cut_short(laps: pd.DataFrame, car: int, cut: int, timeline: pd.Series) -> str | None:
    """Why a comparison from `cut` can't run to the real finish, or None if it can (eligibility
    rule of 2026-12-28, added after the sanity results). "red flag": the replay stops at the lap
    before a red flag. "not running at the end": `replay._plan` would extend the car's last
    stint over laps it never drove."""
    if any(timeline.get(lap) == "RED" for lap in timeline.index if lap >= cut):
        return "red flag"
    return None if ran_to_the_end(laps, car) else "not running at the end"


def clear_air(laps: pd.DataFrame, car: int, opts: list[int]) -> bool:
    """Section 5's fallback: no car on the same lap within CLEAR_AIR seconds ahead or behind
    `car` at the start of any lap from the first to the last option (actual lap starts). Cars a
    lap up or down are not checked here (see `lapped_near`)."""
    rows = laps[laps["LapNumber"].between(min(opts), max(opts)) & laps["LapStart"].notna()]
    own = rows[rows["DriverNumber"] == car].set_index("LapNumber")["LapStart"]
    other = rows[rows["DriverNumber"] != car]
    gap = (other["LapStart"] - other["LapNumber"].map(own)).dt.total_seconds().abs()
    return bool(len(own)) and not (gap <= CLEAR_AIR).any()


def lapped_near(laps: pd.DataFrame, car: int, opts: list[int]) -> bool:
    """A car on another lap crossed the line within CLEAR_AIR seconds of `car` at the start of
    any lap in the option window. The simulator doesn't model lapped traffic (it compares cars
    on the same lap number only), so such stops are flagged "lapped traffic nearby, not checked"."""
    ref = pd.Timestamp("2000-01-01", tz="UTC")
    own = laps.loc[(laps["DriverNumber"] == car) & laps["LapNumber"].between(min(opts), max(opts)), "LapStart"].dropna()
    other = laps.loc[laps["DriverNumber"] != car, "LapStart"].dropna()
    o, t = ((x - ref).dt.total_seconds().to_numpy() for x in (own, other))
    return bool(len(o) and len(t) and (np.abs(t[None, :] - o[:, None]) <= CLEAR_AIR).any())


def answer_pool(stops: pd.DataFrame, undercut_passed: bool) -> pd.DataFrame:
    """Stops that may get an answer (and supply the worked examples): all of them if the
    undercut check passed, otherwise clear-air stops only (section 5)."""
    return stops if undercut_passed else stops[stops["ClearAir"]]


# --- Comparing options ----------------------------------------------------------------------

def finish_rank(sim: dict) -> np.ndarray:
    """Rank of every car in every run (1 = winner; retired cars behind, by retirement)."""
    from pitwall import montecarlo as mc
    return mc.ranks(mc.order_keys(sim))


def compare(base_sim: dict, alt_sim: dict, col: int) -> dict:
    """One option against the actual stop for the car in column `col`, on shared runs. Gain =
    actual finish time - option finish time (positive: the option is faster), over runs where
    the car finishes in both. P(beats): the option finishes ahead on position, or level and
    earlier."""
    t_a, t_b = base_sim["final"][:, col], alt_sim["final"][:, col]
    pa, pb = finish_rank(base_sim)[:, col], finish_rank(alt_sim)[:, col]
    ok = np.isfinite(t_a) & np.isfinite(t_b)
    gain = t_a[ok] - t_b[ok]
    beats = (pb < pa) | ((pb == pa) & (t_b < t_a))
    faster = np.isfinite(t_b) & ~(t_b >= t_a)  # finite option time below the actual (inf if retired)
    return {"mean": float(gain.mean()) if ok.any() else np.nan,
            "median": float(np.median(gain)) if ok.any() else np.nan,
            "lo": float(np.quantile(gain, 0.1)) if ok.any() else np.nan,
            "hi": float(np.quantile(gain, 0.9)) if ok.any() else np.nan,
            "p": float(beats.mean()), "p_time": float(faster.mean()), "pos_actual": float(pa.mean()), "pos_option": float(pb.mean()),
            "retired": float((~np.isfinite(t_a)).mean())}


def clearly_better(row: dict) -> bool:
    return row["p"] >= CLEAR_P and row["mean"] >= CLEAR_GAIN


@dataclass
class Verdict:
    kind: str  # "a": lap X would have been better; "b": actual among the best; "c": no clear best
    lap: int | None  # X for "a"
    sc_only: bool  # "a" only because X's stop falls under the actual SC/VSC
    best_green: int | None  # best option (base mean gain) with green in- and out-lap, actual included
    changes: dict  # setting -> clearly better laps there ("c": which assumption changes the answer)


def verdict(results: pd.DataFrame, actual: int, timeline: pd.Series) -> Verdict:
    """`results`: one row per setting and option lap (columns Setting, Lap and `compare`'s
    output), actual lap excluded. Verdicts in order a, b, c, so only one applies (decisions.md)."""
    required = ["base", *REQUIRED]
    clear = {s: sorted(g.loc[g.apply(clearly_better, axis=1), "Lap"].astype(int))
             for s, g in results.groupby("Setting") if s in required}
    clear = {s: clear.get(s, []) for s in required}
    common = set(clear["base"]).intersection(*[set(v) for v in clear.values()])
    base = results[results["Setting"] == "base"].set_index("Lap")
    neutral = ("SC", "VSC")
    green = [l for l in base.index if timeline.get(l) not in neutral and timeline.get(l + 1) not in neutral]
    gains = base.loc[green, "mean"] if green else pd.Series(dtype=float)
    best_green = int(gains.idxmax()) if len(gains) and gains.max() > 0 else actual
    if common:
        lap = int(base.loc[sorted(common), "mean"].idxmax())
        sc = timeline.get(lap) in neutral or timeline.get(lap + 1) in neutral
        return Verdict("a", lap, bool(sc), best_green, clear)
    if not any(clear.values()):
        return Verdict("b", None, False, best_green, clear)
    return Verdict("c", None, False, best_green, clear)


# --- Undercut natural experiments -----------------------------------------------------------

def undercut_pairs(laps: pd.DataFrame, timeline: pd.Series) -> pd.DataFrame:
    """Plan section C: car A within 3s behind car B at the start of A's in-lap, A stopping 1-10
    laps before B's next stop, both stops' in- and out-laps green. Success: A ahead at the end
    of B's out-lap, by lap end times. Reproduces the plan's 296 pairs in 29 races, 61.5%, on
    the original training table."""
    race = int(laps["RaceId"].iloc[0])
    st = rp._stops(laps)
    start = laps.pivot_table(index="LapNumber", columns="DriverNumber", values="LapStart", aggfunc="first")
    end = laps.assign(End=laps["LapStart"] + pd.to_timedelta(laps["LapTimeSeconds"], unit="s")).pivot_table(
        index="LapNumber", columns="DriverNumber", values="End", aggfunc="first")
    rows = []
    for a in st.itertuples():
        A, la = int(a.DriverNumber), int(a.InLap)
        if timeline.get(la) != "GREEN" or timeline.get(la + 1) != "GREEN" or la not in start.index:
            continue
        s = start.loc[la].dropna()
        if A not in s:
            continue
        ahead = s[(s < s[A]) & ((s[A] - s).dt.total_seconds() <= 3)]
        for B in ahead.index:
            bs = st[(st["DriverNumber"] == B) & (st["InLap"] >= la + 1)].sort_values("InLap")
            if not len(bs) or bs["InLap"].iloc[0] > la + 10:
                continue
            lb = int(bs["InLap"].iloc[0])
            if timeline.get(lb) != "GREEN" or timeline.get(lb + 1) != "GREEN" or lb + 1 not in end.index:
                continue
            if lb + 2 not in start.index or pd.isna(start.loc[lb + 2].get(A)) or pd.isna(start.loc[lb + 2].get(B)):
                continue
            e = end.loc[lb + 1]
            if pd.isna(e.get(A)) or pd.isna(e.get(B)):
                continue
            rows.append({"RaceId": race, "A": A, "B": int(B), "InA": la, "InB": lb,
                         "Gap": float((s[A] - s[B]).total_seconds()), "Success": bool(e[A] < e[B])})
    return pd.DataFrame(rows, columns=["RaceId", "A", "B", "InA", "InB", "Gap", "Success"])
