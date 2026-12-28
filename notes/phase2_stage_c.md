# Phase 2 stage C: comparing stop laps (rules, revised)

Written 2026-12-23, revised the same day before any stage C scored run. Training races only,
no 2025 data, no test races for any choice. No forecast mode, no stop-count or compound
changes. Code: `src/pitwall/strategy.py`, `scripts/phase2_stage_c.py`.

**Base:** the stage B fix in hindsight mode, on the corrected training table (lap-count
correction, 2026-12-23):
- the A2 fix replay plus lap noise, a shrunk driver pace shift, race slope, race-level and
  per-stop pit loss, and retirements;
- deterministic cumulative passing.

**Measured coverage on training races**, shown next to every range:
- positions 54/83/97% (nominal 50/80/95);
- finish gaps 58/83/94%.
- Stage B counted as a FAIL on the corrected table (50% gap coverage 0.581, limit 0.58). It's
  kept under the rule fixed before scoring, because both component checks pass.

Monza 2023 is treated like any other race. Seven of its cars have restored final laps (lap 50
and 51 times from Jolpica). Those laps are never used for fitting or lap scoring; they only
give those cars a finish time.

## 1. What changes

- **One driver's stop lap, nothing else.** Same number of stops, same compounds and tyre sets.
  The new set is fitted at the age the actual set had on its out-lap.
  - Every other car keeps its actual stops. The actual SC/VSC/red timeline stays
    (hindsight mode).
  - Other cars don't react. That's a stated limitation, not modelled.
- **Options:** the actual in-lap ±8 laps, as long as:
  - both stints keep at least 3 laps;
  - neither stint is longer than the longest stint seen on that compound at that track in
    the dry training races (no extrapolating the tyre curve);
  - the stop stays between the car's previous and next stops;
  - neither the in-lap nor the out-lap is red, and the out-lap is before the replay's last
    lap.
- **The cut** is the lap of the earliest option (state known up to the end of the lap
  before), with two changes:
  - it's moved up to the lowest checked cut (25%), and options before it are dropped;
  - it's moved down to the highest checked cut (50%) for late stops. Those then have more than
    8 simulated laps before the real stop, and each answer says the traffic before the stop
    is simulated too (131 of the 586 stops).
  - Stops before 25% distance get no answer (section 4).
- An option is the actual laps with that car's plan columns rebuilt around the moved stop
  (`strategy.move_stop`). Only `PLAN_COLUMNS` from the cut on change, so the replay's leakage
  guarantee carries over (tested). Keeping the actual lap rebuilds the actual plan exactly,
  and gives the same simulation (tested).

## 2. Same random draws for every option

Every option and every setting of a comparison uses the same 1,000 runs and seed:
- each car's pace-shift draw and the race slope draw;
- retirement draws, by lap;
- the race-level pit error;
- pit residuals attached to a car's 1st, 2nd... stop after the cut, not to the lap;
- lap noise drawn per car as one sequence by lap number from the cut (stage B drew it per
  stint, which would change the draws when a stop moves).

The noise and pit-residual layout is new, so stage B's coverage is rechecked with it (section
3).

**Reported for the driver whose stop moves, for each option against the actual lap:**
- finish-time gain per run (actual minus option, positive = option faster): mean, median and
  the central 80% range;
- P(faster finish time): the share of runs in which the option's finish time is lower (added
  2026-12-23, since there are no track-position answers). The verdict still uses P(beats
  actual) as committed. Each answer says whether the verdict would change with P(faster
  finish time) alone.
- P(option beats actual): the share of runs in which the option finishes ahead on position,
  or level on position and earlier.
- Retirements are the same draw in every option. Runs where the driver retires are dropped
  from the time gain, kept in the position comparison, and their share is reported.

## 3. Compound and wear assumptions (plan sections 6 and 7)

These apply to every car, not only the driver whose stop moves.

- **Base case:**
  - wear ratio m = 1.2, anchored at medium (hard wear = fitted / m, soft = fitted × m);
  - fresh-tyre pace gap 0.10 s/lap per hard/medium/soft step, softer faster (labels as
    raced, not C-numbers).
  - The ratio scales the tyre's wear about its age-0 value, including the in-race slope
    update and the drawn race slope shift, before the monotone constraint.
- **No double counting:** each driver's offset is fitted on laps before the cut against the
  adjusted curve. A driver who ran mediums gets the medium→soft gap on softs; a driver who ran
  softs gets none for staying on softs. The same goes for the wear ratio.
- **Required settings**, each changing one assumption from the base, on the same draws:
  - m = 1.0 (the limiting case) and m = 1.5;
  - gap 0.0 and 0.4 s/lap;
  - wear ×0.75 and ×1.25 on every compound (plan section 7).
- **Fuel-only curve** (tyre wear dropped, the fuel/evolution trend alone; gap 0.1). Reported
  separately; verdicts don't have to survive it.
- The earlier proposal's pit-loss ±2.6s and race-slope ±1 SD settings are dropped. Both are
  already random in every run (race-level pit error, race slope draw), and ×0.75/×1.25
  covers more than ±1 SD of the slope.
- The plan's in-race compound gap update isn't used in this version (prior only).

## 4. Coverage rechecks (before any strategy answer)

**Range narrowed after the rechecks (2026-12-23).** The 65% recheck failed: gap coverage
0.519/0.728/0.889, missing the 80% and 95% limits. It stays reported as a FAIL. Each checked
cut inside 25-50% passes when judged on its own:
- 25%: gaps 0.581/0.843/0.946, positions 0.562/0.831/0.974;
- 37.5%: gaps 0.549/0.828/0.944, positions 0.557/0.814/0.950;
- 50%: gaps 0.558/0.812/0.933, positions 0.534/0.801/0.962.

So answers are limited to cuts at 25-50% distance, by Pranav's decision. There's no late-cut
fix attempt in v1. The step guard needs passes at 25%, 37.5% and 50%; 65% is outside the
range. The text below is the rule as first written, with the range updated.

**Recheck rule (for these rechecks only; set 2026-12-23 after seeing stage B's 0.581):**
- These rechecks ask whether a stage C change made the simulator worse, starting from 0.581.
- 50% gap coverage must be between 0.42 and 0.60.
- Every other coverage limit stays as it was: positions ±8/±6/±4 points at 50/80/95%,
  gaps ±6/±4 at 80/95%.
- Both score rules stay as they were:
  - beats deterministic A2 by more than 2 SE and in at least 60% of races;
  - no worse than A2 plus past errors (95% t upper bound below +5% of its score).
- The 0.60 limit was set after seeing 0.581. It doesn't change the stage B verdict. The 2025
  holdout uses the original 0.42-0.58 limit.
- **If a recheck fails under this rule, stage C stops there and is shown to Pranav.**

**Recheck 1:** stage B's scored run with stage C's simulator.
- Same 31 dry races, cuts 25%/50%, same seeds.
- Stage C draw layout and the base compound settings.
- Scored with stage B's code against the same baselines.

**Recheck 2 (cuts other than 25% and 50%):** the same simulator at two unused cuts, 37.5% and
65%, judged at each cut separately with the rule above.
- **Variances at other cuts:**
  - The driver-pace variance τ² (fitted around the shrunk mean), the between-driver variance
    s² and the race-slope variance are fitted per fold at 25% and 50%.
  - At other cuts they're linear in the cut lap between the two stage B cut laps, and held at
    the nearer one outside.
  - The pre-cut error v_pre is measured for each car at the actual cut from its own laps (as
    in stage B), so it needs no interpolation.
  - Noise pool, pit residuals and retirement hazard don't depend on the cut.
- Baselines: deterministic A2 at the same cut, and A2 plus the other races' A2 errors at that
  cut.
- **Answers are limited to cuts between 25% and 50% distance** (narrowed from 25-65% after
  the 65% recheck failed). Stops before 25% get no answer. Below 25% the variances are held at their 25% values, which is
  unchecked.

## 5. Undercut check (before any strategy answer)

Kept as proposed, with the case definition reproduced exactly.

- **Cases** (plan section C): car A within 3s behind car B at the start of A's in-lap. Here
  "behind" means any car ahead within 3s, not only the car directly ahead.
  - A stops 1-10 laps before B's next stop.
  - The in- and out-laps of both stops are green.
  - Success: A is ahead at the end of B's out-lap, by lap end times.
  - This reproduces the plan's 296 pairs in 29 races, 61.5%, on the original table (283
    pairs, 28 races, 63.6% without Qatar 2023).
  - Corrected table: 295 pairs, 61.7%; without Qatar 2023, 282 pairs in 28 races, 63.8%.
- **Simulator:** cut at the start of A's in-lap, hindsight mode with both cars' actual
  stops, stage C draws, base compound settings, 1,000 runs, folds leaving the race out.
  - The prediction is P(A ahead of B at the end of B's out-lap).
- **Calibrated range:** only pairs whose cut (A's in-lap) lies between 25% and 50% distance
  are scored: 71 pairs in 20 races. A pair's cut is never moved, because the check needs the
  real gap at A's stop.
  - 36 pairs at 50-65% and 175 before 25% are simulated and reported separately, as
    information only.
- **Baselines** (both leave one race out, fitted on the other races' in-range pairs):
  - (1) the base rate;
  - (2) a gap-only logistic regression on A's gap to B at the start of A's in-lap.
- **Scored:** Brier score per race, averaged over the race's scored pairs.
  - **Pass:**
    - beats the base rate by more than 2 SE (paired by race) and in at least 60% of races;
    - no worse than the gap-only model: the 95% t upper bound of the difference is below +5%
      of that model's score;
    - calibration in 5 probability bins is shown, as information.
  - **If it fails:** no undercut or track-position answers. Stop-lap answers are still
    allowed, flagged, for a driver in clear air (45 of the 586 stops): **no car on the same
    lap** within 3s ahead or behind at the start of any lap in the option window.
    - Wording clarified on 2026-12-23, after the undercut result but before any sanity
      result; the definition in the code is unchanged.
    - Cars on another lap aren't checked. 30 of the 45 have one within 3s at the start of a
      lap in the window, and are flagged "lapped traffic nearby, not checked". The simulator
      doesn't model lapped traffic: it compares cars on the same lap number only.
    - The worked examples then come from those stops only.
    - If the check fails, stage C stops before the sanity check, and the result is described
      as "not shown to work on 71 pairs" with the difference, SE and calibration table.
      The rule and the sample don't change.
- Qatar 2023 (18-lap stint limit) is excluded from all of stage C.

## 6. Verdicts: "Was lap X optimal?"

- **Clearly better than the actual lap** (in one setting): beats it in at least 80% of runs,
  with a mean gain of at least 1.0s. Thresholds fixed before the first run. With 1,000 shared
  runs, the Monte Carlo error on P is about ±1.3 points.
- **Checked in this order, so only one applies:**
  - **a. "Lap X would have been better":** the same lap X is clearly better in the base case
    and in every required setting. If several laps qualify, X is the one with the largest base
    mean gain.
  - **b. "The actual lap was among the best":** no lap is clearly better in the base case or
    in any required setting.
  - **c. "No clear best":** everything else. The answer says which settings have a clearly
    better lap, and which one, so it shows which assumption changes the answer.
- **Safety cars:** if lap X's in-lap or out-lap falls under the actual SC or VSC, the answer
  is labelled "better only because of the safety car".
- **Always shown:** the best green-flag option (green in- and out-lap, largest base mean
  gain, the actual lap if none gains), with its gain, P and settings.
- **Fuel-only** results are shown next to every answer, with whether the verdict would
  change. They don't decide it.
- Every answer is "in hindsight, given the safety cars that actually happened". It is not what
  was knowable at the time.

## 7. Sanity check on every eligible stop (before any worked example)

- **Eligible stops:** every stop in the 30 dry training races without Qatar 2023 with:
  - green in- and out-laps;
  - the actual in-lap at or after 25% distance;
  - the car running at the cut;
  - no red flag before the out-lap;
  - the actual stop feasible and at least one other option.
  - **Added 2026-12-28, after seeing the sanity results** (decisions.md): the comparison must
    run to the real finish.
    - No red flag from the cut on, so the replay reaches the official finish.
    - The car was still running at the end, on the lead lap or lapped: it completed the
      official distance, or its last timed lap ended at or after the winner's finish. Decided
      from lap times, not from the result status.
  - Counted before running, without the 2026-12-28 rule: **586 stops in 30 races** (the same 586 with the 25-50% range;
    131 now start from an earlier cut). 218 more green stops are before 25%
    distance and get no answer.
- Each runs through the full simulator (base, the six required settings and fuel-only). Each
  race's fold is fitted without it.
- **Reported:**
  - the best shift (best base-case option minus the actual lap): mean and median;
  - the share of each verdict (a, of which SC-only; b; c);
  - results by compound pair (before → after the stop).
  - For comparison, Pranav's tyre-only check (756 stops, no traffic): median gain 0.4s, mean
    best shift +1.3 laps, 12% with one lap at least 1s better in all seven settings.
- The sanity check runs on all 586 stops either way: it looks for model faults.
- **Also reported:** verdict shares and best shift separately for clear-air stops and the
  rest, and for stops with more than 8 simulated laps before the real stop and the rest.
- **Stop rule:** if more than 25% of all 586 eligible stops get verdict a (SC-only included),
  that's treated as a likely model fault. Stage C stops there, without worked examples.

- **Undercut bias, information only (2026-12-23, after the undercut check):**
  - The simulator understates the undercut. Simulated P minus actual success is −0.134
    (race-clustered SE 0.037) on all 282 pairs, and −0.195 before 25%.
  - On the 71 scored pairs it's −0.004 (SE 0.043).
  - The A-B gap after both stops (zero-randomness run, base compounds, simulated minus actual)
    is +1.45s on the 71 scored pairs (race-clustered SE 0.79, median +0.34s).
  - Not fixed or tuned. Every "a later lap would have been better" answer adds that the
    simulator may understate the benefit of stopping early.
- The sanity report also gives the share of "lap X would have been better" verdicts with X
  later than the actual lap and with X earlier, for all 586 and for the 45 clear-air stops.

## 8. Three worked examples (rule written before the sanity run)

- **From the 45 clear-air stops only**, since the undercut check failed (section 5).
  - **2026-12-28:** 41 of them after the eligibility rule in section 7. Same rule, applied again
    to those 41.
- **One per verdict class (a, b, c):** within each class, the stop with the median base-case
  best gain. For an even count, take the lower middle; break ties by race id, then car
  number.
- If a class is empty, take the next stop above the median from class c, then from class b.
- Each example shows:
  - the option table (lap, mean gain, 80% range, P(beats actual), P(faster finish time); no
    finishing positions, as there are no track-position answers) in the base
    case;
  - the verdict in every setting and in fuel-only;
  - the best green-flag option and any SC label.

## 9. Answers the simulator shouldn't give

- **Whether a car would have got past another**, or anything that depends on it. Passing is
  deterministic, with poorly calibrated per-race counts (80% coverage 0.61). Undercut
  answers also wait for section 5.
- **Compound choice or stop count.** Fixed in this version.
- **What was knowable at the time.** Hindsight only. A stop made good by a safety car is
  labelled as such.
- **Close calls:** anything short of "clearly better" in every required setting is "no clear
  best", not a recommendation.
- **Stops before 25% or cuts after 50% distance**, stints longer than seen in training, wet
  races, laps after a red flag.
- **Races where the base replay is far off**, flagged on the answer:
  - Bahrain 2023, Monaco 2024, Hungary 2024 and Singapore 2023 have gap errors of 20-40s
    even with the ranges. These are traffic-bound or incident-heavy races.
  - The race slope's spread check was too wide (flagged in stage B).
- **Opponents' reactions.** Other cars keep their actual stops.
