"""Write splits.json from notes/race_audit.csv. Rerun audit_races.py first if data changed."""

import json

import pandas as pd

from pitwall.data import REPO_ROOT
from pitwall.splits import SPLITS_PATH, build_splits


def main() -> None:
    audit = pd.read_csv(REPO_ROOT / "notes" / "race_audit.csv")
    splits = build_splits(audit)
    SPLITS_PATH.write_text(json.dumps(splits, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for group in ("train", "test", "wet_check", "quarantined"):
        races = splits[group]
        print(f"{group}: {len(races)}")
        if group != "train":
            print("   ", ", ".join(f"{r['year']} {r['race']}" for r in races))


if __name__ == "__main__":
    main()
