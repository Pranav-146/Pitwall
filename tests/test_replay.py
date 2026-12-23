import numpy as np
import pandas as pd
import pytest

from pitwall import replay as rp
from pitwall.cleaning import typed_periods
from pitwall.models import Linear
from synthetic import synthetic_race

T0 = pd.Timestamp("2024-01-01 12:00", tz="UTC")


def race(race_id, track="Testring", seed=0):
    laps = synthetic_race(race_id, track=track, noise=0.2, seed=seed).sort_values(["DriverNumber", "LapNumber"])
    laps["LapStart"] = T0 + pd.to_timedelta(
        laps.groupby("DriverNumber")["LapTimeSeconds"].cumsum() - laps["LapTimeSeconds"] + 0.5 * laps["DriverNumber"], unit="s"
    )
    nxt = laps.groupby("DriverNumber")["Stint"].shift(-1)
    laps["PitIn"] = nxt > laps["Stint"]
    laps["PitOut"] = laps.groupby("DriverNumber")["Stint"].diff() > 0
    laps["Year"], laps["Round"] = 2024, race_id
    laps["StartTrackTemp"], laps["StartAirTemp"] = 35.0, 25.0
    for flag in ("is_lap1", "is_inlap", "is_outlap", "is_sc_vsc_red", "is_slow_outlier", "is_rain_reported"):
        laps[flag] = False
    return laps.reset_index(drop=True)


@pytest.fixture(scope="module")
def setup():
    model = Linear(**rp.FINAL_MODEL).fit(pd.concat([race(r, f"T{r}", r) for r in (1, 2, 3)], ignore_index=True))
    held = race(9, "T1", 9)
    timeline = pd.Series("GREEN", index=range(1, 51), dtype=object)
    timeline.loc[30:32] = "SC"
    timeline.loc[33] = "RESTART"
    comps = rp.Components(track_loss={"T1": 21.0}, pooled_loss=22.0, neutral_loss={"SC": 12.0, "VSC": 20.0},
                          ratio={"GREEN": 1.0, "SC": 1.4, "VSC": 1.15, "RESTART": 1.02}, spacing=0.5)
    return model, held, timeline, comps


def garbage(laps, cut, rng):
    """Every field from the cut lap on replaced, except the hindsight plan and the cut's LapStart."""
    out = laps.copy()
    rows = out["LapNumber"] >= cut
    for col in out.columns:
        if col in rp.PLAN_COLUMNS:
            continue
        if col == "LapStart":
            later = rows & (out["LapNumber"] > cut)
            out.loc[later, col] = T0 + pd.to_timedelta(rng.uniform(0, 1e4, later.sum()), unit="s")
        elif out[col].dtype == bool:
            out.loc[rows, col] = rng.random(rows.sum()) < 0.5
        else:
            out.loc[rows, col] = rng.uniform(-500, 500, rows.sum())
    return out


@pytest.mark.parametrize("cut", [13, 25])
@pytest.mark.parametrize("pace", ["model", "median"])
def test_nothing_after_the_cut_changes_the_replay_except_the_hindsight_plan(setup, cut, pace):
    model, held, timeline, comps = setup
    clean = rp.replay(held, cut, model, comps, timeline, pace)
    noisy = rp.replay(garbage(held, cut, np.random.default_rng(cut)), cut, model, comps, timeline, pace)
    pd.testing.assert_frame_equal(clean, noisy)


def test_the_plan_and_laps_before_the_cut_do_change_it(setup):
    model, held, timeline, comps = setup
    base = rp.replay(held, 20, model, comps, timeline)
    moved = held.copy()
    car = moved["DriverNumber"] == 1
    moved.loc[car & (moved["LapNumber"] == 35), "PitIn"] = True  # an extra stop after the cut
    assert not base.equals(rp.replay(moved, 20, model, comps, timeline))
    slower = held.copy()
    slower.loc[car & (slower["LapNumber"] < 20), "LapTimeSeconds"] += 1.0
    assert not base.equals(rp.replay(slower, 20, model, comps, timeline))


def test_replay_ends_before_a_red_flag_and_adds_pit_loss(setup):
    model, held, timeline, comps = setup
    tl = timeline.copy()
    tl.loc[40] = "RED"
    out = rp.replay(held, 20, model, comps, tl)
    assert out.index.max() == 39
    no_loss = rp.Components(**{**comps.__dict__, "track_loss": {"T1": 0.0}, "neutral_loss": {"SC": 0.0, "VSC": 0.0}})
    diff = out.iloc[-1] - rp.replay(held, 20, model, no_loss, tl).iloc[-1]
    stops = held[(held["LapNumber"].between(20, 39)) & held["PitIn"]]
    # A green stop after the SC keeps its 21s. Bunching at the end of the SC (laps 30-32)
    # absorbs earlier losses and stops under the SC: those cars lose places, not time.
    green = stops.loc[stops["LapNumber"] > 32, "DriverNumber"].unique()
    under_sc = stops.loc[stops["LapNumber"].between(30, 32), "DriverNumber"].unique()
    assert ((diff[green] > 19) & (diff[green] < 22)).all()
    assert (diff[under_sc].abs() < 3).all()


def test_bunching_closes_the_lead_lap_train_only():
    clock = np.array([0.0, 3.0, 10.0, 200.0])
    out = rp._bunch(clock, 0.5, 100.0)
    assert np.allclose(out, [0.0, 0.5, 1.0, 200.0])


def test_typed_periods_and_lap_status():
    msgs = pd.DataFrame({
        "date": T0 + pd.to_timedelta([100, 150, 400, 900, 1000, 1500], unit="s"),
        "flag": [None, None, None, None, "RED", None],
        "message": ["VIRTUAL SAFETY CAR DEPLOYED", "SAFETY CAR DEPLOYED", "SAFETY CAR IN THIS LAP",
                    "VIRTUAL SAFETY CAR DEPLOYED", "RED FLAG", "SESSION STARTED"],
    })
    periods = typed_periods(msgs, T0 + pd.Timedelta(seconds=5000))
    assert [p[2] for p in periods] == ["SC", "RED"]
    laps = pd.DataFrame({"LapNumber": range(1, 21), "DriverNumber": 1,
                         "LapStart": T0 + pd.to_timedelta(np.arange(20) * 90.0, unit="s"), "LapTimeSeconds": 90.0})
    status = rp.lap_status(laps, msgs)
    assert status.loc[1] == "GREEN"
    assert list(status.loc[2:5]) == ["SC"] * 4  # laps 2-5 overlap 100-400s
    assert status.loc[6] == "RESTART"
    assert list(status.loc[11:17]) == ["RED"] * 7  # the VSC at 900s became a red, until 1500s
    assert (status[status.index.isin([7, 8, 9, 10, 18, 19, 20])] == "GREEN").all()


@pytest.mark.parametrize("g", [-0.2, -0.01, 0.0, 0.05])
def test_monotone_wear_never_falls_with_age(setup, g):
    model, held, _, _ = setup
    laps = held.copy()
    laps["TyreLife"] = (laps["LapNumber"] * 2) % 90  # ages well past the curve's peak
    wear = rp.monotone_wear(model, laps, g)
    by_age = pd.DataFrame({"Age": laps["TyreLife"], "Wear": wear}).groupby("Age")["Wear"].first().sort_index()
    assert (by_age.diff().dropna() >= -1e-12).all()
    raw = model.wear(laps) + g * laps["TyreLife"]
    assert (wear >= raw - 1e-12).all()  # a running maximum never lowers wear


def test_monotone_replay_passes_the_garbage_test(setup):
    model, held, timeline, comps = setup
    clean = rp.replay(held, 20, model, comps, timeline, monotone=True)
    noisy = rp.replay(garbage(held, 20, np.random.default_rng(1)), 20, model, comps, timeline, monotone=True)
    pd.testing.assert_frame_equal(clean, noisy)


def test_traffic_and_vsc_replay_passes_the_garbage_test(setup):
    model, held, timeline, comps = setup
    comps = rp.Components(**{**comps.__dict__, "vsc_slope": 0.38, "vsc_loss_drop": 4.0})
    traffic = rp.Traffic(intercept=-2.6, slope=1.7, track={"T1": 0.3}, dirty_air=0.1, min_gap=0.7)
    vsc = [(T0 + pd.Timedelta(seconds=3000), T0 + pd.Timedelta(seconds=3150))]
    kwargs = dict(monotone=True, offsets="clean", traffic=traffic, vsc_periods=vsc)
    for pace in ("model", "median"):
        clean = rp.replay(held, 20, model, comps, timeline, pace, **kwargs)
        noisy = rp.replay(garbage(held, 20, np.random.default_rng(2)), 20, model, comps, timeline, pace, **kwargs)
        pd.testing.assert_frame_equal(clean, noisy)


def test_a_held_car_stays_behind_and_a_much_faster_one_passes():
    traffic = rp.Traffic(intercept=-2.6, slope=1.7, min_gap=0.7)
    assert not traffic.passes(0.5, "X") and traffic.passes(3.0, "X")
    timeline = pd.Series("GREEN", index=range(1, 11), dtype=object)
    rows = []
    for car, pace, offset in ((1, 92.0, 0.0), (2, 91.0, 3.3)):  # car 2 is 1s/lap faster, 0.3s behind at lap 4
        for lap in range(1, 11):
            rows.append({"RaceId": 1, "Year": 2024, "Round": 1, "Track": "X", "TotalLaps": 10, "DriverNumber": car,
                         "Driver": f"D{car}", "Team": "T", "LapNumber": lap, "Stint": 1, "Compound": "MEDIUM",
                         "CNumber": 3.0, "TyreLife": lap, "PitIn": False, "PitOut": False, "StartTrackTemp": 30.0,
                         "StartAirTemp": 20.0, "LapTimeSeconds": pace,
                         "LapStart": T0 + pd.Timedelta(seconds=offset + (lap - 1) * pace),
                         "input_ok": True, "score_ok": True, "rain_ok": True})
    laps = pd.DataFrame(rows)
    comps = rp.Components(ratio={"GREEN": 1.0})
    free = rp.replay(laps, 4, None, comps, timeline, pace="median")
    held = rp.replay(laps, 4, None, comps, timeline, pace="median", traffic=traffic)
    assert free.loc[10, 2] < free.loc[10, 1]  # free air: car 2 gets ahead
    assert np.allclose(held.loc[10, 2] - held.loc[10, 1], 0.7)  # in traffic: held 0.7s behind


def two_car_race(pace2, offset2, total=12):
    rows = []
    for car, pace, offset in ((1, 92.0, 0.0), (2, pace2, offset2)):
        for lap in range(1, total + 1):
            rows.append({"RaceId": 1, "Year": 2024, "Round": 1, "Track": "X", "TotalLaps": total, "DriverNumber": car,
                         "Driver": f"D{car}", "Team": "T", "LapNumber": lap, "Stint": 1, "Compound": "MEDIUM",
                         "CNumber": 3.0, "TyreLife": lap, "PitIn": False, "PitOut": False, "StartTrackTemp": 30.0,
                         "StartAirTemp": 20.0, "LapTimeSeconds": pace,
                         "LapStart": T0 + pd.Timedelta(seconds=offset + (lap - 1) * pace),
                         "input_ok": True, "score_ok": True, "rain_ok": True})
    return pd.DataFrame(rows), pd.Series("GREEN", index=range(1, total + 1), dtype=object)


def test_cumulative_rule_passes_once_one_minus_the_product_reaches_a_half():
    # p = 0.2 a lap at a 0.5s advantage: 1 - 0.8^k first reaches 0.5 at k = 4.
    traffic = rp.Traffic(intercept=np.log(0.25) - 0.5, slope=1.0, min_gap=0.7, rule="cumulative")
    assert np.isclose(traffic.p_pass(0.5, "X"), 0.2)
    laps, timeline = two_car_race(91.5, 1.8)  # 0.3s behind car 1 at the start of lap 4
    out = rp.replay(laps, 4, None, rp.Components(ratio={"GREEN": 1.0}), timeline, pace="median", traffic=traffic)
    gap = out[2] - out[1]
    assert np.allclose(gap.loc[4:6], 0.7)  # held on laps 4, 5 and 6
    assert gap.loc[7] < 0  # passes on the fourth lap behind
    threshold = rp.Traffic(**{**traffic.__dict__, "rule": "threshold"})
    held = rp.replay(laps, 4, None, rp.Components(ratio={"GREEN": 1.0}), timeline, pace="median", traffic=threshold)
    assert ((held[2] - held[1]).loc[4:] > 0).all()  # the old rule never lets it by


def test_cumulative_rule_never_passes_without_a_pace_advantage():
    traffic = rp.Traffic(intercept=0.0, slope=1.0, min_gap=0.7, rule="cumulative")  # p = 0.5 at zero advantage
    laps, timeline = two_car_race(92.0, 0.3)
    out = rp.replay(laps, 4, None, rp.Components(ratio={"GREEN": 1.0}), timeline, pace="median", traffic=traffic)
    assert ((out[2] - out[1]) > 0).all()


def test_costed_offsets_take_the_traffic_cost_off_laps_in_traffic():
    laps, timeline = two_car_race(92.0, 0.5)  # car 2 always 0.5s behind car 1: every lap in traffic
    traffic = rp.Traffic(costs=(0.3, 0.15), min_gap=0.7)
    plain = rp.lap_predictions(laps, 6, None, pace="median")
    costed = rp.lap_predictions(laps, 6, None, pace="median", offsets="costed", costs=traffic.costs)
    car2 = laps["DriverNumber"] == 2
    assert np.allclose(plain[car2] - costed[car2], 0.3)
    assert np.allclose(plain[~car2], costed[~car2])  # the leader has no car ahead


def test_cumulative_traffic_and_costed_offsets_pass_the_garbage_test(setup):
    model, held, timeline, comps = setup
    comps = rp.Components(**{**comps.__dict__, "vsc_slope": 0.38, "vsc_loss_drop": 4.0})
    traffic = rp.Traffic(intercept=-2.6, slope=1.7, track={"T1": 0.3}, min_gap=0.7, rule="cumulative", costs=(0.32, 0.15))
    vsc = [(T0 + pd.Timedelta(seconds=3000), T0 + pd.Timedelta(seconds=3150))]
    kwargs = dict(monotone=True, offsets="costed", traffic=traffic, vsc_periods=vsc)
    for pace in ("model", "median"):
        clean = rp.replay(held, 20, model, comps, timeline, pace, **kwargs)
        noisy = rp.replay(garbage(held, 20, np.random.default_rng(3)), 20, model, comps, timeline, pace, **kwargs)
        pd.testing.assert_frame_equal(clean, noisy)
