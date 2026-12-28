# Data notice

**Pitwall is unofficial and is not associated with Formula 1**, the FIA, Formula One Management or any team. F1,
FORMULA ONE, GRAND PRIX and related marks are trade marks of Formula One Licensing B.V.

The code is under the [MIT licence](LICENSE). That licence doesn't cover the data described here.

## Derived data in this repository

The derived data is shared under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): give credit, say what you changed, use the same
licence, and don't use it commercially. It means:
- the dashboard's result files in `app/data/`;
- the audit and result tables in `notes/`, `RESULTS.md` and `README.md`, and the figures;
- `reference/holdout_2025_races.json`.

This covers only what this project can license. It grants no rights that belong to Formula 1 or anyone else.

## Sources

| Source | Used for | Its licence |
|---|---|---|
| [OpenF1](https://openf1.org/) | laps, tyre stints, pit stops, weather, race control messages | Its site footer shows CC BY-NC-SA 4.0, but doesn't say whether that covers the data. It says the data is for non-commercial analysis and fan engagement, and that it doesn't claim ownership of Formula 1 data |
| [Jolpica-F1](https://github.com/jolpica/jolpica-f1) | results, pit stops, some lap times | [Its terms](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md) state CC BY-NC-SA 4.0 for its data, non-commercial use only |

`reference/pirelli_allocation.csv` lists which compounds were used as hard, medium and soft. Each row names its source:
Wikipedia race articles (most of 2023-24, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)) or Pirelli's
own announcements. It isn't used by the dashboard.

## What was changed

- Lap, stint and pit tables were cleaned, corrected and joined. The corrections are logged in
  `notes/stint_corrections.csv`, and the race checks in `notes/race_audit.csv`.
- A tyre and race model was fitted, and races were simulated with it. The dashboard files hold those simulated ranges and
  comparisons, next to a few facts: finishing places, finish gaps, stop laps and tyre compounds.
- No raw tables or lap times are in this repository.

OpenF1 and Jolpica haven't reviewed or endorsed this project.
