# DRY RUN on training races: NOT a holdout result

> **DRY RUN. NOT A HOLDOUT RESULT.** These are training races the frozen simulator was fitted on, so the numbers say nothing about how good it is. They only show that the script runs.

4 races, cuts at 25% and 50%, 1000 runs. Protocol: notes/phase2_holdout_2025.md.

## DRY RUN: Main check

| Rule | Result |
|---|---|
| Position coverage | INCONCLUSIVE |
| Finish-gap coverage | INCONCLUSIVE |
| Positions (a) | PASS |
| Positions (b) | INCONCLUSIVE |
| Finish gaps (a) | PASS |
| Finish gaps (b) | INCONCLUSIVE |
| **All rules together** | **INCONCLUSIVE** |

| Check | Level | Coverage | 95% interval (by race) | Limits | Result |
|---|---|---|---|---|---|
| Position coverage | 50% | 0.586 | 0.435 to 0.737 | 0.42-0.58 | INCONCLUSIVE |
| Position coverage | 80% | 0.841 | 0.730 to 0.952 | 0.74-0.86 | PASS |
| Position coverage | 95% | 0.962 | 0.908 to 1.000 | 0.91-0.99 | PASS |
| Finish-gap coverage | 50% | 0.581 | 0.334 to 0.827 | 0.42-0.58 | INCONCLUSIVE |
| Finish-gap coverage | 80% | 0.925 | 0.805 to 1.000 | 0.74-0.86 | INCONCLUSIVE |
| Finish-gap coverage | 95% | 0.968 | 0.879 to 1.000 | 0.91-0.99 | PASS |

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Positions (a): against A2 | 0.0486 | 0.0597 | -0.0111 (-0.0284 to +0.0062) | more than 2 SE (0.0108): PASS | 4/4 (40%-100%): PASS | PASS |
| Positions (b): against A2 + past errors | 0.0486 | 0.0475 | +0.0011 (-0.0098 to +0.0120) | upper bound below +0.0024 | 2/4 | INCONCLUSIVE |
| Finish gaps (a): against A2 | 7.4456 | 9.4982 | -2.0525 (-4.7513 to +0.6463) | more than 2 SE (1.6961): PASS | 4/4 (40%-100%): PASS | PASS |
| Finish gaps (b): against A2 + past errors | 7.4456 | 6.8371 | +0.6086 (-0.7277 to +1.9449) | upper bound below +0.3419 | 1/4 | INCONCLUSIVE |

## DRY RUN: Against carrying the cut forward (reported on its own)

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Positions: against carry-forward + past errors | 0.0486 | 0.0786 | -0.0300 (-0.0456 to -0.0144) | more than 2 SE (0.0098): PASS | 4/4 (40%-100%): PASS | PASS |
| Finish gaps: against carry-forward + past errors | 7.4456 | 9.7081 | -2.2625 (-4.6497 to +0.1247) | more than 2 SE (1.5002): PASS | 4/4 (40%-100%): PASS | PASS |

## DRY RUN: Undercut check

6 scored pairs in 3 races; 35 others not scored.

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Brier: against the base rate | 0.0743 | 0.1582 | -0.0839 (-0.1295 to -0.0382) | more than 2 SE (0.0212): PASS | 3/3 (29%-100%): PASS | PASS |
| Brier: against gap-only | 0.0743 | 0.2533 | -0.1790 (-0.6314 to +0.2733) | upper bound below +0.0127 | 3/3 | INCONCLUSIVE |

**Undercut check: INCONCLUSIVE (underpowered: fewer than 15 races).** Undercut and track-position answers stay closed.

## DRY RUN: By cut (information)

Cut 25%:

| Check | Level | Coverage | 95% interval (by race) | Limits | Result |
|---|---|---|---|---|---|
| Position coverage | 50% | 0.671 | 0.397 to 0.945 | 0.42-0.58 | INCONCLUSIVE |
| Position coverage | 80% | 0.899 | 0.836 to 0.961 | 0.74-0.86 | INCONCLUSIVE |
| Position coverage | 95% | 0.962 | 0.921 to 1.000 | 0.91-0.99 | PASS |
| Finish-gap coverage | 50% | 0.583 | 0.347 to 0.819 | 0.42-0.58 | INCONCLUSIVE |
| Finish-gap coverage | 80% | 0.979 | 0.910 to 1.000 | 0.74-0.86 | FAIL |
| Finish-gap coverage | 95% | 1.000 | 1.000 to 1.000 | 0.91-0.99 | FAIL |

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Positions (a): against A2 | 0.0475 | 0.0525 | -0.0049 (-0.0189 to +0.0090) | more than 2 SE (0.0087): INCONCLUSIVE | 3/4 (19%-99%): PASS | INCONCLUSIVE |
| Positions (b): against A2 + past errors | 0.0475 | 0.0427 | +0.0048 (-0.0031 to +0.0127) | upper bound below +0.0021 | 1/4 | INCONCLUSIVE |
| Finish gaps (a): against A2 | 7.5490 | 9.2306 | -1.6815 (-2.8541 to -0.5090) | more than 2 SE (0.7369): PASS | 4/4 (40%-100%): PASS | PASS |
| Finish gaps (b): against A2 + past errors | 7.5490 | 6.8135 | +0.7356 (-1.4957 to +2.9668) | upper bound below +0.3407 | 1/4 | INCONCLUSIVE |

Cut 50%:

| Check | Level | Coverage | 95% interval (by race) | Limits | Result |
|---|---|---|---|---|---|
| Position coverage | 50% | 0.500 | 0.217 to 0.783 | 0.42-0.58 | PASS |
| Position coverage | 80% | 0.782 | 0.503 to 1.000 | 0.74-0.86 | PASS |
| Position coverage | 95% | 0.962 | 0.881 to 1.000 | 0.91-0.99 | PASS |
| Finish-gap coverage | 50% | 0.578 | 0.218 to 0.938 | 0.42-0.58 | PASS |
| Finish-gap coverage | 80% | 0.867 | 0.573 to 1.000 | 0.74-0.86 | INCONCLUSIVE |
| Finish-gap coverage | 95% | 0.933 | 0.745 to 1.000 | 0.91-0.99 | PASS |

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Positions (a): against A2 | 0.0496 | 0.0669 | -0.0173 (-0.0538 to +0.0193) | more than 2 SE (0.0229): INCONCLUSIVE | 3/4 (19%-99%): PASS | INCONCLUSIVE |
| Positions (b): against A2 + past errors | 0.0496 | 0.0523 | -0.0026 (-0.0215 to +0.0162) | upper bound below +0.0026 | 2/4 | INCONCLUSIVE |
| Finish gaps (a): against A2 | 7.3422 | 9.7657 | -2.4235 (-7.1148 to +2.2678) | more than 2 SE (2.9482): INCONCLUSIVE | 4/4 (40%-100%): PASS | INCONCLUSIVE |
| Finish gaps (b): against A2 + past errors | 7.3422 | 6.8607 | +0.4816 (-1.7958 to +2.7589) | upper bound below +0.3430 | 1/4 | INCONCLUSIVE |

## DRY RUN: Races

2023 Mexico City, 2024 Bahrain, 2024 Emilia Romagna, 2024 Spanish.

Race-cuts dropped (red flag on the cut lap): none. Cars left out (missing plan lap): none.
