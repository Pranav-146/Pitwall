"""Summarise the Phase 1 CV run into notes/phase1_cv_linear.md.

Settings are picked on the all-35 run by mean per-race MAE, averaged over both cut laps where
a model has in-race settings. The same picks are then shown in every breakdown. Differences
against a baseline are paired by race.
"""

import sys

import numpy as np
import pandas as pd

from pitwall import cv
from pitwall.data import REPO_ROOT
from pitwall.laptable import load_lap_table
from pitwall.models import AverageSlope, Flat, FuelOnly, Linear

RESULTS = REPO_ROOT / "data" / "processed" / "phase1_cv_linear.parquet"
REPORT = REPO_ROOT / "notes" / "phase1_cv_linear.md"
KEYS = ["Shrink", "SameLap", "PriorLaps"]


def fuel_note(model: str) -> str:
    if model.startswith("linear"):
        return Linear.FUEL
    return {"flat": Flat.FUEL, "fuel_only": FuelOnly.FUEL, "avg_slope": AverageSlope.FUEL,
            "naive": "driver's recent laps", "naive_fuel": "recent laps + fixed fuel"}[model]


def races(result: pd.DataFrame, **filters) -> pd.DataFrame:
    table = cv.per_race(result)
    for column, value in filters.items():
        table = table[table[column] == value] if not isinstance(value, list) else table[table[column].isin(value)]
    return table


def pick(result: pd.DataFrame, metric: str, mode: str) -> pd.DataFrame:
    """Best settings per model for a metric and mode, by mean per-race MAE over both cuts."""
    table = races(result, Metric=metric, Mode=mode, Cut=["0.25", "0.5"])
    score = table.groupby(["Model", *KEYS, "Cut"])["MAE"].mean().groupby(["Model", *KEYS]).mean()
    best = score.groupby("Model").idxmin()
    return pd.DataFrame(list(best), columns=["Model", *KEYS]).set_index("Model")


def select(table: pd.DataFrame, choice: pd.DataFrame) -> pd.DataFrame:
    merged = table.merge(choice.reset_index(), on=["Model", *KEYS])
    return merged


def describe(table: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    def one(g):
        return pd.Series(
            {
                "Race MAE": g["MAE"].mean(),
                "SE": g["MAE"].std(ddof=1) / np.sqrt(len(g)) if len(g) > 1 else np.nan,
                "Pooled MAE": g["SumAbs"].sum() / g["Laps"].sum(),
                "Laps": int(g["Laps"].sum()),
                "Races": g["RaceId"].nunique(),
            }
        )
    return table.groupby(by).apply(one, include_groups=False)


def paired(table: pd.DataFrame, baseline: str, by: list[str]) -> pd.DataFrame:
    """Mean per-race MAE difference against `baseline` (negative = better), with SE and wins.
    A race's MAE is first averaged over anything not in `by` (e.g. the two cuts)."""
    others = [b for b in by if b != "Model"]
    wide = table.groupby([*others, "RaceId", "Model"])["MAE"].mean().unstack("Model")
    diff = wide.sub(wide[baseline], axis=0).stack().rename("Diff").reset_index()
    out = diff.groupby(by)["Diff"].agg(
        mean="mean", SE=lambda d: d.std(ddof=1) / np.sqrt(len(d)), better=lambda d: int((d < 0).sum()), Races="size"
    )
    return out.rename(columns={"mean": f"vs {baseline}", "better": "Races better"})


def fmt(df: pd.DataFrame) -> str:
    """Markdown table without the tabulate dependency."""
    df = df.reset_index()
    def cell(v):
        if isinstance(v, float):
            return "" if np.isnan(v) else (f"{v:.0f}" if v.is_integer() and abs(v) > 50 else f"{v:.3f}")
        return str(v)
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    rule = "|" + "---|" * len(df.columns)
    body = ["| " + " | ".join(cell(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join([head, rule, *body])


def wear_curves(model: Linear, table: pd.DataFrame) -> pd.DataFrame:
    rows = table[table["input_ok"] & table["rain_ok"] & table["CNumber"].notna()]
    out = {}
    keys = model._key(rows)
    for k in model.keys:
        ages = rows.loc[keys == k, "TyreLife"]
        p95 = ages.quantile(0.95)
        curve = {}
        for a in (1, 5, 10, 15, 20, 25, 30, 40):
            v = model.offset[k] + model.slope[k] * a + model.curvature[k] * a * a
            curve[f"age {a}"] = f"{v:+.2f}" + ("*" if a > p95 else "")
        curve["laps"] = len(ages)
        curve["age p95"] = int(p95)
        out[f"C{k}" + ("+C5" if k == 4 and model.pool_c5 else "")] = curve
    return pd.DataFrame(out).T


def main() -> None:
    result = pd.read_parquet(RESULTS)
    full = result[result["Config"] == "all35"]
    lines = ["# Phase 1 CV: baselines and linear model", "",
             "Leave-one-race-out over the 35 training races. Test races not used. "
             "Settings picked on the all-35 run by mean per-race MAE. MAE in seconds. "
             "In settings tables, -1 means the setting does not apply.", ""]

    # 1. Degradation, pre-race, whole race.
    deg = races(full, Metric="degradation", Mode="pre", Cut="all")
    t = describe(deg, ["Model"])
    t["Fuel in prediction"] = [fuel_note(m) for m in t.index]
    lines += ["## Degradation error, pre-race, all scored laps", "", fmt(t.sort_values("Race MAE")), "",
              fmt(paired(deg, "flat", ["Model"]).sort_values("vs flat")), ""]

    # 2. Degradation at the cuts, pre-race vs in-race.
    choice = pick(full, "degradation", "in")
    lines += ["## Degradation error from the cut lap on", "", "In-race settings picked:", "", fmt(choice), ""]
    pre = races(full, Metric="degradation", Mode="pre", Cut=["0.25", "0.5"]).assign(Mode="pre")
    inr = select(races(full, Metric="degradation", Mode="in", Cut=["0.25", "0.5"]), choice).assign(Mode="in")
    both = pd.concat([pre, inr])
    both["Model+mode"] = both["Model"] + " / " + both["Mode"]
    lines += [fmt(describe(both, ["Cut", "Model+mode"])), ""]
    both_p = both.assign(Model=both["Model+mode"])
    lines += ["Paired against flat / pre at the same cut:", "",
              fmt(paired(both_p, "flat / pre", ["Cut", "Model"])), ""]

    # 3. Stop steps.
    steps = races(full, Metric="step", Mode="pre", Cut="all")
    lines += ["## Stop step error, pre-race, all stops", "",
              "Actual step fuel-corrected at 3s per race; predicted steps are fuel-free. "
              "In step tables, Laps counts stops.", "",
              fmt(describe(steps, ["Model"]).sort_values("Race MAE")), "",
              fmt(paired(steps, "flat", ["Model"]).sort_values("vs flat")), ""]
    by_kind = cv.per_race(full, by=["Compound"])
    by_kind = by_kind[(by_kind["Metric"] == "step") & (by_kind["Mode"] == "pre") & (by_kind["Cut"] == "all")]
    keep = ["flat", "avg_slope", "linear q=0 rain=0 track=1.0", "linear q=1 rain=0 track=1.0"]
    lines += ["By compound change (stops pooled):", "",
              fmt(describe(by_kind[by_kind["Model"].isin(keep)], ["Compound", "Model"])), ""]

    # 4. Absolute.
    absolute = races(full, Metric="absolute", Mode="in", Cut=["0.25", "0.5"])
    achoice = pick(full, "absolute", "in")
    asel = select(absolute, achoice)
    lines += ["## Absolute lap time from the cut lap on", "",
              "Conditional on the actual stops and compounds after the cut.", "",
              "Settings picked:", "", fmt(achoice), "",
              fmt(describe(asel, ["Cut", "Model"])), "",
              "Paired against the naive baseline with a fixed fuel trend:", "",
              fmt(paired(asel, "naive_fuel", ["Cut", "Model"])), ""]

    # 5. Breakdowns for the linear pick and the baselines.
    linear_pick = describe(inr[inr["Model"].str.startswith("linear")], ["Model"])["Race MAE"].idxmin()
    lines += [f"## Breakdowns (degradation, in-race, cuts pooled): {linear_pick} vs baselines", ""]
    shown = ["flat", "fuel_only", "avg_slope", linear_pick]
    known = full.groupby("RaceId")["KnownTrack"].first()
    sub = inr[inr["Model"].isin(shown)].assign(Track=lambda d: np.where(d["RaceId"].map(known), "known", "new"))
    lines += ["Known vs new track:", "", fmt(describe(sub, ["Track", "Model"])), ""]

    dry_cfg = result[result["Config"] == "dry31"]
    dry_ids = sorted(dry_cfg["RaceId"].unique())
    in_dry = select(races(dry_cfg, Metric="degradation", Mode="in", Cut=["0.25", "0.5"]), choice)
    on31 = inr[inr["RaceId"].isin(dry_ids)]
    lines += ["Wet-tyre races: all 35 vs trained and scored without the 4 (31), and the all-35 "
              "models scored on the 31 only:", "",
              fmt(pd.concat({"all35": describe(inr[inr["Model"].isin(shown)], ["Model"]),
                             "all35 on 31": describe(on31[on31["Model"].isin(shown)], ["Model"]),
                             "dry31": describe(in_dry[in_dry["Model"].isin(shown)], ["Model"])})), ""]

    comp = select(
        cv.per_race(full, by=["Compound"]).query("Metric == 'degradation' and Mode == 'in'"), choice
    )
    comp = comp[comp["Model"].isin(shown) & comp["Cut"].isin(["0.25", "0.5"])]
    lines += ["By compound:", "", fmt(describe(comp, ["Compound", "Model"])), ""]

    rain = inr[inr["Model"].str.contains("q=1") & inr["Model"].str.endswith("track=1.0")]
    lines += ["Rain-reported ablation (training laps only; scoring never includes them):", "",
              fmt(paired(rain, "linear q=1 rain=0 track=1.0", ["Model"])), ""]

    table = load_lap_table("train")
    lines += ["## Linear model wear curves (all 35 races, quadratic)", "",
              "Compound offset + wear vs C3 at age 0, in seconds. * = beyond the 95th "
              "percentile of observed age for that C-number.", "",
              fmt(wear_curves(Linear().fit(table), table)), ""]
    model = Linear().fit(table)
    lines += [f"Fuel + track evolution over a full race: {model.fuel_seconds:.2f}s. "
              f"Race slope SD: {model.race_slope.std():.3f} s/lap.", ""]

    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
