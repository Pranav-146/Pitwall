# Phase 2 stage B proposal: Monte Carlo

Written 2026-12-23, after the A2 fix passed. Proposal only, no stage B code. Training races
only, no 2025 data, no test races for any choice.

**Base:** the A2 fix, deterministic. Fixed tyre model (wear non-decreasing in age),
traffic-costed driver offsets, cumulative pass rule with holding, time-based VSC, SC
bunching, pit loss by track. Stage B adds randomness around it and checks whether the
predicted ranges are calibrated.

Every component below is fitted leave-one-race-out (LORO) on the 31 dry training races: a
replayed race only ever sees components fitted without it. Runs: N = 1,000 per race and cut,
with fixed seeds. Every comparison between strategies or variants uses the same random
draws (common random numbers).

## 1. Random components: how each is fitted and checked

| Component | What is drawn, per run | Fitted from (other races only) | Stand-alone check (LORO) |
|---|---|---|---|
| **Lap noise** | Each car's lap-time residual on each lap. Drawn as blocks: one stint's sequence of residuals from a training driver, rescaled by the replayed driver's pre-cut residual SD (shrunk to the pooled SD), so serial correlation and heavy tails come with it. In-laps, out-laps and SC laps are excluded from the pool. | Out-of-fold residuals of the tyre model with costed offsets on usable laps | Quantiles of simulated vs actual single-lap and stint-mean residuals on held-out races: coverage of the 80% interval within ±6 points |
| **Driver pace at the cut** | One offset shift per car per run, held for the rest of the race (section 2) | Pre-cut vs post-cut pace differences in training races | Coverage of each car's post-cut mean pace |
| **Race wear slope** | One shift of the race's wear slope per run, shared by all cars, then the non-decreasing constraint | Spread of (post-cut fitted race slope − the in-race estimate at the cut) across training race-cuts | Coverage of the race's post-cut slope |
| **Pit loss** | Each stop's loss: track median plus a residual drawn from the pooled residual distribution (slow stops included). Under VSC, the time-based reduction as now. | Green stops around their track medians; 850 green stops on 31 races | Coverage of held-out stops' losses (80% interval within ±6 points) |
| **Passing** | Each lap a car is within 1s of a slower-in-expectation car ahead, a pass with probability p from the pass model (p = 0 without a pace advantage). The deterministic cumulative rule is replaced by draws, so the expected number of passes is the sum of p. | Pass model as in A2 | Per-race simulated vs actual pass counts on the actual following episodes: mean error and 80% interval coverage. The cumulative rule under-predicted (507 vs 904), so this is checked first. |
| **Retirements** | Per car per lap, one pooled hazard (no cause split, no SC link) | Jolpica statuses: retirements after the cut per car-lap | Per-race simulated vs actual retirements: mean and 80% coverage |
| **SC / VSC** (forecast mode only) | Deployments per lap from a pooled hazard × a shrunk track multiplier, SC and VSC separately; durations from the empirical distribution | Race control timelines | Brier score of P(at least one SC after the cut) and of P(at least one VSC), against the pooled rate; simulated vs actual neutralised laps |

A car that retires in a run is dropped from that run's classification.

## 2. Driver pace uncertainty at the cut

Lap noise alone would understate the uncertainty, because a driver's level after the cut is
not their level before it plus independent noise. The offset itself is an estimate, and pace
changes after the cut (management, damage, tyres the model doesn't capture).

- For every training race-cut and driver, take d = (post-cut level from usable laps, costed
  the same way) − (pre-cut costed offset), both against the fold's tyre curve.
- Model the spread as var(d) = τ² + σ² / n, with n the number of usable pre-cut laps: τ is
  the real pace change after the cut, σ²/n the estimation error. Fit τ and σ by least squares
  on the squared d over n bins, LORO.
- Each run draws one shift per car from a t distribution with that variance (degrees of
  freedom fitted on the same d; heavy tails are expected from damage and incidents) and keeps
  it for the whole race.
- The race wear slope gets the same treatment at race level (one draw per run, shared by all
  cars).

## 3. Stops in forecast mode under simulated safety cars

In forecast mode no stop after the cut is taken from the data. Every car follows one rule,
fitted on the other training races:

- At the cut, each car's remaining plan is its number of further stops and planned laps. The
  number of stops is the fewest that finishes without any stint longer than the track's 90th
  percentile stint for that compound. Planned laps split the remaining distance at the
  track's median stint lengths. The next compound is the track's most common one for that
  stint number, with the two-compound rule enforced.
- **Under a simulated SC or VSC:** a car with a planned stop within k laps pits on the first
  neutralised lap, and its later stops are re-planned from there. k is fitted separately for
  SC and VSC, to match the training share of stops that fall under each when one is
  available (229 of 1,117 stops in the dry training races had the in-lap under SC, VSC or red).
- A car whose plan would exceed the 90th-percentile stint can't stay out under a later SC
  either: no stretched stints beyond the training range.
- **Check (LORO, training races, Qatar 2023 excluded):** MAE of predicted vs actual
  green-flag stop laps against a baseline of the track's median stop lap, and the share of
  real stops under SC that the rule also makes. Pass: beats the baseline by more than 2 SE,
  better in at least 60% of races. This is a forecast-mode check only; hindsight mode keeps
  the actual stops.

## 4. Calibration rules (fixed before the first stage B run)

Two modes, always reported separately, never pooled:
- **Hindsight:** actual stops and the actual SC/VSC/red timeline. Randomness from lap noise,
  driver pace, race slope, pit loss, passing and retirements.
- **Forecast:** SC/VSC simulated and the stop rule. Qatar 2023 excluded (18-lap limit).

Scored set: classified finishers running at the cut. Their position distribution is taken
over the runs in which they finish, since the actual car finished.

Pass/fail, per mode, on 31 races (30 in forecast mode) and both cuts:
1. **Coverage:** central 50%, 80% and 95% intervals of each car's finishing position and
   finish gap (lead-lap finishers), pooled over cars and races, within ±8, ±6 and ±4 points
   of nominal. The gap at 75% distance (all running cars) is reported the same way as a
   diagnostic.
2. **Sharpness that counts:** CRPS for finish gaps and the ranked probability score for
   positions beat a baseline distribution (the deterministic A2-fix prediction plus errors
   drawn from its own LORO error distribution on the other races) by more than 2 SE paired by
   race, better in at least 60% of races.
3. **Randomised PIT** for positions, and PIT for gaps, shown as histograms. A uniformity
   statistic is reported with a race-block bootstrap interval; no chi-square over cars, since
   cars in a race aren't independent. Diagnostic only.
4. Component checks in section 1 are reported first. A component that fails its check is
   flagged next to every result that uses it.

**If calibration fails:**
- One logged fix attempt on training races, chosen and written down before it is scored.
  The default fix: one multiplier on the driver-pace spread τ, fitted LORO to put 80% coverage
  of the finish gap on target, then scored once on all the rules. A single factor, not
  per-race tuning.
- If it still fails, the simplest version that is closest to nominal is kept, and every
  interval the simulator shows carries its measured coverage (e.g. "80% interval, 71%
  coverage on training races"). Stage C goes ahead only with that label.
- If intervals are too wide (coverage above nominal plus the margin), the same multiplier
  below 1 is the fix.

## 5. If there's no traffic model (or it fails in stage B)

The A2 fix has a traffic model, but a weak one: its passing under-predicts, and on finish
gap the traffic simulation adds almost nothing over the costed offsets. If stochastic
passing fails its check in stage B, or traffic is dropped, the ranges have to widen in the
direction traffic actually acts, not symmetrically:

- **Measure the missing variance** from the no-traffic replay's LORO errors on training races:
  the finish-gap error of each car against the time it would spend within 1s of a slower car
  in the deterministic replay (a proxy for how much traffic it faces), fitted as a one-sided
  delay distribution (mostly positive: stuck cars lose time).
- **Draw a per-car traffic delay** each run from that conditional distribution, on top of the
  other components. Cars that the replay puts in long trains get wide, right-skewed finish
  ranges; cars in clean air are barely affected.
- **Position ranges** then widen through the delays. Coverage rule 1 applies unchanged.
- Undercut and track-position answers are labelled "no traffic model: track position effects
  are approximate", as decided for stage A.

## 6. Out of scope for stage B

Reactive opponents, team orders, tyre set availability, mechanical vs incident retirements,
weather, red-flag restarts, pre-race forecasts. Stage C (alternative strategies) starts only
after stage B's rules pass or the fallback label applies.
