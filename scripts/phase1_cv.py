"""Phase 1 leave-one-race-out CV on the 35 training races: baselines and the linear model.

Two configurations: all 35 races, and the 31 that never used inter/wet tyres (dropped from
both training and scoring). Hyperparameters are chosen on the all-35 run by mean per-race MAE.
Never touches the test races. Writes the full per-race error sums to data/processed/ and the
summary tables to notes/phase1_cv_linear.md.
"""

import numpy as np
import pandas as pd

from pitwall import cv
from pitwall.data import REPO_ROOT
from pitwall.laptable import load_lap_table
from pitwall.models import AverageSlope, Flat, FuelOnly, Linear

OUT = REPO_ROOT / "data" / "processed" / "phase1_cv_linear.parquet"
REPORT = REPO_ROOT / "notes" / "phase1_cv_linear.md"
FUEL = {"flat": Flat.FUEL, "fuel_only": FuelOnly.FUEL, "avg_slope": AverageSlope.FUEL, "naive": "-"}


def specs() -> list[cv.Spec]:
    out = [cv.Spec("flat", Flat), cv.Spec("fuel_only", FuelOnly), cv.Spec("avg_slope", AverageSlope)]
    for quad in (False, True):
        for rain in (False, True):
            for w in (0.0, 0.5, 1.0):
                name = f"linear q={int(quad)} rain={int(rain)} track={w}"
                FUEL[name] = Linear.FUEL
                out.append(
                    cv.Spec(name, lambda q=quad, r=rain: Linear(quadratic=q, include_rain=r),
                            {"track_weight": w}, absolute=True)
                )
    return out


def main() -> None:
    table = load_lap_table("train")
    races = sorted(table["RaceId"].unique())
    wet_tyre = sorted(table.loc[table["is_wet"], "RaceId"].unique())
    dry = [r for r in races if r not in wet_tyre]
    print("races", len(races), "wet-tyre races", wet_tyre)

    results = []
    for config, use in (("all35", races), ("dry31", dry)):
        result = cv.run(table, specs(), use).assign(Config=config)
        tracks = table[table["RaceId"].isin(use)].groupby("RaceId")["Track"].first()
        known = tracks.map(tracks.value_counts()) > 1
        result["KnownTrack"] = result["RaceId"].map(known)
        results.append(result)
        print(config, "done:", len(result), "rows")
    full = pd.concat(results, ignore_index=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    full.to_parquet(OUT, index=False)
    print("written", OUT)


if __name__ == "__main__":
    main()
