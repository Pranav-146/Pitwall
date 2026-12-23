import pandas as pd
import pytest

from pitwall.splits import build_splits, load_splits

GROUPS = ["train", "test", "wet_check", "quarantined"]


def keys(races: list[dict]) -> list[tuple[int, int]]:
    return [(race["year"], race["round"]) for race in races]


def test_splits_file_matches_the_audit(splits, audit):
    assert splits == build_splits(audit)


def test_every_race_is_in_exactly_one_group(splits, audit):
    assigned = [key for group in GROUPS for key in keys(splits[group])]
    assert sorted(assigned) == sorted(zip(audit["Year"], audit["Round"]))


def test_training_races_all_come_before_the_test_window(splits):
    first_test = min(keys(splits["test"]))
    assert all(key < first_test for key in keys(splits["train"]))


def test_test_window_is_eight_races_starting_at_italy_2024(splits):
    assert len(splits["test"]) == 8
    assert splits["test"][0] == {"year": 2024, "round": 16, "race": "Italian"}
    assert splits["test"][-1]["race"] == "Abu Dhabi"


def test_brazil_2024_is_held_out_of_train_and_test(splits):
    assert (2024, 21) in keys(splits["wet_check"])
    assert (2024, 21) not in keys(splits["train"]) + keys(splits["test"])


def test_quarantined_races_never_model(splits, audit):
    quarantined = audit[audit["Status"] == "quarantined"]
    assert sorted(keys(splits["quarantined"])) == sorted(zip(quarantined["Year"], quarantined["Round"]))


def race(year, round_number, status="pass", laps=1000, wet=0):
    return {"Year": year, "Round": round_number, "Race": f"R{round_number}",
            "Status": status, "Laps": laps, "Wet laps": wet}


def test_a_wet_race_inside_the_window_is_skipped_not_trained_on():
    audit = pd.DataFrame(
        [race(2024, n) for n in range(1, 10)] + [race(2024, 10, laps=900, wet=900)]
        + [race(2024, 11)]
    )
    splits = build_splits(audit)
    assert keys(splits["test"]) == [(2024, n) for n in (3, 4, 5, 6, 7, 8, 9, 11)]
    assert keys(splits["train"]) == [(2024, 1), (2024, 2)]
    assert keys(splits["wet_check"]) == [(2024, 10)]


def test_later_season_races_are_refused():
    audit = pd.DataFrame([race(2024, n) for n in range(1, 12)] + [race(2025, 1)])
    with pytest.raises(ValueError, match="after the test window"):
        build_splits(audit)


# Frozen on 2026-12-23, confirmed by Pranav. Changing any list here changes the reported test
# score's meaning: don't edit it to make a new audit pass. A new audit that disagrees with these
# lists is a data change to investigate, not a split to regenerate.
FROZEN = {
    "train": [(2023, n) for n in (1, 2, 4, 5, 6, 7, *range(9, 23))]
    + [(2024, n) for n in range(1, 16)],
    "test": [(2024, n) for n in (16, 17, 18, 19, 20, 22, 23, 24)],
    "wet_check": [(2024, 21)],
    "quarantined": [(2023, 3), (2023, 8)],
}


def test_split_matches_the_frozen_lists():
    # No skip: splits.json is committed and frozen, so a missing file is a failure.
    splits = load_splits()
    assert {group: keys(splits[group]) for group in FROZEN} == FROZEN
    assert len(FROZEN["train"]) == 35


def test_frozen_split_has_the_2025_rule():
    splits = load_splits()
    assert any("2025" in rule and "never into training" in rule for rule in splits["rules"])
