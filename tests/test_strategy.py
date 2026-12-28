import numpy as np
import pandas as pd
import pytest

from pitwall import montecarlo as mc
from pitwall import replay as rp
from pitwall import strategy as sg
from test_montecarlo import TRAFFIC, VSC, full_spread, vsc_comps
from test_replay import garbage, setup  # noqa: F401  (setup is a fixture)

CAR, IN_LAP = 1, 12  # synthetic driver 1 stops on laps 12 and 30


def green_timeline():
    return pd.Series("GREEN", index=range(1, 51), dtype=object)


def sims(laps, model, comps, timeline, traffic, vsc, spread, cut, compounds=None, runs=200, seed=7):
    prep = mc.prepare(laps, cut, model, comps, timeline, traffic, vsc, spread, seed=seed, compounds=compounds,
                      draws="lap")
    return prep, mc.simulate(prep, comps, traffic, spread, runs=runs, seed=seed)


def test_neutral_compounds_change_nothing(setup):
    model, held, timeline, comps = setup
    comps = vsc_comps(comps)
    spread = full_spread()
    a = mc.prepare(held, 10, model, comps, timeline, TRAFFIC, VSC, spread, seed=3)
    b = mc.prepare(held, 10, model, comps, timeline, TRAFFIC, VSC, spread, seed=3, compounds=rp.Compounds())
    for k in a["grids"]:
        assert a["grids"][k].equals(b["grids"][k])
    assert np.array_equal(a["offset"], b["offset"])
    sa = mc.simulate(a, comps, TRAFFIC, spread, runs=100, seed=3)
    sb = mc.simulate(b, comps, TRAFFIC, spread, runs=100, seed=3)
    assert np.array_equal(sa["final"], sb["final"])


def test_compound_factors_and_gaps_are_anchored_at_medium():
    c = rp.Compounds(m=1.5, gap=0.2, wear_scale=0.75)
    assert c.factor("MEDIUM") == 0.75 and c.factor("SOFT") == pytest.approx(1.125) and c.factor("HARD") == pytest.approx(0.5)
    assert c.pace("MEDIUM") == 0.0 and c.pace("SOFT") == -0.2 and c.pace("HARD") == 0.2
    assert rp.Compounds(fuel_only=True).factor("SOFT") == 0.0
    w = np.array([0.0, 0.1, 0.3])
    assert np.allclose(rp.scale_wear(w + 2.0, 1.5), 2.0 + 1.5 * w)


def test_the_pace_gap_counts_only_relative_to_the_compound_before_the_cut(setup):
    model, held, timeline, comps = setup
    cut = 10  # every car is still on its first set
    base = rp.replay_inputs(held, cut, model, comps, timeline, "model", True, "costed", TRAFFIC, None)
    gap = rp.replay_inputs(held, cut, model, comps, timeline, "model", True, "costed", TRAFFIC, None,
                           rp.Compounds(gap=0.3))
    f = base["future"]
    first = held[held["LapNumber"] == 1].set_index("DriverNumber")["Compound"]
    step = f["Compound"].map(rp.COMPOUND_STEP) - f["DriverNumber"].map(first).map(rp.COMPOUND_STEP)
    assert np.allclose(gap["future"]["Green"] - f["Green"], 0.3 * step)


def test_keeping_the_actual_lap_reproduces_the_base_simulation_exactly(setup):
    model, held, timeline, comps = setup
    comps = vsc_comps(comps)
    spread = full_spread()
    same = sg.move_stop(held, CAR, IN_LAP, IN_LAP)
    assert same[rp.PLAN_COLUMNS].equals(held[rp.PLAN_COLUMNS])
    _, a = sims(held, model, comps, timeline, TRAFFIC, VSC, spread, 6, sg.BASE)
    _, b = sims(same, model, comps, timeline, TRAFFIC, VSC, spread, 6, sg.BASE)
    for key in ("final", "retired", "passes"):
        assert np.array_equal(a[key], b[key])


def test_move_stop_rebuilds_the_two_stints_around_the_new_lap(setup):
    _, held, _, _ = setup
    moved = sg.move_stop(held, CAR, IN_LAP, 15).set_index(["DriverNumber", "LapNumber"])
    old = held.set_index(["DriverNumber", "LapNumber"])
    car = moved.loc[CAR]
    assert car.loc[15, "PitIn"] and car.loc[16, "PitOut"] and not car.loc[12, "PitIn"] and not car.loc[13, "PitOut"]
    assert (car.loc[1:15, "Compound"] == old.loc[(CAR, 1), "Compound"]).all()
    assert (car.loc[16:30, "Compound"] == old.loc[(CAR, 13), "Compound"]).all()
    assert car.loc[15, "TyreLife"] == old.loc[(CAR, 12), "TyreLife"] + 3
    assert car.loc[16, "TyreLife"] == old.loc[(CAR, 13), "TyreLife"]  # the same set, fitted at its actual age
    assert car.loc[30, "PitIn"] and car.loc[31:].equals(old.loc[CAR].loc[31:])  # the next stop is untouched
    others = moved.drop(index=CAR, level=0)
    assert others.equals(old.drop(index=CAR, level=0))


def test_options_share_every_draw(setup):
    model, held, _, comps = setup
    timeline = green_timeline()  # no bunching, so a draw's effect adds up directly
    spread = full_spread()
    moved = sg.move_stop(held, CAR, IN_LAP, 16)
    pa, a = sims(held, model, comps, timeline, None, None, spread, 6, sg.BASE)
    pb, b = sims(moved, model, comps, timeline, None, None, spread, 6, sg.BASE)
    # The noise layout and each car's slot are the same, so every car gets the same noise by lap.
    assert pa["layout"].equals(pb["layout"]) and np.array_equal(pa["slot"], pb["slot"])
    # Without traffic, cars whose plan didn't change finish at exactly the same time in every run.
    col = pa["cars"].index(CAR)
    keep = [i for i in range(len(pa["cars"])) if i != col]
    assert np.array_equal(a["final"][:, keep], b["final"][:, keep])
    # The moved stop keeps its own pit residual: with only pit loss random, the car's pit draws add
    # the same amount under both plans.
    pit = spread.only("pit")
    za = mc.simulate(pa, comps, None, mc.ZERO, runs=1)["final"][0, col]
    zb = mc.simulate(pb, comps, None, mc.ZERO, runs=1)["final"][0, col]
    da = mc.simulate(pa, comps, None, pit, runs=200, seed=7)["final"][:, col] - za
    db = mc.simulate(pb, comps, None, pit, runs=200, seed=7)["final"][:, col] - zb
    assert np.allclose(da, db, atol=1e-9) and da.std() > 0


@pytest.mark.parametrize("new_lap", [12, 16])
def test_stage_c_passes_the_garbage_test(setup, new_lap):
    model, held, timeline, comps = setup
    comps = vsc_comps(comps)
    spread = full_spread()
    cut = 6
    out = []
    for laps in (held, garbage(held, cut, np.random.default_rng(new_lap))):
        option = sg.move_stop(laps, CAR, IN_LAP, new_lap)
        out.append(sims(option, model, comps, timeline, TRAFFIC, VSC, spread, cut, sg.BASE)[1])
    for key in ("final", "retired", "passes"):
        assert np.array_equal(out[0][key], out[1][key])


def test_options_respect_stint_limits_and_red_flags(setup):
    _, held, _, _ = setup
    timeline = green_timeline()
    timeline.loc[17] = "RED"
    longest = sg.longest_stints(held)
    opts = sg.options(held, CAR, IN_LAP, timeline, longest, first=6, last=16)
    rows = held[held["DriverNumber"] == CAR].set_index("LapNumber")
    cap1 = longest[("T1", rows.loc[IN_LAP, "Compound"])]
    cap2 = longest[("T1", rows.loc[IN_LAP + 1, "Compound"])]
    for b in range(6, IN_LAP + sg.WINDOW + 1):
        ok = b + 1 <= 16 and (b == IN_LAP or (b <= cap1 and 30 - b <= cap2)) and b >= 3
        assert (b in opts) == ok, b
    assert IN_LAP in opts and max(opts) == 15  # the out-lap must come before the last lap


def test_cut_weight_and_stop_cut():
    assert sg.cut_weight(60, 15) == 0.0 and sg.cut_weight(60, 30) == 1.0 and sg.cut_weight(60, 50) == 1.0
    assert sg.cut_weight(60, 22) == pytest.approx(7 / 15)
    assert sg.stop_cut(60, 14) is None  # before 25% distance
    assert sg.stop_cut(60, 20) == 15 and sg.stop_cut(60, 30) == 22 and sg.stop_cut(60, 55) == 30


def result_rows(setting_rows):
    rows = []
    for setting in ["base", *sg.REQUIRED]:
        for lap, (mean, p) in setting_rows.get(setting, setting_rows["base"]).items():
            rows.append({"Setting": setting, "Lap": lap, "mean": mean, "p": p})
    return pd.DataFrame(rows)


def test_verdicts_are_checked_in_order():
    tl = green_timeline()
    clear = {"base": {20: (2.0, 0.9), 21: (0.5, 0.6)}}
    v = sg.verdict(result_rows(clear), 22, tl)
    assert v.kind == "a" and v.lap == 20 and not v.sc_only and v.best_green == 20
    none = {"base": {20: (0.5, 0.6), 21: (-1.0, 0.2)}}
    assert sg.verdict(result_rows(none), 22, tl).kind == "b"
    mixed = {"base": {20: (2.0, 0.9)}, "gap 0.4": {20: (0.4, 0.6)}}
    v = sg.verdict(result_rows(mixed), 22, tl)
    assert v.kind == "c" and v.changes["gap 0.4"] == [] and v.changes["base"] == [20]
    sc = tl.copy()
    sc.loc[20] = "SC"
    both = {"base": {20: (5.0, 0.95), 18: (1.5, 0.85)}}
    v = sg.verdict(result_rows(both), 22, sc)
    assert v.kind == "a" and v.lap == 20 and v.sc_only and v.best_green == 18


def test_the_range_guard_needs_every_checked_cut_inside_the_range():
    assert sg.CUT_RANGE == (0.25, 0.5)
    ok = {0.25: True, 0.375: True, 0.5: True, 0.65: False}  # 65% is outside the range: doesn't block
    assert sg.range_guard(ok)[0]
    assert not sg.range_guard({**ok, 0.375: False})[0]
    assert not sg.range_guard({0.25: True, 0.5: True})[0]  # 37.5% missing
    assert sg.stop_cut(60, 55) == 30  # a late stop uses the 50% cut


def test_clear_air_means_no_car_within_3s_at_any_lap_start(setup):
    _, held, _, _ = setup
    laps = held.copy()
    # The synthetic field runs 0.5s apart: nobody is in clear air.
    assert not sg.clear_air(laps, CAR, [10, 11, 12])
    # Move car 1 a minute clear of everyone over laps 10-12: clear air there, not over laps 9-12.
    rows = (laps["DriverNumber"] == CAR) & laps["LapNumber"].between(10, 12)
    laps.loc[rows, "LapStart"] = laps.loc[rows, "LapStart"] - pd.Timedelta(seconds=60)
    assert sg.clear_air(laps, CAR, [10, 12])
    assert not sg.clear_air(laps, CAR, [9, 12])


def test_after_an_undercut_fail_only_clear_air_stops_get_answers():
    stops = pd.DataFrame({"Car": [1, 2, 3], "ClearAir": [True, False, True]})
    assert sg.answer_pool(stops, undercut_passed=True)["Car"].tolist() == [1, 2, 3]
    assert sg.answer_pool(stops, undercut_passed=False)["Car"].tolist() == [1, 3]


def test_lapped_traffic_is_flagged_not_counted_as_dirty_air(setup):
    _, held, _, _ = setup
    laps = held.copy()
    rows = (laps["DriverNumber"] == CAR) & laps["LapNumber"].between(10, 12)
    laps.loc[rows, "LapStart"] = laps.loc[rows, "LapStart"] - pd.Timedelta(seconds=60)
    # Car 2 on lap 9 crosses the line 1s after car 1 starts lap 10: a different lap.
    other = (laps["DriverNumber"] == 2) & (laps["LapNumber"] == 9)
    start10 = laps.loc[(laps["DriverNumber"] == CAR) & (laps["LapNumber"] == 10), "LapStart"].iloc[0]
    laps.loc[other, "LapStart"] = start10 + pd.Timedelta(seconds=1)
    assert sg.clear_air(laps, CAR, [10, 12]) and sg.lapped_near(laps, CAR, [10, 12])


def with_clock(held):
    """The synthetic race with lap starts that add up from its lap times (car 1 is the fastest)."""
    laps = held.sort_values(["DriverNumber", "LapNumber"]).copy()
    before = laps.groupby("DriverNumber")["LapTimeSeconds"].cumsum() - laps["LapTimeSeconds"]
    laps["LapStart"] = pd.Timestamp("2024-01-01", tz="UTC") + pd.to_timedelta(before, unit="s")
    return laps


def test_a_red_flag_after_the_cut_makes_a_stop_ineligible(setup):
    _, held, _, _ = setup
    laps, tl = with_clock(held), green_timeline()
    assert sg.cut_short(laps, CAR, 6, tl) is None
    tl.loc[33] = "RED"
    assert sg.cut_short(laps, CAR, 6, tl) == "red flag"
    early = green_timeline()
    early.loc[2] = "RED"  # before the cut: the replay still reaches the finish
    assert sg.cut_short(laps, CAR, 6, early) is None


def test_a_car_that_did_not_reach_the_flag_is_ineligible(setup):
    _, held, _, _ = setup
    laps, tl = with_clock(held), green_timeline()
    retired = laps[~((laps["DriverNumber"] == CAR) & (laps["LapNumber"] > 38))]
    assert not sg.ran_to_the_end(retired, CAR)
    assert sg.cut_short(retired, CAR, 6, tl) == "not running at the end"
    # The plan really does invent the missing laps, which is why the stop can't be compared.
    assert rp._plan(retired, 6, [CAR])["LapNumber"].max() == 50
    # An untimed last lap (parked on track) doesn't count as finishing.
    parked = laps.copy()
    parked.loc[(parked["DriverNumber"] == CAR) & (parked["LapNumber"] >= 50), "LapTimeSeconds"] = np.nan
    assert not sg.ran_to_the_end(parked, CAR)


def test_a_lapped_car_that_took_the_flag_is_eligible(setup):
    _, held, _, _ = setup
    laps, tl = held.copy(), green_timeline()
    slow = laps["DriverNumber"] == 2
    laps.loc[slow, "LapTimeSeconds"] += 3.0  # 150s over the race: more than a lap down
    laps = with_clock(laps)
    laps = laps[~((laps["DriverNumber"] == 2) & (laps["LapNumber"] == 50))]
    assert sg.ran_to_the_end(laps, 2) and sg.cut_short(laps, 2, 6, tl) is None
    # The same car stopping three laps earlier did not take the flag, whatever its status says.
    assert not sg.ran_to_the_end(laps[~((laps["DriverNumber"] == 2) & (laps["LapNumber"] > 46))], 2)


def test_p_time_counts_only_faster_finishes():
    base = {"final": np.array([[100.0], [100.0], [np.inf]]), "retired": np.array([[np.inf], [np.inf], [30.0]]),
            "ret_clock": np.array([[np.nan], [np.nan], [50.0]])}
    alt = {"final": np.array([[99.0], [101.0], [np.inf]]), "retired": base["retired"], "ret_clock": base["ret_clock"]}
    r = sg.compare(base, alt, 0)
    assert r["p_time"] == pytest.approx(1 / 3) and r["mean"] == pytest.approx(0.0)
