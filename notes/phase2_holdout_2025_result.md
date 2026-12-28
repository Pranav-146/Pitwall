# 2025 holdout result

16 races, cuts at 25% and 50%, 1000 runs. Protocol: notes/phase2_holdout_2025.md.

## Main check

| Rule | Result |
|---|---|
| Position coverage | PASS |
| Finish-gap coverage | INCONCLUSIVE |
| Positions (a) | PASS |
| Positions (b) | PASS |
| Finish gaps (a) | PASS |
| Finish gaps (b) | PASS |
| **All rules together** | **INCONCLUSIVE** |

| Check | Level | Coverage | 95% interval (by race) | Limits | Result |
|---|---|---|---|---|---|
| Position coverage | 50% | 0.574 | 0.497 to 0.651 | 0.42-0.58 | PASS |
| Position coverage | 80% | 0.848 | 0.792 to 0.904 | 0.74-0.86 | PASS |
| Position coverage | 95% | 0.965 | 0.947 to 0.983 | 0.91-0.99 | PASS |
| Finish-gap coverage | 50% | 0.563 | 0.480 to 0.646 | 0.42-0.58 | PASS |
| Finish-gap coverage | 80% | 0.868 | 0.811 to 0.925 | 0.74-0.86 | INCONCLUSIVE |
| Finish-gap coverage | 95% | 0.965 | 0.931 to 1.000 | 0.91-0.99 | PASS |

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Positions (a): against A2 | 0.0735 | 0.1047 | -0.0312 (-0.0425 to -0.0199) | more than 2 SE (0.0106): PASS | 15/16 (70%-100%): PASS | PASS |
| Positions (b): against A2 + past errors | 0.0735 | 0.0810 | -0.0075 (-0.0136 to -0.0014) | upper bound below +0.0040 | 13/16 | PASS |
| Finish gaps (a): against A2 | 8.9316 | 12.6102 | -3.6786 (-5.2617 to -2.0955) | more than 2 SE (1.4855): PASS | 14/16 (62%-98%): PASS | PASS |
| Finish gaps (b): against A2 + past errors | 8.9316 | 9.8201 | -0.8885 (-2.0612 to +0.2843) | upper bound below +0.4910 | 11/16 | PASS |

## Against carrying the cut forward (reported on its own)

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Positions: against carry-forward + past errors | 0.0735 | 0.1072 | -0.0337 (-0.0449 to -0.0225) | more than 2 SE (0.0105): PASS | 15/16 (70%-100%): PASS | PASS |
| Finish gaps: against carry-forward + past errors | 8.9316 | 13.8483 | -4.9167 (-7.8107 to -2.0228) | more than 2 SE (2.7154): PASS | 15/16 (70%-100%): PASS | PASS |

## Undercut check

38 scored pairs in 15 races; 81 others not scored.

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Brier: against the base rate | 0.2141 | 0.2602 | -0.0462 (-0.1064 to +0.0141) | more than 2 SE (0.0562): INCONCLUSIVE | 9/15 (32%-84%): PASS | INCONCLUSIVE |
| Brier: against gap-only | 0.2141 | 0.2465 | -0.0324 (-0.1220 to +0.0572) | upper bound below +0.0123 | 7/15 | INCONCLUSIVE |

**Undercut check: INCONCLUSIVE.** Undercut and track-position answers stay closed.

## By cut (information)

Cut 25%:

| Check | Level | Coverage | 95% interval (by race) | Limits | Result |
|---|---|---|---|---|---|
| Position coverage | 50% | 0.586 | 0.513 to 0.659 | 0.42-0.58 | INCONCLUSIVE |
| Position coverage | 80% | 0.861 | 0.817 to 0.905 | 0.74-0.86 | INCONCLUSIVE |
| Position coverage | 95% | 0.974 | 0.959 to 0.988 | 0.91-0.99 | PASS |
| Finish-gap coverage | 50% | 0.576 | 0.485 to 0.666 | 0.42-0.58 | PASS |
| Finish-gap coverage | 80% | 0.879 | 0.819 to 0.938 | 0.74-0.86 | INCONCLUSIVE |
| Finish-gap coverage | 95% | 0.978 | 0.957 to 1.000 | 0.91-0.99 | PASS |

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Positions (a): against A2 | 0.0799 | 0.1147 | -0.0348 (-0.0491 to -0.0206) | more than 2 SE (0.0134): PASS | 14/16 (62%-98%): PASS | PASS |
| Positions (b): against A2 + past errors | 0.0799 | 0.0869 | -0.0070 (-0.0160 to +0.0021) | upper bound below +0.0043 | 11/16 | PASS |
| Finish gaps (a): against A2 | 9.4051 | 14.0839 | -4.6788 (-7.2665 to -2.0911) | more than 2 SE (2.4281): PASS | 14/16 (62%-98%): PASS | PASS |
| Finish gaps (b): against A2 + past errors | 9.4051 | 10.7989 | -1.3938 (-3.1186 to +0.3309) | upper bound below +0.5399 | 12/16 | PASS |

Cut 50%:

| Check | Level | Coverage | 95% interval (by race) | Limits | Result |
|---|---|---|---|---|---|
| Position coverage | 50% | 0.561 | 0.467 to 0.655 | 0.42-0.58 | PASS |
| Position coverage | 80% | 0.834 | 0.759 to 0.910 | 0.74-0.86 | PASS |
| Position coverage | 95% | 0.956 | 0.928 to 0.984 | 0.91-0.99 | PASS |
| Finish-gap coverage | 50% | 0.550 | 0.438 to 0.661 | 0.42-0.58 | PASS |
| Finish-gap coverage | 80% | 0.857 | 0.786 to 0.928 | 0.74-0.86 | PASS |
| Finish-gap coverage | 95% | 0.952 | 0.896 to 1.000 | 0.91-0.99 | PASS |

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Positions (a): against A2 | 0.0671 | 0.0946 | -0.0276 (-0.0385 to -0.0166) | more than 2 SE (0.0103): PASS | 15/16 (70%-100%): PASS | PASS |
| Positions (b): against A2 + past errors | 0.0671 | 0.0750 | -0.0080 (-0.0131 to -0.0028) | upper bound below +0.0038 | 13/16 | PASS |
| Finish gaps (a): against A2 | 8.4582 | 11.1366 | -2.6784 (-3.7043 to -1.6525) | more than 2 SE (0.9627): PASS | 16/16 (79%-100%): PASS | PASS |
| Finish gaps (b): against A2 + past errors | 8.4582 | 8.8413 | -0.3831 (-1.4815 to +0.7152) | upper bound below +0.4421 | 9/16 | INCONCLUSIVE |

## Races

2025 Chinese, 2025 Japanese, 2025 Bahrain, 2025 Saudi Arabian, 2025 Emilia Romagna, 2025 Spanish, 2025 Austrian, 2025 Hungarian, 2025 Dutch, 2025 Italian, 2025 Azerbaijan, 2025 Singapore, 2025 United States, 2025 Mexico City, 2025 São Paulo, 2025 Abu Dhabi.

Race-cuts dropped (red flag on the cut lap): none. Cars left out (missing plan lap): none.
