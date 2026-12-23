# Phase 2 stage A2 fix attempt: cumulative pass rule + traffic-costed offsets

31 dry training races, cuts at 25% and 50%, hindsight mode, everything fitted without the replayed race. Negative difference = A2 fix better.

## Component checks (leave one race out, before the replay run)

Traffic costs (fitted per fold): within 1s +0.320s (folds +0.305 to +0.329), 1-2s +0.157s (+0.148 to +0.161). On held-out usable laps, MAE of the residual after lap and driver effects: 0.3318 with the costs taken off vs 0.3408 without: diff -0.0090 ± 0.0015, better in 27/31 races.

Cumulative rule on the actual following episodes (2600 episodes): 507 predicted passes vs 904 actual; 308 predicted where a pass happened; per-race count MAE 14.87, mean error -12.81.
Threshold rule on the actual following episodes (2600 episodes): 217 predicted passes vs 904 actual; 186 predicted where a pass happened; per-race count MAE 23.00, mean error -22.16.

## A2 fix against the baselines

| Metric | Baseline | Model MAE | Baseline MAE | Mean diff | SE | Median diff | Races better | Rule |
|---|---|---|---|---|---|---|---|---|
| PosMAE | pace-only | 1.423 | 1.673 | -0.250 | 0.051 | -0.200 | 26/31 | pass |
| PosMAE | carry-forward | 1.423 | 1.917 | -0.494 | 0.101 | -0.450 | 25/31 | pass |
| PosMAE | stage A fixed | 1.423 | 1.480 | -0.057 | 0.033 | -0.059 | 19/31 | - |
| GapMAE | pace-only | 12.452 | 14.739 | -2.286 | 0.477 | -1.685 | 27/31 | pass |
| GapMAE | carry-forward | 12.452 | 23.138 | -10.686 | 2.464 | -12.613 | 28/31 | pass |
| GapMAE | stage A fixed | 12.452 | 13.859 | -1.406 | 0.425 | -1.092 | 27/31 | - |
| MidGapMAE | pace-only | 8.787 | 10.138 | -1.351 | 0.416 | -1.200 | 25/31 | - |
| MidGapMAE | carry-forward | 8.787 | 21.361 | -12.574 | 1.992 | -11.554 | 28/31 | - |
| MidGapMAE | stage A fixed | 8.787 | 9.517 | -0.730 | 0.314 | -0.604 | 22/31 | - |
| Spearman | pace-only | 0.904 | 0.877 | -0.027 | 0.005 | -0.018 | 29/31 | - |
| Spearman | carry-forward | 0.904 | 0.845 | -0.058 | 0.014 | -0.046 | 27/31 | - |
| Spearman | stage A fixed | 0.904 | 0.897 | -0.006 | 0.003 | -0.008 | 21/31 | - |

**Stage A2 fix: PASS**.

## Diagnostics, one change at a time (explanation only)

Against `stage A fixed, time-based VSC` (fixed stage A with the same time-based VSC).

| Metric | Change from fixed stage A | Model MAE | Baseline MAE | Mean diff | SE | Median diff | Races better |
|---|---|---|---|---|---|---|---|
| PosMAE | offsets alone | 1.445 | 1.491 | -0.046 | 0.026 | 0.000 | 15/31 |
| PosMAE | traffic alone | 1.450 | 1.491 | -0.041 | 0.031 | -0.050 | 17/31 |
| PosMAE | A2 fix | 1.423 | 1.491 | -0.067 | 0.032 | -0.059 | 21/31 |
| GapMAE | offsets alone | 12.508 | 13.754 | -1.246 | 0.426 | -0.995 | 23/31 |
| GapMAE | traffic alone | 14.050 | 13.754 | 0.295 | 0.182 | 0.269 | 11/31 |
| GapMAE | A2 fix | 12.452 | 13.754 | -1.302 | 0.366 | -1.060 | 27/31 |

Slope of the finish gap error on the share of pre-cut usable laps within 2s of the car ahead (within race and cut; fixed stage A was 15.7s, first A2 19.4s):

| Model | Slope (s per share) | Within-race corr |
|---|---|---|
| A2 fix | 7.488 | 0.150 |
| offsets alone | 6.264 | 0.127 |
| stage A fixed, time-based VSC | 15.952 | 0.307 |
| traffic alone | 16.748 | 0.318 |

All variants, mean over races:

| Model | PosMAE | GapMAE | MidGapMAE |
|---|---|---|---|
| A2 fix | 1.423 | 12.452 | 8.616 |
| pace-only | 1.673 | 14.739 | 9.985 |
| carry-forward | 1.917 | 23.138 | 21.584 |
| stage A fixed | 1.480 | 13.859 | 9.346 |
| stage A fixed, time-based VSC | 1.491 | 13.754 | 9.326 |
| offsets alone | 1.445 | 12.508 | 8.896 |
| traffic alone | 1.450 | 14.050 | 9.258 |

## Per race (worst A2 fix gap error first)

| index | RaceId | Track | PosMAE A2 fix | PosMAE stage A fixed | PosMAE pace-only | PosMAE carry-forward | GapMAE A2 fix | GapMAE stage A fixed | GapMAE pace-only | GapMAE carry-forward |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 202301 | Bahrain | 0.588 | 0.529 | 0.824 | 1.529 | 43.470 | 50.321 | 49.260 | 13.049 |
| 1 | 202408 | Monaco | 1.062 | 0.625 | 0.812 | 0.625 | 30.315 | 24.590 | 31.313 | 4.748 |
| 2 | 202413 | Hungarian | 1.263 | 1.368 | 1.842 | 1.632 | 25.070 | 25.555 | 22.414 | 14.500 |
| 3 | 202315 | Singapore | 2.867 | 2.667 | 3.200 | 2.200 | 22.867 | 19.542 | 24.082 | 35.480 |
| 4 | 202317 | Qatar | 2.176 | 2.235 | 2.412 | 3.765 | 15.547 | 16.608 | 14.484 | 28.623 |
| 5 | 202403 | Australian | 0.875 | 1.000 | 1.312 | 1.500 | 14.434 | 18.382 | 14.764 | 37.704 |
| 6 | 202311 | Hungarian | 1.588 | 1.647 | 1.588 | 1.765 | 14.036 | 15.128 | 14.929 | 26.393 |
| 7 | 202411 | Austrian | 2.700 | 2.850 | 2.850 | 3.450 | 13.992 | 19.099 | 15.677 | 18.073 |
| 8 | 202309 | Austrian | 1.632 | 1.526 | 1.895 | 2.316 | 12.689 | 13.738 | 15.240 | 16.927 |
| 9 | 202312 | Belgian | 1.722 | 2.167 | 1.833 | 2.556 | 11.824 | 13.080 | 13.241 | 39.039 |
| 10 | 202402 | Saudi Arabian | 1.111 | 1.167 | 1.222 | 2.500 | 10.948 | 12.986 | 16.985 | 31.383 |
| 11 | 202319 | Mexico City | 1.278 | 1.344 | 1.378 | 2.100 | 10.923 | 11.133 | 14.401 | 21.363 |
| 12 | 202321 | Las Vegas | 2.824 | 2.647 | 3.235 | 3.412 | 10.807 | 10.468 | 12.054 | 15.425 |
| 13 | 202404 | Japanese | 1.294 | 1.294 | 1.353 | 1.353 | 10.603 | 14.028 | 11.442 | 12.494 |
| 14 | 202318 | United States | 1.733 | 1.867 | 2.333 | 1.467 | 10.579 | 14.348 | 13.674 | 24.023 |
| 15 | 202307 | Spanish | 1.400 | 1.550 | 1.700 | 2.200 | 10.542 | 11.026 | 10.947 | 24.663 |
| 16 | 202401 | Bahrain | 1.000 | 1.250 | 1.200 | 2.200 | 10.494 | 14.346 | 9.659 | 15.693 |
| 17 | 202406 | Miami | 2.474 | 2.474 | 2.316 | 2.105 | 10.114 | 11.448 | 12.356 | 16.445 |
| 18 | 202410 | Spanish | 0.950 | 1.150 | 1.400 | 2.000 | 9.352 | 10.108 | 15.018 | 15.929 |
| 19 | 202405 | Chinese | 1.235 | 1.588 | 1.765 | 1.412 | 8.984 | 9.346 | 10.459 | 26.274 |
| 20 | 202322 | Abu Dhabi | 1.421 | 1.316 | 2.684 | 1.842 | 8.683 | 7.976 | 15.482 | 26.701 |
| 21 | 202414 | Belgian | 1.500 | 1.611 | 1.556 | 1.667 | 8.251 | 10.300 | 10.134 | 23.209 |
| 22 | 202305 | Miami | 1.500 | 1.500 | 2.150 | 1.950 | 8.143 | 9.043 | 12.064 | 29.984 |
| 23 | 202415 | Dutch | 1.050 | 1.100 | 1.250 | 1.950 | 7.955 | 8.734 | 9.719 | 17.754 |
| 24 | 202316 | Japanese | 0.867 | 0.867 | 0.867 | 1.067 | 7.719 | 9.575 | 9.020 | 27.737 |
| 25 | 202407 | Emilia Romagna | 1.211 | 1.368 | 1.474 | 1.474 | 7.453 | 10.932 | 17.231 | 16.261 |
| 26 | 202302 | Saudi Arabian | 1.333 | 1.778 | 1.611 | 1.222 | 7.448 | 9.247 | 9.178 | 31.244 |
| 27 | 202320 | São Paulo | 0.357 | 0.429 | 0.500 | 0.714 | 7.081 | 11.084 | 8.916 | 23.926 |
| 28 | 202304 | Azerbaijan | 0.444 | 0.333 | 0.556 | 1.833 | 6.477 | 8.070 | 13.163 | 42.026 |
| 29 | 202314 | Italian | 0.545 | 0.455 | 0.636 | 1.556 | 5.551 | 5.697 | 5.969 | 30.010 |
| 30 | 202310 | British | 2.118 | 2.176 | 2.118 | 2.059 | 3.674 | 3.679 | 3.621 | 10.211 |

## Worst races: largest per-car finish gap errors (A2 fix)

- 202301: GAS +69.3s, BOT +55.3s, TSU +54.6s, STR +54.5s
- 202408: HAM +76.6s, VER +68.8s, RUS +41.6s, LEC +12.8s
- 202413: PER +64.0s, RUS +59.6s, ALO +38.8s, STR +29.6s
- 202315: ALO -53.9s, HUL -53.4s, ZHO -47.8s, MAG -28.4s
- 202317: GAS -29.2s, NOR +25.1s, BOT +23.3s, ZHO +16.1s
- 202403: ALO -42.3s, HUL +21.6s, NOR +18.5s, LEC +12.9s
