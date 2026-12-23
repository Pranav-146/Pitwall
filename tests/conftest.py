"""Fixtures for tests that check generated files.

A missing or old-format file skips its tests with the command that regenerates it. A file
that exists in the current format but disagrees with the code still fails.
"""

import json

import pandas as pd
import pytest

from pitwall.data import REPO_ROOT
from pitwall.splits import SPLITS_PATH

AUDIT_PATH = REPO_ROOT / "notes" / "race_audit.csv"
# Columns the current audit_races.py writes that older audits lack.
AUDIT_COLUMNS = {"Status", "Manual", "Pit source", "Laps", "Wet laps", "red_flag_change"}
SPLIT_GROUPS = {"rules", "train", "test", "wet_check", "quarantined"}


@pytest.fixture(scope="session")
def audit() -> pd.DataFrame:
    if not AUDIT_PATH.exists():
        pytest.skip("notes/race_audit.csv missing: run scripts/audit_races.py")
    table = pd.read_csv(AUDIT_PATH)
    missing = AUDIT_COLUMNS - set(table.columns)
    if missing:
        pytest.skip(
            f"notes/race_audit.csv is out of date (no {sorted(missing)}): "
            "rerun scripts/audit_races.py"
        )
    return table


@pytest.fixture(scope="session")
def splits(audit) -> dict:
    if not SPLITS_PATH.exists():
        pytest.skip("splits.json missing: run scripts/build_splits.py")
    loaded = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    if set(loaded) != SPLIT_GROUPS:
        pytest.skip("splits.json is in an old format: rerun scripts/build_splits.py")
    return loaded
