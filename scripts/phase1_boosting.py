"""Phase 1 LightGBM attempt (one time-boxed run, rules fixed in notes/decisions.md beforehand).

Base: "linear, no compound" with race slopes pooled at ridge 3,000, track weight 1.0 (the
"pooled none race=3000" control). LightGBM fits out-of-fold residuals of that base, nested
inside each outer fold (`pitwall.boosting`). 12 settings, picked by the sum of mean stop step
and mean pre-race degradation MAE, then judged against the base by the fixed win rule.

Also: the wear-curve check, and the signed stop residuals by compound change (the Phase 2
compound-gap evidence). Leave-one-race-out over the 35 training races only. Writes
notes/phase1_boosting.md. Pass --report to rebuild the report from saved CV results.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import phase1_compound as pc  # noqa: E402

from pitwall import cv  # noqa: E402
from pitwall import evaluation as ev  # noqa: E402
from pitwall.boosting import SETTINGS, Boosted  # noqa: E402
from pitwall.data import REPO_ROOT  # noqa: E402
from pitwall.laptable import load_lap_table  # noqa: E402
from pitwall.models import Linear  # noqa: E402

OUT = REPO_ROOT / "data" / "processed" / "phase1_boosting.parquet"
REPORT = REPO_ROOT / "notes" / "phase1_boosting.md"
BASE_KW = dict(compounds="none", quadratic=True, include_rain=False, race_ridge=3000.0)
BASE = "pooled none race=3000"
NO_COMPOUND = "linear, no compound"
WIN_METRICS = ["stop step", "degradation, pre-race"]
BOOT = 2000


def boosted_name(i: int) -> str:
    leaves, child, trees = SETTINGS[i]
    return f"lgbm leaves={leaves} child={child} trees={trees}"


def specs() -> list[cv.Spec]:
    out = [
        cv.Spec("flat", pc.Flat),
        pc.linear(NO_COMPOUND, compounds="none"),
        pc.linear(BASE, compounds="none", race_ridge=3000.0, track_weight=1.0),
    ]
    for i in range(len(SETTINGS)):
        out.append(cv.Spec(boosted_name(i), lambda: Boosted(BASE_KW, 1.0), {"setting": i}, absolute=True))
    return out


def win_rule(wide: dict, model: str) -> tuple[bool, list[dict]]:
    rows, ok = [], True
    for m in pc.METRICS:
        c = pc.compare(wide[m], model, BASE)
        n_better, n = map(int, c["Races better"].split("/"))
        if m in WIN_METRICS:
            passed = c["Mean diff"] < -2 * c["SE"] and n_better >= 0.6 * n
            ok &= passed
        elif m == "absolute":
            passed = c["Mean diff"] <= c["SE"]
            ok &= passed
        else:
            passed = None
        rows.append({"Metric": m, "Base MAE": wide[m][BASE].mean(), "LightGBM MAE": wide[m][model].mean(), **c,
                     "Rule": {True: "pass", False: "FAIL", None: "-"}[passed]})
    return ok, rows


def wear_curves(table: pd.DataFrame, setting: int) -> pd.DataFrame:
    """Total predicted wear vs tyre age per S/M/H label and C-number, at typical conditions.
    Fitted on all 35 training races (a shape check, not a score). Second stint from lap 20
    of a 57-lap race, median start temperatures, the pooled race slope (prior 0)."""
    model = Boosted(BASE_KW, 1.0).fit(table)
    model.setting = setting
    ages = np.arange(1, 36)
    rows = []
    for compound, cnum in (("HARD", 2), ("MEDIUM", 3), ("SOFT", 4)):
        laps = pd.DataFrame({
            "TyreLife": ages, "LapNumber": 19 + ages, "TotalLaps": 57, "Stint": 2, "Compound": compound,
            "CNumber": cnum, "DriverNumber": "0", "RaceId": 0, "Track": "none",
            "StartTrackTemp": table["StartTrackTemp"].median(), "StartAirTemp": table["StartAirTemp"].median(),
        })
        base = model.base.wear(laps)
        total = model.wear(laps)
        rows.append(pd.DataFrame({"Compound": compound, "Age": ages, "Base": base - base.iloc[0],
                                  "LightGBM": total - total.iloc[0]}))
    return pd.concat(rows)


def signed_stops(table: pd.DataFrame, track_weight: float = 0.5) -> pd.DataFrame:
    """Out-of-fold signed stop residual of the base: actual fuel-corrected step minus the
    predicted (compound-free) step. Positive = the new stint was slower than predicted."""
    out = []
    for race in sorted(table["RaceId"].unique()):
        held = table[table["RaceId"] == race]
        windows = ev.stop_windows(held)
        if windows.empty:
            continue
        model = Linear(**BASE_KW, track_weight=track_weight).fit(table[table["RaceId"] != race])
        pred = ev.stop_steps(windows, model.wear(held))
        actual = ev.stop_steps(windows)
        frame = actual[["RaceId", "From", "To"]].copy()
        frame["Error"] = actual["Step"] + actual["FuelCorrection"] - pred["Step"]
        out.append(frame)
    return pd.concat(out, ignore_index=True)


def gap_regression(stops: pd.DataFrame) -> pd.DataFrame:
    def fit(s):
        X = np.column_stack([np.ones(len(s))] + [(s["To"] == c).astype(float) - (s["From"] == c).astype(float)
                                                 for c in ("HARD", "SOFT")])
        return np.linalg.lstsq(X, s["Error"].to_numpy(), rcond=None)[0]

    point = fit(stops)
    rng = np.random.default_rng(0)
    races = stops["RaceId"].unique()
    groups = {r: g for r, g in stops.groupby("RaceId")}
    boot = np.array([fit(pd.concat([groups[r] for r in rng.choice(races, len(races))])) for _ in range(BOOT)])
    lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
    names = ["intercept", "hard vs medium", "soft vs medium"]
    return pd.DataFrame({"Estimate": point, "95% low": lo, "95% high": hi}, index=pd.Index(names, name="Term"))


def report(result: pd.DataFrame, table: pd.DataFrame) -> str:
    wide = {m: pc.per_race(result, m) for m in pc.METRICS}
    names = [boosted_name(i) for i in range(len(SETTINGS))]
    grid = pd.DataFrame({m: wide[m][names].mean() for m in pc.METRICS})
    grid["Pick score"] = grid["stop step"] + grid["degradation, pre-race"]
    pick = grid["Pick score"].idxmin()
    ok, rows = win_rule(wide, pick)
    vs_nc = pd.DataFrame([{"Metric": m, **pc.compare(wide[m], pick, NO_COMPOUND)} for m in pc.METRICS])
    base_row = {m: wide[m][BASE].mean() for m in pc.METRICS}
    nc_row = {m: wide[m][NO_COMPOUND].mean() for m in pc.METRICS}

    lines = ["# Phase 1 LightGBM attempt", "",
             "Leave-one-race-out over the 35 training races; test races not used. Base = linear, no "
             "compound, race slopes pooled at ridge 3,000, track weight 1.0. LightGBM (L1 objective, "
             "lr 0.03, L2 1.0) on nested out-of-fold residuals of the base, driver-within-race mean "
             "removed. In-race: shrink 10,000, within-stint update; absolute: same, driver prior "
             "weight 0. MAE in seconds, mean over races. Differences paired by race; negative = better.",
             "", "## Settings (mean per-race MAE)", "",
             f"Base: " + ", ".join(f"{m} {v:.3f}" for m, v in base_row.items()), "",
             f"Linear, no compound: " + ", ".join(f"{m} {v:.3f}" for m, v in nc_row.items()), "",
             pc.plain(grid.rename_axis("Model")), "", f"Picked: `{pick}`.", "",
             "## Win rule against the base", "",
             "Pass needs stop step and pre-race degradation each better by more than 2 SE and in at "
             "least 60% of races, and absolute not worse by more than 1 SE.", "",
             pc.plain(pd.DataFrame(rows).set_index("Metric")), "",
             f"**Verdict: {'LightGBM replaces linear' if ok else 'linear is final'}.**", "",
             "Picked LightGBM against linear, no compound (track 0.5):", "",
             pc.plain(vs_nc.set_index("Metric")), ""]

    curves = wear_curves(table, SETTINGS.index(tuple(int(x.split("=")[1]) for x in pick.split()[1:])))
    shown = curves[curves["Age"].isin([1, 5, 10, 15, 20, 25, 30, 35])]
    wide_curves = shown.pivot(index="Age", columns="Compound", values=["Base", "LightGBM"])
    wide_curves.columns = [f"{a} {b}" for a, b in wide_curves.columns]
    lines += ["## Wear curves (picked setting, fitted on all 35 races)", "",
              "Predicted wear relative to age 1, second stint from lap 20 of a 57-lap race, median "
              "start temperatures, pooled race slope. Base has one curve for all compounds.", "",
              pc.plain(wide_curves), ""]
    return "\n".join(lines) + "\n"


def stops_report(table: pd.DataFrame) -> str:
    lines = ["## Signed stop residuals by compound change", "",
             "Out-of-fold base (pooled none race=3000) with no compound terms, so every compound is "
             "assumed to wear the same. Error = actual fuel-corrected step minus predicted step; "
             "regressed on an intercept plus (new is c) minus (old is c) for hard and soft, medium "
             f"the reference. 95% intervals from {BOOT} bootstrap resamples of races.", ""]
    for tw in (0.5, 1.0):
        stops = signed_stops(table, tw)
        lines += [f"Track weight {tw}: {len(stops)} stops, {stops['RaceId'].nunique()} races.", "",
                  pc.plain(gap_regression(stops)), ""]
    return "\n".join(lines) + "\n"


def main() -> None:
    table = load_lap_table("train")
    if "--report" in sys.argv:
        result = pd.read_parquet(OUT)
    else:
        result = cv.run(table, specs())
        result.to_parquet(OUT)
    text = report(result, table) + "\n" + stops_report(table)
    REPORT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
