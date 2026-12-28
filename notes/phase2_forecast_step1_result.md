# Forecast mode, step 1 result: the stop model on its own

30 dry training races (no Qatar 2023), cuts at 25% and 50%, 1000 runs, everything fitted without the race being forecast. Rules in notes/phase2_forecast_step1.md, committed before the model was fitted. Scored once.

**Step 1: FAIL.**

## The rule

| Check | Model | Baseline | Difference | SE | Better in | Rule |
|---|---|---|---|---|---|---|
| Next stop, MAE in laps, against A (fixed rule) | 5.707 | 6.302 | -0.5944 | 0.2532 | 16/30 | FAIL |
| Next stop, MAE in laps, against B (median next stop) | 5.707 | 7.386 | -1.6787 | 0.4738 | 25/30 | pass |
| Stops again, Brier, against the other races' share | 0.1306 | 0.1633 | -0.0327 | 0.0094 | 28/30 | pass |

| Next-stop coverage (randomised PIT) | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| 1128 car-cuts | 0.465 | 0.768 | 0.933 | ±8/±6/±4: pass |

Scored: 743 green next stops, 1102 cars for "stops again", 1128 for coverage (26 cut off by a retirement or red flag).

## Information only

### Cut 25% on its own

| Check | Model | Baseline | Difference | SE | Better in | Rule |
|---|---|---|---|---|---|---|
| Next stop, MAE in laps, against A (fixed rule) | 6.588 | 6.813 | -0.2253 | 0.2541 | 16/30 | FAIL |
| Next stop, MAE in laps, against B (median next stop) | 6.588 | 9.406 | -2.8180 | 0.6682 | 26/30 | pass |
| Stops again, Brier, against the other races' share | 0.08061 | 0.08881 | -0.0082 | 0.0096 | 12/30 | FAIL |

| Next-stop coverage (randomised PIT) | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| 570 car-cuts | 0.456 | 0.747 | 0.923 | ±8/±6/±4: pass |

Scored: 432 green next stops, 558 cars for "stops again", 570 for coverage (12 cut off by a retirement or red flag).

### Cut 50% on its own

| Check | Model | Baseline | Difference | SE | Better in | Rule |
|---|---|---|---|---|---|---|
| Next stop, MAE in laps, against A (fixed rule) | 4.758 | 5.995 | -1.2371 | 0.3537 | 21/29 | pass |
| Next stop, MAE in laps, against B (median next stop) | 4.758 | 4.982 | -0.2236 | 0.4413 | 18/29 | FAIL |
| Stops again, Brier, against the other races' share | 0.1822 | 0.2408 | -0.0586 | 0.0153 | 27/30 | pass |

| Next-stop coverage (randomised PIT) | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| 558 car-cuts | 0.473 | 0.789 | 0.943 | ±8/±6/±4: pass |

Scored: 311 green next stops, 544 cars for "stops again", 558 for coverage (14 cut off by a retirement or red flag).

### Without Mexico 2023

| Check | Model | Baseline | Difference | SE | Better in | Rule |
|---|---|---|---|---|---|---|
| Next stop, MAE in laps, against A (fixed rule) | 5.782 | 6.335 | -0.5528 | 0.2585 | 15/29 | FAIL |
| Next stop, MAE in laps, against B (median next stop) | 5.782 | 7.466 | -1.6837 | 0.4904 | 24/29 | pass |
| Stops again, Brier, against the other races' share | 0.1307 | 0.1615 | -0.0308 | 0.0096 | 27/29 | pass |

| Next-stop coverage (randomised PIT) | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| 1091 car-cuts | 0.463 | 0.764 | 0.932 | ±8/±6/±4: pass |

Scored: 728 green next stops, 1072 cars for "stops again", 1091 for coverage (19 cut off by a retirement or red flag).

### Coverage without the cars that were cut off

| 50% | 80% | 95% |
|---|---|---|
| 0.466 | 0.769 | 0.933 |

### PIT histogram (share in each tenth; 0.100 is ideal)

| Cut | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 |
|---|---|---|---|---|---|---|---|---|---|---|
| 25% | 0.119 | 0.114 | 0.096 | 0.126 | 0.086 | 0.088 | 0.070 | 0.088 | 0.079 | 0.133 |
| 50% | 0.095 | 0.133 | 0.125 | 0.115 | 0.084 | 0.066 | 0.086 | 0.108 | 0.072 | 0.116 |

### Stops after the cut

Cars that ran to the end, in races with no red flag after the cut.

| Cut | Cars | Stops per car: actual | model | fixed rule (A) | Stops under SC/VSC: actual | model |
|---|---|---|---|---|---|---|
| 25% | 518 | 1.26 | 1.29 | 1.22 | 10.0% | 12.2% |
| 50% | 533 | 0.66 | 0.69 | 0.60 | 5.7% | 14.3% |

### Cars that stop again

| Cut | Actual share | Model | Fixed rule (A) |
|---|---|---|---|
| 25% | 0.909 | 0.913 | 0.991 |
| 50% | 0.632 | 0.632 | 0.603 |

### Fitted model (over the 30 fits, standardised inputs)

| Input | Mean coefficient | Range |
|---|---|---|
| intercept | -4.66 | -4.76 to -4.61 |
| age ratio | +4.01 | +3.85 to +4.17 |
| age ratio squared | -2.68 | -2.80 to -2.49 |
| reach | +0.14 | +0.02 to +0.33 |
| laps left share | +0.48 | +0.30 to +0.80 |
| last ten laps | +0.62 | +0.57 to +0.77 |
| SC | +0.44 | +0.37 to +0.45 |
| VSC | +0.09 | +0.06 to +0.11 |
| needs compound | -0.31 | -0.53 to -0.24 |
| needs compound x distance done | +0.41 | +0.35 to +0.47 |

### Per race (MAE in laps, both cuts)

| Race | Track | Model | A | B |
|---|---|---|---|---|
| 202301 | Bahrain | 5.7 | 4.2 | 4.7 |
| 202302 | Saudi Arabian | 9.7 | 9.5 | 17.8 |
| 202304 | Azerbaijan | 16.4 | 17.0 | 17.1 |
| 202305 | Miami | 6.9 | 8.3 | 9.0 |
| 202307 | Spanish | 3.7 | 4.1 | 6.1 |
| 202309 | Austrian | 4.8 | 4.2 | 9.6 |
| 202310 | British | 6.0 | 7.4 | 5.4 |
| 202311 | Hungarian | 3.2 | 3.0 | 7.0 |
| 202312 | Belgian | 2.7 | 3.9 | 5.0 |
| 202314 | Italian | 2.9 | 5.3 | 4.3 |
| 202315 | Singapore | 10.5 | 12.7 | 7.2 |
| 202316 | Japanese | 2.9 | 2.7 | 4.1 |
| 202318 | United States | 3.4 | 2.3 | 4.4 |
| 202319 | Mexico City | 3.5 | 5.3 | 5.1 |
| 202320 | São Paulo | 3.8 | 6.2 | 6.9 |
| 202321 | Las Vegas | 3.7 | 2.8 | 5.2 |
| 202322 | Abu Dhabi | 3.6 | 2.8 | 6.3 |
| 202401 | Bahrain | 2.2 | 2.0 | 5.0 |
| 202402 | Saudi Arabian | 11.7 | 15.6 | 11.8 |
| 202403 | Australian | 3.6 | 5.8 | 6.8 |
| 202404 | Japanese | 3.7 | 3.6 | 3.0 |
| 202405 | Chinese | 5.0 | 4.0 | 6.0 |
| 202406 | Miami | 8.0 | 8.3 | 9.0 |
| 202407 | Emilia Romagna | 4.9 | 7.3 | 5.0 |
| 202408 | Monaco | 20.2 | 22.1 | 14.8 |
| 202410 | Spanish | 3.0 | 3.7 | 6.3 |
| 202411 | Austrian | 3.6 | 2.2 | 10.0 |
| 202413 | Hungarian | 3.6 | 3.5 | 7.2 |
| 202414 | Belgian | 3.9 | 3.1 | 5.9 |
| 202415 | Dutch | 4.6 | 6.2 | 5.6 |
