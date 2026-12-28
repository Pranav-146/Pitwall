"""The 2025 holdout: main check and undercut check. Protocol: notes/phase2_holdout_2025.md.

Before 2025 (2023-24 data only):
--refit         rebuild the test-race lap table with the lap-count correction, refit everything on
                the 43 usable 2023-24 races and save it. Nothing is scored on the test races.
--verify        the refit code on the 35 training races must reproduce stage B's fitted parts, and
                the holdout's own functions must reproduce saved recheck 1 and undercut runs.
--training      carry-forward comparison and expected pass chances, from saved recheck 1 runs.
--freeze        write reference/holdout_2025_frozen.json (checksums, settings, versions).
--dry-run       the whole audit and scoring path on a few TRAINING races. Not a holdout result.

The holdout, in this order (refuses unless reference/holdout_2025_approved.txt is committed):
--audit         audit the 2025 races, write reference/holdout_2025_races.json, and stop.
--score         once, and only when that list is committed.
"""

import json
import multiprocessing as mp
import os
import pickle
import platform
import shutil
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # one thread per worker process

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scipy  # noqa: E402
from scipy import stats  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import phase2_stage_b as sb  # noqa: E402

from pitwall import evaluation as ev  # noqa: E402
from pitwall import holdout as ho  # noqa: E402
from pitwall import montecarlo as mc  # noqa: E402
from pitwall import quality as ql  # noqa: E402
from pitwall import replay as rp  # noqa: E402
from pitwall import strategy as sg  # noqa: E402
from pitwall.data import REPO_ROOT  # noqa: E402
from pitwall.laptable import ALLOCATION, build_lap_table, load_lap_table  # noqa: E402
from pitwall.openf1 import load_results, openf1_table, race_calendar  # noqa: E402

DATA = REPO_ROOT / "data" / "processed"
FROZEN = DATA / "holdout_2025_frozen.pkl"
MANIFEST = "reference/holdout_2025_frozen.json"
APPROVAL = "reference/holdout_2025_approved.txt"
RUNS = 1000
WORKERS = 12
YEAR = 2025
EXCLUDED = {"Monaco": "every driver had to use at least three sets of tyres", "Qatar": "25-lap limit per set of tyres"}
MIN_COMPLETE = 0.95  # lap rows / official car-laps; a race below this is quarantined
MIN_UNDERCUT_RACES = 15
MODES = {
    "holdout": {"list": REPO_ROOT / "reference" / "holdout_2025_races.json", "out": DATA / "holdout_2025_result.pkl",
                "started": DATA / "holdout_2025_STARTED.txt", "report": REPO_ROOT / "notes" / "phase2_holdout_2025_result.md",
                "title": "2025 holdout result"},
    "dry run": {"list": DATA / "DRYRUN_holdout_races.json", "out": DATA / "DRYRUN_holdout_result.pkl",
                "started": DATA / "DRYRUN_holdout_STARTED.txt", "report": REPO_ROOT / "notes" / "phase2_holdout_2025_dryrun.md",
                "title": "DRY RUN on training races: NOT a holdout result"},
}
# Training races: one quarantined, one wet, one excluded by name, one with a red flag after the 25% cut, three others.
DRY_RACES = [(2023, 3), (2023, 13), (2023, 17), (2023, 19), (2024, 1), (2024, 7), (2024, 10)]
SETTINGS = {
    "runs": RUNS, "cuts": list(ev.CUTS), "seeds": "main [race id, cut index]; undercut [race id, car A, in-lap, 7]; scoring 99",
    "compounds": {"m": sg.BASE.m, "gap": sg.BASE.gap, "wear_scale": sg.BASE.wear_scale}, "draws": "lap",
    "components on": list(sb.NO_PASSING), "tyre model": rp.FINAL_MODEL, "in-race shrink": rp.SHRINK,
    "coverage limits": {str(k): list(v) for k, v in ho.COVERAGE_LIMITS.items()}, "min share of races": ho.MIN_SHARE, "margin": ho.MARGIN,
    "excluded races": EXCLUDED, "min lap completeness": MIN_COMPLETE, "min undercut races": MIN_UNDERCUT_RACES,
}
_W = {}


def versions():
    return {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__}


# --- Refit on 2023-24 ------------------------------------------------------------------------

def rebuild_test_table():
    path, old = DATA / "laps_test.parquet", DATA / "laps_test_original.parquet"
    if "is_restored" in pd.read_parquet(path).columns:
        return
    if not old.exists():
        shutil.copy2(path, old)
    load_lap_table("test", refresh=True)


def _init(table, state=None):
    dry, timelines, periods = sb.a2f.setup(table)
    _W.update(table=table, dry=dry, timelines=timelines, periods=periods, folds=state)


def _fold(race):
    folds, _, _ = sb.build_folds(_W["table"], [race])
    return race, folds[race]


def _measure(race):
    """Pace, slope, offset and pit-loss measurements, and past errors, of one race from its own fold."""
    t, folds, tl, per = _W["table"], _W["folds"], _W["timelines"], _W["periods"]
    drv, rce, designs = sb.measure_pace(t, folds, tl, per, [race])
    fx = sb.fix_inputs(t, {"designs": designs}, (folds, tl, per), [race])
    held = t[t["RaceId"] == race]
    errors = [ho.errors_of(ho.record(held, f, folds[race], folds[race]["results"], tl[race], sb.vsc_of(per, race), [race, i]))
              for i, f in enumerate(ev.CUTS)]
    return race, drv, rce, fx, errors


def refit(table):
    """Every fitted part of the simulator from the races in `table`, and each race's leave-one-out
    measurements."""
    dry = sorted(set(table["RaceId"]) - set(table.loc[table["is_wet"], "RaceId"]))
    with mp.Pool(WORKERS, _init, (table,)) as pool:
        folds = dict(sorted(pool.map(_fold, dry, chunksize=1)))
    with mp.Pool(WORKERS, _init, (table, folds)) as pool:
        rows = sorted(pool.map(_measure, dry, chunksize=1), key=lambda r: r[0])
    drv, rce = (pd.concat([r[i] for r in rows], ignore_index=True) for i in (1, 2))
    offs, s2, pit_err, pit_res = (pd.concat([r[3][i] for r in rows], ignore_index=True) for i in range(4))
    chk = {"drivers": drv, "races": rce}
    fx = {"rows": sb.shrunk_rows(drv, offs, s2), "s2": s2, "pit_err": pit_err, "pit_res": pit_res, "offs": offs}
    _init(table)
    model, comps, traffic = sb.a2f.fold(table, _W["dry"], _W["timelines"], _W["periods"], None)  # no race left out
    pairs = pd.concat([sg.undercut_pairs(table[table["RaceId"] == r], _W["timelines"][r]) for r in dry if r != sg.QATAR_2023], ignore_index=True)
    total = table.groupby("RaceId")["TotalLaps"].first()
    pairs = pairs[[sg.in_range(int(total[r]), int(a)) for r, a in zip(pairs["RaceId"], pairs["InA"])]]
    return {"races": sorted(int(r) for r in table["RaceId"].unique()), "dry": [int(r) for r in dry],
            "parts": {"model": model, "comps": comps, "traffic": traffic},
            "spreads": {f: sb.fix_spread(folds, chk, fx, None, f) for f in ev.CUTS},
            "errors": [e for r in rows for e in r[4]],
            "undercut": {"base": float(pairs["Success"].mean()), "beta": ho.logistic_fit(pairs["Gap"], pairs["Success"]), "pairs": len(pairs)},
            "tracks": table[table["RaceId"].isin(dry)].groupby("Track")["RaceId"].nunique().to_dict()}, folds, chk, fx


def refit_step():
    rebuild_test_table()
    table = pd.concat([load_lap_table("train"), load_lap_table("test")], ignore_index=True)
    assert table["RaceId"].nunique() == 43 and (table["RaceId"] < YEAR * 100).all()
    bundle, *_ = refit(table)
    FROZEN.write_bytes(pickle.dumps(bundle))
    describe(bundle)


def describe(b):
    s = b["spreads"]
    print(f"{len(b['races'])} races, {len(b['dry'])} dry. Fuel {b['parts']['model'].fuel_seconds:.3f}s per race.")
    for f in ev.CUTS:
        print(f"  cut {f}: tau {np.sqrt(s[f].tau2):.3f}s, s2 {s[f].s2:.3f}, slope SD {np.sqrt(s[f].slope_var):.4f}, hazard {s[f].hazard * 1000:.2f}/1000")
    print("  noise laps", len(s[0.25].pool), "| pit residuals", len(s[0.25].pit_resid), "| race pit errors", len(s[0.25].pit_race),
          "| past-error race-cuts", len(b["errors"]), "| undercut pairs", b["undercut"]["pairs"])
    print("  dry races per track:", b["tracks"])


# --- Verify the refit and holdout code against saved training runs ---------------------------

def _verify_one(job):
    race, frac, parts, results, spread, held, tl, vsc = job
    return race, frac, ho.record(held, frac, parts, results, tl, vsc, [race, ev.CUTS.index(frac)], spread, RUNS)


def verify():
    table = load_lap_table("train")
    bundle, folds, chk, fx = refit(table)
    old, ofx = pickle.loads(sb.CHECKS.read_bytes()), pickle.loads(sb.FIX_CHECKS.read_bytes())
    for name, a, b in (("pace", chk["drivers"], old["drivers"]), ("slope", chk["races"], old["races"]), ("offsets", fx["offs"], ofx["offs"]),
                       ("s2", fx["s2"], ofx["s2"]), ("race pit errors", fx["pit_err"], ofx["pit_err"]), ("pit residuals", fx["pit_res"], ofx["pit_res"])):
        pd.testing.assert_frame_equal(a.reset_index(drop=True), b.reset_index(drop=True), rtol=1e-9)
        print("refit reproduces stage B:", name)
    _, tl, per = sb.load_folds(table)
    saved = {(r["RaceId"], r["Cut"]): r for r in pickle.loads((DATA / "phase2_stage_c_recheck1.pkl").read_bytes())["records"]}
    jobs = [(race, f, folds[race], folds[race]["results"], sb.fix_spread(folds, chk, fx, race, f), table[table["RaceId"] == race], tl[race], sb.vsc_of(per, race))
            for race in (202301, 202319, 202321, 202405, 202408, 202411) for f in ev.CUTS]
    with mp.Pool(WORKERS) as pool:
        for race, frac, rec in pool.map(_verify_one, jobs, chunksize=1):
            s = saved[(race, frac)]
            assert rec["Cars"] == s["Cars"] and rec["Lead"] == s["Lead"] and np.array_equal(rec["Pos"], s["Pos"])
            assert np.allclose(rec["Gap"], s["Gap"], atol=1e-3, equal_nan=True) and np.allclose(rec["A2Gap"], s["A2Gap"], atol=1e-6, equal_nan=True)
    print("holdout record() reproduces recheck 1 on", len(jobs), "race-cuts")
    u = pickle.loads((DATA / "phase2_stage_c_undercut.pkl").read_bytes())["scored"].iloc[::9]
    for p in u.to_dict("records"):
        r = p["RaceId"]
        held = table[table["RaceId"] == r]
        lo, hi = (sb.fix_spread(folds, chk, fx, r, f) for f in ev.CUTS)
        got = ho.undercut_p(held, p, folds[r], ho.mix_spreads(lo, hi, int(held["TotalLaps"].iloc[0]), p["InA"]), tl[r], sb.vsc_of(per, r), RUNS)
        assert abs(got - p["P"]) < 1e-9, (p, got)
    print("holdout undercut_p() reproduces", len(u), "saved undercut probabilities")
    edge_cases(table, folds, chk, fx, tl, per)


def edge_cases(table, folds, chk, fx, tl, per, race=202401):
    """What 2025 can bring and 2023-24 mostly didn't, on one training race."""
    held, sp = table[table["RaceId"] == race], sb.fix_spread(folds, chk, fx, race, 0.25)

    def go(laps, timeline=tl[race]):
        return ho.record(laps, 0.25, folds[race], folds[race]["results"], timeline, sb.vsc_of(per, race), [race, 0], sp, 200)
    base, c6 = go(held), go(held.assign(CNumber=held["CNumber"].where(held["Compound"] != "SOFT", 6)))
    assert np.array_equal(base["Pos"], c6["Pos"]) and np.array_equal(base["Gap"], c6["Gap"], equal_nan=True)
    print("relabelling the soft as C6 changes nothing")
    new = go(held.assign(Track="Somewhere new"))
    assert new["Cars"] == base["Cars"] and np.isfinite(new["Gap"]).mean() > 0.5
    print("a track with no 2023-24 race runs, on pooled values")
    red = tl[race].copy()
    red.loc[base["CutLap"]] = "RED"
    assert go(held, red) is None
    print("a red flag on the cut lap drops that race-cut")


# --- Freeze ----------------------------------------------------------------------------------

def code_files():
    used = {Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
    used |= set((REPO_ROOT / "src" / "pitwall").glob("*.py")) | {Path(__file__).resolve()}
    files = [p for p in used if p.suffix == ".py" and any(d in p.parents for d in (REPO_ROOT / "src", REPO_ROOT / "scripts"))]
    return sorted(p.relative_to(REPO_ROOT).as_posix() for p in files)


def freeze():
    if MODES["holdout"]["list"].exists():
        sys.exit("the 2025 race list exists: too late to freeze again")
    frozen = [FROZEN.relative_to(REPO_ROOT).as_posix(), "splits.json", "reference/manual_quarantine.csv"]
    m = {"note": "Checksums for the 2025 holdout. Text files are hashed with LF line endings.", "settings": SETTINGS, "versions": versions(),
         "frozen": {p: ho.file_sha(REPO_ROOT / p) for p in frozen}, "code": {p: ho.file_sha(REPO_ROOT / p) for p in code_files()}}
    (REPO_ROOT / MANIFEST).write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("frozen:", len(m["code"]), "code files;", FROZEN.name, m["frozen"][frozen[0]])


def require_frozen():
    bad = ho.freeze_problems(REPO_ROOT, MANIFEST, SETTINGS, versions())
    if bad:
        sys.exit("REFUSED: the frozen version doesn't match:\n  " + "\n  ".join(bad))
    print("freeze check: files, settings, code and versions match the committed manifest")


# --- Audit -----------------------------------------------------------------------------------

def completeness(year, rnd, key) -> float:
    """Lap rows OpenF1 has, as a share of the official car-laps."""
    laps = openf1_table("laps", session_key=key)
    official = load_results(year, rnd).set_index("DriverNumber")["Laps"]
    laps = laps[laps["lap_number"] <= laps["driver_number"].map(official)]
    return float(len(laps.drop_duplicates(["driver_number", "lap_number"])) / official.sum())


def audit_one(year, rnd, name, key) -> dict:
    row = {"year": int(year), "round": int(rnd), "race": name, "status": None, "reasons": [], "corrections": 0, "completeness": None,
           "dry": None, "use": False, "table_sha": None}
    if name in EXCLUDED:
        return {**row, "status": "excluded", "reasons": [EXCLUDED[name]]}
    try:
        row["completeness"] = round(completeness(year, rnd, key), 4)
        if row["completeness"] < MIN_COMPLETE:
            return {**row, "status": "quarantined", "reasons": [f"only {row['completeness']:.1%} of the official car-laps have a lap row"]}
        audit = ql.audit_race(year, rnd, name, key)
        row.update(status=audit.status, reasons=audit.reasons, corrections=len(audit.corrections))
        if audit.status == "quarantined":
            return row
        table = build_lap_table([{"year": year, "round": rnd, "race": name}])
    except (json.JSONDecodeError, UnicodeError):
        raise  # a bad download, not a fault in the race's data
    except (ValueError, ql.QuarantinedRace) as err:  # the pipeline's own data checks; anything else stops the audit
        return {**row, "status": "quarantined", "reasons": [f"{type(err).__name__}: {err}"]}
    row["dry"] = not bool(table["is_wet"].any())
    row["use"] = row["dry"]
    row["table_sha"] = ho.table_sha(table)
    return row if row["dry"] else {**row, "reasons": ["intermediate or wet tyres used"]}


def audit(mode, races: pd.DataFrame):
    m = MODES[mode]
    if m["list"].exists():
        sys.exit(f"{m['list'].name} exists: the audit runs once")
    if mode == "holdout" and ho.committed(REPO_ROOT, ALLOCATION.relative_to(REPO_ROOT).as_posix()):
        sys.exit("REFUSED: commit the Pirelli allocation rows first")
    have = pd.read_csv(ALLOCATION)
    need = {(int(r.Year), int(r.Round)) for r in races.itertuples() if r.Race not in EXCLUDED} - set(zip(have["year"], have["round"]))
    if need:
        sys.exit(f"REFUSED: Pirelli allocation rows missing for {sorted(need)}")
    rows = [audit_one(int(r.Year), int(r.Round), r.Race, int(r.SessionKey)) for r in races.itertuples()]
    m["list"].write_text(json.dumps({"label": m["title"], "races": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print(f"{r['year']} R{r['round']:<2} {r['race']:<16} {r['status']:<12} dry={r['dry']} use={r['use']} {'; '.join(r['reasons'])[:110]}")
    print(f"{sum(r['use'] for r in rows)} races to use. List written to {m['list'].name}; nothing simulated. Commit it before --score.")


# --- Score -----------------------------------------------------------------------------------

def _score_race(row):
    b = pickle.loads(FROZEN.read_bytes())
    race = row["year"] * 100 + row["round"]
    table = build_lap_table([row])
    if ho.table_sha(table) != row["table_sha"]:
        raise RuntimeError(f"{race}: the lap table isn't the one that was audited")
    tl, vsc = rp.race_timelines(table)[race], sb.vsc_of(rp.race_periods(table), race)
    results = load_results(row["year"], row["round"])
    recs = [ho.record(table, f, b["parts"], results, tl, vsc, [race, i], b["spreads"][f], RUNS) for i, f in enumerate(ev.CUTS)]
    pairs, total = sg.undercut_pairs(table, tl), int(table["TotalLaps"].iloc[0])
    pairs["Scored"] = [sg.in_range(total, int(a)) for a in pairs["InA"]]
    pairs["P"] = [ho.undercut_p(table, p, b["parts"], ho.mix_spreads(b["spreads"][0.25], b["spreads"][0.5], total, int(p["InA"])), tl, vsc, RUNS)
                  for p in pairs.to_dict("records")]
    return race, [r for r in recs if r is not None], [f for f, r in zip(ev.CUTS, recs) if r is None], pairs


def score(mode):
    m = MODES[mode]
    if m["out"].exists():
        sys.exit(f"REFUSED: {m['out'].name} exists: the holdout is scored once")
    if m["started"].exists():
        sys.exit(f"REFUSED: a scored run was already started ({m['started'].name}). Show Pranav before doing anything else.")
    if not m["list"].exists():
        sys.exit("REFUSED: no race list; run the audit first")
    if mode == "holdout":
        rel = m["list"].relative_to(REPO_ROOT).as_posix()
        if ho.committed(REPO_ROOT, rel):
            sys.exit(f"REFUSED: {rel} must be committed, unchanged, before scoring")
    rows = [r for r in json.loads(m["list"].read_text(encoding="utf-8"))["races"] if r["use"]]
    m["started"].write_text("started\n")
    b = pickle.loads(FROZEN.read_bytes())
    with mp.Pool(WORKERS) as pool:
        done = sorted(pool.map(_score_race, rows, chunksize=1), key=lambda x: x[0])
    records = [r for d in done for r in d[1]]
    pairs = pd.concat([d[3] for d in done], ignore_index=True)
    out = {"mode": mode, "records": records, "dropped cuts": [(d[0], f) for d in done for f in d[2]], "pairs": pairs, "races": rows,
           "frames": ho.score(records, b["errors"]), "undercut": {k: b["undercut"][k] for k in ("base", "beta")}}
    m["out"].write_bytes(pickle.dumps(out))


# --- Report ----------------------------------------------------------------------------------

def coverage_lines(c):
    lines = ["| Check | Level | Coverage | 95% interval (by race) | Limits | Result |", "|---|---|---|---|---|---|"]
    for name, levels in c.items():
        lines += [f"| {name} | {int(lv * 100)}% | {x['value']:.3f} | {x['low']:.3f} to {x['high']:.3f} | {x['limits'][0]:.2f}-{x['limits'][1]:.2f} | {x['label']} |"
                  for lv, x in levels.items()]
    return lines


def better_line(name, r):
    return (f"| {name} | {r['sim']:.4f} | {r['base']:.4f} | {r['diff']:+.4f} ({r['low']:+.4f} to {r['high']:+.4f}) | more than 2 SE ({2 * r['se']:.4f}): {r['size']} | "
            f"{r['wins']}/{r['races']} ({r['share_low']:.0%}-{r['share_high']:.0%}): {r['share']} | {r['label']} |")


def no_worse_line(name, r):
    return (f"| {name} | {r['sim']:.4f} | {r['base']:.4f} | {r['diff']:+.4f} ({r['low']:+.4f} to {r['high']:+.4f}) | upper bound below {r['limit']:+.4f} | "
            f"{r['wins']}/{r['races']} | {r['label']} |")


SCORE_HEAD = ["| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |", "|---|---|---|---|---|---|---|"]


def judged_lines(cars, gaps):
    j = ho.judge(cars, gaps)
    lines = [*coverage_lines(j["coverage"]), "", *SCORE_HEAD]
    for n in ("Positions", "Finish gaps"):
        lines += [better_line(f"{n} (a): against A2", j[f"{n} (a)"]), no_worse_line(f"{n} (b): against A2 + past errors", j[f"{n} (b)"])]
    return j, lines


def carry_lines(j):
    return [*SCORE_HEAD, *[better_line(f"{n}: against carry-forward + past errors", j[f"{n} (carry)"]) for n in ("Positions", "Finish gaps")]]


def report(mode):
    m = MODES[mode]
    res = pickle.loads(m["out"].read_bytes())
    cars, gaps = res["frames"]
    j, lines = judged_lines(cars, gaps)
    banner = ["> **DRY RUN. NOT A HOLDOUT RESULT.** These are training races the frozen simulator was fitted on, so the numbers say nothing about "
              "how good it is. They only show that the script runs.", ""] if mode == "dry run" else []
    tag = "DRY RUN: " if mode == "dry run" else ""
    text = [f"# {m['title']}", "", *banner, f"{cars['RaceId'].nunique()} races, cuts at 25% and 50%, {RUNS} runs. Protocol: notes/phase2_holdout_2025.md.", "",
            f"## {tag}Main check", "", "| Rule | Result |", "|---|---|", *[f"| {k} | {j['rules'][k]} |" for k in ho.RULES], f"| **All rules together** | **{j['all']}** |", "",
            *lines, "", f"## {tag}Against carrying the cut forward (reported on its own)", "", *carry_lines(j), "", f"## {tag}Undercut check", ""]
    p = res["pairs"]
    scored = p[p["Scored"] & p["P"].notna()]
    text.append(f"{len(scored)} scored pairs in {scored['RaceId'].nunique()} races; {len(p) - len(scored)} others not scored.")
    if scored["RaceId"].nunique() >= 2:
        u = ho.judge_undercut(scored, res["undercut"]["base"], res["undercut"]["beta"])
        text += ["", *SCORE_HEAD, better_line("Brier: against the base rate", u["base"]), no_worse_line("Brier: against gap-only", u["logit"]), "",
                 f"**Undercut check: {u['label']}{'' if u['races'] >= MIN_UNDERCUT_RACES else f' (underpowered: fewer than {MIN_UNDERCUT_RACES} races)'}.** "
                 + ("" if u["label"] == ho.PASS else "Undercut and track-position answers stay closed.")]
    else:
        text += ["", "Too few races with a scored pair to judge. Undercut and track-position answers stay closed."]
    text += ["", f"## {tag}By cut (information)", ""]
    for f in ev.CUTS:
        text += [f"Cut {int(f * 100)}%:", "", *judged_lines(cars[cars["Cut"] == f], gaps[gaps["Cut"] == f])[1], ""]
    text += [f"## {tag}Races", "", ", ".join(f"{r['year']} {r['race']}" for r in res["races"]) + ".", "",
             f"Race-cuts dropped (red flag on the cut lap): {res['dropped cuts'] or 'none'}. Cars left out (missing plan lap): "
             f"{[(r['RaceId'], r['Cut'], r['NoTime']) for r in res['records'] if r['NoTime']] or 'none'}.", ""]
    m["report"].write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text[:40]))


def dry_run():
    assert all(y < YEAR for y, _ in DRY_RACES)
    m = MODES["dry run"]
    for k in ("list", "out", "started"):
        m[k].unlink(missing_ok=True)
    print("=== DRY RUN ON TRAINING RACES: NOT A HOLDOUT RESULT ===")
    require_frozen()
    cal = pd.concat([race_calendar(y) for y in sorted({y for y, _ in DRY_RACES})])
    audit("dry run", cal[[(y, r) in DRY_RACES for y, r in zip(cal["Year"], cal["Round"])]])
    score("dry run")
    report("dry run")
    print("=== END OF DRY RUN: NOT A HOLDOUT RESULT ===")


# --- Training-race numbers for the protocol --------------------------------------------------

def training():
    """Carry-forward comparison and pass chances from the saved recheck 1 runs (no simulation)."""
    table = load_lap_table("train")
    recs = pickle.loads((DATA / "phase2_stage_c_recheck1.pkl").read_bytes())["records"]
    for r in recs:
        held = table[(table["RaceId"] == r["RaceId"]) & (table["LapNumber"] == r["CutLap"])].set_index("DriverNumber")["LapStart"]
        t = (held - held.min()).dt.total_seconds()
        r["CarryPos"] = mc.ranks(t.reindex(r["Cars"]).to_numpy(dtype=float)[None])[0]
        g = t.reindex(r["Lead"]).to_numpy(dtype=float)
        r["CarryGap"] = g - g.min() if len(g) else g
    cars, gaps = ho.score(recs, [ho.errors_of(r) for r in recs])
    j, lines = judged_lines(cars, gaps)
    text = ["# Training-race numbers for the 2025 protocol", "", "From the saved recheck 1 runs (31 dry training races, stage C settings). Nothing rerun. "
            "Past errors come from the other races.", "", "## Recheck 1 under the holdout's own rules and wording", "", *lines, "", f"All rules together: {j['all']}.", "",
            "## Against carrying the cut forward, plus past errors", "", *carry_lines(j), "", "## Chance of each outcome", "", *chances(cars, gaps, j)]
    (REPO_ROOT / "notes" / "phase2_holdout_2025_training.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text))


def chances(cars, gaps, j, reps=20000):
    """Resample whole training races. Vectorised versions of the holdout rules; on the full sample
    they're checked against `ho.judge`."""
    races = sorted(cars["RaceId"].unique())
    levels = [f"In{int(lv * 100)}" for lv in mc.LEVELS]
    lim = np.array([ho.COVERAGE_LIMITS[lv] for lv in mc.LEVELS])

    def tag(met, low, high, lo, hi):  # 2 pass, 1 inconclusive, 0 fail
        return np.where(met, 2, np.where((high < lo) | (low > hi), 0, 1))

    def cov(d, ix):
        g = d.groupby("RaceId")
        s, k = g[levels].sum().loc[races].to_numpy(float)[ix], g.size().loc[races].to_numpy(float)[ix][..., None]
        n, G = k.sum(1), ix.shape[1]
        p = s.sum(1) / n
        half = stats.t.ppf(0.975, G - 1) * np.sqrt(G / (G - 1) * ((s - p[:, None] * k) ** 2).sum(1)) / n
        return tag((p >= lim[:, 0] - 1e-12) & (p <= lim[:, 1] + 1e-12), np.maximum(p - half, 0), np.minimum(p + half, 1), lim[:, 0], lim[:, 1])

    def by_level(ix):
        return {f"{n}, {int(lv * 100)}% alone": cov(d, ix)[:, i] for n, d in (("Position coverage", cars), ("Finish-gap coverage", gaps))
                for i, lv in enumerate(mc.LEVELS)}

    def rule(d, ix, base, kind):
        a, b = (ho.per_race(d, c).loc[races].to_numpy()[ix] for c in ("Sim", base))
        x, n = a - b, ix.shape[1]
        m, se = x.mean(1), x.std(1, ddof=1) / np.sqrt(n)
        t = stats.t.ppf(0.975, n - 1)
        if kind == "no worse":
            lim_b = ho.MARGIN * b.mean(1)
            return tag(m + t * se < lim_b, m - t * se, m + t * se, -np.inf, lim_b)
        wins = (x < 0).sum(1)
        high = np.where(wins == n, 1.0, stats.beta.ppf(0.975, wins + 1, np.maximum(n - wins, 1)))
        return np.minimum(tag(m < -2 * se, m - t * se, m + t * se, -np.inf, 0.0), tag(wins >= np.ceil(ho.MIN_SHARE * n), 0.0, high, ho.MIN_SHARE, 1.0))

    def every(ix):
        out = {"Position coverage": cov(cars, ix).min(1), "Finish-gap coverage": cov(gaps, ix).min(1)}
        for n, d in (("Positions", cars), ("Finish gaps", gaps)):
            out[f"{n} (a)"], out[f"{n} (b)"] = rule(d, ix, "A2", "better"), rule(d, ix, "A2Err", "no worse")
        out["All rules together"] = np.min(list(out.values()), axis=0)
        for n, d in (("Positions", cars), ("Finish gaps", gaps)):
            out[f"{n}: carry-forward comparison"] = rule(d, ix, "CarryErr", "better")
        return out

    names = {2: ho.PASS, 1: ho.INCONCLUSIVE, 0: ho.FAIL}
    full = {k: names[int(v[0])] for k, v in every(np.arange(len(races))[None]).items()}
    assert all(full[k] == j["rules"][k] for k in ho.RULES) and full["All rules together"] == j["all"], (full, j["rules"])
    rng = np.random.default_rng(2025)
    draws = {n: rng.integers(0, len(races), (reps, n)) for n in (20, 15)}
    got = {n: {**every(ix), **by_level(ix)} for n, ix in draws.items()}
    lines = [f"{reps:,} resamples of whole races from the 31. Each cell is PASS / INCONCLUSIVE / FAIL.", "", "| Rule | 20 races | 15 races |", "|---|---|---|"]
    lines += [f"| {k} | " + " | ".join(" / ".join(f"{(got[n][k] == v).mean():.2f}" for v in (2, 1, 0)) for n in (20, 15)) + " |" for k in got[20]]
    u = pickle.loads((DATA / "phase2_stage_c_undercut.pkl").read_bytes())["scored"]
    pool = [r for r in races if r != sg.QATAR_2023]
    per = u.groupby("RaceId")[["B_P", "B_Base", "B_Logit"]].mean().reindex(pool).to_numpy()
    lines += ["", "**Undercut check** (30 training races without Qatar 2023, of which 20 have a scored pair):", "",
              "| Dry holdout races | Races with a scored pair (mean) | Chance of 15 or more | PASS / INCONCLUSIVE / FAIL |", "|---|---|---|---|"]
    for n in (20, 15):
        x = per[rng.integers(0, len(pool), (reps, n))]
        k = (~np.isnan(x[..., 0])).sum(1)  # races with a scored pair
        x, k = x[k > 2], k[k > 2]
        crit = stats.t.ppf(0.975, k - 1)

        def ci(d):
            m = np.nanmean(d, 1)
            se = np.nanstd(d, 1, ddof=1) / np.sqrt(k)
            return m, se, m - crit * se, m + crit * se
        base, logit = x[..., 0] - x[..., 1], x[..., 0] - x[..., 2]
        m, se, low, high = ci(base)
        wins = (base < 0).sum(1)
        top = np.where(wins == k, 1.0, stats.beta.ppf(0.975, wins + 1, np.maximum(k - wins, 1)))
        lab = np.minimum(tag(m < -2 * se, low, high, -np.inf, 0.0), tag(wins >= np.ceil(ho.MIN_SHARE * k), 0.0, top, ho.MIN_SHARE, 1.0))
        m, se, low, high = ci(logit)
        limit = ho.MARGIN * np.nanmean(x[..., 2], 1)
        lab = np.minimum(lab, tag(high < limit, low, high, -np.inf, limit))
        lines.append(f"| {n} | {k.mean():.1f} | {(k >= MIN_UNDERCUT_RACES).mean():.2f} | " + " / ".join(f"{(lab == v).mean():.2f}" for v in (2, 1, 0)) + " |")
    return lines


# --- Main ------------------------------------------------------------------------------------

def holdout_gate():
    if ho.committed(REPO_ROOT, APPROVAL):
        sys.exit(f"REFUSED: Pranav's approval ({APPROVAL}) isn't committed. No {YEAR} data may be loaded.")
    require_frozen()


def main():
    steps = {"--refit": refit_step, "--verify": verify, "--training": training, "--freeze": freeze, "--dry-run": dry_run}
    chosen = [a for a in sys.argv[1:]]
    if len(chosen) != 1 or chosen[0] not in {*steps, "--audit", "--score", "--report"}:
        sys.exit(__doc__)
    if chosen[0] in steps:
        return steps[chosen[0]]()
    holdout_gate()
    if chosen[0] == "--audit":
        return audit("holdout", race_calendar(YEAR))
    if chosen[0] == "--score":
        score("holdout")
    report("holdout")


if __name__ == "__main__":
    main()
