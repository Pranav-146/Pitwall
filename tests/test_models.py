import numpy as np
import pandas as pd
import pytest

from pitwall import evaluation as ev
from pitwall.models import AverageSlope, Linear, absolute_predictions, driver_priors
from synthetic import synthetic_race

TRUE_OFFSETS = {2: 0.6, 3: 0.0, 4: -0.5}
TRUE_SLOPES = {2: 0.03, 3: 0.05, 4: 0.09}


def training_races(noise=0.0, evolution=1.0):
    slopes = [0.02, -0.01, -0.01]  # mean zero, as the model assumes
    return pd.concat(
        [
            synthetic_race(r, track=f"T{r}", race_slope=s, evolution=evolution, noise=noise, seed=r)
            for r, s in zip([1, 2, 3], slopes)
        ],
        ignore_index=True,
    )


def test_linear_model_recovers_known_parameters():
    model = Linear(quadratic=False).fit(training_races())
    for k in (2, 4):
        assert model.offset[k] == pytest.approx(TRUE_OFFSETS[k], abs=1e-6)
    for k in (2, 3, 4):
        assert model.slope[k] == pytest.approx(TRUE_SLOPES[k], abs=1e-6)
    assert model.race_slope.round(6).tolist() == [0.02, -0.01, -0.01]
    # Fuel (3s) and evolution (1s) together, separated from wear.
    assert model.fuel_seconds == pytest.approx(4.0, abs=1e-6)


def test_linear_model_recovers_parameters_through_noise():
    model = Linear(quadratic=False).fit(training_races(noise=0.3))
    assert model.slope[3] == pytest.approx(0.05, abs=0.01)
    assert model.offset[4] == pytest.approx(-0.5, abs=0.1)
    assert model.fuel_seconds == pytest.approx(4.0, abs=0.5)


def test_new_race_gets_the_track_slope_only_when_the_track_is_known():
    model = Linear(quadratic=False).fit(training_races())
    known = synthetic_race(9, track="T1")
    unknown = synthetic_race(9, track="Elsewhere")
    lap = known["TyreLife"] == 10
    assert (model.wear(known)[lap] - model.wear(unknown)[lap]).round(6).unique().tolist() == [0.2]
    half = Linear(quadratic=False, track_weight=0.5).fit(training_races())
    assert (half.wear(known)[lap] - half.wear(unknown)[lap]).round(6).unique().tolist() == [0.1]


def test_linear_degradation_is_exact_on_noise_free_data():
    train, held = training_races(), synthetic_race(9, track="T1", race_slope=0.02, evolution=1.0)
    model = Linear(quadratic=False).fit(train)
    frame = ev.degradation_frame(held)
    error = ev.predicted_delta(held, frame, model.curve(held)) - frame["Delta"]
    assert error.abs().max() == pytest.approx(0.0, abs=1e-6)


def test_average_slope_is_the_pooled_net_slope():
    laps = synthetic_race(1, slopes={2: 0.05, 3: 0.05, 4: 0.05}, fuel=0.0)
    assert AverageSlope().fit(laps).slope == pytest.approx(0.05, abs=1e-9)


def effects(rows):
    return pd.DataFrame(rows, columns=["RaceId", "Driver", "Team", "Laps", "Effect"])


def test_driver_prior_uses_only_earlier_dry_races():
    table = effects(
        [
            (1, "VER", "RBR", 50, 0.1), (2, "VER", "RBR", 50, 0.2), (3, "VER", "RBR", 50, 9.0),
            (4, "VER", "RBR", 50, 0.3), (5, "VER", "RBR", 50, 0.4), (9, "VER", "RBR", 50, 7.0),
        ]
    )
    drivers = pd.DataFrame({"Driver": ["VER"], "Team": ["RBR"]})
    prior = driver_priors(table, race_id=6, drivers=drivers, skip_races={3})
    # Last 3 races before race 6, skipping wet race 3: races 2, 4, 5.
    assert prior["Prior"].iloc[0] == pytest.approx(0.3)
    assert prior["PriorSource"].iloc[0] == "driver"


def test_new_driver_falls_back_to_team_then_zero():
    table = effects([(1, "SAI", "Ferrari", 50, -0.4), (1, "LEC", "Ferrari", 50, -0.6)])
    drivers = pd.DataFrame({"Driver": ["BEA", "NEW"], "Team": ["Ferrari", "Nobody"]})
    prior = driver_priors(table, race_id=2, drivers=drivers, skip_races=set())
    assert prior["Prior"].round(6).tolist() == [-0.5, 0.0]
    assert prior["PriorSource"].tolist() == ["team", "none"]


def test_absolute_predictions_never_see_laps_from_the_cut_on():
    race = synthetic_race(1, noise=0.3)
    curve = pd.Series(0.0, index=race.index)
    priors = pd.DataFrame({"Driver": race["Driver"].unique(), "Prior": 0.0})
    changed = race.copy()
    late = changed["LapNumber"] >= 20
    changed.loc[late, "LapTimeSeconds"] += 5.0
    a = absolute_predictions(race, curve, 20, priors, 5.0)
    b = absolute_predictions(changed, curve, 20, priors, 5.0)
    assert np.allclose(a, b)


def test_absolute_offsets_shrink_toward_the_prior():
    race = synthetic_race(1, drivers=2, total=10, fuel=0.0, slopes={2: 0, 3: 0, 4: 0}, offsets={2: 0, 3: 0, 4: 0})
    curve = pd.Series(0.0, index=race.index)
    # Driver gap in the data is 0.1s; a prior of +1.0s with huge weight wins.
    priors = pd.DataFrame({"Driver": ["D00", "D01"], "Prior": [0.0, 1.0]})
    loose = absolute_predictions(race, curve, 6, priors, 0.0)
    tight = absolute_predictions(race, curve, 6, priors, 1e9)
    gap = lambda p: p[race["Driver"] == "D01"].mean() - p[race["Driver"] == "D00"].mean()
    assert gap(loose) == pytest.approx(0.1, abs=1e-6)
    assert gap(tight) == pytest.approx(1.0, abs=1e-3)
