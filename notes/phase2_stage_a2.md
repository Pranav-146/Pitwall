# Phase 2 stage A2: replay with traffic (hindsight mode)

31 dry training races, cuts at 25% and 50%, each race the mean of its two cuts. A2 = stage A fix (wear non-decreasing in age) + clean-air driver offsets + traffic (pass model, holding, dirty air) + time-based VSC. Everything fitted without the replayed race. Pace-only uses the same time-based VSC. Negative difference = A2 better (Spearman sign-flipped).

## Component checks (leave one race out)

Pass model: 6677 following laps (green, within 1.0s of the car ahead), 904 passes, 31 races. Brier 0.1015 vs base rate 0.1276: diff -0.0261 ± 0.0068, median -0.0281, better in 28/31 races.

Dirty-air loss: fitted +0.000s per lap (range over folds -0.014 to +0.017); on 2862 held-out unforced following laps, MAE 0.712 vs 0.711 for no loss: diff +0.0010 ± 0.0005, better in 10/31.

Held gap behind a slower car: median over folds 0.672s. Advantage needed to pass (P = 0.5) by track: 1.16 to 1.66 s/lap, median 1.51.

## A2 against the baselines and stage A fixed

| Metric | Baseline | Model MAE | Baseline MAE | Mean diff | SE | Median diff | Races better | Rule |
|---|---|---|---|---|---|---|---|---|
| PosMAE | pace-only | 1.611 | 1.673 | -0.062 | 0.067 | -0.105 | 18/31 | FAIL |
| PosMAE | carry-forward | 1.611 | 1.917 | -0.305 | 0.109 | -0.235 | 20/31 | pass |
| PosMAE | stage A fixed | 1.611 | 1.480 | 0.131 | 0.089 | 0.125 | 12/31 | - |
| GapMAE | pace-only | 16.202 | 14.739 | 1.464 | 1.023 | 1.124 | 12/31 | FAIL |
| GapMAE | carry-forward | 16.202 | 23.138 | -6.936 | 2.453 | -8.703 | 21/31 | pass |
| GapMAE | stage A fixed | 16.202 | 13.859 | 2.344 | 0.782 | 2.033 | 9/31 | - |
| MidGapMAE | pace-only | 10.302 | 10.138 | 0.164 | 0.510 | 0.099 | 14/31 | - |
| MidGapMAE | carry-forward | 10.302 | 21.361 | -11.059 | 2.096 | -11.110 | 28/31 | - |
| MidGapMAE | stage A fixed | 10.302 | 9.517 | 0.785 | 0.372 | 0.683 | 9/31 | - |
| Spearman | pace-only | 0.883 | 0.877 | -0.006 | 0.007 | -0.005 | 17/31 | - |
| Spearman | carry-forward | 0.883 | 0.845 | -0.038 | 0.016 | -0.023 | 22/31 | - |
| Spearman | stage A fixed | 0.883 | 0.897 | 0.014 | 0.010 | 0.016 | 10/31 | - |

**Stage A2: FAIL** (rule: carry-forward and pace-only beaten on position and finish gap error by more than 2 SE, in at least 60% of races).

## Diagnostics: where any gain comes from

Each row changes one thing. Mean values are the two models' mean per-race errors.

| Metric | Effect of | Model | vs | Model MAE | Baseline MAE | Mean diff | SE | Median diff | Races better |
|---|---|---|---|---|---|---|---|---|---|
| PosMAE | offsets alone (no tyre model) | pace-only, clean offsets | pace-only | 1.842 | 1.673 | 0.169 | 0.046 | 0.111 | 6/31 |
| PosMAE | traffic on top, no tyre model | pace-only, clean offsets + traffic | pace-only, clean offsets | 1.655 | 1.842 | -0.187 | 0.061 | -0.044 | 16/31 |
| PosMAE | tyre model, same offsets | model, clean offsets, no traffic | pace-only, clean offsets | 1.597 | 1.842 | -0.245 | 0.060 | -0.200 | 26/31 |
| PosMAE | traffic on top of the tyre model | A2 | model, clean offsets, no traffic | 1.611 | 1.597 | 0.014 | 0.095 | 0.062 | 14/31 |
| PosMAE | time-based VSC (A2) | A2 | A2 with old VSC | 1.611 | 1.610 | 0.001 | 0.007 | 0.000 | 2/31 |
| PosMAE | time-based VSC (pace-only) | pace-only | pace-only with old VSC | 1.673 | 1.660 | 0.014 | 0.015 | 0.000 | 2/31 |
| GapMAE | offsets alone (no tyre model) | pace-only, clean offsets | pace-only | 15.540 | 14.739 | 0.802 | 0.461 | 0.709 | 10/31 |
| GapMAE | traffic on top, no tyre model | pace-only, clean offsets + traffic | pace-only, clean offsets | 15.285 | 15.540 | -0.255 | 0.303 | -0.104 | 16/31 |
| GapMAE | tyre model, same offsets | model, clean offsets, no traffic | pace-only, clean offsets | 13.845 | 15.540 | -1.696 | 0.476 | -0.945 | 22/31 |
| GapMAE | traffic on top of the tyre model | A2 | model, clean offsets, no traffic | 16.202 | 13.845 | 2.358 | 0.722 | 2.278 | 9/31 |
| GapMAE | time-based VSC (A2) | A2 | A2 with old VSC | 16.202 | 16.208 | -0.006 | 0.161 | 0.000 | 4/31 |
| GapMAE | time-based VSC (pace-only) | pace-only | pace-only with old VSC | 14.739 | 14.829 | -0.090 | 0.247 | 0.000 | 4/31 |

All variants, mean over races:

| Model | PosMAE | GapMAE | MidGapMAE |
|---|---|---|---|
| A2 | 1.611 | 16.202 | 10.083 |
| stage A fixed | 1.480 | 13.859 | 9.346 |
| pace-only | 1.673 | 14.739 | 9.985 |
| carry-forward | 1.917 | 23.138 | 21.584 |
| pace-only, clean offsets | 1.842 | 15.540 | 10.583 |
| pace-only, clean offsets + traffic | 1.655 | 15.285 | 10.383 |
| model, clean offsets, no traffic | 1.597 | 13.845 | 9.543 |
| A2 with old VSC | 1.610 | 16.208 | 10.118 |
| pace-only with old VSC | 1.660 | 14.829 | 9.901 |

## Per race (worst A2 gap error first)

| index | RaceId | Track | PosMAE A2 | PosMAE stage A fixed | PosMAE pace-only | PosMAE carry-forward | GapMAE A2 | GapMAE stage A fixed | GapMAE pace-only | GapMAE carry-forward |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 202301 | Bahrain | 0.706 | 0.529 | 0.824 | 1.529 | 49.852 | 50.321 | 49.260 | 13.049 |
| 1 | 202413 | Hungarian | 1.684 | 1.368 | 1.842 | 1.632 | 31.778 | 25.555 | 22.414 | 14.500 |
| 2 | 202411 | Austrian | 2.950 | 2.850 | 2.850 | 3.450 | 26.173 | 19.099 | 15.677 | 18.073 |
| 3 | 202320 | São Paulo | 1.000 | 0.429 | 0.500 | 0.714 | 24.742 | 11.084 | 8.916 | 23.926 |
| 4 | 202315 | Singapore | 2.733 | 2.667 | 3.200 | 2.200 | 23.028 | 19.542 | 24.082 | 35.480 |
| 5 | 202309 | Austrian | 2.211 | 1.526 | 1.895 | 2.316 | 20.554 | 13.738 | 15.240 | 16.927 |
| 6 | 202307 | Spanish | 2.200 | 1.550 | 1.700 | 2.200 | 18.321 | 11.026 | 10.947 | 24.663 |
| 7 | 202317 | Qatar | 1.588 | 2.235 | 2.412 | 3.765 | 17.807 | 16.608 | 14.484 | 28.623 |
| 8 | 202401 | Bahrain | 1.750 | 1.250 | 1.200 | 2.200 | 17.129 | 14.346 | 9.659 | 15.693 |
| 9 | 202407 | Emilia Romagna | 1.105 | 1.368 | 1.474 | 1.474 | 17.086 | 10.932 | 17.231 | 16.261 |
| 10 | 202311 | Hungarian | 1.529 | 1.647 | 1.588 | 1.765 | 16.349 | 15.128 | 14.929 | 26.393 |
| 11 | 202403 | Australian | 1.125 | 1.000 | 1.312 | 1.500 | 16.062 | 18.382 | 14.764 | 37.704 |
| 12 | 202321 | Las Vegas | 3.412 | 2.647 | 3.235 | 3.412 | 15.774 | 10.468 | 12.054 | 15.425 |
| 13 | 202319 | Mexico City | 1.267 | 1.344 | 1.378 | 2.100 | 15.525 | 11.133 | 14.401 | 21.363 |
| 14 | 202318 | United States | 2.000 | 1.867 | 2.333 | 1.467 | 15.320 | 14.348 | 13.674 | 24.023 |
| 15 | 202402 | Saudi Arabian | 1.278 | 1.167 | 1.222 | 2.500 | 14.942 | 12.986 | 16.985 | 31.383 |
| 16 | 202410 | Spanish | 1.850 | 1.150 | 1.400 | 2.000 | 14.724 | 10.108 | 15.018 | 15.929 |
| 17 | 202312 | Belgian | 1.778 | 2.167 | 1.833 | 2.556 | 14.117 | 13.080 | 13.241 | 39.039 |
| 18 | 202316 | Japanese | 1.400 | 0.867 | 0.867 | 1.067 | 13.494 | 9.575 | 9.020 | 27.737 |
| 19 | 202415 | Dutch | 0.950 | 1.100 | 1.250 | 1.950 | 13.146 | 8.734 | 9.719 | 17.754 |
| 20 | 202408 | Monaco | 0.312 | 0.625 | 0.812 | 0.625 | 13.121 | 24.590 | 31.313 | 4.748 |
| 21 | 202404 | Japanese | 1.471 | 1.294 | 1.353 | 1.353 | 13.119 | 14.028 | 11.442 | 12.494 |
| 22 | 202322 | Abu Dhabi | 2.579 | 1.316 | 2.684 | 1.842 | 12.951 | 7.976 | 15.482 | 26.701 |
| 23 | 202304 | Azerbaijan | 0.556 | 0.333 | 0.556 | 1.833 | 11.427 | 8.070 | 13.163 | 42.026 |
| 24 | 202302 | Saudi Arabian | 0.944 | 1.778 | 1.611 | 1.222 | 11.280 | 9.247 | 9.178 | 31.244 |
| 25 | 202405 | Chinese | 1.471 | 1.588 | 1.765 | 1.412 | 9.340 | 9.346 | 10.459 | 26.274 |
| 26 | 202305 | Miami | 2.200 | 1.500 | 2.150 | 1.950 | 8.911 | 9.043 | 12.064 | 29.984 |
| 27 | 202414 | Belgian | 1.444 | 1.611 | 1.556 | 1.667 | 8.860 | 10.300 | 10.134 | 23.209 |
| 28 | 202406 | Miami | 1.632 | 2.474 | 2.316 | 2.105 | 7.697 | 11.448 | 12.356 | 16.445 |
| 29 | 202314 | Italian | 1.000 | 0.455 | 0.636 | 1.556 | 5.525 | 5.697 | 5.969 | 30.010 |
| 30 | 202310 | British | 1.824 | 2.176 | 2.118 | 2.059 | 4.118 | 3.679 | 3.621 | 10.211 |

## Worst races: largest per-car finish gap errors (A2)

- 202301: GAS +71.9s, TSU +63.9s, STR +59.6s, BOT +58.0s
- 202413: PER +91.7s, RUS +72.9s, ALO +47.9s, SAI +30.5s
- 202411: VER -37.3s, PIA +35.4s, RIC +34.0s, GAS +33.2s
- 202320: PER +40.7s, TSU +39.3s, GAS +36.6s, STR +33.7s
- 202315: ALO -62.3s, HUL -46.0s, ZHO -39.5s, MAG -28.0s
- 202309: STR +58.0s, RUS +49.2s, PER +33.9s, ALB +27.4s
