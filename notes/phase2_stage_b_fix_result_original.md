# Phase 2 stage B fix: offset shrinkage and race-level pit loss

31 dry training races, cuts at 25% and 50%, 1000 runs per race and cut, everything fitted without the replayed race. Rules in notes/decisions.md (2026-12-23) and notes/phase2_stage_b.md, fixed before running. With every random component off, the simulator reproduced the A2 fix replay on all 62 race-cuts (to 1e-9 s, asserted in the run).

## Fix component checks (leave one race out, before scoring)

| Check | N | 50% | 80% | 95% | Rule | Result |
|---|---|---|---|---|---|---|
| Pace: driver effect d (shrunk) | 1155 | 0.558 | 0.825 | 0.944 | ±8/±6/±4 | pass |
| Pit loss (race + stop draws) | 858 | 0.529 | 0.817 | 0.965 | ±8/±6/±4 | pass |
| Pit loss (first version) | 858 | 0.350 | 0.684 | 0.928 | ±8/±6/±4 | FAIL (flagged) |

- **Shrinkage, 25% cut:** SD of pre-cut offsets 0.634s, mean v_pre 0.0556, so between-driver variance s² 0.3465 (per fold 0.3257-0.3559); λ median 0.87 (range 0.76-0.92). Post-cut shift d regressed on the centred pre-cut offset: slope -0.161, against -0.146 expected from estimation error alone. Held-out MSE change from shrinking: -0.0110 (SE 0.0053), better in 21/31 races. Refitted τ around the shrunk mean: 0.253s (folds 0.228-0.257).
- **Shrinkage, 50% cut:** SD of pre-cut offsets 0.617s, mean v_pre 0.0273, so between-driver variance s² 0.3534 (per fold 0.3393-0.3612); λ median 0.93 (range 0.88-0.97). Post-cut shift d regressed on the centred pre-cut offset: slope -0.092, against -0.075 expected from estimation error alone. Held-out MSE change from shrinking: -0.0033 (SE 0.0027), better in 18/31 races. Refitted τ around the shrunk mean: 0.228s (folds 0.211-0.232).
- **Race-level pit loss:** errors in each race's median green-stop loss against the fold's track median, 31 races: SD 2.56s, mean +0.45s. Stop residuals centred within each race: SD 7.09s.

## Passing gate (pass counts only, decided before scoring)

- (a) actual episodes: expected 612 vs actual 904 (-32.4%; limit ±15%).
- (b) full simulated races: mean 992 passes per set of 62 race-cuts vs 1054 actual after the cut (-5.8%; limit ±15%); randomised-PIT 80% coverage of per-race-cut counts 0.613 (limit 0.70-0.90).
- Correction (2026-12-23): (a) is biased low, because an episode ends when a pass happens; even an exact pass model would score about 0.73 of the unbiased Σp (842 vs 904 actual, -7%). The gate still fails on (b)'s count coverage, so the decision doesn't change.
- **Gate: FAIL.** Scored run uses the deterministic cumulative rule (flagged).

Retirements in the scored run: mean 64.6 per set of race-cuts vs 59 actual.

## Rule 1: coverage (pooled over cars, races and cuts)

1145 car-cuts for positions, 799 lead-lap car-cuts for gaps. Margins ±8/±6/±4 points.

| Check | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| Positions (randomised PIT) | 0.534 | 0.822 | 0.969 | pass |
| Finish gaps (intervals) | 0.574 | 0.832 | 0.946 | pass |
| Positions, raw intervals (info only) | 0.694 | 0.890 | 1.000 | - |

## Rule 2: scores (per race, mean of the two cuts; lower is better)

| index | Positions (RPS) | Finish gaps (CRPS, s) |
|---|---|---|
| Sim | 0.0687 | 9.1109 |
| A2 | 0.0985 | 12.4524 |
| A2 + past errors | 0.0748 | 9.5884 |
| Diff vs A2 | -0.0298 | -3.3415 |
| SE vs A2 | 0.0037 | 0.4920 |
| Better than A2 | 30/31 | 31/31 |
| (a) | pass | pass |
| Diff vs A2+err | -0.0061 | -0.4775 |
| SE vs A2+err | 0.0020 | 0.3145 |
| 95% upper | -0.0021 | 0.1648 |
| 5% of baseline | 0.0037 | 0.4794 |
| Better than A2+err | 22/31 | 17/31 |
| (b) | pass | pass |

**Stage B: PASS.**

## PIT histograms

![PIT histograms](figures/phase2_stage_b_fix_pit.png)

Counts per decile (flat = calibrated; a U shape means intervals too narrow, a hump too wide):

| PIT bin | Positions | Finish gaps |
|---|---|---|
| 0.0-0.1 | 80 | 92 |
| 0.1-0.2 | 99 | 93 |
| 0.2-0.3 | 116 | 110 |
| 0.3-0.4 | 119 | 109 |
| 0.4-0.5 | 139 | 103 |
| 0.5-0.6 | 129 | 80 |
| 0.6-0.7 | 118 | 68 |
| 0.7-0.8 | 105 | 53 |
| 0.8-0.9 | 116 | 49 |
| 0.9-1.0 | 124 | 42 |

By cut:

| Cut | Pos PIT 50% | Pos PIT 80% | Pos PIT 95% | Gap 50% | Gap 80% | Gap 95% | RPS | CRPS |
|---|---|---|---|---|---|---|---|---|
| 0.250 | 0.562 | 0.844 | 0.979 | 0.589 | 0.855 | 0.953 | 0.0769 | 9.79 |
| 0.500 | 0.506 | 0.799 | 0.959 | 0.560 | 0.809 | 0.940 | 0.0604 | 7.27 |

## Where simulated gaps sit against A2 (explanation only)

- A2's own gap errors are centred: median +0.30s (mean +2.43s), over-predicted for 51% of cars.
- The simulation moves gaps up: simulated median gap minus A2 gap, median +1.07s (mean +1.56s), positive for 62% of cars. Mean gap PIT 0.426 (0.5 = centred); 63% of actual gaps fall below the simulated median.
- Each run measures gaps to its own first finisher, the car that got luckiest in that run: A2's leader is that car in 58% of runs (median over race-cuts). Random pace measured against the luckiest finisher pushes simulated gaps up.
- The A2-plus-past-errors baseline takes A2's errors as they are, so it carries no such shift.

Gap shift by component in the first stage B version (each on alone, all 31 races, 1,000 runs, the scored seeds; sim gap minus A2 gap). It comes from the pace shift and lap noise, not from slow stops:

| Component | MeanShift | MedianShift | ShareUp | Cars |
|---|---|---|---|---|
| all | 5.628 | 3.905 | 0.851 | 799 |
| noise | 1.683 | 1.189 | 0.741 | 799 |
| shift | 4.340 | 2.837 | 0.846 | 799 |
| slope | 0.097 | 0.000 | 0.442 | 799 |
| pit | 0.498 | 0.000 | 0.334 | 799 |
| retire | -0.622 | 0.000 | 0.000 | 799 |

## Worst races (by finish-gap CRPS)

| index | RaceId | Track | RPS | PosPIT_out80 | CRPS | CRPS_A2 | GapOut80 |
|---|---|---|---|---|---|---|---|
| 0 | 202301 | Bahrain | 0.083 | 0.263 | 29.206 | 43.470 | 0.818 |
| 1 | 202408 | Monaco | 0.046 | 0.094 | 27.699 | 30.315 | 0.429 |
| 2 | 202413 | Hungarian | 0.054 | 0.077 | 18.558 | 25.070 | 0.409 |
| 3 | 202315 | Singapore | 0.155 | 0.389 | 13.971 | 22.867 | 0.333 |
| 4 | 202411 | Austrian | 0.102 | 0.175 | 11.017 | 13.992 | 0.292 |
| 5 | 202309 | Austrian | 0.071 | 0.211 | 10.314 | 12.689 | 0.273 |
| 6 | 202403 | Australian | 0.079 | 0.200 | 9.596 | 14.434 | 0.167 |
| 7 | 202317 | Qatar | 0.086 | 0.194 | 9.460 | 15.547 | 0.231 |

- 202301: outside the 95% gap interval: GAS (cut 25%: actual 73.8s, A2 170.3s, sim SD 26.3s), TSU (cut 25%: actual 90.9s, A2 169.6s, sim SD 27.8s), STR (cut 25%: actual 54.5s, A2 130.3s, sim SD 26.1s), BOT (cut 25%: actual 72.6s, A2 145.3s, sim SD 25.8s)
- 202408: outside the 95% gap interval: HAM (cut 25%: actual 14.9s, A2 102.4s, sim SD 23.2s), VER (cut 25%: actual 13.9s, A2 90.9s, sim SD 23.9s), HAM (cut 50%: actual 14.9s, A2 80.6s, sim SD 15.3s), VER (cut 50%: actual 13.9s, A2 74.3s, sim SD 15.1s)
- 202413: outside the 95% gap interval: PER (cut 25%: actual 39.8s, A2 122.1s, sim SD 25.8s), RUS (cut 25%: actual 42.4s, A2 114.2s, sim SD 26.6s), ALO (cut 25%: actual 82.5s, A2 138.2s, sim SD 23.7s), RUS (cut 50%: actual 42.4s, A2 89.8s, sim SD 17.1s)
- 202315: outside the 95% gap interval: ALO (cut 25%: actual 87.6s, A2 30.1s, sim SD 20.8s), HUL (cut 25%: actual 86.2s, A2 28.8s, sim SD 18.1s), ZHO (cut 25%: actual 83.6s, A2 31.5s, sim SD 17.2s), ALO (cut 50%: actual 87.6s, A2 37.4s, sim SD 14.7s)
- 202411: outside the 95% gap interval: none
