"""Phase 1 final scoring: the confirmed model, fitted on the 35 training races only, scored once
on the 8 test races.

Final model: linear, no compound, race slopes pooled at ridge 3,000, track weight 1.0, in-race
shrink 10,000, within-stint update, driver prior weight 0. Compared with flat, fuel-only,
average slope, naive, naive + fuel and "linear, no compound" without pooling (track 0.5).

Modes:
  --dry-run  leave-one-race-out on the training races through the same scoring code. Checks
             it reproduces the saved CV numbers, and writes the expected test result (CV on
             the 22 known-track training races, since all 8 test tracks are in training) to
             notes/phase1_test_expected.md. Never loads test data.
  --test     the one test run. Refuses if a saved result exists.
  --report   rebuild notes/phase1_test.md from the saved test result.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import phase1_compound as pc  # noqa: E402

from pitwall import cv  # noqa: E402
from pitwall.data import REPO_ROOT  # noqa: E402
from pitwall.laptable import load_lap_table  # noqa: E402
from pitwall.models import AverageSlope, Flat, FuelOnly  # noqa: E402

FINAL = "final"
NO_COMPOUND = "linear, no compound"
SHRINK, PRIOR = 10000.0, 0.0
BOOT = 10000
SAVED_CV = REPO_ROOT / "data" / "processed" / "phase1_boosting.parquet"
TEST_OUT = REPO_ROOT / "data" / "processed" / "phase1_test.parquet"
EXPECTED = REPO_ROOT / "notes" / "phase1_test_expected.md"
REPORT = REPO_ROOT / "notes" / "phase1_test.md"

# (label, metric key, cut or None for the mean over the two cuts)
METRICS = [
    ("degradation, pre-race", "pre", None),
    ("degradation, in-race 25%", "in", "0.25"),
    ("degradation, in-race 50%", "in", "0.5"),
    ("stop step", "step", None),
    ("absolute 25%", "abs", "0.25"),
    ("absolute 50%", "abs", "0.5"),
]
BASELINES = {"pre": ["flat", "fuel_only", "avg_slope", NO_COMPOUND], "in": ["flat", "fuel_only", "avg_slope", NO_COMPOUND],
             "step": ["flat", "fuel_only", "avg_slope", NO_COMPOUND], "abs": ["naive", "naive_fuel", NO_COMPOUND]}


def specs() -> list[cv.Spec]:
    return [
        cv.Spec("flat", Flat), cv.Spec("fuel_only", FuelOnly), cv.Spec("avg_slope", AverageSlope),
        pc.linear(NO_COMPOUND, compounds="none"),
        pc.linear(FINAL, compounds="none", race_ridge=3000.0, track_weight=1.0),
    ]


def skip_prior(train: pd.DataFrame) -> set[int]:
    wet = train.groupby("RaceId")["is_wet"].mean()
    return set(wet.index[wet > cv.WET_PRIOR_SHARE])


def score(train: pd.DataFrame, held: pd.DataFrame) -> pd.DataFrame:
    """Every held race scored by models fitted on `train` (which must not contain it)."""
    assert not set(train["RaceId"]) & set(held["RaceId"])
    rows = []
    for race in sorted(held["RaceId"].unique()):
        rows += cv.fold(train, held[held["RaceId"] == race], specs(), skip_prior(train))
    return tidy(rows)


def loro(table: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for race in sorted(table["RaceId"].unique()):
        rows += cv.fold(table[table["RaceId"] != race], table[table["RaceId"] == race], specs(), skip_prior(table))
    return tidy(rows)


def tidy(rows: list[dict]) -> pd.DataFrame:
    result = pd.DataFrame(rows)
    result["Cut"] = result["Cut"].astype(str)
    for column in ("Shrink", "SameLap", "PriorLaps"):
        if column not in result:
            result[column] = np.nan
    return result


def select(result: pd.DataFrame, key: str, cut: str | None) -> pd.DataFrame:
    r = result
    if key == "pre":
        rows = r[(r.Metric == "degradation") & (r.Mode == "pre") & (r.Cut == "all")]
    elif key == "in":
        rows = r[(r.Metric == "degradation") & (r.Mode == "in") & (r.Shrink == SHRINK) & (r.SameLap == False)]  # noqa: E712
    elif key == "step":
        rows = r[(r.Metric == "step") & (r.Mode == "pre") & (r.Cut == "all")]
    else:
        rows = r[(r.Metric == "absolute") & (r.Cut != "all")
                 & (((r.Shrink == SHRINK) & (r.SameLap == False) & (r.PriorLaps == PRIOR))  # noqa: E712
                    | r.Model.isin(["naive", "naive_fuel"]))]
    if cut is not None and key in ("in", "abs"):
        rows = rows[rows.Cut == cut]
    return rows


def per_race(result: pd.DataFrame, key: str, cut: str | None) -> tuple[pd.DataFrame, pd.Series]:
    """Per-race MAE, one column per model (cuts averaged when cut is None), and per-race counts."""
    rows = select(result, key, cut)
    sums = rows.groupby(["Model", "RaceId", "Cut"])[["SumAbs", "Laps"]].sum()
    mae = (sums["SumAbs"] / sums["Laps"]).groupby(["Model", "RaceId"]).mean().unstack("Model")
    counts = rows[rows.Model == FINAL].groupby("RaceId")["Laps"].sum()
    return mae, counts


def boot_ci(values: np.ndarray, rng) -> tuple[float, float]:
    idx = rng.integers(0, len(values), (BOOT, len(values)))
    return tuple(np.percentile(values[idx].mean(axis=1), [2.5, 97.5]))


def overall(result: pd.DataFrame, races: set[int] | None = None, boot: bool = False) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    out = []
    for label, key, cut in METRICS:
        wide, counts = per_race(result, key, cut)
        if races is not None:
            wide, counts = wide[wide.index.isin(races)], counts[counts.index.isin(races)]
        unit = "stops" if key == "step" else "laps"
        head = {"Metric": label, "Races": len(wide), "Count": f"{int(counts.sum())} {unit}", "Final": wide[FINAL].mean()}
        if boot:
            head["Final 95%"] = "{:.3f} to {:.3f}".format(*boot_ci(wide[FINAL].to_numpy(), rng))
        for b in BASELINES[key]:
            d = (wide[FINAL] - wide[b]).dropna()
            row = {**head, "Baseline": b, "Baseline MAE": wide[b].mean(), "Mean diff": d.mean(),
                   "SE": d.std(ddof=1) / np.sqrt(len(d)), "Median diff": d.median(),
                   "Races better": f"{int((d < 0).sum())}/{len(d)}"}
            if boot:
                row["Diff 95%"] = "{:+.3f} to {:+.3f}".format(*boot_ci(d.to_numpy(), rng))
            out.append(row)
    return pd.DataFrame(out).set_index(["Metric", "Baseline"])


def known_tracks(table: pd.DataFrame) -> set[int]:
    tracks = table.groupby("RaceId")["Track"].first()
    return set(tracks.index[tracks.map(tracks.value_counts()) > 1])


def check_reproduces_cv(result: pd.DataFrame) -> list[str]:
    saved = pd.read_parquet(SAVED_CV)
    lines = []
    for label, metric in (("degradation, pre-race", "degradation, pre-race"), ("in-race (cuts averaged)", "degradation, in-race"),
                          ("stop step", "stop step"), ("absolute (cuts averaged)", "absolute")):
        old = pc.per_race(saved, metric)
        new = pc.per_race(result, metric)
        for mine, theirs in ((FINAL, "pooled none race=3000"), (NO_COMPOUND, NO_COMPOUND), ("flat", "flat")):
            if metric == "absolute" and mine == "flat":
                continue
            diff = (new[mine] - old[theirs]).abs().max()
            assert diff < 1e-9, (metric, mine, diff)
            lines.append(f"- {label}, {mine}: {new[mine].mean():.4f} (saved CV {old[theirs].mean():.4f}, max per-race diff {diff:.1e})")
    return lines


def per_compound(result: pd.DataFrame) -> str:
    parts = []
    for label, key in (("Degradation, pre-race", "pre"), ("Stop step (old>new)", "step"), ("Absolute, both cuts", "abs")):
        rows = select(result, key, None)
        models = [FINAL] + BASELINES[key][-2:] if key == "abs" else [FINAL, "flat", NO_COMPOUND]
        rows = rows[rows.Model.isin(models)]
        g = rows.groupby(["Compound", "Model"])[["SumAbs", "Laps"]].sum()
        t = (g["SumAbs"] / g["Laps"]).unstack("Model")[models]
        t.insert(0, "Count", rows[rows.Model == FINAL].groupby("Compound")["Laps"].sum())
        t["Note"] = ["indicative only (few softs)" if "SOFT" in c else "" for c in t.index]
        parts += [f"{label} (pooled MAE over laps or stops):", "", pc.plain(t.rename_axis("Compound")), ""]
    return "\n".join(parts)


def per_race_table(result: pd.DataFrame, table: pd.DataFrame) -> str:
    names = table.groupby("RaceId")["Track"].first()
    cols = {}
    for label, key, cut in METRICS:
        wide, counts = per_race(result, key, cut)
        base = "naive_fuel" if key == "abs" else "flat"
        cols[f"{label}: final"] = wide[FINAL]
        cols[f"{label}: {base}"] = wide[base]
        cols[f"{label}: no compound"] = wide[NO_COMPOUND]
        cols[f"{label}: n"] = counts.astype(int).astype(str)
    t = pd.DataFrame(cols)
    t.index = [f"{names[r]} {r // 100}" for r in t.index]
    return pc.plain(t.T.rename_axis("Metric"))


CAVEAT = ("These are new races at known tracks: every test track has at least one training race. "
          "Absolute error is conditional on the actual stops and compounds after the cut.")


def dry_run() -> None:
    train = load_lap_table("train")
    result = loro(train)
    checks = check_reproduces_cv(result)
    known = known_tracks(train)
    lines = ["# Phase 1 expected test result (written before the test run)", "",
             "Leave-one-race-out CV on the training races through `scripts/phase1_test.py`'s own "
             "scoring code. Test races not loaded. MAE in seconds, mean over races; paired "
             "differences as mean ± SE, median, races better (negative = final better).", "",
             "Dry-run check, same code reproduces the saved CV per race:", "", *checks, "",
             f"## Expected: CV on the {len(known)} known-track training races", "",
             "All 8 test tracks have a training race, so these are the comparable CV numbers.", "",
             pc.plain(overall(result, known)), "", "## For reference: CV on all 35 training races", "",
             pc.plain(overall(result)), ""]
    EXPECTED.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def final_report(result: pd.DataFrame, test: pd.DataFrame) -> str:
    return "\n".join([
        "# Phase 1 test result (one run)", "",
        "Final model fitted on the 35 training races only, scored once on the 8 test races. " + CAVEAT,
        "MAE in seconds, mean over races. Paired differences as mean ± SE, median, races better, "
        f"95% bootstrap interval over the 8 races ({BOOT} resamples). Negative = final better.", "",
        "## Overall", "", pc.plain(overall(result, boot=True)), "",
        "## Per race", "", per_race_table(result, test), "",
        "## Per compound", "", per_compound(result), ""])


def main() -> None:
    if "--dry-run" in sys.argv:
        dry_run()
        return
    if "--test" in sys.argv:
        if TEST_OUT.exists():
            raise SystemExit(f"{TEST_OUT} exists: the test set has already been run once.")
        train, test = load_lap_table("train"), load_lap_table("test")
        result = score(train, test)
        result.to_parquet(TEST_OUT)
    elif "--report" in sys.argv:
        test, result = load_lap_table("test"), pd.read_parquet(TEST_OUT)
    else:
        raise SystemExit(__doc__)
    text = final_report(result, test)
    REPORT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
