"""Phase 1 lap-time models: three baselines and the fixed-effects linear model.

Each model gives `curve(laps)`, its predicted lap time up to a constant per driver and race,
and `wear(laps)`, the same without the fuel/evolution trend. `FUEL` says what `curve` holds.
"""

import numpy as np
import pandas as pd

from pitwall.evaluation import FUEL_EFFECT_SECONDS, degradation_frame, demean, usable

REFERENCE_C = 3


def _fit_rows(laps: pd.DataFrame, include_rain: bool) -> pd.DataFrame:
    rows = laps["input_ok"] & laps["CNumber"].notna()
    if not include_rain:
        rows &= laps["rain_ok"]
    return laps[rows]


class Flat:
    """No change through a stint: no fuel, no wear, no compound gaps."""

    FUEL = "no fuel, no wear"

    def fit(self, laps: pd.DataFrame) -> "Flat":
        return self

    def curve(self, laps: pd.DataFrame) -> pd.Series:
        return pd.Series(0.0, index=laps.index)

    def wear(self, laps: pd.DataFrame) -> pd.Series:
        return self.curve(laps)


class FuelOnly(Flat):
    """Fuel burn only, at the fixed FUEL_EFFECT_SECONDS over a race. Nothing is fitted."""

    FUEL = f"fuel only, fixed {FUEL_EFFECT_SECONDS:.0f}s per race"

    def curve(self, laps: pd.DataFrame) -> pd.Series:
        return -FUEL_EFFECT_SECONDS * laps["LapNumber"] / laps["TotalLaps"]

    def wear(self, laps: pd.DataFrame) -> pd.Series:
        return pd.Series(0.0, index=laps.index)


class AverageSlope(Flat):
    """One net slope per lap of tyre age, fitted on the training races' degradation with fuel
    left in, so fuel and wear are one number. For stop steps, where fuel is corrected
    separately, the fixed fuel rate is added back to get a wear-only slope."""

    FUEL = "fuel and wear in one net slope"

    def fit(self, laps: pd.DataFrame) -> "AverageSlope":
        frame = degradation_frame(laps)
        x = frame["TyreLife"] - frame["BaseAge"]
        self.slope = float((x * frame["Delta"]).sum() / (x**2).sum())
        return self

    def curve(self, laps: pd.DataFrame) -> pd.Series:
        return self.slope * laps["TyreLife"]

    def wear(self, laps: pd.DataFrame) -> pd.Series:
        return (self.slope + FUEL_EFFECT_SECONDS / laps["TotalLaps"]) * laps["TyreLife"]


class Linear(Flat):
    """lap time = race-lap effect + driver-within-race effect + compound offset
                  + (compound slope + race slope) * age [+ compound curvature * age^2]
                  [+ race-specific compound offset]

    The race-lap effect takes fuel, track evolution and base pace together, so wear is
    identified from cars on different tyre ages on the same lap. Afterwards the race-lap
    effects are fitted as one pooled trend in race fraction, `fuel_seconds` over a full race,
    which is what predicts a new race.

    `compounds` sets what a compound is: "cnumber" (Pirelli C-number, C5 pooled into C4 when
    `pool_c5`), "sms" (the race's own soft/medium/hard label) or "none" (one compound, so no
    offsets and one wear curve: the "linear, no compound" baseline).

    Race slopes are unpenalised when `race_ridge` is 0, else partially pooled toward the
    mean with a ridge penalty of that size. With `gap_ridge` set, each race also gets its own
    compound offsets, pooled the same way. A new race gets the pooled values (zero
    deviations) unless the same track is in training, in which case `track_weight` times
    that track's mean deviations. Driver-within-race effects are kept for the driver priors.
    """

    FUEL = "fuel and track evolution as a fitted trend, wear separate"
    SMS = {"HARD": 1, "MEDIUM": 2, "SOFT": 3}

    def __init__(
        self,
        quadratic: bool = True,
        include_rain: bool = False,
        track_weight: float = 1.0,
        compounds: str = "cnumber",
        pool_c5: bool = True,
        race_ridge: float = 0.0,
        gap_ridge: float | None = None,
    ):
        self.quadratic = quadratic
        self.include_rain = include_rain
        self.track_weight = track_weight
        self.compounds = compounds
        self.pool_c5 = pool_c5
        self.race_ridge = race_ridge
        self.gap_ridge = gap_ridge

    @property
    def reference(self) -> int:
        return 2 if self.compounds == "sms" else REFERENCE_C

    def _key(self, laps: pd.DataFrame) -> pd.Series:
        if self.compounds == "none":
            return pd.Series(REFERENCE_C, index=laps.index)
        if self.compounds == "sms":
            return laps["Compound"].map(self.SMS).fillna(self.reference).astype(int)
        key = laps["CNumber"].fillna(REFERENCE_C).astype(int)
        return key.where(key != 5, 4) if self.pool_c5 else key

    def _design(self, rows: pd.DataFrame, races: list[int]) -> tuple[np.ndarray, list[str], np.ndarray]:
        c = self._key(rows).to_numpy()
        age = rows["TyreLife"].to_numpy(dtype=float)
        race = rows["RaceId"].to_numpy()
        cols, names, penalty = [], [], []

        def add(col, name, pen=0.0):
            cols.append(col); names.append(name); penalty.append(pen)

        for k in self.keys:
            if k != self.reference:
                add((c == k).astype(float), f"offset_{k}")
        for k in self.keys:
            add(age * (c == k), f"slope_{k}")
            if self.quadratic:
                add(age**2 * (c == k), f"curve_{k}")
        for r in races:
            add(age * (race == r), f"race_{r}", self.race_ridge)
        if self.gap_ridge is not None:
            for r in races:
                for k in sorted(set(c[race == r]) - {self.reference}):
                    add(((race == r) & (c == k)).astype(float), f"gap_{r}_{k}", self.gap_ridge)
        return np.column_stack(cols), names, np.array(penalty)

    def fit(self, laps: pd.DataFrame) -> "Linear":
        rows = _fit_rows(laps, self.include_rain)
        self.keys = sorted(self._key(rows).unique())
        races = sorted(rows["RaceId"].unique())
        racelap = pd.factorize(pd.MultiIndex.from_frame(rows[["RaceId", "LapNumber"]]))[0]
        racedriver = pd.factorize(pd.MultiIndex.from_frame(rows[["RaceId", "DriverNumber"]]))[0]
        groups = [racelap, racedriver]

        X, names, penalty = self._design(rows, races)
        y = rows["LapTimeSeconds"].to_numpy()
        Xt = np.column_stack([demean(X[:, j], groups) for j in range(X.shape[1])])
        yt = demean(y, groups)
        # Ridge on the chosen columns after the fixed effects are projected out, which is the
        # same as penalising only those coefficients in the full model.
        coef = np.linalg.lstsq(Xt.T @ Xt + np.diag(penalty), Xt.T @ yt, rcond=None)[0]
        params = pd.Series(coef, index=names)

        # Race slopes and race gaps are identified only up to shifts shared with the pooled
        # slopes and offsets; move their means into the pooled terms (fitted values unchanged).
        race_slopes = params[[f"race_{r}" for r in races]]
        shift = race_slopes.mean()
        self.race_slope = pd.Series(race_slopes.to_numpy() - shift, index=races)
        self.offset = {k: params.get(f"offset_{k}", 0.0) for k in self.keys}
        self.slope = {k: params[f"slope_{k}"] + shift for k in self.keys}
        self.curvature = {k: params.get(f"curve_{k}", 0.0) for k in self.keys}
        gaps = params[params.index.str.startswith("gap_")]
        self.race_gap = pd.Series(dtype=float)
        if len(gaps):
            parts = gaps.index.str.split("_")
            table = pd.DataFrame(
                {"RaceId": [int(p[1]) for p in parts], "Key": [int(p[2]) for p in parts], "Gap": gaps.to_numpy()}
            )
            mean = table.groupby("Key")["Gap"].transform("mean")
            for k, m in table.groupby("Key")["Gap"].mean().items():
                self.offset[k] += m
            table["Gap"] -= mean
            self.race_gap = table.set_index(["RaceId", "Key"])["Gap"]

        # Two-way effects on what is left, then the trend in race fraction.
        resid = y - X @ coef
        alpha, delta = np.zeros(racelap.max() + 1), np.zeros(racedriver.max() + 1)
        for _ in range(200):
            delta_new = np.bincount(racedriver, resid - alpha[racelap]) / np.bincount(racedriver)
            alpha_new = np.bincount(racelap, resid - delta_new[racedriver]) / np.bincount(racelap)
            done = np.abs(alpha_new - alpha).max() < 1e-9
            alpha, delta = alpha_new, delta_new
            if done:
                break
        lap_table = rows.groupby(racelap).agg(
            RaceId=("RaceId", "first"), Fraction=("LapNumber", "first"), Total=("TotalLaps", "first"),
            Cars=("LapNumber", "size"),
        )
        lap_table["Fraction"] = lap_table["Fraction"] / lap_table["Total"]
        lap_table["Effect"] = alpha
        lap_table = lap_table[lap_table["Cars"] >= 5]
        g = [pd.factorize(lap_table["RaceId"])[0]]
        x = demean(lap_table["Fraction"].to_numpy(), g)
        e = demean(lap_table["Effect"].to_numpy(), g)
        w = lap_table["Cars"].to_numpy()
        self.fuel_seconds = float(-(w * x * e).sum() / (w * x * x).sum())

        drivers = rows.groupby(racedriver).agg(
            RaceId=("RaceId", "first"), Driver=("Driver", "first"), Team=("Team", "first"),
            Laps=("LapNumber", "size"),
        )
        drivers["Effect"] = delta
        drivers["Effect"] -= drivers.groupby("RaceId")["Effect"].transform("median")
        self.driver_effects = drivers.reset_index(drop=True)

        self.tracks = rows.groupby("RaceId")["Track"].first()
        self.track_slope = self.race_slope.groupby(self.tracks.reindex(self.race_slope.index).to_numpy()).mean()
        if len(self.race_gap):
            by_track = self.race_gap.reset_index()
            by_track["Track"] = by_track["RaceId"].map(self.tracks)
            self.track_gap = by_track.groupby(["Track", "Key"])["Gap"].mean()
        else:
            self.track_gap = pd.Series(dtype=float)
        return self

    def _race_slope(self, laps: pd.DataFrame) -> pd.Series:
        known = laps["RaceId"].map(self.race_slope)
        prior = laps["Track"].map(self.track_slope).fillna(0.0) * self.track_weight
        return known.fillna(prior)

    def _race_gap(self, laps: pd.DataFrame, key: pd.Series) -> pd.Series:
        if not len(self.race_gap):
            return pd.Series(0.0, index=laps.index)
        known = pd.Series(
            self.race_gap.reindex(pd.MultiIndex.from_arrays([laps["RaceId"], key])).to_numpy(), index=laps.index
        )
        trained = laps["RaceId"].isin(self.race_gap.index.get_level_values(0))
        prior = pd.Series(
            self.track_gap.reindex(pd.MultiIndex.from_arrays([laps["Track"], key])).to_numpy(), index=laps.index
        ).fillna(0.0) * self.track_weight
        return known.fillna(0.0).where(trained, prior)

    def wear(self, laps: pd.DataFrame) -> pd.Series:
        key = self._key(laps)
        age = laps["TyreLife"].astype(float)
        slope = key.map(self.slope) + self._race_slope(laps)
        offset = key.map(self.offset) + self._race_gap(laps, key)
        return offset + slope * age + key.map(self.curvature) * age**2

    def curve(self, laps: pd.DataFrame) -> pd.Series:
        return self.wear(laps) - self.fuel_seconds * laps["LapNumber"] / laps["TotalLaps"]


def driver_priors(
    effects: pd.DataFrame, race_id: int, drivers: pd.DataFrame, skip_races: set[int], races: int = 3
) -> pd.DataFrame:
    """Each driver's expected gap to the field median before a race starts.

    From driver-within-race effects, which are already corrected for compound, tyre age and
    fuel. Uses the driver's last `races` races before `race_id`, skipping `skip_races` (wet).
    A driver with none gets the mean of the team's effects over its last `races` races; with
    no team history either (first race of the data, or a renamed team) the prior is 0, the
    field median. `drivers` has Driver and Team for the race.
    """
    past = effects[(effects["RaceId"] < race_id) & ~effects["RaceId"].isin(skip_races)]
    out = []
    for row in drivers.itertuples():
        mine = past[past["Driver"] == row.Driver].sort_values("RaceId").tail(races)
        if len(mine):
            out.append((row.Driver, mine["Effect"].mean(), "driver", len(mine)))
            continue
        team_races = past[past["Team"] == row.Team]["RaceId"].drop_duplicates().nlargest(races)
        team = past[past["Team"].eq(row.Team) & past["RaceId"].isin(team_races)]
        if len(team):
            out.append((row.Driver, team["Effect"].mean(), "team", 0))
        else:
            out.append((row.Driver, 0.0, "none", 0))
    return pd.DataFrame(out, columns=["Driver", "Prior", "PriorSource", "PriorRaces"])


def absolute_predictions(
    laps: pd.DataFrame, curve: pd.Series, before: int, priors: pd.DataFrame, prior_laps: float
) -> pd.Series:
    """Absolute lap times for one race from the curve plus race and driver offsets fitted on
    usable laps before lap `before`. Each driver's offset is shrunk toward their prior with the
    weight of `prior_laps` laps. Drivers with no usable laps before the cut get NaN."""
    inputs = laps[usable(laps) & (laps["LapNumber"] < before)]
    resid = inputs["LapTimeSeconds"] - curve.loc[inputs.index]
    by_driver = resid.groupby(inputs["Driver"]).agg(["sum", "size"])
    prior = priors.set_index("Driver")["Prior"].reindex(by_driver.index).fillna(0.0)
    level = resid.median()
    for _ in range(5):
        offset = (by_driver["sum"] - by_driver["size"] * level + prior_laps * prior) / (
            by_driver["size"] + prior_laps
        )
        level = (resid - inputs["Driver"].map(offset)).mean()
    return curve + level + laps["Driver"].map(offset)
