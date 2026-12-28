import numpy as np
import pandas as pd
import pytest

from pitwall import evaluation as ev
from pitwall import stops as sp
from synthetic import synthetic_race

TOTAL, CUT = 50, 13


def race(race_id, track, seed=0, shift=0):
    laps = synthetic_race(race_id, track=track, total=TOTAL, noise=0.05, seed=seed).sort_values(["DriverNumber", "LapNumber"])
    if shift:  # a different strategy: every stop `shift` laps later
        out = []
        for _, g in laps.groupby("DriverNumber"):
            g = g.copy()
            for col in ("Stint", "Compound", "CNumber"):
                g[col] = [g[col].iloc[max(i - shift, 0)] for i in range(len(g))]
            g["TyreLife"] = g.groupby("Stint").cumcount() + 1
            out.append(g)
        laps = pd.concat(out)
    before = laps.groupby("DriverNumber")["LapTimeSeconds"].cumsum() - laps["LapTimeSeconds"]
    laps["LapStart"] = pd.Timestamp("2024-01-01", tz="UTC") + pd.to_timedelta(before, unit="s")
    return laps.reset_index(drop=True)


def timeline(sc=()):
    t = pd.Series("GREEN", index=range(1, TOTAL + 1), dtype=object)
    t.loc[list(sc)] = "SC"
    return t


def control(rows):
    d = pd.DataFrame(rows, columns=["date", "message"])
    return d.assign(date=pd.to_datetime(d["date"], utc=True), flag=None)


@pytest.fixture(scope="module")
def races():
    return {1: race(1, "A", 1), 2: race(2, "A", 2, 3), 3: race(3, "B", 3), 4: race(4, "C", 4, 5)}


@pytest.fixture(scope="module")
def facts(races):
    return {r: sp.race_facts(l, timeline([20, 21, 22] if r == 1 else [30, 31] if r == 3 else [])) for r, l in races.items()}


def same_fit(a, b):
    flat = lambda f: np.concatenate([np.ravel(list(v.values()) if isinstance(v, dict) else v).astype(float)  # noqa: E731
                                     for v in (f.typical, [f.longest], f.beta, f.mu, f.sd, f.start, f.next_share, f.again, [f.k])]
                                    + [f.moves[c] for c in sp.DRY] + [np.sort(f.length[k]).astype(float) for k in ("SC", "VSC")])
    x, y = flat(a), flat(b)
    return x.shape == y.shape and np.array_equal(x, y)


def predict(f, laps, rc=None):
    state = sp.state_at_cut(laps, CUT)
    now = sp.open_neutral(rc, laps, CUT) if rc is not None else None
    sim = sp.forecast(f, state, 200, 5, now)
    return [sim["Next"], sim["Stops"], sim["Neutral"], *sp.fixed_rule(f, state, now)]


def test_nothing_after_the_cut_changes_a_prediction(facts, races):
    f, laps = sp.fit(facts, 1, "A"), races[1]
    base = pd.Timestamp("2024-01-01", tz="UTC")
    now = laps.loc[laps["LapNumber"] == CUT, "LapStart"].min()
    rc = control([(now - pd.Timedelta(seconds=100), "SAFETY CAR DEPLOYED"), (now + pd.Timedelta(seconds=90), "SAFETY CAR IN THIS LAP")])
    want = predict(f, laps, rc)
    assert sp.open_neutral(rc, laps, CUT) == ("SC", 2)
    later = laps["LapNumber"] > CUT
    junk = laps.copy()
    junk.loc[later, ["Compound", "TyreLife", "Stint", "LapTimeSeconds", "TotalLaps"]] = ["SOFT", 99, 9, 1.0, 7]
    junk.loc[later, "LapStart"] = base
    junk.loc[junk["LapNumber"] == CUT, "LapTimeSeconds"] = 1.0
    for other in (junk, laps[~later]):
        assert all(np.array_equal(a, b) for a, b in zip(want, predict(f, other, rc)))
    # A different future in race control: the SC never ends, or becomes a red flag.
    assert all(np.array_equal(a, b) for a, b in zip(want, predict(f, laps, rc.iloc[:1])))
    red = rc.assign(flag=[None, "RED"])
    assert all(np.array_equal(a, b) for a, b in zip(want, predict(f, laps, red)))


def test_changing_the_tyre_history_before_the_cut_changes_the_prediction(facts, races):
    f, laps = sp.fit(facts, 1, "A"), races[1]
    earlier = laps.copy()  # car 1 stopped five laps before the cut instead of one
    earlier.loc[(earlier["DriverNumber"] == 1) & (earlier["LapNumber"] <= CUT), "TyreLife"] += 5
    assert not np.array_equal(predict(f, laps)[0][:, 0], predict(f, earlier)[0][:, 0])
    one = laps.copy()  # car 1 has used only one compound so far
    row = (one["DriverNumber"] == 1) & (one["LapNumber"] == CUT)
    one.loc[(one["DriverNumber"] == 1) & (one["LapNumber"] < CUT), "Compound"] = one.loc[row, "Compound"].iloc[0]
    assert sp.state_at_cut(one, CUT)["needs"][0] and not sp.state_at_cut(laps, CUT)["needs"][0]


def test_the_left_out_race_is_missing_from_every_fitted_input(facts):
    want = sp.fit(facts, 1, "A")
    assert 1 not in want.races
    swapped = {**facts, 1: sp.race_facts(race(1, "A", 9, 11), timeline([5, 6, 7, 8, 40]))}
    assert same_fit(want, sp.fit(swapped, 1, "A"))
    assert same_fit(want, sp.fit({r: x for r, x in facts.items() if r != 1}, 1, "A"))
    # Control: the same change in a race that is used moves the fit, typical stints included.
    used = sp.fit({**facts, 2: swapped[1]}, 1, "A")
    assert not same_fit(want, used) and used.typical != want.typical


def test_the_two_compound_rule_is_enforced(facts, races):
    f = sp.fit(facts, 1, "A")
    f.beta = np.r_[-50.0, np.zeros(len(sp.FEATURES))]  # nobody ever chooses to stop
    state = sp.state_at_cut(races[1], CUT)
    state["needs"] = np.arange(len(state["cars"])) % 2 == 0
    sim = sp.forecast(f, state, 100, 1)
    assert (sim["Stops"][:, state["needs"]] == 1).all() and (sim["Next"][:, state["needs"]] == TOTAL - 1).all()
    assert (sim["Stops"][:, ~state["needs"]] == 0).all() and not sim["Needs"].any()
    assert (sp.fixed_rule(f, state)[1][state["needs"]] >= 1).all()
    # A car that needs a second compound never refits the one it is on, even if that is all others did.
    f.beta = np.r_[50.0, np.zeros(len(sp.FEATURES))]
    f.moves = {c: np.array([c == t for t in sp.DRY], dtype=float) * 0.98 + 0.01 for c in sp.DRY}
    f.typical = {"SOFT": 0.2, "MEDIUM": 0.4, "HARD": 0.6}
    short = {**state, "cut": TOTAL - 1, "needs": np.ones(len(state["cars"]), dtype=bool)}
    assert not sp.forecast(f, short, 100, 1)["Needs"].any()


def test_a_red_flag_swap_counts_as_a_used_compound(races):
    laps = races[1].copy()
    laps["Compound"] = "HARD"
    assert sp.state_at_cut(laps, CUT)["needs"].all()
    needs = sp.state_at_cut(laps, CUT, {1: {"MEDIUM"}, 2: {"HARD"}})["needs"]
    assert not needs[0] and needs[1]


def test_retirements_and_red_flags_are_cut_off_not_counted_as_no_stop(races):
    laps, t = races[1], timeline()
    truth = sp.next_stops(laps, 45, t)
    assert truth["Next"].isna().all() and truth["CutOff"].isna().all()  # ran to the end: chose not to stop
    out = laps[~((laps["DriverNumber"] == 1) & (laps["LapNumber"] > 25))]  # car 1 stops on lap 30
    row = sp.next_stops(out, CUT, t).loc[1]
    assert row.CutOff == "retired" and row.Seen == 24 and np.isnan(row.Next)
    t.loc[31] = "RED"  # car 1's stop on lap 30 has a red out-lap
    row = sp.next_stops(laps, CUT, t).loc[1]
    assert row.CutOff == "red flag" and row.Seen == 29
    kept, dropped = sp.race_facts(laps, timeline()), sp.race_facts(laps, t)
    lost = kept["stops"]["InLap"].isin([30, 31]).sum()
    assert lost and len(dropped["stops"]) == len(kept["stops"]) - lost
    assert not dropped["risk"]["Lap"].isin([30, 31]).any() and dropped["risk"]["Lap"].isin([29, 32]).any()


def test_randomised_pit_puts_no_further_stop_last():
    nxt = np.array([20, 20, 30, 50])  # total 50: one run in four never stops
    row = lambda n=np.nan, c=None, s=np.nan: pd.Series({"Next": n, "CutOff": c, "Seen": s})  # noqa: E731
    assert sp.pit_value(nxt, 50, row(20), 0.0) == 0.0 and sp.pit_value(nxt, 50, row(20), 1.0) == 0.5
    assert sp.pit_value(nxt, 50, row(), 0.0) == 0.75 and sp.pit_value(nxt, 50, row(), 1.0) == 1.0
    assert sp.pit_value(nxt, 50, row(c="retired", s=25), 0.0) == 0.5


def test_pit_is_uniform_when_the_model_is_right():
    rng = np.random.default_rng(0)
    draw = lambda n: np.where(rng.random(n) < 0.4, 50, rng.integers(20, 50, n))  # noqa: E731
    sim, u = draw(4000), []
    for y in draw(3000):
        cut_off = rng.integers(20, 60)  # an unrelated retirement lap
        row = {"Next": np.nan if y == 50 else y, "CutOff": None, "Seen": np.nan}
        if cut_off <= y and cut_off < 50:
            row = {"Next": np.nan, "CutOff": "retired", "Seen": cut_off - 1}
        u.append(sp.pit_value(sim, 50, pd.Series(row), rng.random()))
    u = np.array(u)
    for level in (0.5, 0.8, 0.95):
        assert abs(((u >= (1 - level) / 2) & (u <= (1 + level) / 2)).mean() - level) < 0.03


def test_safety_car_draws_follow_the_fitted_rates(facts):
    f = sp.fit(facts, 4, "C")
    assert f.start["SC"] > 0 and f.start["VSC"] == 0
    paths = sp.neutral_paths(f, CUT, TOTAL, 4000, np.random.default_rng(0))
    assert set(np.unique(paths)) == {0, 1}
    assert abs((paths[:, 0] == 1).mean() - f.start["SC"]) < 0.01
    held = sp.neutral_paths(f, CUT, TOTAL, 50, np.random.default_rng(0), ("SC", 2))
    assert (held[:, 0] == 1).all()
    assert ev.CUTS == (0.25, 0.5)
