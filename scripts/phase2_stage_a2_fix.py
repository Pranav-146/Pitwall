"""Phase 2 stage A2 fix attempt (the one allowed), rules fixed in notes/decisions.md before
running.

A2 fix = fixed stage A + driver offsets from all usable pre-cut laps with fitted traffic costs
taken off (laps starting within 1s, and 1-2s, of the car ahead) + the traffic model with the
cumulative pass rule (no dirty-air loss added in the simulation) + time-based VSC.
Everything is fitted without the replayed race.

--checks: stand-alone leave-one-race-out checks of the traffic costs and the cumulative rule
(run before the replay). Default: the scored replay run. --report rebuilds the report.
"""

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import phase1_compound as pc  # noqa: E402
import phase2_stage_a2 as a2  # noqa: E402

from pitwall import evaluation as ev  # noqa: E402
from pitwall import replay as rp  # noqa: E402
from pitwall.data import REPO_ROOT  # noqa: E402
from pitwall.laptable import load_lap_table  # noqa: E402
from pitwall.models import Linear  # noqa: E402
from pitwall.openf1 import load_results  # noqa: E402

warnings.filterwarnings("ignore")
DATA = REPO_ROOT / "data" / "processed"
OUT, CARS_OUT, CHECKS_OUT = (DATA / f"phase2_stage_a2_fix{s}.parquet" for s in ("", "_cars", "_checks"))
REPORT = REPO_ROOT / "notes" / "phase2_stage_a2_fix.md"
FIX = "A2 fix"
# name: (pace, monotone, offsets, traffic, time-based VSC)
VARIANTS = {
    FIX: ("model", True, "costed", True, True),
    "pace-only": ("median", False, "all", False, True),
    "carry-forward": None,
    "stage A fixed": ("model", True, "all", False, False),
    # Diagnostics, one change at a time from "stage A fixed, time-based VSC"
    "stage A fixed, time-based VSC": ("model", True, "all", False, True),
    "offsets alone": ("model", True, "costed", False, True),
    "traffic alone": ("model", True, "all", True, True),
}
CAR_VARIANTS = [FIX, "stage A fixed, time-based VSC", "offsets alone", "traffic alone"]


def setup(table):
    wet = set(table.loc[table["is_wet"], "RaceId"])
    dry = table[~table["RaceId"].isin(wet)]
    return dry, rp.race_timelines(dry), rp.race_periods(dry)


def fold(table, dry, timelines, periods, race):
    others = dry[dry["RaceId"] != race]
    other_tl = {r: s for r, s in timelines.items() if r != race}
    model = Linear(**rp.FINAL_MODEL).fit(table[table["RaceId"] != race])
    comps = rp.fit_vsc(others, {r: p for r, p in periods.items() if r != race}, rp.fit_components(others, other_tl))
    fitted = rp.fit_traffic(rp.following_laps(others, model, other_tl))
    traffic = rp.Traffic(**{**fitted.__dict__, "dirty_air": 0.0, "rule": "cumulative",
                            "costs": rp.fit_traffic_costs(others, model)})
    return model, comps, traffic


def checks(table: pd.DataFrame) -> pd.DataFrame:
    dry, timelines, periods = setup(table)
    out = []
    for race in sorted(dry["RaceId"].unique()):
        model, _, traffic = fold(table, dry, timelines, periods, race)
        held = dry[dry["RaceId"] == race]
        use = held[ev.usable(held)].copy()
        use["Resid"] = use["LapTimeSeconds"] - model.curve(held).loc[use.index]
        use["Cost"] = rp.traffic_cost(rp.gap_ahead(held).loc[use.index], traffic.costs)
        use = use[use["Resid"].notna()]
        groups = [pd.factorize(use["LapNumber"])[0], pd.factorize(use["DriverNumber"])[0]]
        raw = ev.demean(use["Resid"].to_numpy(), groups)
        cleaned = ev.demean((use["Resid"] - use["Cost"]).to_numpy(), groups)
        f = rp.following_laps(held, model, {race: timelines[race]})
        cum = rp.predicted_passes(f, traffic, "cumulative")
        thr = rp.predicted_passes(f, traffic, "threshold")
        out.append({"RaceId": race, "Laps": len(use), "CostNear": traffic.costs[0], "CostMid": traffic.costs[1],
                    "MAENoCorrection": float(np.abs(raw).mean()), "MAECosted": float(np.abs(cleaned).mean()),
                    "Episodes": len(cum), "ActualPasses": int(cum["Actual"].sum()),
                    "CumulativePasses": int(cum["Predicted"].sum()), "ThresholdPasses": int(thr["Predicted"].sum()),
                    "CumulativeBoth": int((cum["Predicted"] & cum["Actual"]).sum()),
                    "ThresholdBoth": int((thr["Predicted"] & thr["Actual"]).sum())})
        print(race, "checked", flush=True)
    return pd.DataFrame(out)


def run(table: pd.DataFrame):
    dry, timelines, periods = setup(table)
    rows, cars = [], []
    for race in sorted(dry["RaceId"].unique()):
        model, comps, traffic = fold(table, dry, timelines, periods, race)
        held = table[table["RaceId"] == race]
        results = load_results(race // 100, race % 100)
        tl = timelines[race]
        vsc = [(a, b) for a, b, k in periods[race] if k == "VSC"]
        driver = held.groupby("DriverNumber")["Driver"].first()
        for frac in ev.CUTS:
            cut = ev.cut_lap(int(held["TotalLaps"].iloc[0]), frac)
            actual = rp.actual_state(held, results, cut, tl)
            for name, spec in VARIANTS.items():
                if spec is None:
                    pred = rp.carry_forward(held, cut, tl)
                else:
                    pace, mono, offs, use_traffic, timed = spec
                    if offs == "costed" and not use_traffic:
                        pred = _costed_no_traffic(held, cut, model, comps, tl, traffic.costs, vsc if timed else None)
                    else:
                        pred = rp.replay(held, cut, model if pace == "model" else None, comps, tl, pace=pace,
                                         monotone=mono, offsets=offs, traffic=traffic if use_traffic else None,
                                         vsc_periods=vsc if timed else None)
                rows.append({"RaceId": race, "Track": held["Track"].iloc[0], "Cut": frac, "Model": name, **rp.score(pred, actual)})
                if name in CAR_VARIANTS:
                    end = pred.loc[actual["finish"]["Lap"]]
                    lead = actual["finish"]["LeadLap"]
                    both = lead.index.intersection(end.dropna().index)
                    err = (end[both] - end[both].min()) - (lead[both] - lead[both].min())
                    cars += [{"RaceId": race, "Cut": frac, "Model": name, "DriverNumber": d, "Driver": driver.get(d),
                              "GapError": e} for d, e in err.items()]
        print(race, "done", flush=True)
    return pd.DataFrame(rows), pd.DataFrame(cars)


def _costed_no_traffic(held, cut, model, comps, tl, costs, vsc):
    """Costed offsets without the traffic simulation: a traffic object that never applies (an
    empty window) carries the costs into the offsets."""
    carrier = rp.Traffic(window=-1.0, costs=costs)
    return rp.replay(held, cut, model, comps, tl, pace="model", monotone=True, offsets="costed", traffic=carrier, vsc_periods=vsc)


def traffic_slope(table: pd.DataFrame, cars: pd.DataFrame) -> pd.DataFrame:
    t = table.copy()
    t["GapAhead"] = rp.gap_ahead(t)
    shares = []
    for (race, frac), _ in cars.groupby(["RaceId", "Cut"]):
        h = t[t["RaceId"] == race]
        cut = ev.cut_lap(int(h["TotalLaps"].iloc[0]), frac)
        u = h[ev.usable(h) & (h["LapNumber"] < cut)]
        s = (u["GapAhead"] < rp.CLEAN_GAP).groupby(u["DriverNumber"]).mean()
        shares.append(pd.DataFrame({"RaceId": race, "Cut": frac, "DriverNumber": s.index, "Share": s.values}))
    c = cars.merge(pd.concat(shares), on=["RaceId", "Cut", "DriverNumber"])
    out = []
    for name, g in c.groupby("Model"):
        grp = g.groupby(["RaceId", "Cut"])
        e = g["GapError"] - grp["GapError"].transform("mean")
        s = g["Share"] - grp["Share"].transform("mean")
        out.append({"Model": name, "Slope (s per share)": (e * s).sum() / (s * s).sum(), "Within-race corr": np.corrcoef(e, s)[0, 1]})
    return pd.DataFrame(out).set_index("Model")


def report(result, cars, chk, table) -> str:
    c = chk
    d_cost = c["MAECosted"] - c["MAENoCorrection"]
    lines = ["# Phase 2 stage A2 fix attempt: cumulative pass rule + traffic-costed offsets", "",
             "31 dry training races, cuts at 25% and 50%, hindsight mode, everything fitted without the "
             "replayed race. Negative difference = A2 fix better.", "",
             "## Component checks (leave one race out, before the replay run)", "",
             f"Traffic costs (fitted per fold): within 1s {c.CostNear.median():+.3f}s (folds {c.CostNear.min():+.3f} to "
             f"{c.CostNear.max():+.3f}), 1-2s {c.CostMid.median():+.3f}s ({c.CostMid.min():+.3f} to {c.CostMid.max():+.3f}). "
             f"On held-out usable laps, MAE of the residual after lap and driver effects: {c.MAECosted.mean():.4f} with the "
             f"costs taken off vs {c.MAENoCorrection.mean():.4f} without: diff {d_cost.mean():+.4f} ± "
             f"{d_cost.std(ddof=1) / np.sqrt(len(d_cost)):.4f}, better in {int((d_cost < 0).sum())}/{len(d_cost)} races.", ""]
    for rule in ("Cumulative", "Threshold"):
        err = (c[f"{rule}Passes"] - c["ActualPasses"])
        lines.append(f"{rule} rule on the actual following episodes ({int(c.Episodes.sum())} episodes): "
                     f"{int(c[f'{rule}Passes'].sum())} predicted passes vs {int(c.ActualPasses.sum())} actual; "
                     f"{int(c[f'{rule}Both'].sum())} predicted where a pass happened; per-race count MAE "
                     f"{err.abs().mean():.2f}, mean error {err.mean():+.2f}.")
    lines.append("")

    rows, ok = [], True
    for metric in ("PosMAE", "GapMAE", "MidGapMAE", "Spearman"):
        for base in ["pace-only", "carry-forward", "stage A fixed"]:
            r = a2.paired(result, metric, FIX, base)
            rule = r.pop("_pass") if metric in ("PosMAE", "GapMAE") and base != "stage A fixed" else None
            if rule is None:
                r.pop("_pass", None)
            else:
                ok &= rule
            rows.append({"Metric": metric, "Baseline": base, **r, "Rule": {True: "pass", False: "FAIL", None: "-"}[rule]})
    lines += ["## A2 fix against the baselines", "", pc.plain(pd.DataFrame(rows).set_index(["Metric", "Baseline"])), "",
              f"**Stage A2 fix: {'PASS' if ok else 'FAIL'}**.", ""]

    base = "stage A fixed, time-based VSC"
    diag = []
    for metric in ("PosMAE", "GapMAE"):
        for m in ("offsets alone", "traffic alone", FIX):
            r = a2.paired(result, metric, m, base)
            r.pop("_pass")
            diag.append({"Metric": metric, "Change from fixed stage A": m, **r})
    lines += ["## Diagnostics, one change at a time (explanation only)", "",
              f"Against `{base}` (fixed stage A with the same time-based VSC).", "",
              pc.plain(pd.DataFrame(diag).set_index(["Metric", "Change from fixed stage A"])), "",
              "Slope of the finish gap error on the share of pre-cut usable laps within 2s of the car ahead "
              "(within race and cut; fixed stage A was 15.7s, first A2 19.4s):", "",
              pc.plain(traffic_slope(table, cars)), ""]

    means = result.groupby("Model")[["PosMAE", "GapMAE", "MidGapMAE"]].mean().reindex(list(VARIANTS))
    lines += ["All variants, mean over races:", "", pc.plain(means.rename_axis("Model")), ""]
    by_race = result.groupby(["RaceId", "Track", "Model"])[["PosMAE", "GapMAE"]].mean().unstack("Model")
    keep = [(m, k) for m in ("PosMAE", "GapMAE") for k in (FIX, "stage A fixed", "pace-only", "carry-forward")]
    by_race = by_race[keep]
    by_race.columns = [f"{m} {k}" for m, k in by_race.columns]
    by_race = by_race.sort_values(f"GapMAE {FIX}", ascending=False)
    lines += ["## Per race (worst A2 fix gap error first)", "", pc.plain(by_race.reset_index()), "",
              "## Worst races: largest per-car finish gap errors (A2 fix)", ""]
    fx = cars[cars.Model == FIX]
    for race in by_race.index.get_level_values("RaceId")[:6]:
        e = fx[fx.RaceId == race].groupby("Driver")["GapError"].mean().sort_values(key=abs, ascending=False).head(4)
        lines.append(f"- {race}: " + ", ".join(f"{d} {v:+.1f}s" for d, v in e.items()))
    return "\n".join(lines) + "\n"


def main() -> None:
    table = load_lap_table("train")
    if "--checks" in sys.argv:
        chk = checks(table)
        chk.to_parquet(CHECKS_OUT)
        print(chk.sum(numeric_only=True))
        return
    chk = pd.read_parquet(CHECKS_OUT)
    if "--report" in sys.argv:
        result, cars = pd.read_parquet(OUT), pd.read_parquet(CARS_OUT)
    else:
        result, cars = run(table)
        result.to_parquet(OUT)
        cars.to_parquet(CARS_OUT)
    saved = pd.read_parquet(DATA / "phase2_stage_a_fix.parquet")
    mine = result[result.Model == "stage A fixed"].set_index(["RaceId", "Cut"])[["PosMAE", "GapMAE"]].sort_index()
    theirs = saved[saved.Model == "replay"].set_index(["RaceId", "Cut"])[["PosMAE", "GapMAE"]].sort_index()
    assert np.allclose(mine, theirs), "stage A fixed does not reproduce the fix run"
    text = report(result, cars, chk, table)
    REPORT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
