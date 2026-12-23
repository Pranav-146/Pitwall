# Phase 2 stage C results: stop-lap comparisons (hindsight mode)

Corrected training table, 31 dry training races (30 without Qatar 2023 for strategy answers), 1000 runs per comparison, every fold fitted without the race. Rules in notes/phase2_stage_c.md and notes/decisions.md (2026-12-23), committed before these runs. Each step ran once.

## Recheck 1: stage B's scored run with stage C's draws and base compounds

**Cuts 25% and 50%:** 1158 car-cuts for positions, 813 lead-lap car-cuts for gaps.

| Check | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| Positions | 0.538 | 0.827 | 0.971 | ±8 / ±6 / ±4: pass |
| Finish gaps | 0.569 | 0.828 | 0.940 | 0.42-0.60 / ±6 / ±4: pass |

Gap coverage SE clustered by race: 0.028 / 0.028 / 0.018.

- Positions (RPS): sim 0.0688, A2 0.0981 (diff -0.0293, SE 0.0037, better in 30/31: pass); A2 + past errors 0.0744 (95% upper -0.0013 vs limit 0.0037: pass).
- Finish gaps (CRPS, s): sim 9.2251, A2 12.5195 (diff -3.2944, SE 0.5120, better in 31/31: pass); A2 + past errors 9.6982 (95% upper +0.2292 vs limit 0.4849: pass).

**PASS.**

Stage B fix for reference: positions 0.543/0.833/0.972, gaps 0.581/0.834/0.943.

Each cut judged on its own (same records, no rerun):

**Cut 25%:** 585 car-cuts for positions, 408 lead-lap car-cuts for gaps.

| Check | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| Positions | 0.562 | 0.831 | 0.974 | ±8 / ±6 / ±4: pass |
| Finish gaps | 0.581 | 0.843 | 0.946 | 0.42-0.60 / ±6 / ±4: pass |

Gap coverage SE clustered by race: 0.032 / 0.034 / 0.018.

- Positions (RPS): sim 0.0775, A2 0.1090 (diff -0.0315, SE 0.0045, better in 29/31: pass); A2 + past errors 0.0819 (95% upper +0.0007 vs limit 0.0041: pass).
- Finish gaps (CRPS, s): sim 10.6158, A2 14.5614 (diff -3.9456, SE 0.7969, better in 30/31: pass); A2 + past errors 11.3371 (95% upper +0.4298 vs limit 0.5669: pass).

**PASS.**

**Cut 50%:** 573 car-cuts for positions, 405 lead-lap car-cuts for gaps.

| Check | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| Positions | 0.534 | 0.801 | 0.962 | ±8 / ±6 / ±4: pass |
| Finish gaps | 0.558 | 0.812 | 0.933 | 0.42-0.60 / ±6 / ±4: pass |

Gap coverage SE clustered by race: 0.035 / 0.032 / 0.021.

- Positions (RPS): sim 0.0600, A2 0.0871 (diff -0.0271, SE 0.0038, better in 30/31: pass); A2 + past errors 0.0669 (95% upper -0.0024 vs limit 0.0033: pass).
- Finish gaps (CRPS, s): sim 7.8344, A2 10.4777 (diff -2.6433, SE 0.3564, better in 28/31: pass); A2 + past errors 8.0593 (95% upper +0.3233 vs limit 0.4030: pass).

**PASS.**

## Recheck 2: unused cuts

The 65% cut failed, so the answer range was narrowed to 25-50% afterwards (decisions.md). 65% stays reported as a FAIL and is outside the range.

**Cut 37.5%:** 580 car-cuts for positions, 408 lead-lap car-cuts for gaps.

| Check | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| Positions | 0.557 | 0.814 | 0.950 | ±8 / ±6 / ±4: pass |
| Finish gaps | 0.549 | 0.828 | 0.944 | 0.42-0.60 / ±6 / ±4: pass |

Gap coverage SE clustered by race: 0.026 / 0.026 / 0.016.

- Positions (RPS): sim 0.0652, A2 0.0881 (diff -0.0229, SE 0.0025, better in 30/31: pass); A2 + past errors 0.0676 (95% upper +0.0009 vs limit 0.0034: pass).
- Finish gaps (CRPS, s): sim 8.7620, A2 11.9720 (diff -3.2100, SE 0.4733, better in 30/31: pass); A2 + past errors 9.1508 (95% upper +0.2621 vs limit 0.4575: pass).

**PASS.**

**Cut 65%:** 568 car-cuts for positions, 405 lead-lap car-cuts for gaps.

| Check | 50% | 80% | 95% | Rule |
|---|---|---|---|---|
| Positions | 0.504 | 0.796 | 0.945 | ±8 / ±6 / ±4: pass |
| Finish gaps | 0.519 | 0.728 | 0.889 | 0.42-0.60 / ±6 / ±4: FAIL |

Gap coverage SE clustered by race: 0.043 / 0.047 / 0.029.

- Positions (RPS): sim 0.0507, A2 0.0703 (diff -0.0195, SE 0.0023, better in 29/31: pass); A2 + past errors 0.0553 (95% upper -0.0025 vs limit 0.0028: pass).
- Finish gaps (CRPS, s): sim 7.5604, A2 10.0451 (diff -2.4847, SE 0.3783, better in 28/31: pass); A2 + past errors 7.8682 (95% upper +0.2003 vs limit 0.3934: pass).

**FAIL.**

## Undercut check

- Pairs: 282 in 28 races (Qatar 2023 excluded), success rate 63.8%.
- Scored (cut in 25-50%): 71 pairs in 20 races, success 59.2%, mean simulated P 0.588.
- Not scored, information only (50-65%): 36 pairs in 19 races, success 61.1%, mean simulated P 0.515, Brier 0.2184.
- Not scored, information only (before 25%): 175 pairs in 26 races, success 66.3%, mean simulated P 0.468, Brier 0.2113.

| Brier (mean of races) | Value |
|---|---|
| Simulator | 0.1567 |
| Base rate | 0.2438 |
| Gap-only logistic | 0.2054 |

- vs base rate: diff -0.0871 (SE 0.0167), better in 17/20 races: pass.
- vs gap-only: diff -0.0487 (SE 0.0294), 95% upper +0.0127 vs limit 0.0103, better in 13/20: FAIL.

Calibration (information):

| P | Pairs | MeanP | Actual |
|---|---|---|---|
| (-0.001, 0.2] | 2 | 0.187 | 0.500 |
| (0.2, 0.4] | 15 | 0.352 | 0.133 |
| (0.4, 0.6] | 19 | 0.501 | 0.526 |
| (0.6, 0.8] | 22 | 0.697 | 0.773 |
| (0.8, 1.0] | 13 | 0.864 | 0.923 |

**Undercut check: FAIL.**

Measured coverage of the simulator's ranges (stage B fix, corrected table): finish gaps 58/83/94%, positions 54/83/97% (nominal 50/80/95). Monza 2023: seven cars have restored final laps.
