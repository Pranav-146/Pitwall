# Phase 2 stage C proposal: comparing strategies (first version)

Written 2026-12-23, after the stage B fix passed. Proposal only, no stage C code. Training
races only, no 2025 data, no test races for any choice.

**Base:** the stage B fix in hindsight mode:
- the A2 fix replay plus lap noise, a shrunk driver pace shift, race slope, race-level and
  per-stop pit loss, and retirements;
- deterministic cumulative passing.

**Measured coverage on training races**, shown next to every range:
- positions 53/82/97% (nominal 50/80/95);
- finish gaps 57/83/95%;
- simulated gaps still sit a median 1.1s above A2's.

## 1. What the first version changes

- **One driver's stop lap, nothing else.**
  - Same number of stops, same compounds and tyre sets. The new stint starts at the tyre age
    the actual set had when fitted.
  - Every other car keeps its actual stops, and the actual SC/VSC/red timeline stays
    (hindsight mode).
- **Options:** moving one stop to each lap within ±8 laps of the actual one, as long as:
  - every stint keeps at least 3 laps;
  - no stint is longer than the longest stint seen on that compound at that track in
    training (no extrapolating the tyre curve);
  - the stop doesn't pass the car's next stop;
  - neither the in-lap nor the out-lap falls in a red flag.
- **The cut** is the lap before the earliest option, so every option starts from the same
  known state. Only information up to that lap is used, apart from the hindsight timeline
  and the other cars' actual stops.
- Other cars don't react to the change. That is a stated limitation, not modelled.

## 2. Same random draws for every option

Every option of a comparison uses the same 1,000 runs with the same draws, so differences come
from the strategy, not from luck:
- each car's pace shift and the race slope shift;
- retirement draws;
- the race-level pit error;
- each stop's own residual, attached to the stop (first stop, second stop), not to its lap;
- lap noise.

Lap noise needs one change. Stage B draws it per stint, so moving a stop would change the
draws. In stage C each car's noise is drawn once per run as one sequence by lap number and
used by every option. Before any comparison is scored, the stage B coverage of the scored
run (positions and gaps, same races and seeds) is re-run with this noise. It must stay
within the stage B margins. If it doesn't, stage C stops there.

**Reported for options A and B, for the driver whose stop moves:**
- the finish-time difference B − A per run: mean, median and the central 80% range;
- finishing position under each option;
- P(B beats A): the share of runs in which B finishes ahead of A's finishing position, or
  level on position and earlier.

Retirements are the same draw in both options. Runs where the driver retires are dropped
from the time difference, kept in the position comparison, and their share is reported.

## 3. "Was lap 22 optimal?"

- Compare the actual stop (lap 22) with every feasible option in the ±8-lap window. Results
  are relative to lap 22: mean time gain, 80% range and P(option beats lap 22).
- **A lap is clearly better than lap 22** if it beats lap 22 in at least 80% of runs, with
  a mean gain of at least 1.0s.
- The answer is one of:
  - **"Lap 22 was among the best":** no lap is clearly better.
  - **"Lap X would have been better":** lap X is clearly better, and the verdict holds in
    every sensitivity setting (section 4).
  - **"No clear best":** there is no robust verdict. Either the laps within 1.0s of the best
    mean span more than 3 laps, or a sensitivity setting changes the verdict.
- The thresholds (80%, 1.0s, 3 laps) are fixed before the first run. With 1,000 shared runs
  the Monte Carlo error on P is about ±1.3 points. Most of the uncertainty that matters is in
  the model itself, hence section 4.
- Every answer is "in hindsight, given the safety cars that actually happened". It is not
  what was knowable at the time; that needs forecast mode, a later step.

## 4. Sensitivity

The comparison is rerun with each of these changed on its own, using the same draws. The
verdict counts only if it survives all of them.

| Assumption | Base | Settings |
|---|---|---|
| Race wear slope | in-race estimate (shrunk) | ± 1 SD of the race-slope spread (0.027 at 25%, 0.022 at 50% s/lap per lap) |
| Pit loss | track median + draws | ± 2.6s on every stop (the race-level SD) |
| Compound wear | one curve for all compounds (Phase 1 final model) | softer compound of the pair wears 1.0×, 1.2× or 1.5× as fast (plan range) |
| Compound pace gap | none | 0.0, 0.1 or 0.4 s/lap between adjacent C-numbers (plan range) |

The compound settings matter even though the compounds don't change: moving a stop changes
how many laps each compound runs. The Phase 1 model doesn't separate compounds, so these
settings are the only compound assumptions in stage C.

## 5. Undercut check (on training races, before any strategy answer is shown)

- **Cases:** real undercut attempts, as defined in the Phase 2 plan (296 pairs in 29 dry
  training races, 61.5% successful).
  - Car A is within 3s behind car B at the start of A's in-lap, and stops 1-10 laps before
    B.
  - Both stops are under green.
  - Success means A is ahead two laps after B's stop.
- **Simulator:** cut at the start of A's in-lap, hindsight mode with both cars' actual
  stops. The prediction is P(A ahead of B) two laps after B's stop, over 1,000 runs. Folds
  leave the race out.
- **Baselines** (both leave one race out):
  - (1) the base rate: share of successful undercuts in the other races (about 62%);
  - (2) a gap-only logistic regression on the gap to B before A's stop.
- **Scored:** Brier score per race, averaged over the race's pairs.
  - **Pass:**
    - beats the base rate by more than 2 SE (paired by race), better in at least 60% of
      races;
    - no worse than the gap-only model (95% upper bound of the difference below +5% of that
      model's score);
    - calibration in 5 probability bins is shown, as information.
  - **If it fails:** no undercut or track-position answers. Stop-lap answers for a driver
    running in clear air (no car within 3s ahead or behind across the stop window) are still
    allowed, flagged.
- Qatar 2023 (18-lap stint limit) is excluded, as the plan decided for all strategy
  evaluation.

## 6. Answers the simulator shouldn't give (from what's been found so far)

- **Whether a car would have got past another**, or anything that depends on it. Passing is
  deterministic. Its total is close (−6% in full races), but per-race counts are poorly
  calibrated (80% coverage 0.61). Undercut answers also wait for section 5.
- **Compound choice.** The tyre model doesn't separate compounds; the first version keeps
  them fixed.
- **What was knowable at the time.** Hindsight only: the real safety cars are given. A stop
  "made good" by a safety car isn't credited to the strategy.
- **Close calls:** differences under 1s, or P between 0.2 and 0.8. These are reported as
  "no clear best", not as a recommendation.
- **Stints longer than seen in training, wet races, laps after a red flag.**
- **Races where the base replay is far off**, flagged on the answer:
  - Bahrain 2023, Monaco 2024, Hungary 2024 and Singapore 2023 have gap errors of 20-40s
    even with the ranges. These are traffic-bound or incident-heavy races.
  - The race slope's spread check was too wide (flagged in stage B), so slope sensitivity
    is reported, not trusted on its own.
- **Opponents' reactions.** Other cars keep their actual stops.
- **Monza 2023.** Seven cars have no finish time in the table (a known data quirk), so
  answers for that race are flagged until the lap counts are corrected.
