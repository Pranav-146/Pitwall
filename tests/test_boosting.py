import numpy as np
import pandas as pd

from pitwall import boosting
from pitwall.models import Linear
from synthetic import synthetic_race

KW = dict(compounds="none", quadratic=True, include_rain=False, race_ridge=3000.0)


def races(n=4, noise=0.1):
    out = pd.concat([synthetic_race(r, track=f"T{r}", noise=noise, seed=r) for r in range(1, n + 1)], ignore_index=True)
    out["StartTrackTemp"], out["StartAirTemp"] = 35.0, 25.0
    return out


def test_out_of_fold_residuals_never_come_from_a_fit_that_saw_the_race(monkeypatch):
    seen = []
    fit = Linear.fit

    def spy(self, laps):
        seen.append(set(laps["RaceId"].unique()))
        return fit(self, laps)

    monkeypatch.setattr(Linear, "fit", spy)
    table = races()
    X, y = boosting.out_of_fold(table, KW)
    assert seen == [{2, 3, 4}, {1, 3, 4}, {1, 2, 4}, {1, 2, 3}]
    assert len(X) == len(y) == table["input_ok"].sum()
    # Driver-within-race means removed from the target.
    drivers = table.loc[y.index, ["RaceId", "DriverNumber"]]
    assert np.allclose(y.groupby([drivers["RaceId"], drivers["DriverNumber"]]).mean(), 0)


def test_features_use_no_identifiers_and_start_age_is_the_stints_first_age():
    table = races(2)
    assert not {"RaceId", "DriverNumber", "Driver", "Team", "Track"} & set(boosting.FEATURES)
    feats = boosting.features(table, Linear(**KW).fit(table))
    first = table.groupby(["RaceId", "DriverNumber", "Stint"])["TyreLife"].transform("first")
    assert (feats["StartAge"] == first).all()


def test_settings_share_one_fit_and_change_only_the_correction():
    table = races()
    model = boosting.Boosted(KW).fit(table[table["RaceId"] != 4])
    held = table[table["RaceId"] == 4]
    base = model.base.curve(held)
    model.setting = 0
    a = model.curve(held) - base
    model.setting = len(boosting.SETTINGS) - 1
    b = model.curve(held) - base
    assert not np.allclose(a, b)
    assert np.allclose(model.wear(held) - model.base.wear(held), b)
