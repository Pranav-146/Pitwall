"""Forecast mode, step 1: the stop model on its own. Rules in notes/phase2_forecast_step1.md,
committed before the model was fitted on real races.

--baselines: the baselines' next-stop error only; the model is not fitted. Nothing is saved.
--score:     the one scored run (30 dry training races, both cuts, leave one race out).
--report:    notes/phase2_forecast_step1_result.md from the saved run.
Training races only (corrected table, no Qatar 2023).
"""

import multiprocessing as mp
import os
import pickle
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # one thread per worker process

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import phase2_stage_b as sb  # noqa: E402

from pitwall import evaluation as ev  # noqa: E402
from pitwall import montecarlo as mc  # noqa: E402
from pitwall import stops as sp  # noqa: E402
from pitwall import strategy as sg  # noqa: E402
from pitwall.data import REPO_ROOT  # noqa: E402
from pitwall.laptable import load_lap_table  # noqa: E402
from pitwall.openf1 import load_race_control, load_stints, race_calendar  # noqa: E402

OUT = REPO_ROOT / "data" / "processed" / "phase2_forecast_step1.pkl"
REPORT = REPO_ROOT / "notes" / "phase2_forecast_step1_result.md"
RUNS = 1000
WORKERS = 8
MIN_RACES = 18  # of 30
MEXICO_2023 = 202319


def swapped_compounds(key: int) -> dict:
    """Compounds taken off under a red flag before a car's first full lap: OpenF1 stints with no
    laps, which the lap table doesn't show. They ended on lap 1, long before either cut."""
    st = load_stints(key)
    st = st[(st["lap_end"] < st["lap_start"]) & (st["lap_start"] <= 1)]
    return {int(c): set(g["compound"]) for c, g in st.groupby("driver_number")}


def load():
    table = load_lap_table("train")
    _, timelines, _ = sb.load_folds(table)
    races = {}
    for race in sorted(timelines):
        if race == sg.QATAR_2023:
            continue
        laps = table[table["RaceId"] == race]
        key = int(race_calendar(race // 100).set_index("Round").loc[race % 100, "SessionKey"])
        races[race] = {"laps": laps, "timeline": timelines[race], "swapped": swapped_compounds(key), "control": load_race_control(key)}
    return races, {r: sp.race_facts(x["laps"], x["timeline"], x["swapped"]) for r, x in races.items()}


def plain_median(facts, race) -> float:
    """The dropped baseline: the median green stop lap of the other races (same track, else pooled)."""
    g = pd.concat([facts[r]["stops"].assign(Track=facts[r]["track"], Total=facts[r]["total"]) for r in facts if r != race])
    g = g[g["Green"]]
    own = g[g["Track"] == facts[race]["track"]]
    pick = own if len(own) else g
    return float(round((pick["InLap"] / pick["Total"]).median() * facts[race]["total"]))


def predict(races, facts, model=True) -> tuple[pd.DataFrame, dict]:
    """One row per car running at each cut: the truth, every prediction and the PIT value. Races run
    in parallel; seeds are per race and cut, so the split doesn't change anything."""
    with mp.Pool(WORKERS) as pool:
        out = pool.starmap(predict_race, [(race, x, facts, model) for race, x in races.items()], chunksize=1)
    return pd.concat([d for d, _ in out], ignore_index=True), {f_race: f for f_race, (_, f) in zip(races, out)}


def predict_race(race, x, facts, model):
    rows = []
    f = sp.fit(facts, race, facts[race]["track"], model=model)
    for ci, frac in enumerate(ev.CUTS):
        cut = ev.cut_lap(facts[race]["total"], frac)
        state = sp.state_at_cut(x["laps"], cut, x["swapped"])
        now = sp.open_neutral(x["control"], x["laps"], cut)
        truth = facts[race]["truth"][frac].loc[state["cars"]].reset_index()
        lap_a, n_a = sp.fixed_rule(f, state, now)
        d = truth.assign(RaceId=race, Cut=frac, CutLap=cut, Total=state["total"], Out=now[0] if now else None, A=lap_a, StopsA=n_a,
                         B=sp.median_rule(f, state, frac), Plain=plain_median(facts, race), BaseAgain=f.again[frac])
        acts = sp.rp._stops(x["laps"])
        acts = acts[acts["InLap"] >= cut]
        d["Stops"] = d["Car"].map(acts.groupby("DriverNumber").size()).fillna(0).astype(int)
        under = acts[acts["InLap"].map(x["timeline"]).isin(["SC", "VSC"])]
        d["Neutral"] = d["Car"].map(under.groupby("DriverNumber").size()).fillna(0).astype(int)
        d["Finished"] = [sg.ran_to_the_end(x["laps"], c) for c in d["Car"]]
        d["RedAfter"] = any(x["timeline"].get(l) == "RED" for l in range(cut, state["total"] + 1))
        if model:
            sim = sp.forecast(f, state, RUNS, [race, ci, 1], now)
            nxt, total = sim["Next"], state["total"]
            u = np.random.default_rng([race, ci, 2]).random(len(d))
            d["Model"] = sp.median_next(nxt, total)
            d["Again"] = (nxt < total).mean(axis=0)
            d["PIT"] = [sp.pit_value(nxt[:, i], total, r, u[i]) for i, r in enumerate(d.itertuples())]
            d["SimStops"], d["SimNeutral"] = sim["Stops"].mean(axis=0), sim["Neutral"].mean(axis=0)
            d["SimNextNeutral"] = ((sim["Kind"] > 0) & (nxt < total)).mean(axis=0)
        rows.append(d)
    return pd.concat(rows, ignore_index=True), f


def per_race(d, value) -> pd.Series:
    """Mean over each race's scored cars, both cuts together."""
    return d.assign(V=value).groupby("RaceId")["V"].mean()


def compare(d, model, base) -> dict:
    a, b = per_race(d, model), per_race(d, base)
    diff = a - b
    n = len(diff)
    se = float(diff.std(ddof=1) / np.sqrt(n))
    wins, need = int((diff < 0).sum()), int(np.ceil(MIN_RACES / 30 * n))
    return {"model": float(a.mean()), "base": float(b.mean()), "diff": float(diff.mean()), "se": se, "wins": wins, "races": n,
            "pass": bool(diff.mean() < -2 * se and wins >= need)}


def judge(d) -> dict:
    g = d[d["Kind"] == "GREEN"]
    err = {k: (g[k] - g["Next"]).abs() for k in ("Model", "A", "B")}
    seen = d[d["CutOff"].isna()]
    y = seen["Next"].notna().astype(float)
    pit = d["PIT"].to_numpy()
    cov = {lv: float(((pit >= (1 - lv) / 2) & (pit <= (1 + lv) / 2)).mean()) for lv in mc.LEVELS}
    ok = {lv: abs(cov[lv] - lv) <= sb.MARGINS[lv] for lv in cov}
    out = {"A": compare(g, err["Model"], err["A"]), "B": compare(g, err["Model"], err["B"]),
           "again": compare(seen, (seen["Again"] - y) ** 2, (seen["BaseAgain"] - y) ** 2), "cov": cov, "cov_ok": ok,
           "n": {"green": len(g), "seen": len(seen), "all": len(d), "cut off": int(d["CutOff"].notna().sum())}}
    out["pass"] = out["A"]["pass"] and out["B"]["pass"] and out["again"]["pass"] and all(ok.values())
    return out


def line(name, r, unit=""):
    return (f"| {name} | {r['model']:.4g}{unit} | {r['base']:.4g}{unit} | {r['diff']:+.4f} | {r['se']:.4f} | {r['wins']}/{r['races']} | "
            f"{'pass' if r['pass'] else 'FAIL'} |")


def tables(d) -> list[str]:
    j = judge(d)
    lines = ["| Check | Model | Baseline | Difference | SE | Better in | Rule |", "|---|---|---|---|---|---|---|",
             line("Next stop, MAE in laps, against A (fixed rule)", j["A"]), line("Next stop, MAE in laps, against B (median next stop)", j["B"]),
             line("Stops again, Brier, against the other races' share", j["again"]), "",
             "| Next-stop coverage (randomised PIT) | 50% | 80% | 95% | Rule |", "|---|---|---|---|---|",
             f"| {j['n']['all']} car-cuts | " + " | ".join(f"{j['cov'][lv]:.3f}{'' if j['cov_ok'][lv] else ' (FAIL)'}" for lv in mc.LEVELS)
             + f" | ±8/±6/±4: {'pass' if all(j['cov_ok'].values()) else 'FAIL'} |", "",
             f"Scored: {j['n']['green']} green next stops, {j['n']['seen']} cars for \"stops again\", {j['n']['all']} for coverage "
             f"({j['n']['cut off']} cut off by a retirement or red flag).", ""]
    return lines


def report():
    res = pickle.loads(OUT.read_bytes())
    d, fits = res["rows"], res["fits"]
    j = judge(d)
    lines = ["# Forecast mode, step 1 result: the stop model on its own", "",
             f"30 dry training races (no Qatar 2023), cuts at 25% and 50%, {RUNS} runs, everything fitted without the race being "
             "forecast. Rules in notes/phase2_forecast_step1.md, committed before the model was fitted. Scored once.", "",
             f"**Step 1: {'PASS' if j['pass'] else 'FAIL'}.**", "", "## The rule", "", *tables(d), "## Information only", ""]
    for f, g in d.groupby("Cut"):
        lines += [f"### Cut {int(f * 100)}% on its own", "", *tables(g)]
    lines += ["### Without Mexico 2023", "", *tables(d[d["RaceId"] != MEXICO_2023])]
    lines += ["### Coverage without the cars that were cut off", "", "| 50% | 80% | 95% |", "|---|---|---|"]
    s = d[d["CutOff"].isna()]
    lines += ["| " + " | ".join(f"{((s.PIT >= (1 - lv) / 2) & (s.PIT <= (1 + lv) / 2)).mean():.3f}" for lv in mc.LEVELS) + " |", ""]
    lines += ["### PIT histogram (share in each tenth; 0.100 is ideal)", "",
              "| Cut | " + " | ".join(f"{i / 10:.1f}" for i in range(10)) + " |", "|" + "---|" * 11]
    for f, g in d.groupby("Cut"):
        lines.append(f"| {int(f * 100)}% | " + " | ".join(f"{v:.3f}" for v in np.histogram(g.PIT, 10, (0, 1))[0] / len(g)) + " |")
    lines += ["", "### Stops after the cut", "", "Cars that ran to the end, in races with no red flag after the cut.", "",
              "| Cut | Cars | Stops per car: actual | model | fixed rule (A) | Stops under SC/VSC: actual | model |", "|---|---|---|---|---|---|---|"]
    for f, g in d[d["Finished"] & ~d["RedAfter"]].groupby("Cut"):
        lines.append(f"| {int(f * 100)}% | {len(g)} | {g.Stops.mean():.2f} | {g.SimStops.mean():.2f} | {g.StopsA.mean():.2f} | "
                     f"{g.Neutral.sum() / g.Stops.sum():.1%} | {g.SimNeutral.sum() / g.SimStops.sum():.1%} |")
    lines += ["", "### Cars that stop again", "", "| Cut | Actual share | Model | Fixed rule (A) |", "|---|---|---|---|"]
    for f, g in s.groupby("Cut"):
        lines.append(f"| {int(f * 100)}% | {g.Next.notna().mean():.3f} | {g.Again.mean():.3f} | {(g.StopsA > 0).mean():.3f} |")
    beta = np.array([f.beta for f in fits.values()])
    lines += ["", "### Fitted model (over the 30 fits, standardised inputs)", "", "| Input | Mean coefficient | Range |", "|---|---|---|"]
    lines += [f"| {n} | {beta[:, i].mean():+.2f} | {beta[:, i].min():+.2f} to {beta[:, i].max():+.2f} |"
              for i, n in enumerate(("intercept", *sp.FEATURES))]
    lines += ["", "### Per race (MAE in laps, both cuts)", "", "| Race | Track | Model | A | B |", "|---|---|---|---|---|"]
    g = d[d["Kind"] == "GREEN"]
    e = pd.DataFrame({k: per_race(g, (g[k] - g["Next"]).abs()) for k in ("Model", "A", "B")})
    lines += [f"| {r} | {fits[r].track} | {v.Model:.1f} | {v.A:.1f} | {v.B:.1f} |" for r, v in e.iterrows()]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def baselines():
    races, facts = load()
    d, fits = predict(races, facts, model=False)
    g = d[d["Kind"] == "GREEN"]
    print("car-cuts", d.groupby("Cut").size().to_dict(), "no further stop", d[d["Next"].isna()].groupby("Cut").size().to_dict(),
          "cut off", d.groupby(["Cut", "CutOff"]).size().to_dict())
    print("green next stops", g.groupby("Cut").size().to_dict())
    for k in ("Plain", "A", "B"):
        e = (g[k] - g["Next"]).abs()
        print(f"{k}: MAE by race {per_race(g, e).mean():.2f}; by cut",
              e.groupby([g["Cut"], g["RaceId"]]).mean().groupby("Cut").mean().round(2).to_dict())
    raw = g["Plain"] < g["CutLap"]
    print("plain median already before the cut:", raw.groupby(g["Cut"]).mean().round(3).to_dict())
    seen = d[d["CutOff"].isna()]
    y = seen["Next"].notna().astype(float)
    print("stops again: actual", y.groupby(seen["Cut"]).mean().round(3).to_dict(), "A", (seen["StopsA"] > 0).groupby(seen["Cut"]).mean().round(3).to_dict(),
          "baseline Brier", round(per_race(seen, (seen["BaseAgain"] - y) ** 2).mean(), 4))
    print("k", sorted({f.k for f in fits.values()}), "longest", round(np.mean([f.longest for f in fits.values()]), 3),
          "typical", pd.DataFrame([f.typical for f in fits.values()]).mean().round(3).to_dict(),
          "SC/VSC start", pd.DataFrame([f.start for f in fits.values()]).mean().round(4).to_dict())
    print("SC/VSC out at the cut", d.dropna(subset=["Out"]).groupby(["RaceId", "Cut"])["Out"].first().to_dict())
    print("needs a compound at the cut", {(r): int(sp.state_at_cut(x["laps"], ev.cut_lap(facts[r]["total"], .5), x["swapped"])["needs"].sum()) for r, x in races.items()})
    print("swapped", {r: len(x["swapped"]) for r, x in races.items() if x["swapped"]})


def score():
    if OUT.exists():
        sys.exit(f"{OUT.name} exists: step 1 is scored once")
    races, facts = load()
    d, fits = predict(races, facts)
    OUT.write_bytes(pickle.dumps({"rows": d, "fits": fits}))


if __name__ == "__main__":
    if "--baselines" in sys.argv:
        baselines()
    if "--score" in sys.argv:
        score()
    if "--score" in sys.argv or "--report" in sys.argv:
        report()
