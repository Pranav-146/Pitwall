"""Phase 2 stage B, hindsight mode: Monte Carlo around the A2 fix replay. Rules fixed in
notes/decisions.md and notes/phase2_stage_b.md before running.

--checks: fit the random components leave-one-race-out and check each on its own (noise,
driver pace and race slope, pit loss, passing on the actual episodes, retirements).
Default: the scored run (needs --checks first): 1,000 runs per race and cut, the passing gate
from pass counts, then the scores. --report rebuilds the report from saved outputs.
"""

import pickle
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).parent))
import phase1_compound as pc  # noqa: E402
import phase2_stage_a2_fix as a2f  # noqa: E402

from pitwall import evaluation as ev  # noqa: E402
from pitwall import montecarlo as mc  # noqa: E402
from pitwall import replay as rp  # noqa: E402
from pitwall.data import REPO_ROOT  # noqa: E402
from pitwall.laptable import load_lap_table  # noqa: E402
from pitwall.openf1 import load_results  # noqa: E402

warnings.filterwarnings("ignore")
DATA = REPO_ROOT / "data" / "processed"
# Outputs are on the corrected training table (lap-count correction, 2026-12-23). The runs on the
# original table are kept, for reference only, as *_original files.
FOLDS = DATA / "phase2_stage_b_folds.pkl"
CHECKS = DATA / "phase2_stage_b_checks.pkl"
RUN = DATA / "phase2_stage_b_run.pkl"
FIRST_RUN = DATA / "phase2_stage_b_run_original.pkl"  # the passing gate was decided on this run (original table)
REPORT = REPO_ROOT / "notes" / "phase2_stage_b_result.md"
FIGURE = REPO_ROOT / "notes" / "figures" / "phase2_stage_b_pit.png"
RUNS = 1000
NOISE_DRAWS = 1000
PASS_TOL, COUNT_PIT_TOL = 0.15, 0.10
MARGINS = {0.5: 0.08, 0.8: 0.06, 0.95: 0.04}


# --- Folds ----------------------------------------------------------------------------------

def build_folds(table, races=None):
    dry, timelines, periods = a2f.setup(table)
    folds = {}
    for race in sorted(dry["RaceId"].unique()) if races is None else races:
        model, comps, traffic = a2f.fold(table, dry, timelines, periods, race)
        held = dry[dry["RaceId"] == race]
        stops, _ = rp.stop_losses(held, {race: timelines[race]})
        green = stops[(stops["InKind"] == "GREEN") & (stops["OutKind"] == "GREEN")]
        results = load_results(race // 100, race % 100)
        last = held[held["LapStart"].notna()].groupby("DriverNumber")["LapNumber"].max()
        at_risk = last[last >= 2]
        status = results.set_index("DriverNumber")["Status"].reindex(at_risk.index).fillna("Finished")
        folds[race] = {"model": model, "comps": comps, "traffic": traffic,
                       "noise": mc.noise_residuals(held, model, traffic.costs),
                       "green": green[["RaceId", "Track", "DriverNumber", "InLap", "Loss"]].reset_index(drop=True),
                       "results": results, "events": int(mc.is_retirement(status).sum()),
                       "at_risk": int((at_risk - 1).sum())}
        print(race, "fold built", flush=True)
    return folds, timelines, periods


def load_folds(table):
    if FOLDS.exists():
        return pickle.loads(FOLDS.read_bytes())
    out = build_folds(table)
    FOLDS.write_bytes(pickle.dumps(out))
    return out


def pool_for(folds, race):
    return np.concatenate([folds[j]["noise"]["Noise"].to_numpy() for j in sorted(folds) if j != race])


def pit_pool(folds, race):
    st = pd.concat([folds[j]["green"] for j in sorted(folds) if j != race])
    return (st["Loss"] - st.groupby("Track")["Loss"].transform("median")).to_numpy()


def hazard_for(folds, race):
    others = [j for j in folds if j != race]
    return sum(folds[j]["events"] for j in others) / sum(folds[j]["at_risk"] for j in others)


def vsc_of(periods, race):
    return [(a, b) for a, b, k in periods[race] if k == "VSC"]


# --- Driver pace and race slope -------------------------------------------------------------

def post_design(held, inp, costs, cut):
    """Usable laps after the cut (to the lap before any red), with e = lap time - traffic cost -
    A2 green prediction, their slot in the plan layout, driver code and tyre age."""
    layout = inp["future"][["DriverNumber", "Stint", "LapNumber"]].reset_index(drop=True)
    rows = held[(held["LapNumber"] >= cut) & (held["LapNumber"] <= inp["last"]) & held["DriverNumber"].isin(inp["cars"])]
    use = rows[ev.usable(rows)].copy()
    use["Cost"] = rp.traffic_cost(rp.gap_ahead(held).loc[use.index], costs)
    green = inp["grids"]["Green"].stack().rename("Green").reset_index()
    use = use.merge(green, on=["LapNumber", "DriverNumber"], how="inner")
    use["e"] = use["LapTimeSeconds"] - use["Cost"] - use["Green"]
    use = use.dropna(subset=["e"])
    slot = layout.reset_index().merge(use[["DriverNumber", "LapNumber"]], on=["DriverNumber", "LapNumber"])
    use = use.merge(slot.rename(columns={"index": "Slot"})[["DriverNumber", "LapNumber", "Slot"]], on=["DriverNumber", "LapNumber"])
    codes, drivers = pd.factorize(use["DriverNumber"], sort=True)
    return {"layout": layout, "slot": use["Slot"].to_numpy(), "codes": codes, "drivers": list(drivers),
            "age": use["TyreLife"].to_numpy(dtype=float), "e": use["e"].to_numpy(),
            "names": use.groupby("DriverNumber")["Driver"].first()}


def measure_pace(table, folds, timelines, periods, only=None):
    """Per training race-cut, with that race's own fold: actual post-cut driver effects d and
    slope, and their noise-only variances; each car's pre-cut error v_pre."""
    drivers, races, designs = [], [], {}
    for race in sorted(folds) if only is None else only:
        f = folds[race]
        held = table[table["RaceId"] == race]
        pool = pool_for(folds, race)
        for ci, frac in enumerate(ev.CUTS):
            cut = ev.cut_lap(int(held["TotalLaps"].iloc[0]), frac)
            inp = rp.replay_inputs(held, cut, f["model"], f["comps"], timelines[race], "model", True, "costed",
                                   f["traffic"], vsc_of(periods, race))
            des = post_design(held, inp, f["traffic"].costs, cut)
            d, delta = mc.post_cut_fit(des["e"], des["codes"], des["age"])
            rng = np.random.default_rng([race, ci, 1])
            noise = mc.layout_noise(pool, des["layout"], NOISE_DRAWS, rng)[:, des["slot"]]
            dn, deltan = mc.post_cut_fit(noise, des["codes"], des["age"])
            v_pre = mc.pre_cut_error(pool, held, cut, des["drivers"], np.random.default_rng([race, ci, 2]))
            pre = held[(held["LapNumber"] < cut) & ev.usable(held)].groupby("DriverNumber").size()
            keep = ~np.isnan(d[0])
            k = int(keep.sum())
            cnt = np.bincount(des["codes"])
            mean_e = np.bincount(des["codes"], des["e"]) / cnt
            simple = mean_e - mean_e[keep].mean()
            for g, car in enumerate(des["drivers"]):
                if not keep[g]:
                    continue
                n_pre = int(pre.get(car, 0))
                drivers.append({"RaceId": race, "Cut": frac, "DriverNumber": car, "Driver": des["names"][car],
                                "d": d[0, g], "SimpleShift": simple[g], "w_post": float(np.var(dn[:, g])),
                                "v_pre": float(v_pre[car]), "k": k, "n_pre": n_pre, "n_post": int(cnt[g]),
                                "iid_pre": float(pool.var() / n_pre) if n_pre else np.nan})
            races.append({"RaceId": race, "Cut": frac, "delta": float(delta[0]), "v_delta_noise": float(np.var(deltan)), "k": k})
            designs[(race, frac)] = {**des, "v_pre": v_pre.to_numpy(dtype=float), "d": d[0], "delta": float(delta[0])}
        print(race, "pace measured", flush=True)
    return pd.DataFrame(drivers), pd.DataFrame(races), designs


def variances(drv, rce, race, frac):
    """tau2 and the slope variance for a held-out race at one cut, from the other races."""
    d = drv[(drv["RaceId"] != race) & (drv["Cut"] == frac)]
    q = (d["d"] ** 2 - d["w_post"]) / (1 - 1 / d["k"]) - d["v_pre"]
    r = rce[(rce["RaceId"] != race) & (rce["Cut"] == frac)]
    return max(float(q.mean()), 0.0), max(float((r["delta"] ** 2).mean() - r["v_delta_noise"].mean()), 0.0)


def spread_for(folds, drv, rce, race, frac, on=mc.COMPONENTS):
    tau2, slope_var = variances(drv, rce, race, frac)
    return mc.Spread(pool=pool_for(folds, race), tau2=tau2, slope_var=slope_var, pit_resid=pit_pool(folds, race),
                     hazard=hazard_for(folds, race), on=tuple(on))


# --- Component checks -----------------------------------------------------------------------

def episodes(rows, traffic):
    out = []
    rows = rows.sort_values(["RaceId", "DriverNumber", "LapNumber"])
    for (_, car), g in rows.groupby(["RaceId", "DriverNumber"]):
        new = (g["AheadCar"] != g["AheadCar"].shift()) | (g["LapNumber"] != g["LapNumber"].shift() + 1)
        for _, ep in g.groupby(new.cumsum()):
            p = np.where(ep["Advantage"] > 0, traffic.p_pass(ep["Advantage"].clip(lower=0), ep["Track"].iloc[0]), 0.0)
            out.append({"P": 1 - np.prod(1 - p), "Actual": int(ep["Passed"].sum()), "First": int(ep["LapNumber"].iloc[0])})
    return pd.DataFrame(out)


def count_pit(draws, y, rng):
    """Randomised PIT of an integer count against simulated draws."""
    return float((draws < y).mean() + rng.random() * (draws == y).mean())


def checks(table):
    folds, timelines, periods = load_folds(table)
    drv, rce, designs = measure_pace(table, folds, timelines, periods)
    pits = {k: [] for k in ("Noise: single lap", "Noise: stint mean", "Pace: driver effect d", "Pace: race slope",
                            "Pit loss", "Passing on actual episodes (per race)", "Retirements (per race-cut)")}
    passing, retire, noise_sd, fits = [], [], [], []
    rng = np.random.default_rng(2026)
    for race in sorted(folds):
        f = folds[race]
        held = table[table["RaceId"] == race]
        pool = pool_for(folds, race)
        spool = np.sort(pool)
        # Lap noise
        nz = f["noise"]
        pits["Noise: single lap"] += list(np.searchsorted(spool, nz["Noise"].to_numpy()) / len(spool))
        noise_sd.append({"RaceId": race, "HeldSD": nz["Noise"].std(), "PoolSD": pool.std()})
        for _, st in nz.groupby(["DriverNumber", "Stint"]):
            if len(st) < 5:
                continue
            ln = st["LapNumber"].to_numpy()
            w = mc.windows(pool, int(ln.max() - ln.min() + 1), 2000, rng)[:, ln - ln.min()].mean(axis=1)
            pits["Noise: stint mean"].append(mc.quantile_pit(w, st["Noise"].mean()))
        # Pace: shift + slope + noise through the post-cut regression
        for frac in ev.CUTS:
            des = designs[(race, frac)]
            tau2, slope_var = variances(drv, rce, race, frac)
            fits.append({"RaceId": race, "Cut": frac, "tau": np.sqrt(tau2), "slope_sd": np.sqrt(slope_var)})
            G = len(des["drivers"])
            shift = rng.normal(size=(NOISE_DRAWS, G)) * np.sqrt(tau2 + des["v_pre"])
            delta = rng.normal(size=NOISE_DRAWS) * np.sqrt(slope_var)
            e = (shift[:, des["codes"]] + delta[:, None] * des["age"][None, :]
                 + mc.layout_noise(pool, des["layout"], NOISE_DRAWS, rng)[:, des["slot"]])
            d_sim, delta_sim = mc.post_cut_fit(e, des["codes"], des["age"])
            for g in range(G):
                if not np.isnan(des["d"][g]):
                    pits["Pace: driver effect d"].append(mc.quantile_pit(d_sim[:, g], des["d"][g]))
            pits["Pace: race slope"].append(mc.quantile_pit(delta_sim, des["delta"]))
        # Pit loss
        resid = np.sort(pit_pool(folds, race))
        track = held["Track"].iloc[0]
        med = f["comps"].track_loss.get(track, f["comps"].pooled_loss)
        pits["Pit loss"] += list(np.searchsorted(resid, (f["green"]["Loss"] - med).to_numpy()) / len(resid))
        # Passing on the actual held-out episodes
        rows = rp.following_laps(held, f["model"], {race: timelines[race]})
        eps = episodes(rows, f["traffic"])
        p_rows = np.where(rows["Advantage"] > 0, f["traffic"].p_pass(rows["Advantage"].clip(lower=0), track), 0.0)
        draws = (rng.random((2000, len(eps))) < eps["P"].to_numpy()[None, :]).sum(axis=1)
        pits["Passing on actual episodes (per race)"].append(count_pit(draws, eps["Actual"].sum(), rng))
        passing.append({"RaceId": race, "Episodes": len(eps), "Actual": int(eps["Actual"].sum()),
                        "Expected": float(eps["P"].sum()), "SumP": float(p_rows.sum()),
                        "ActualNoAdvantage": int((rows["Passed"] & (rows["Advantage"] <= 0)).sum())})
        # Retirements: each car running at the cut retires within the window with 1 - (1 - h)^laps
        h = hazard_for(folds, race)
        for frac in ev.CUTS:
            cut = ev.cut_lap(int(held["TotalLaps"].iloc[0]), frac)
            tl = timelines[race]
            red = [l for l in tl.index[tl == "RED"] if l >= cut]
            last = (min(red) - 1) if red else int(held["TotalLaps"].iloc[0])
            cls = mc.actual_classification(held, f["results"], cut, tl)
            n_cars = int(((held["LapNumber"] == cut) & held["LapStart"].notna()).sum())
            p = 1 - (1 - h) ** (last - cut + 1)
            draws = rng.binomial(n_cars, p, size=4000)
            pits["Retirements (per race-cut)"].append(count_pit(draws, int(cls["Retired"].sum()), rng))
            retire.append({"RaceId": race, "Cut": frac, "Cars": n_cars, "Actual": int(cls["Retired"].sum()),
                           "Expected": n_cars * p})
        print(race, "checked", flush=True)
    out = {"drivers": drv, "races": rce, "designs": designs, "pits": {k: np.array(v) for k, v in pits.items()},
           "passing": pd.DataFrame(passing), "retire": pd.DataFrame(retire), "noise_sd": pd.DataFrame(noise_sd),
           "fits": pd.DataFrame(fits), "hazards": {r: hazard_for(folds, r) for r in folds},
           "pool_sd": float(np.std(np.concatenate([folds[r]["noise"]["Noise"] for r in folds])))}
    CHECKS.write_bytes(pickle.dumps(out))
    return out


# --- Scored run -----------------------------------------------------------------------------

def actual_passes(rows, cut, last):
    return int(rows.loc[(rows["LapNumber"] >= cut) & (rows["LapNumber"] <= last), "Passed"].sum())


def run(table, chk, on, attribution=True, make_spread=None):
    folds, timelines, periods = load_folds(table)
    drv, rce = chk["drivers"], chk["races"]
    records = []
    for race in sorted(folds):
        f = folds[race]
        held = table[table["RaceId"] == race]
        tl, vsc = timelines[race], vsc_of(periods, race)
        rows = rp.following_laps(held, f["model"], {race: tl})
        for ci, frac in enumerate(ev.CUTS):
            cut = ev.cut_lap(int(held["TotalLaps"].iloc[0]), frac)
            seed = [race, ci]
            spread = make_spread(race, frac) if make_spread else spread_for(folds, drv, rce, race, frac, on)
            prep = mc.prepare(held, cut, f["model"], f["comps"], tl, f["traffic"], vsc, spread, seed=seed)
            a2 = rp.replay(held, cut, f["model"], f["comps"], tl, "model", True, "costed", f["traffic"], vsc)
            zero = mc.simulate(prep, f["comps"], f["traffic"], mc.ZERO, 1, seed=seed, history=True)
            same = mc.history_frame(zero, prep["cars"])
            assert same.index.equals(a2.index) and np.allclose(same.to_numpy(), a2.to_numpy(), rtol=0, atol=1e-9,
                                                               equal_nan=True), \
                f"zero randomness is not the A2 replay for {race} cut {frac}"
            sim = mc.simulate(prep, f["comps"], f["traffic"], spread, RUNS, seed=seed)
            cls = mc.actual_classification(held, f["results"], cut, tl)
            cars = prep["cars"]
            # Cars with no A2 finish time (a missing plan lap; only 202314) are left out, as A2's scoring did.
            no_time = [c for c, v in zip(cars, zero["final"][0]) if np.isnan(v)]
            cls = cls.drop(index=[c for c in no_time if c in cls.index])
            cls["Place"] = np.arange(1, len(cls) + 1)
            cols = np.array([cars.index(c) for c in cls.index])
            lead_act = rp.actual_state(held, f["results"], cut, tl)["finish"]["LeadLap"]
            lead = [c for c in cls.index if c in lead_act.index]
            lcols = np.array([cars.index(c) for c in lead], dtype=int)
            rec = {"RaceId": race, "Track": held["Track"].iloc[0], "Cut": frac, "Cars": list(cls.index),
                   "Driver": held.groupby("DriverNumber")["Driver"].first().reindex(cls.index).tolist(),
                   "Place": cls["Place"].to_numpy(), "ActualRetired": int(cls["Retired"].sum()),
                   "Pos": mc.ranks(mc.order_keys(sim)[:, cols]).astype(np.int16),
                   "A2Pos": mc.ranks(mc.order_keys(zero)[:, cols])[0],
                   "Lead": lead, "GapActual": (lead_act[lead] - lead_act[lead].min()).to_numpy() if lead else np.zeros(0),
                   "Gap": mc.gaps(sim, lcols).astype(np.float32), "A2Gap": mc.gaps(zero, lcols)[0],
                   "Passes": sim["passes"], "ActualPasses": actual_passes(rows, cut, prep["last"]),
                   "Retired": np.isfinite(sim["retired"][:, cols]).sum(axis=1),
                   "tau2": spread.tau2, "slope_var": spread.slope_var, "NoTime": no_time}
            if attribution:
                sds = {}
                for name in ("all",) + mc.COMPONENTS:
                    if name == "all":
                        s = sim
                    else:
                        s = mc.simulate(prep, f["comps"], f["traffic"], spread.only(name), RUNS, seed=seed)
                    pos = mc.ranks(mc.order_keys(s)[:, cols])
                    sds[name] = (float(pos.std(axis=0).mean()),
                                 float(np.nanmean(np.nanstd(mc.gaps(s, lcols), axis=0))) if len(lcols) else np.nan)
                rec["SD"] = sds
            records.append(rec)
        print(race, "simulated", flush=True)
    return records


def passing_gate(chk, records):
    p = chk["passing"]
    a_err = p["Expected"].sum() / p["Actual"].sum() - 1
    sim_total = sum(r["Passes"].mean() for r in records)
    act_total = sum(r["ActualPasses"] for r in records)
    b_err = sim_total / act_total - 1
    rng = np.random.default_rng(7)
    pit = np.array([count_pit(r["Passes"], r["ActualPasses"], rng) for r in records])
    cov80 = float(((pit >= 0.1) & (pit <= 0.9)).mean())
    ok = abs(a_err) <= PASS_TOL and abs(b_err) <= PASS_TOL and abs(cov80 - 0.8) <= COUNT_PIT_TOL
    return {"episodes_expected": float(p["Expected"].sum()), "episodes_actual": int(p["Actual"].sum()), "a_err": a_err,
            "sim_mean_total": sim_total, "actual_total": act_total, "b_err": b_err, "cov80": cov80, "pit": pit, "ok": ok}


# --- Scoring --------------------------------------------------------------------------------

def score(records):
    """Per car scores and calibration values, with the A2 and A2-plus-past-errors baselines."""
    errs = {}
    for r in records:
        errs.setdefault(r["Cut"], {})[r["RaceId"]] = (r["Place"] - r["A2Pos"], r["GapActual"] - r["A2Gap"])
    rng = np.random.default_rng(99)
    cars, gaps = [], []
    for r in records:
        others = [v for k, v in errs[r["Cut"]].items() if k != r["RaceId"]]
        pos_pool = np.concatenate([o[0] for o in others])
        gap_pool = np.concatenate([o[1] for o in others])
        K = len(r["Place"])
        probs = mc.position_probs(r["Pos"].T, K)
        for j, car in enumerate(r["Cars"]):
            y, a2 = int(r["Place"][j]), int(r["A2Pos"][j])
            base = mc.position_probs(np.clip(a2 + pos_pool, 1, K), K)[0]
            point = np.eye(K)[a2 - 1]
            row = {"RaceId": r["RaceId"], "Track": r["Track"], "Cut": r["Cut"], "Driver": r["Driver"][j], "Place": y,
                   "A2Pos": a2, "RPS": mc.rps(probs[j], y), "RPS_A2": mc.rps(point, y), "RPS_Base": mc.rps(base, y),
                   "PIT": mc.randomised_pit(probs[j], y, rng.random()), "PosSD": float(r["Pos"][:, j].std())}
            for lv in mc.LEVELS:
                lo, hi = mc.raw_interval(probs[j], lv)
                row[f"Raw{int(lv * 100)}"] = lo <= y <= hi
            cars.append(row)
        for j, car in enumerate(r["Lead"]):
            s = r["Gap"][:, j].astype(float)
            y = float(r["GapActual"][j])
            row = {"RaceId": r["RaceId"], "Track": r["Track"], "Cut": r["Cut"],
                   "Driver": r["Driver"][r["Cars"].index(car)], "Gap": y, "A2Gap": float(r["A2Gap"][j]),
                   "CRPS": mc.crps(s, y), "CRPS_A2": abs(float(r["A2Gap"][j]) - y),
                   "CRPS_Base": mc.crps(r["A2Gap"][j] + gap_pool, y), "PIT": mc.quantile_pit(s, y),
                   "GapSD": float(np.nanstd(s)), "Finished": float(np.mean(~np.isnan(s)))}
            for lv in mc.LEVELS:
                lo, hi = np.nanquantile(s, [(1 - lv) / 2, (1 + lv) / 2])
                row[f"In{int(lv * 100)}"] = lo <= y <= hi
            gaps.append(row)
    return pd.DataFrame(cars), pd.DataFrame(gaps)


def per_race(df, col):
    return df.groupby(["RaceId", "Cut"])[col].mean().groupby("RaceId").mean()


def rule_two(df, sim, a2, base):
    s, a, b = per_race(df, sim), per_race(df, a2), per_race(df, base)
    n = len(s)
    da, db = s - a, s - b
    se_a, se_b = da.std(ddof=1) / np.sqrt(n), db.std(ddof=1) / np.sqrt(n)
    upper = db.mean() + stats.t.ppf(0.975, n - 1) * se_b
    a_ok = da.mean() < -2 * se_a and (da < 0).sum() >= int(np.ceil(0.6 * n))
    b_ok = upper < 0.05 * b.mean()
    return {"Sim": s.mean(), "A2": a.mean(), "A2 + past errors": b.mean(),
            "Diff vs A2": da.mean(), "SE vs A2": se_a, "Better than A2": f"{int((da < 0).sum())}/{n}", "(a)": a_ok,
            "Diff vs A2+err": db.mean(), "SE vs A2+err": se_b, "95% upper": upper, "5% of baseline": 0.05 * b.mean(),
            "Better than A2+err": f"{int((db < 0).sum())}/{n}", "(b)": b_ok}


def coverage_rows(cars, gaps):
    rows = []
    pit_pos = mc.coverage_table({"Positions (randomised PIT)": cars["PIT"].to_numpy()}).iloc[0]
    for name, vals in (("Positions (randomised PIT)", {lv: pit_pos[f"{int(lv * 100)}%"] for lv in mc.LEVELS}),
                       ("Finish gaps (intervals)", {lv: gaps[f"In{int(lv * 100)}"].mean() for lv in mc.LEVELS}),
                       ("Positions, raw intervals (info only)", {lv: cars[f"Raw{int(lv * 100)}"].mean() for lv in mc.LEVELS})):
        row = {"Check": name}
        ok = True
        for lv, v in vals.items():
            row[f"{int(lv * 100)}%"] = f"{v:.3f}"
            ok &= abs(v - lv) <= MARGINS[lv]
        row["Rule"] = "-" if "info" in name else ("pass" if ok else "FAIL")
        rows.append(row)
    return pd.DataFrame(rows).set_index("Check")


# --- Report ---------------------------------------------------------------------------------

def fmt_cov(name, v):
    """Continuous components: within ±8/±6/±4 points at 50/80/95%. Counts (per race or race-cut):
    80% within ±10 points, the rule fixed for them."""
    t = mc.coverage_table({name: v}).iloc[0]
    if "per race" in name:
        ok, rule = abs(t["80%"] - 0.8) <= COUNT_PIT_TOL, "80% ±10"
    else:
        ok, rule = all(abs(t[f"{int(lv * 100)}%"] - lv) <= MARGINS[lv] for lv in mc.LEVELS), "±8/±6/±4"
    return {"Check": name, "N": int(t["N"]), **{f"{int(lv * 100)}%": f"{t[f'{int(lv * 100)}%']:.3f}" for lv in mc.LEVELS},
            "Rule": rule, "Result": "pass" if ok else "FAIL (flagged)"}


def checks_report(chk):
    drv, rce, fits = chk["drivers"], chk["races"], chk["fits"]
    lines = ["## Component checks (leave one race out, each on its own)", ""]
    rows = [fmt_cov(k, v) for k, v in chk["pits"].items()]
    lines += ["Coverage of the central 50/80/95% of each component's held-out distribution "
              "(randomised PIT for counts):", "", pc.plain(pd.DataFrame(rows).set_index("Check")), ""]
    ns = chk["noise_sd"]
    lines += [f"- **Lap noise:** pooled SD {chk['pool_sd']:.3f}s; held-out race SD / pool SD median "
              f"{(ns.HeldSD / ns.PoolSD).median():.2f} (range {(ns.HeldSD / ns.PoolSD).min():.2f}-"
              f"{(ns.HeldSD / ns.PoolSD).max():.2f}). No per-race scaling, so races noisier than the pool get "
              "intervals that are too narrow, and quieter ones too wide."]
    for frac in ev.CUTS:
        d = drv[drv.Cut == frac]
        f = fits[fits.Cut == frac]
        q = (d["d"] ** 2 - d["w_post"]) / (1 - 1 / d["k"])
        lines.append(
            f"- **Driver pace, {int(frac * 100)}% cut** ({len(d)} driver-cuts): SD of the simple post-cut shift "
            f"(mean residual minus the race-cut mean) {d.SimpleShift.std():.3f}s; SD of d (with the shared slope) "
            f"{d.d.std():.3f}s. Mean d² {np.mean(d.d ** 2):.4f} = post-cut noise w_post {d.w_post.mean():.4f} "
            f"+ (1 - 1/k)(τ² + v_pre): v_pre {d.v_pre.mean():.4f}, τ² {max(q.mean() - d.v_pre.mean(), 0):.4f} "
            f"(τ {np.sqrt(max(q.mean() - d.v_pre.mean(), 0)):.3f}s; per fold {f.tau.min():.3f}-{f.tau.max():.3f}s). "
            f"Pre-cut error v_pre / (σ²/n) median {(d.v_pre / d.iid_pre).median():.2f} "
            f"(IQR {(d.v_pre / d.iid_pre).quantile(0.25):.2f}-{(d.v_pre / d.iid_pre).quantile(0.75):.2f}): "
            "the iid σ²/n understates it.")
    for frac in ev.CUTS:
        r = rce[rce.Cut == frac]
        f = fits[fits.Cut == frac]
        lines.append(f"- **Race slope, {int(frac * 100)}% cut:** mean δ̂ {r.delta.mean():+.4f} s/lap per lap, mean δ̂² "
                     f"{np.mean(r.delta ** 2):.6f}, of which noise {r.v_delta_noise.mean():.6f}; slope SD "
                     f"{np.sqrt(max(np.mean(r.delta ** 2) - r.v_delta_noise.mean(), 0)):.4f} "
                     f"(per fold {f.slope_sd.min():.4f}-{f.slope_sd.max():.4f}).")
    drv = drv.copy()
    tau2 = {(r.RaceId, r.Cut): r.tau ** 2 for r in fits.itertuples()}
    drv["Model"] = [tau2[(a, b)] for a, b in zip(drv.RaceId, drv.Cut)] + drv["v_pre"]
    drv["Observed"] = (drv["d"] ** 2 - drv["w_post"]) / (1 - 1 / drv["k"])
    drv["Tercile"] = pd.qcut(drv["n_pre"], 3, labels=["fewest", "middle", "most"])
    terc = drv.groupby("Tercile", observed=True).agg(PreLaps=("n_pre", "median"), Observed=("Observed", "mean"),
                                                     Model=("Model", "mean"), v_pre=("v_pre", "mean"),
                                                     iid=("iid_pre", "mean"))
    lines += ["", "n-dependence of the shift variance, by terciles of pre-cut usable laps (observed = "
              "(d² - w_post)/(1 - 1/k); model = LORO τ² + v_pre):", "", pc.plain(terc.round(4).reset_index()), ""]
    p = chk["passing"]
    lines += [f"- **Passing on the actual held-out episodes:** {int(p.Episodes.sum())} episodes, {int(p.Actual.sum())} "
              f"actual passes; expected with random passing Σ(1 - Π(1 - p)) = {p.Expected.sum():.0f} "
              f"({p.Expected.sum() / p.Actual.sum() - 1:+.1%}; biased low, as episodes end at a pass). Σp over all following laps = {p.SumP.sum():.0f} "
              f"(p = 0 without an expected advantage). {int(p.ActualNoAdvantage.sum())} actual passes had no expected "
              "advantage, so p = 0 can't produce them: that's the known gap."]
    rt = chk["retire"]
    hz = pd.Series(chk["hazards"])
    lines += [f"- **Retirements:** hazard {hz.median() * 1000:.2f} per 1,000 car-laps (folds {hz.min() * 1000:.2f}-"
              f"{hz.max() * 1000:.2f}); expected after the cut {rt.Expected.sum():.1f} vs actual {rt.Actual.sum()} "
              f"over {len(rt)} race-cuts.", ""]
    return lines


def plot_pit(cars, gaps, passing_pit):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, blue = "#191919", "#666666", "#257de0"
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    for ax, values, title in ((axes[0], cars["PIT"], f"Finishing position, randomised PIT (n={len(cars)})"),
                              (axes[1], gaps["PIT"], f"Finish gap, PIT (n={int(gaps['PIT'].notna().sum())})")):
        ax.hist(values.dropna(), bins=10, range=(0, 1), density=True, color=blue, edgecolor="white", linewidth=2)
        ax.axhline(1.0, color=muted, linestyle="--", linewidth=1)
        ax.set_title(title, fontsize=10, color=ink)
        ax.set_xlabel("PIT value", color=muted)
        ax.tick_params(colors=muted, labelsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#cccccc")
    axes[0].set_ylabel("Density", color=muted)
    fig.suptitle("Stage B hindsight mode, 31 training races x 2 cuts (dashed line = calibrated)", fontsize=10, color=ink)
    fig.tight_layout()
    fig.savefig(FIGURE, dpi=130)
    plt.close(fig)


def decile_table(cars, gaps):
    bins = np.linspace(0, 1, 11)
    return pd.DataFrame({"PIT bin": [f"{a:.1f}-{b:.1f}" for a, b in zip(bins, bins[1:])],
                         "Positions": np.histogram(cars["PIT"], bins)[0],
                         "Finish gaps": np.histogram(gaps["PIT"].dropna(), bins)[0]}).set_index("PIT bin")


def report(chk, out, title="Phase 2 stage B: Monte Carlo, hindsight mode", check_lines=None):
    records, gate, mode = out["records"], out["gate"], out["mode"]
    cars, gaps = score(records)
    lines = [f"# {title}", "",
             f"31 dry training races, cuts at 25% and 50%, {RUNS} runs per race and cut, everything fitted without "
             "the replayed race. Rules in notes/decisions.md (2026-12-23) and notes/phase2_stage_b.md, fixed before "
             "running. With every random component off, the simulator reproduced the A2 fix replay on all 62 "
             "race-cuts (to 1e-9 s, asserted in the run).", ""]
    lines += check_lines if check_lines is not None else checks_report(chk)
    pas = chk["passing"]
    gate_from_first = out.get("gate_from_first", False)
    lines += ["## Passing gate (pass counts only, decided before scoring)", "",
              f"- (a) actual episodes: expected {gate['episodes_expected']:.0f} vs actual {gate['episodes_actual']} "
              f"({gate['a_err']:+.1%}; limit ±15%).",
              f"- (b) full simulated races: mean {gate['sim_mean_total']:.0f} passes per set of 62 race-cuts vs "
              f"{gate['actual_total']} actual after the cut ({gate['b_err']:+.1%}; limit ±15%); randomised-PIT 80% "
              f"coverage of per-race-cut counts {gate['cov80']:.3f} (limit 0.70-0.90).",
              "- Correction (2026-12-23): (a) is biased low, because an episode ends when a pass happens; even an exact "
              f"pass model would score about {pas['Expected'].sum() / pas['SumP'].sum():.2f} of the unbiased "
              f"Σp ({pas['SumP'].sum():.0f} vs {pas['Actual'].sum()} actual, "
              f"{pas['SumP'].sum() / pas['Actual'].sum() - 1:+.0%}; this table's own checks). The gate still fails on "
              "(b)'s count coverage, so the decision doesn't change.",
              *(["- The gate was decided once, on the first stage B run on the original table (numbers above); it "
                 "isn't re-decided."] if gate_from_first else []),
              f"- **Gate: {'pass' if gate['ok'] else 'FAIL'}.** Scored run uses "
              f"{'random passing' if mode == 'random' else 'the deterministic cumulative rule (flagged)'}.", ""]
    if "gate_det" in out:
        g = out["gate_det"]
        lines += [f"For reference, the deterministic rule in the full race: {g['sim_mean_total']:.0f} vs "
                  f"{g['actual_total']} ({g['b_err']:+.1%}).", ""]
    rt = pd.DataFrame([{"Sim": r["Retired"].mean(), "Actual": r["ActualRetired"]} for r in records])
    lines += [f"Retirements in the scored run: mean {rt.Sim.sum():.1f} per set of race-cuts vs {rt.Actual.sum()} actual.", ""]

    cov = coverage_rows(cars, gaps)
    pos = rule_two(cars, "RPS", "RPS_A2", "RPS_Base")
    gap = rule_two(gaps, "CRPS", "CRPS_A2", "CRPS_Base")
    ok = (cov.loc["Positions (randomised PIT)", "Rule"] == "pass" and cov.loc["Finish gaps (intervals)", "Rule"] == "pass"
          and pos["(a)"] and pos["(b)"] and gap["(a)"] and gap["(b)"])
    lines += ["## Rule 1: coverage (pooled over cars, races and cuts)", "",
              f"{len(cars)} car-cuts for positions, {len(gaps)} lead-lap car-cuts for gaps. Margins ±8/±6/±4 points.", "",
              pc.plain(cov), "",
              "## Rule 2: scores (per race, mean of the two cuts; lower is better)", ""]
    tab = pd.DataFrame({"Positions (RPS)": pos, "Finish gaps (CRPS, s)": gap}).T
    for c in tab.columns:
        tab[c] = [("pass" if v else "FAIL") if isinstance(v, (bool, np.bool_)) else (f"{v:.4f}" if isinstance(v, float) else v)
                  for v in tab[c]]
    lines += [pc.plain(tab.T), "", f"**Stage B: {'PASS' if ok else 'FAIL'}.**", "",
              "## PIT histograms", "", f"![PIT histograms](figures/{FIGURE.name})", "",
              "Counts per decile (flat = calibrated; a U shape means intervals too narrow, a hump too wide):", "",
              pc.plain(decile_table(cars, gaps)), ""]
    plot_pit(cars, gaps, gate["pit"])

    by_cut = []
    for frac in ev.CUTS:
        c, g = cars[cars.Cut == frac], gaps[gaps.Cut == frac]
        by_cut.append({"Cut": frac, **{f"Pos PIT {int(l * 100)}%": f"{((c.PIT >= (1 - l) / 2) & (c.PIT <= (1 + l) / 2)).mean():.3f}" for l in mc.LEVELS},
                       **{f"Gap {int(l * 100)}%": f"{g[f'In{int(l * 100)}'].mean():.3f}" for l in mc.LEVELS},
                       "RPS": f"{c.RPS.mean():.4f}", "CRPS": f"{g.CRPS.mean():.2f}"})
    lines += ["By cut:", "", pc.plain(pd.DataFrame(by_cut).set_index("Cut")), ""]

    if "SD" in records[0]:
        sd = pd.DataFrame({name: {"Position SD (places)": np.mean([r["SD"][name][0] for r in records]),
                                  "Finish gap SD (s)": np.nanmean([r["SD"][name][1] for r in records])}
                           for name in ("all",) + mc.COMPONENTS}).T
        sd.index = ["all on"] + [f"{n} alone" for n in mc.COMPONENTS]
        lines += ["## Which component adds the most spread (explanation only)", "",
                  "Mean over cars of the predictive SD, each component switched on alone (same seeds):", "",
                  pc.plain(sd.round(3).rename_axis("Components")), ""]

    shift = np.concatenate([np.nanmedian(r["Gap"].astype(float), axis=0) - r["A2Gap"] for r in records if len(r["Lead"])])
    ref = [np.nanmean(r["Gap"][:, int(np.argmin(r["A2Gap"]))].astype(float) == 0) for r in records if len(r["Lead"])]
    err = gaps["A2Gap"] - gaps["Gap"]
    lines += ["## Where simulated gaps sit against A2 (explanation only)", "",
              f"- A2's own gap errors are centred: median {err.median():+.2f}s (mean {err.mean():+.2f}s), over-predicted for "
              f"{(err > 0).mean():.0%} of cars.",
              f"- The simulation moves gaps up: simulated median gap minus A2 gap, median {np.median(shift):+.2f}s "
              f"(mean {shift.mean():+.2f}s), positive for {(shift > 0).mean():.0%} of cars. Mean gap PIT "
              f"{gaps['PIT'].mean():.3f} (0.5 = centred); {(gaps['PIT'] < 0.5).mean():.0%} of actual gaps fall below the "
              "simulated median.",
              f"- Each run measures gaps to its own first finisher, the car that got luckiest in that run: A2's leader is "
              f"that car in {np.median(ref):.0%} of runs (median over race-cuts). Random pace measured against the "
              "luckiest finisher pushes simulated gaps up.",
              "- The A2-plus-past-errors baseline takes A2's errors as they are, so it carries no such shift.", ""]
    if SHIFT_DIAG.exists():
        lines += ["Gap shift by component in the first stage B version (each on alone, all 31 races, 1,000 runs, the "
                  "scored seeds; sim gap minus A2 gap). It comes from the pace shift and lap noise, not from slow "
                  "stops:", "", pc.plain(shift_table(pd.read_parquet(SHIFT_DIAG)).round(3).rename_axis("Component")), ""]

    race = (cars.groupby(["RaceId", "Track"]).agg(RPS=("RPS", "mean"), PosPIT_out80=("PIT", lambda v: ((v < 0.1) | (v > 0.9)).mean()))
            .join(gaps.groupby(["RaceId", "Track"]).agg(CRPS=("CRPS", "mean"), CRPS_A2=("CRPS_A2", "mean"),
                                                          GapOut80=("In80", lambda v: 1 - v.mean()))))
    race = race.sort_values("CRPS", ascending=False)
    lines += ["## Worst races (by finish-gap CRPS)", "", pc.plain(race.head(8).round(3).reset_index()), ""]
    for rid in race.index.get_level_values("RaceId")[:5]:
        g = gaps[(gaps.RaceId == rid) & ~gaps.In95].copy()
        g["Err"] = g["Gap"] - g["A2Gap"]
        worst = g.sort_values("Err", key=abs, ascending=False).head(4)
        lines.append(f"- {rid}: outside the 95% gap interval: " + (", ".join(
            f"{r.Driver} (cut {int(r.Cut * 100)}%: actual {r.Gap:.1f}s, A2 {r.A2Gap:.1f}s, sim SD {r.GapSD:.1f}s)"
            for r in worst.itertuples()) or "none"))
    return "\n".join(lines) + "\n", ok, cars, gaps


# --- Stage B fix: offset shrinkage and race-level pit loss ----------------------------------

FIX_CHECKS = DATA / "phase2_stage_b_fix_checks.pkl"
FIX_RUN = DATA / "phase2_stage_b_fix_run.pkl"
FIX_REPORT = REPO_ROOT / "notes" / "phase2_stage_b_fix_result.md"
SHIFT_DIAG = DATA / "phase2_stage_b_shift_diagnostic.parquet"
NO_PASSING = tuple(c for c in mc.COMPONENTS if c != "passing")


def fix_inputs(table, chk, loaded=None, only=None):
    """Per training race-cut (its own fold): every car's pre-cut offset (centred over the cars at
    the cut), v_pre, and s2_j = variance of the offsets minus mean v_pre. Per race: the error in
    its median green pit loss against the fold's track median, and stop losses centred on the
    race median."""
    folds, timelines, periods = loaded or load_folds(table)
    offs, s2, pit_err, pit_res = [], [], [], []
    for race in sorted(folds) if only is None else only:
        f = folds[race]
        held = table[table["RaceId"] == race]
        for frac in ev.CUTS:
            cut = ev.cut_lap(int(held["TotalLaps"].iloc[0]), frac)
            inp = rp.replay_inputs(held, cut, f["model"], f["comps"], timelines[race], "model", True, "costed",
                                   f["traffic"], vsc_of(periods, race))
            o = mc.cut_offsets(inp, f["model"], cut)
            des = chk["designs"][(race, frac)]
            v = pd.Series(des["v_pre"], index=des["drivers"])
            o = o.reindex(v.index)
            oc = o - o.mean()
            s2.append({"RaceId": race, "Cut": frac, "VarOffsets": float(oc.var(ddof=1)), "MeanVpre": float(v.mean()),
                       "s2": float(oc.var(ddof=1) - v.mean())})
            offs += [{"RaceId": race, "Cut": frac, "DriverNumber": c, "Offset": float(oc[c]), "v_pre_all": float(v[c])}
                     for c in v.index]
        g = f["green"]
        pred = f["comps"].track_loss.get(held["Track"].iloc[0], f["comps"].pooled_loss)
        if len(g):
            pit_err.append({"RaceId": race, "Track": held["Track"].iloc[0], "Stops": len(g),
                            "MedianLoss": float(g["Loss"].median()), "Predicted": pred, "Error": float(g["Loss"].median() - pred)})
            pit_res.append(pd.DataFrame({"RaceId": race, "Loss": g["Loss"].to_numpy(),
                                         "Resid": (g["Loss"] - g["Loss"].median()).to_numpy(), "Pred": pred}))
        print(race, "fix inputs", flush=True)
    return pd.DataFrame(offs), pd.DataFrame(s2), pd.DataFrame(pit_err), pd.concat(pit_res, ignore_index=True)


def s2_for(s2, race, frac):
    r = s2[(s2["RaceId"] != race) & (s2["Cut"] == frac)]
    return max(float(r["s2"].mean()), 1e-6)


def shrunk_rows(drv, offs, s2):
    """Driver rows with the shrunk expected shift m (centred over the kept drivers, like d),
    each race's lambda from its own fold's s2."""
    d = drv.merge(offs, on=["RaceId", "Cut", "DriverNumber"], how="left")
    own = {(r, c): s2_for(s2, r, c) for r, c in d[["RaceId", "Cut"]].drop_duplicates().itertuples(index=False)}
    d["s2"] = [own[(r, c)] for r, c in zip(d["RaceId"], d["Cut"])]
    d["lam"] = d["s2"] / (d["s2"] + d["v_pre"])
    d["m"] = -(1 - d["lam"]) * d["Offset"]
    grp = d.groupby(["RaceId", "Cut"])
    d["m_c"] = d["m"] - grp["m"].transform("mean")
    d["o_c"] = d["Offset"] - grp["Offset"].transform("mean")
    return d


def tau2_fix(d, race, frac):
    r = d[(d["RaceId"] != race) & (d["Cut"] == frac)]
    q = ((r["d"] - r["m_c"]) ** 2 - r["w_post"]) / (1 - 1 / r["k"]) - r["lam"] * r["v_pre"]
    return max(float(q.mean()), 0.0)


def fix_spread(folds, chk, fx, race, frac):
    d, s2, pit_err, pit_res = fx["rows"], fx["s2"], fx["pit_err"], fx["pit_res"]
    _, slope_var = variances(chk["drivers"], chk["races"], race, frac)
    return mc.Spread(pool=pool_for(folds, race), tau2=tau2_fix(d, race, frac), slope_var=slope_var,
                     pit_resid=pit_res.loc[pit_res["RaceId"] != race, "Resid"].to_numpy(),
                     pit_race=pit_err.loc[pit_err["RaceId"] != race, "Error"].to_numpy(),
                     hazard=hazard_for(folds, race), s2=s2_for(s2, race, frac), on=NO_PASSING)


def fix_checks(table):
    chk = pickle.loads(CHECKS.read_bytes())
    folds, timelines, periods = load_folds(table)
    offs, s2, pit_err, pit_res = fix_inputs(table, chk)
    rows = shrunk_rows(chk["drivers"], offs, s2)
    rng = np.random.default_rng(2027)
    pits = {"Pace: driver effect d (shrunk)": [], "Pit loss (race + stop draws)": [], "Pit loss (first version)": []}
    per_fold = []
    for race in sorted(folds):
        for frac in ev.CUTS:
            des = chk["designs"][(race, frac)]
            tau2 = tau2_fix(rows, race, frac)
            s2r = s2_for(s2, race, frac)
            _, slope_var = variances(chk["drivers"], chk["races"], race, frac)
            o = offs[(offs.RaceId == race) & (offs.Cut == frac)].set_index("DriverNumber")["Offset"].reindex(des["drivers"]).to_numpy()
            mean, var = mc.shift_moments(o, des["v_pre"], tau2, s2r)
            G = len(des["drivers"])
            shift = mean + rng.normal(size=(NOISE_DRAWS, G)) * np.sqrt(var)
            delta = rng.normal(size=NOISE_DRAWS) * np.sqrt(slope_var)
            e = (shift[:, des["codes"]] + delta[:, None] * des["age"][None, :]
                 + mc.layout_noise(pool_for(folds, race), des["layout"], NOISE_DRAWS, rng)[:, des["slot"]])
            d_sim, _ = mc.post_cut_fit(e, des["codes"], des["age"])
            for g in range(G):
                if not np.isnan(des["d"][g]):
                    pits["Pace: driver effect d (shrunk)"].append(mc.quantile_pit(d_sim[:, g], des["d"][g]))
            per_fold.append({"RaceId": race, "Cut": frac, "tau": np.sqrt(tau2), "s2": s2r})
        held_err = pit_res[pit_res.RaceId == race]
        if len(held_err):
            err_pool = pit_err.loc[pit_err.RaceId != race, "Error"].to_numpy()
            res_pool = pit_res.loc[pit_res.RaceId != race, "Resid"].to_numpy()
            total = rng.choice(err_pool, 20000) + rng.choice(res_pool, 20000)
            y = (held_err["Loss"] - held_err["Pred"]).to_numpy()
            pits["Pit loss (race + stop draws)"] += [mc.quantile_pit(total, v) for v in y]
            old = np.sort(pit_pool(folds, race))
            pits["Pit loss (first version)"] += list(np.searchsorted(old, y) / len(old))
        print(race, "fix checked", flush=True)
    out = {"offs": offs, "s2": s2, "pit_err": pit_err, "pit_res": pit_res, "rows": rows,
           "pits": {k: np.array(v) for k, v in pits.items()}, "per_fold": pd.DataFrame(per_fold)}
    FIX_CHECKS.write_bytes(pickle.dumps(out))
    return out


def fix_check_lines(fx):
    d, s2, pe, pf = fx["rows"], fx["s2"], fx["pit_err"], fx["per_fold"]
    lines = ["## Fix component checks (leave one race out, before scoring)", "",
             pc.plain(pd.DataFrame([fmt_cov(k, v) for k, v in fx["pits"].items()]).set_index("Check")), ""]
    for frac in ev.CUTS:
        r = d[(d.Cut == frac) & d.d.notna()]
        slope = float((r.d * r.o_c).sum() / (r.o_c ** 2).sum())
        expected = float((-(1 - r.lam) * r.o_c ** 2).sum() / (r.o_c ** 2).sum())
        gain = ((r.d - r.m_c) ** 2 - r.d ** 2).groupby(r.RaceId).mean()
        sc = s2[s2.Cut == frac]
        f = pf[pf.Cut == frac]
        lines.append(
            f"- **Shrinkage, {int(frac * 100)}% cut:** SD of pre-cut offsets {np.sqrt(sc.VarOffsets.mean()):.3f}s, mean "
            f"v_pre {sc.MeanVpre.mean():.4f}, so between-driver variance s² {sc.s2.mean():.4f} (per fold "
            f"{f.s2.min():.4f}-{f.s2.max():.4f}); λ median {r.lam.median():.2f} (range {r.lam.min():.2f}-{r.lam.max():.2f}). "
            f"Post-cut shift d regressed on the centred pre-cut offset: slope {slope:+.3f}, against {expected:+.3f} expected "
            f"from estimation error alone. Held-out MSE change from shrinking: {gain.mean():+.4f} (SE "
            f"{gain.std(ddof=1) / np.sqrt(len(gain)):.4f}), better in {int((gain < 0).sum())}/{len(gain)} races. Refitted "
            f"τ around the shrunk mean: {f.tau.median():.3f}s (folds {f.tau.min():.3f}-{f.tau.max():.3f}).")
    lines.append(f"- **Race-level pit loss:** errors in each race's median green-stop loss against the fold's track "
                 f"median, {len(pe)} races: SD {pe.Error.std():.2f}s, mean {pe.Error.mean():+.2f}s. Stop residuals "
                 f"centred within each race: SD {fx['pit_res'].Resid.std():.2f}s.")
    return lines + [""]


def fix_main(table, report_only=False):
    chk = pickle.loads(CHECKS.read_bytes())
    fx = pickle.loads(FIX_CHECKS.read_bytes())
    folds, _, _ = load_folds(table)
    first = pickle.loads(FIRST_RUN.read_bytes())
    if report_only:
        out = pickle.loads(FIX_RUN.read_bytes())
    else:
        records = run(table, chk, NO_PASSING, attribution=False,
                      make_spread=lambda race, frac: fix_spread(folds, chk, fx, race, frac))
        out = {"records": records, "gate": first["gate"], "mode": "deterministic"}
        FIX_RUN.write_bytes(pickle.dumps(out))
    out = {**out, "gate_from_first": True}
    global FIGURE
    FIGURE = REPO_ROOT / "notes" / "figures" / "phase2_stage_b_fix_pit.png"
    text, ok, cars, gaps = report(chk, out, "Phase 2 stage B fix: offset shrinkage and race-level pit loss",
                                  check_lines=fix_check_lines(fx))
    FIX_REPORT.write_text(text, encoding="utf-8")
    print(text)


def shift_diagnostic(table):
    """First stage B version: each component on alone (passing deterministic), 1,000 runs, the
    scored run's seeds: how far it moves the simulated gaps from A2's."""
    chk = pickle.loads(CHECKS.read_bytes())
    folds, timelines, periods = load_folds(table)
    rows = []
    for race in sorted(folds):
        f = folds[race]
        held = table[table["RaceId"] == race]
        tl, vsc = timelines[race], vsc_of(periods, race)
        for ci, frac in enumerate(ev.CUTS):
            cut = ev.cut_lap(int(held["TotalLaps"].iloc[0]), frac)
            seed = [race, ci]
            spread = spread_for(folds, chk["drivers"], chk["races"], race, frac, NO_PASSING)
            prep = mc.prepare(held, cut, f["model"], f["comps"], tl, f["traffic"], vsc, spread, seed=seed)
            zero = mc.simulate(prep, f["comps"], f["traffic"], mc.ZERO, 1, seed=seed)
            lead_act = rp.actual_state(held, f["results"], cut, tl)["finish"]["LeadLap"]
            cars = prep["cars"]
            lead = [c for c in lead_act.index if c in cars and np.isfinite(zero["final"][0, cars.index(c)])]
            if not lead:
                continue
            lcols = np.array([cars.index(c) for c in lead])
            a2 = mc.gaps(zero, lcols)[0]
            for name in ("all",) + NO_PASSING:
                sp = spread if name == "all" else spread.only(name)
                g = mc.gaps(mc.simulate(prep, f["comps"], f["traffic"], sp, RUNS, seed=seed), lcols)
                rows += [{"RaceId": race, "Cut": frac, "Component": name, "Car": c,
                          "MeanShift": float(np.nanmean(g[:, j]) - a2[j]),
                          "MedianShift": float(np.nanmedian(g[:, j]) - a2[j])} for j, c in enumerate(lead)]
        print(race, "shift diagnostic", flush=True)
    out = pd.DataFrame(rows)
    out.to_parquet(SHIFT_DIAG)
    return out


def shift_table(diag):
    t = diag.groupby("Component").agg(MeanShift=("MeanShift", "mean"), MedianShift=("MedianShift", "median"),
                                      ShareUp=("MedianShift", lambda v: (v > 0).mean()), Cars=("Car", "size"))
    return t.reindex(["all"] + list(NO_PASSING))



def main() -> None:
    table = load_lap_table("train")
    if "--fix-checks" in sys.argv:
        print("\n".join(fix_check_lines(fix_checks(table))))
        return
    if "--fix" in sys.argv or "--fix-report" in sys.argv:
        fix_main(table, report_only="--fix-report" in sys.argv)
        return
    if "--shift-diagnostic" in sys.argv:
        print(pc.plain(shift_table(shift_diagnostic(table)).round(3)))
        return
    if "--checks" in sys.argv:
        chk = checks(table)
        print("\n".join(checks_report(chk)))
        return
    chk = pickle.loads(CHECKS.read_bytes())
    if "--report" in sys.argv:
        out = pickle.loads(RUN.read_bytes())
    else:
        p = chk["passing"]
        a_fails = abs(p["Expected"].sum() / p["Actual"].sum() - 1) > PASS_TOL
        # If (a) already fails the gate, the random-passing run only reports (b): no attribution.
        records = run(table, chk, mc.COMPONENTS, attribution=not a_fails)
        gate = passing_gate(chk, records)
        out = {"records": records, "gate": gate, "mode": "random"}
        print("passing gate:", {k: v for k, v in gate.items() if k != "pit"}, flush=True)
        if not gate["ok"]:
            det = run(table, chk, tuple(c for c in mc.COMPONENTS if c != "passing"), attribution=True)
            out = {"records": det, "gate": gate, "mode": "deterministic", "gate_det": passing_gate(chk, det)}
        RUN.write_bytes(pickle.dumps(out))
    text, ok, cars, gaps = report(chk, out)
    REPORT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
