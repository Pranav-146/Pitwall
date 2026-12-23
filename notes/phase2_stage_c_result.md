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

## Recheck 2: unused cuts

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

Measured coverage of the simulator's ranges (stage B fix, corrected table): finish gaps 58/83/94%, positions 54/83/97% (nominal 50/80/95). Monza 2023: seven cars have restored final laps.
