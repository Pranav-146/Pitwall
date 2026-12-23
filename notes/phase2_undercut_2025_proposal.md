# Proposal: repeat the undercut check once on the 2025 holdout

Written 2026-12-23, after the training-race undercut check failed. Proposal only: nothing
is run, and no 2025 data is loaded (not even to count pairs).

## Why

On 71 training pairs (cut at 25-50% distance, 20 races) the simulator beat the base rate
clearly. Against the gap-only model it was better on average (Brier −0.049), but the 95%
upper bound (+0.0127) missed the +0.0103 limit. With 20 races, "not shown to work" isn't the
same as "shown not to work". One independent sample can settle it.

## What's frozen

- **The simulator:** the stage C simulator as committed at the time of the 2025 run:
  - the stage B fix components;
  - the stage C draws (lap noise per car by lap, pit residuals by stop number);
  - the base compound settings (m = 1.2, gap 0.10 s/lap per step);
  - 1,000 runs.
- **Components fitted on all training races** (no 2025 race in any fit), with the variances
  at each pair's cut set as in stage C (linear in the cut lap between the 25% and 50% values).
- No change to the code, components or settings after the first look at any 2025 result.
- The 2025 audit and Phase 0 cleaning run as already planned for the holdout. The undercut
  check uses its dry races only.

## The check (identical to training)

- **Cases:**
  - car A within 3s behind car B (any car ahead within 3s) at the start of A's in-lap;
  - A stops 1-10 laps before B's next stop;
  - both stops' in- and out-laps green;
  - success = A ahead at the end of B's out-lap, by lap end times.
- **Scored:** only pairs whose cut (A's in-lap) is at 25-50% distance. A pair's cut is never
  moved. The other pairs are reported as information only.
- **Baselines** fitted on the training pairs (25-50%) only:
  - the base rate;
  - the gap-only logistic regression on A's gap to B.
- **Score:** Brier per race, averaged over the race's scored pairs.
- **Pass:**
  - better than the base rate by more than 2 SE, paired by race, in at least 60% of races;
  - no worse than the gap-only model: 95% t upper bound of the difference below +5% of that
    model's score.
- 2025 races with a stint limit (Qatar 2025, 25 laps per set) or a mandatory two-stop rule
  (Monaco 2025) are excluded, as Qatar 2023 was in training.
- Run once, reported whatever the result.

## What the result means

- **Pass:**
  - It reopens undercut and track-position answers in stage C, from the 25-50% range only,
    for all eligible stops, not only clear-air ones.
  - It doesn't reopen anything outside 25-50%, the passing model, or forecast mode.
  - The training fail stays logged next to the 2025 pass.
- **Another fail:**
  - Undercut and track-position answers stay out of v1.
  - Stop-lap answers stay limited to clear-air stops.
  - The undercut bias logged on training (simulated P below actual success, early stoppers
    put about +1.45s too far behind) becomes the first item for any later version. It isn't
    fixed on the holdout.
- **Small sample:** if fewer than about 15 races have a scored pair, the result is reported
  as underpowered, whatever it is.
  - A pass then reopens answers only with that caveat.
  - A fail counts as a fail.

## Caveat

The 2025 holdout is also the final check for the whole simulator. Running this check uses
the same races, so its result has to be reported alongside the holdout results, not chosen
from them.
