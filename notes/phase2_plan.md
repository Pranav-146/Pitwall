# Phase 2 plan: Monte Carlo race simulator

Written 2026-12-23, before any simulator code. Phase 1 is closed: the tyre model below is
fixed, the 8 test races are spent for tyre-model choices, and nothing here retunes it.

**Tyre model taken from Phase 1:** linear, no compound, race slopes pooled at ridge 3,000,
track weight 1.0, in-race wear update with shrink 10,000 (within-stint), driver prior weight 0.
Fuel and track evolution as one fitted trend.

## 1. Build order: smallest useful version first

Each stage has to pass its own checks (section 3) before the next one starts.

| Stage | What it does | Randomness | Question it answers |
|---|---|---|---|
| A. Replay | One dry race, lap by lap, every car on its **actual** stops and compounds. Lap time = tyre model + driver offset + fuel. Pit loss on stop laps. Cars keep their own pace (no traffic). | None | Does the deterministic lap-time stack reproduce the race (gaps, order, stint pace)? |
| A2. Replay with traffic | As A, plus a car can't pass the one ahead unless the overtaking model lets it. | None | Does traffic fix the order and gap errors that A leaves? |
| B. Monte Carlo | As A2, plus lap noise, SC/VSC, retirements and pit-loss spread, over N runs (start with 1,000). | All components | Are the predicted ranges calibrated? |
| C. Alternatives | One driver's strategy changed (stop lap, number of stops, compounds); other cars keep their actual stops. | As B | "Was lap 22 optimal?", "would the undercut have worked?", "1 or 2 stops?" |

Stage C's other cars keep their actual stops ("fixed opponents"). That's a stated assumption
in every answer: rivals don't react. Reactive opponents are out of scope for v1.

Stage A starts with one well-behaved dry training race with no SC, then all dry training races.

## 2. Components: data source and stand-alone check

Every component is fitted on training races only and checked leave-one-race-out (LORO) on
them, like Phase 1. Each check has a simple baseline it must beat.

| Component | Model (v1) | Data | Stand-alone check | Baseline to beat |
|---|---|---|---|---|
| Lap time | Phase 1 model as fixed. Driver offset from laps before the decision lap (in-race), or 0 pre-race. | OpenF1 laps via `load_model_laps` | Already scored in Phase 1. In the simulator, check stint-mean pace error in replay A. | (done) |
| Pit loss | Per-track median time lost to a stop = (in-lap + out-lap) minus 2 × the driver's racing lap, from clean stops (green flag, no SC). Spread from the per-track residuals. | OpenF1 laps + pit table, Jolpica pit stops where OpenF1 has none | MAE of a held-out race's median pit loss; spread coverage of held-out stops | One global median across tracks |
| SC / VSC | Per-lap hazard of a deployment, one pooled rate plus a shrunk track effect; duration from the empirical distribution of laps under SC/VSC; lap-time factor under SC/VSC from data. | OpenF1 race control (`neutralised_periods`) | Brier score of P(at least one SC/VSC) per held-out race; predicted vs actual count of SC laps | One pooled rate for all tracks |
| Traffic and overtaking | A car within a threshold (start: 1.0s) of the car ahead loses time unless it passes. Pass probability per lap is logistic in its pace advantage plus a shrunk track term (Monaco ≠ Bahrain). Fitted on green-flag laps, not on pit-cycle position changes. | OpenF1 laps (gaps from cumulative times, positions) | Held-out race: predicted vs actual on-track passes, and time lost when stuck behind (replay A2 vs A) | No-traffic replay (stage A); one pooled pass rate |
| Retirements | Per-lap hazard, mechanical and incident separately, pooled; an incident retirement can trigger an SC with a fitted probability. | Jolpica result status | Predicted vs actual retirements per race (calibration of counts) | Pooled rate per race |
| Lap noise | Out-of-fold Phase 1 residuals, sampled per lap, with a per-driver-race scale and serial correlation measured first. A heavy tail is kept, not trimmed. | Phase 1 out-of-fold residuals | Simulated vs actual distribution of stint-mean errors and of single-lap errors (quantiles) on held-out races | Independent normal noise with the pooled SD |

The start (lap 1) is not simulated in v1: the replay starts from the actual order and gaps at
the end of lap 1.

## 3. Validation: metrics and pass/fail rules, fixed before running

All tuning is on the 35 training races, LORO (each replayed race uses component models fitted
without it, section 4). The 2025 holdout (section 5) is scored once at the end.

**Stage A/A2 (deterministic replay, actual stops).** Metrics per race, then mean over races:
- Finishing-order error: mean absolute position error and Spearman correlation over
  classified finishers.
- Gap error: MAE of each car's gap to the leader at the finish and at 25/50/75% distance.
- Stint pace error: stint-mean lap time error (should match Phase 1).

Baselines: (a) the order and gaps at the end of lap 1 carried to the finish; (b) a pace-only
replay where each car does its median clean lap every lap plus actual pit losses. Pass: A2
beats both on position error and gap error by more than 2 SE (paired by race), better in
at least 60% of races.

**Stage B (Monte Carlo).** Average error alone isn't enough. The ranges have to be calibrated:
- Coverage of the 50%, 80% and 95% intervals for each car's finishing position and its gap
  to the leader, pooled over cars and races. Pass: within ±8, ±6 and ±4 points of nominal
  (e.g. the 80% interval covers 74-86%).
- PIT histogram (where each actual result falls in its simulated distribution) for gaps:
  checked by eye and with a chi-square test over 10 bins. A U shape means intervals are
  too narrow.
- CRPS for gaps and a ranked probability score for positions, against a baseline
  distribution (stage A2 deterministic result + the training races' empirical error spread).
  Pass: better than the baseline by more than 2 SE.
- SC/VSC calibration separately: predicted P(SC) bins against observed frequency.

**Stage C (alternative strategies).** Counterfactuals can't be observed directly, so check
the parts that are observable:
- **Undercut/overcut natural experiments:** pairs of cars within 3s where one pits and the
  other stays out at least 1 lap longer. The simulator, given the state at the first car's
  stop, predicts P(the earlier stopper is ahead once both have stopped). Brier score must beat
  the training base rate. Paired over races, more than 2 SE better.
- **Strategy-level replay:** for each car, the simulator's predicted race time for its actual
  strategy vs actual. Same calibration rules as stage B.
- Every strategy answer is shown with its interval, and with "no clear best" when the top
  strategies' intervals overlap by more than a fixed margin (decided with the rules before the
  holdout run).

Rules are written into `notes/decisions.md` before each stage's first run and not changed
afterwards. If a stage fails, the fix is chosen on training races and the failure is logged.

## 4. Leakage

**Replaying a training race uses only models fitted without that race**: the tyre model (its
LORO fold fit, as in Phase 1 CV), pit loss, SC/VSC hazard, overtaking, retirements and the
lap-noise residual pool. One fold per race; the same race never feeds its own components.

What the simulator knows at each decision lap L:

| Information | Before the race | At decision lap L | Never |
|---|---|---|---|
| Tyre model, track priors, pit loss, SC rate, pass model | fitted on other races | same | the race's own outcome |
| Start weather | last reading at or before the start | last reading before lap L | later readings |
| Compound allocation, grid | yes | yes | |
| Driver offsets | 0 (prior weight 0) | from laps before L | laps from L onward |
| Wear slope | track prior | in-race update from laps before L (shrink 10,000) | |
| Gaps, positions, tyre ages, compounds of every car | grid | at the end of lap L-1 | |
| SC/VSC status | | whether one is active at L | future deployments (simulated) |
| Other cars' future stops | | | not known: in stage C they follow their actual stops (stated assumption, the one place future data enters, and only for rivals) |
| Retirements | | those before L | future ones (simulated) |

Unit tests will check that a replay at lap L gives the same output when all data from L onward
is replaced with garbage, apart from the stated rival-stops assumption.

## 5. Holdout: 2025

The 8 test races are spent for tyre-model choices. The simulator's final check uses 2025
races that no Phase 2 choice ever sees.

**Proposal:** every 2025 race that passes the frozen Phase 0 audit (same rules, same
corrections, no new ones) and is dry (no inter/wet stints, the same rule as Phase 1). The
audit runs once, and the list is frozen and pinned in a test before any simulator run on it.
Excluded from the primary set because of special rules, to report separately at most:
- Monaco 2025 (mandatory two stops)
- Qatar 2025 (maximum stint length)

Both are rules known before the race, so not outcomes, to be confirmed from the FIA/Pirelli
documents.

**Availability, checked 2026-12-23 without outcomes** (row presence only; nothing cached,
no lap times, positions or strategies looked at; pit-row counts were printed but are not used
to pick races):
- OpenF1 and Jolpica both list 24 races.
- All 24 have stints with compounds on the first stint, pit rows, race control, weather and
  Jolpica pit stops.
- **Miami 2025 lap table is incomplete** (559 rows for a 57-lap race, about 55% of laps);
  expect it to be quarantined by the audit.
- 2025 introduced a C6 compound. `reference/pirelli_allocation.csv` needs 2025 rows (Pirelli
  previews first). The final tyre model has no compound term, so C6 only matters for the gap
  prior.

**Decision needed:** for the holdout, refit the tyre model and components with the frozen
settings on all 43 usable 2023-24 races (train + test), or keep training-only fits. Proposal:
refit on all 43. No choice changes, and more data helps the track priors (all 8 test
tracks are on the 2025 calendar). The rule "2025+ never trains the model behind the reported test
score" stays true, since that score is already reported.

## 6. Compound gaps

**Count of Pirelli previews with numeric compound deltas:** 0 of 6 preview pages, covering 10
races (the 10 already checked for allocations: 2023 Dutch, Italian, Japanese, Qatar, Mexico
City; 2024 Hungarian, Italian, Azerbaijan, Singapore, São Paulo). None states a one-lap or a
race-pace gap, or any degradation or pit-loss figure. Previews don't publish numbers, so per
the agreed rule **one stated range for all races**, not per-race priors. Pirelli's post-
qualifying strategy notes are not used (they are session data, close to practice data, which
is excluded).

**Proposed prior:** race-pace gap per compound step on fresh tyres (softer is faster),
- central **0.10 s/lap**, range **0.0 to 0.4 s/lap**, the same for hard→medium and
  medium→soft.
- Basis: the training data put hard vs medium at +0.05s (95% -0.09 to +0.22) under equal
  wear. That supports small values, and the upper end allows for the gap being masked by when
  compounds are run. The soft estimate is confounded and not used.
- Wear is the same curve for every compound in the Phase 1 model. A second sensitivity
  dimension, a softer-compound wear multiplier of 1.0 to 1.5 (per step), is proposed, since
  strategy depends on it at least as much as on the gap. Its range is a judgment call to set
  here, not fitted.

**In every strategy answer:** run at the low, central and high gap (and wear multiplier), and
state whether the best strategy changes. The label is either "robust to compound
assumptions" or "depends on the compound gap: best is X if the gap is below g, Y above".

**In-race gap update:** estimated from laps before L across cars on different compounds,
shrunk to the prior. Validated in LORO on training races with the stop-step metric for stops
after L; dropped if it doesn't beat the prior alone by the Phase 1 rule (more than 2 SE, at
least 60% of races).

## 7. The late in-race weakness

On the test set, late-race within-stint degradation was predicted better by a fixed fuel
slope (6 of 8 races, interval including zero, mostly Mexico City, Abu Dhabi and Singapore).
That's a likely weakness, not a proven one.

- **Sensitivity first:** for each strategy question, rerun with the wear slope scaled by 0.75
  and 1.25, and with the fuel-only curve swapped in. Report whether the best strategy
  changes. If strategy choices rarely change, the weakness is noted and left.
- **Any fix is chosen on training races only** (LORO), using the late in-race degradation and
  stop-step metrics. Candidates, in order: no change; a fuel/evolution trend with curvature
  in race fraction; a track-level fuel term pooled like the race slopes. One time-boxed
  attempt with the rule fixed beforehand, like LightGBM. The test races are not used to choose
  or confirm it.

## 8. Fuel and stop rules

- **One fuel value throughout:** the tyre model's fitted fuel/evolution trend (3.74s per race
  on all 35 training races; each fold's own value in LORO). The fixed 3.0s survives only
  inside the Phase 1 stop-step metric, for comparability with logged results.
- **No hard-coded stop bonus.** About half of the Phase 1 step bias came from the metric's
  fuel constant. Any remaining new-tyre effect has to come from the tyre model or not at all.
- Pit loss is a component (section 2), not a constant.

## 9. Out of scope for v1

- Wet and mixed races; rain during a race; intermediate/wet tyres.
- Red flags and free tyre changes under them (red-flag races are replayed only up to the flag).
- Lap 1 and the start.
- Reactive opponents, team orders and team strategy games; v1 opponents keep actual stops.
- Tyre set availability (sets left per compound); v1 assumes any dry compound can be fitted.
  Stated with each answer.
- Practice-session data, qualifying simulation, car setup, DRS trains beyond the pass model,
  driver errors beyond lap noise, penalties.
- RL, live data, the Streamlit dashboard (Phase 3).

## 10. Main risks

1. **Counterfactuals are unverifiable.** Only actual strategies are observed. The undercut
   natural experiments and calibration are the best available checks, and every answer
   carries an interval and the compound-gap sensitivity.
2. **Traffic may dominate strategy outcomes** and is the hardest component to fit. Mitigation:
   stage A2 must pass before Monte Carlo; the pass model is kept simple and pooled.
3. **SC timing drives most strategy variance**, and SC rates per track rest on 1-2 races.
   Mitigation: a pooled rate with shrunk track effects, calibration checked separately.
4. **Compound gaps aren't identified** by the data. Mitigation: the stated range and per-answer
   robustness label (section 6).
5. **A small holdout:** at most about 20 dry 2025 races after the audit, so intervals will be wide.
   Use t-intervals; a percentile bootstrap over races is too narrow at this size.
6. **2025 differs from 2023-24** (C6, rule tweaks, car changes). New races at known tracks
   again, but a year later. Track priors may be stale.
7. **Fixed opponents** understate how rivals respond to an undercut. Stated with each answer;
   reactive opponents are the first v2 candidate.
8. **Overscoping.** Stage A ships alone first; nothing from section 9 enters v1.
