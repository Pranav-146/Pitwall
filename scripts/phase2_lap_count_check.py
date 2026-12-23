"""Lap-count check: compare each race's lap table with the official classification (Jolpica laps
per car), and measure what correcting it would change for the A2 fix replay. Read-only: the
correction is applied in memory, the data on disk is not changed.

Correction tested: drop every row past the car's official lap count (trailing rows with no lap
time, the lap after the chequered flag) and set TotalLaps to the official race distance. The fold
models are the stage B folds (fitted on the uncorrected table); only the replay and scoring use
the corrected laps. Writes notes/phase2_lap_count_check.md.
"""

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import phase1_compound as pc  # noqa: E402
import phase2_stage_b as sb  # noqa: E402

from pitwall import evaluation as ev  # noqa: E402
from pitwall import replay as rp  # noqa: E402
from pitwall.data import REPO_ROOT  # noqa: E402
from pitwall.laptable import load_lap_table  # noqa: E402

RAW = REPO_ROOT / "data" / "raw"
REPORT = REPO_ROOT / "notes" / "phase2_lap_count_check.md"


def official_laps(race: int) -> pd.Series:
    j = pd.read_parquet(RAW / f"jolpica_results_{race // 100}_{race % 100}.parquet")
    return j.assign(laps=j["laps"].astype(int), number=j["number"].astype(int)).set_index("number")["laps"]


def audit(groups=("train", "test", "wet_check")) -> pd.DataFrame:
    rows = []
    for group in groups:
        t = load_lap_table(group)
        for race, r in t.groupby("RaceId"):
            jl = official_laps(race)
            off = r["DriverNumber"].map(jl)
            extra = r[r["LapNumber"] > off]
            missing = sum(len(set(range(1, int(jl.get(d, 0)) + 1)) - set(g["LapNumber"])) for d, g in r.groupby("DriverNumber"))
            rows.append({"Group": group, "RaceId": race, "Track": r["Track"].iloc[0], "TotalLaps": int(r["TotalLaps"].iloc[0]),
                         "Official": int(jl.max()), "ExtraRows": len(extra), "ExtraRowsTimed": int(extra["LapTimeSeconds"].notna().sum()),
                         "ExtraRowsUsable": int(ev.usable(extra).sum()) if len(extra) else 0, "MissingRows": missing})
    return pd.DataFrame(rows)


def corrected(held: pd.DataFrame) -> pd.DataFrame:
    jl = official_laps(int(held["RaceId"].iloc[0]))
    out = held[held["LapNumber"] <= held["DriverNumber"].map(jl).fillna(0)].copy()
    out["TotalLaps"] = int(jl.max())
    return out


def a2_scores(table, folds, timelines, periods, races, fix: bool) -> pd.DataFrame:
    rows = []
    for race in races:
        f = folds[race]
        held = table[table["RaceId"] == race]
        if fix:
            held = corrected(held)
        tl, vsc = timelines[race], sb.vsc_of(periods, race)
        if fix:
            tl = tl[tl.index <= int(held["TotalLaps"].iloc[0])]
        for frac in ev.CUTS:
            cut = ev.cut_lap(int(held["TotalLaps"].iloc[0]), frac)
            pred = rp.replay(held, cut, f["model"], f["comps"], tl, "model", True, "costed", f["traffic"], vsc)
            s = rp.score(pred, rp.actual_state(held, f["results"], cut, tl))
            rows.append({"RaceId": race, "Cut": frac, "CutLap": cut, "PosMAE": s["PosMAE"], "GapMAE": s["GapMAE"], "Cars": s["Cars"]})
    return pd.DataFrame(rows)


def main() -> None:
    aud = audit()
    table = load_lap_table("train")
    folds, timelines, periods = pickle.loads(sb.FOLDS.read_bytes())
    off = aud[(aud["Group"] == "train") & (aud["TotalLaps"] != aud["Official"]) & aud["RaceId"].isin(list(folds))]
    races = list(off["RaceId"])
    before = a2_scores(table, folds, timelines, periods, races, fix=False)
    after = a2_scores(table, folds, timelines, periods, races, fix=True)
    both = before.merge(after, on=["RaceId", "Cut"], suffixes=("", "Fixed"))
    saved = pd.read_parquet(sb.DATA / "phase2_stage_a2_fix.parquet")
    saved = saved[saved["Model"] == "A2 fix"].set_index(["RaceId", "Cut"])
    assert np.allclose(both.set_index(["RaceId", "Cut"])[["PosMAE", "GapMAE"]], saved.loc[both.set_index(["RaceId", "Cut"]).index, ["PosMAE", "GapMAE"]])
    all_saved = saved.groupby("RaceId")[["PosMAE", "GapMAE"]].mean()
    fixed = all_saved.copy()
    fixed.loc[races] = both.groupby("RaceId")[["PosMAEFixed", "GapMAEFixed"]].mean().to_numpy()
    lines = ["# Lap-count check against the official classification", "",
             "Every race's lap table against Jolpica's laps per car. Read-only: nothing on disk changed.", "",
             pc.plain(aud.set_index(["Group", "RaceId"])), "",
             f"- Rows past a car's official lap count: {int(aud.ExtraRows.sum())}; with a lap time: "
             f"{int(aud.ExtraRowsTimed.sum())}; usable for any fit: {int(aud.ExtraRowsUsable.sum())}.",
             f"- TotalLaps above the official distance in {int(((aud.Group == 'train') & (aud.TotalLaps != aud.Official)).sum())} "
             f"of {int((aud.Group == 'train').sum())} training races, {len(off)} of them dry (listed below); "
             f"{int(((aud.Group != 'train') & (aud.TotalLaps != aud.Official)).sum())} in the test or wet-check races.", "",
             "## What correcting it would change for the A2 fix (training races with the wrong TotalLaps)", "",
             "Correction in memory: drop the trailing rows and set TotalLaps to the official distance. Fold models "
             "unchanged (their only use of TotalLaps is the fuel fraction).", "",
             pc.plain(both.round(3)), "",
             f"- Mean over all 31 races: position MAE {all_saved.PosMAE.mean():.3f} -> {fixed.PosMAE.mean():.3f}, "
             f"finish gap MAE {all_saved.GapMAE.mean():.2f} -> {fixed.GapMAE.mean():.2f}s.",
             f"- Cut laps that move: {int((both.CutLap != both.CutLapFixed).sum())} of {len(both)}. Cars scored: "
             f"{int(both.Cars.sum())} -> {int(both.CarsFixed.sum())}."]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
