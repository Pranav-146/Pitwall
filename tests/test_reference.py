import pandas as pd

from pitwall.data import REPO_ROOT

REFERENCE = REPO_ROOT / "reference"


def test_every_usable_race_has_a_pirelli_allocation(audit):
    allocation = pd.read_csv(REFERENCE / "pirelli_allocation.csv")
    usable = audit[audit["Status"] != "quarantined"]
    missing = set(zip(usable["Year"], usable["Round"])) - set(
        zip(allocation["year"], allocation["round"])
    )
    assert missing == set()


def test_allocations_are_three_consecutive_compounds_with_a_source():
    allocation = pd.read_csv(REFERENCE / "pirelli_allocation.csv")
    numbers = allocation[["hard", "medium", "soft"]].apply(lambda c: c.str[1].astype(int))
    assert ((numbers["medium"] - numbers["hard"]) == 1).all()
    assert ((numbers["soft"] - numbers["medium"]) == 1).all()
    assert numbers.stack().between(0, 5).all()
    assert allocation["source_url"].str.startswith("https://").all()
    assert not allocation.duplicated(["year", "round"]).any()


def test_manual_quarantines_are_quarantined_with_a_written_reason(audit):
    manual = pd.read_csv(REFERENCE / "manual_quarantine.csv")
    assert manual["reason"].str.len().min() > 20
    by_race = audit.set_index(["Year", "Round"])
    for row in manual.itertuples():
        assert by_race.loc[(row.year, row.round), "Status"] == "quarantined"
        assert by_race.loc[(row.year, row.round), "Manual"]
