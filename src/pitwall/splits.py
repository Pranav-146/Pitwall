"""Race-level train/test split, built from the audit and frozen in splits.json."""

import json

import pandas as pd

from pitwall.data import REPO_ROOT

SPLITS_PATH = REPO_ROOT / "splits.json"
TEST_RACES = 8
TEST_SEASON = 2024
RULES = [
    "Split by race, never by lap.",
    f"Test: the last {TEST_RACES} usable races of {TEST_SEASON} that have dry laps.",
    "Train: usable races before the first test race. Nothing on or after it trains the "
    "model that produces the reported test score.",
    "wet_check: usable races with no dry laps. Kept out of both train and test, so a future "
    "wet model can't quietly train on them.",
    "Quarantined races are in no modelling group.",
    "The reported test score always comes from a model trained on this frozen train set. "
    "Races from 2025 on go only into the final model the simulator uses, or into a new, "
    "later test set, never into training for this score.",
]


def _entries(races: pd.DataFrame) -> list[dict]:
    return [
        {"year": int(row.Year), "round": int(row.Round), "race": row.Race}
        for row in races.sort_values(["Year", "Round"]).itertuples()
    ]


def build_splits(audit: pd.DataFrame) -> dict:
    usable = audit["Status"] != "quarantined"
    dry = usable & (audit["Laps"] > audit["Wet laps"])
    order = audit["Year"] * 100 + audit["Round"]

    test = audit[dry & (audit["Year"] == TEST_SEASON)].sort_values("Round").tail(TEST_RACES)
    first_test = order[test.index].min()
    train = audit[dry & (order < first_test)]
    wet_check = audit[usable & ~dry]
    unassigned = audit[dry & (order > first_test) & ~audit.index.isin(test.index)]
    if not unassigned.empty:
        raise ValueError(f"dry races after the test window: {_entries(unassigned)}")

    return {
        "rules": RULES,
        "train": _entries(train),
        "test": _entries(test),
        "wet_check": _entries(wet_check),
        "quarantined": _entries(audit[~usable]),
    }


def load_splits() -> dict:
    return json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
