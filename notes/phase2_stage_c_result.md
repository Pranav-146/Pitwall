# Phase 2 stage C results: stop-lap comparisons (hindsight mode)

Corrected training table, 31 dry training races (30 without Qatar 2023 for strategy answers), 1000 runs per comparison, every fold fitted without the race. Rules in notes/phase2_stage_c.md and notes/decisions.md (2026-12-23), committed before these runs. Each step ran once. The rule that a comparison must run to the real finish was added on 2026-12-28, after the sanity results.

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

## Sanity check on stops that run to the real finish (official, 2026-12-28)

Saved results filtered, not rerun. Both exclusions were added after seeing the sanity results, because the comparisons were invalid (decisions.md, 2026-12-28).

| Stops | n | a | b | c |
|---|---|---|---|---|
| Original | 586 | 36 (6.1%) | 414 (70.6%) | 136 (23.2%) |
| Excluded: red flag after the cut | 14 | 6 (42.9%) | 3 (21.4%) | 5 (35.7%) |
| Excluded: not running at the end | 21 | 5 (23.8%) | 11 (52.4%) | 5 (23.8%) |
| **Eligible** | 551 | 25 (4.5%) | 400 (72.6%) | 126 (22.9%) |
| Original, clear air | 45 | 3 (6.7%) | 22 (48.9%) | 20 (44.4%) |
| **Eligible, clear air** | 41 | 1 (2.4%) | 20 (48.8%) | 20 (48.8%) |

Excluded because the car wasn't running at the end: LEC 202301 lap 33 (b), OCO 202301 lap 15 (a), OCO 202301 lap 32 (a), STR 202302 lap 13 (b), GAS 202310 lap 31 (c), SAR 202311 lap 34 (b), OCO 202314 lap 24 (b), BOT 202315 lap 40 (c), SAR 202316 lap 21 (b), ALO 202318 lap 19 (b), ALO 202318 lap 42 (b), RUS 202320 lap 19 (b), RUS 202320 lap 45 (c), TSU 202321 lap 21 (a), SAI 202322 lap 23 (b), RUS 202403 lap 45 (a), ALB 202407 lap 23 (b), ALB 202407 lap 28 (a), NOR 202411 lap 23 (b), NOR 202411 lap 51 (c), GAS 202413 lap 28 (c).

### Breakdowns, eligible stops

- 551 stops in 29 races, 12.1 options each on average.
- Verdicts: a 4.5% (of which SC-only 64%), b 72.6%, c 22.9%. Stop rule: a > 25%: not triggered.
- Best shift (best base option minus actual lap): mean +0.63 laps, median +0.0; best base gain median 0.36s, mean 1.01s.
- Clearly better lap in the base case alone: 10.7%; under fuel-only: 4.2%.
- Pranav's tyre-only check for comparison (756 stops, no traffic, no cut range): median gain 0.4s, mean best shift +1.3 laps, 12% with one lap at least 1s better in all seven settings.

- Clear air no (510 stops): a 4.7%, b 74.5%, c 20.8%; best shift mean +0.80 laps, median +1.0.
- Clear air yes (41 stops): a 2.4%, b 48.8%, c 48.8%; best shift mean -1.49 laps, median -2.0.
- More than 8 simulated laps before the stop no (425 stops): a 4.0%, b 78.1%, c 17.9%; best shift mean +1.32 laps, median +1.0.
- More than 8 simulated laps before the stop yes (126 stops): a 6.3%, b 54.0%, c 39.7%; best shift mean -1.67 laps, median -1.0.

- All 551: 25 'lap X would have been better' (4.5%): X later 17 (3.1% of stops), earlier 8 (1.5%). Verdict changes with P(faster finish time) alone: 14 of 551.
- Clear air (answers allowed): 1 'lap X would have been better' (2.4%): X later 0 (0.0% of stops), earlier 1 (2.4%). Verdict changes with P(faster finish time) alone: 0 of 41.
- Clear-air stops with lapped traffic nearby (a car on another lap within 3s, not checked; the simulator doesn't model lapped traffic): 28 of 41.

By compound pair:

| Pair | Stops | A | B | C | MeanShift | MedianGain |
|---|---|---|---|---|---|---|
| HARD->HARD | 121 | 0.041 | 0.884 | 0.074 | 0.554 | 0.346 |
| HARD->MEDIUM | 94 | 0.021 | 0.670 | 0.309 | 0.404 | 0.403 |
| HARD->SOFT | 27 | 0.148 | 0.222 | 0.630 | 0.407 | 0.606 |
| MEDIUM->HARD | 178 | 0.056 | 0.713 | 0.230 | 1.410 | 0.366 |
| MEDIUM->MEDIUM | 29 | 0.000 | 1.000 | 0.000 | 0.276 | 0.142 |
| MEDIUM->SOFT | 45 | 0.067 | 0.511 | 0.422 | 0.689 | 0.307 |
| SOFT->HARD | 17 | 0.000 | 0.529 | 0.471 | -1.294 | 0.334 |
| SOFT->MEDIUM | 29 | 0.000 | 0.897 | 0.103 | -1.172 | 0.277 |
| SOFT->SOFT | 11 | 0.091 | 0.909 | 0.000 | -0.091 | 0.119 |

Share of stops with a clearly better lap, by setting:

| base | m 1.0 | m 1.5 | gap 0.0 | gap 0.4 | wear x0.75 | wear x1.25 |
|---|---|---|---|---|---|---|
| 10.7% | 13.6% | 17.1% | 11.6% | 14.9% | 8.2% | 12.7% |

## Original sanity check: all 586 stops (before the 2026-12-28 rule)

- 586 stops in 30 races, 12.0 options each on average.
- Verdicts: a 6.1% (of which SC-only 50%), b 70.6%, c 23.2%. Stop rule: a > 25%: not triggered.
- Best shift (best base option minus actual lap): mean +0.50 laps, median +0.0; best base gain median 0.38s, mean 1.14s.
- Clearly better lap in the base case alone: 13.1%; under fuel-only: 4.9%.
- Pranav's tyre-only check for comparison (756 stops, no traffic, no cut range): median gain 0.4s, mean best shift +1.3 laps, 12% with one lap at least 1s better in all seven settings.

- Clear air no (541 stops): a 6.1%, b 72.5%, c 21.4%; best shift mean +0.65 laps, median +0.0.
- Clear air yes (45 stops): a 6.7%, b 48.9%, c 44.4%; best shift mean -1.31 laps, median -2.0.
- More than 8 simulated laps before the stop no (455 stops): a 5.9%, b 75.8%, c 18.2%; best shift mean +1.15 laps, median +1.0.
- More than 8 simulated laps before the stop yes (131 stops): a 6.9%, b 52.7%, c 40.5%; best shift mean -1.75 laps, median -2.0.

- All 586: 36 'lap X would have been better' (6.1%): X later 21 (3.6% of stops), earlier 15 (2.6%). Verdict changes with P(faster finish time) alone: 14 of 586.
- Clear air (answers allowed): 3 'lap X would have been better' (6.7%): X later 1 (2.2% of stops), earlier 2 (4.4%). Verdict changes with P(faster finish time) alone: 0 of 45.
- Clear-air stops with lapped traffic nearby (a car on another lap within 3s, not checked; the simulator doesn't model lapped traffic): 30 of 45.

By compound pair:

| Pair | Stops | A | B | C | MeanShift | MedianGain |
|---|---|---|---|---|---|---|
| HARD->HARD | 127 | 0.063 | 0.866 | 0.071 | 0.614 | 0.347 |
| HARD->MEDIUM | 97 | 0.021 | 0.649 | 0.330 | 0.340 | 0.418 |
| HARD->SOFT | 27 | 0.148 | 0.222 | 0.630 | 0.407 | 0.606 |
| MEDIUM->HARD | 198 | 0.086 | 0.682 | 0.232 | 0.864 | 0.421 |
| MEDIUM->MEDIUM | 32 | 0.031 | 0.969 | 0.000 | 0.719 | 0.363 |
| MEDIUM->SOFT | 47 | 0.064 | 0.489 | 0.447 | 0.766 | 0.357 |
| SOFT->HARD | 17 | 0.000 | 0.529 | 0.471 | -1.294 | 0.334 |
| SOFT->MEDIUM | 30 | 0.000 | 0.900 | 0.100 | -1.133 | 0.238 |
| SOFT->SOFT | 11 | 0.091 | 0.909 | 0.000 | -0.091 | 0.119 |

Share of stops with a clearly better lap, by setting:

| base | m 1.0 | m 1.5 | gap 0.0 | gap 0.4 | wear x0.75 | wear x1.25 |
|---|---|---|---|---|---|---|
| 13.1% | 15.7% | 19.3% | 13.8% | 16.2% | 10.4% | 14.8% |

## Worked examples (rule fixed before the sanity run, applied to the eligible clear-air stops)

### ALO (14), race 202411, stop on lap 68 (HARD->SOFT), class a

Cut lap 36 of 71. Verdict: **lap 65 would have been better (better only because of the safety car)**. Best green-flag option: lap 64. The cut is the 50% lap, so the traffic before the stop is simulated too. Lapped traffic nearby, not checked. P(faster finish time) alone gives the same verdict.

| Lap | Mean gain (s) | 80% range | P(beats actual) | P(faster finish time) |
|---|---|---|---|---|
| 64 | +8.59 | +4.6 to +12.1 | 0.93 | 0.93 |
| 65 | +11.69 | +5.0 to +16.9 | 0.93 | 0.93 |
| 66 | +6.34 | +4.7 to +7.9 | 0.94 | 0.94 |
| 67 | +2.08 | +1.0 to +3.0 | 0.92 | 0.92 |

Clearly better laps by setting: base: [64, 65, 66, 67]; m 1.0: [64, 65, 66, 67]; m 1.5: [64, 65, 66, 67]; gap 0.0: [64, 65, 66, 67]; gap 0.4: [64, 65, 66, 67]; wear x0.75: [64, 65, 66, 67]; wear x1.25: [64, 65, 66, 67]; fuel-only (not required): [64, 65, 66].

- **The stop may have been for the fastest lap, which finish time doesn't measure.** It came three laps from the end, a lap down, onto new softs. Alonso then set the fastest lap of the race: 67.694s on lap 70, against Verstappen's 67.719s. The data can't show intent. So this answer says only that lap 68 cost finish time, not that the stop was a mistake.
- **The safety-car label is too strong here.** It follows the committed rule, which looks only at lap X. But laps 64 and 67, green by the leader's laps, are clearly better in every setting too, so the VSC isn't the only reason. This is the only one of the 16 safety-car verdicts where that happens. Rule not changed.
- Not stopping again at all isn't compared: the number of stops is fixed in stage C.

### GAS (10), race 202404, stop on lap 32 (MEDIUM->HARD), class b

Cut lap 24 of 53. Verdict: **lap 32 was among the best**. Best green-flag option: lap 33. Lapped traffic nearby, not checked. P(faster finish time) alone gives the same verdict.

| Lap | Mean gain (s) | 80% range | P(beats actual) | P(faster finish time) |
|---|---|---|---|---|
| 24 | -6.90 | -9.5 to -4.3 | 0.01 | 0.01 |
| 25 | -5.44 | -7.7 to -3.3 | 0.02 | 0.01 |
| 26 | -4.10 | -6.0 to -2.2 | 0.02 | 0.02 |
| 27 | -2.97 | -4.7 to -1.3 | 0.04 | 0.03 |
| 28 | -1.99 | -3.4 to -0.5 | 0.06 | 0.06 |
| 29 | -1.25 | -2.5 to +0.0 | 0.10 | 0.10 |
| 30 | -0.63 | -1.7 to +0.4 | 0.17 | 0.17 |
| 31 | -0.24 | -1.0 to +0.4 | 0.24 | 0.24 |
| 33 | +0.13 | -0.5 to +0.8 | 0.59 | 0.59 |
| 34 | +0.07 | -1.0 to +1.0 | 0.51 | 0.51 |
| 35 | -0.21 | -1.3 to +1.0 | 0.38 | 0.38 |
| 36 | -0.57 | -1.8 to +0.7 | 0.23 | 0.23 |
| 37 | -1.15 | -2.5 to +0.2 | 0.13 | 0.13 |
| 38 | -1.86 | -3.3 to -0.3 | 0.06 | 0.06 |
| 39 | -2.75 | -4.4 to -1.1 | 0.03 | 0.03 |
| 40 | -3.85 | -5.9 to -2.0 | 0.02 | 0.02 |

Clearly better laps by setting: base: none; m 1.0: none; m 1.5: none; gap 0.0: none; gap 0.4: none; wear x0.75: none; wear x1.25: none; fuel-only (not required): none.

### VER (1), race 202401, stop on lap 37 (HARD->SOFT), class c

Cut lap 29 of 57. Verdict: **no clear best (a clearly better lap only under: m 1.5, gap 0.0, wear x1.25)**. Best green-flag option: lap 40. Lapped traffic nearby, not checked. P(faster finish time) alone gives the same verdict.

| Lap | Mean gain (s) | 80% range | P(beats actual) | P(faster finish time) |
|---|---|---|---|---|
| 35 | -1.46 | -2.5 to -0.5 | 0.05 | 0.04 |
| 36 | -0.69 | -1.3 to -0.0 | 0.08 | 0.08 |
| 38 | +0.50 | -0.1 to +1.1 | 0.81 | 0.81 |
| 39 | +0.82 | -0.1 to +1.7 | 0.82 | 0.82 |
| 40 | +0.91 | -0.1 to +2.1 | 0.81 | 0.82 |
| 41 | +0.82 | -0.3 to +2.0 | 0.78 | 0.78 |
| 42 | +0.60 | -0.6 to +1.9 | 0.71 | 0.71 |
| 43 | +0.19 | -1.1 to +1.5 | 0.55 | 0.55 |
| 44 | -0.40 | -1.7 to +0.9 | 0.32 | 0.32 |
| 45 | -1.17 | -2.5 to +0.1 | 0.11 | 0.12 |

Clearly better laps by setting: base: none; m 1.0: none; m 1.5: [38, 39, 40, 41, 42, 43, 44, 45]; gap 0.0: [39, 40, 41, 42, 43, 44]; gap 0.4: none; wear x0.75: none; wear x1.25: [39, 40, 41]; fuel-only (not required): none.

### LEC (16), race 202319, stop on lap 31 (MEDIUM->HARD), class a (INVALID)

**INVALID COMPARISON, kept for the log, not an answer: the replay stops at a red flag, so the rest of the race never counts.**

Cut lap 23 of 71. Verdict: **lap 23 would have been better**. Best green-flag option: lap 23. P(faster finish time) alone gives the same verdict.

| Lap | Mean gain (s) | 80% range | P(beats actual) | P(faster finish time) |
|---|---|---|---|---|
| 23 | +9.85 | +3.8 to +16.2 | 0.98 | 0.98 |
| 24 | +9.01 | +3.4 to +15.0 | 0.97 | 0.97 |
| 25 | +8.04 | +3.2 to +13.2 | 0.98 | 0.98 |
| 26 | +6.93 | +2.7 to +11.4 | 0.97 | 0.97 |
| 27 | +5.75 | +2.2 to +9.5 | 0.98 | 0.98 |
| 28 | +4.45 | +1.7 to +7.5 | 0.97 | 0.97 |
| 29 | +3.03 | +1.0 to +5.2 | 0.97 | 0.97 |
| 30 | +1.55 | +0.4 to +2.7 | 0.95 | 0.95 |

Clearly better laps by setting: base: [23, 24, 25, 26, 27, 28, 29, 30]; m 1.0: [23, 24, 25, 26, 27, 28, 29, 30]; m 1.5: [23, 24, 25, 26, 27, 28, 29, 30]; gap 0.0: [23, 24, 25, 26, 27, 28, 29, 30]; gap 0.4: [23, 24, 25, 26, 27, 28, 29, 30]; wear x0.75: [23, 24, 25, 26, 27, 28, 29, 30]; wear x1.25: [23, 24, 25, 26, 27, 28, 29, 30]; fuel-only (not required): none.

Measured coverage of the simulator's ranges (stage B fix, corrected table): finish gaps 58/83/94%, positions 54/83/97% (nominal 50/80/95). Monza 2023: seven cars have restored final laps.
