"""Two checks on the final model before the test run, CV on the 35 training races only.

1. Stop-step bias from the fuel correction: actual steps are corrected at the fixed 3.0s per
   race, while the model fits its own fuel/evolution trend. Rescore the steps with each
   fold's fitted value instead. Logged only; the metric is not changed.
2. Input laps more than 5s slower than the driver's median lap of the race: drop them from training
   (scoring unchanged) and see whether pre-race degradation or stop step move.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import phase1_compound as pc  # noqa: E402

from pitwall import cv  # noqa: E402
from pitwall import evaluation as ev  # noqa: E402
from pitwall.laptable import load_lap_table  # noqa: E402
from pitwall.models import Linear, _fit_rows  # noqa: E402

FINAL = dict(compounds="none", quadratic=True, include_rain=False, race_ridge=3000.0, track_weight=1.0)
FAR = 5.0


def fuel_check(table: pd.DataFrame) -> None:
    rows = []
    for race in sorted(table["RaceId"].unique()):
        held = table[table["RaceId"] == race]
        windows = ev.stop_windows(held)
        if windows.empty:
            continue
        model = Linear(**FINAL).fit(table[table["RaceId"] != race])
        pred = ev.stop_steps(windows, model.wear(held))["Step"]
        actual = ev.stop_steps(windows)
        fixed = actual["Step"] + actual["FuelCorrection"]
        fitted = actual["Step"] + actual["FuelCorrection"] * model.fuel_seconds / ev.FUEL_EFFECT_SECONDS
        rows.append(pd.DataFrame({"RaceId": race, "Fuel": model.fuel_seconds,
                                  "ErrFixed": pred - fixed, "ErrFitted": pred - fitted}))
    s = pd.concat(rows)
    races = s.groupby("RaceId")
    print(f"stops {len(s)}, races {s.RaceId.nunique()}, fitted fuel per fold "
          f"{s.groupby('RaceId').Fuel.first().min():.2f}-{s.groupby('RaceId').Fuel.first().max():.2f}s")
    print(f"fitted fuel, all 35 races: {Linear(**FINAL).fit(table).fuel_seconds:.3f}s")
    for col, label in (("ErrFixed", "fixed 3.0s"), ("ErrFitted", "fitted")):
        print(f"{label:>10}: mean error (pred - actual) {s[col].mean():+.3f} pooled, "
              f"{races[col].mean().mean():+.3f} race mean; step MAE {races[col].apply(lambda e: e.abs().mean()).mean():.3f}")


def outlier_check(table: pd.DataFrame) -> None:
    rows = _fit_rows(table, False)
    median = rows.groupby(["RaceId", "DriverNumber"])["LapTimeSeconds"].transform("median")
    far = rows.index[rows["LapTimeSeconds"] - median > FAR]
    print(f"\ninput laps over {FAR:g}s slower than the driver's race median: {len(far)} of {len(rows)}")
    trimmed = table.copy()
    trimmed.loc[far, "input_ok"] = False
    specs = [pc.linear("final", compounds="none", race_ridge=3000.0, track_weight=1.0)]
    wet = table.groupby("RaceId")["is_wet"].mean()
    skip = set(wet.index[wet > cv.WET_PRIOR_SHARE])
    out = {}
    for name, train_table in (("all", table), ("trimmed", trimmed)):
        res = []
        for race in sorted(table["RaceId"].unique()):
            res += cv.fold(train_table[train_table["RaceId"] != race], table[table["RaceId"] == race], specs, skip)
        result = pd.DataFrame(res)
        result["Cut"] = result["Cut"].astype(str)
        out[name] = {m: pc.per_race(result, m)["final"] for m in ("degradation, pre-race", "stop step", "absolute")}
    for m in out["all"]:
        a, b = out["all"][m], out["trimmed"][m]
        print(f"{m:>22}: {a.mean():.4f} -> {b.mean():.4f} ({b.mean() - a.mean():+.4f})")


def main() -> None:
    table = load_lap_table("train")
    fuel_check(table)
    outlier_check(table)


if __name__ == "__main__":
    main()
