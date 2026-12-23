# Phase 2 stage A2 fix attempt: cumulative pass rule + traffic-costed offsets

31 dry training races, cuts at 25% and 50%, hindsight mode, everything fitted without the replayed race. Negative difference = A2 fix better.

## Component checks (leave one race out, before the replay run)

Traffic costs (fitted per fold): within 1s +0.319s (folds +0.305 to +0.328), 1-2s +0.157s (+0.147 to +0.161). On held-out usable laps, MAE of the residual after lap and driver effects: 0.3318 with the costs taken off vs 0.3408 without: diff -0.0090 ± 0.0015, better in 27/31 races.

Cumulative rule on the actual following episodes (2591 episodes): 505 predicted passes vs 897 actual; 309 predicted where a pass happened; per-race count MAE 14.65, mean error -12.65.
Threshold rule on the actual following episodes (2591 episodes): 219 predicted passes vs 897 actual; 187 predicted where a pass happened; per-race count MAE 22.71, mean error -21.87.

## A2 fix against the baselines

| Metric | Baseline | Model MAE | Baseline MAE | Mean diff | SE | Median diff | Races better | Rule |
|---|---|---|---|---|---|---|---|---|
| PosMAE | pace-only | 1.434 | 1.690 | -0.257 | 0.054 | -0.167 | 26/31 | pass |
| PosMAE | carry-forward | 1.434 | 1.928 | -0.494 | 0.106 | -0.562 | 25/31 | pass |
| PosMAE | stage A fixed | 1.434 | 1.498 | -0.064 | 0.035 | -0.059 | 19/31 | - |
| GapMAE | pace-only | 12.520 | 14.805 | -2.286 | 0.474 | -1.636 | 27/31 | pass |
| GapMAE | carry-forward | 12.520 | 23.214 | -10.694 | 2.458 | -12.342 | 28/31 | pass |
| GapMAE | stage A fixed | 12.520 | 13.830 | -1.310 | 0.430 | -0.959 | 26/31 | - |
| MidGapMAE | pace-only | 8.956 | 10.366 | -1.410 | 0.407 | -1.201 | 26/31 | - |
| MidGapMAE | carry-forward | 8.956 | 21.795 | -12.839 | 1.975 | -11.514 | 28/31 | - |
| MidGapMAE | stage A fixed | 8.956 | 9.660 | -0.704 | 0.309 | -0.476 | 22/31 | - |
| Spearman | pace-only | 0.905 | 0.877 | -0.028 | 0.005 | -0.021 | 28/31 | - |
| Spearman | carry-forward | 0.905 | 0.844 | -0.061 | 0.015 | -0.055 | 27/31 | - |
| Spearman | stage A fixed | 0.905 | 0.898 | -0.007 | 0.004 | -0.006 | 21/31 | - |

**Stage A2 fix: PASS**.

## Diagnostics, one change at a time (explanation only)

Against `stage A fixed, time-based VSC` (fixed stage A with the same time-based VSC).

| Metric | Change from fixed stage A | Model MAE | Baseline MAE | Mean diff | SE | Median diff | Races better |
|---|---|---|---|---|---|---|---|
| PosMAE | offsets alone | 1.461 | 1.501 | -0.040 | 0.027 | 0.000 | 15/31 |
| PosMAE | traffic alone | 1.473 | 1.501 | -0.029 | 0.033 | 0.000 | 15/31 |
| PosMAE | A2 fix | 1.434 | 1.501 | -0.068 | 0.035 | -0.059 | 18/31 |
| GapMAE | offsets alone | 12.573 | 13.724 | -1.151 | 0.421 | -0.635 | 23/31 |
| GapMAE | traffic alone | 13.990 | 13.724 | 0.266 | 0.184 | 0.269 | 12/31 |
| GapMAE | A2 fix | 12.520 | 13.724 | -1.204 | 0.372 | -0.928 | 25/31 |

Slope of the finish gap error on the share of pre-cut usable laps within 2s of the car ahead (within race and cut; fixed stage A was 15.7s, first A2 19.4s):

| Model | Slope (s per share) | Within-race corr |
|---|---|---|
| A2 fix | 7.196 | 0.144 |
| offsets alone | 5.839 | 0.118 |
| stage A fixed, time-based VSC | 15.422 | 0.297 |
| traffic alone | 16.242 | 0.309 |

All variants, mean over races:

| Model | PosMAE | GapMAE | MidGapMAE |
|---|---|---|---|
| A2 fix | 1.434 | 12.520 | 8.787 |
| pace-only | 1.690 | 14.805 | 10.217 |
| carry-forward | 1.928 | 23.214 | 22.025 |
| stage A fixed | 1.498 | 13.830 | 9.492 |
| stage A fixed, time-based VSC | 1.501 | 13.724 | 9.474 |
| offsets alone | 1.461 | 12.573 | 9.090 |
| traffic alone | 1.473 | 13.990 | 9.335 |

## Per race (worst A2 fix gap error first)

| index | RaceId | Track | PosMAE A2 fix | PosMAE stage A fixed | PosMAE pace-only | PosMAE carry-forward | GapMAE A2 fix | GapMAE stage A fixed | GapMAE pace-only | GapMAE carry-forward |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 202301 | Bahrain | 0.588 | 0.529 | 0.824 | 1.529 | 43.494 | 50.318 | 49.260 | 13.049 |
| 1 | 202408 | Monaco | 1.062 | 0.625 | 0.812 | 0.625 | 30.312 | 24.591 | 31.313 | 4.748 |
| 2 | 202413 | Hungarian | 1.211 | 1.368 | 1.842 | 1.632 | 25.225 | 25.557 | 22.414 | 14.500 |
| 3 | 202315 | Singapore | 3.067 | 2.733 | 3.200 | 2.200 | 23.371 | 19.969 | 24.408 | 35.713 |
| 4 | 202317 | Qatar | 1.941 | 2.235 | 2.412 | 3.765 | 15.316 | 16.274 | 14.246 | 28.623 |
| 5 | 202403 | Australian | 0.938 | 1.000 | 1.312 | 1.500 | 14.601 | 18.384 | 14.764 | 37.704 |
| 6 | 202311 | Hungarian | 1.588 | 1.647 | 1.588 | 1.765 | 14.201 | 15.127 | 14.929 | 26.393 |
| 7 | 202309 | Austrian | 1.737 | 1.579 | 1.895 | 2.316 | 12.836 | 12.966 | 15.269 | 16.927 |
| 8 | 202411 | Austrian | 2.700 | 2.800 | 2.850 | 3.450 | 12.232 | 17.143 | 15.207 | 18.073 |
| 9 | 202312 | Belgian | 1.722 | 2.167 | 1.833 | 2.556 | 11.822 | 13.079 | 13.241 | 39.039 |
| 10 | 202402 | Saudi Arabian | 1.056 | 1.167 | 1.222 | 2.500 | 10.912 | 12.998 | 16.985 | 31.383 |
| 11 | 202321 | Las Vegas | 2.765 | 2.588 | 3.118 | 3.647 | 10.910 | 10.673 | 11.722 | 16.406 |
| 12 | 202319 | Mexico City | 1.211 | 1.344 | 1.378 | 2.100 | 10.670 | 10.807 | 14.116 | 21.363 |
| 13 | 202404 | Japanese | 1.294 | 1.294 | 1.353 | 1.353 | 10.605 | 14.029 | 11.442 | 12.494 |
| 14 | 202318 | United States | 1.733 | 1.867 | 2.333 | 1.467 | 10.568 | 14.348 | 13.674 | 24.023 |
| 15 | 202406 | Miami | 2.421 | 2.474 | 2.316 | 2.105 | 10.551 | 11.891 | 12.819 | 16.445 |
| 16 | 202401 | Bahrain | 1.000 | 1.250 | 1.200 | 2.200 | 10.484 | 14.337 | 9.659 | 15.693 |
| 17 | 202322 | Abu Dhabi | 1.263 | 1.263 | 2.632 | 1.895 | 10.440 | 8.680 | 16.347 | 27.189 |
| 18 | 202307 | Spanish | 1.400 | 1.550 | 1.700 | 2.200 | 10.400 | 11.007 | 10.947 | 24.663 |
| 19 | 202410 | Spanish | 1.050 | 1.150 | 1.400 | 2.000 | 9.376 | 10.112 | 15.018 | 15.929 |
| 20 | 202405 | Chinese | 1.235 | 1.588 | 1.765 | 1.412 | 8.984 | 9.341 | 10.459 | 26.274 |
| 21 | 202305 | Miami | 1.500 | 1.500 | 2.150 | 1.950 | 8.467 | 9.395 | 12.531 | 29.984 |
| 22 | 202414 | Belgian | 1.500 | 1.611 | 1.556 | 1.667 | 8.250 | 10.295 | 10.134 | 23.209 |
| 23 | 202415 | Dutch | 1.100 | 1.100 | 1.250 | 1.950 | 8.083 | 8.753 | 9.719 | 17.754 |
| 24 | 202316 | Japanese | 0.933 | 0.867 | 0.867 | 1.067 | 7.798 | 9.147 | 8.456 | 27.737 |
| 25 | 202302 | Saudi Arabian | 1.333 | 1.833 | 1.722 | 1.278 | 7.562 | 9.045 | 9.438 | 32.153 |
| 26 | 202407 | Emilia Romagna | 1.158 | 1.368 | 1.474 | 1.474 | 7.437 | 10.935 | 17.231 | 16.261 |
| 27 | 202320 | São Paulo | 0.429 | 0.429 | 0.500 | 0.714 | 7.068 | 11.070 | 8.916 | 23.926 |
| 28 | 202304 | Azerbaijan | 0.444 | 0.333 | 0.556 | 1.833 | 6.430 | 8.067 | 13.163 | 42.026 |
| 29 | 202314 | Italian | 0.944 | 1.000 | 1.222 | 1.556 | 5.997 | 6.738 | 7.624 | 30.010 |
| 30 | 202310 | British | 2.118 | 2.176 | 2.118 | 2.059 | 3.705 | 3.650 | 3.515 | 9.928 |

## Worst races: largest per-car finish gap errors (A2 fix)

- 202301: GAS +69.3s, BOT +55.3s, TSU +54.6s, STR +54.5s
- 202408: HAM +76.6s, VER +68.8s, RUS +41.6s, LEC +12.8s
- 202413: PER +63.2s, RUS +62.0s, ALO +40.0s, STR +29.5s
- 202315: ALO -54.3s, HUL -54.2s, ZHO -50.2s, MAG -29.0s
- 202317: GAS -30.2s, NOR +24.4s, BOT +20.8s, ALB -14.2s
- 202403: ALO -42.3s, HUL +21.5s, NOR +19.4s, LEC +12.9s
