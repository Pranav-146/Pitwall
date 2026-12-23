"""Stint boundaries, checked stop by stop against the pit table.

OpenF1 `stints` has three known faults. Each fix is logged with its kind:

- off_by_one: a boundary one lap before its pit stop. OpenF1's own out-lap flag sits on the
  lap after the stop in every case seen, so `pit` is right and `stints` is wrong.
- red_flag_change: a zero-length stint (lap_end = lap_start - 1) for a tyre swapped under a
  red flag. The tyre never ran a timed lap, so it is dropped from lap mapping. The next stint
  keeps its start lap, so TyreLife is not shifted.
- phantom_stint: a stint starting after the car's last lap.

Cars that never set a timed lap are dropped (dropped_car). Anything else is a problem and is
not patched.
"""

from typing import NamedTuple

import pandas as pd

Period = tuple[pd.Timestamp, pd.Timestamp]


class StintRepair(NamedTuple):
    stints: pd.DataFrame  # stints that cover laps, for joining to lap times
    fitted: pd.DataFrame  # every tyre set fitted, red-flag swaps included
    corrections: list[dict]
    problems: list[str]


def _log(kind: str, row) -> dict:
    return {
        "kind": kind,
        "driver_number": int(row.driver_number),
        "stint_number": int(row.stint_number),
        "lap_start": int(row.lap_start),
        "lap_end": int(row.lap_end),
        "compound": row.compound,
    }


def _under_red_flag(entry: pd.Timestamp, red_flags: list[Period]) -> bool:
    return pd.notna(entry) and any(start <= entry <= end for start, end in red_flags)


def _drop_unraced(
    stints: pd.DataFrame, pits: pd.DataFrame, laps: pd.DataFrame, corrections: list[dict]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    last_lap = stints["driver_number"].map(laps.groupby("driver_number")["lap_number"].max())
    phantom = stints["lap_start"] > last_lap.fillna(0)
    corrections += [_log("phantom_stint", row) for row in stints[phantom].itertuples()]
    stints = stints[~phantom]

    timed = set(laps.loc[laps["lap_duration"].notna(), "driver_number"])
    for number in sorted(set(stints["driver_number"]) - timed):
        corrections.append({"kind": "dropped_car", "driver_number": int(number)})
    keep = stints["driver_number"].isin(timed)
    return stints[keep].reset_index(drop=True), pits[pits["driver_number"].isin(timed)]


def prepare_stints(
    stints: pd.DataFrame,
    pits: pd.DataFrame,
    laps: pd.DataFrame | None = None,
    red_flags: list[Period] = (),
) -> StintRepair:
    """Apply the known fixes. `pits` may carry an `entry` time, needed to spot red-flag swaps."""
    repaired = stints.sort_values(["driver_number", "stint_number"], ignore_index=True)
    pits = pits if "entry" in pits else pits.assign(entry=pd.NaT)
    corrections, problems = [], []
    if laps is not None:
        repaired, pits = _drop_unraced(repaired, pits, laps, corrections)
    fitted = repaired.copy()

    for number in sorted(set(pits["driver_number"]) - set(repaired["driver_number"])):
        problems.append(f"car {number}: pit stops but no stints")

    raced = pd.Series(True, index=repaired.index)
    stops_by_driver = {}
    for number, group in repaired.groupby("driver_number"):
        stops = pits[pits["driver_number"] == number]
        for row in group.itertuples():
            if row.lap_end < row.lap_start - 1:
                problems.append(f"car {number}: stint runs backwards {row.lap_start}-{row.lap_end}")
            if row.lap_end != row.lap_start - 1:
                continue
            under_red = stops["entry"].map(lambda entry: _under_red_flag(entry, red_flags))
            swap = stops[(stops["lap_number"] == row.lap_start) & under_red]
            if swap.empty:
                continue  # an ordinary stop, left to the off-by-one check below
            raced[row.Index] = False
            stops = stops.drop(swap.index[0])
            corrections.append(_log("red_flag_change", row))
        stops_by_driver[number] = sorted(stops["lap_number"].unique().tolist())
    repaired = repaired[raced].reset_index(drop=True)

    for number, group in repaired.groupby("driver_number"):
        stops = stops_by_driver[number]
        boundaries = group.index[:-1]
        ends = group["lap_end"].iloc[:-1].tolist()
        gaps = [stop - end for stop, end in zip(stops, ends)]
        if len(stops) != len(boundaries) or any(gap not in (0, 1) for gap in gaps):
            problems.append(f"car {number}: stint ends {ends} but pit stops {stops}")
            continue
        for row, stop, gap in zip(boundaries, stops, gaps):
            if gap == 1:
                fix = _log("off_by_one", repaired.loc[row])
                corrections.append({**fix, "new_lap_end": int(stop)})
            repaired.at[row, "lap_end"] = stop
            repaired.at[row + 1, "lap_start"] = stop + 1

    return StintRepair(repaired, fitted, corrections, problems)
