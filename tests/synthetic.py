"""Synthetic lap tables with known parameters, in the shape `pitwall.laptable` builds."""

import numpy as np
import pandas as pd

NAMES = {1: "HARD", 2: "MEDIUM", 3: "SOFT"}


def synthetic_race(
    race_id: int,
    track: str = "Testring",
    drivers: int = 12,
    total: int = 50,
    cnumbers: tuple[int, int, int] = (2, 3, 4),
    offsets: dict | None = None,
    slopes: dict | None = None,
    race_slope: float = 0.0,
    fuel: float = 3.0,
    evolution: float = 0.0,
    noise: float = 0.0,
    seed: int = 0,
) -> pd.DataFrame:
    """A dry race. Lap time = 90 + driver + C offset + (C slope + race slope) * age
    - fuel * lap / total - evolution * lap / total + noise. Stops are staggered by driver."""
    rng = np.random.default_rng(seed)
    offsets = offsets or {2: 0.6, 3: 0.0, 4: -0.5}
    slopes = slopes or {2: 0.03, 3: 0.05, 4: 0.09}
    lap_shock = rng.normal(0, noise, total + 1)
    rows = []
    orders = [(0, 1, 2), (1, 2, 0), (2, 0, 1), (1, 0, 2)]
    for d in range(drivers):
        stops = [12 + d % 9, 30 + (3 * d) % 11]
        order = orders[d % len(orders)]
        stint, start = 1, 1
        for lap in range(1, total + 1):
            if lap - 1 in stops:
                stint, start = stint + 1, lap
            c = cnumbers[order[stint - 1]]
            age = lap - start + 1 + (d % 2 if stint == 1 else 0)
            time = (
                90 + 0.1 * d + offsets[c] + (slopes[c] + race_slope) * age
                - (fuel + evolution) * lap / total + lap_shock[lap] + rng.normal(0, noise)
            )
            rank = sorted(cnumbers).index(c) + 1
            rows.append(
                {
                    "RaceId": race_id, "Track": track, "DriverNumber": d + 1, "Driver": f"D{d:02d}",
                    "Team": f"T{d // 2}", "LapNumber": lap, "TotalLaps": total, "Stint": stint,
                    "Compound": NAMES[rank], "CNumber": c, "TyreLife": age, "LapTimeSeconds": time,
                    "input_ok": lap > 1, "score_ok": lap > 1, "rain_ok": True, "is_wet": False,
                }
            )
    return pd.DataFrame(rows)
