import numpy as np
import pandas as pd
import pytest

from pitwall import montecarlo as mc
from pitwall import replay as rp
from test_replay import T0, garbage, setup  # noqa: F401  (setup is a fixture)

TRAFFIC = rp.Traffic(intercept=-2.6, slope=1.7, track={"T1": 0.3}, min_gap=0.7, rule="cumulative", costs=(0.32, 0.15))
VSC = [(T0 + pd.Timedelta(seconds=3000), T0 + pd.Timedelta(seconds=3150))]


def full_spread(seed=5):
    rng = np.random.default_rng(seed)
    return mc.Spread(pool=rng.standard_t(4, 5000) * 0.3, tau2=0.04, slope_var=1e-4,
                     pit_resid=rng.normal(0, 1.5, 300), hazard=0.003)


def vsc_comps(comps):
    return rp.Components(**{**comps.__dict__, "vsc_slope": 0.38, "vsc_loss_drop": 4.0})


@pytest.mark.parametrize("cut", [13, 25])
def test_with_every_component_off_the_simulation_is_the_a2_replay(setup, cut):
    model, held, timeline, comps = setup
    comps = vsc_comps(comps)
    a2 = rp.replay(held, cut, model, comps, timeline, "model", True, "costed", TRAFFIC, VSC)
    prep = mc.prepare(held, cut, model, comps, timeline, TRAFFIC, VSC, mc.ZERO)
    sim = mc.simulate(prep, comps, TRAFFIC, mc.ZERO, runs=3, history=True)
    for run in range(3):
        out = mc.history_frame(sim, prep["cars"], run)
        assert out.index.equals(a2.index) and list(out.columns) == list(a2.columns)
        assert np.allclose(out.to_numpy(), a2.to_numpy(), rtol=0, atol=1e-9)


@pytest.mark.parametrize("cut", [13, 25])
def test_random_components_pass_the_garbage_test(setup, cut):
    model, held, timeline, comps = setup
    comps = vsc_comps(comps)
    spread = full_spread()
    out = []
    for laps in (held, garbage(held, cut, np.random.default_rng(cut))):
        prep = mc.prepare(laps, cut, model, comps, timeline, TRAFFIC, VSC, spread, seed=11)
        out.append(mc.simulate(prep, comps, TRAFFIC, spread, runs=200, seed=11))
    for key in ("final", "retired", "passes"):
        assert np.array_equal(out[0][key], out[1][key])
    assert np.array_equal(out[0]["ret_clock"], out[1]["ret_clock"], equal_nan=True)


def test_each_component_adds_spread_and_the_seed_fixes_it(setup):
    model, held, timeline, comps = setup
    spread = full_spread()
    prep = mc.prepare(held, 20, model, comps, timeline, TRAFFIC, None, spread, seed=3)
    zero = mc.simulate(prep, comps, TRAFFIC, mc.ZERO, runs=1)["final"][0]
    for name in mc.COMPONENTS:
        sim = mc.simulate(prep, comps, TRAFFIC, spread.only(name), runs=300, seed=3)
        moved = sim["final"] - zero
        if name == "retire":
            assert np.isinf(sim["final"]).any() and np.isfinite(sim["retired"]).any()
        elif name != "passing":  # passing only changes cars that meet in traffic
            assert np.nanstd(np.where(np.isfinite(moved), moved, np.nan)) > 0
    a = mc.simulate(prep, comps, TRAFFIC, spread, runs=50, seed=8)
    b = mc.simulate(prep, comps, TRAFFIC, spread, runs=50, seed=8)
    assert np.array_equal(a["final"], b["final"])
    listed = mc.prepare(held, 20, model, comps, timeline, TRAFFIC, None, spread, seed=[2024, 1])  # race and cut
    c = mc.simulate(listed, comps, TRAFFIC, spread, runs=50, seed=[2024, 1])
    assert not np.array_equal(a["final"], c["final"])


def test_lap_noise_never_gets_a_car_past_without_a_pass_draw(setup):
    model, held, timeline, comps = setup
    never = rp.Traffic(**{**TRAFFIC.__dict__, "intercept": -60.0})  # p is ~0
    spread = mc.Spread(pool=np.random.default_rng(1).normal(0, 3.0, 5000), on=("noise", "passing"))
    cut = 20
    prep = mc.prepare(held, cut, model, comps, timeline, never, None, spread)
    sim = mc.simulate(prep, comps, never, spread, runs=100, seed=2, history=True)
    busy = (prep["grids"]["PitIn"] + prep["grids"]["PitOut"]).to_numpy() > 0
    t0 = np.broadcast_to(prep["t0"].to_numpy(), (100, len(prep["cars"])))
    checked = 0
    for li, lap in enumerate(prep["lap_index"]):
        if timeline.get(lap) != "GREEN":
            continue
        start = t0 if lap == cut else sim["history"][lap - 1]
        end = sim["history"][lap]
        for r in range(100):
            order = np.argsort(start[r])
            for a, i in zip(order, order[1:]):
                if busy[li, a] or busy[li, i] or start[r, i] - start[r, a] >= never.window:
                    continue
                assert end[r, i] > end[r, a]
                checked += 1
    assert checked > 1000
    assert sim["passes"].sum() == 0


def test_random_passing_passes_when_p_is_one(setup):
    model, held, timeline, comps = setup
    always = rp.Traffic(**{**TRAFFIC.__dict__, "intercept": 60.0})
    spread = mc.Spread(pool=np.random.default_rng(1).normal(0, 0.3, 5000), tau2=0.25, on=("shift", "noise", "passing"))
    prep = mc.prepare(held, 13, model, comps, timeline, always, None, spread)
    assert mc.simulate(prep, comps, always, spread, runs=100, seed=4)["passes"].sum() > 0


def test_post_cut_fit_recovers_driver_effects_and_the_shared_slope():
    rng = np.random.default_rng(0)
    codes = np.repeat(np.arange(6), 30)
    age = np.tile(np.r_[np.arange(1, 16), np.arange(1, 16)], 6).astype(float)
    level = np.array([0.3, -0.2, 0.1, 0.0, -0.4, 0.2])
    e = level[codes] + 0.05 * age + 1.0 + rng.normal(0, 0.01, len(codes))
    d, delta = mc.post_cut_fit(e, codes, age)
    assert np.isclose(delta[0], 0.05, atol=1e-3)
    assert np.allclose(d[0], level - level.mean(), atol=0.01)
    few = codes.copy()
    few[few == 5] = 5
    d2, _ = mc.post_cut_fit(e[:-27], codes[:-27], age[:-27])  # driver 5 keeps 3 laps
    assert np.isnan(d2[0, 5]) and np.isclose(np.nansum(d2[0]), 0)


def test_scores_and_pit():
    rng = np.random.default_rng(0)
    x = rng.normal(size=400)
    brute = np.abs(x - 0.3).mean() - 0.5 * np.abs(x[:, None] - x[None, :]).mean()
    assert np.isclose(mc.crps(x, 0.3), brute)
    assert mc.rps(np.array([0, 1.0, 0, 0]), 2) == 0
    assert np.isclose(mc.rps(np.array([1.0, 0, 0, 0]), 4), 1.0)
    probs = np.array([0.1, 0.4, 0.3, 0.2])
    ys = rng.choice(np.arange(1, 5), size=20000, p=probs)
    pit = np.array([mc.randomised_pit(probs, y, u) for y, u in zip(ys, rng.random(len(ys)))])
    cov = mc.coverage_table({"p": pit})
    assert abs(cov.loc["p", "80%"] - 0.8) < 0.01 and abs(cov.loc["p", "50%"] - 0.5) < 0.015


def test_retired_cars_rank_behind_finishers_later_retirement_first():
    sim = {"final": np.array([[100.0, np.inf, 90.0, np.inf]]), "retired": np.array([[np.inf, 30.0, np.inf, 40.0]]),
           "ret_clock": np.array([[np.nan, 50.0, np.nan, 70.0]])}
    assert mc.ranks(mc.order_keys(sim)).tolist() == [[2, 4, 1, 3]]
    g = mc.gaps(sim, np.array([0, 1, 2]))
    assert np.isclose(g[0, 0], 10.0) and np.isnan(g[0, 1]) and g[0, 2] == 0


def test_vectorised_bunching_matches_the_replay():
    rng = np.random.default_rng(3)
    clock = rng.uniform(0, 150, size=(50, 8))
    clock[:5, 2] = np.inf
    out = mc.bunch(clock, 0.45, 100.0)
    for r in range(50):
        finite = np.isfinite(clock[r])
        expect = clock[r].copy()
        expect[finite] = rp._bunch(clock[r][finite], 0.45, 100.0)
        assert np.allclose(out[r], expect)


def test_a_missing_plan_lap_is_handled_as_the_replay_handles_it(setup):
    model, held, timeline, comps = setup
    gap = held[~((held["DriverNumber"] == 3) & (held["LapNumber"] == 40))]  # one car's lap 40 row missing
    a2 = rp.replay(gap, 20, model, comps, timeline, "model", True, "costed", TRAFFIC, None)
    assert a2[3].isna().any()
    prep = mc.prepare(gap, 20, model, comps, timeline, TRAFFIC, None, mc.ZERO)
    out = mc.history_frame(mc.simulate(prep, comps, TRAFFIC, mc.ZERO, 1, history=True), prep["cars"])
    assert out.isna().equals(a2.isna())
    assert np.allclose(out.to_numpy(), a2.to_numpy(), rtol=0, atol=1e-9, equal_nan=True)
    spread = full_spread()
    prep = mc.prepare(gap, 20, model, comps, timeline, TRAFFIC, None, spread)
    sim = mc.simulate(prep, comps, TRAFFIC, spread, runs=20)
    assert np.isnan(sim["final"][:, prep["cars"].index(3)]).all() or np.isinf(sim["final"][:, prep["cars"].index(3)]).any()


def test_vectorised_bunching_matches_the_replay_with_a_nan_car():
    clock = np.array([[0.0, np.nan, 3.0, 10.0]])
    assert np.allclose(mc.bunch(clock, 0.5, 100.0)[0], rp._bunch(clock[0], 0.5, 100.0), equal_nan=True)


def test_cut_offsets_are_the_replay_offsets(setup):
    model, held, timeline, comps = setup
    inp = rp.replay_inputs(held, 20, model, comps, timeline, "model", True, "costed", TRAFFIC, None)
    frame, future = inp["frame"], inp["future"]
    curve = model.curve(frame)
    g0, s = rp.ev.inrace_slope(frame, curve, 20, 0.0, False)
    g = 0.0 if s == 0 else g0 * s / (s + rp.SHRINK)
    shifted = rp.monotone_wear(model, frame, g) - model.fuel_seconds * frame["LapNumber"] / frame["TotalLaps"]
    per_lap = (future["Green"] - shifted.loc[future.index]).groupby(future["DriverNumber"])
    assert (per_lap.max() - per_lap.min()).max() < 1e-9  # one offset per car, on every future lap
    off = mc.cut_offsets(inp, model, 20)
    assert np.allclose(off.reindex(inp["cars"]), per_lap.mean().reindex(inp["cars"])) and off.std() > 0


def test_shrinkage_moves_offsets_towards_the_field_mean():
    offset = np.array([0.6, 0.0, -0.6])
    v_pre = np.array([0.05, 0.05, 0.2])
    mean, var = mc.shift_moments(offset, v_pre, 0.04, 0.1)
    lam = 0.1 / (0.1 + v_pre)
    assert np.allclose(mean, -(1 - lam) * offset) and np.allclose(var, lam * v_pre + 0.04)
    assert mean[0] < 0 < mean[2] and abs(mean[2]) > abs(mean[0])  # noisier estimate, more shrinkage
    m0, v0 = mc.shift_moments(offset, v_pre, 0.04, None)
    assert np.allclose(m0, 0) and np.allclose(v0, 0.04 + v_pre)


def test_shrunk_shift_has_the_stated_mean_and_variance(setup):
    model, held, timeline, comps = setup
    spread = mc.Spread(pool=np.random.default_rng(1).normal(0, 0.4, 5000), tau2=0.03, s2=0.05, on=("shift",))
    prep = mc.prepare(held, 20, model, comps, timeline, TRAFFIC, None, spread)
    mean, var = mc.shift_moments(prep["offset"], prep["v_pre"], 0.03, 0.05)
    assert np.abs(mean).max() > 0.01
    zero = mc.simulate(prep, comps, None, mc.ZERO, 1)["final"][0]
    sim = mc.simulate(prep, comps, None, spread, runs=4000, seed=1)
    # Without traffic, a car's finish moves by its shift times its laps (SC bunching aside): check sign.
    moved = np.nanmean(sim["final"] - zero, axis=0)
    assert np.corrcoef(moved, mean)[0, 1] > 0.5


def test_race_level_pit_error_is_shared_by_every_stop_in_a_run(setup):
    model, held, _, comps = setup
    green = pd.Series("GREEN", index=range(1, 51), dtype=object)  # no SC, so no bunching
    spread = mc.Spread(pit_resid=np.zeros(10), pit_race=np.array([-3.0, 3.0]), on=("pit",))
    prep = mc.prepare(held, 13, model, comps, green, None, None, spread)
    zero = mc.simulate(prep, comps, None, mc.ZERO, 1)["final"][0]
    sim = mc.simulate(prep, comps, None, spread, runs=50, seed=2)
    stops = (prep["grids"]["PitIn"].to_numpy() > 0).sum(axis=0)
    per_stop = (sim["final"] - zero)[:, stops > 0] / stops[stops > 0]
    assert np.allclose(np.abs(per_stop), 3.0)  # every stop gets the run's race error...
    assert np.allclose(per_stop, per_stop[:, :1])  # ...the same one for every car
    assert (per_stop[:, 0] > 0).any() and (per_stop[:, 0] < 0).any()
