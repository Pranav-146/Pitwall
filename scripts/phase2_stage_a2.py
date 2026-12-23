"""Phase 2 stage A2: deterministic hindsight replay with traffic. Rules fixed in
notes/decisions.md before the first scored run.

A2 = stage A with the fix (total wear non-decreasing in age) + driver offsets from clean-air
laps before the cut + the traffic component (pass model, holding, dirty air) + the time-based
VSC component. Per replayed race, everything is fitted without it: the tyre model on the other
34 training races, the components and traffic model on the other 30 dry training races.

Also: stand-alone LORO checks of the pass model and the dirty-air loss, and diagnostics that
split any gain between the tyre model, the offsets and the traffic model.
Writes notes/phase2_stage_a2.md and data/processed/phase2_stage_a2*.parquet; --report rebuilds.
"""

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import phase1_compound as pc  # noqa: E402

from pitwall import evaluation as ev  # noqa: E402
from pitwall import replay as rp  # noqa: E402
from pitwall.data import REPO_ROOT  # noqa: E402
from pitwall.laptable import load_lap_table  # noqa: E402
from pitwall.models import Linear  # noqa: E402
from pitwall.openf1 import load_results  # noqa: E402

warnings.filterwarnings("ignore")
OUT = REPO_ROOT / "data" / "processed" / "phase2_stage_a2.parquet"
CARS_OUT = REPO_ROOT / "data" / "processed" / "phase2_stage_a2_cars.parquet"
CHECKS_OUT = REPO_ROOT / "data" / "processed" / "phase2_stage_a2_checks.parquet"
FIX_SAVED = REPO_ROOT / "data" / "processed" / "phase2_stage_a_fix.parquet"
REPORT = REPO_ROOT / "notes" / "phase2_stage_a2.md"

A2 = "A2"
RULE_BASELINES = ["pace-only", "carry-forward"]
# name: (pace, monotone, offsets, traffic, time-based VSC)
VARIANTS = {
    A2: ("model", True, "clean", True, True),
    "stage A fixed": ("model", True, "all", False, False),
    "pace-only": ("median", False, "all", False, True),
    "carry-forward": None,
    # Diagnostics
    "pace-only, clean offsets": ("median", False, "clean", False, True),
    "pace-only, clean offsets + traffic": ("median", False, "clean", True, True),
    "model, clean offsets, no traffic": ("model", True, "clean", False, True),
    "A2 with old VSC": ("model", True, "clean", True, False),
    "pace-only with old VSC": ("median", False, "all", False, False),
}


def brier(p, y):
    return float(np.mean((np.asarray(p) - np.asarray(y, dtype=float)) ** 2))


def run(table: pd.DataFrame):
    wet = set(table.loc[table["is_wet"], "RaceId"])
    dry = table[~table["RaceId"].isin(wet)]
    timelines = rp.race_timelines(dry)
    periods = rp.race_periods(dry)
    rows, cars, checks = [], [], []
    for race in sorted(dry["RaceId"].unique()):
        held = table[table["RaceId"] == race]
        others = dry[dry["RaceId"] != race]
        other_tl = {r: s for r, s in timelines.items() if r != race}
        model = Linear(**rp.FINAL_MODEL).fit(table[table["RaceId"] != race])
        comps = rp.fit_components(others, other_tl)
        comps = rp.fit_vsc(others, {r: p for r, p in periods.items() if r != race}, comps)
        traffic = rp.fit_traffic(rp.following_laps(others, model, other_tl))

        # Stand-alone checks on the held race's following laps (whole race, for checking only).
        f = rp.following_laps(held[held["RaceId"] == race], model, {race: timelines[race]})
        if len(f):
            base_rate = float(rp.following_laps(others, model, other_tl)["Passed"].mean())
            unforced = f[(f["Advantage"] <= 0) & ~f["Passed"]]
            checks.append({"RaceId": race, "Following": len(f), "Passes": int(f["Passed"].sum()),
                           "BrierModel": brier(traffic.p_pass(f["Advantage"], held["Track"].iloc[0]), f["Passed"]),
                           "BrierBase": brier(np.full(len(f), base_rate), f["Passed"]),
                           "Unforced": len(unforced),
                           "DirtyMAEModel": float((unforced["Excess"] - traffic.dirty_air).abs().mean()) if len(unforced) else np.nan,
                           "DirtyMAEZero": float(unforced["Excess"].abs().mean()) if len(unforced) else np.nan,
                           "DirtyAir": traffic.dirty_air, "MinGap": traffic.min_gap,
                           "PassAt": -(traffic.intercept + traffic.track.get(held["Track"].iloc[0], 0.0)) / traffic.slope})

        results = load_results(race // 100, race % 100)
        tl = timelines[race]
        vsc = [(a, b) for a, b, k in periods[race] if k == "VSC"]
        for frac in ev.CUTS:
            cut = ev.cut_lap(int(held["TotalLaps"].iloc[0]), frac)
            actual = rp.actual_state(held, results, cut, tl)
            after = tl[tl.index >= cut]
            for name, spec in VARIANTS.items():
                if spec is None:
                    pred = rp.carry_forward(held, cut, tl)
                else:
                    pace, mono, offs, use_traffic, timed = spec
                    pred = rp.replay(held, cut, model if pace == "model" else None, comps, tl, pace=pace, monotone=mono,
                                     offsets=offs, traffic=traffic if use_traffic else None, vsc_periods=vsc if timed else None)
                rows.append({"RaceId": race, "Track": held["Track"].iloc[0], "Cut": frac, "Model": name,
                             "SCAfter": int((after == "SC").sum()), "VSCAfter": int((after == "VSC").sum()),
                             **rp.score(pred, actual)})
                if name == A2:
                    end = pred.loc[actual["finish"]["Lap"]]
                    lead = actual["finish"]["LeadLap"]
                    both = lead.index.intersection(end.dropna().index)
                    err = (end[both] - end[both].min()) - (lead[both] - lead[both].min())
                    driver = held.groupby("DriverNumber")["Driver"].first()
                    cars += [{"RaceId": race, "Cut": frac, "DriverNumber": d, "Driver": driver.get(d), "GapError": e}
                             for d, e in err.items()]
        print(race, "done", flush=True)
    return pd.DataFrame(rows), pd.DataFrame(cars), pd.DataFrame(checks)


def paired(result: pd.DataFrame, metric: str, model: str, base: str) -> dict:
    wide = result.groupby(["RaceId", "Model"])[metric].mean().unstack("Model")
    d = (wide[model] - wide[base]).dropna()
    if metric == "Spearman":
        d = -d
    se = d.std(ddof=1) / np.sqrt(len(d))
    return {"Model MAE": wide[model].mean(), "Baseline MAE": wide[base].mean(), "Mean diff": d.mean(), "SE": se,
            "Median diff": d.median(), "Races better": f"{int((d < 0).sum())}/{len(d)}",
            "_pass": bool(d.mean() < -2 * se and (d < 0).sum() >= 0.6 * len(d))}


def report(result: pd.DataFrame, cars: pd.DataFrame, checks: pd.DataFrame) -> str:
    lines = ["# Phase 2 stage A2: replay with traffic (hindsight mode)", "",
             "31 dry training races, cuts at 25% and 50%, each race the mean of its two cuts. A2 = "
             "stage A fix (wear non-decreasing in age) + clean-air driver offsets + traffic (pass "
             "model, holding, dirty air) + time-based VSC. Everything fitted without the replayed "
             "race. Pace-only uses the same time-based VSC. Negative difference = A2 better "
             "(Spearman sign-flipped).", ""]

    # Stand-alone component checks.
    c = checks
    db = c["BrierModel"] - c["BrierBase"]
    dd = (c["DirtyMAEModel"] - c["DirtyMAEZero"]).dropna()
    lines += ["## Component checks (leave one race out)", "",
              f"Pass model: {int(c.Following.sum())} following laps (green, within 1.0s of the car ahead), "
              f"{int(c.Passes.sum())} passes, {len(c)} races. Brier {c.BrierModel.mean():.4f} vs base rate "
              f"{c.BrierBase.mean():.4f}: diff {db.mean():+.4f} ± {db.std(ddof=1) / np.sqrt(len(db)):.4f}, median "
              f"{db.median():+.4f}, better in {int((db < 0).sum())}/{len(db)} races.", "",
              f"Dirty-air loss: fitted {c.DirtyAir.median():+.3f}s per lap (range over folds {c.DirtyAir.min():+.3f} to "
              f"{c.DirtyAir.max():+.3f}); on {int(c.Unforced.sum())} held-out unforced following laps, MAE "
              f"{c.DirtyMAEModel.mean():.3f} vs {c.DirtyMAEZero.mean():.3f} for no loss: diff {dd.mean():+.4f} ± "
              f"{dd.std(ddof=1) / np.sqrt(len(dd)):.4f}, better in {int((dd < 0).sum())}/{len(dd)}.", "",
              f"Held gap behind a slower car: median over folds {c.MinGap.median():.3f}s. Advantage needed to pass "
              f"(P = 0.5) by track: {c.PassAt.min():.2f} to {c.PassAt.max():.2f} s/lap, median {c.PassAt.median():.2f}.", ""]

    rows, ok = [], True
    for metric in ("PosMAE", "GapMAE", "MidGapMAE", "Spearman"):
        for base in RULE_BASELINES + ["stage A fixed"]:
            r = paired(result, metric, A2, base)
            rule = r.pop("_pass") if metric in ("PosMAE", "GapMAE") and base in RULE_BASELINES else None
            if rule is not None:
                ok &= rule
            else:
                r.pop("_pass")
            rows.append({"Metric": metric, "Baseline": base, **r, "Rule": {True: "pass", False: "FAIL", None: "-"}[rule]})
    lines += ["## A2 against the baselines and stage A fixed", "",
              pc.plain(pd.DataFrame(rows).set_index(["Metric", "Baseline"])), "",
              f"**Stage A2: {'PASS' if ok else 'FAIL'}** (rule: carry-forward and pace-only beaten on position "
              "and finish gap error by more than 2 SE, in at least 60% of races).", ""]

    diag = []
    pairs = [("pace-only, clean offsets", "pace-only", "offsets alone (no tyre model)"),
             ("pace-only, clean offsets + traffic", "pace-only, clean offsets", "traffic on top, no tyre model"),
             ("model, clean offsets, no traffic", "pace-only, clean offsets", "tyre model, same offsets"),
             (A2, "model, clean offsets, no traffic", "traffic on top of the tyre model"),
             (A2, "A2 with old VSC", "time-based VSC (A2)"),
             ("pace-only", "pace-only with old VSC", "time-based VSC (pace-only)")]
    for metric in ("PosMAE", "GapMAE"):
        for m, b, what in pairs:
            r = paired(result, metric, m, b)
            r.pop("_pass")
            diag.append({"Metric": metric, "Effect of": what, "Model": m, "vs": b, **{k: v for k, v in r.items()}})
    lines += ["## Diagnostics: where any gain comes from", "",
              "Each row changes one thing. Mean values are the two models' mean per-race errors.", "",
              pc.plain(pd.DataFrame(diag).set_index(["Metric", "Effect of"])), ""]

    means = result.groupby("Model")[["PosMAE", "GapMAE", "MidGapMAE"]].mean().reindex(list(VARIANTS))
    lines += ["All variants, mean over races:", "", pc.plain(means.rename_axis("Model")), ""]

    by_race = result.groupby(["RaceId", "Track", "Model"])[["PosMAE", "GapMAE"]].mean().unstack("Model")
    keep = [(m, k) for m in ("PosMAE", "GapMAE") for k in (A2, "stage A fixed", "pace-only", "carry-forward")]
    by_race = by_race[keep]
    by_race.columns = [f"{m} {k}" for m, k in by_race.columns]
    by_race = by_race.sort_values(f"GapMAE {A2}", ascending=False)
    lines += ["## Per race (worst A2 gap error first)", "", pc.plain(by_race.reset_index()), "",
              "## Worst races: largest per-car finish gap errors (A2)", ""]
    for race in by_race.index.get_level_values("RaceId")[:6]:
        e = cars[cars.RaceId == race].groupby("Driver")["GapError"].mean().sort_values(key=abs, ascending=False).head(4)
        lines.append(f"- {race}: " + ", ".join(f"{d} {v:+.1f}s" for d, v in e.items()))
    return "\n".join(lines) + "\n"


def main() -> None:
    if "--report" in sys.argv:
        result, cars, checks = pd.read_parquet(OUT), pd.read_parquet(CARS_OUT), pd.read_parquet(CHECKS_OUT)
    else:
        result, cars, checks = run(load_lap_table("train"))
        result.to_parquet(OUT)
        cars.to_parquet(CARS_OUT)
        checks.to_parquet(CHECKS_OUT)
    # Stage A fixed must reproduce the saved fix run exactly (same code path, old VSC).
    saved = pd.read_parquet(FIX_SAVED)
    mine = result[result.Model == "stage A fixed"].set_index(["RaceId", "Cut"])[["PosMAE", "GapMAE"]]
    theirs = saved[saved.Model == "replay"].set_index(["RaceId", "Cut"])[["PosMAE", "GapMAE"]]
    assert np.allclose(mine.sort_index(), theirs.sort_index()), "stage A fixed does not reproduce the fix run"
    text = report(result, cars, checks)
    REPORT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
