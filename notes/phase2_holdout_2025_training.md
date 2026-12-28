# Training-race numbers for the 2025 protocol

From the saved recheck 1 runs (31 dry training races, stage C settings). Nothing rerun. Past errors come from the other races.

## Recheck 1 under the holdout's own rules and wording

| Check | Level | Coverage | 95% interval (by race) | Limits | Result |
|---|---|---|---|---|---|
| Position coverage | 50% | 0.538 | 0.490 to 0.586 | 0.42-0.58 | PASS |
| Position coverage | 80% | 0.827 | 0.795 to 0.859 | 0.74-0.86 | PASS |
| Position coverage | 95% | 0.971 | 0.960 to 0.981 | 0.91-0.99 | PASS |
| Finish-gap coverage | 50% | 0.569 | 0.512 to 0.627 | 0.42-0.58 | PASS |
| Finish-gap coverage | 80% | 0.828 | 0.770 to 0.886 | 0.74-0.86 | PASS |
| Finish-gap coverage | 95% | 0.940 | 0.902 to 0.977 | 0.91-0.99 | PASS |

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Positions (a): against A2 | 0.0688 | 0.0981 | -0.0293 (-0.0370 to -0.0216) | more than 2 SE (0.0075): PASS | 30/31 (83%-100%): PASS | PASS |
| Positions (b): against A2 + past errors | 0.0688 | 0.0744 | -0.0056 (-0.0099 to -0.0013) | upper bound below +0.0037 | 21/31 | PASS |
| Finish gaps (a): against A2 | 9.2251 | 12.5195 | -3.2944 (-4.3400 to -2.2488) | more than 2 SE (1.0240): PASS | 31/31 (89%-100%): PASS | PASS |
| Finish gaps (b): against A2 + past errors | 9.2251 | 9.6982 | -0.4731 (-1.1754 to +0.2292) | upper bound below +0.4849 | 19/31 | PASS |

All rules together: PASS.

## Against carrying the cut forward, plus past errors

| Rule | Simulator | Baseline | Difference (95% interval) | Size | Better in | Result |
|---|---|---|---|---|---|---|
| Positions: against carry-forward + past errors | 0.0688 | 0.0941 | -0.0254 (-0.0310 to -0.0197) | more than 2 SE (0.0055): PASS | 30/31 (83%-100%): PASS | PASS |
| Finish gaps: against carry-forward + past errors | 9.2251 | 12.3706 | -3.1455 (-5.8958 to -0.3952) | more than 2 SE (2.6933): PASS | 26/31 (66%-95%): PASS | PASS |

## Chance of each outcome

20,000 resamples of whole races from the 31. Each cell is PASS / INCONCLUSIVE / FAIL.

| Rule | 20 races | 15 races |
|---|---|---|
| Position coverage | 0.91 / 0.09 / 0.00 | 0.86 / 0.14 / 0.00 |
| Finish-gap coverage | 0.50 / 0.48 / 0.02 | 0.45 / 0.53 / 0.02 |
| Positions (a) | 1.00 / 0.00 / 0.00 | 1.00 / 0.00 / 0.00 |
| Positions (b) | 1.00 / 0.00 / 0.00 | 0.97 / 0.03 / 0.00 |
| Finish gaps (a) | 1.00 / 0.00 / 0.00 | 1.00 / 0.00 / 0.00 |
| Finish gaps (b) | 0.66 / 0.34 / 0.00 | 0.48 / 0.52 / 0.00 |
| All rules together | 0.32 / 0.66 / 0.02 | 0.20 / 0.77 / 0.03 |
| Positions: carry-forward comparison | 1.00 / 0.00 / 0.00 | 1.00 / 0.00 / 0.00 |
| Finish gaps: carry-forward comparison | 0.51 / 0.49 / 0.00 | 0.44 / 0.56 / 0.00 |
| Position coverage, 50% alone | 0.93 / 0.07 / 0.00 | 0.90 / 0.10 / 0.00 |
| Position coverage, 80% alone | 0.96 / 0.04 / 0.00 | 0.93 / 0.07 / 0.00 |
| Position coverage, 95% alone | 1.00 / 0.00 / 0.00 | 1.00 / 0.00 / 0.00 |
| Finish-gap coverage, 50% alone | 0.62 / 0.37 / 0.02 | 0.59 / 0.39 / 0.02 |
| Finish-gap coverage, 80% alone | 0.81 / 0.18 / 0.01 | 0.76 / 0.23 / 0.01 |
| Finish-gap coverage, 95% alone | 0.89 / 0.11 / 0.00 | 0.86 / 0.14 / 0.00 |

**Undercut check** (30 training races without Qatar 2023, of which 20 have a scored pair):

| Dry holdout races | Races with a scored pair (mean) | Chance of 15 or more | PASS / INCONCLUSIVE / FAIL |
|---|---|---|---|
| 20 | 13.3 | 0.30 | 0.30 / 0.70 / 0.00 |
| 15 | 10.0 | 0.00 | 0.21 / 0.79 / 0.00 |
