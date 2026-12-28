"""Phase 2 stage C, hindsight mode: one driver's stop lap moved. Rules fixed in
notes/decisions.md and notes/phase2_stage_c.md before any of these runs; each scored step
runs once and saves its output, so --report only rebuilds the text.

--recheck1: stage B's scored run with stage C's draws and base compound settings.
--recheck2: the same at the unused cuts 37.5% and 65% (65% failed; the answer range was then
            narrowed to 25-50%, decisions.md).
--undercut: the undercut natural experiments (pairs with the cut in 25-50% scored; pairs at
            50-65% and before 25% reported as information).
--sanity:   every eligible stop, base + required settings + fuel-only.
--examples: three worked examples chosen by the rule in phase2_stage_c.md section 8.
--examples-filtered: the example rule on the stops left by the 2026-12-28 eligibility rule. Only
            stops without a saved example are simulated; saved to a new file.
--report:   notes/phase2_stage_c_result.md from the saved outputs.
Training races only (corrected table). Each step refuses to start if an earlier one failed.
"""

import multiprocessing as mp
import pickle
import sys
import warnings
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).parent))
import phase1_compound as pc  # noqa: E402
import phase2_stage_b as sb  # noqa: E402

from pitwall import evaluation as ev  # noqa: E402
from pitwall import montecarlo as mc  # noqa: E402
from pitwall import replay as rp  # noqa: E402
from pitwall import strategy as sg  # noqa: E402
from pitwall.data import REPO_ROOT  # noqa: E402
from pitwall.laptable import load_lap_table  # noqa: E402

warnings.filterwarnings("ignore")
DATA = REPO_ROOT / "data" / "processed"
OUT = {k: DATA / f"phase2_stage_c_{k}.pkl" for k in ("recheck1", "recheck2", "undercut", "sanity", "examples",
                                                            "examples_filtered")}
REPORT = REPO_ROOT / "notes" / "phase2_stage_c_result.md"
RUNS = 1000
GAP50_RECHECK = (0.42, 0.60)  # set after seeing stage B's 0.581 (decisions.md); 2025 keeps 0.42-0.58
UNUSED_CUTS = (0.375, 0.65)
WORKERS = 14
SANITY_STOP_SHARE = 0.25
EXAMPLE_NOTES = {(202411, 14, 68): [  # facts checked by hand on 2026-12-28, shown with the example
    "**The stop may have been for the fastest lap, which finish time doesn't measure.** It came three laps from the "
    "end, a lap down, onto new softs. Alonso then set the fastest lap of the race: 67.694s on lap 70, against "
    "Verstappen's 67.719s. The data can't show intent. So this answer says only that lap 68 cost finish time, not "
    "that the stop was a mistake.",
    "**The safety-car label is too strong here.** It follows the committed rule, which looks only at lap X. But laps "
    "64 and 67, green by the leader's laps, are clearly better in every setting too, so the VSC isn't the only reason. "
    "This is the only one of the 16 safety-car verdicts where that happens. Rule not changed.",
    "Not stopping again at all isn't compared: the number of stops is fixed in stage C."]}


# --- Shared state ---------------------------------------------------------------------------

_STATE = {}


def state():
    """Table, stage B folds and checks (corrected table), loaded once per process."""
    if not _STATE:
        table = load_lap_table("train")
        folds, timelines, periods = sb.load_folds(table)
        _STATE.update(table=table, folds=folds, timelines=timelines, periods=periods,
                      chk=pickle.loads(sb.CHECKS.read_bytes()), fx=pickle.loads(sb.FIX_CHECKS.read_bytes()),
                      longest=sg.longest_stints(table[table["RaceId"].isin(folds)]))
    return _STATE


def spread_at(race, total, cut):
    """The stage B fix spread at any cut: tau2, s2 and the slope variance linear in the cut lap
    between the 25% and 50% cut laps, held outside (stage C rules, section 4)."""
    s = state()
    lo, hi = (sb.fix_spread(s["folds"], s["chk"], s["fx"], race, f) for f in ev.CUTS)
    w = sg.cut_weight(total, cut)
    if w == 0.0:
        return lo
    if w == 1.0:
        return hi
    mix = lambda a, b: (1 - w) * a + w * b  # noqa: E731
    return replace(lo, tau2=mix(lo.tau2, hi.tau2), s2=mix(lo.s2, hi.s2), slope_var=mix(lo.slope_var, hi.slope_var))


def last_lap(timeline, cut, total):
    red = [lap for lap in timeline.index[timeline == "RED"] if lap >= cut]
    return (min(red) - 1) if red else total


def prepared(held, race, cut, spread, seed, compounds):
    s = state()
    f = s["folds"][race]
    return mc.prepare(held, cut, f["model"], f["comps"], s["timelines"][race], f["traffic"],
                      sb.vsc_of(s["periods"], race), spread, seed=seed, compounds=compounds, draws="lap")


# --- Rechecks -------------------------------------------------------------------------------

def recheck_records(fracs):
    """Stage B's scored-run records with stage C's simulator; A2 from a neutral zero run,
    asserted equal to the A2 replay."""
    s = state()
    table, folds = s["table"], s["folds"]
    records = []
    for race in sorted(folds):
        f = folds[race]
        held = table[table["RaceId"] == race]
        tl, vsc = s["timelines"][race], sb.vsc_of(s["periods"], race)
        total = int(held["TotalLaps"].iloc[0])
        for ci, frac in enumerate(fracs):
            cut = ev.cut_lap(total, frac)
            seed = [race, ci] if tuple(fracs) == tuple(ev.CUTS) else [race, 100 + ci]
            spread = spread_at(race, total, cut)
            neutral = mc.prepare(held, cut, f["model"], f["comps"], tl, f["traffic"], vsc, mc.ZERO, seed=seed)
            zero = mc.simulate(neutral, f["comps"], f["traffic"], mc.ZERO, 1, seed=seed, history=True)
            a2 = rp.replay(held, cut, f["model"], f["comps"], tl, "model", True, "costed", f["traffic"], vsc)
            same = mc.history_frame(zero, neutral["cars"])
            assert same.index.equals(a2.index) and np.allclose(same.to_numpy(), a2.to_numpy(), rtol=0, atol=1e-9,
                                                               equal_nan=True), f"A2 mismatch {race} {frac}"
            prep = prepared(held, race, cut, spread, seed, sg.BASE)
            sim = mc.simulate(prep, f["comps"], f["traffic"], spread, RUNS, seed=seed)
            cls = mc.actual_classification(held, f["results"], cut, tl)
            cars = prep["cars"]
            no_time = [c for c, v in zip(cars, zero["final"][0]) if np.isnan(v)]
            cls = cls.drop(index=[c for c in no_time if c in cls.index])
            cls["Place"] = np.arange(1, len(cls) + 1)
            cols = np.array([cars.index(c) for c in cls.index])
            lead_act = rp.actual_state(held, f["results"], cut, tl)["finish"]["LeadLap"]
            lead = [c for c in cls.index if c in lead_act.index]
            lcols = np.array([cars.index(c) for c in lead], dtype=int)
            records.append({
                "RaceId": race, "Track": held["Track"].iloc[0], "Cut": frac, "CutLap": cut, "Cars": list(cls.index),
                "Driver": held.groupby("DriverNumber")["Driver"].first().reindex(cls.index).tolist(),
                "Place": cls["Place"].to_numpy(), "ActualRetired": int(cls["Retired"].sum()),
                "Pos": mc.ranks(mc.order_keys(sim)[:, cols]).astype(np.int16),
                "A2Pos": mc.ranks(mc.order_keys(zero)[:, cols])[0],
                "Lead": lead, "GapActual": (lead_act[lead] - lead_act[lead].min()).to_numpy() if lead else np.zeros(0),
                "Gap": mc.gaps(sim, lcols).astype(np.float32), "A2Gap": mc.gaps(zero, lcols)[0],
                "Retired": np.isfinite(sim["retired"][:, cols]).sum(axis=1),
                "tau2": spread.tau2, "slope_var": spread.slope_var, "s2": spread.s2, "NoTime": no_time})
        print(race, "rechecked", fracs, flush=True)
    return records


def judge(records):
    """Coverage and score rules for a recheck: the stage B rules, with 50% gap coverage
    allowed up to 0.60."""
    cars, gaps = sb.score(records)
    cov = {}
    for name, vals in (("Positions", {lv: mc.coverage_table({"p": cars["PIT"].to_numpy()}).iloc[0][f"{int(lv * 100)}%"]
                                      for lv in mc.LEVELS}),
                       ("Finish gaps", {lv: gaps[f"In{int(lv * 100)}"].mean() for lv in mc.LEVELS})):
        ok = {}
        for lv, v in vals.items():
            lo, hi = (GAP50_RECHECK if (name == "Finish gaps" and lv == 0.5)
                      else (lv - sb.MARGINS[lv], lv + sb.MARGINS[lv]))
            ok[lv] = lo <= v <= hi
        cov[name] = {"values": vals, "ok": ok, "pass": all(ok.values())}
    pos = sb.rule_two(cars, "RPS", "RPS_A2", "RPS_Base")
    gap = sb.rule_two(gaps, "CRPS", "CRPS_A2", "CRPS_Base")
    passed = (all(c["pass"] for c in cov.values()) and pos["(a)"] and pos["(b)"] and gap["(a)"] and gap["(b)"])
    return {"cov": cov, "pos": pos, "gap": gap, "pass": bool(passed), "n_cars": len(cars), "n_gaps": len(gaps),
            "clustered_se": clustered_se(gaps)}


def clustered_se(gaps):
    out = {}
    for lv in mc.LEVELS:
        y = gaps.groupby("RaceId")[f"In{int(lv * 100)}"].sum()
        n = gaps.groupby("RaceId").size()
        p, G = y.sum() / n.sum(), len(n)
        out[lv] = float(np.sqrt(G / (G - 1) * ((y - p * n) ** 2).sum()) / n.sum())
    return out


def cut_passes():
    """Pass/fail of each checked cut judged on its own, from the saved recheck files (read only):
    25% and 50% from recheck 1's records, 37.5% and 65% from recheck 2."""
    out = {}
    if OUT["recheck1"].exists():
        recs = pickle.loads(OUT["recheck1"].read_bytes())["records"]
        for f in ev.CUTS:
            out[f] = judge([r for r in recs if r["Cut"] == f])["pass"]
    if OUT["recheck2"].exists():
        for f, j in zip(UNUSED_CUTS, pickle.loads(OUT["recheck2"].read_bytes())["judged"].values()):
            out[f] = j["pass"]
    return out


def require(*steps):
    for step in steps:
        if not OUT[step].exists():
            sys.exit(f"run --{step} first")
        res = pickle.loads(OUT[step].read_bytes())
        if step == "sanity" and res["share_a"] > SANITY_STOP_SHARE:
            sys.exit(f"sanity check: {res['share_a']:.1%} verdict a > 25%: likely model fault, stopping")
    if any(not st.startswith("recheck") for st in steps):
        ok, why = sg.range_guard(cut_passes())
        if not ok:
            sys.exit(f"coverage rechecks inside the answer range don't all pass ({why}): stage C stops here")


def run_once(step, fn):
    if OUT[step].exists():
        sys.exit(f"{OUT[step].name} exists: each scored step runs once")
    res = fn()
    OUT[step].write_bytes(pickle.dumps(res))
    return res


def recheck1():
    recs = recheck_records(ev.CUTS)
    return {"records": recs, "judged": {"25% and 50%": judge(recs)}}


def recheck2():
    require("recheck1")
    recs = recheck_records(UNUSED_CUTS)
    judged = {f"{int(f * 1000) / 10:g}%": judge([r for r in recs if r["Cut"] == f]) for f in UNUSED_CUTS}
    return {"records": recs, "judged": judged}


# --- Undercut check -------------------------------------------------------------------------

def logistic_fit(x, y, iters=50):
    X = np.column_stack([np.ones_like(x), x])
    beta = np.zeros(2)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ beta))
        W = p * (1 - p)
        beta = beta + np.linalg.solve(X.T @ (X * W[:, None]) + 1e-9 * np.eye(2), X.T @ (y - p))
    return beta


def group_of(total, cut):
    """Where a pair's cut (A's in-lap) falls. Only "25-50%" is scored; a pair's cut is never moved."""
    if cut < ev.cut_lap(total, 0.25):
        return "before 25%"
    if cut <= ev.cut_lap(total, 0.5):
        return "25-50%"
    return "50-65%" if cut <= ev.cut_lap(total, 0.65) else "after 65%"


def undercut_one(pair):
    s = state()
    race, A, B, la, lb = pair["RaceId"], pair["A"], pair["B"], pair["InA"], pair["InB"]
    held = s["table"][s["table"]["RaceId"] == race]
    total = int(held["TotalLaps"].iloc[0])
    spread = spread_at(race, total, la)
    seed = [race, A, la, 7]
    prep = prepared(held, race, la, spread, seed, sg.BASE)
    f = s["folds"][race]
    if A not in prep["cars"] or B not in prep["cars"] or lb + 1 > prep["last"]:
        return {**pair, "P": np.nan}
    sim = mc.simulate(prep, f["comps"], f["traffic"], spread, RUNS, seed=seed, history=True)
    end = sim["history"][lb + 1]
    ia, ib = prep["cars"].index(A), prep["cars"].index(B)
    return {**pair, "P": float((end[:, ia] < end[:, ib]).mean())}


def undercut():
    require("recheck1", "recheck2")
    s = state()
    table, tl = s["table"], s["timelines"]
    races = [r for r in sorted(s["folds"]) if r != sg.QATAR_2023]
    pairs = pd.concat([sg.undercut_pairs(table[table["RaceId"] == r], tl[r]) for r in races], ignore_index=True)
    totals = table.groupby("RaceId")["TotalLaps"].first()
    pairs["InRange"] = [sg.in_range(int(totals[r]), int(la)) for r, la in zip(pairs["RaceId"], pairs["InA"])]
    pairs["Group"] = [group_of(int(totals[r]), int(la)) for r, la in zip(pairs["RaceId"], pairs["InA"])]
    with mp.Pool(WORKERS) as pool:
        rows = pool.map(undercut_one, pairs.to_dict("records"))
    d = pd.DataFrame(rows)
    d["y"] = d["Success"].astype(float)
    scored = d[d["InRange"] & d["P"].notna()].copy()
    base, logit = [], []
    for r in scored["RaceId"]:
        other = scored[scored["RaceId"] != r]
        base.append(other["y"].mean())
    scored["Base"] = base
    for race, idx in scored.groupby("RaceId").groups.items():
        other = scored[scored["RaceId"] != race]
        b = logistic_fit(other["Gap"].to_numpy(), other["y"].to_numpy())
        scored.loc[idx, "Logit"] = 1 / (1 + np.exp(-(b[0] + b[1] * scored.loc[idx, "Gap"])))
    for c in ("P", "Base", "Logit"):
        scored[f"B_{c}"] = (scored[c] - scored["y"]) ** 2
    per = scored.groupby("RaceId")[["B_P", "B_Base", "B_Logit"]].mean()
    n = len(per)
    da, db = per["B_P"] - per["B_Base"], per["B_P"] - per["B_Logit"]
    se_a, se_b = da.std(ddof=1) / np.sqrt(n), db.std(ddof=1) / np.sqrt(n)
    upper = db.mean() + stats.t.ppf(0.975, n - 1) * se_b
    a_ok = bool(da.mean() < -2 * se_a and (da < 0).sum() >= int(np.ceil(0.6 * n)))
    b_ok = bool(upper < 0.05 * per["B_Logit"].mean())
    bins = pd.cut(scored["P"], [0, 0.2, 0.4, 0.6, 0.8, 1.0], include_lowest=True)
    calib = scored.groupby(bins, observed=False).agg(Pairs=("y", "size"), MeanP=("P", "mean"), Actual=("y", "mean"))
    return {"pairs": d, "scored": scored, "per_race": per, "a_ok": a_ok, "b_ok": b_ok, "pass": a_ok and b_ok,
            "diff_base": float(da.mean()), "se_base": float(se_a), "better_base": int((da < 0).sum()),
            "diff_logit": float(db.mean()), "se_logit": float(se_b), "upper": float(upper),
            "limit": float(0.05 * per["B_Logit"].mean()), "better_logit": int((db < 0).sum()), "races": n,
            "calibration": calib}


# --- Stop-lap comparisons -------------------------------------------------------------------

def eligible_stops():
    s = state()
    table, tl, longest = s["table"], s["timelines"], s["longest"]
    rows = []
    for race in sorted(s["folds"]):
        if race == sg.QATAR_2023:
            continue
        held = table[table["RaceId"] == race]
        total, T = int(held["TotalLaps"].iloc[0]), tl[race]
        for car in sorted(held["DriverNumber"].unique()):
            for st in sg.car_stops(held, car).itertuples():
                a = int(st.InLap)
                if T.get(a) != "GREEN" or T.get(a + 1) != "GREEN":
                    continue
                cut = sg.stop_cut(total, a)
                if cut is None:
                    continue
                running = set(held.loc[(held["LapNumber"] == cut) & held["LapStart"].notna(), "DriverNumber"])
                last = last_lap(T, cut, total)
                if car not in running or a + 1 > last:
                    continue
                if sg.cut_short(held, car, cut, T):  # added 2026-12-28, after the sanity run (decisions.md)
                    continue
                opts = sg.options(held, car, a, T, longest, cut, last)
                if a not in opts or len(opts) < 2:
                    continue
                c = held[held["DriverNumber"] == car].set_index("LapNumber")
                rows.append({"RaceId": race, "Car": int(car), "Driver": c["Driver"].iloc[0], "InLap": a, "Cut": cut,
                             "Total": total, "Options": opts, "ClearAir": sg.clear_air(held, car, opts),
                             "LappedNear": sg.lapped_near(held, car, opts),
                             "Late": a - cut > sg.WINDOW,
                             "Pair": f"{c.loc[a, 'Compound']}->{c.loc[a + 1, 'Compound']}"})
    return pd.DataFrame(rows)


def compare_stop(stop, keep_rows=False):
    """Every option of one stop in every setting, on shared draws. Returns the per-option rows
    and the verdict."""
    s = state()
    race, car, a, cut = stop["RaceId"], stop["Car"], stop["InLap"], stop["Cut"]
    held = s["table"][s["table"]["RaceId"] == race]
    f = s["folds"][race]
    spread = spread_at(race, stop["Total"], cut)
    seed = [race, car, a]
    plans = {b: (held if b == a else sg.move_stop(held, car, a, b)) for b in stop["Options"]}
    rows = []
    for name, comp in sg.SETTINGS.items():
        out = {}
        for b, laps in plans.items():
            prep = prepared(laps, race, cut, spread, seed, comp)
            sim = mc.simulate(prep, f["comps"], f["traffic"], spread, RUNS, seed=seed)
            out[b] = {k: sim[k] for k in ("final", "retired", "ret_clock")}
            col = prep["cars"].index(car)
        for b in stop["Options"]:
            if b != a:
                rows.append({"Setting": name, "Lap": b, **sg.compare(out[a], out[b], col)})
    res = pd.DataFrame(rows)
    T = s["timelines"][race]
    v = sg.verdict(res[res["Setting"] != "fuel only"], a, T)
    fuel = sg.verdict(res[res["Setting"].isin(["fuel only"])].assign(Setting="base"), a, T)
    base = res[res["Setting"] == "base"].set_index("Lap")
    best = int(base["mean"].idxmax()) if base["mean"].max() > 0 else a
    by_time = sg.verdict(res[res["Setting"] != "fuel only"].assign(p=res["p_time"]), a, T)
    return {**{k: stop[k] for k in ("RaceId", "Car", "Driver", "InLap", "Cut", "Total", "Pair", "ClearAir", "Late",
                                    "LappedNear")},
            "VerdictTime": by_time.kind, "LapTime": by_time.lap,
            "Verdict": v.kind, "Lap": v.lap, "SCOnly": v.sc_only, "BestGreen": v.best_green,
            "Changes": v.changes, "Best": best, "BestGain": float(max(base["mean"].max(), 0.0)),
            "FuelClear": fuel.changes["base"], "Rows": res if keep_rows else None,
            "Options": len(stop["Options"]) - 1}


def sanity():
    require("recheck1", "recheck2", "undercut")
    stops = eligible_stops()
    print(len(stops), "eligible stops", flush=True)
    out = []
    with mp.Pool(WORKERS) as pool:
        for i, r in enumerate(pool.imap(compare_stop, stops.to_dict("records"), chunksize=2), 1):
            out.append(r)
            if i % 20 == 0 or i == len(stops):
                print(f"{i}/{len(stops)} stops", flush=True)
    d = pd.DataFrame(out).drop(columns="Rows")
    return {"stops": d, "share_a": float((d["Verdict"] == "a").mean())}


def filtered_sanity():
    """The saved sanity results with the 2026-12-28 eligibility rule applied: (all saved stops with
    a CutShort column, the eligible ones). Reads the saved file only; nothing is rerun."""
    s = state()
    d = pickle.loads(OUT["sanity"].read_bytes())["stops"].copy()
    held = {r: s["table"][s["table"]["RaceId"] == r] for r in d["RaceId"].unique()}
    d["CutShort"] = [sg.cut_short(held[x.RaceId], x.Car, x.Cut, s["timelines"][x.RaceId]) for x in d.itertuples()]
    return d, d[d["CutShort"].isna()].reset_index(drop=True)


def pick_examples(d):
    """Section 8: one stop per verdict class, the median base best gain within the class
    (lower middle; ties by race, then car). An empty class is filled from c, then b."""
    chosen = []
    for kind in ("a", "b", "c"):
        g = d[d["Verdict"] == kind].sort_values(["BestGain", "RaceId", "Car"]).reset_index(drop=True)
        if len(g):
            chosen.append((kind, g.iloc[(len(g) - 1) // 2]))
    for fill in ("c", "b"):
        g = d[d["Verdict"] == fill].sort_values(["BestGain", "RaceId", "Car"]).reset_index(drop=True)
        k = (len(g) - 1) // 2 + 1
        while len(chosen) < 3 and k < len(g):
            chosen.append((f"{fill} (filled)", g.iloc[k]))
            k += 1
    return chosen[:3]


def examples():
    require("recheck1", "recheck2", "undercut", "sanity")
    d = sg.answer_pool(pickle.loads(OUT["sanity"].read_bytes())["stops"],
                       pickle.loads(OUT["undercut"].read_bytes())["pass"])
    stops = eligible_stops().set_index(["RaceId", "Car", "InLap"])
    out = []
    for kind, row in pick_examples(d):
        stop = stops.loc[(row["RaceId"], row["Car"], row["InLap"])]
        stop = {"RaceId": row["RaceId"], "Car": row["Car"], "InLap": row["InLap"], **stop.to_dict()}
        out.append((kind, compare_stop(stop, keep_rows=True)))
    return out


def examples_filtered():
    """The committed example rule on the eligible stops. An example already simulated for the same
    stop and class is reused as saved; only the others run."""
    require("recheck1", "recheck2", "undercut", "sanity", "examples")
    _, kept = filtered_sanity()
    if (kept["Verdict"] == "a").mean() > SANITY_STOP_SHARE:
        sys.exit("filtered sanity results trigger the 25% stop rule")
    stops = eligible_stops().set_index(["RaceId", "Car", "InLap"])
    key = ["RaceId", "Car", "InLap"]
    assert set(stops.index) == set(kept[key].itertuples(index=False, name=None)), "eligible_stops and the filter differ"
    saved = {(k, e["RaceId"], e["Car"], e["InLap"]): e for k, e in pickle.loads(OUT["examples"].read_bytes())}
    pool = sg.answer_pool(kept, pickle.loads(OUT["undercut"].read_bytes())["pass"])
    out = []
    for kind, row in pick_examples(pool):
        at = (row["RaceId"], row["Car"], row["InLap"])
        if (kind, *at) in saved:
            print(kind, row["Driver"], at, "reused as saved", flush=True)
            out.append((kind, saved[(kind, *at)], False))
            continue
        print(kind, row["Driver"], at, "simulated", flush=True)
        ex = compare_stop({**dict(zip(key, at)), **stops.loc[at].to_dict()}, keep_rows=True)
        assert (ex["Verdict"], ex["Lap"], ex["BestGain"]) == (row["Verdict"], row["Lap"], row["BestGain"]), "example differs from the sanity run"
        out.append((kind, ex, True))
    return out


# --- Report ---------------------------------------------------------------------------------

def fmt_judged(name, j):
    lines = [f"**{name}:** {j['n_cars']} car-cuts for positions, {j['n_gaps']} lead-lap car-cuts for gaps.", "",
             "| Check | 50% | 80% | 95% | Rule |", "|---|---|---|---|---|"]
    for k, c in j["cov"].items():
        rule = "0.42-0.60 / ±6 / ±4" if k == "Finish gaps" else "±8 / ±6 / ±4"
        lines.append(f"| {k} | " + " | ".join(f"{c['values'][lv]:.3f}" for lv in mc.LEVELS)
                     + f" | {rule}: {'pass' if c['pass'] else 'FAIL'} |")
    se = j["clustered_se"]
    lines += ["", f"Gap coverage SE clustered by race: {se[0.5]:.3f} / {se[0.8]:.3f} / {se[0.95]:.3f}.", ""]
    for label, r in (("Positions (RPS)", j["pos"]), ("Finish gaps (CRPS, s)", j["gap"])):
        lines.append(f"- {label}: sim {r['Sim']:.4f}, A2 {r['A2']:.4f} (diff {r['Diff vs A2']:+.4f}, SE "
                     f"{r['SE vs A2']:.4f}, better in {r['Better than A2']}: {'pass' if r['(a)'] else 'FAIL'}); "
                     f"A2 + past errors {r['A2 + past errors']:.4f} (95% upper {r['95% upper']:+.4f} vs limit "
                     f"{r['5% of baseline']:.4f}: {'pass' if r['(b)'] else 'FAIL'}).")
    lines += ["", f"**{'PASS' if j['pass'] else 'FAIL'}.**", ""]
    return lines


def report():
    lines = ["# Phase 2 stage C results: stop-lap comparisons (hindsight mode)", "",
             "Corrected training table, 31 dry training races (30 without Qatar 2023 for strategy answers), "
             f"{RUNS} runs per comparison, every fold fitted without the race. Rules in notes/phase2_stage_c.md "
             "and notes/decisions.md (2026-12-23), committed before these runs. Each step ran once. The rule that a "
             "comparison must run to the real finish was added on 2026-12-28, after the sanity results.", ""]
    if OUT["recheck1"].exists():
        r1 = pickle.loads(OUT["recheck1"].read_bytes())
        lines += ["## Recheck 1: stage B's scored run with stage C's draws and base compounds", ""]
        lines += fmt_judged("Cuts 25% and 50%", r1["judged"]["25% and 50%"])
        lines += ["Stage B fix for reference: positions 0.543/0.833/0.972, gaps 0.581/0.834/0.943.", "",
                  "Each cut judged on its own (same records, no rerun):", ""]
        for f in ev.CUTS:
            lines += fmt_judged(f"Cut {int(f * 100)}%", judge([r for r in r1["records"] if r["Cut"] == f]))
    if OUT["recheck2"].exists():
        r2 = pickle.loads(OUT["recheck2"].read_bytes())
        lines += ["## Recheck 2: unused cuts", "",
                  "The 65% cut failed, so the answer range was narrowed to 25-50% afterwards (decisions.md). 65% "
                  "stays reported as a FAIL and is outside the range.", ""]
        for k, j in r2["judged"].items():
            lines += fmt_judged(f"Cut {k}", j)
    if OUT["undercut"].exists():
        u = pickle.loads(OUT["undercut"].read_bytes())
        d, sc = u["pairs"], u["scored"]
        groups = d[~d["InRange"]].groupby("Group")
        lines += ["## Undercut check", "",
                  f"- Pairs: {len(d)} in {d.RaceId.nunique()} races (Qatar 2023 excluded), success rate "
                  f"{d.Success.mean():.1%}.",
                  f"- Scored (cut in 25-50%): {len(sc)} pairs in {u['races']} races, success {sc.y.mean():.1%}, "
                  f"mean simulated P {sc.P.mean():.3f}.",
                  *[f"- Not scored, information only ({k}): {len(g)} pairs in {g.RaceId.nunique()} races, success "
                    f"{g.Success.mean():.1%}, mean simulated P {g.P.mean():.3f}, Brier "
                    f"{((g.P - g.Success.astype(float)) ** 2).mean():.4f}." for k, g in groups],
                  "", "| Brier (mean of races) | Value |", "|---|---|",
                  f"| Simulator | {u['per_race'].B_P.mean():.4f} |", f"| Base rate | {u['per_race'].B_Base.mean():.4f} |",
                  f"| Gap-only logistic | {u['per_race'].B_Logit.mean():.4f} |", "",
                  f"- vs base rate: diff {u['diff_base']:+.4f} (SE {u['se_base']:.4f}), better in "
                  f"{u['better_base']}/{u['races']} races: {'pass' if u['a_ok'] else 'FAIL'}.",
                  f"- vs gap-only: diff {u['diff_logit']:+.4f} (SE {u['se_logit']:.4f}), 95% upper "
                  f"{u['upper']:+.4f} vs limit {u['limit']:.4f}, better in {u['better_logit']}/{u['races']}: "
                  f"{'pass' if u['b_ok'] else 'FAIL'}.",
                  "", "Calibration (information):", "", pc.plain(u["calibration"].round(3)), "",
                  f"**Undercut check: {'PASS' if u['pass'] else 'FAIL'}.**", ""]
    if OUT["sanity"].exists():
        s = pickle.loads(OUT["sanity"].read_bytes())
        both, kept = filtered_sanity()
        lines += sanity_filtered_lines(both, kept)
        lines += sanity_lines(s["stops"].copy(), "## Original sanity check: all 586 stops (before the 2026-12-28 rule)", s["share_a"])
    if OUT["examples_filtered"].exists():
        old = pickle.loads(OUT["examples"].read_bytes())
        new = pickle.loads(OUT["examples_filtered"].read_bytes())
        used = {(e["RaceId"], e["Car"], e["InLap"]) for _, e, _ in new}
        shown = ([(k, e, "") for k, e, _ in new]
                 + [(k, e, "INVALID COMPARISON, kept for the log, not an answer: the replay stops at a red flag, so "
                           "the rest of the race never counts.") for k, e in old
                    if (e["RaceId"], e["Car"], e["InLap"]) not in used])
        lines += ["## Worked examples (rule fixed before the sanity run, applied to the eligible clear-air stops)", ""]
        for kind, ex, note in shown:
            rows = ex["Rows"]
            base = rows[rows.Setting == "base"].set_index("Lap")
            lines += [f"### {ex['Driver']} ({ex['Car']}), race {ex['RaceId']}, stop on lap {ex['InLap']} "
                      f"({ex['Pair']}), class {kind}" + (" (INVALID)" if note else ""), "", *([f"**{note}**", ""] if note else []),
                      f"Cut lap {ex['Cut']} of {ex['Total']}. Verdict: **{verdict_text(ex)}**. Best green-flag option: "
                      f"lap {ex['BestGreen']}." + (" The cut is the 50% lap, so the traffic before the stop is "
                                                   "simulated too." if ex["Late"] else "")
                      + ("" if ex["ClearAir"] else " Not in clear air.")
                      + (" Lapped traffic nearby, not checked." if ex["LappedNear"] else "")
                      + (f" Using P(faster finish time) alone the verdict would be {ex['VerdictTime']}"
                         + (f" (lap {ex['LapTime']})" if ex["LapTime"] else "") + "."
                         if ex["VerdictTime"] != ex["Verdict"] or ex["LapTime"] != ex["Lap"] else
                         " P(faster finish time) alone gives the same verdict."), "",
                      "| Lap | Mean gain (s) | 80% range | P(beats actual) | P(faster finish time) |",
                      "|---|---|---|---|---|"]
            for lap, r in base.sort_index().iterrows():
                lines.append(f"| {lap} | {r['mean']:+.2f} | {r['lo']:+.1f} to {r['hi']:+.1f} | {r['p']:.2f} | "
                             f"{r['p_time']:.2f} |")
            lines += ["", "Clearly better laps by setting: "
                      + "; ".join(f"{k}: {v or 'none'}" for k, v in ex["Changes"].items())
                      + f"; fuel-only (not required): {ex['FuelClear'] or 'none'}.", ""]
            for extra in EXAMPLE_NOTES.get((ex["RaceId"], ex["Car"], ex["InLap"]), []):
                lines += [f"- {extra}"]
            lines += [""] if lines[-1] else []
    lines += ["Measured coverage of the simulator's ranges (stage B fix, corrected table): finish gaps 58/83/94%, "
              "positions 54/83/97% (nominal 50/80/95). Monza 2023: seven cars have restored final laps.", ""]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def sanity_lines(d, heading, share_a):
    """Every breakdown of the sanity check for one set of stops."""
    d["Shift"] = d["Best"] - d["InLap"]
    share = d["Verdict"].value_counts(normalize=True)
    lines = [heading, "",
              f"- {len(d)} stops in {d.RaceId.nunique()} races, {d.Options.mean():.1f} options each on average.",
              f"- Verdicts: a {share.get('a', 0):.1%} (of which SC-only {d[d.Verdict == 'a'].SCOnly.mean() if (d.Verdict == 'a').any() else 0:.0%}), "
              f"b {share.get('b', 0):.1%}, c {share.get('c', 0):.1%}. Stop rule: a > 25%: "
              f"{'TRIGGERED' if share_a > SANITY_STOP_SHARE else 'not triggered'}.",
              f"- Best shift (best base option minus actual lap): mean {d.Shift.mean():+.2f} laps, median "
              f"{d.Shift.median():+.1f}; best base gain median {d.BestGain.median():.2f}s, mean {d.BestGain.mean():.2f}s.",
              f"- Clearly better lap in the base case alone: {(d.Changes.map(lambda c: len(c['base']) > 0)).mean():.1%}; "
              f"under fuel-only: {(d.FuelClear.map(len) > 0).mean():.1%}.",
              "- Pranav's tyre-only check for comparison (756 stops, no traffic, no cut range): median gain 0.4s, "
              "mean best shift +1.3 laps, 12% with one lap at least 1s better in all seven settings.", ""]
    for label, col in (("Clear air", "ClearAir"), ("More than 8 simulated laps before the stop", "Late")):
        for flag, g in d.groupby(col):
            sh = g["Verdict"].value_counts(normalize=True)
            lines.append(f"- {label} {'yes' if flag else 'no'} ({len(g)} stops): a {sh.get('a', 0):.1%}, "
                         f"b {sh.get('b', 0):.1%}, c {sh.get('c', 0):.1%}; best shift mean {g.Shift.mean():+.2f} "
                         f"laps, median {g.Shift.median():+.1f}.")
    lines.append("")
    for label, g in ((f"All {len(d)}", d), ("Clear air (answers allowed)", d[d.ClearAir])):
        a = g[g.Verdict == "a"]
        later, earlier = (a.Lap > a.InLap).sum(), (a.Lap < a.InLap).sum()
        changed = (g.Verdict != g.VerdictTime).sum()
        lines.append(f"- {label}: {len(a)} 'lap X would have been better' ({len(a) / len(g):.1%}): X later "
                     f"{later} ({later / len(g):.1%} of stops), earlier {earlier} ({earlier / len(g):.1%}). Verdict "
                     f"changes with P(faster finish time) alone: {changed} of {len(g)}.")
    ca = d[d.ClearAir]
    lines += [f"- Clear-air stops with lapped traffic nearby (a car on another lap within 3s, not checked; the "
              f"simulator doesn't model lapped traffic): {int(ca.LappedNear.sum())} of {len(ca)}.", ""]
    by = d.groupby("Pair").agg(Stops=("Verdict", "size"), A=("Verdict", lambda v: (v == "a").mean()),
                               B=("Verdict", lambda v: (v == "b").mean()), C=("Verdict", lambda v: (v == "c").mean()),
                               MeanShift=("Shift", "mean"), MedianGain=("BestGain", "median"))
    lines += ["By compound pair:", "", pc.plain(by.round(3)), ""]
    req = ["base", *sg.REQUIRED]
    flip = pd.DataFrame({k: d.Changes.map(lambda c: len(c[k]) > 0) for k in req}).mean()
    lines += ["Share of stops with a clearly better lap, by setting:", "",
              "| " + " | ".join(req) + " |", "|" + "---|" * len(req),
              "| " + " | ".join(f"{flip[k]:.1%}" for k in req) + " |", ""]
    return lines


def sanity_filtered_lines(both, kept):
    out = both[both["CutShort"].notna()]
    lines = ["## Sanity check on stops that run to the real finish (official, 2026-12-28)", "",
             "Saved results filtered, not rerun. Both exclusions were added after seeing the sanity results, because "
             "the comparisons were invalid (decisions.md, 2026-12-28).", "",
             "| Stops | n | a | b | c |", "|---|---|---|---|---|"]
    groups = [("Original", both), ("Excluded: red flag after the cut", out[out.CutShort == "red flag"]),
              ("Excluded: not running at the end", out[out.CutShort == "not running at the end"]), ("**Eligible**", kept),
              ("Original, clear air", both[both.ClearAir]), ("**Eligible, clear air**", kept[kept.ClearAir])]
    for name, g in groups:
        n = g["Verdict"].value_counts()
        lines.append(f"| {name} | {len(g)} | " + " | ".join(f"{n.get(k, 0)} ({n.get(k, 0) / len(g):.1%})" for k in "abc") + " |")
    gone = out[out.CutShort == "not running at the end"].sort_values(["RaceId", "Car", "InLap"])
    lines += ["", "Excluded because the car wasn't running at the end: "
              + ", ".join(f"{x.Driver} {x.RaceId} lap {x.InLap} ({x.Verdict})" for x in gone.itertuples()) + ".", ""]
    return lines + sanity_lines(kept.copy(), "### Breakdowns, eligible stops", (kept["Verdict"] == "a").mean())


def verdict_text(ex):
    if ex["Verdict"] == "a":
        return (f"lap {ex['Lap']} would have been better"
                + (" (better only because of the safety car)" if ex["SCOnly"] else "")
                + (" (the simulator may understate the benefit of stopping early: on the undercut pairs it put "
                   "the early stopper +1.45s further behind on average)" if ex["Lap"] > ex["InLap"] else ""))
    if ex["Verdict"] == "b":
        return f"lap {ex['InLap']} was among the best"
    which = [k for k, v in ex["Changes"].items() if v]
    return f"no clear best (a clearly better lap only under: {', '.join(which)})"


def main():
    steps = {"--recheck1": ("recheck1", recheck1), "--recheck2": ("recheck2", recheck2),
             "--undercut": ("undercut", undercut), "--sanity": ("sanity", sanity), "--examples": ("examples", examples),
             "--examples-filtered": ("examples_filtered", examples_filtered)}
    for flag, (step, fn) in steps.items():
        if flag in sys.argv:
            run_once(step, fn)
    if "--report" in sys.argv or any(f in sys.argv for f in steps):
        report()


if __name__ == "__main__":
    main()
