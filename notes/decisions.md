# Decisions

## 2026-11-05: OpenF1 + Jolpica as a stopgap for FastF1

FastF1 now needs a paid F1TV subscription. OpenF1 covers what Phase 0 needs without a
login, and lap times check out against Jolpica. Confirmed as the data source on 2026-11-05.
Raw pulls are cached as parquet so we don't depend on the APIs staying open.

## 2026-11-05: Colour compounds red / yellow / blue

Hard is conventionally white, which vanishes on a light background, and grey failed the
palette chroma check. Marker shape also encodes compound, so colour isn't the only cue.

## 2026-11-05: One boolean column per cleaning rule

`flag_laps` adds `is_lap1`, `is_inlap`, `is_outlap`, `is_sc_vsc_red`, `is_slow_outlier`,
`is_blue_flag` and `is_wet`. There is no single drop flag and no row is removed, so each model
picks its own exclusions. Pit data is never filtered, so stops under SC/VSC stay in it.

- `is_sc_vsc_red` covers laps overlapping a neutralised period, plus the lap after.
- `is_slow_outlier` compares a lap to the 5-lap rolling median of its own stint, using only
  laps not already flagged as lap 1, pit or neutralised. The threshold defaults to 1.5s.
- Fast outliers are kept, and there is no 107% rule.

## 2026-11-05: Quarantine failing races, correct only the off-by-one

Every race goes through `audit_race`, and `load_model_laps` raises `QuarantinedRace` if it
fails. Stops must match Jolpica exactly. Each stint boundary is compared to its own stop: a gap
of 0 is fine, a gap of exactly 1 is corrected and logged, anything else fails the whole race.
Races without a pit table were quarantined at first, even where `stints` alone matched
Jolpica. **Replaced on 2026-12-23**, see below.

## 2026-11-05: Compound pace checks flag, they don't quarantine

The fresh-tyre check was specified to flag races for a decision on an F1TV cross-check. It
stays as specified, and `scripts/compound_pace_same_lap.py` was added because its flags turned
out to be timing bias. Neither gates modelling.

## 2026-11-05: Split wetness into two flags

`is_wet` is inter/wet compound only and is meant for dry-model exclusion. `is_rain_reported`
needs 2 consecutive rain samples, is listed in `INFO_COLUMNS` and isn't excluded by default.

## 2026-12-23: Logged stint fixes, Jolpica pit fallback, manual quarantine

Settled with Pranav before this date, recorded here now.

- **Sources stay OpenF1 + Jolpica.** No FastF1 (paid F1TV) and no F1TV cross-check.
- **Only four logged corrections are allowed**, all in `pitwall.stints` and all written to
  `notes/stint_corrections.csv`: `off_by_one`, `red_flag_change` (a tyre swap under a red flag,
  found from the stop's pit entry time), `phantom_stint` (a stint after the car's last lap) and
  `dropped_car` (a car with no timed lap). Anything else quarantines the race, unpatched.
- **Jolpica stops stand in for a missing OpenF1 pit table** (2023 rounds 1-6). For those races
  the "stops match Jolpica" check is circular and the audit marks them `Pit source = Jolpica`.
  The stint-boundary check stays independent, since stints still come from OpenF1.
- **Manual quarantine:** `reference/manual_quarantine.csv` holds races the checks pass but that
  can't be trusted, each with a reason and evidence: Australia 2023 (red-flag stop laps) and
  Canada 2023 (Tsunoda's tyres).
- **UNKNOWN compounds never reach `load_model_laps`**: it raises `QuarantinedRace` if they do.
- **Pace-order checks never quarantine.** They can't verify compound labels.
- **Red flags after the chequered flag are ignored** by `red_flag_periods` and
  `neutralised_periods` (Australia 2023).

## 2026-12-23: Compounds by C-number

S/M/H map to different Pirelli compounds at each race, so models use the C-number from
`reference/pirelli_allocation.csv` plus a race-level offset. C-numbers are comparable across
2023-24 only: 2023 introduced a new C1 (the old one became C0), and later seasons change the
range again.

## 2026-12-23: Rain-reported laps in Phase 1

`is_rain_reported` stays informational in cleaning. Phase 1 training excludes those laps by
default and reports an include/exclude ablation.

## 2026-12-23: Race-level train/test split (confirmed by Pranav 2026-12-23, frozen)

Built by `pitwall.splits` into `splits.json`, from the audit.

- Split by race, never by lap.
- Test: the last 8 usable 2024 races with dry laps (Italy to Abu Dhabi).
- Train: usable races before Italy 2024.
- wet_check: usable races with no dry laps (Brazil 2024). In neither train nor test.
- Every test track also appears in 2023, so the score is for a new race at a known track.
- Races from 2025 on never train the model behind the reported test score. They only go into
  the final simulator model or a new, later test set.

Confirmed and frozen on 2026-12-23. `tests/test_splits.py` pins the exact train, test,
wet_check and quarantined lists, so rerunning `build_splits.py` after a data change can't move a
race between groups silently. A new audit that disagrees is a data problem to investigate.

## 2026-12-23: Model selection by leave-one-race-out CV on train only

All tuning and model selection (features, hyperparameters, model family, the rain-reported
ablation) uses leave-one-race-out CV over the 35 training races. The 8 test races are only for
final scoring, run once per final model, never for choosing anything.
