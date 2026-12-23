# Phase 2 stage B: Monte Carlo, hindsight mode

31 dry training races, cuts at 25% and 50%, 1000 runs per race and cut, everything fitted without the replayed race. Rules in notes/decisions.md (2026-12-23) and notes/phase2_stage_b.md, fixed before running. With every random component off, the simulator reproduced the A2 fix replay on all 62 race-cuts (to 1e-9 s, asserted in the run).

## Component checks (leave one race out, each on its own)

Coverage of the central 50/80/95% of each component's held-out distribution (randomised PIT for counts):

| Check | N | 50% | 80% | 95% | Rule | Result |
|---|---|---|---|---|---|---|
| Noise: single lap | 28932 | 0.501 | 0.800 | 0.950 | ±8/±6/±4 | pass |
| Noise: stint mean | 1525 | 0.501 | 0.775 | 0.941 | ±8/±6/±4 | pass |
| Pace: driver effect d | 1155 | 0.557 | 0.817 | 0.942 | ±8/±6/±4 | pass |
| Pace: race slope | 62 | 0.629 | 0.839 | 0.935 | ±8/±6/±4 | FAIL (flagged) |
| Pit loss | 858 | 0.350 | 0.684 | 0.928 | ±8/±6/±4 | FAIL (flagged) |
| Passing on actual episodes (per race) | 31 | 0.161 | 0.226 | 0.258 | 80% ±10 | FAIL (flagged) |
| Retirements (per race-cut) | 62 | 0.419 | 0.726 | 0.935 | 80% ±10 | pass |

- **Lap noise:** pooled SD 0.554s; held-out race SD / pool SD median 0.74 (range 0.53-4.53). No per-race scaling, so races noisier than the pool get intervals that are too narrow, and quieter ones too wide.
- **Driver pace, 25% cut** (583 driver-cuts): SD of the simple post-cut shift (mean residual minus the race-cut mean) 0.355s; SD of d (with the shared slope) 0.364s. Mean d² 0.1319 = post-cut noise w_post 0.0178 + (1 - 1/k)(τ² + v_pre): v_pre 0.0555, τ² 0.0652 (τ 0.255s; per fold 0.231-0.263s). Pre-cut error v_pre / (σ²/n) median 1.98 (IQR 1.78-2.16): the iid σ²/n understates it.
- **Driver pace, 50% cut** (572 driver-cuts): SD of the simple post-cut shift (mean residual minus the race-cut mean) 0.315s; SD of d (with the shared slope) 0.317s. Mean d² 0.1001 = post-cut noise w_post 0.0247 + (1 - 1/k)(τ² + v_pre): v_pre 0.0273, τ² 0.0525 (τ 0.229s; per fold 0.214-0.235s). Pre-cut error v_pre / (σ²/n) median 2.05 (IQR 1.93-2.16): the iid σ²/n understates it.
- **Race slope, 25% cut:** mean δ̂ +0.0065 s/lap per lap, mean δ̂² 0.000733, of which noise 0.000020; slope SD 0.0267 (per fold 0.0205-0.0272).
- **Race slope, 50% cut:** mean δ̂ +0.0061 s/lap per lap, mean δ̂² 0.000528, of which noise 0.000029; slope SD 0.0223 (per fold 0.0188-0.0228).

n-dependence of the shift variance, by terciles of pre-cut usable laps (observed = (d² - w_post)/(1 - 1/k); model = LORO τ² + v_pre):

| index | Tercile | PreLaps | Observed | Model | v_pre | iid |
|---|---|---|---|---|---|---|
| 0 | fewest | 11.000 | 0.128 | 0.125 | 0.060 | 0.032 |
| 1 | middle | 16.000 | 0.104 | 0.096 | 0.038 | 0.018 |
| 2 | most | 26.000 | 0.066 | 0.077 | 0.024 | 0.012 |

- **Passing on the actual held-out episodes:** 2600 episodes, 904 actual passes; expected with random passing Σ(1 - Π(1 - p)) = 612 (-32.4%; biased low, as episodes end at a pass). Σp over all following laps = 842 (p = 0 without an expected advantage). 88 actual passes had no expected advantage, so p = 0 can't produce them: that's the known gap.
- **Retirements:** hazard 1.56 per 1,000 car-laps (folds 1.44-1.62); expected after the cut 65.9 vs actual 59 over 62 race-cuts.

## Passing gate (pass counts only, decided before scoring)

- (a) actual episodes: expected 612 vs actual 904 (-32.4%; limit ±15%).
- (b) full simulated races: mean 992 passes per set of 62 race-cuts vs 1054 actual after the cut (-5.8%; limit ±15%); randomised-PIT 80% coverage of per-race-cut counts 0.613 (limit 0.70-0.90).
- Correction (2026-12-23): (a) is biased low, because an episode ends when a pass happens; even an exact pass model would score about 0.73 of the unbiased Σp (842 vs 904 actual, -7%). The gate still fails on (b)'s count coverage, so the decision doesn't change.
- **Gate: FAIL.** Scored run uses the deterministic cumulative rule (flagged).

For reference, the deterministic rule in the full race: 991 vs 1054 (-6.0%).

Retirements in the scored run: mean 64.6 per set of race-cuts vs 59 actual.

## Rule 1: coverage (pooled over cars, races and cuts)

1145 car-cuts for positions, 799 lead-lap car-cuts for gaps. Margins ±8/±6/±4 points.

| Check | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| Positions (randomised PIT) | 0.531 | 0.815 | 0.969 | pass |
| Finish gaps (intervals) | 0.546 | 0.802 | 0.936 | pass |
| Positions, raw intervals (info only) | 0.688 | 0.883 | 0.999 | - |

## Rule 2: scores (per race, mean of the two cuts; lower is better)

| index | Positions (RPS) | Finish gaps (CRPS, s) |
|---|---|---|
| Sim | 0.0686 | 9.9580 |
| A2 | 0.0985 | 12.4524 |
| A2 + past errors | 0.0748 | 9.5884 |
| Diff vs A2 | -0.0298 | -2.4945 |
| SE vs A2 | 0.0037 | 0.4208 |
| Better than A2 | 30/31 | 29/31 |
| (a) | pass | pass |
| Diff vs A2+err | -0.0062 | 0.3696 |
| SE vs A2+err | 0.0019 | 0.3203 |
| 95% upper | -0.0023 | 1.0237 |
| 5% of baseline | 0.0037 | 0.4794 |
| Better than A2+err | 23/31 | 11/31 |
| (b) | pass | FAIL |

**Stage B: FAIL.**

## PIT histograms

![PIT histograms](figures/phase2_stage_b_pit.png)

Counts per decile (flat = calibrated; a U shape means intervals too narrow, a hump too wide):

| PIT bin | Positions | Finish gaps |
|---|---|---|
| 0.0-0.1 | 84 | 129 |
| 0.1-0.2 | 100 | 95 |
| 0.2-0.3 | 109 | 132 |
| 0.3-0.4 | 126 | 119 |
| 0.4-0.5 | 131 | 90 |
| 0.5-0.6 | 128 | 70 |
| 0.6-0.7 | 121 | 53 |
| 0.7-0.8 | 97 | 41 |
| 0.8-0.9 | 121 | 41 |
| 0.9-1.0 | 128 | 29 |

By cut:

| Cut | Pos PIT 50% | Pos PIT 80% | Pos PIT 95% | Gap 50% | Gap 80% | Gap 95% | RPS | CRPS |
|---|---|---|---|---|---|---|---|---|
| 0.250 | 0.557 | 0.841 | 0.978 | 0.546 | 0.815 | 0.943 | 0.0767 | 10.90 |
| 0.500 | 0.504 | 0.788 | 0.959 | 0.545 | 0.789 | 0.930 | 0.0605 | 7.73 |

## Which component adds the most spread (explanation only)

Mean over cars of the predictive SD, each component switched on alone (same seeds):

| Components | Position SD (places) | Finish gap SD (s) |
|---|---|---|
| all on | 2.890 | 17.106 |
| noise alone | 0.737 | 6.074 |
| shift alone | 1.646 | 13.736 |
| slope alone | 0.500 | 2.314 |
| pit alone | 0.822 | 6.621 |
| passing alone | 0.477 | 2.167 |
| retire alone | 2.205 | 2.686 |

## Where simulated gaps sit against A2 (explanation only)

- A2's own gap errors are centred: median +0.30s (mean +2.43s), over-predicted for 51% of cars.
- The simulation moves gaps up: simulated median gap minus A2 gap, median +3.91s (mean +4.52s), positive for 85% of cars. Mean gap PIT 0.377 (0.5 = centred); 71% of actual gaps fall below the simulated median.
- Each run measures gaps to its own first finisher, the car that got luckiest in that run: A2's leader is that car in 60% of runs (median over race-cuts). Random pace measured against the luckiest finisher pushes simulated gaps up.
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
| 0 | 202301 | Bahrain | 0.084 | 0.263 | 33.729 | 43.470 | 0.818 |
| 1 | 202408 | Monaco | 0.046 | 0.094 | 28.709 | 30.315 | 0.429 |
| 2 | 202413 | Hungarian | 0.053 | 0.077 | 20.609 | 25.070 | 0.409 |
| 3 | 202315 | Singapore | 0.155 | 0.389 | 13.262 | 22.867 | 0.333 |
| 4 | 202411 | Austrian | 0.101 | 0.175 | 12.357 | 13.992 | 0.292 |
| 5 | 202309 | Austrian | 0.070 | 0.211 | 11.687 | 12.689 | 0.273 |
| 6 | 202317 | Qatar | 0.088 | 0.194 | 10.798 | 15.547 | 0.308 |
| 7 | 202318 | United States | 0.100 | 0.312 | 10.157 | 10.579 | 0.208 |

- 202301: outside the 95% gap interval: GAS (cut 25%: actual 73.8s, A2 170.3s, sim SD 27.1s), TSU (cut 25%: actual 90.9s, A2 169.6s, sim SD 28.6s), STR (cut 25%: actual 54.5s, A2 130.3s, sim SD 26.7s), BOT (cut 25%: actual 72.6s, A2 145.3s, sim SD 26.5s)
- 202408: outside the 95% gap interval: HAM (cut 25%: actual 14.9s, A2 102.4s, sim SD 23.6s), VER (cut 25%: actual 13.9s, A2 90.9s, sim SD 24.5s), HAM (cut 50%: actual 14.9s, A2 80.6s, sim SD 15.1s), VER (cut 50%: actual 13.9s, A2 74.3s, sim SD 14.9s)
- 202413: outside the 95% gap interval: PER (cut 25%: actual 39.8s, A2 122.1s, sim SD 26.6s), RUS (cut 25%: actual 42.4s, A2 114.2s, sim SD 27.1s), ALO (cut 25%: actual 82.5s, A2 138.2s, sim SD 24.4s), RUS (cut 50%: actual 42.4s, A2 89.8s, sim SD 17.1s)
- 202315: outside the 95% gap interval: ALO (cut 25%: actual 87.6s, A2 30.1s, sim SD 21.7s), HUL (cut 25%: actual 86.2s, A2 28.8s, sim SD 19.1s), ZHO (cut 25%: actual 83.6s, A2 31.5s, sim SD 18.1s), ALO (cut 50%: actual 87.6s, A2 37.4s, sim SD 14.9s)
- 202411: outside the 95% gap interval: none
