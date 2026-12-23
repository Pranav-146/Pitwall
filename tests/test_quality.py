import pandas as pd
import pytest

from pitwall import quality
from pitwall.openf1 import MissingTable
from pitwall.quality import (
    QuarantinedRace,
    RaceAudit,
    audit_race,
    check_compounds,
    check_pits_against_jolpica,
    check_stints_tile_laps,
    compound_pace_gaps,
    load_model_laps,
    pace_order_verdict,
    race_pits,
)

T0 = pd.Timestamp("2024-05-26T13:00:00+00:00")


def make_stints(*rows) -> pd.DataFrame:
    columns = ["driver_number", "stint_number", "lap_start", "lap_end", "compound"]
    return pd.DataFrame(rows, columns=columns)


def make_pits(*rows, entry=T0 + pd.Timedelta(minutes=90)) -> pd.DataFrame:
    pits = pd.DataFrame(rows, columns=["driver_number", "lap_number"])
    return pits.assign(entry=entry)


def test_pit_table_must_match_jolpica_both_ways():
    pits = make_pits((1, 20), (2, 30))
    assert check_pits_against_jolpica(pits, {(1, 20), (2, 30)}) == []
    assert len(check_pits_against_jolpica(pits, {(1, 20)})) == 1
    assert len(check_pits_against_jolpica(pits, {(1, 20), (2, 30), (3, 40)})) == 1


def test_stints_must_tile_laps():
    good = make_stints((1, 1, 1, 20, "SOFT"), (1, 2, 21, 50, "HARD"))
    gap = make_stints((1, 1, 1, 20, "SOFT"), (1, 2, 23, 50, "HARD"))
    assert check_stints_tile_laps(good) == []
    assert len(check_stints_tile_laps(gap)) == 1


RESULTS = pd.DataFrame({"DriverNumber": [1, 2], "Status": ["Finished", "Engine"]})


def test_dry_finisher_needs_two_compounds():
    stints = make_stints((1, 1, 1, 20, "HARD"), (1, 2, 21, 50, "HARD"), (2, 1, 1, 9, "HARD"))
    assert check_compounds(stints, RESULTS) == ["car 1: finished a dry race on one compound"]


def test_wet_race_is_exempt_from_two_compounds():
    stints = make_stints((1, 1, 1, 20, "INTERMEDIATE"), (1, 2, 21, 50, "INTERMEDIATE"))
    assert check_compounds(stints, RESULTS) == []


def test_unknown_compound_fails():
    stints = make_stints((1, 1, 1, 20, "UNKNOWN"), (1, 2, 21, 50, "HARD"))
    assert "unknown compound" in check_compounds(stints, RESULTS)[0]


@pytest.fixture
def fake_race(monkeypatch):
    """One driver, stints a lap early, pit table and Jolpica agreeing on a lap 20 stop."""
    race = {
        "stints": make_stints((1, 1, 1, 19, "SOFT"), (1, 2, 20, 50, "HARD")),
        "pits": make_pits((1, 20)),
        "jolpica": pd.DataFrame({"DriverId": ["max"], "LapNumber": [20], "LocalTime": ["15:30:00"]}),
        "race_control": pd.DataFrame(columns=["date", "message", "flag"]),
        "manual": {},
        "compound": "SOFT",
    }
    laps = pd.DataFrame({"driver_number": 1, "lap_number": range(1, 51), "lap_duration": 90.0})
    results = pd.DataFrame({"DriverNumber": [1], "DriverId": ["max"], "Status": ["Finished"], "Laps": [50]})
    calendar = pd.DataFrame(
        {
            "Round": [1],
            "Race": ["Test"],
            "SessionKey": [99],
            "LocalDate": ["2024-05-26"],
            "GmtOffset": ["02:00:00"],
        }
    )
    monkeypatch.setattr(quality, "load_results", lambda *_: results)
    monkeypatch.setattr(quality, "load_jolpica_pits", lambda *_: race["jolpica"])
    monkeypatch.setattr(quality, "load_stints", lambda _: race["stints"])
    monkeypatch.setattr(quality, "pit_stops", lambda _: race["pits"])
    monkeypatch.setattr(quality, "openf1_table", lambda *_, **__: laps)
    monkeypatch.setattr(quality, "load_race_control", lambda _: race["race_control"])
    monkeypatch.setattr(quality, "manual_quarantine", lambda: race["manual"])
    monkeypatch.setattr(quality, "race_calendar", lambda _: calendar)
    monkeypatch.setattr(
        quality,
        "flag_race",
        lambda year, round_number, key: pd.DataFrame(
            {"Compound": [race["compound"]], "Key": [key], "DriverNumber": [1], "LapNumber": [50], "LapTimeSeconds": [90.0]}
        ),
    )
    return race


def test_off_by_one_race_is_corrected_not_quarantined(fake_race):
    audit = audit_race(2024, 1, "Test", 99)
    assert audit.status == "corrected"
    assert audit.stops == 1
    assert audit.pit_source == "OpenF1"
    assert [fix["kind"] for fix in audit.corrections] == ["off_by_one"]


def test_jolpica_disagreement_quarantines(fake_race):
    fake_race["jolpica"] = fake_race["jolpica"].assign(LapNumber=25)
    assert audit_race(2024, 1, "Test", 99).status == "quarantined"


def test_manual_quarantine_overrides_clean_data(fake_race):
    fake_race["manual"] = {(2024, 1): "red-flag tyre changes"}
    audit = audit_race(2024, 1, "Test", 99)
    assert audit.status == "quarantined"
    assert audit.manual
    assert audit.reasons == ["manual: red-flag tyre changes"]


def test_red_flag_swap_counts_towards_two_compounds(fake_race):
    # Monaco 2024: started on MEDIUM, swapped to HARD under the red flag, never stopped again.
    fake_race["stints"] = make_stints((1, 1, 1, 0, "MEDIUM"), (1, 2, 1, 50, "HARD"))
    fake_race["pits"] = make_pits((1, 1), entry=T0 + pd.Timedelta(minutes=5))
    fake_race["jolpica"] = fake_race["jolpica"].assign(LapNumber=1)
    fake_race["race_control"] = pd.DataFrame(
        {
            "date": [T0 + pd.Timedelta(minutes=4), T0 + pd.Timedelta(minutes=44)],
            "message": ["RED FLAG", "SESSION STARTED"],
            "flag": ["RED", None],
        }
    )
    audit = audit_race(2024, 1, "Test", 99)
    assert audit.reasons == []
    assert [fix["kind"] for fix in audit.corrections] == ["red_flag_change"]


def test_jolpica_stops_stand_in_for_a_missing_pit_table(fake_race, monkeypatch):
    def missing(_):
        raise MissingTable("no pit table")

    monkeypatch.setattr(quality, "pit_stops", missing)
    pits, source = race_pits(2024, 1, 99)
    assert source == "Jolpica"
    assert pits[["driver_number", "lap_number"]].values.tolist() == [[1, 20]]
    # 15:30 local at UTC+2 is 13:30 UTC.
    assert pits["entry"].iloc[0] == pd.Timestamp("2024-05-26T13:30:00+00:00")
    assert audit_race(2024, 1, "Test", 99).pit_source == "Jolpica"


def test_clean_race_passes():
    assert RaceAudit(2024, 1, "Test", 99).status == "pass"


def test_quarantined_race_cannot_reach_a_model(fake_race):
    fake_race["pits"] = make_pits((1, 40))
    with pytest.raises(QuarantinedRace, match="2024 Test"):
        load_model_laps(2024, 1)


def test_passing_race_reaches_a_model(fake_race):
    assert load_model_laps(2024, 1)["Key"].tolist() == [99]


def test_unknown_compound_never_reaches_a_model(fake_race):
    fake_race["compound"] = "UNKNOWN"
    with pytest.raises(QuarantinedRace, match="UNKNOWN"):
        load_model_laps(2024, 1)


def fresh_laps(pace: dict[int, dict[str, float]], total_laps: int = 60) -> pd.DataFrame:
    """Two clean laps per driver per compound, at the same point in the race."""
    rows = []
    for driver, compounds in pace.items():
        for compound, seconds in compounds.items():
            for lap in (30, 31):
                rows.append(
                    {
                        "DriverNumber": driver,
                        "LapNumber": lap,
                        "Compound": compound,
                        "TyreLife": 3,
                        "LapTimeSeconds": seconds,
                    }
                )
    rows.append({**rows[-1], "LapNumber": total_laps, "TyreLife": 40})
    laps = pd.DataFrame(rows)
    for column in [*quality.FLAG_COLUMNS, "is_rain_reported"]:
        laps[column] = False
    return laps


def test_pace_gap_is_positive_when_softer_is_faster():
    laps = fresh_laps({n: {"SOFT": 90.0, "MEDIUM": 90.5, "HARD": 91.0} for n in (1, 2, 3)})
    gaps = compound_pace_gaps(laps).set_index("Pair")
    assert gaps.loc["SOFT<MEDIUM", "GapSeconds"] == pytest.approx(0.5)
    assert gaps.loc["SOFT<HARD", "GapSeconds"] == pytest.approx(1.0)
    assert pace_order_verdict(compound_pace_gaps(laps)) == "ok"


def test_swapped_labels_break_the_pace_order():
    laps = fresh_laps({n: {"HARD": 90.0, "MEDIUM": 90.5, "SOFT": 91.0} for n in (1, 2, 3)})
    assert pace_order_verdict(compound_pace_gaps(laps)) == "broken"


def test_pace_is_compared_within_each_driver():
    # A fast car on hards and a slow car on softs must not look like hards being quicker.
    laps = fresh_laps(
        {
            1: {"SOFT": 88.0, "HARD": 89.0},
            2: {"SOFT": 90.0, "HARD": 91.0},
            3: {"SOFT": 92.0, "HARD": 93.0},
            4: {"HARD": 80.0},
            5: {"SOFT": 99.0},
        }
    )
    gaps = compound_pace_gaps(laps).set_index("Pair")
    assert gaps.loc["SOFT<HARD", "Drivers"] == 3
    assert gaps.loc["SOFT<HARD", "GapSeconds"] == pytest.approx(1.0)


def test_fuel_correction_removes_the_heavy_car_penalty():
    # Same underlying pace, but softs ran at lap 10 with more fuel on board.
    laps = fresh_laps({n: {"HARD": 90.0} for n in (1, 2, 3)})
    softs = laps[laps["LapNumber"] < 60].assign(
        Compound="SOFT", LapNumber=lambda d: d["LapNumber"] - 20, LapTimeSeconds=91.0
    )
    both = pd.concat([laps, softs], ignore_index=True)
    assert pace_order_verdict(compound_pace_gaps(both, fuel_effect=0.0)) == "broken"
    gap = compound_pace_gaps(both, fuel_effect=3.0).set_index("Pair").loc["SOFT<HARD", "GapSeconds"]
    assert gap == pytest.approx(0.0)


def test_too_few_drivers_is_untestable():
    laps = fresh_laps({1: {"SOFT": 90.0, "HARD": 89.0}, 2: {"SOFT": 90.0, "HARD": 89.0}})
    assert pace_order_verdict(compound_pace_gaps(laps)) == "untestable"


def test_flagged_and_old_tyre_laps_are_ignored():
    laps = fresh_laps({n: {"SOFT": 90.0, "HARD": 91.0} for n in (1, 2, 3)})
    noise = laps.assign(LapTimeSeconds=200.0, is_blue_flag=True)
    worn = laps.assign(LapTimeSeconds=200.0, TyreLife=30)
    rainy = laps.assign(LapTimeSeconds=200.0, is_rain_reported=True)
    both = pd.concat([laps, noise, worn, rainy], ignore_index=True)
    gaps = compound_pace_gaps(both).set_index("Pair")
    assert gaps.loc["SOFT<HARD", "GapSeconds"] == pytest.approx(1.0)
