# Phase 2 stage B fix: offset shrinkage and race-level pit loss

31 dry training races, cuts at 25% and 50%, 1000 runs per race and cut, everything fitted without the replayed race. Rules in notes/decisions.md (2026-12-23) and notes/phase2_stage_b.md, fixed before running. With every random component off, the simulator reproduced the A2 fix replay on all 62 race-cuts (to 1e-9 s, asserted in the run).

## Fix component checks (leave one race out, before scoring)

| Check | N | 50% | 80% | 95% | Rule | Result |
|---|---|---|---|---|---|---|
| Pace: driver effect d (shrunk) | 1155 | 0.565 | 0.826 | 0.944 | ±8/±6/±4 | pass |
| Pit loss (race + stop draws) | 858 | 0.531 | 0.816 | 0.964 | ±8/±6/±4 | pass |
| Pit loss (first version) | 858 | 0.350 | 0.684 | 0.928 | ±8/±6/±4 | FAIL (flagged) |

- **Shrinkage, 25% cut:** SD of pre-cut offsets 0.634s, mean v_pre 0.0557, so between-driver variance s² 0.3464 (per fold 0.3256-0.3558); λ median 0.87 (range 0.76-0.92). Post-cut shift d regressed on the centred pre-cut offset: slope -0.161, against -0.146 expected from estimation error alone. Held-out MSE change from shrinking: -0.0111 (SE 0.0053), better in 21/31 races. Refitted τ around the shrunk mean: 0.252s (folds 0.227-0.256).
- **Shrinkage, 50% cut:** SD of pre-cut offsets 0.617s, mean v_pre 0.0276, so between-driver variance s² 0.3528 (per fold 0.3387-0.3606); λ median 0.93 (range 0.87-0.97). Post-cut shift d regressed on the centred pre-cut offset: slope -0.092, against -0.075 expected from estimation error alone. Held-out MSE change from shrinking: -0.0033 (SE 0.0027), better in 17/31 races. Refitted τ around the shrunk mean: 0.226s (folds 0.209-0.230).
- **Race-level pit loss:** errors in each race's median green-stop loss against the fold's track median, 31 races: SD 2.56s, mean +0.45s. Stop residuals centred within each race: SD 7.09s.

## Passing gate (pass counts only, decided before scoring)

- (a) actual episodes: expected 612 vs actual 904 (-32.4%; limit ±15%).
- (b) full simulated races: mean 992 passes per set of 62 race-cuts vs 1054 actual after the cut (-5.8%; limit ±15%); randomised-PIT 80% coverage of per-race-cut counts 0.613 (limit 0.70-0.90).
- Correction (2026-12-23): (a) is biased low, because an episode ends when a pass happens; even an exact pass model would score about 0.73 of the unbiased Σp (835 vs 897 actual, -7%; this table's own checks). The gate still fails on (b)'s count coverage, so the decision doesn't change.
- The gate was decided once, on the first stage B run on the original table (numbers above); it isn't re-decided.
- **Gate: FAIL.** Scored run uses the deterministic cumulative rule (flagged).

Retirements in the scored run: mean 61.3 per set of race-cuts vs 58 actual.

## Rule 1: coverage (pooled over cars, races and cuts)

1158 car-cuts for positions, 813 lead-lap car-cuts for gaps. Margins ±8/±6/±4 points.

| Check | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| Positions (randomised PIT) | 0.543 | 0.833 | 0.972 | pass |
| Finish gaps (intervals) | 0.581 | 0.834 | 0.943 | FAIL |
| Positions, raw intervals (info only) | 0.693 | 0.889 | 0.998 | - |

## Rule 2: scores (per race, mean of the two cuts; lower is better)

| index | Positions (RPS) | Finish gaps (CRPS, s) |
|---|---|---|
| Sim | 0.0684 | 9.1073 |
| A2 | 0.0981 | 12.5195 |
| A2 + past errors | 0.0744 | 9.6982 |
| Diff vs A2 | -0.0297 | -3.4123 |
| SE vs A2 | 0.0038 | 0.4856 |
| Better than A2 | 30/31 | 31/31 |
| (a) | pass | pass |
| Diff vs A2+err | -0.0060 | -0.5909 |
| SE vs A2+err | 0.0021 | 0.3134 |
| 95% upper | -0.0016 | 0.0491 |
| 5% of baseline | 0.0037 | 0.4849 |
| Better than A2+err | 20/31 | 19/31 |
| (b) | pass | pass |

**Stage B: FAIL.**

## PIT histograms

![PIT histograms](figures/phase2_stage_b_fix_pit.png)

Counts per decile (flat = calibrated; a U shape means intervals too narrow, a hump too wide):

| PIT bin | Positions | Finish gaps |
|---|---|---|
| 0.0-0.1 | 78 | 90 |
| 0.1-0.2 | 99 | 90 |
| 0.2-0.3 | 123 | 106 |
| 0.3-0.4 | 133 | 107 |
| 0.4-0.5 | 115 | 106 |
| 0.5-0.6 | 126 | 75 |
| 0.6-0.7 | 117 | 78 |
| 0.7-0.8 | 125 | 56 |
| 0.8-0.9 | 127 | 58 |
| 0.9-1.0 | 115 | 47 |

By cut:

| Cut | Pos PIT 50% | Pos PIT 80% | Pos PIT 95% | Gap 50% | Gap 80% | Gap 95% | RPS | CRPS |
|---|---|---|---|---|---|---|---|---|
| 0.250 | 0.573 | 0.848 | 0.978 | 0.593 | 0.860 | 0.951 | 0.0765 | 9.70 |
| 0.500 | 0.513 | 0.818 | 0.965 | 0.568 | 0.807 | 0.936 | 0.0598 | 7.25 |

## Where simulated gaps sit against A2 (explanation only)

- A2's own gap errors are centred: median +0.00s (mean +1.83s), over-predicted for 49% of cars.
- The simulation moves gaps up: simulated median gap minus A2 gap, median +1.04s (mean +1.60s), positive for 61% of cars. Mean gap PIT 0.438 (0.5 = centred); 61% of actual gaps fall below the simulated median.
- Each run measures gaps to its own first finisher, the car that got luckiest in that run: A2's leader is that car in 57% of runs (median over race-cuts). Random pace measured against the luckiest finisher pushes simulated gaps up.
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
| 0 | 202301 | Bahrain | 0.083 | 0.237 | 29.389 | 43.494 | 0.818 |
| 1 | 202408 | Monaco | 0.045 | 0.094 | 27.646 | 30.312 | 0.429 |
| 2 | 202413 | Hungarian | 0.054 | 0.103 | 18.686 | 25.225 | 0.409 |
| 3 | 202315 | Singapore | 0.156 | 0.361 | 14.322 | 23.371 | 0.333 |
| 4 | 202411 | Austrian | 0.100 | 0.175 | 10.264 | 12.232 | 0.250 |
| 5 | 202309 | Austrian | 0.071 | 0.211 | 10.126 | 12.836 | 0.273 |
| 6 | 202403 | Australian | 0.080 | 0.171 | 9.698 | 14.601 | 0.167 |
| 7 | 202317 | Qatar | 0.085 | 0.222 | 9.358 | 15.316 | 0.231 |

- 202301: outside the 95% gap interval: GAS (cut 25%: actual 73.8s, A2 170.3s, sim SD 25.7s), TSU (cut 25%: actual 90.9s, A2 169.6s, sim SD 27.4s), STR (cut 25%: actual 54.5s, A2 130.3s, sim SD 25.7s), BOT (cut 25%: actual 72.6s, A2 145.3s, sim SD 25.2s)
- 202408: outside the 95% gap interval: HAM (cut 25%: actual 14.9s, A2 102.4s, sim SD 23.3s), VER (cut 25%: actual 13.9s, A2 90.9s, sim SD 24.0s), HAM (cut 50%: actual 14.9s, A2 80.6s, sim SD 15.0s), VER (cut 50%: actual 13.9s, A2 74.3s, sim SD 14.9s)
- 202413: outside the 95% gap interval: PER (cut 25%: actual 39.8s, A2 119.9s, sim SD 25.7s), RUS (cut 25%: actual 42.4s, A2 112.2s, sim SD 26.6s), ALO (cut 25%: actual 82.5s, A2 138.1s, sim SD 23.7s), RUS (cut 50%: actual 42.4s, A2 96.6s, sim SD 16.9s)
- 202315: outside the 95% gap interval: HUL (cut 25%: actual 86.2s, A2 28.2s, sim SD 17.5s), ALO (cut 25%: actual 87.6s, A2 29.8s, sim SD 20.4s), ZHO (cut 25%: actual 83.6s, A2 31.1s, sim SD 18.2s), ALO (cut 50%: actual 87.6s, A2 36.7s, sim SD 14.3s)
- 202411: outside the 95% gap interval: VER (cut 50%: actual 37.3s, A2 0.0s, sim SD 12.3s)
