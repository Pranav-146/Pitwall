"""LightGBM on out-of-fold residuals of the linear base model.

`Boosted.fit(laps)` is given only the training races of a fold. For each of those races it
fits the base model on the other training races and takes that race's residuals, as if it
were unseen. So inside an outer CV fold the held-out race is in no fit at all, and no race's
training residuals come from a fit that saw it. Each driver-within-race mean is removed from
the target, so the boosted model learns wear and stop shape, not base pace.

All boosted settings are trained in one fit; `setting` (applied after fitting, like
`track_weight`) picks which one predicts. Features are known at the lap or before the race,
and carry no driver, team, race or track ID.
"""

from itertools import product

import lightgbm as lgb
import numpy as np
import pandas as pd

from pitwall.evaluation import STINT
from pitwall.models import Linear, _fit_rows

LEAVES = (7, 31)
MIN_CHILD = (100, 500)
TREES = (100, 300, 1000)
SETTINGS = list(product(LEAVES, MIN_CHILD, TREES))  # 12, fixed before running
LEARNING_RATE = 0.03
FEATURES = [
    "TyreLife", "StartAge", "Fraction", "TotalLaps", "Stint", "SMS", "CNumberPooled",
    "StartTrackTemp", "StartAirTemp", "PriorSlope",
]
SMS = {"HARD": 1, "MEDIUM": 2, "SOFT": 3}


def features(laps: pd.DataFrame, base: Linear) -> pd.DataFrame:
    """Lap features. Needs whole races, since a stint's first lap sets its starting age."""
    first = laps.groupby([laps[k] for k in STINT])["LapNumber"].transform("min")
    cnumber = laps["CNumber"]
    return pd.DataFrame(
        {
            "TyreLife": laps["TyreLife"].astype(float),
            "StartAge": (laps["TyreLife"] - (laps["LapNumber"] - first)).astype(float),
            "Fraction": laps["LapNumber"] / laps["TotalLaps"],
            "TotalLaps": laps["TotalLaps"].astype(float),
            "Stint": laps["Stint"].astype(float),
            "SMS": laps["Compound"].map(SMS).astype(float),
            "CNumberPooled": cnumber.where(cnumber != 5, 4).astype(float),
            "StartTrackTemp": laps["StartTrackTemp"].astype(float),
            "StartAirTemp": laps["StartAirTemp"].astype(float),
            "PriorSlope": base._race_slope(laps).astype(float),
        },
        index=laps.index,
    )


def out_of_fold(laps: pd.DataFrame, base_kw: dict) -> tuple[pd.DataFrame, pd.Series]:
    """Features and targets for every usable lap, each race's from a base model without it."""
    xs, ys = [], []
    for race in sorted(laps["RaceId"].unique()):
        inner = Linear(**base_kw).fit(laps[laps["RaceId"] != race])
        held = laps[laps["RaceId"] == race]
        rows = _fit_rows(held, base_kw.get("include_rain", False)).index
        resid = held.loc[rows, "LapTimeSeconds"] - inner.curve(held).loc[rows]
        resid -= resid.groupby(held.loc[rows, "DriverNumber"]).transform("mean")
        xs.append(features(held, inner).loc[rows])
        ys.append(resid)
    return pd.concat(xs), pd.concat(ys)


class Boosted:
    FUEL = "linear base (fitted fuel/evolution trend) + LightGBM correction"
    setting = 0  # index into SETTINGS; set per spec after fitting

    def __init__(self, base_kw: dict, track_weight: float = 1.0):
        self.base_kw = base_kw
        self.track_weight = track_weight

    def fit(self, laps: pd.DataFrame) -> "Boosted":
        kw = {**self.base_kw, "track_weight": self.track_weight}
        self.base = Linear(**kw).fit(laps)
        self.driver_effects = self.base.driver_effects
        X, y = out_of_fold(laps, kw)
        self.boosters = {}
        for leaves, child in product(LEAVES, MIN_CHILD):
            params = {
                "objective": "regression_l1", "learning_rate": LEARNING_RATE, "num_leaves": leaves,
                "min_child_samples": child, "lambda_l2": 1.0, "verbose": -1, "seed": 0,
                "deterministic": True, "num_threads": 4,
            }
            self.boosters[(leaves, child)] = lgb.train(params, lgb.Dataset(X[FEATURES], y), max(TREES))
        return self

    def correction(self, laps: pd.DataFrame) -> pd.Series:
        leaves, child, trees = SETTINGS[self.setting]
        X = features(laps, self.base)[FEATURES]
        return pd.Series(self.boosters[(leaves, child)].predict(X, num_iteration=trees), index=laps.index)

    def curve(self, laps: pd.DataFrame) -> pd.Series:
        return self.base.curve(laps) + self.correction(laps)

    def wear(self, laps: pd.DataFrame) -> pd.Series:
        return self.base.wear(laps) + self.correction(laps)
