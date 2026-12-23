import pandas as pd

from pitwall.stints import prepare_stints

T0 = pd.Timestamp("2024-05-26T13:00:00+00:00")
RED = [(T0 + pd.Timedelta(minutes=4), T0 + pd.Timedelta(minutes=44))]
UNDER_RED = T0 + pd.Timedelta(minutes=5)
RACING = T0 + pd.Timedelta(minutes=90)


def make_stints(*rows) -> pd.DataFrame:
    columns = ["driver_number", "stint_number", "lap_start", "lap_end", "compound"]
    return pd.DataFrame(rows, columns=columns)


def make_pits(*rows) -> pd.DataFrame:
    """Rows of (driver, lap) or (driver, lap, pit entry time)."""
    rows = [(*row, RACING) if len(row) == 2 else row for row in rows]
    return pd.DataFrame(rows, columns=["driver_number", "lap_number", "entry"])


def make_laps(driver: int, last_lap: int, timed: bool = True) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "driver_number": driver,
            "lap_number": range(1, last_lap + 1),
            "lap_duration": 90.0 if timed else float("nan"),
        }
    )


def spans(stints: pd.DataFrame) -> list[tuple[int, int]]:
    return list(zip(stints["lap_start"], stints["lap_end"]))


def kinds(repair) -> list[str]:
    return [fix["kind"] for fix in repair.corrections]


def test_aligned_stints_are_left_alone():
    stints = make_stints((1, 1, 1, 20, "SOFT"), (1, 2, 21, 50, "HARD"))
    repair = prepare_stints(stints, make_pits((1, 20)))
    assert spans(repair.stints) == [(1, 20), (21, 50)]
    assert repair.corrections == [] and repair.problems == []


def test_boundary_one_lap_early_is_corrected_and_logged():
    stints = make_stints((1, 1, 1, 19, "SOFT"), (1, 2, 20, 50, "HARD"))
    repair = prepare_stints(stints, make_pits((1, 20)))
    assert spans(repair.stints) == [(1, 20), (21, 50)]
    assert repair.corrections == [
        {
            "kind": "off_by_one",
            "driver_number": 1,
            "stint_number": 1,
            "lap_start": 1,
            "lap_end": 19,
            "compound": "SOFT",
            "new_lap_end": 20,
        }
    ]


def test_each_stop_is_judged_on_its_own():
    # Russell, Canada 2024: two boundaries a lap early, one already right.
    stints = make_stints(
        (63, 1, 1, 24, "INTERMEDIATE"),
        (63, 2, 25, 45, "INTERMEDIATE"),
        (63, 3, 46, 53, "HARD"),
        (63, 4, 54, 70, "MEDIUM"),
    )
    repair = prepare_stints(stints, make_pits((63, 25), (63, 45), (63, 54)))
    assert spans(repair.stints) == [(1, 25), (26, 45), (46, 54), (55, 70)]
    assert kinds(repair) == ["off_by_one", "off_by_one"]


def test_red_flag_tyre_change_on_lap_1_is_never_an_off_by_one():
    # Verstappen, Monaco 2024: HARD swapped for MEDIUM under the lap 1 red flag, stop on 52.
    stints = make_stints(
        (1, 1, 1, 0, "HARD"), (1, 2, 1, 51, "MEDIUM"), (1, 3, 52, 78, "HARD")
    )
    pits = make_pits((1, 1, UNDER_RED), (1, 52))
    repair = prepare_stints(stints, pits, red_flags=RED)

    lap_1_fixes = [fix for fix in repair.corrections if fix["stint_number"] == 1]
    assert [fix["kind"] for fix in lap_1_fixes] == ["red_flag_change"]
    # The MEDIUM keeps lap 1, so TyreLife counts from the restart.
    assert spans(repair.stints) == [(1, 52), (53, 78)]
    assert repair.stints["compound"].tolist() == ["MEDIUM", "HARD"]
    assert repair.fitted["compound"].tolist() == ["HARD", "MEDIUM", "HARD"]
    assert repair.problems == []


def test_ordinary_lap_1_stop_is_an_off_by_one():
    # Perez, Monaco 2023: a 25s stop on lap 1 with no red flag, recorded as a zero-length stint.
    stints = make_stints((11, 1, 1, 0, "MEDIUM"), (11, 2, 1, 33, "HARD"), (11, 3, 34, 76, "MEDIUM"))
    repair = prepare_stints(stints, make_pits((11, 1), (11, 34)), red_flags=RED)
    assert spans(repair.stints) == [(1, 1), (2, 34), (35, 76)]
    assert kinds(repair) == ["off_by_one", "off_by_one"]


def test_red_flag_stop_on_another_lap_does_not_explain_a_zero_length_stint():
    stints = make_stints((1, 1, 1, 0, "HARD"), (1, 2, 1, 50, "MEDIUM"))
    repair = prepare_stints(stints, make_pits((1, 8, UNDER_RED)), red_flags=RED)
    assert "red_flag_change" not in kinds(repair)
    assert len(repair.problems) == 1


def test_zero_length_stint_with_no_stop_is_a_problem():
    stints = make_stints((1, 1, 1, 0, "HARD"), (1, 2, 1, 50, "MEDIUM"))
    assert len(prepare_stints(stints, make_pits(), red_flags=RED).problems) == 1


def test_boundary_two_laps_off_is_not_patched():
    stints = make_stints((1, 1, 1, 18, "SOFT"), (1, 2, 19, 50, "HARD"))
    repair = prepare_stints(stints, make_pits((1, 20)))
    assert spans(repair.stints) == [(1, 18), (19, 50)]
    assert repair.corrections == []
    assert len(repair.problems) == 1


def test_boundary_one_lap_late_is_not_patched():
    stints = make_stints((1, 1, 1, 21, "SOFT"), (1, 2, 22, 50, "HARD"))
    repair = prepare_stints(stints, make_pits((1, 20)))
    assert spans(repair.stints) == [(1, 21), (22, 50)]
    assert len(repair.problems) == 1


def test_stop_with_no_stint_change_is_a_problem():
    # Tsunoda, Canada 2023: a stint break on lap 2 with no stop, a lap 34 stop with no break.
    stints = make_stints((22, 1, 1, 0, "MEDIUM"), (22, 2, 1, 2, "HARD"), (22, 3, 3, 70, "HARD"))
    repair = prepare_stints(stints, make_pits((22, 1), (22, 34)))
    assert repair.corrections == []
    assert len(repair.problems) == 1


def test_stint_change_with_no_stop_is_a_problem():
    stints = make_stints((1, 1, 1, 20, "SOFT"), (1, 2, 21, 50, "HARD"))
    assert len(prepare_stints(stints, make_pits()).problems) == 1


def test_stops_for_a_car_with_no_stints_are_a_problem():
    stints = make_stints((1, 1, 1, 50, "HARD"))
    assert len(prepare_stints(stints, make_pits((2, 20))).problems) == 1


def test_one_bad_driver_does_not_stop_others_being_repaired():
    stints = make_stints(
        (1, 1, 1, 19, "SOFT"),
        (1, 2, 20, 50, "HARD"),
        (2, 1, 1, 10, "SOFT"),
        (2, 2, 11, 50, "HARD"),
    )
    repair = prepare_stints(stints, make_pits((1, 20), (2, 30)))
    assert kinds(repair) == ["off_by_one"]
    assert len(repair.problems) == 1


def test_input_stints_are_not_modified():
    stints = make_stints((1, 1, 1, 19, "SOFT"), (1, 2, 20, 50, "HARD"))
    prepare_stints(stints, make_pits((1, 20)))
    assert spans(stints) == [(1, 19), (20, 50)]


def test_stint_after_the_last_lap_is_dropped_and_logged():
    # Belgium 2024: a lap 45 stint in a 44-lap race.
    stints = make_stints((14, 1, 1, 13, "MEDIUM"), (14, 2, 14, 44, "HARD"), (14, 3, 45, 45, "MEDIUM"))
    repair = prepare_stints(stints, make_pits((14, 13)), make_laps(14, 44))
    assert spans(repair.stints) == [(1, 13), (14, 44)]
    assert kinds(repair) == ["phantom_stint"]
    assert repair.problems == []


def test_retirement_lap_without_a_time_is_not_a_phantom():
    laps = make_laps(1, 30)
    laps.loc[29, "lap_duration"] = float("nan")
    repair = prepare_stints(make_stints((1, 1, 1, 30, "HARD")), make_pits(), laps)
    assert spans(repair.stints) == [(1, 30)]
    assert repair.corrections == []


def test_car_without_a_timed_lap_is_dropped_and_logged():
    # Qatar 2024: retired on lap 1, UNKNOWN first stint, phantom second stint.
    stints = make_stints(
        (31, 1, 1, 1, "UNKNOWN"), (31, 2, 2, 2, "MEDIUM"), (1, 1, 1, 57, "HARD")
    )
    laps = pd.concat([make_laps(31, 1, timed=False), make_laps(1, 57)])
    repair = prepare_stints(stints, make_pits(), laps)
    assert repair.stints["driver_number"].tolist() == [1]
    assert "UNKNOWN" not in set(repair.fitted["compound"])
    assert kinds(repair) == ["phantom_stint", "dropped_car"]
