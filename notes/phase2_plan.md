# Phase 2 plan: Monte Carlo race simulator

Written 2026-12-23 and revised the same day after review, before any simulator code. Phase 1
is closed: the tyre model below is fixed, the 8 test races are spent for tyre-model choices,
and nothing here retunes it.

**Tyre model taken from Phase 1:** linear, no compound, race slopes pooled at ridge 3,000,
track weight 1.0, in-race wear update with shrink 10,000 (within-stint), driver prior weight 0.
Fuel and track evolution as one fitted trend.

## 1. Start point and build order

**v1 forecasts start at the 25% and 50% cuts** (the Phase 1 cut laps), from the actual state
at the cut: order, gaps, tyre ages and compounds at the start of the cut lap. Driver offsets
come from laps before the cut, as in Phase 1's absolute metric. **Pre-race forecasts are out
of scope for v1.** With driver prior weight 0 every driver has the same pace before the start,
while the within-race spread of driver pace is large: the SD of the fitted driver-within-race
effects is 0.63s for the median dry training race (the review's estimate, about 0.67s,
agrees; raw medians of clean laps give 0.76s).

Each stage has to pass its own rules (section 3) before the next one starts. If a stage fails,
one logged fix attempt on training races is allowed. If it still fails, the simpler version
is kept, the limitation is stated, and work moves on.

| Stage | What it does | Randomness | Question it answers |
|---|---|---|---|
| A. Replay | From the cut, every car on its actual stops and compounds with the actual SC/VSC timeline (hindsight mode). Lap time = tyre model + driver offset + fuel; pit loss from the pit-loss component; neutralised laps from the SC component. No car-to-car interaction except bunching behind a safety car. | None | Does the deterministic lap-time stack carry the race forward from the cut? |
| A2. Replay with traffic | As A, plus a car can't pass the one ahead unless the overtaking model lets it. | None | Does traffic fix the order and gap errors that A leaves? |
| B. Monte Carlo | As A2, plus lap noise, pit-loss spread and retirements; in forecast mode also simulated SC/VSC and the stop rule (section 4). N runs (start with 1,000). | All components | Are the predicted ranges calibrated? |
| C. Alternatives | One driver's strategy changed, built in this order: (1) stop lap only, same compounds; (2) number of stops; (3) compounds. Other cars as in the chosen mode. | As B | "Was lap 22 optimal?", "would the undercut have worked?", "1 or 2 stops?" |

**Comparing strategies:** each strategy is run on the same random draws (the same SC timing,
lap noise and retirements per run), and the answer is the distribution of the time difference
between strategies and P(A beats B). "No clear best" is decided from P(A beats B) (threshold
fixed with the stage C rules), not from interval overlap.

## 2. Components: data source and stand-alone check

Every component is fitted on training races only and checked leave-one-race-out (LORO) on
them, like Phase 1. Each check has a simple baseline it must beat.

| Component | Model (v1) | Data | Stand-alone check | Baseline to beat |
|---|---|---|---|---|
| Lap time | Phase 1 model as fixed. Driver offsets from laps before the cut. | OpenF1 laps via `load_lap_table` | Scored in Phase 1. In the simulator: stint-mean pace error in replay A. | (done) |
| Pit loss | Per-track median time lost to a green-flag stop = (in-lap + out-lap) minus 2 × the driver's median clean lap nearby. Tracks with no other training race get the pooled median. A pooled ratio for stops under SC/VSC. Spread from the residuals. | OpenF1 laps and pit flags | MAE of a held-out race's median pit loss; coverage of the spread on held-out stops | One pooled median across tracks |
| SC / VSC | Laps under SC/VSC as a pooled ratio of green pace; SC bunching (each car closes to a fitted minimum gap to the car ahead by the restart). In forecast mode, also a per-lap deployment hazard (pooled rate plus a shrunk track effect) and the empirical duration distribution. | OpenF1 race control | Hindsight: replay error on laps after a real SC. Forecast: Brier score of P(at least one SC/VSC after the cut) per held-out race; predicted vs actual SC laps | Pooled rate for all tracks |
| Traffic and overtaking | A car within a threshold (start: 1.0s) of the car ahead loses time unless it passes; pass probability logistic in its pace advantage plus a shrunk track term. Fitted on green-flag laps, not pit-cycle position changes. | OpenF1 laps (gaps from lap start times) | Held-out race: predicted vs actual on-track passes; time lost when stuck behind | No-traffic replay (stage A); one pooled pass rate |
| Retirements | One pooled per-lap hazard. No mechanical/incident split and no link to SCs in v1. | Jolpica result status | Predicted vs actual retirements per race | (the pooled rate is the baseline) |
| Lap noise | Out-of-fold Phase 1 residuals, sampled per lap, with a per-driver-race scale; serial correlation measured first. The heavy tail is kept. | Phase 1 out-of-fold residuals | Simulated vs actual distribution of stint-mean and single-lap errors (quantiles) on held-out races | Independent normal noise with the pooled SD |

## 3. Validation: metrics and pass/fail rules, fixed before running

All tuning is on the dry training races, LORO: each replayed race uses component models fitted
without it (section 4). The 2025 holdout (section 5) is scored once at the end. Every result
says which mode it used.

**Baselines get the same information as the simulator:**
- (a) **Carry-forward:** the order and gaps at the cut carried to the finish.
- (b) **Pace-only replay:** each car does its median clean lap from before the cut every lap,
  plus the pit-loss component on its stops (not the actual pit losses), and the same
  neutralised-lap handling as the simulator. So it differs from the simulator only in the
  lap-time model (no wear, no fuel).
- A **full-hindsight replay** (actual green-lap times through the same mechanics) may be run to
  debug pit and SC handling. It's labelled as such and never used for pass/fail.

**Stage A/A2 (deterministic replay, hindsight mode).** Per race and cut, then the mean over the
two cuts, then over races:
- Finishing position error: mean absolute error over classified finishers that were running
  at the cut; and Spearman correlation.
- Gap error: MAE of each car's gap to the leader at the finish (lead-lap finishers), and at
  75% distance (all running cars).
- Diagnostics, not pass/fail: stint-mean pace error, gaps at the cut + 10 laps.

Pass: beats both baselines on finishing position error and on finish gap error by more than
2 SE each (paired by race) and in at least 60% of races.

**Stage B (Monte Carlo).** Average error isn't enough. The ranges have to be calibrated, in
both modes, reported separately: hindsight (actual stops and SC timeline, so only lap noise,
pit-loss spread and retirements vary) and forecast (simulated SC and the stop rule). Forecast
is the honest one.
- Coverage of the 50%, 80% and 95% intervals for each car's finishing position and gap to the
  leader, pooled over cars and races. Pass: within ±8, ±6 and ±4 points of nominal.
- Randomised PIT histogram for positions (discrete outcomes). Cars in a race aren't
  independent, so no chi-square test over cars; any uniformity test resamples whole races.
- CRPS for gaps and a ranked probability score for positions against a baseline distribution
  (stage A2 deterministic result + the training races' empirical error spread). Pass: better
  by more than 2 SE, paired by race.
- SC/VSC calibration separately (forecast mode): predicted P(SC) bins against observed.

**Stage C (alternative strategies).** Counterfactuals can't be observed directly, so the
observable parts are checked:
- **Undercut natural experiments:** the car behind within 3s at the start of its in-lap,
  stopping 1-10 laps before the car ahead, both stops under green. Success = ahead two laps
  after the second stop. Reproduced on the 31 dry training races: **296 pairs in 29 races, 61.5%
  success** (289 pairs, 60.6%, if no neutralisation is allowed between the stops). Without
  Qatar 2023 (section 5): 283 pairs, 28 races, 63.6%. The simulator, given the state at the
  first stop, predicts P(success). Its Brier score must beat both the base rate and a gap-only
  logistic regression (fitted LORO), by more than 2 SE paired by race. Hindsight mode for the
  pair's own stops; forecast mode for everything else.
- **Strategy-level replay:** each car's predicted race time on its actual strategy against
  actual, with the stage B calibration rules.

Rules for each stage are written into `notes/decisions.md` before its first scored run and not
changed afterwards.

## 4. Leakage and the two modes

**Replaying a training race uses only models fitted without that race**: the tyre model (its
LORO fold fit, as in Phase 1 CV), pit loss, SC/VSC, overtaking, retirements and the lap-noise
residual pool.

**Actual stops are future information** in every stage, for every car. In the dry training
races, 229 of 1,117 stops had the in-lap under SC, VSC or red flag (264 counting out-laps),
so actual stops carry the SC timeline in them. Two labelled modes:

- **Hindsight:** actual stops, compounds and tyre sets, with the actual SC/VSC timeline. Used
  for backtests (stage A) and for "was lap 22 optimal?" type questions, where the race as it
  happened is the point.
- **Forecast:** SC/VSC simulated. Stops made under a real SC can't be kept as if planned. Every
  car follows one simple stop rule (proposal below). That isn't reactive opponents; it's one
  rule for all.

**Proposed stop rule (forecast mode), fitted on other training races:** each car plans its
remaining stops from its tyre age at the cut. It pits when its stint reaches the track's
median green-flag stint length for that compound; it brings the stop forward to an SC/VSC if
it is within k laps of its planned stop (k fitted). The number of remaining stops is what's
needed to finish without exceeding the track's longest typical stint, and the next compound
is the most common one at the track for that stint. Checked on training races (LORO): MAE of
predicted vs actual green-flag stop laps against a baseline of the track's median stop lap,
and the share of real stops under SC that the rule also makes.

What the simulator knows at the cut lap L:

| Information | Hindsight mode | Forecast mode | Never |
|---|---|---|---|
| Tyre model, track priors, pit loss, SC rate, pass model | fitted on other races | same | the race's own outcome |
| Weather | last reading before L | same | later readings |
| Compound allocation, total laps | yes | yes | |
| Driver offsets, wear-slope update | from laps before L | same | laps from L onward |
| Gaps, order, tyre ages, compounds of every car | at the start of lap L | same | |
| SC/VSC timeline after L | actual | simulated | |
| Stops, compounds and tyre sets after L | actual, for every car | stop rule | |
| Retirements after L | simulated (stage B) or none (stage A) | simulated or none | actual |
| Lap times, positions, flags after L | | | always |

**Leakage test:** a replay from lap L must give identical output when every field from lap L
onward is replaced with garbage, apart from the stops, compounds, tyre ages and SC/VSC
timeline that hindsight mode is allowed to use (and none of those in forecast mode).

## 5. Holdout: 2025

The 8 test races are spent for tyre-model choices. The simulator's final check uses 2025
races that no Phase 2 choice ever sees.

**Proposal:** every 2025 race that passes the frozen Phase 0 audit (same rules, same
corrections, no new ones) and is dry (no inter/wet stints, as in Phase 1). The audit runs
once; the list is frozen and pinned in a test before any simulator run on it.

**Excluded from the primary holdout (special tyre rules, known before the race):**
- **Monaco 2025:** every driver had to use at least three sets of tyres, at least two
  compounds if dry (FIA World Motor Sport Council;
  [formula1.com](https://www.formula1.com/en/latest/article/fia-world-motor-sport-council-confirms-mandatory-two-stop-strategies-for.UUe16nwpOcqBe9f6PYgkq)).
- **Qatar 2025:** each tyre set limited to 25 laps over the weekend, on Pirelli's instruction
  ([Autosport](https://www.autosport.com/f1/news/pirelli-mandates-25-lap-stints-for-qatar-gp-over-tyre-concerns/10777404/)).
- **Qatar 2023 is in training** and had an 18-lap limit per set
  ([FIA statement](https://www.fia.com/news/fia-statement-treatment-tyres-2023-fia-formula-1-qatar-grand-prix)).
  It's excluded from all strategy evaluation: forecast mode, the stop-rule check, the undercut
  check and stage C. It stays in component fitting, and in hindsight replays (stage A), where
  the actual stops already obey the limit.

**Availability, checked 2026-12-23 without outcomes.** Only row presence was checked; nothing
was cached, and no lap times, positions or strategies were looked at. Pit-row counts were
printed but are not used to pick races.
- OpenF1 and Jolpica both list 24 races.
- All 24 have stints with compounds on the first stint, pit rows, race control, weather and
  Jolpica pit stops.
- **Miami 2025 lap table is incomplete** (559 rows for a 57-lap race, about 55% of laps);
  expect the audit to quarantine it.
- 2025 introduced a C6 compound. `reference/pirelli_allocation.csv` needs 2025 rows. The final
  tyre model has no compound term, so C6 only matters for the gap prior.

**Approved:** for the holdout, the tyre model and components are refitted with frozen
settings on all 43 usable 2023-24 races (train + test). The rule "2025+ never trains the model
behind the reported test score" stays true, since that score is already reported.

## 6. Compound gaps and wear

**Pirelli previews:** none of the 6 previews checked gives numbers. They cover 10 races (2023
Dutch, Italian, Japanese, Qatar, Mexico City; 2024 Hungarian, Italian, Azerbaijan, Singapore,
São Paulo). None gives a one-lap or race-pace gap, or a degradation or pit-loss figure.
So **one stated range for all races**, not per-race priors.

**Pace gap (approved as a stated assumption):** fresh-tyre race-pace gap of **0.10 s/lap per
compound step** (softer faster), **range 0.0 to 0.4**, the same for hard→medium and
medium→soft. The training data put hard vs medium at +0.05s (95% -0.09 to +0.22) under equal
wear; the soft estimate is confounded and not used.

**Wear by compound (a judgment call, labelled as one in every answer):** with equal wear and
a faster soft, the softest tyre always wins, so wear has to differ. The fitted Phase 1 curve
is anchored at medium: hard wear = fitted / m, soft wear = fitted × m, with **central m = 1.2,
range 1.0 to 1.5**. m = 1.0 is shown only as a limiting case, not as a plausible answer.

**No double counting:** a driver's offset is estimated from laps before the cut, on whatever
compound they ran. The pace gap enters relative to that compound: a driver who ran mediums
before the cut and then fits softs gets the medium→soft gap. A driver who ran softs gets none
for staying on softs. The same goes for the wear multiplier.

**In every strategy answer:** run at the low, central and high gap and m (on the same random
draws), and state whether the best strategy changes: "robust to compound assumptions", or
"depends on the compound assumptions: best is X if the gap is below g, Y above".

**In-race gap update:** estimated from laps before the cut across cars on different
compounds, shrunk to the prior. Validated LORO on training races (stop-step metric for stops
after the cut) and dropped if it doesn't beat the prior alone by the Phase 1 rule (more than
2 SE, at least 60% of races).

## 7. The late in-race weakness

On the test set, late-race within-stint degradation was predicted better by a fixed fuel
slope (6 of 8 races, t-interval including zero, mostly Mexico City, Abu Dhabi and Singapore).
That's a likely weakness, not a proven one.

- **Sensitivity first:** for each strategy question, rerun with the wear slope scaled by 0.75
  and 1.25, and with the fuel-only curve swapped in (same random draws). Report whether the
  best strategy changes. If strategy choices rarely change, the weakness is noted and left.
- **Any fix is chosen on training races only** (LORO), using late in-race degradation and stop
  step. Candidates, in order: no change; a fuel/evolution trend with curvature in race fraction;
  a track-level fuel term pooled like the race slopes. One time-boxed attempt with the rule
  fixed beforehand. The test races are not used to choose or confirm it.
- **If a fix is ever adopted, the Phase 1 test score no longer describes the simulator's tyre
  model.** This is stated wherever that score is quoted.

## 8. Fuel and stop rules

- **One fuel value throughout:** the tyre model's fitted fuel/evolution trend (3.74s per race
  on all 35 training races; each fold's own value in LORO). The fixed 3.0s survives only
  inside the Phase 1 stop-step metric, for comparability with logged results.
- **No hard-coded stop bonus.** About half of the Phase 1 step bias came from the metric's fuel
  constant. Any remaining new-tyre effect has to come from the tyre model or not at all.
- Pit loss is a component (section 2), not a constant and not the actual pit loss.

## 9. Out of scope for v1

- Pre-race forecasts (section 1).
- Wet and mixed races; rain during a race; intermediate/wet tyres.
- Red-flag restarts and free tyre changes under them: a red flag after the cut ends the replay,
  which is scored up to the flag.
- Lap 1 and the start.
- Reactive opponents, team orders and team strategy games: rivals follow actual stops
  (hindsight) or the one stop rule (forecast).
- Tyre set availability (sets left per compound). v1 assumes any dry compound can be fitted,
  stated with each answer.
- Mechanical vs incident retirements and SCs caused by retirements.
- Practice-session data, qualifying simulation, car setup, DRS trains beyond the pass model,
  driver errors beyond lap noise, penalties.
- RL, live data, the Streamlit dashboard (Phase 3).

## 10. Main risks

1. **Counterfactuals are unverifiable.** Only actual strategies are observed. The undercut
   natural experiments and calibration are the best available checks. Every answer carries
   its P(A beats B) and the compound-assumption sensitivity.
2. **Traffic may dominate strategy outcomes** and is the hardest component. Stage A2 must pass
   before Monte Carlo; the pass model is kept simple and pooled.
3. **SC timing drives most strategy variance**, and per-track SC rates rest on 1-2 races. A
   pooled rate with shrunk track effects, with calibration checked separately.
4. **Hindsight answers lean on the actual SC timeline.** They answer "given what happened",
   which is the point for "was lap 22 optimal?", but they aren't forecasts. Each answer is
   labelled with its mode.
5. **Compound gaps and wear ratios aren't identified** by the data. Stated ranges and a
   robustness label in every answer (section 6).
6. **A small holdout:** at most about 20 dry 2025 races after the audit, so intervals will be wide.
   Use t-intervals; a percentile bootstrap over races is too narrow at this size.
7. **2025 differs from 2023-24** (C6, rule changes, car changes): new races at known tracks
   again, a year later. Track priors may be stale.
8. **The stop rule is crude** and will misplace some stops; forecast-mode calibration will show
   how much that costs.
9. **Overscoping.** Stage A ships alone first; nothing from section 9 enters v1.
