# Pitwall

Data-driven F1 race strategy simulator. It aims to answer "was pitting on lap 22 optimal?",
"would the undercut have worked?" and "1-stop or 2-stop?" on real timing data, validated
against real races.

Work in progress. Phase 0 (data loading, audit, cleaning, train/test split) is done. Phase 1
(tyre degradation model) is in progress: baselines and a fixed-effects linear model are
cross-validated, gradient boosting is next, and the test set has not been run. See
[RESULTS.md](RESULTS.md) for every metric and [notes/](notes/) for data quirks and decisions.

## Phase 1 so far (cross-validation on the 35 training races)

Leave-one-race-out, MAE in seconds, compared race by race. Three metrics: degradation within a
stint, the pace change across a pit stop, and absolute lap time after a cut lap.

- Separating tyre age from fuel is what works. Fixed effects for each lap of each race absorb
  fuel and track evolution, so wear comes from cars on different tyre ages on the same lap.
  This cuts stop-step error from 1.12s (no change) and 0.97s (one average slope) to 0.68s.
- Compound terms add nothing. Treating every lap as one compound scores within 0.01s on every
  metric, and pooled race-specific gaps (C-number or soft/medium/hard) don't help either. The
  training races don't identify compound gaps, so the simulator will take them from a
  documented prior with a stated range.
- Within a stint the race's own laps matter most. Updating the wear slope from laps before the
  cut cuts degradation error by about 0.15-0.2s; pre-race, the linear model barely beats a flat
  prediction (median gain under 0.01s).
- The test score will measure a new race at a known track: all 8 test tracks appear in 2023.

## Data

OpenF1 for laps, stints, pit stops, weather and race control. Jolpica (the Ergast successor)
gives an independent check of every pit stop. Every race of 2023-24 is audited before it can
reach a model:

| | Races |
|---|---|
| Audited | 46 |
| Pass | 28 |
| Corrected with logged fixes only | 16 |
| Quarantined | 2 |
| Usable | 44 (48,764 laps) |

Fixes are limited to four logged kinds (one-lap-early stint ends, red-flag tyre swaps, phantom
stints, cars with no timed lap). Any other fault quarantines the race. Cleaning adds one
boolean flag column per rule and never deletes a row.

Split by race: 35 training races (2023 Bahrain to 2024 Dutch), 8 test races (2024 Italy to
Abu Dhabi), with 2024 São Paulo held out as a wet check. Every test track also appears in 2023,
so the test score measures a new race at a known track.

## Setup

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m pip install -e .
.venv/Scripts/python -m pytest
.venv/Scripts/python scripts/audit_races.py     # rebuilds notes/race_audit.csv
.venv/Scripts/python scripts/build_splits.py    # rebuilds splits.json
.venv/Scripts/python scripts/phase0_stint_pace.py
```

OpenF1 is locked during live F1 sessions. Raw pulls are cached in `data/raw/` (gitignored),
so each race needs the API once.

![Stint pace](figures/phase0_stint_pace_bahrain_2024.png)
