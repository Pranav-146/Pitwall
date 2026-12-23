"""Match a race's stops one by one against its stint boundaries and red flags.

Evidence for the manual quarantine of Australia 2023: each Jolpica stop is paired in order
with the driver's OpenF1 stint boundaries, and the gap (stop lap minus stint end lap) is
tabulated against whether the stop was made under a red flag.
"""

import sys

import pandas as pd

from pitwall.cleaning import red_flag_periods
from pitwall.openf1 import load_race_control, load_results, load_stints, race_calendar
from pitwall.quality import jolpica_pit_stops


def main(year: int = 2023, round_number: int = 3) -> None:
    race = race_calendar(year).set_index("Round").loc[round_number]
    red_flags = red_flag_periods(load_race_control(race.SessionKey))
    print(f"{year} {race.Race}: red flags (UTC)")
    for start, end in red_flags:
        print(f"  {start:%H:%M:%S} to {end:%H:%M:%S}")

    stops = jolpica_pit_stops(year, round_number)
    stops["under_red"] = [any(a <= t <= b for a, b in red_flags) for t in stops["entry"]]
    stints = load_stints(race.SessionKey).sort_values(["driver_number", "stint_number"])
    names = load_results(year, round_number).set_index("DriverNumber")["Driver"]

    rows = []
    for number, group in stints.groupby("driver_number"):
        ends = group["lap_end"].iloc[:-1].tolist()
        driver_stops = stops[stops["driver_number"] == number].sort_values("lap_number")
        if len(ends) != len(driver_stops):
            print(f"  {names[number]}: {len(driver_stops)} stops but {len(ends)} stint ends")
            continue
        for end, stop in zip(ends, driver_stops.itertuples()):
            rows.append(
                {
                    "Driver": names[number],
                    "Stop lap": stop.lap_number,
                    "Stint end": end,
                    "Gap": stop.lap_number - end,
                    "Under red": stop.under_red,
                }
            )
    table = pd.DataFrame(rows)
    print(f"\nstops paired: {len(table)} of {len(stops)}")
    print(pd.crosstab(table["Under red"], table["Gap"], margins=True).to_string())
    print("\nstops that break the race's one-lap-early pattern:")
    print(table[table["Gap"] != 1].to_string(index=False))


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
