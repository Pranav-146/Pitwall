"""Phase 1 compound check: are compound gaps identified by the training races?

1. Ablation: the linear model as is vs every lap treated as one compound ("linear, no compound").
2. One configuration (q=1, rain=0, track=0.5, C5 pooled into C4) on every metric.
3. One time-boxed attempt: race slopes and race-specific compound gaps partially pooled by
   ridge penalties, C-number and S/M/H versions, shrinkage picked by CV on stop steps.
   Judged against "linear, no compound" on stops that change compound.

Fixed in-race settings throughout: shrink 10,000, within-stint update, driver prior weight 0.
Leave-one-race-out over the 35 training races only. Writes notes/phase1_compound.md.
Pass --report to rebuild the report from the saved CV results.
"""

import sys

import numpy as np
import pandas as pd

from pitwall import cv
from pitwall.data import REPO_ROOT
from pitwall.laptable import load_lap_table
from pitwall.models import AverageSlope, Flat, FuelOnly, Linear

OUT = REPO_ROOT / "data" / "processed" / "phase1_compound.parquet"
REPORT = REPO_ROOT / "notes" / "phase1_compound.md"
SHRINK, PRIOR = 10000.0, 0.0
RACE_RIDGES = (3000.0, 20000.0, 100000.0)
GAP_RIDGES = (None, 10.0, 60.0, 400.0)
BASE = dict(quadratic=True, include_rain=False)


def linear(name, **kw):
    settings = {"track_weight": kw.pop("track_weight", 0.5)}
    return cv.Spec(name, lambda kw=kw: Linear(**BASE, **kw), settings, absolute=True)


def pooled_name(compounds, race_ridge, gap_ridge):
    gap = "none" if gap_ridge is None else f"{gap_ridge:g}"
    return f"pooled {compounds} race={race_ridge:g} gap={gap}"


def specs() -> list[cv.Spec]:
    out = [
        cv.Spec("flat", Flat), cv.Spec("fuel_only", FuelOnly), cv.Spec("avg_slope", AverageSlope),
        linear("linear raw (C5 separate)", pool_c5=False),
        linear("linear, no compound", compounds="none"),
        linear("linear", pool_c5=True),
        # Attribution control: the pooling with no compound terms.
        linear("pooled none race=3000", compounds="none", race_ridge=3000.0, track_weight=1.0),
    ]
    for compounds in ("cnumber", "sms"):
        for rr in RACE_RIDGES:
            for gr in GAP_RIDGES:
                out.append(
                    linear(pooled_name(compounds, rr, gr), compounds=compounds, race_ridge=rr,
                           gap_ridge=gr, track_weight=1.0)
                )
    return out


def per_race(result: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Per-race MAE for one metric, one column per model."""
    r = result
    if metric == "degradation, pre-race":
        rows = r[(r.Metric == "degradation") & (r.Mode == "pre") & (r.Cut == "all")]
    elif metric == "degradation, in-race":
        rows = r[(r.Metric == "degradation") & (r.Mode == "in") & (r.Cut != "all")
                 & (r.Shrink == SHRINK) & (r.SameLap == False)]  # noqa: E712
    elif metric.startswith("stop step"):
        rows = r[(r.Metric == "step") & (r.Mode == "pre") & (r.Cut == "all")]
        change = rows["Compound"].str.split(">").str[0] != rows["Compound"].str.split(">").str[1]
        if metric == "stop step, compound change":
            rows = rows[change]
        elif metric == "stop step, same compound":
            rows = rows[~change]
    elif metric == "absolute":
        rows = r[(r.Metric == "absolute") & (r.Cut != "all")
                 & (((r.Shrink == SHRINK) & (r.SameLap == False) & (r.PriorLaps == PRIOR))  # noqa: E712
                    | r.Model.isin(["naive", "naive_fuel"]))]
    else:
        raise ValueError(metric)
    # Per race and cut first, then the mean over cuts, so each cut counts equally.
    sums = rows.groupby(["Model", "RaceId", "Cut"])[["SumAbs", "Laps"]].sum()
    mae = (sums["SumAbs"] / sums["Laps"]).groupby(["Model", "RaceId"]).mean()
    return mae.unstack("Model")


METRICS = ["degradation, pre-race", "degradation, in-race", "stop step", "stop step, compound change",
           "stop step, same compound", "absolute"]


def counts(result: pd.DataFrame, metric: str) -> str:
    r = result[result.Model == "flat"] if metric != "absolute" else result[result.Model == "naive_fuel"]
    if metric.startswith("degradation"):
        mode, cut = ("pre", ["all"]) if "pre" in metric else ("in", ["0.25", "0.5"])
        rows = r[(r.Metric == "degradation") & (r.Mode == mode) & r.Cut.isin(cut)]
        if mode == "in":
            rows = rows[(rows.Shrink == SHRINK) & (rows.SameLap == False)]  # noqa: E712
        return f"{int(rows.Laps.sum())} laps"
    if metric.startswith("stop step"):
        rows = r[(r.Metric == "step") & (r.Mode == "pre") & (r.Cut == "all")]
        change = rows["Compound"].str.split(">").str[0] != rows["Compound"].str.split(">").str[1]
        rows = rows[change] if "change" in metric else rows[~change] if "same" in metric else rows
        return f"{int(rows.Laps.sum())} stops"
    rows = r[(r.Metric == "absolute") & (r.Cut != "all")]
    return f"{int(rows.Laps.sum())} laps"


def compare(wide: pd.DataFrame, model: str, baseline: str) -> dict:
    d = (wide[model] - wide[baseline]).dropna()
    return {
        "Mean diff": d.mean(), "SE": d.std(ddof=1) / np.sqrt(len(d)), "Median diff": d.median(),
        "Races better": f"{int((d < 0).sum())}/{len(d)}",
    }


def plain(df: pd.DataFrame) -> str:
    df = df.reset_index()
    lines = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(f"{v:.3f}" if isinstance(v, (float, np.floating)) else str(v) for v in row) + " |"
              for row in df.itertuples(index=False)]
    return "\n".join(lines)


def report(result: pd.DataFrame) -> str:
    wide = {m: per_race(result, m) for m in METRICS}
    lines = ["# Phase 1 compound check", "",
             "Leave-one-race-out over the 35 training races; test races not used. In-race: shrink "
             "10,000, within-stint update; absolute: same, driver prior weight 0. MAE in seconds, "
             "mean over races (each race's two cuts averaged). Differences are per race, paired; "
             "negative = better.", ""]

    # 1. Ablation.
    rows = []
    for m in METRICS:
        w = wide[m]
        a, b = "linear raw (C5 separate)", "linear, no compound"
        rows.append({"Metric": m, "Count": counts(result, m), "With compound": w[a].mean(),
                     "No compound": w[b].mean(), **compare(w, a, b)})
    lines += ["## 1. Ablation: compound terms on vs off", "",
              "linear q=1, rain=0, track=0.5, C5 separate (the configuration as first fitted). "
              "Difference = with minus without compound terms.", "",
              plain(pd.DataFrame(rows).set_index("Metric")), ""]

    # 2. One configuration, every metric.
    rows = []
    for m in METRICS:
        w = wide[m]
        base = "naive_fuel" if m == "absolute" else "flat"
        others = {"linear": "linear", "no compound": "linear, no compound", "flat/naive+fuel": base}
        if m != "absolute":
            others.update({"fuel_only": "fuel_only", "avg_slope": "avg_slope"})
        row = {"Metric": m, "Count": counts(result, m)}
        row.update({k: w[v].mean() for k, v in others.items()})
        for ref_name, ref in (("vs baseline", base), ("vs no compound", "linear, no compound")):
            c = compare(w, "linear", ref)
            row[f"{ref_name}: mean"] = c["Mean diff"]
            row[f"{ref_name}: median"] = c["Median diff"]
            row[f"{ref_name}: better"] = c["Races better"]
        rows.append(row)
    lines += ["## 2. One configuration on every metric", "",
              "linear = q=1, rain=0, track=0.5, C5 pooled into C4. Baseline is flat, or naive + "
              "fixed fuel for absolute.", "", plain(pd.DataFrame(rows).set_index("Metric")), ""]

    # 3. Partial pooling.
    names = [s.name for s in specs() if s.name.startswith("pooled")]
    grid = pd.DataFrame({m: wide[m][names].mean() for m in METRICS})
    pick_c = grid.loc[[n for n in names if " cnumber " in n], "stop step"].idxmin()
    pick_s = grid.loc[[n for n in names if " sms " in n], "stop step"].idxmin()
    lines += ["## 3. Partial pooling", "",
              "Race slopes and (optionally) race-specific compound gaps shrunk by ridge penalties; "
              "track weight 1.0, since the pooling now does the shrinking. Mean per-race MAE:", "",
              plain(grid.rename_axis("Model")), "",
              f"Picked by CV on all stop steps: C-number `{pick_c}`, S/M/H `{pick_s}`.", ""]
    rows = []
    for pick in (pick_c, pick_s):
        for m in METRICS:
            row = {"Model": pick, "Metric": m, "Count": counts(result, m), "MAE": wide[m][pick].mean(),
                   "No compound": wide[m]["linear, no compound"].mean()}
            row.update(compare(wide[m], pick, "linear, no compound"))
            rows.append(row)
    lines += ["Against linear, no compound:", "", plain(pd.DataFrame(rows).set_index(["Model", "Metric"])), ""]
    control = "pooled none race=3000"
    rows = []
    for m in METRICS:
        row = {"Metric": m, "Control MAE": wide[m][control].mean()}
        row.update({f"C-number pick vs control: {k}": v for k, v in compare(wide[m], pick_c, control).items()})
        row.update({f"control vs no compound: {k}": v for k, v in compare(wide[m], control, "linear, no compound").items()})
        rows.append(row)
    lines += ["Attribution control: the same race-slope pooling (3,000, track weight 1.0) with no "
              "compound terms.", "", plain(pd.DataFrame(rows).set_index("Metric")), ""]

    # Compound-change stops by kind, pick vs no compound.
    steps = result[(result.Metric == "step") & (result.Mode == "pre") & (result.Cut == "all")]
    steps = steps[steps.Model.isin([pick_c, pick_s, "linear", "linear, no compound"])]
    by_kind = steps.groupby(["Compound", "Model"])[["SumAbs", "Laps"]].sum()
    by_kind = (by_kind["SumAbs"] / by_kind["Laps"]).unstack("Model")
    by_kind["Stops"] = steps[steps.Model == "linear"].groupby("Compound")["Laps"].sum()
    lines += ["Stop step MAE by compound change (stops pooled):", "", plain(by_kind), ""]
    return "\n".join(lines) + "\n"


def main() -> None:
    if "--report" not in sys.argv:
        table = load_lap_table("train")
        result = cv.run(table, specs())
        OUT.parent.mkdir(parents=True, exist_ok=True)
        result.to_parquet(OUT, index=False)
    result = pd.read_parquet(OUT)
    text = report(result)
    REPORT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
