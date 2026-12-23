# Phase 2 stage A fix attempt: total wear non-decreasing in tyre age: deterministic replay (hindsight mode)

Dry training races, cuts at 25% and 50% distance, each race the mean of its two cuts. Hindsight mode: actual stops, compounds, tyre ages and SC/VSC/red timeline; everything else predicted. Tyre model fitted without the race (other 34 training races), components without it (other 30 dry training races). Position error over classified finishers running at the cut; gap error over lead-lap finishers (at a red flag after the cut: all running cars, scored at the flag). Negative difference = replay better.

## Against the baselines

Spearman differences are sign-flipped so negative = replay better.

| Metric | Baseline | Replay | Baseline value | Mean diff | SE | Median diff | Races better | Rule |
|---|---|---|---|---|---|---|---|---|
| PosMAE | pace-only | 1.480 | 1.660 | -0.180 | 0.057 | -0.150 | 23/31 | pass |
| PosMAE | carry-forward | 1.480 | 1.917 | -0.437 | 0.101 | -0.450 | 24/31 | pass |
| GapMAE | pace-only | 13.859 | 14.829 | -0.970 | 0.550 | -0.272 | 17/31 | FAIL |
| GapMAE | carry-forward | 13.859 | 23.138 | -9.280 | 2.486 | -11.265 | 26/31 | pass |
| MidGapMAE | pace-only | 9.517 | 10.056 | -0.539 | 0.310 | -0.583 | 20/31 | - |
| MidGapMAE | carry-forward | 9.517 | 21.361 | -11.845 | 2.133 | -12.173 | 28/31 | - |
| Spearman | pace-only | 0.897 | 0.880 | -0.018 | 0.005 | -0.013 | 23/31 | - |
| Spearman | carry-forward | 0.897 | 0.845 | -0.052 | 0.014 | -0.053 | 24/31 | - |

**Stage A: FAIL** (rule: both baselines beaten on position and finish gap error by more than 2 SE, in at least 60% of races).

## Per race (sorted by replay gap error, worst first)

SC / VSC = laps under each after the 25% cut; Red = red flag after a cut.

| index | RaceId | Track | PosMAE carry-forward | PosMAE pace-only | PosMAE replay | GapMAE carry-forward | GapMAE pace-only | GapMAE replay | MidGapMAE carry-forward | MidGapMAE pace-only | MidGapMAE replay | SC | VSC | Red | LeadLap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 202301 | Bahrain | 1.529 | 1.000 | 0.529 | 13.049 | 48.181 | 50.321 | 13.335 | 39.736 | 37.469 | 0 | 2 | False | 11.000 |
| 1 | 202413 | Hungarian | 1.632 | 1.842 | 1.368 | 14.500 | 22.414 | 25.555 | 13.724 | 13.320 | 15.731 | 0 | 0 | False | 11.000 |
| 2 | 202408 | Monaco | 0.625 | 0.812 | 0.625 | 4.748 | 31.313 | 24.590 | 41.247 | 18.109 | 15.894 | 0 | 0 | False | 7.000 |
| 3 | 202315 | Singapore | 2.200 | 2.800 | 2.667 | 35.480 | 20.877 | 19.542 | 25.312 | 12.679 | 10.693 | 3 | 2 | False | 15.000 |
| 4 | 202411 | Austrian | 3.450 | 2.900 | 2.850 | 18.073 | 15.851 | 19.099 | 16.088 | 11.850 | 7.286 | 0 | 1 | False | 12.000 |
| 5 | 202403 | Australian | 1.500 | 1.250 | 1.000 | 37.704 | 21.521 | 18.382 | 18.290 | 8.797 | 5.785 | 0 | 3 | False | 9.000 |
| 6 | 202317 | Qatar | 3.765 | 2.412 | 2.235 | 28.623 | 14.484 | 16.608 | 24.550 | 10.846 | 12.778 | 0 | 0 | False | 13.000 |
| 7 | 202311 | Hungarian | 1.765 | 1.588 | 1.647 | 26.393 | 14.929 | 15.128 | 16.342 | 9.508 | 9.135 | 0 | 0 | False | 9.000 |
| 8 | 202318 | United States | 1.467 | 2.333 | 1.867 | 24.023 | 13.674 | 14.348 | 12.167 | 9.324 | 9.652 | 0 | 0 | False | 12.000 |
| 9 | 202401 | Bahrain | 2.200 | 1.200 | 1.250 | 15.693 | 9.659 | 14.346 | 20.544 | 8.904 | 11.152 | 0 | 0 | False | 10.000 |
| 10 | 202404 | Japanese | 1.353 | 1.353 | 1.294 | 12.494 | 11.442 | 14.028 | 16.584 | 11.990 | 14.484 | 0 | 0 | False | 9.000 |
| 11 | 202309 | Austrian | 2.316 | 1.895 | 1.526 | 16.927 | 15.240 | 13.738 | 21.338 | 7.497 | 6.648 | 0 | 0 | False | 11.000 |
| 12 | 202312 | Belgian | 2.556 | 1.833 | 2.167 | 39.039 | 13.241 | 13.080 | 14.949 | 8.444 | 7.861 | 0 | 0 | False | 18.000 |
| 13 | 202402 | Saudi Arabian | 2.500 | 1.222 | 1.167 | 31.383 | 16.985 | 12.986 | 36.104 | 7.737 | 6.580 | 0 | 0 | False | 12.000 |
| 14 | 202406 | Miami | 2.105 | 2.263 | 2.474 | 16.445 | 12.415 | 11.448 | 21.391 | 6.764 | 5.915 | 5 | 1 | False | 19.000 |
| 15 | 202319 | Mexico City | 2.100 | 1.378 | 1.344 | 21.363 | 14.401 | 11.133 | 7.777 | 19.495 | 19.911 | 0 | 0 | True | 16.500 |
| 16 | 202320 | São Paulo | 0.714 | 0.500 | 0.429 | 23.926 | 8.916 | 11.084 | 36.120 | 5.676 | 5.963 | 0 | 0 | False | 9.000 |
| 17 | 202307 | Spanish | 2.200 | 1.700 | 1.550 | 24.663 | 10.947 | 11.026 | 34.562 | 6.997 | 6.437 | 0 | 0 | False | 12.000 |
| 18 | 202407 | Emilia Romagna | 1.474 | 1.474 | 1.368 | 16.261 | 17.231 | 10.932 | 27.944 | 6.407 | 8.577 | 0 | 0 | False | 9.000 |
| 19 | 202321 | Las Vegas | 3.412 | 3.235 | 2.647 | 15.425 | 12.054 | 10.468 | 10.458 | 5.116 | 4.874 | 3 | 0 | False | 17.000 |
| 20 | 202414 | Belgian | 1.667 | 1.556 | 1.611 | 23.209 | 10.134 | 10.300 | 14.644 | 7.168 | 5.571 | 0 | 0 | False | 18.000 |
| 21 | 202410 | Spanish | 2.000 | 1.400 | 1.150 | 15.929 | 15.018 | 10.108 | 20.358 | 9.017 | 8.134 | 0 | 0 | False | 11.000 |
| 22 | 202316 | Japanese | 1.067 | 0.733 | 0.867 | 27.737 | 9.105 | 9.575 | 13.316 | 11.039 | 7.696 | 0 | 1 | False | 10.000 |
| 23 | 202405 | Chinese | 1.412 | 1.765 | 1.588 | 26.274 | 10.459 | 9.346 | 14.450 | 5.227 | 6.044 | 10 | 0 | False | 17.000 |
| 24 | 202302 | Saudi Arabian | 1.222 | 1.611 | 1.778 | 31.244 | 9.178 | 9.247 | 19.715 | 8.102 | 7.542 | 3 | 0 | False | 17.000 |
| 25 | 202305 | Miami | 1.950 | 2.150 | 1.500 | 29.984 | 12.064 | 9.043 | 32.094 | 7.072 | 6.261 | 0 | 0 | False | 18.000 |
| 26 | 202415 | Dutch | 1.950 | 1.250 | 1.100 | 17.754 | 9.719 | 8.734 | 34.303 | 11.164 | 9.000 | 0 | 0 | False | 8.000 |
| 27 | 202304 | Azerbaijan | 1.833 | 0.556 | 0.333 | 42.026 | 13.163 | 8.070 | 27.894 | 7.412 | 6.412 | 1 | 0 | False | 16.000 |
| 28 | 202322 | Abu Dhabi | 1.842 | 2.684 | 1.316 | 26.701 | 15.482 | 7.976 | 12.265 | 8.331 | 9.052 | 0 | 0 | False | 17.000 |
| 29 | 202314 | Italian | 1.556 | 0.636 | 0.455 | 30.010 | 5.969 | 5.697 | 25.181 | 6.529 | 4.973 | 0 | 0 | False | 9.000 |
| 30 | 202310 | British | 2.059 | 2.118 | 2.176 | 10.211 | 3.621 | 3.679 | 19.156 | 1.479 | 1.513 | 6 | 0 | False | 17.000 |

## Worst races: largest per-car finish gap errors (replay)

- 202301: GAS +84.8s, TSU +73.9s, ALB +63.4s, BOT +58.3s
- 202413: PER +64.5s, RUS +62.2s, ALO +36.2s, STR +27.4s
- 202408: HAM +67.9s, VER +61.2s, RUS +32.5s, PIA -5.5s
- 202315: ZHO -53.7s, ALO -45.7s, HUL -43.8s, HAM +25.2s
- 202411: VER -37.3s, PIA +27.9s, RIC +26.7s, MAG +21.9s
