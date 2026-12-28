"""Phase 3: the small result files the dashboard reads, and the checks on them.

--replay   races, position and gap ranges, coverage and rules, from the saved runs only (recheck 1 and the
           2025 result). Nothing is simulated. 2025 lap tables are read from the cache to find retirements.
--stops    every stop of the training races; gain curves for the 41 allowed answers are regenerated with the
           saved seeds and must match the saved verdicts and best gains. Stops without writing if any differ.
--check    the finished files against the limits in pitwall.display.

--replay and --stops are independent and can run at the same time. The network is blocked.
"""

import multiprocessing as mp
import pickle
import sys
import urllib.request
from pathlib import Path


def _blocked(*a, **k):
    raise RuntimeError("network access is blocked while building the app files")


urllib.request.urlopen = _blocked  # everything must come from the cache

sys.path.insert(0, str(Path(__file__).parent))
import phase2_holdout as p2  # noqa: E402  (sets one BLAS thread per process)
import phase2_stage_c as c  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from pitwall import display as dp  # noqa: E402
from pitwall import evaluation as ev  # noqa: E402
from pitwall import holdout as ho  # noqa: E402
from pitwall import montecarlo as mc  # noqa: E402
from pitwall import replay as rp  # noqa: E402
from pitwall import strategy as sg  # noqa: E402
from pitwall.data import REPO_ROOT  # noqa: E402
from pitwall.laptable import build_lap_table, load_lap_table  # noqa: E402
from pitwall.openf1 import load_results, race_calendar  # noqa: E402

OUT = REPO_ROOT / "app" / "data"
WORKERS = 16
CHECKS = []


def check(name: str, ok: bool, detail: str = ""):
    CHECKS.append(bool(ok))
    print(f"{'ok  ' if ok else 'FAIL'} {name}{': ' + detail if detail else ''}", flush=True)


def finish():
    print(f"{sum(CHECKS)}/{len(CHECKS)} checks pass")
    if not all(CHECKS):
        sys.exit("CHECKS FAILED")


def write(name: str, d: pd.DataFrame):
    assert name in dp.FILES
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / name, index=False, lineterminator="\n")
    print(f"wrote {name}: {len(d)} rows, {(OUT / name).stat().st_size:,} bytes", flush=True)


# --- Replay files ---------------------------------------------------------------------------

def _facts_2025(row):
    """Results, timeline and lap table facts of one 2025 race, from the cache. The table must be the audited one."""
    table = build_lap_table([row])
    race = row["year"] * 100 + row["round"]
    assert ho.table_sha(table) == row["table_sha"], f"{race}: not the audited lap table"
    results = load_results(row["year"], row["round"])
    return race, facts(table, results, rp.race_timelines(table)[race])


def facts(held, results, timeline) -> dict:
    total = int(held["TotalLaps"].iloc[0])
    return {"laps": total, "timeline": timeline, "driver": results.set_index("DriverNumber")["Driver"].to_dict(),
            "official": results.set_index("DriverNumber")["Position"].to_dict(),
            "withdrew": set(results.loc[results["Status"] == "Withdrew", "DriverNumber"]),
            "red": {f: any(timeline[x] == "RED" for x in timeline.index if x >= ev.cut_lap(total, f)) for f in ev.CUTS},
            "cls": {f: mc.actual_classification(held, results, ev.cut_lap(total, f), timeline) for f in ev.CUTS}}


def replay_rows(rec, fact) -> list[dict]:
    cls = fact["cls"][rec["Cut"]].loc[rec["Cars"]]
    assert cls["Place"].is_monotonic_increasing, "the saved order isn't the actual one"
    K = len(rec["Place"])
    probs = mc.position_probs(rec["Pos"].T, K)
    to_flag = not fact["red"][rec["Cut"]]  # otherwise the comparison ends at the lap before a red flag
    rows = []
    for j, car in enumerate(rec["Cars"]):
        row = {"race_id": int(rec["RaceId"]), "cut": rec["Cut"], "car": int(car), "driver": fact["driver"][car],
               "actual_place": int(rec["Place"][j]),
               "official_place": int(fact["official"][car]) if to_flag else None,
               # the scoring doesn't count "Withdrew" as a retirement; shown here as not finishing
               "retired": bool(cls["Retired"].iloc[j]) or (to_flag and car in fact["withdrew"]), "median_place": mc.raw_interval(probs[j], 0.0)[0]}
        for lv in dp.LEVELS:
            row[f"place_lo{lv}"], row[f"place_hi{lv}"] = mc.raw_interval(probs[j], lv / 100)
        if car in rec["Lead"]:
            s = rec["Gap"][:, rec["Lead"].index(car)].astype(float)
            row["actual_gap"], row["median_gap"] = float(rec["GapActual"][rec["Lead"].index(car)]), float(np.nanmedian(s))
            for lv in dp.LEVELS:
                row[f"gap_lo{lv}"], row[f"gap_hi{lv}"] = np.nanquantile(s, [(1 - lv / 100) / 2, (1 + lv / 100) / 2])
        rows.append(row)
    return rows


def ranges_match(replay, recs) -> tuple[bool, bool, float]:
    """The written ranges against the saved runs, recomputed another way: order statistics of the
    1,000 runs instead of the distribution (positions), sorted finite runs with interpolation (gaps)."""
    at = replay.set_index(["race_id", "cut", "car"])
    pos_ok, gap_ok, worst = True, True, 0.0
    for r in recs:
        for j, car in enumerate(r["Cars"]):
            row, s = at.loc[(r["RaceId"], r["Cut"], car)], np.sort(r["Pos"][:, j])
            for lv in dp.LEVELS:
                lo, hi = round(len(s) * (100 - lv) / 200), round(len(s) * (100 + lv) / 200)
                pos_ok &= row[f"place_lo{lv}"] == s[lo - 1] and row[f"place_hi{lv}"] == s[hi - 1]
            pos_ok &= row["actual_place"] == r["Place"][j] and pd.isna(row["actual_gap"]) == (car not in r["Lead"])
        for j, car in enumerate(r["Lead"]):
            row, g = at.loc[(r["RaceId"], r["Cut"], car)], r["Gap"][:, j].astype(float)
            g = np.sort(g[np.isfinite(g)])
            for lv in dp.LEVELS:
                for side, q in (("lo", (100 - lv) / 200), ("hi", (100 + lv) / 200)):
                    k = q * (len(g) - 1)
                    want = g[int(k)] + (k - int(k)) * (g[min(int(k) + 1, len(g) - 1)] - g[int(k)])
                    worst = max(worst, abs(row[f"gap_{side}{lv}"] - want))
            worst = max(worst, abs(row["actual_gap"] - r["GapActual"][j]))
    gap_ok = worst <= 0.00051
    return bool(pos_ok), gap_ok, worst


def coverage_rows(which, cut, cars, gaps, shown) -> list[dict]:
    """Published coverage (randomised for positions) beside the plain coverage of the written ranges."""
    rows = []
    for q, d, a, lo, hi in (("position", cars, "actual_place", "place_lo", "place_hi"), ("finish gap", gaps, "actual_gap", "gap_lo", "gap_hi")):
        s = shown.dropna(subset=[a])
        assert len(s) == len(d)
        for lv in dp.LEVELS:
            hits = int(((s[a] >= s[f"{lo}{lv}"]) & (s[a] <= s[f"{hi}{lv}"])).sum())
            c1 = ho.coverage(d[f"In{lv}"], d["RaceId"], ho.COVERAGE_LIMITS[lv / 100])
            # only the whole set has a rule result: single cuts are information
            rows.append({"set": which, "cut": cut, "quantity": q, "level": lv, "n": len(d), "published": round(c1["value"], 4),
                         "low": round(c1["low"], 4), "high": round(c1["high"], 4), "limit_lo": c1["limits"][0], "limit_hi": c1["limits"][1],
                         "result": c1["label"] if cut == "all" else None, "published_hits": int(d[f"In{lv}"].sum()), "plain": round(hits / len(d), 4), "plain_hits": hits})
    return rows


def rule_rows(which, j) -> list[dict]:
    names = {"(a)": ("single replay", "better"), "(b)": ("single replay + past errors", "no worse"),
             "(carry)": ("carry-forward + past errors", "better")}
    rows = []
    for q in ("Positions", "Finish gaps"):
        for part, (base, claim) in names.items():
            r = j[f"{q} {part}"]
            rows.append(rule_row(which, "carry-forward" if part == "(carry)" else "main", q, claim, base, r, r["label"]))
    return rows


def rule_row(which, group, q, claim, base, r, result):
    return {"set": which, "group": group, "quantity": q, "claim": claim, "baseline": base, "simulator_score": round(r["sim"], 4),
            "baseline_score": round(r["base"], 4), "difference": round(r["diff"], 4), "low": round(r["low"], 4), "high": round(r["high"], 4),
            "better_in": r["wins"], "races": r["races"], "result": result}


def published(lines, note, what):
    """Every line recalculated now must be in the published report, character for character."""
    text = (REPO_ROOT / "notes" / note).read_text(encoding="utf-8").splitlines()
    rows = [x for x in lines if x.startswith("|") and not x.startswith("|--")]
    missing = [x for x in rows if x not in text]
    check(f"{what} equals {note}", not missing, f"{len(rows)} table lines compared" + "".join("\n     " + m for m in missing))


def with_carry(recs, table):
    """Carry-forward for the training runs, as in phase2_holdout.training."""
    for r in recs:
        t = table[(table["RaceId"] == r["RaceId"]) & (table["LapNumber"] == r["CutLap"])].set_index("DriverNumber")["LapStart"]
        t = (t - t.min()).dt.total_seconds()
        r["CarryPos"] = mc.ranks(t.reindex(r["Cars"]).to_numpy(dtype=float)[None])[0]
        g = t.reindex(r["Lead"]).to_numpy(dtype=float)
        r["CarryGap"] = g - g.min() if len(g) else g
    return recs


def replay_files():
    s = c.state()
    res = pickle.loads(p2.MODES["holdout"]["out"].read_bytes())
    frozen = pickle.loads(p2.FROZEN.read_bytes())
    runs = {dp.TRAINING: with_carry(pickle.loads(c.OUT["recheck1"].read_bytes())["records"], s["table"]), dp.HOLDOUT: res["records"]}
    fact = {int(r): facts(s["table"][s["table"]["RaceId"] == r], f["results"], s["timelines"][r]) for r, f in s["folds"].items()}
    with mp.Pool(8) as pool:
        fact.update(pool.map(_facts_2025, res["races"]))
    names = {y: race_calendar(y).set_index("Round")["Race"] for y in (2023, 2024, 2025)}

    races = []
    for which, recs in runs.items():
        for race in sorted({int(r["RaceId"]) for r in recs}):
            f, cuts = fact[race], {r["Cut"]: r["CutLap"] for r in recs if r["RaceId"] == race}
            red = [int(x) for x in f["timeline"].index[f["timeline"] == "RED"] if x >= cuts[0.25]]
            red50 = [x for x in red if x >= cuts[0.5]]
            races.append({"race_id": race, "set": which, "year": race // 100, "round": race % 100, "race": names[race // 100][race % 100],
                          "laps": f["laps"], "cut25_lap": cuts[0.25], "cut50_lap": cuts[0.5],
                          "end25_lap": min(red) - 1 if red else f["laps"], "end50_lap": min(red50) - 1 if red50 else f["laps"]})
    races = pd.DataFrame(races)
    replay = pd.DataFrame([row for recs in runs.values() for r in recs for row in replay_rows(r, fact[int(r["RaceId"])])])
    gap_cols = [x for x in replay if "gap" in x]
    replay[gap_cols] = replay[gap_cols].round(3)
    replay["official_place"] = replay["official_place"].astype("Int64")
    write("races.csv", races)
    write("replay.csv", replay)
    replay = pd.read_csv(OUT / "replay.csv")  # from here on, what was written

    check("races", len(races) == 47, f"{(races['set'] == dp.TRAINING).sum()} training, {(races['set'] == dp.HOLDOUT).sum()} from 2025")
    check("cars", len(replay) == 1158 + 598 and replay["actual_gap"].notna().sum() == 813 + 462,
          f"{len(replay)} car-cuts, {replay['actual_gap'].notna().sum()} with a finish gap")
    ends = races.set_index("race_id")
    off = replay[replay["official_place"].notna() & ~replay["retired"] & (replay["official_place"] != replay["actual_place"])]
    known = {(202319, 0.5, "SAR"), (202322, 0.25, "BOT"), (202322, 0.25, "MAG"), (202322, 0.5, "BOT"), (202322, 0.5, "MAG")}
    found = set(zip(off["race_id"], off["cut"], off["driver"]))
    check("finishers' places are the official ones, apart from the known cases", found <= known, str(sorted(found)))
    pos_ok, gap_ok, worst = ranges_match(replay, [r for recs in runs.values() for r in recs])
    check("position ranges match the saved runs", pos_ok)
    check("gap ranges match the saved runs", gap_ok, f"largest difference {worst:.5f} s (rounded to 0.001)")

    cov, rules = [], []
    lab = replay["race_id"].map(ends["set"])
    for which, recs in runs.items():
        shown = replay[lab == which]
        cars, gaps = ho.score(recs, [ho.errors_of(r) for r in recs] if which == dp.TRAINING else frozen["errors"])
        if which == dp.HOLDOUT:
            check("2025 scores recalculated from the runs equal the saved ones", all(a.equals(b) for a, b in zip((cars, gaps), res["frames"])))
        j, lines = p2.judged_lines(cars, gaps)
        published(lines + p2.carry_lines(j), "phase2_holdout_2025_result.md" if which == dp.HOLDOUT else "phase2_holdout_2025_training.md", which)
        cov += coverage_rows(which, "all", cars, gaps, shown)
        rules += rule_rows(which, j)
        for f in ev.CUTS:
            name = f"{int(f * 100)}%"
            if which == dp.HOLDOUT:
                a, b = cars[cars["Cut"] == f], gaps[gaps["Cut"] == f]
                published(p2.judged_lines(a, b)[1], "phase2_holdout_2025_result.md", f"{which}, {name} cut")
            else:  # each cut scored on its own, as published in stage C
                own = [r for r in recs if r["Cut"] == f]
                a, b = ho.score(own, [ho.errors_of(r) for r in own])
                want = [f"| {n} | {' | '.join(f'{d[f'In{lv}'].mean():.3f}' for lv in dp.LEVELS)} |" for n, d in (("Positions", a), ("Finish gaps", b))]
                text = (REPO_ROOT / "notes" / "phase2_stage_c_result.md").read_text(encoding="utf-8").split(f"**Cut {name}:**")[1].split("**Cut")[0]
                check(f"{which}, {name} cut equals phase2_stage_c_result.md", all(w in text for w in want), "; ".join(want))
            cov += coverage_rows(which, name, a, b, shown[shown["cut"] == f])
    cov = pd.DataFrame(cov)
    write("coverage.csv", cov)
    check("finish gaps: plain coverage of the written ranges equals the published hits",
          (cov.loc[cov["quantity"] == "finish gap", "plain_hits"] == cov.loc[cov["quantity"] == "finish gap", "published_hits"]).all())

    # Undercut check, 2025 and training
    p = res["pairs"]
    u = ho.judge_undercut(p[p["Scored"] & p["P"].notna()], res["undercut"]["base"], res["undercut"]["beta"])
    published([p2.better_line("Brier: against the base rate", u["base"]), p2.no_worse_line("Brier: against gap-only", u["logit"])],
              "phase2_holdout_2025_result.md", "2025 undercut check")
    old = pickle.loads(c.OUT["undercut"].read_bytes())
    t = old["per_race"]
    tb, tl = ho.better(t["B_P"], t["B_Base"]), ho.no_worse(t["B_P"], t["B_Logit"])
    check("training undercut scores equal the saved ones", np.isclose(tb["diff"], old["diff_base"]) and np.isclose(tl["diff"], old["diff_logit"]))
    for which, a, b, la, lb in ((dp.HOLDOUT, u["base"], u["logit"], u["base"]["label"], u["logit"]["label"]),
                                (dp.TRAINING, tb, tl, "PASS" if old["a_ok"] else "FAIL", "PASS" if old["b_ok"] else "FAIL")):
        rules += [rule_row(which, "undercut", "Undercut", "better", "base rate", a, la), rule_row(which, "undercut", "Undercut", "no worse", "gap-only", b, lb)]
    write("rules.csv", pd.DataFrame(rules))

    by = []
    for q, d in (("position", res["frames"][0]), ("finish gap", res["frames"][1])):
        g = d.groupby(["RaceId", "Cut"])
        m = g[["Sim", "A2", "A2Err", "CarryErr"]].mean().round(4)
        m = m.join(g[["In50", "In80", "In95"]].sum().astype(int)).join(g.size().rename("cars")).reset_index()
        by.append(m.assign(quantity=q))
    by = pd.concat(by).rename(columns={"RaceId": "race_id", "Cut": "cut", "Sim": "simulator", "A2": "single_replay", "A2Err": "replay_past_errors",
                                       "CarryErr": "carry_past_errors", "In50": "in50", "In80": "in80", "In95": "in95"})
    write("results_2025_by_race.csv", by)
    check("2025 by race adds up", by.loc[by["quantity"] == "finish gap", "in80"].sum() == 401 and by.loc[by["quantity"] == "finish gap", "cars"].sum() == 462,
          "finish gaps inside the 80% range: 401 of 462")


# --- Stop answers ---------------------------------------------------------------------------

def why_not(held, car, a, T, longest) -> str | None:
    """The reason a stop has no comparison, in the order of phase2_stage_c.eligible_stops; None if it has one."""
    race, total = int(held["RaceId"].iloc[0]), int(held["TotalLaps"].iloc[0])
    if race == sg.QATAR_2023:
        return "tyre limit"
    if T.get(a) != "GREEN" or T.get(a + 1) != "GREEN":
        return "not green"
    cut = sg.stop_cut(total, a)
    if cut is None:
        return "too early"
    last = c.last_lap(T, cut, total)
    if a + 1 > last:
        return "red flag"
    if car not in set(held.loc[(held["LapNumber"] == cut) & held["LapStart"].notna(), "DriverNumber"]):
        return "not running"
    short = sg.cut_short(held, car, cut, T)
    if short:
        return "red flag" if short == "red flag" else "not running"
    opts = sg.options(held, car, a, T, longest, cut, last)
    return "no options" if a not in opts or len(opts) < 2 else None


def _compare(stop):
    return c.compare_stop(stop, keep_rows=True)


def same(new, old) -> list[str]:
    bad = [k for k in ("Verdict", "SCOnly", "Best", "BestGreen", "Changes", "Cut", "Options", "VerdictTime") if new[k] != old[k]]
    bad += [k for k in ("Lap", "LapTime") if not (new[k] == old[k] or (pd.isna(new[k]) and pd.isna(old[k])))]
    return bad + ([] if abs(new["BestGain"] - old["BestGain"]) < 1e-9 else ["BestGain"])


def stop_files():
    s = c.state()
    eligible = c.eligible_stops()
    _, saved = c.filtered_sanity()
    key = ["RaceId", "Car", "InLap"]
    check("eligible stops equal the saved ones", set(map(tuple, eligible[key].to_numpy())) == set(map(tuple, saved[key].to_numpy())), str(len(eligible)))
    saved = {(r["RaceId"], r["Car"], r["InLap"]): r for r in saved.to_dict("records")}
    allowed = sg.answer_pool(eligible, pickle.loads(c.OUT["undercut"].read_bytes())["pass"])
    allowed = allowed[allowed["RaceId"] // 100 != 2025]
    check("allowed answers", len(allowed) == 41, str(len(allowed)))

    allowed = allowed.assign(n=allowed["Options"].map(len)).sort_values("n", ascending=False)  # longest first, so no worker is left waiting
    with mp.Pool(WORKERS) as pool:
        done = pool.map(_compare, allowed.to_dict("records"), chunksize=1)
    done = {(d["RaceId"], d["Car"], d["InLap"]): d for d in done}
    diffs = {k: same(d, saved[k]) for k, d in done.items() if same(d, saved[k])}
    check("regenerated answers match the saved verdicts and best gains", not diffs, f"{len(done) - len(diffs)} of {len(done)}; {diffs or 'no differences'}")
    if diffs:
        finish()  # exits without writing

    clear = {(r["RaceId"], r["Car"], r["InLap"]): r for r in eligible.to_dict("records")}
    rows, gains = [], []
    for race in sorted(s["folds"]):
        held, T = s["table"][s["table"]["RaceId"] == race], s["timelines"][race]
        for car in sorted(held["DriverNumber"].unique()):
            laps = held[held["DriverNumber"] == car].set_index("LapNumber")
            for a in sg.car_stops(held, car)["InLap"].astype(int):
                k, e = (race, car, a), clear.get((race, car, a))
                reason = why_not(held, car, a, T, s["longest"])
                assert (reason is None) == (e is not None), k
                if reason is None and k not in done:
                    reason = "traffic"
                row = {"race_id": int(race), "driver": laps["Driver"].iloc[0], "car": int(car), "in_lap": a, "tyres_before": laps.loc[a, "Compound"],
                       "tyres_after": laps["Compound"].get(a + 1), "status": dp.CANT if reason else dp.ANSWERED, "reason": reason}
                if reason is None:
                    d = done[k]
                    neutral = int(sum(T.get(x) in ("SC", "VSC") for x in T.index if x >= d["Cut"]))
                    clearly = {n: v for n, v in d["Changes"].items() if v and d["Verdict"] == "c"}
                    row.update(clear_air=bool(d["ClearAir"]), cut_lap=int(d["Cut"]), verdict=d["Verdict"], better_lap=d["Lap"], neutral_laps=neutral,
                               lapped_near=bool(d["LappedNear"]), depends_on="; ".join(f"{n}: {', '.join(map(str, v))}" for n, v in clearly.items()) or None,
                               caveats=dp.caveats_for(int(race), int(car), a, neutral, bool(d["LappedNear"])))
                    g = d["Rows"][["Setting", "Lap", "mean", "lo", "hi", "p"]].rename(columns={"Setting": "setting", "Lap": "lap", "mean": "gain", "p": "p_beats_actual"})
                    g.insert(0, "race_id", int(race)), g.insert(1, "car", int(car)), g.insert(2, "in_lap", a)
                    gains.append(g)
                rows.append(row)
    stops = pd.DataFrame(rows)
    for col in ("cut_lap", "better_lap", "neutral_laps"):
        stops[col] = stops[col].astype("Int64")
    write("stops.csv", stops)
    write("stop_gains.csv", pd.concat(gains).round({"gain": 3, "lo": 3, "hi": 3, "p_beats_actual": 3}))
    print(stops["reason"].fillna("answered").value_counts().to_string())
    print(stops["verdict"].value_counts().to_string(), "\nwith a safety-car caveat:", int((stops["neutral_laps"] > 0).sum()),
          "| lapped cars nearby:", int(stops["lapped_near"].eq(True).sum()))
    check("stop counts", len(stops) == 1117 and stops["status"].eq(dp.ANSWERED).sum() == 41, f"{len(stops)} stops, {stops['status'].eq(dp.ANSWERED).sum()} answered")
    written = pd.read_csv(OUT / "stop_gains.csv")
    again = {k: g[g["setting"] != "fuel only"].rename(columns={"setting": "Setting", "lap": "Lap", "gain": "mean", "p_beats_actual": "p"})
             for k, g in written.groupby(["race_id", "car", "in_lap"])}
    kinds = {k: sg.verdict(g, k[2], s["timelines"][k[0]]) for k, g in again.items()}
    check("verdicts worked out again from the written gain file", len(kinds) == 41 and all(
        (v.kind, v.lap) == (done[k]["Verdict"], done[k]["Lap"]) for k, v in kinds.items()))
    check("verdicts", stops["verdict"].value_counts().to_dict() == {"b": 20, "c": 20, "a": 1})


def main():
    steps = {"--replay": replay_files, "--stops": stop_files, "--check": lambda: check("files inside the limits", not (b := dp.file_problems(OUT)), "; ".join(b))}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        sys.exit(__doc__)
    steps[sys.argv[1]]()
    finish()


if __name__ == "__main__":
    main()
