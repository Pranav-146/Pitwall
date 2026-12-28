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

## 2026-12-23: Phase 1 plan (approved by Pranav with changes)

Order: metrics and baselines with tests, then the linear model, then LightGBM. Stop after
the linear model's CV for review. The test set isn't run until a model is final.

**Information rules**
- No future information in any input. `is_slow_outlier` (centred window) never picks laps
  for baselines, offsets or priors; inputs use `is_slow_trailing`, built from earlier laps
  only (`pitwall.laptable`). The centred flag may still decide which laps get scored.
- Weather, when used, is the start-of-race reading or the last reading before the cut lap.
- In-race inputs are laps before the cut lap L, at 25% and 50% of race distance.
- Earlier test races may feed driver priors but never model weights. Test scores are also
  reported with priors frozen before Italy 2024, as a sensitivity check.
- In CV, anything built from other races (track slopes, driver priors) comes from that
  fold's own fit, so a held-out race never feeds another race's features in its fold.

**Metrics** (`pitwall.evaluation`)
- Degradation error: lap time minus the stint baseline (mean of its first 3 usable laps).
  Two modes: pre-race (only the stint's first 3 laps) and in-race (all laps before L, with
  the wear slope updated and shrunk toward the pre-race prediction, like driver offsets).
  Every prediction says whether it holds fuel: flat (none), fuel-only (fixed 3s per race),
  one average slope (fuel and wear as one net slope), linear (fitted fuel/evolution trend,
  wear separate).
- Stop step: for the same driver across a stop, the pace change from the last 3 usable laps
  of the old stint (within its last 6) to the first 3 of the new (within its first 6), in-
  and out-laps excluded. The actual step is fuel-corrected at a fixed 3s per race; predicted
  steps are fuel-free (compound offset + wear). Needed because degradation error cancels
  compound gaps, and strategy depends on them.
- Absolute lap time after L, with race and driver offsets from laps before L. Conditional on
  the actual stops and compounds after L, which must be stated next to the score.
- Reported per race and per compound with lap counts, known-track vs new-track races (13 of
  35 training races have no other training race at that track), and with and without the 4
  training races that used wet tyres (Monaco 2023, Dutch 2023, Canada 2024, Britain 2024).
  Softs in the test set are too few for strong conclusions (160 of 7,105 clean dry laps, 87
  from Singapore).

**Models**
- Baselines: flat, fuel-only, one average slope; naive for absolute (each driver's median of
  their last 5 usable laps before L). A model only counts if it beats them.
- Linear: race-lap effects (fuel, evolution, base pace), driver-within-race effects, an
  explicit pace offset per C-number, a wear slope (and curvature) per C-number, and a
  mean-zero race slope. Wear is identified from cars on different tyre ages on the same lap.
- LightGBM on the linear model's residuals, with no monotonic constraint, since that would
  block correcting an overestimated slope. Instead the total predicted wear curve is checked
  for sense.
- Driver priors: driver-within-race effects (already corrected for compound, tyre age and
  fuel) over the driver's last 3 races, skipping races with over half their laps on wet
  tyres. A driver with none gets their team's mean over its last 3 races; with no team
  history either (the first race of the data, or a renamed team) the prior is 0, the field
  median.

**Selection**
- CV alone picks the final model, including the rain-reported include/exclude ablation.
  Test scores are only reported, never used to accept, reject or retune a model.

**Found while building**
- Inside one race, stint effects plus lap effects absorb tyre age completely (age = lap -
  stint start + constant). The "same-lap" in-race slope update therefore uses driver and
  lap effects, identified by stops resetting age while laps go on.

## 2026-12-23: Phase 1 corrections after review of the first linear CV

- **Rain-reported laps stay excluded from training.** The CV "gain" from including them is
  one race: British 2023 improves 0.53s pre-race at track weight 1.0 but only 0.04s at
  weight 0, so it comes through British 2024's track slope (British 2024 has 193
  rain-reported laps on slicks). The median race changes by under 0.004s at every setting,
  and only 18-20 of 35 races improve.
- **C5 is pooled with C4** for wear and offset (`pool_c5`). The raw fit had fresh C5 slower
  than C3, which is backwards; C5 has 191 usable training laps.
- **"Linear, no compound" is a permanent baseline**: the linear model with every lap treated
  as one compound. A compound effect only counts if it beats this.
- **One configuration for every metric**: q=1, rain=0, track=0.5, C5 pooled, in-race shrink
  10,000, driver prior weight 0. Per-metric winners are only a sensitivity table.
- **Every mean difference is reported with its median and races improved**, since a few
  races can drive the mean.
- **LightGBM trains on out-of-fold residuals by race**: each race's residuals from a linear
  model fitted without that race, as if it were unseen. In-sample residuals already have the
  race's own slope removed, which a new race won't have.

## 2026-12-23: Compound gaps for the simulator (Phase 2 plan, after LightGBM)

Approved: a documented prior, an in-race update, and a sensitivity range in every strategy
answer. No practice-session data.
- Pirelli deltas: record for each whether it is one-lap or race pace. One-lap deltas are
  never used as race-pace gaps without saying so. First count how many previews publish
  numbers; if few do, one stated range for all races.
- The signed stop residuals suggest hard vs medium is small in race pace. The soft result
  (+0.17s, slower than medium) is backwards and likely confounded by when softs are run, so
  it is not used as a prior.
- The in-race gap update is validated in CV before the simulator uses it, and dropped if it
  doesn't beat the prior alone.

## 2026-12-23: LightGBM, one time-boxed attempt (rules fixed before running)

- Base model: "linear, no compound" with pooled race slopes. Race ridge tested once at 300,
  1,000 and 3,000 (picked by CV on all stop steps, as before), then fixed. Pooling is mixed:
  better on stops, slightly worse on absolute (+0.008, better in 10 of 34 races).
- Target: out-of-fold residuals by race, nested. Inside each outer fold, each training race's
  residuals come from a base model fitted without that race and without the outer held-out
  race. Each driver-within-race mean is removed from the target, so the model learns wear and
  stop shape, not base pace.
- Features, all known at the lap or before the race: tyre age, tyre age at stint start, race
  fraction, race length, stint number, S/M/H label, C-number (C5 pooled with C4), track and air
  temperature at the race start, and the base model's pre-race race slope for that race (its
  track prior). No driver, team, race or track IDs.
- 12 settings, fixed: num_leaves 7 or 31, min_child_samples 100 or 500, 100, 300 or 1,000
  trees, learning rate 0.03, L2 1.0. The setting is picked by CV on the sum of mean stop-step
  and mean pre-race degradation MAE. Picking the best of 12 on the same CV flatters LightGBM,
  so the rule below is slightly lenient.
- Win rule: LightGBM replaces linear only if it improves both stop step and pre-race
  degradation by more than 2 SE each (paired by race), in at least 60% of races each, and
  doesn't make absolute worse by more than 1 SE. Otherwise linear is final. No extra variants
  afterwards.
- Check that the total predicted wear curves are sensible.
- **Result (2026-12-23): linear is final.** LightGBM (best of 12: 7 leaves, 500 min child,
  100 trees) failed the rule: pre-race -0.010 ± 0.012 (16/35 races), stop step +0.004 ± 0.006
  (16/33). The Phase 1 model is linear, no compound, race slopes pooled at ridge 3,000, track
  weight 1.0, in-race shrink 10,000, within-stint update, driver prior weight 0. Not yet run on
  the test set; waiting for confirmation.

## 2026-12-23: Final Phase 1 model confirmed; test run rules

- Confirmed: linear, no compound, race slopes pooled at ridge 3,000, track weight 1.0, in-race
  shrink 10,000, within-stint update, driver prior weight 0.
- The stop-step metric keeps the fixed 3.0s fuel correction (about half of the step bias comes
  from it; logged in RESULTS.md). No stop bonus in the simulator.
- The frozen-prior sensitivity check is skipped: prior weight 0 makes it a no-op.
- Expected result written and committed before the test data is loaded. The test runs once
  (`scripts/phase1_test.py --test`, which refuses to run twice). Rerun only for a crash or a
  clear bug, logged. No tuning on the result.
- **Test run done (2026-12-23), once, no rerun.** Results in RESULTS.md and
  `notes/phase1_test.md`. The late in-race degradation shortfall against fuel-only and
  average slope is logged, not tuned. Test races are spent: no further Phase 1 model choice may
  use them.

## 2026-12-23: Phase 2 plan approved; stage A rules (fixed before the first scored run)

Plan in `notes/phase2_plan.md` (approved with review changes; holdout refit on all 43 usable
2023-24 races approved; compound gap 0.10 s/lap per step, range 0.0-0.4, approved as a stated
assumption).

**Stage A: deterministic replay, hindsight mode** (`pitwall.replay`, `scripts/phase2_stage_a.py`)
- Races: the 31 dry training races (no inter/wet stints). Qatar 2023 is included, since
  hindsight replays use its actual stops, which obey its 18-lap limit.
- Cuts at 25% and 50% distance (Phase 1 cut laps). Each race scores the mean of its two cuts.
- Inputs after the cut: only the actual stops, compounds, tyre ages and SC/VSC/red timeline
  (by the leader's lap windows), plus the start time of the cut lap. Enforced by a garbage-data
  test.
- Lap time: final Phase 1 model fitted on the other 34 training races, in-race wear update
  (shrink 10,000) and driver offsets from laps before the cut, prior weight 0.
- Components, fitted on the other 30 dry training races: per-track median green-flag pit loss
  (pooled median for tracks with no other race); pooled pit loss for stops with the in-lap under
  SC or VSC; pooled ratios of neutralised-lap time to the driver's green median for SC, VSC
  and the restart lap; SC bunching to a pooled minimum gap (median gap between lead-lap cars at
  the restart), lapped cars excluded.
- A red flag after the cut ends the replay; that cut is scored at the red flag.
- Metrics: finishing position MAE over classified finishers running at the cut (Jolpica
  order), and finish gap MAE (gap to the first car, lead-lap finishers). Diagnostics only: gap
  MAE at 75% distance, Spearman.
- Baselines with the same information: carry-forward (order and gaps at the cut) and pace-only
  (each car's median usable lap before the cut, the same pit-loss and SC handling).
- **Pass:** the replay beats both baselines on position MAE and on finish gap MAE (4
  comparisons), each with mean paired difference below -2 SE and better in at least 60% of
  races.
- If it fails: one logged fix attempt on training races, then keep the simpler version, state
  the limitation, and move on.
- Development before these rules: one race (Spain 2023) was replayed to check the mechanics.
- **Stage A result (2026-12-23): FAIL.** Beats carry-forward; against pace-only, position
  -0.131 ± 0.070 (22/31) and finish gap +0.13 ± 1.05 (16/31). Details in RESULTS.md. The one
  allowed fix attempt has not been made yet; it is proposed for review first.

## 2026-12-23: Stage A fix attempt (the one allowed), fixed before scoring

- **Fix:** in the simulator, the tyre model's wear (without the fuel trend) plus the in-race
  update g × age is made non-decreasing in tyre age: at each age, the running maximum of that
  wear over ages 0..age (`replay.monotone_wear`). g itself is not clamped (it is negative in
  34 of 62 race-cuts, and a small negative g only lowers the wear estimate). This covers
  Monaco's negative slope and the quadratic turning down at high age. The constraint changes
  laps after the cut in 16 of 62 race-cuts (the review counted 15).
- The constrained curve is also used for the driver offsets. The Phase 1 model and its
  reported scores are unchanged.
- Run once (`scripts/phase2_stage_a.py --fix`), same 31 races, same rule, same components (the
  VSC pit-loss question is handled separately and not mixed in). No other variants scored.
- **Clarification of "keep the simpler version" (made after seeing the first stage A result):**
  if the fix still fails, the simulator keeps the constrained tyre model rather than
  pace-only, because pace-only has no tyre wear and can't compare strategies. The failure is
  stated in RESULTS.md and README, with the metrics on which it fails.

## 2026-12-23: VSC component correction (separate from the stage A fix)

The whole-lap VSC ratio (1.16) mixes laps only partly under the VSC, so a fully neutralised
in-lap's slowdown was booked as pit loss (VSC stop 23.9s vs green 23.1s). Measured from the
seconds each car's own lap was neutralised, lap time rises almost linearly with the VSC share
(1.06, 1.13, 1.23, 1.31, 1.38 by share bins; 1.38 on 22 fully neutralised laps in 3 races).
With that accounted for, a stop whose in-lap is at least half under VSC costs a median 18.9s
(15 stops, 4 races, 95% bootstrap over races 13.2-26.8) against 23.0s green (850 stops,
21.96-24.17). **Corrected component, used from A2 on:** VSC lap time × (1 + slope × share of
the car's own lap under VSC), slope through the origin (0.38 on all 31 dry races); stop loss
reduced by (green median - VSC-stop median) × the in-lap's VSC share (4.15s on all 31). SC
handling is unchanged (whole-lap ratio by the leader's lap, plus bunching). The stage A fix
run used the old component.

## 2026-12-23: Stage A2 rules (fixed before the first scored run)

- **A2** = stage A with the fix (total wear non-decreasing in age) + clean-air driver offsets
  + traffic + the corrected VSC component. Hindsight mode, the same 31 dry training races and
  two cuts.
- **Clean-air offsets:** each driver's mean residual over usable laps before the cut that
  start at least 2.0s behind the car ahead (or leading), if there are at least 5. Otherwise
  (stated fallback): all usable laps before the cut, with the fitted dirty-air loss taken off
  laps starting within 1.0s of the car ahead.
- **Traffic**, fitted on the other 30 dry races with the fold's tyre model. A car starting a
  green lap within 1.0s of the car ahead on the same lap (neither on an in- or out-lap, no
  VSC on its lap) passes if the pass model gives P >= 0.5 for its free pace advantage. Pass
  model: logistic in the advantage (the car ahead's expected lap time minus its own) plus
  ridge-shrunk track terms (penalty 20), fitted on green following laps. Pass = ahead at the
  next lap start. Otherwise it is held: its lap ends no earlier than the car ahead's plus the
  min gap (median next-lap gap of held faster cars), and its own time gets the dirty-air loss
  (median excess over expected of non-passing followers that are not faster). No traffic on
  SC, VSC, restart or red laps.
- **Stand-alone checks** (leave one race out): pass model Brier score vs the training base
  rate; dirty-air loss MAE vs no loss, on the held race's following laps.
- **Pass:** A2 beats carry-forward and pace-only (pace-only with the same corrected VSC) on
  finishing position MAE and finish gap MAE, each by more than 2 SE paired by race and in at
  least 60% of races. Also reported against stage A fixed.
- **Diagnostics, not pass/fail:** pace-only with clean-air offsets; pace-only with clean-air
  offsets + traffic; the tyre model with clean-air offsets and no traffic; A2 with the old
  VSC component; pace-only with the old VSC component.
- One logged fix attempt if A2 fails. No stage B.
- **Stage A2 result (2026-12-23): FAIL**, and worse than fixed stage A on finish gap (+2.34 ±
  0.78s, 9/31). Details in RESULTS.md. The one A2 fix attempt is proposed for review, not run.
  The simulator stays on fixed stage A (no traffic) until then.

## 2026-12-23: Stage A2 fix attempt (the one allowed), fixed before scoring

Two parts, scored together once (`scripts/phase2_stage_a2_fix.py`), same 31 races, same rule
(beats carry-forward and pace-only on finishing position and finish gap MAE by more than 2 SE,
better in at least 60% of races). No other variants scored for selection; the diagnostics
are explanation only.
1. **Cumulative pass rule.** While a car starts consecutive green laps within 1.0s behind the
   same car, it accumulates 1 - prod(1 - p), with p from the pass model and p = 0 when it has
   no pace advantage; it passes on the lap this reaches 0.5. Passing completes the overtake:
   the car ends that lap at least 0.1s ahead of the car it passes (added when building it:
   without this, a small advantage "passes" without getting by and is held again). The
   accumulation resets when the car ahead changes, the gap leaves the window, either car is on
   an in- or out-lap, the car's lap has VSC, or the lap isn't green. Held cars end no earlier
   than the car ahead plus the fitted min gap. No dirty-air loss is added in the simulation.
2. **Traffic-costed offsets.** The clean-air/fallback split is dropped. Every driver's offset
   uses all usable laps before the cut, with a fitted traffic cost taken off laps starting
   within 1s, and within 1-2s, of the car ahead. Costs: usable-lap residuals from the fold's
   tyre model regressed on the two gap indicators with race-lap and driver-within-race effects
   projected out, fitted on the other 30 dry races. The costs only clean the offsets; they
   are not added during the simulation, since the hold rule already costs that time.
- Component checks (leave one race out, before the replay run): residual MAE with vs without
  the costs on held-out usable laps (after lap and driver effects); cumulative-rule predicted
  passes against actual passes per race on the actual following episodes, with the old rule
  alongside.
- Diagnostics, one change at a time from fixed stage A with time-based VSC: costed offsets
  alone, cumulative traffic alone, both; plus the slope of finish error on pre-cut traffic
  share.

**Decided now, before scoring:**
- If the A2 fix passes, it becomes the simulator's base.
- If it fails, the simulator keeps fixed stage A with its original offsets and no traffic,
  even if a diagnostic variant looks better. RESULTS.md and README will say the simulator
  doesn't model traffic, so its undercut and track-position answers are limited. No more A2
  attempts in v1.
- **A2 fix result (2026-12-23): PASS** (position -0.250 ± 0.051, 26/31; finish gap -2.29 ±
  0.48, 27/31, against pace-only; both pass against carry-forward too). Per the rule decided
  before scoring, the A2 fix is the simulator's base: fixed tyre model, traffic-costed
  offsets, cumulative pass rule with holding, time-based VSC. Known weakness: the pass rule
  under-predicts passing (507 vs 904 real passes in held-out episodes), and most of the gain
  is from the offsets. *Corrected 2026-12-23: that comparison uses episodes that end at a
  pass, so it's biased low. Unbiased totals are close (Σp 842 vs 904, −7%; full simulated
  races 991 vs 1,054, −6%); per-race counts are poorly calibrated (80% coverage 0.61).*

## 2026-12-23: A2 accepted as the base; stage B rules, hindsight mode (fixed before any stage B run)

A2 fix accepted by Pranav as the simulator's base, with PASS_MARGIN = 0.1s kept (Pranav: 0.5
gives 12.38s and 1.42 places against 12.45s and 1.42, so it isn't driving the result).

Stage B builds hindsight mode only. Forecast mode is a later step with its own approval. The
full design is in `notes/phase2_stage_b.md` (revised version). The binding rules:
- **Components**, each fitted leave-one-race-out:
  - lap noise: block windows from a pool of residuals with the traffic cost and the race's
    full-race slope removed, centred by race-lap and driver-race;
  - driver pace shift: normal, variance τ² + v_pre. τ² is from post-cut driver effects with
    a shared slope, the post-cut noise part removed by simulation, the pre-cut error v_pre
    from the block pool (serial correlation allowed), by cut;
  - race wear slope: shared per run, its variance from the same regression minus its noise
    part, then the non-decreasing constraint;
  - pit-loss residuals: pooled green-stop residuals around track medians;
  - random passing: p from expected pace without lap noise, p = 0 without advantage; held if
    within 1s and no pass is drawn;
  - pooled retirement hazard: from lap 2.

  Each is checked on its own (LORO) and all checks are reported. A failing component is
  flagged, not swapped, except passing.
- **Passing gate:** expected passes on the actual held-out episodes, and mean simulated
  passes in the full race, both within ±15% of actual totals, plus randomised-PIT 80%
  coverage of per-race-cut counts within ±10 points. If it fails, the scored run uses the
  deterministic cumulative rule, flagged. The gate is decided from pass counts only, before
  any score is looked at.
- **Positions:** all cars running at the cut, retirements at the back in both simulation and
  real result, not conditioned on finishing. Disqualified cars are left out. **Finish
  gaps:** lead-lap finishers, from the runs where the car finishes (limitation stated).
- **Rule 1 (coverage):**
  - positions by randomised PIT: share in the central 50/80/95%, within ±8/±6/±4 points;
  - raw position intervals: information only;
  - finish gaps: normal intervals, same margins;
  - pooled over cars, races and cuts.
- **Rule 2 (scores):** CRPS for gaps, RPS for positions, per race (mean of cuts).
  - (a) beats the deterministic A2 prediction by more than 2 SE, paired by race, better in
    at least 19/31 races;
  - (b) the upper end of the 95% t-interval for the mean difference against A2 plus its own
    LORO errors (other races, same cut) is below +5% of that baseline's mean score.
- **PASS** = Rule 1 at all levels for both, and Rule 2 (a) and (b) for both scores.
- **This replaces the first proposal's score rule** (beat A2 plus past errors by more than
  2 SE). That baseline is calibrated by construction on these same races, so beating it
  clearly isn't a fair bar. The simulator's job is calibrated ranges from components that
  carry over to other strategies, so it has to be no worse than that baseline, within 5%,
  and clearly better than a point prediction. Changed by Pranav before any stage B run.
- **Run:** 1,000 runs per race and cut, fixed seeds, scored once. With every random component
  off, the simulator must equal the A2 fix replay on all 62 race-cuts (asserted in the run).
  The spread attribution runs each component alone (explanation only).
- **If it fails:** stop and report; the one fix (a multiplier on τ fitted without the
  held-out race) is not run until approved.
- **Approximation:** the τ² and σ_δ² inputs for each training race-cut come from that race's
  own LORO model, costs and pool. The held-out race's τ² then averages the other races'
  inputs. Their models included the held-out race's laps, a second-order effect on a
  variance parameter; fully nested refits would need 930 model fits.
- **Stage B result (2026-12-23): FAIL.**
  - Passing gate failed (episodes −32%; per-race-cut count coverage 0.61), so the scored run
    used the deterministic cumulative rule, flagged.
  - *Corrected 2026-12-23:* the episode test (a) is biased low because episodes end at a
    pass. The unbiased totals are close (Σp −7%, full races −6%). The gate still fails on
    count coverage (0.613), so the decision stands.
  - Coverage passes for positions (randomised PIT 0.531/0.815/0.969) and gaps
    (0.546/0.802/0.936).
  - Rule 2 (a) passes for both scores.
  - Rule 2 (b) passes for positions but fails for finish gaps (CRPS 9.96 vs 9.59s; upper
    +1.02 against a +0.48 limit).
  - Diagnosis: simulated gaps sit a median 3.9s above A2, a shift rather than too much or
    too little spread, so the approved τ multiplier is unlikely to fix it.
  - Not run; waiting for Pranav's decision.

## 2026-12-23: Stage B fix attempt (the one allowed), fixed before scoring

Chosen by Pranav; replaces the τ multiplier. Two parts, scored together once with the same
rules, races, seeds and 1,000 runs. Passing stays deterministic. No other variants are scored.
1. **Driver pace shrinkage** (only when the pace shift is on; with everything off the
   simulator still equals A2):
   - Each car's pre-cut offset is shrunk towards the field mean (the mean over cars at the
     cut). λ = s² / (s² + v_pre).
   - s² is the between-driver variance of true pace: the variance of the pre-cut offsets minus
     mean v_pre, fitted on the other races, by cut.
   - The simulated shift has mean −(1 − λ)(offset − field mean) and variance λ v_pre + τ².
   - τ² is refitted around the shrunk mean: mean of ((d − m)² − w_post)/(1 − 1/k) − λ v_pre,
     where m is the shrunk mean, centred like d. No tuned multiplier.
2. **Race-level pit loss:**
   - One shared draw per run, from the other races' errors in median green-stop loss (each
     race's median against its fold's track median).
   - Plus a draw per stop, from stop losses centred on their own race's median.
- **Component checks run before scoring** (leave one race out; RESULTS.md and
  notes/phase2_stage_b_fix_result.md):
  - pace d coverage 0.558/0.825/0.944: pass;
  - pit loss 0.529/0.817/0.965: pass (was 0.350/0.684/0.928).
  - Reproduced: shrinkage slope −0.161/−0.092 against −0.146/−0.075 expected from estimation
    error alone; race-level pit SD 2.56s.

**Decided now, before scoring:**
- If the fix passes, it becomes the hindsight simulator.
- If it fails, it's kept only if both component checks pass (they do), otherwise the first
  stage B version is kept. Either way, measured coverage is shown next to every interval,
  with the rule that failed.
- No more stage B attempts in v1.
- **Stage B fix result (2026-12-23): PASS** on the original table. On the corrected table it
  fails one limit by one car and is kept under the rule above (see the lap-count entry below).
  - Coverage: positions 0.534/0.822/0.969, gaps 0.574/0.832/0.946.
  - (a) passes for both scores.
  - (b): positions pass; finish-gap CRPS 9.11 vs 9.59s, upper +0.16 against a +0.48 limit.
  - By the rule decided before scoring, the fix is the hindsight simulator.
  - Passing stays deterministic (flagged).
  - Measured coverage is shown with every interval.

## 2026-12-23: Lap-count quirk found, not corrected yet

- OpenF1 adds a trailing row with no lap time after each car's last lap. TotalLaps is one too
  high in 14 of 35 training races.
- In Monza 2023, 7 finishers also lack their real final-lap row, so they have no finish
  time.
- A correction changes A2 only slightly (position MAE 1.423 → 1.427, gap 12.45 → 12.52s;
  `notes/phase2_lap_count_check.md`).
- Left as is in Phase 2 by Pranav's instruction. To be fixed in Phase 0 cleaning before the
  2025 holdout, with the change logged.

## 2026-12-23: Lap counts corrected in Phase 0 cleaning

- `cleaning.align_to_classification`: drop rows past each car's official lap count; set
  TotalLaps to the official distance. Where a car's timed rows stop one lap short and its
  last time matches the source's final lap, restore the lost lap from Jolpica's lap times
  (Monza 2023, 7 cars), marked `is_restored` and never usable. No estimated times.
- Training table rebuilt; the old one is kept locally as `laps_train_pre_lapfix.parquet`
  (not committed). The test table is not rebuilt until the final 2025 check (the audit found
  no test race affected).
- A2 fix and stage B fix rerun once, with the same rules and seeds. A2: both rules still
  pass.
- **Stage B fix: FAIL on the corrected table.** Gap coverage at 50% is 0.581 against a 0.58
  limit (472 of 813 car-cuts, one car over); every other rule passes. SE of that share: 0.029
  clustered by race, 0.005 from the simulation draws alone (the iid 0.017 understates it).
- **Pranav's decision (2026-12-23):** it counts as a FAIL and stays the hindsight simulator
  under the rule fixed before scoring (both component checks pass). Not a new exception,
  not a new fix attempt, no rerun with other seeds. Measured coverage shown with every
  range: gaps 58/83/94%, positions 54/83/97%.
- The corrected table, folds, checks and runs are the defaults from now on. Outputs on the
  original table are kept for reference only, as `*_original` files, and
  `load_lap_table` refuses a cached table from before the correction.

## 2026-12-23: Coverage rule for the stage C rechecks (set after seeing 0.581)

- The stage C rechecks ask whether a stage C change made the simulator worse, starting from
  stage B's 0.581. **For them only:**
  - 50% gap coverage must be between 0.42 and 0.60;
  - every other coverage limit stays as it was (positions ±8/±6/±4 at 50/80/95%, gaps ±6/±4
    at 80/95%);
  - both score rules stay as they were: beats A2 (more than 2 SE, at least 60% of races),
    and no worse than A2 plus past errors (95% upper bound below +5%).
- The 0.60 limit was set after seeing 0.581. It doesn't change the stage B verdict (FAIL,
  kept). The 2025 holdout uses the original 0.42-0.58 limit.
- If a recheck fails under this rule, stage C stops and is shown to Pranav.

## 2026-12-23: Stage C rules (before any stage C scored run)

Full text in `notes/phase2_stage_c.md`; fixed now and not changed after the first run.

- **Scope:** one driver's stop lap moved, everything else as raced (hindsight mode), on the
  corrected training table. The 30 dry training races without Qatar 2023. No forecast mode,
  stop-count or compound changes.
- **Options:** actual in-lap ±8. Both stints at least 3 laps and no longer than the longest
  seen on that compound at that track. No red in- or out-lap; out-lap before the replay's last
  lap. Cut at the earliest option, clipped to the 25%-65% checked range.
- **Shared draws:** 1,000 runs per comparison. Lap noise per car by lap number, pit residuals
  by stop number, and every other draw shared across options and settings.
- **Compounds:**
  - Base: m = 1.2 anchored at medium; gap 0.10 s/lap per hard/medium/soft step.
  - Offsets are fitted against the adjusted curve, so nothing is counted twice.
  - Required settings: m 1.0 and 1.5; gap 0.0 and 0.4; wear ×0.75 and ×1.25.
  - The fuel-only curve is reported separately.
- **Rechecks, in order, each run once:**
  - (1) stage B's scored run with stage C's draws and base compounds;
  - (2) cuts 37.5% and 65%, with τ², s² and the slope variance linear in the cut lap between
    the 25% and 50% cut laps, held outside; v_pre measured per car.
  - Rule as in the entry above. Answers are limited to cuts in 25-65% distance.
- **Undercut check:**
  - Plan cases (any car within 3s ahead; success = ahead at the end of B's out-lap;
    reproduces 296 pairs / 61.5%).
  - Pairs with the cut in 25-65% are scored; the rest are reported separately.
  - Brier per race, against the base rate (more than 2 SE, at least 60% of races) and the
    gap-only logistic (upper bound below +5%).
- **Verdicts, in order:**
  - a: the same lap clearly better (P ≥ 0.8, mean gain ≥ 1.0s) in the base case and all six
    required settings;
  - b: no lap clearly better in any of them;
  - c: otherwise, naming the settings that change it.
  - An SC/VSC in- or out-lap for X gives the label "better only because of the safety car".
    The best green-flag option is always shown.
- **Sanity check:** all 586 eligible stops. If more than 25% get verdict a, that's a likely
  model fault: stop.
- **Worked examples:** one per verdict class, the median best gain within the class (lower
  middle, ties by race then car).

## 2026-12-23: Stage C recheck results

- Recheck 1 (25% + 50%, stage C draws, base compounds): PASS (gaps 0.569/0.828/0.940).
- Recheck 2: 37.5% PASS; **65% FAIL** (gap coverage 0.519/0.728/0.889; limits at 80% and 95%
  missed).
- By the rule above, stage C stopped: no undercut check, sanity check or examples run.
  Waiting for Pranav's decision; nothing fixed.

## 2026-12-23: Stage C answer range narrowed to 25-50% (after the 65% recheck failed)

- **Pranav's decision:** stage C answers are limited to cuts at 25-50% distance. No late-cut
  fix attempt in v1. The range was narrowed **after** the 65% recheck failed. That result
  stays reported as a FAIL (gaps 0.519/0.728/0.889).
- Each checked cut inside the range passes when judged on its own (coverage and both score
  rules; 25% and 50% from recheck 1's records, no rerun):
  - 25%: gaps 0.581/0.843/0.946, positions 0.562/0.831/0.974;
  - 37.5%: gaps 0.549/0.828/0.944, positions 0.557/0.814/0.950;
  - 50%: gaps 0.558/0.812/0.933, positions 0.534/0.801/0.962.
- **Code:**
  - `strategy.CUT_RANGE = (0.25, 0.5)`; late stops use the 50% cut.
  - Still 586 eligible stops; 131 now start from an earlier cut, with more than 8 simulated
    laps before the real stop, and say so in each answer.
  - The step guard needs passes at 25%, 37.5% and 50%; 65% is outside the range.
  - The saved recheck files are not edited or rerun.
- **Undercut check:**
  - Only pairs whose cut is in 25-50% are scored: 71 pairs in 20 races.
  - 36 pairs at 50-65% and 175 before 25% are reported as information only.
  - A pair's cut is never moved (the check needs the real gap at A's stop). Rules unchanged.
  - If it fails: stop before the sanity check, and describe it as "not shown to work on 71
    pairs" with the difference, SE and calibration.
  - Answers are then limited to clear-air stops (45 of 586), and the examples come from them.
- **Sanity check:** still all 586 stops, and the 25% stop rule is based on all 586. Verdict
  shares and best shift are also reported for clear-air vs the rest, and for late (more than
  8 simulated laps before the stop) vs the rest.

## 2026-12-23: Stage C undercut check result: FAIL

- 71 scored pairs in 20 races. Brier 0.157 vs base rate 0.244 (pass: −0.087, 5.2 SE, 17/20)
  and vs gap-only logistic 0.205. The second comparison fails: 95% upper +0.0127 against a
  +0.0103 limit (13/20 races better).
- Not shown to work on 71 pairs. Under section 5: no undercut or track-position answers, and
  stop-lap answers only for clear-air stops (45 of 586), flagged.
- Stopped before the sanity check. Waiting for Pranav; rule and sample unchanged.

## 2026-12-23: After the undercut fail: sanity check on all 586, answers from 45 clear-air stops

- **Pranav's decision:** the undercut check stays a FAIL. The sanity check runs on all 586
  stops; the 25% stop rule is unchanged and based on all 586. Answers and worked examples come
  only from the 45 clear-air stops (written fallback if a class is empty, stated).
- **Guard:** the sanity check and examples may run after the undercut fail; the examples then
  use clear-air stops only (`strategy.answer_pool`, tested).
- **Clear air, clarified after the undercut result, before any sanity result:** "no car on
  the same lap within 3s ahead or behind at the start of any lap in the option window". The
  code's definition is unchanged.
  - 30 of the 45 have a car on another lap within 3s at the start of a lap in the window.
    They're flagged "lapped traffic nearby, not checked".
  - The simulator doesn't model lapped traffic (it compares cars on the same lap number only).
- **No track-position answers:** examples drop finishing positions. The verdict keeps
  P(beats actual) as committed (position first). P(faster finish time) is reported too, with
  whether the verdict would change using it alone.
- **Undercut bias (information only, reproduced):**
  - simulated P minus actual success: −0.134 (race-clustered SE 0.037) on 282 pairs, −0.195
    before 25%, −0.004 (SE 0.043) on the 71 scored pairs;
  - A-B gap after both stops, zero-randomness with base compounds, simulated minus actual:
    +1.45s (race-clustered SE 0.79, median +0.34s) on the 71.
  - Not fixed or tuned. Every "a later lap would have been better" answer says the simulator
    may understate the benefit of stopping early.
- The sanity report adds the share of verdict a with X later or earlier than the actual lap,
  for all 586 and for the 45.

## 2026-12-23: Stage C sanity check and examples: results

- **Sanity check, all 586 stops:** verdict a 6.1% (stop rule not triggered), b 70.6%,
  c 23.2%. Clear-air stops (45): a 6.7%, b 48.9%, c 44.4%.
- **Examples** (clear-air stops, no fallback needed): Leclerc Mexico 2023 (a), Gasly Japan
  2024 (b), Verstappen Bahrain 2024 (c).
- **Flaw found after the run, not fixed:** comparisons end at the replay's last lap, so in
  Mexico 2023 (red flag on lap 33) all 14 eligible stops are compared only to lap 32. Verdict
  a there is 43% against 5.2% elsewhere, and the class-a example (Leclerc) is that artifact.
  Waiting for Pranav's decision on whether to exclude stops whose comparison is cut short by
  a red flag (that would change a committed rule).

## 2026-12-28: Stage C eligibility: the comparison must run to the real finish

- **Pranav's decision.** Two exclusions, on top of the committed eligibility rules. A stop is
  eligible only if:
  - **the replay runs to the official finish:** no red flag from the cut on;
  - **the car was still running at the end**, on the lead lap or lapped.
- **Both were added after seeing the sanity results**, and expected counts were known when the
  rule was written. The reason is that the comparisons were invalid, not that the verdicts
  looked wrong:
  - After a red flag the replay stops at the lap before it, so the rest of the race never
    counts (Mexico 2023, already logged).
  - `replay._plan` extends a retired car's last stint to the flag, so the comparison uses laps
    that never happened. Example: Albon, Imola 2024, retired on lap 51 of 63. This second case
    was missed in the 2026-12-23 log.
- **How "still running" is decided:** from lap times only, never from the result status. The
  car completed the official distance, or its last timed lap ended at or after the moment the
  winner finished. Status isn't enough either way:
  - Norris, Austria 2024, is classified "Lapped" but stopped on lap 64 of 71: out.
  - Leclerc and Hamilton, USA 2023, were disqualified but ran to the flag: in.
- **Not changed:** options, settings, verdicts, the 25% stop rule and the example rule. The
  saved sanity results are filtered, not rerun or overwritten. The original 586-stop numbers
  stay next to the new ones.
- **What the rule leaves in:** a lapped car's plan is still extended by the one or more laps it
  was down, on its last set. That's the same car still racing, so it stays eligible, but its
  finish time includes laps it didn't drive.
- Code: `strategy.cut_short`, `strategy.ran_to_the_end` (tested), used in `eligible_stops`.

## 2026-12-28: Stage C closed; undercut proposal revised; forecast mode proposed

- **Filtered sanity results are the official ones:** 551 eligible stops (a 4.5%, b 72.6%,
  c 22.9%), 41 in clear air (1, 20, 20). The original 586-stop numbers stay next to them.
  - Expected count was about 552. The difference is Norris, Austria 2024 (two stops): classified
    "Lapped", but stopped on lap 64 of 71. The one withdrawn car (Alonso, Mexico 2023) is
    already out through the red flag.
- **Examples:** the committed rule on the eligible clear-air stops gives Alonso, Austria 2024 (a,
  run once, new file), and Gasly and Verstappen unchanged. Leclerc, Mexico 2023, stays in the
  log as an invalid comparison, not an answer.
- **Weak spot in the committed label rule, not changed:** "better only because of the safety
  car" looks only at lap X. For Alonso, two green laps are clearly better too, so the label
  overstates the safety car's part. 1 of the 16 labelled verdicts.
- **2025 undercut proposal (not run):** same frozen simulator as the main holdout, refitted on all
  43 usable 2023-24 races; baselines fitted on eligible pairs from the same races; "about 15
  races" is now "fewer than 15 races". The plan didn't say which compound and draw settings the
  main holdout uses. The proposal assumes stage C's; Pranav to confirm.
- **Stage C is closed.** What it can and can't answer is in README and RESULTS.md.
- **Forecast mode:** proposal in `notes/phase2_forecast.md`. Nothing built or scored; its rules
  aren't binding until approved.

## 2026-12-28: One simulator for 2025; forecast step 1 approved with a revised check

**Pranav's decisions:**
1. **The main 2025 holdout uses the stage C draws and base compound settings**, with the original
   coverage limits (0.42-0.58 for 50% gaps). It's one simulator for the holdout, the undercut check
   and stage C answers.
   - Recheck 1 also passes those original limits on its two cuts together (0.569), and at the 50%
     cut (0.558). **At the 25% cut alone it was 0.581, which misses 0.58.** The holdout rule pools
     the cuts, so this doesn't change the decision.
2. **Forecast mode is frozen or dropped before any 2025 run.** If it's frozen, it's checked on 2025
   too.
3. **Only step 1 of `phase2_forecast.md` (the stop model) is approved.** Steps 2 and 3 stay a proposal
   until Pranav has seen the step 1 result.
4. **The stop model replaces the plan's fixed stop rule only if it passes.**

**Step 1 rules:** `notes/phase2_forecast_step1.md`, committed before the model was fitted.
- Baselines: the plan's fixed rule (A), and the median next stop after the same cut (B). The plain
  median stop lap is dropped.
- "Stops again" is scored too. Cars that retire, or meet a red flag, before a stop are cut off, not
  counted as choosing not to stop.
- Inputs and ridge strength are fixed. Nothing is selected.
- The baselines were run before the commit, the model wasn't.
- Simulated safety cars are used as an input, because the model needs them. They aren't scored.

## 2026-12-28: Forecast step 1 result: FAIL

- Next stop against the plan's fixed rule: 5.71 vs 6.30 laps, more than 2 SE better, but in 16 of 30
  races where the rule needs 18. Every other condition passes.
- **By the rule, the stop model doesn't replace the plan's fixed stop rule.** Nothing tuned or rerun, and
  step 2 not started. Waiting for Pranav.
- Still open: whether forecast mode is dropped. It has to be frozen or dropped before any 2025 run.

## 2026-12-28: Forecast mode dropped for v1; 2025 holdout protocol written

**Pranav's decisions:**
1. **Forecast mode is dropped for v1.** Step 1 failed its rule and got its one attempt. Not tuned, step 2
   not started. The code (`src/pitwall/stops.py`), tests and result stay.
2. The 0.581 at the 25% cut (recheck 1, 50% gaps) is confirmed.
3. The 2025 holdout is prepared without loading any 2025 data. Original limits kept, results described as
   PASS / FAIL / INCONCLUSIVE, undercut answers open only on a PASS.

**Protocol:** `notes/phase2_holdout_2025.md`, waiting for approval. Choices made in writing it:
- **Completeness rule (needs Pranav's OK):** a race with lap rows for under 95% of the official car-laps is
  quarantined. The frozen audit doesn't check for missing laps: with the first 45% of laps removed it
  quarantined 0 of 9 races. The 43 usable races are all at 99.3% or more.
- "Better than" has two parts (size, share of races), each with its own label. The combined label is FAIL if
  any part fails, otherwise INCONCLUSIVE if any part is.
- Past errors now include the 8 test races, from left-out fits. They're stored without being shown or compared.
- The carry-forward comparison is reported outside "all rules together".
- Pass chances: Pranav's 0.42 (gap coverage) and 0.27 (all rules) come out as 0.50 and 0.32 with 20,000
  resamples.
- **Frozen:** model, code, settings and library versions in `reference/holdout_2025_frozen.json`. The model file is
  local only (`data/processed/holdout_2025_frozen.pkl`). Any later code change under `src/pitwall/` makes the script
  refuse, and needs a new freeze before the race list exists.

## 2026-12-28: 2025 audit approved (scoring not); 2025 information seen by accident

**Pranav approved** the holdout protocol, including the 95% lap-completeness rule, for collecting the 2025
inputs and running the audit once. Scoring needs a separate approval
(`reference/holdout_2025_approved.txt`).

**Seen by accident while collecting the Pirelli allocation:** only announcements and pre-race pages were
opened, but the web search tool also returned summaries and headlines. They showed:
- the winners in China, Miami and São Paulo, and some podium places;
- some starting tyres in China, Miami and São Paulo;
- that every driver in Baku made one stop and didn't use the C6 in the race;
- brief comments on how the tyres behaved or were used in the Singapore, Austin, Miami and Silverstone weekends.

**Effect: none.** The model, rules, code and settings were already frozen and committed (`befd2b9`), and the
freeze check has passed since. Nothing seen was used: the allocation rows come only from the official pages,
and races are chosen by the audit alone. No more web searches about 2025 races.

**First download, 2026-12-28:** 172 of 176 tables arrived. Four hit rate limits (HTTP 429) and left no files:
Spain stints, Hungary pit stops, Britain results, Las Vegas pit stops. The audit wasn't started.

## 2026-12-28: The 2025 audit ran once

- **Downloads:** the four missing tables and the Jolpica lap times for 22 races were fetched slowly with the
  existing loaders, with no further rate limits. All 198 files exist, none are empty, and there are no
  `.missing` files for 2025.
- **Attempt 1 (15:05): completed**, no network errors. Freeze check passed before and after. It isn't run again.
- **Result: 17 usable races.** 4 quarantined (Australia, Miami, Belgium, Las Vegas), 1 wet (Britain), 2 excluded
  by name (Monaco, Qatar). Miami was caught by the new completeness rule. No quarantine came from a pipeline
  error.
- Nothing was simulated or scored. The race list (`reference/holdout_2025_races.json`) isn't committed: Pranav
  checks it first.

## 2026-12-28: Canada 2025 excluded after the audit, before any scoring

**Pranav's decision:** Canada 2025 comes out of the holdout. The other 16 races stay.

- **Why:** race control sent all cars through the pit lane behind the safety car on lap 67. OpenF1 and Jolpica
  logged those passes as pit stops (53 of 82 stops are on laps 66-69), and the audit "corrected" them as
  `off_by_one`. They aren't real stops, and the simulator would replay them.
- **Rule added to the protocol (section 11):** a race is excluded if the safety car was sent through the pit
  lane after the 25% cut. It was found by reviewing the audit's inputs, after the race list existed.
- **Checked on all 22 audited races:** only Canada meets it. Australia had the same on lap 2, before the cut,
  and is already quarantined.
- The audit's own list is kept in the history (`887201c`). Only Canada's row changed after it. The audit wasn't
  rerun and no frozen file changed.

**Known limitation, not fixed:** two races in the fitted data had similar passes: Austria 2023 (lap 2) and
Qatar 2024 (laps 35-37, plus three cars logged on lap 34).
- The frozen safety-car pit loss is 4.86 s. Without those laps it's about -4.8 s (Pranav's figure, not
  recomputed here), so it's poorly determined.
- **Safety-car answers need this caveat.** Nothing is refitted.

## 2026-12-28: 2025 holdout scored once, INCONCLUSIVE; Phase 2 closed

- **Verdict: INCONCLUSIVE.** Five of six rules pass. Finish-gap coverage misses at the 80% level: 0.868 (401 of 462)
  against 0.86. Pranav's reviewer recalculated the scores from the saved runs with separate code, and they match.
- **The holdout is spent:** no reruns, no tuning, no refitting on 2025.
- **Wording from now on:** "not confirmed on 2025", naming finish-gap coverage at the 80% level, beside every
  answer. Never a pass, never "validated".

**Open (allowed):**
- Position and finish-gap ranges in hindsight mode, for cuts at 25-50% of the race, with the 2025 coverage beside them.
- Stop-lap answers in clear air, with the same compounds and number of stops, including "no clear best".
- Safety-car answers, only with the pit-loss caveat (4.86 s, about -4.8 s without the pit-lane laps of two races).

**Closed:**
- Undercut and track-position answers: failed on training races, inconclusive on 2025.
- Cuts after 50% of the race: failed at 65%.
- Forecast mode: dropped for v1.
- 1 stop or 2, compound choice, wet races, rivals' reactions.

**Next:** a Phase 3 proposal. Nothing is built until Pranav approves it.

## 2026-12-28: Phase 3 approved, built in stages

**Pranav's decisions:**
- **Four pages:** replay explorer (landing page), "Was it a good lap to stop?", the 2025 results, method and limits.
- **The replay page uses saved runs only** (recheck 1 and the 2025 result). Showing saved 2025 runs is allowed, rerunning them isn't.
- **Stop answers:** the 41 allowed ones, training races only.
- Nothing is simulated live. No RL.
- **Exception to "never commit data":** the seven files listed in `src/pitwall/display.py`, in `app/data/` only, under 1 MB together.
- **Licences:** MIT for code, CC BY-NC-SA 4.0 for derived data (`DATA_NOTICE.md`).

**Stage 1:** `scripts/build_app_data.py` writes the files and checks them. All 41 stop answers match the saved verdicts and best
gains.

**Stage 3:** tighter page layout, full race names, links that open a race and cut, a new README top, `notes/publishing.md` and
`notes/demo_video.md`. App tests run in parallel. No result, frozen file or data file changed.

## 2026-12-28: dashboard published

The dashboard is live at https://pitwall-replay.streamlit.app, on Streamlit Community Cloud. It runs from `main`, so
every push updates it. Pranav's reviewer tested the live site. The phone, light/dark and log checks are still to do
(`notes/publishing.md`).

## 2026-12-28: v1 complete

v1 is complete: the audited data, the tyre model, the simulator, the one-time 2025 test (INCONCLUSIVE, not confirmed on 2025),
the live dashboard and the demo video. The video is hosted on GitHub, not stored in the repo:
https://github.com/user-attachments/assets/da55ee62-76bd-49c8-ac80-35d4c94da232

**Not in v1:**
- forecasts;
- undercut answers;
- 1 stop or 2;
- reinforcement learning (RL).
