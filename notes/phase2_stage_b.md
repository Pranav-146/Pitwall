# Phase 2 stage B: Monte Carlo, hindsight mode

First written 2026-12-23 after the A2 fix passed. Revised the same day with Pranav's seven
changes; this version is the one built. Training races only, no 2025 data, no test races for
any choice. Forecast mode (simulated SC/VSC and a stop rule) is a later step with its own
approval and is not part of this stage.

**Base:** the A2 fix, deterministic: fixed tyre model (wear non-decreasing in age),
traffic-costed driver offsets, cumulative pass rule with holding, time-based VSC, SC
bunching, pit loss by track. Stage B adds randomness around it in hindsight mode (actual
stops, compounds, tyre ages and SC/VSC/red timeline) and checks whether the predicted
ranges are calibrated.

Every component is fitted leave-one-race-out (LORO) on the 31 dry training races: a
replayed race only sees components fitted without it. 1,000 runs per race and cut, fixed
seeds, all runs simulated at once with arrays. With every random component switched off the
simulator must give exactly the A2 fix replay (tested).

## 1. Random components

The variance is split so nothing is counted twice: lap noise holds no pace shift, the driver
pace shift holds no lap noise and no race-wide slope, and the race slope is fitted on its
own.

### Lap noise
- **Pool:** usable laps of the other races. Residual = lap time − (tyre curve + that race's
  full-race wear slope × tyre age) − fitted traffic cost for its gap to the car ahead. Then
  centred by race-lap (shared track evolution; it moves every car together and doesn't
  change gaps) and by driver-race (so it holds no pace shift). Laid end to end in race,
  driver, stint and lap order.
- **Draw:** for each stint of a car after the cut, one window of consecutive pool values of
  the stint's length, from a random start. Within-stint serial correlation and heavy tails
  come with it. Added on green and VSC laps; not on in-laps, out-laps, SC or restart laps.
- **Check (held-out race, residuals built the same way):** coverage of the pool's central
  50/80/95% intervals for single laps, and of the simulated stint-mean intervals for
  stints with at least 5 usable laps.

### Driver pace shift at the cut
- One shift per car per run, normal, held for the rest of the race.
- **Measured** per training race-cut on usable laps after the cut (up to the lap before any
  red flag): e = lap time − traffic cost − the A2 green-lap prediction. Regress e on a
  driver effect plus one shared tyre-age slope; the driver effects, centred across the
  race-cut's drivers (at least 5 post-cut laps), are d. The centring removes the race-cut's
  shared shift, and the shared slope keeps the race slope out of d. Each race-cut's d uses
  the model, costs and noise pool fitted without that race.
- **Split:** E[d²] = (1 − 1/k)(τ² + v_pre) + w_post, with k drivers in the race-cut.
  - w_post is the post-cut lap noise in d: simulated from the noise pool on the driver's
    actual post-cut laps, through the same regression.
  - v_pre is the pre-cut estimation error of the offset: the variance of the noise-pool
    mean over the driver's actual pre-cut usable laps, drawn by stint. That allows for
    serial correlation.
  - τ² (by cut, from the other races) = mean of (d² − w_post)/(1 − 1/k) − v_pre, floored at 0.
- **Shift variance per car:** τ² + v_pre for that car.
- **σ²/n checked:** v_pre is compared with σ²_lap / n (the iid assumption); the ratio is
  reported. The n-dependence is checked by n terciles: (d² − w_post)/(1 − 1/k) against
  τ² + v_pre in each tercile.

### Race wear slope
- One slope shift δ per run, shared by all cars: δ × tyre age added to the wear before the
  non-decreasing constraint, then the constraint is applied again.
- **Measured:** the shared slope from the same post-cut regression, δ̂ per race-cut.
- **Split:** σ_δ² (by cut, other races) = mean δ̂² − the variance of δ̂ from noise alone
  (simulated through the same regression), floored at 0.

### Combined pace check
On held-out race-cuts, the full simulated post-cut pace (shift + δ × age + lap noise) goes
through the same regression. Coverage is checked for the actual d (cars) and δ̂ (race-cuts)
at 50/80/95%.

### Pit loss
- **Draw:** each stop's loss = track median (green stops, other races; pooled if the track
  is new) + a residual drawn from the other races' green-stop residuals around their track
  medians, slow stops included. A VSC in-lap still reduces the loss.
- **Check:** coverage of the held-out race's green stop losses at 50/80/95%.

### Passing
- **Draw:** on a green lap, a car within 1s of the car ahead (neither pitting, no VSC on
  its lap) passes with probability p from the pass model. p uses expected pace with no lap
  noise: the deterministic lap times plus that run's pace shift and slope shift. As in A2,
  p = 0 without an expected pace advantage.
- **No pass, no overtake:** a car that starts the lap within the window and draws no pass
  ends the lap behind that car (held at the A2 minimum gap), whatever its lap noise. A car
  more than 1s behind at the start of a lap is not held. This is the A2 rule; a pass from
  more than 1s back in one lap needs a gain of over a second.
- **The known gap:** summed over held-out following laps, p is about 842 for cars with an
  expected advantage against 904 real passes. 88 of those passes had no expected
  advantage, so p = 0 can't produce them. Random passing should therefore under-count
  passes made from behind a car that wasn't expected to be slower.
- **Check:**
  - (a) On the actual held-out following episodes: expected passes Σ over episodes of
    1 − Π(1 − p), against actual. *Corrected after the run: this is biased low, since
    episodes end when a pass happens (612 is 0.73 of the unbiased Σp = 842 on the same
    laps). The right totals are Σp (842 vs 904, −7%) and the full simulated race (b). The
    gate still fails on (b)'s count coverage (0.613), so the decision doesn't change.*
  - (b) In the full simulated race: passes per run against actual passes after the cut
    (same definition: within 1s at the start of a green lap, ahead at the start of the
    next).
  - **Pass:** total within ±15% of actual in both (a) and (b), and randomised-PIT 80%
    coverage of per-race-cut counts in (b) within ±10 points.
  - **If it fails:** the scored run uses the deterministic cumulative rule, flagged.

### Retirements
- **Draw:** a pooled hazard per car-lap from lap 2 on (other races). Statuses other than
  Finished, Lapped, Disqualified, Did not start and Withdrew count as retirements. No cause
  split, no link to the SC timeline. A retired car leaves the race.
- **Check:** per race-cut simulated vs actual retirements after the cut. Totals and
  randomised-PIT 80% coverage, within ±10 points.

Each component that fails its check is flagged next to every result that uses it. Except
for passing, no component is swapped out because of its check.

## 2. Scoring and calibration rules (fixed before the first stage B run)

### Scored cars
- **Positions:** every car running at the cut, in both the simulation and the real result.
  - Real order: classified finishers in Jolpica order, then retirements in Jolpica order
    (by laps completed).
  - Simulation: finishers by finish time, then retirements, later retirement first.
  - Not conditioned on the car finishing.
  - Disqualified cars are left out (their classified place is administrative).
  - With a red flag after the cut, the order is at the start of the red-flag lap. Cars
    already out go at the back, later retirement first.
- **Finish gaps:** lead-lap finishers only, gap to the first of them. In the simulation, gaps
  come from the runs in which the car finishes, measured to the first of the actual
  lead-lap finishers still running in that run. **Limitation:** this conditions on
  finishing, and cars that finished laps down aren't scored on gap.

### Rule 1: coverage
- **Positions:**
  - Randomised PIT: F(y − 1) + U × (F(y) − F(y − 1)), with F the car's simulated position
    distribution.
  - Coverage at 50/80/95% is the share of PIT values in the central 50/80/95%, within ±8,
    ±6 and ±4 points.
  - Raw interval coverage is shown as information only: integer positions push it up
    (about 69% for a perfect 50% interval).
- **Finish gaps:** the share of actual gaps inside the simulated central 50/80/95%
  intervals, same margins.
- Pooled over cars, races and both cuts.

### Rule 2: scores
CRPS for finish gaps, RPS for positions (over positions 1..K, divided by K − 1). Both are
averaged per race-cut, then per race over the two cuts.
- **(a) Beats the deterministic A2 prediction** (a point at its position and gap): mean
  difference below −2 SE, paired by race, and better in at least 60% of races (19/31).
- **(b) No worse than A2 plus its own past errors:**
  - Baseline: the A2 prediction plus an error drawn from A2's LORO errors on the other
    races at the same cut (positions clipped to 1..K).
  - Condition: the upper end of the 95% t-interval (30 df) for the mean difference
    (simulator − baseline), paired by race, is below +5% of the baseline's mean score.
  - Being better is reported but not required.
- **Why (b) replaces the proposed rule:** the first proposal required beating A2 plus past
  errors by more than 2 SE. That baseline is calibrated by construction on the same races,
  so the simulator can't be expected to beat it clearly. Its value is producing calibrated
  ranges from components that work for any strategy, which the error baseline can't do.
  So it must be no worse than that baseline, within 5%, and clearly better than a point
  prediction.

**PASS** = Rule 1 for positions and gaps at all three levels, and Rule 2 (a) and (b) for both
scores.

### Reported with the scored run
- PIT histograms;
- the component checks;
- simulated vs actual pass and retirement counts;
- the worst races;
- which component adds the most spread: the mean predictive SD of position and finish gap
  with each component on alone, and with all on.

### Outcome (2026-12-23)
- The first version failed one condition: finish-gap CRPS against A2 plus past errors.
  Simulated gaps sat a median 3.9s above A2. Turned on alone, the driver pace shift (+2.8s)
  and lap noise (+1.2s) caused it, not pit loss (0.0s).
- Pranav replaced the τ multiplier with a different single fix:
  - shrink each pre-cut offset towards the field mean (λ = s²/(s² + v_pre)), with τ²
    refitted;
  - a race-level pit-loss draw plus stop residuals centred within races.
- Both component checks passed. Scored once: **PASS** (gap CRPS 9.11 vs 9.59s). It is the
  hindsight simulator. Details in RESULTS.md and `notes/phase2_stage_b_fix_result.md`.

### If it fails (as first proposed; superseded by the outcome above)
- The fix is not run until it's approved.
- The one allowed fix attempt: a single multiplier on τ, fitted without the held-out race
  (for each race, the multiplier that puts the other races' 80% finish-gap coverage on
  target), then scored once on all the rules.
- If it still fails, the version closest to nominal coverage is kept, and every interval is
  shown with its measured coverage (e.g. "80% interval, 71% coverage on training races").

## 3. Later step, not in this stage: forecast mode

Needs its own plan and approval. Notes for when it's planned:
- When fitting k (the pit-early window under a simulated SC/VSC), red-flag stops are left
  out: the free tyre change under a red isn't a decision to pit under a safety car.
- Races with a red flag:
  - The replay ends at the lap before the red, as in hindsight mode.
  - The red-flag hazard is not simulated, so forecast mode understates disruption in races
    where a red is likely, and says so.
  - Forecast-mode scores are reported with and without red-flag races.
- Qatar 2023 is excluded (18-lap stint limit).

## 4. Out of scope for stage B

- Forecast mode (section 3) and stage C (alternative strategies).
- Reactive opponents, team orders, tyre set availability, cause-specific retirements,
  weather.
- The 75%-distance gap as a calibration target.
- A separate traffic-delay model (dropped: if random passing fails, the deterministic
  cumulative rule stays, flagged).
