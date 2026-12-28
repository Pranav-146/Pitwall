"""What the public dashboard may show: the file list, the caveats and the checks on both.

Only pandas is needed, so the dashboard's own environment can import it. The files in app/data are
written by scripts/build_app_data.py; `problems` is the gate they must pass.
"""

import math
from pathlib import Path

import pandas as pd

MAX_BYTES = 1_000_000  # all files together
FILES = ("races.csv", "replay.csv", "coverage.csv", "stops.csv", "stop_gains.csv", "rules.csv", "results_2025_by_race.csv")

TRAINING, HOLDOUT = "training", "2025 holdout"
SET_LABELS = {
    TRAINING: "Training race (2023-24). Simulated without itself, but the method was developed on these races.",
    HOLDOUT: "2025 holdout race. Never used for fitting. Scored once, on frozen code.",
}
CUTS = (0.25, 0.5)
LEVELS = (50, 80, 95)

NOT_CONFIRMED = ("Not confirmed on 2025: finish-gap coverage at the 80% level was 86.8%, over the 86% limit. "
                 "The overall 2025 result is INCONCLUSIVE.")
HINDSIGHT = "Hindsight mode: the simulator is given the real stops and safety cars. This is not a race forecast."
CAVEATS = {
    "hindsight": HINDSIGHT,
    "not_confirmed_2025": NOT_CONFIRMED,
    "safety_car": "Safety-car caveat: there was a safety car or VSC after the cut. The time lost stopping under a safety car is poorly "
                  "determined (4.9 s in the model, about -4.8 s without the laps in two races where cars drove through the pit lane).",
    "lapped_cars": "Lapped cars were within 3 seconds around this stop. The simulator doesn't model lapped traffic.",
    "fastest_lap": "This stop may have been for the fastest lap, which finish time doesn't measure. So this says only that the stop cost "
                   "finish time, not that it was a mistake.",
}
ALWAYS = ("hindsight", "not_confirmed_2025")
FASTEST_LAP_STOPS = {(202411, 14, 68)}  # Alonso, Austria 2024 (checked by hand, decisions.md 2026-12-28)

VERDICTS = {"b": "The actual lap was among the best", "c": "No clear best", "a": "Another lap was clearly better"}
ANSWERED, CANT = "answered", "can't answer"
REASONS = {
    "tyre limit": "Special tyre rules: every set was limited to 18 laps",
    "not green": "The stop was under, or right next to, a safety car, VSC or red flag",
    "too early": "The stop was before 25% of the race",
    "red flag": "A red flag came later, so the comparison can't run to the finish",
    "not running": "The car wasn't running at the end",
    "no options": "No other lap could be compared",
    "traffic": "Another car was within 3 seconds, so this depends on track position, and that check didn't pass",
}
RANGE_NOTE = (
    "Positions are whole numbers, so a shown range usually holds a bit more than its label says: a 50% range can't be cut to exactly 50%. "
    "The published coverage corrects for that by counting a result on the edge of a range as partly inside, using a random draw. The plain "
    "figure counts it as fully inside, which is what you see in the chart, so it's higher. Finish gaps aren't whole numbers, so both are the same.")


def caveats_for(race_id: int, car: int, in_lap: int, neutral_laps: int, lapped_near: bool) -> str:
    """Caveat codes for one answered stop. `neutral_laps`: laps under an SC or VSC from the cut on."""
    codes = list(ALWAYS)
    if neutral_laps > 0:
        codes.append("safety_car")
    if lapped_near:
        codes.append("lapped_cars")
    if (race_id, car, in_lap) in FASTEST_LAP_STOPS:
        codes.append("fastest_lap")
    return ";".join(codes)


def load(folder: Path) -> dict[str, pd.DataFrame]:
    return {f.removesuffix(".csv"): pd.read_csv(Path(folder) / f) for f in FILES}


def problems(d: dict[str, pd.DataFrame]) -> list[str]:
    """Every way the files break the limits on what may be shown. Empty means they're fine."""
    out = []
    races, replay, cov, stops, gains = (d[k] for k in ("races", "replay", "coverage", "stops", "stop_gains"))
    info = races.set_index("race_id")

    if not set(races["set"]) <= set(SET_LABELS):
        out.append("races: a race without a training/2025 label")
    if not ((races["year"] == 2025) == (races["set"] == HOLDOUT)).all():
        out.append("races: a label doesn't match its season")
    if not set(replay["race_id"]) <= set(info.index):
        out.append("replay: a race that isn't in the race list")
    need = {(s, c, q, lv) for s in SET_LABELS for c in ("all", "25%", "50%") for q in ("position", "finish gap") for lv in LEVELS}
    if need - set(zip(cov["set"], cov["cut"], cov["quantity"], cov["level"])):
        out.append("coverage: missing for a set, cut, quantity or level")

    # Stop answers: training races only, inside the limits, never without their caveats
    for name, t in (("stops", stops), ("stop_gains", gains)):
        if (t["race_id"] // 100 == 2025).any():
            out.append(f"{name}: a 2025 stop")
        if not set(t["race_id"]) <= set(info.index[info["set"] == TRAINING]):
            out.append(f"{name}: a race outside the training set")
    if not set(stops["status"]) <= {ANSWERED, CANT}:
        out.append("stops: unknown status")
    yes, no = stops[stops["status"] == ANSWERED], stops[stops["status"] != ANSWERED]
    if not yes["clear_air"].astype(str).eq("True").all():
        out.append("stops: an answer without clear air")
    if not set(yes["verdict"]) <= set(VERDICTS):
        out.append("stops: an answer without a verdict")
    if yes["reason"].notna().any() or not set(no["reason"]) <= set(REASONS):
        out.append("stops: a wrong or missing reason")
    if no[["verdict", "better_lap", "caveats"]].notna().any().any():
        out.append("stops: a stop that can't be answered carries an answer")
    if (yes["verdict"].eq("a") != yes["better_lap"].notna()).any():
        out.append("stops: a better lap without verdict a, or the reverse")
    for s in yes.itertuples():
        total = info["laps"].get(s.race_id, 0)
        if not math.ceil(total * CUTS[0]) <= s.cut_lap <= math.ceil(total * CUTS[1]) or s.in_lap < math.ceil(total * CUTS[0]):
            out.append(f"stops: {s.race_id} car {s.car} lap {s.in_lap} is outside the 25-50% cuts")
        want = caveats_for(s.race_id, s.car, s.in_lap, s.neutral_laps, str(s.lapped_near) == "True")
        if s.caveats != want:
            out.append(f"stops: {s.race_id} car {s.car} lap {s.in_lap} has caveats {s.caveats}, needs {want}")
    key = ["race_id", "car", "in_lap"]
    if stops.duplicated(key).any():
        out.append("stops: a stop listed twice")
    if set(map(tuple, gains[key].to_numpy())) != set(map(tuple, yes[key].to_numpy())):
        out.append("stop_gains: not exactly the answered stops")
    return out


def file_problems(folder: Path) -> list[str]:
    """Only the listed files, under the size limit, and no 2025 or out-of-limits answers."""
    found = sorted(p.name for p in Path(folder).iterdir())
    out = [f"unlisted file: {f}" for f in found if f not in FILES] + [f"missing file: {f}" for f in FILES if f not in found]
    size = sum(p.stat().st_size for p in Path(folder).iterdir())
    if size >= MAX_BYTES:
        out.append(f"{size} bytes in total, limit {MAX_BYTES}")
    return out if any(f.startswith("missing") for f in out) else out + problems(load(folder))
