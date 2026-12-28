# Protocol: the 2025 holdout (main check and undercut check)

Written 2026-12-28, before any 2025 data is loaded. **Status: waiting for Pranav's approval.**
Script: `scripts/phase2_holdout.py`. Checks and wording: `src/pitwall/holdout.py`. Checksums:
`reference/holdout_2025_frozen.json`. This replaces the 2025 parts of `phase2_plan.md` section 5 and
`phase2_undercut_2025_proposal.md` where they differ.

**Needs a decision:** the lap-completeness rule in section 1 is new. The frozen audit alone would
probably not stop Miami.

## 1. Races

- **Used:** every 2025 race that passes the frozen Phase 0 audit and is dry (no lap on
  intermediates or wets).
- **Excluded by name:** Monaco (every driver had to use at least three sets) and Qatar (25-lap limit
  per set).
- **Miami** goes through the audit like the others.
- **Completeness rule (an addition, for approval):** a race is quarantined if OpenF1 has lap rows for
  less than **95%** of the official car-laps.
  - Why: the Phase 0 audit checks stints and stops, not whether laps are missing. I removed about 45% of
    the lap rows from nine 2023-24 races in four ways. The audit quarantined 9 of 9 when the race stopped
    at 55%, 8 of 9 when whole cars were missing, 1 of 9 when random rows were missing, and **0 of 9** when
    the first 45% of the race was missing.
  - The limit was set from 2023-24 only. The lowest of the 43 usable races is 99.3% (Italy 2023), so it
    removes none of them. Miami 2025 was logged at about 55% on 2026-12-23.
  - It can only remove a race, never repair one.
- **Order:** the audit runs once, writes `reference/holdout_2025_races.json` with a hash of every lap
  table, and stops. That list is committed before anything is simulated.
- **Errors:** a fault the pipeline detects in a race's data quarantines it, with the reason in the list.
  A network error, a bad download or an unexpected crash stops the audit with no list written.

## 2. Special cases: no new corrections for 2025

| Case | What happens (same as in training) |
|---|---|
| Red flag after the cut | The race is simulated and scored up to the lap before the flag |
| Red flag on the cut lap | That race-cut is dropped and listed; the race keeps its other cut |
| Retirement after the cut | Ranked behind the finishers. The simulator draws retirements at the pooled 2023-24 rate |
| Retired before the cut, or disqualified | Not scored |
| Car missing a lap time the replay needs | Left out of that race-cut and listed |
| Finish gaps | Scored for cars on the lead lap |
| C6 | No effect: the tyre model has no compound term, and the compound assumption uses the soft/medium/hard label. Tested: relabelling softs as C6 changes no simulated value |
| Allocation that skips a compound (such as C1/C3/C4) | Treated as normal soft/medium/hard steps |
| Track with no dry 2023-24 race | Pooled pit loss, no track passing adjustment, no track wear deviation. On the 2023-24 calendar that's only Canada (2023 quarantined, 2024 wet) |
| Track with one dry 2023-24 race | Uses that race, shrunk where the model shrinks: Australia, Britain, China, Netherlands, Emilia Romagna, São Paulo |
| A new stint or pit fault | The four existing Phase 0 fixes apply; anything else quarantines the race |

## 3. Simulator

One frozen simulator for the main check, the undercut check and stage C answers:
- hindsight mode: it is given the actual stops and safety cars, so this is not a test of prediction;
- stage C draws (noise by car and lap, pit residuals by stop number) and base compounds (m = 1.2, gap
  0.10 s/lap per step);
- passing deterministic; cuts at 25% and 50%; 1,000 runs;
- seeds: main `[race id, cut index]`, undercut `[race id, car A, in-lap, 7]`, scoring 99.

**Fitted on the 43 usable 2023-24 races with frozen settings.** The 8 test races' lap table was rebuilt
with the lap-count correction first: 17 untimed trailing rows removed, no lap time or model input changed.

| Part | Races |
|---|---|
| Tyre model (wear, fuel) | all 43 |
| Pit loss, safety car and VSC pace, traffic, passing, lap noise, retirement rate | the 39 dry ones |
| Pace, slope and pit variances | the 39 dry ones, from left-out fits |
| Past errors for the baselines | the 39 dry ones, from left-out fits |
| Undercut base rate and gap-only model | eligible pairs in the dry races without Qatar 2023 (88 pairs) |

- **Variances and past errors:** each race's errors come from a fit without that race (wet races stay
  in the tyre fit). They're then pooled over all 39 races.
- **The 8 test races:** their errors have to be computed to fill the past-error pool. They're stored
  without being printed, scored or compared, and no choice uses them.
- **Same code as training:** run on the 35 training races, the refit reproduces every stage B
  measurement, and the holdout functions reproduce saved recheck 1 runs (12 race-cuts) and undercut
  probabilities (8 pairs).

## 4. Rules (the original limits)

Scores are averaged over cars, then over a race's cuts, then compared by race.

| Rule | Passes if |
|---|---|
| Position coverage | 50/80/95% ranges cover 0.42-0.58 / 0.74-0.86 / 0.91-0.99, all three |
| Finish-gap coverage | the same limits, all three |
| Positions (a), finish gaps (a) | better than the single A2 replay by more than 2 SE, and in at least 60% of races |
| Positions (b), finish gaps (b) | no worse than A2 plus its past errors: 95% upper bound of the difference below 5% of that baseline's score |

Each of the six is reported separately, plus whether all pass.

**Undercut check** (cases and baselines as in the proposal; cut at A's in-lap, 25-50% distance): Brier
better than the base rate by rule (a), and no worse than the gap-only model by rule (b).

**Carry-forward comparison** (reported on its own, not part of "all rules"): the simulator against the
order and gaps at the cut carried to the finish, plus that method's past errors. Rule (a), for positions
and for finish gaps.

## 5. How each result is described

All intervals are 95%, clustered by race (t, races minus 1).

| Rule type | PASS | FAIL | INCONCLUSIVE |
|---|---|---|---|
| Coverage, each level | the measured share is inside the limits, ends included | outside, and the whole interval is outside the limits | outside, but the interval reaches the limits |
| Better than, size | mean difference below −2 SE | not, and the whole interval is above zero (worse) | not, but the interval reaches below zero |
| Better than, share of races | at least 60% of races, rounded up | fewer, and the exact binomial interval is entirely below 60% | fewer, but the interval reaches 60% |
| No worse than | upper bound below the 5% margin | not, and the whole interval is above the margin | not, but the interval reaches below the margin |
| Several parts, or all rules | every part passes | any part fails | no part fails, at least one is inconclusive |

- **INCONCLUSIVE is never reported as a pass.** It means the rule was missed and the data can't rule out
  that it's true.
- A PASS says the committed rule is met. A coverage interval can still reach outside the limits, so it's
  always shown.
- "More than 2 SE" is the committed rule, and the t interval is slightly wider (2.09 SE at 20 races). A
  result between the two passes with an interval that just touches zero.
- **Undercut:** anything but PASS keeps undercut answers closed. With fewer than 15 races it's also
  marked "underpowered".

## 6. Expected chance of passing

20,000 resamples of whole races from the 31 in recheck 1. Cells are PASS / INCONCLUSIVE / FAIL.

| Rule | 20 races | 15 races |
|---|---|---|
| Position coverage | 0.91 / 0.09 / 0.00 | 0.86 / 0.14 / 0.00 |
| Finish-gap coverage | 0.50 / 0.48 / 0.02 | 0.45 / 0.53 / 0.02 |
| - 50% / 80% / 95% level alone (PASS) | 0.62 / 0.81 / 0.89 | 0.59 / 0.76 / 0.86 |
| Positions (a) | 1.00 / 0.00 / 0.00 | 1.00 / 0.00 / 0.00 |
| Positions (b) | 1.00 / 0.00 / 0.00 | 0.97 / 0.03 / 0.00 |
| Finish gaps (a) | 1.00 / 0.00 / 0.00 | 1.00 / 0.00 / 0.00 |
| Finish gaps (b) | 0.66 / 0.34 / 0.00 | 0.48 / 0.52 / 0.00 |
| **All rules together** | **0.32 / 0.66 / 0.02** | **0.20 / 0.77 / 0.03** |
| Carry-forward: positions | 1.00 / 0.00 / 0.00 | 1.00 / 0.00 / 0.00 |
| Carry-forward: finish gaps | 0.51 / 0.49 / 0.00 | 0.44 / 0.56 / 0.00 |
| Undercut check | 0.30 / 0.70 / 0.00 | 0.21 / 0.79 / 0.00 |

- **Against Pranav's 250 resamples (20 races):** 0.89 and 0.64 agree. Gap coverage is 0.50, not 0.42, and
  all rules 0.32, not 0.27. With 250 resamples the sampling error is about 0.03, so 0.27 is within 2 SE and
  0.42 is about 2.6 SE low.
- **The likeliest result is INCONCLUSIVE, even if 2025 behaves exactly like training.** Recheck 1's 50% gap
  coverage was 0.569, close to the 0.58 limit.
- These chances assume 2025 races are like the training ones. If the simulator is worse on a new season,
  they're too high.
- **The undercut check will probably be underpowered.** Only 20 of 30 training races had a scored pair, so
  20 holdout races give about 13. The chance of reaching 15 is 0.30 with 20 races and 0.00 with 15.

## 7. The carry-forward comparison on training races

From the saved recheck 1 runs, 31 races, past errors from the other races:

| | Simulator | Carry-forward + past errors | Difference (95% interval) | Better in | Result |
|---|---|---|---|---|---|
| Positions (RPS) | 0.0688 | 0.0941 | −0.0254 (−0.0310 to −0.0197) | 30/31 | PASS |
| Finish gaps (CRPS, s) | 9.23 | 12.37 | −3.15 (−5.90 to −0.40) | 26/31 | PASS |

The gap result is close: 3.15 against the 2.69 that 2 SE requires.

## 8. What each outcome changes

Nothing is tuned, refitted or rerun after 2025, whatever happens. The results are shown next to the
simulator's answers.

| Outcome | What changes |
|---|---|
| All rules PASS | The simulator is described as checked on an unseen season, in hindsight mode. Its 2025 coverage is shown with every range |
| INCONCLUSIVE, no FAIL | Described as "not confirmed on 2025", naming the rule. Answers stay available with the 2025 figures and that sentence beside them |
| Coverage FAIL | Those ranges (positions or gaps) are labelled as failed on 2025, with the measured coverage. Stage C's "clearly better" verdicts depend on simulated spread, so they carry the same label |
| (a) FAIL | That output isn't claimed to beat a single replay, and its probabilities aren't shown as an improvement |
| (b) FAIL | The A2 replay plus past errors is named as the better source for that range |
| Carry-forward not a PASS | README says the simulator isn't shown to beat holding the order and gaps at the cut |
| Undercut PASS | Undercut and track-position answers open, for cuts at 25-50% only. With fewer than 15 races they carry "underpowered" |
| Undercut anything else | Undercut and track-position answers stay closed, and stop-lap answers stay limited to clear air |

The training results stay logged beside the 2025 ones.

## 9. Steps, and what the script refuses

1. Pranav approves. `reference/holdout_2025_approved.txt` is committed, saying what was approved and when.
2. The Pirelli allocation rows for 2025 are added and committed.
3. `--audit`: writes the race list and stops. Pranav sees it, then it's committed.
4. `--score`: runs once, writes `notes/phase2_holdout_2025_result.md`.

It refuses to run if:
- the approval isn't committed;
- the frozen model, settings, code or library versions differ from the committed manifest;
- allocation rows are missing or not committed;
- (scoring) the race list isn't committed as it is on disk, a lap table differs from the audited one, or a
  scored run was already started. A crash part-way also blocks a rerun until Pranav has seen it.

**Dry run:** `--dry-run` uses the same audit and scoring code on seven training races. Its files start with
`DRYRUN_` and its report says it isn't a holdout result.

## 10. Inputs still needed for 2025 (none fetched)

- **Pirelli allocation, by hand:** 22 rows (24 rounds without Monaco and Qatar) in
  `reference/pirelli_allocation.csv`, with source and date. C6 is allowed. `tests/test_reference.py` requires
  three consecutive compounds, so it has to be limited to 2023-24 if a 2025 race skipped one.
- **OpenF1, per race:** session list, laps, stints, pit stops, race control, weather.
- **Jolpica, per race:** schedule, results, pit stops, and lap times where a car's last lap is missing.
- **Manual quarantine rows:** none planned. The file is part of the freeze.

## 11. Amendment, 2026-12-28, before any scoring

**A race is excluded if the safety car was sent through the pit lane after the 25% cut, because those passes
are logged as pit stops.**

- **When it was found:** by Pranav, reviewing the audit's inputs, after the race list existed (`887201c`) and
  before anything was simulated or scored.
- **Why:** hindsight mode replays the logged stops, so it would replay passes that aren't real stops. The audit
  didn't catch them: it "corrected" the stints around them as `off_by_one`.
- **Checked on all 22 audited races**, using race control messages and cars logged as stopping on consecutive
  laps, in both OpenF1 and Jolpica:

| Race | Safety car through the pit lane | Cars with back-to-back stops | Result |
|---|---|---|---|
| Canada | lap 67 of 70 | 17 | **Excluded.** 53 of its 82 logged stops are on laps 66-69 |
| Australia | lap 2 of 57 | 17 | Before the cut, and already quarantined |
| Azerbaijan | no | 1, on the opening laps | Rule doesn't apply |
| Las Vegas | no | 1 | Rule doesn't apply; already quarantined |
| The other 18 | no | 0 | Rule doesn't apply |

- **Effect:** 16 races are scored instead of 17. Only Canada's row in the race list changed. The audit wasn't
  rerun and no frozen file changed.
