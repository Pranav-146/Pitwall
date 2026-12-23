import pandas as pd

from pitwall.data import REPO_ROOT

REFERENCE = REPO_ROOT / "reference"
AUDIT = pd.read_csv(REPO_ROOT / "notes" / "race_audit.csv")


def test_every_usable_race_has_a_pirelli_allocation():
    allocation = pd.read_csv(REFERENCE / "pirelli_allocation.csv")
    usable = AUDIT[AUDIT["Status"] != "quarantined"]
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


def test_manual_quarantines_are_quarantined_with_a_written_reason():
    manual = pd.read_csv(REFERENCE / "manual_quarantine.csv")
    assert manual["reason"].str.len().min() > 20
    audit = AUDIT.set_index(["Year", "Round"])
    for row in manual.itertuples():
        assert audit.loc[(row.year, row.round), "Status"] == "quarantined"
        assert audit.loc[(row.year, row.round), "Manual"]
