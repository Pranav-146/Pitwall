"""Pick the race-slope ridge for the LightGBM base model: "linear, no compound" with pooled race
slopes at 300, 1,000 and 3,000, tried once. Picked by CV on all stop steps, as before."""

import sys

import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import phase1_compound as pc  # noqa: E402

from pitwall import cv  # noqa: E402
from pitwall.laptable import load_lap_table  # noqa: E402

RIDGES = (300.0, 1000.0, 3000.0)


def name(ridge: float) -> str:
    return f"pooled none race={ridge:g}"


def main() -> None:
    table = load_lap_table("train")
    specs = [pc.linear("linear, no compound", compounds="none"), cv.Spec("flat", pc.Flat)]
    specs += [pc.linear(name(r), compounds="none", race_ridge=r, track_weight=1.0) for r in RIDGES]
    result = cv.run(table, specs)
    rows = []
    for m in pc.METRICS:
        w = pc.per_race(result, m)
        for r in RIDGES:
            rows.append({"Metric": m, "Ridge": r, "MAE": w[name(r)].mean(),
                         **pc.compare(w, name(r), "linear, no compound")})
    table = pd.DataFrame(rows).set_index(["Metric", "Ridge"])
    print(pc.plain(table))
    step = table.xs("stop step", level="Metric")["MAE"]
    print("\npicked ridge:", step.idxmin())


if __name__ == "__main__":
    main()
