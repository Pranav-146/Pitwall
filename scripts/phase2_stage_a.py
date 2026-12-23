"""Phase 2 stage A: deterministic hindsight replay from the 25% and 50% cuts on the dry
training races, against carry-forward and pace-only baselines. Rules fixed in
notes/decisions.md before the first scored run.

For each replayed race, the tyre model is fitted on the other 34 training races and the
components (pit loss, neutralised-lap pace, SC spacing) on the other 30 dry training races.
Writes notes/phase2_stage_a.md and data/processed/phase2_stage_a.parquet. --report rebuilds
the report from the saved results. --fix runs the one fix attempt (total wear non-decreasing
in tyre age, `monotone=True`) and writes the *_fix outputs instead.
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

warnings.filterwarnings("ignore", category=pd.errors.PerformanceWarning)
FIX = "--fix" in sys.argv
SUFFIX = "_fix" if FIX else ""
OUT = REPO_ROOT / "data" / "processed" / f"phase2_stage_a{SUFFIX}.parquet"
CARS_OUT = REPO_ROOT / "data" / "processed" / f"phase2_stage_a{SUFFIX}_cars.parquet"
REPORT = REPO_ROOT / "notes" / f"phase2_stage_a{SUFFIX}.md"
MODELS = ["replay", "pace-only", "carry-forward"]
RULE_METRICS = ["PosMAE", "GapMAE"]


def run(table: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    wet = set(table.loc[table["is_wet"], "RaceId"])
    dry = table[~table["RaceId"].isin(wet)]
    timelines = rp.race_timelines(dry)
    rows, cars = [], []
    for race in sorted(dry["RaceId"].unique()):
        held = table[table["RaceId"] == race]
        model = Linear(**rp.FINAL_MODEL).fit(table[table["RaceId"] != race])
        comps = rp.fit_components(dry[dry["RaceId"] != race], {r: s for r, s in timelines.items() if r != race})
        results = load_results(race // 100, race % 100)
        tl = timelines[race]
        for frac in ev.CUTS:
            cut = ev.cut_lap(int(held["TotalLaps"].iloc[0]), frac)
            actual = rp.actual_state(held, results, cut, tl)
            preds = {
                "replay": rp.replay(held, cut, model, comps, tl, monotone=FIX),
                "pace-only": rp.replay(held, cut, None, comps, tl, pace="median"),
                "carry-forward": rp.carry_forward(held, cut, tl),
            }
            after = tl[tl.index >= cut]
            for name, pred in preds.items():
                rows.append({"RaceId": race, "Track": held["Track"].iloc[0], "Cut": frac, "CutLap": cut,
                             "Model": name, "SCAfter": int((after == "SC").sum()), "VSCAfter": int((after == "VSC").sum()),
                             "RedAfter": bool((after == "RED").any()), **rp.score(pred, actual)})
                if name == "replay":
                    end = pred.loc[actual["finish"]["Lap"]]
                    lead = actual["finish"]["LeadLap"]
                    both = lead.index.intersection(end.dropna().index)
                    err = (end[both] - end[both].min()) - (lead[both] - lead[both].min())
                    driver = held.groupby("DriverNumber")["Driver"].first()
                    cars += [{"RaceId": race, "Cut": frac, "DriverNumber": d, "Driver": driver.get(d), "GapError": e}
                             for d, e in err.items()]
        print(race, "done", flush=True)
    return pd.DataFrame(rows), pd.DataFrame(cars)


def per_race(result: pd.DataFrame, metric: str) -> pd.DataFrame:
    return result.groupby(["RaceId", "Model"])[metric].mean().unstack("Model")


def report(result: pd.DataFrame, cars: pd.DataFrame) -> str:
    lines = [f"# Phase 2 stage A{' fix attempt: total wear non-decreasing in tyre age' if FIX else ''}: deterministic replay (hindsight mode)", "",
             "Dry training races, cuts at 25% and 50% distance, each race the mean of its two cuts. "
             "Hindsight mode: actual stops, compounds, tyre ages and SC/VSC/red timeline; everything "
             "else predicted. Tyre model fitted without the race (other 34 training races), "
             "components without it (other 30 dry training races). Position error over classified "
             "finishers running at the cut; gap error over lead-lap finishers (at a red flag after "
             "the cut: all running cars, scored at the flag). Negative difference = replay better.", ""]
    rows, ok = [], True
    for metric in ("PosMAE", "GapMAE", "MidGapMAE", "Spearman"):
        wide = per_race(result, metric)
        for base in ("pace-only", "carry-forward"):
            if metric == "Spearman":
                d = -(wide["replay"] - wide[base]).dropna()  # higher is better: flip so negative = better
            else:
                d = (wide["replay"] - wide[base]).dropna()
            se = d.std(ddof=1) / np.sqrt(len(d))
            better, n = int((d < 0).sum()), len(d)
            rule = None
            if metric in RULE_METRICS:
                rule = d.mean() < -2 * se and better >= 0.6 * n
                ok &= rule
            rows.append({"Metric": metric, "Baseline": base, "Replay": wide["replay"].mean(), "Baseline value": wide[base].mean(),
                         "Mean diff": d.mean(), "SE": se, "Median diff": d.median(), "Races better": f"{better}/{n}",
                         "Rule": {True: "pass", False: "FAIL", None: "-"}[rule]})
    lines += ["## Against the baselines", "", "Spearman differences are sign-flipped so negative = replay better.", "",
              pc.plain(pd.DataFrame(rows).set_index(["Metric", "Baseline"])), "",
              f"**Stage A: {'PASS' if ok else 'FAIL'}** (rule: both baselines beaten on position and finish gap "
              "error by more than 2 SE, in at least 60% of races).", ""]

    by_race = result.groupby(["RaceId", "Track", "Model"])[["PosMAE", "GapMAE", "MidGapMAE"]].mean().unstack("Model")
    by_race.columns = [f"{m} {k}" for m, k in by_race.columns]
    info = result[result.Model == "replay"].groupby("RaceId").agg(SC=("SCAfter", "max"), VSC=("VSCAfter", "max"),
                                                                    Red=("RedAfter", "any"), LeadLap=("LeadLapCars", "mean"))
    by_race = by_race.join(info, on="RaceId").sort_values("GapMAE replay", ascending=False)
    keep = [c for c in by_race.columns if c.split()[-1] in ("replay", "pace-only", "carry-forward") or c in info.columns]
    lines += ["## Per race (sorted by replay gap error, worst first)", "",
              "SC / VSC = laps under each after the 25% cut; Red = red flag after a cut.", "",
              pc.plain(by_race[keep].reset_index()), ""]

    worst = by_race.index.get_level_values("RaceId")[:5]
    lines += ["## Worst races: largest per-car finish gap errors (replay)", ""]
    for race in worst:
        c = cars[cars.RaceId == race].groupby("Driver")["GapError"].mean().sort_values(key=abs, ascending=False).head(4)
        lines.append(f"- {race}: " + ", ".join(f"{d} {e:+.1f}s" for d, e in c.items()))
    return "\n".join(lines) + "\n"


def main() -> None:
    if "--report" in sys.argv:
        result, cars = pd.read_parquet(OUT), pd.read_parquet(CARS_OUT)
    else:
        result, cars = run(load_lap_table("train"))
        result.to_parquet(OUT)
        cars.to_parquet(CARS_OUT)
    text = report(result, cars)
    REPORT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
