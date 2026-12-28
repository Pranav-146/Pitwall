# Results log

Every metric, with date and setup.

## 2026-11-05: OpenF1 data check, 2024 Bahrain GP

Setup: OpenF1 session 9472 vs Jolpica round 1, `scripts/validate_openf1.py`, no cleaning.

| Metric | Value |
|---|---|
| Driver-laps matched between sources | 1129 / 1129 |
| Laps differing by more than 0.01s | 20 (all lap 1) |
| Lap 1 excess over Jolpica | 0.32-0.51s, mean 0.42s |
| Top 5 summed laps minus official race time | +0.41 to +0.48s |

## 2026-11-05: Tyre data verification, 4 races

Setup: OpenF1 stints and pit data vs Jolpica pit stops, `scripts/verify_tyres.py`.

| Race | Stops | Pit table matches | Stint ends match | Lap 1 excess, mean |
|---|---|---|---|---|
| Bahrain | 43 | 43 | 43 | +0.416s |
| Saudi Arabia | 19 | 19 | 19 | +0.437s |
| Canada | 42 | 42 | **1** | +0.445s |
| Spain | 42 | 42 | 42 | +0.423s |

## 2026-11-05: Lap flags, 9 races

Setup: `flag_laps` defaults (5-lap rolling median within stint, 1.5s threshold),
`scripts/report_flags.py`. Flags overlap, so columns don't sum to Any flag.

| Race | Laps | lap1 | in | out | SC/VSC/red | slow | blue | wet | Any flag |
|---|---|---|---|---|---|---|---|---|---|
| Bahrain | 1129 | 20 | 43 | 43 | 0 | 8 | 24 | 0 | 127 |
| Saudi Arabia | 902 | 20 | 19 | 19 | 72 | 13 | 7 | 0 | 118 |
| Australia | 998 | 19 | 36 | 36 | 68 | 18 | 25 | 0 | 183 |
| Japan | 908 | 20 | 54 | 54 | 36 | 16 | 19 | 0 | 155 |
| China | 1033 | 20 | 40 | 40 | 219 | 2 | 0 | 0 | 285 |
| Monaco | 1237 | 20 | 23 | 23 | 0 | 46 | 44 | 0 | 116 |
| Canada | 1272 | 20 | 42 | 42 | 196 | 75 | 8 | 832 | 993 |
| Spain | 1310 | 20 | 42 | 42 | 0 | 30 | 54 | 20 | 187 |
| Brazil | 1137 | 19 | 35 | 35 | 212 | 36 | 1 | 1137 | 1137 |

Monaco shows 0 for SC/VSC/red because its red flag came on lap 1 and timing restarts after
it. Those laps are covered by `is_lap1`.

### Slow outlier threshold sensitivity

| Race | > 1.0s | > 1.5s | > 2.0s |
|---|---|---|---|
| Bahrain | 22 | 8 | 3 |
| Saudi Arabia | 28 | 13 | 4 |
| Australia | 30 | 18 | 10 |
| Japan | 36 | 16 | 7 |
| China | 12 | 2 | 1 |
| Monaco | 68 | 46 | 35 |
| Canada | 110 | 75 | 47 |
| Spain | 49 | 30 | 12 |
| Brazil | 53 | 36 | 25 |

### SC/VSC/red validation

Median lap time on flagged laps as a multiple of each driver's normal pace.

| Race | Tests | Result |
|---|---|---|
| Saudi Arabia | SC | laps 7-9: 1.37x, 1.89x, 1.60x; restart lap 10: 1.04x |
| Australia | VSC, VSC to the flag | lap 17: 1.26x; laps 57-58: 1.29x, 1.38x |
| China | VSC becoming SC, second SC | laps 22-31: 1.13x to 1.48x; lap 32: 1.00x |
| Japan | Red flag on lap 1 | laps 2-3: 17.6x, 1.58x |
| Brazil | VSC, SC into red flag, SC | 3 periods; lap 33: 18.2x |

Laps over 15% slower than normal and not explained by lap 1, pits, neutralisation or rain:
0 in all 9 races. Rain laps are excluded from this check, so it says little about Canada
and nothing about Brazil, where every lap is `is_wet`. Saudi has no VSC or red flag, so those
paths were validated on the races above.

Pit rows kept under neutralisation: Saudi 14 of 19, China 18 of 40, Canada 21 of 42,
Brazil 32 of 35, Australia 4 of 36.

## 2026-11-05: Data quality audit, all 46 races of 2023-24

**Superseded by the 2026-12-23 audit below.** Kept as the record of the first run.

Setup: `scripts/audit_races.py`, full output in `notes/race_audit.csv`. Every stop checked
against Jolpica, every stint boundary against its stop. Only a boundary exactly one lap before
its stop is corrected, each one logged in `notes/stint_corrections.csv`. Anything else
quarantines the whole race.

| Metric | Value |
|---|---|
| Races audited | 46 |
| Pass | 34 |
| Corrected (off-by-one only) | 3 |
| Quarantined | 9 |
| Usable races | 37 |
| Usable laps | 41,377 |
| Pit table stops matching Jolpica | 1518 / 1518, over the 40 races with a pit table |
| Corrections | 131 (100 in usable races, 31 in quarantined Canada 2023) |

| Year | Round | Race | Status | Stops | Corrections | Quarantine reason |
|---|---|---|---|---|---|---|
| 2023 | 1 | Bahrain | quarantined | 50 | 0 | No OpenF1 pit table |
| 2023 | 2 | Saudi Arabian | quarantined | 24 | 0 | No OpenF1 pit table |
| 2023 | 3 | Australian | quarantined | 65 | 0 | No OpenF1 pit table |
| 2023 | 4 | Azerbaijan | quarantined | 23 | 0 | No OpenF1 pit table |
| 2023 | 5 | Miami | quarantined | 20 | 0 | No OpenF1 pit table |
| 2023 | 6 | Monaco | quarantined | 37 | 0 | No OpenF1 pit table |
| 2023 | 7 | Spanish | pass | 43 | 0 |  |
| 2023 | 8 | Canadian | quarantined | 33 | 31 | Car 22: stint break with no stop, and a stop with no stint break |
| 2023 | 9 | Austrian | pass | 63 | 0 |  |
| 2023 | 10 | British | pass | 24 | 0 |  |
| 2023 | 11 | Hungarian | pass | 36 | 0 |  |
| 2023 | 12 | Belgian | pass | 37 | 0 |  |
| 2023 | 13 | Dutch | pass | 101 | 0 |  |
| 2023 | 14 | Italian | pass | 25 | 0 |  |
| 2023 | 15 | Singapore | pass | 25 | 0 |  |
| 2023 | 16 | Japanese | pass | 43 | 0 |  |
| 2023 | 17 | Qatar | pass | 54 | 0 |  |
| 2023 | 18 | United States | pass | 36 | 0 |  |
| 2023 | 19 | Mexico City | pass | 38 | 0 |  |
| 2023 | 20 | São Paulo | pass | 67 | 0 |  |
| 2023 | 21 | Las Vegas | pass | 31 | 0 |  |
| 2023 | 22 | Abu Dhabi | pass | 37 | 0 |  |
| 2024 | 1 | Bahrain | pass | 43 | 0 |  |
| 2024 | 2 | Saudi Arabian | pass | 19 | 0 |  |
| 2024 | 3 | Australian | corrected | 36 | 36 |  |
| 2024 | 4 | Japanese | pass | 54 | 0 |  |
| 2024 | 5 | Chinese | pass | 40 | 0 |  |
| 2024 | 6 | Miami | pass | 28 | 0 |  |
| 2024 | 7 | Emilia Romagna | pass | 27 | 0 |  |
| 2024 | 8 | Monaco | corrected | 23 | 23 |  |
| 2024 | 9 | Canadian | corrected | 42 | 41 |  |
| 2024 | 10 | Spanish | pass | 42 | 0 |  |
| 2024 | 11 | Austrian | pass | 45 | 0 |  |
| 2024 | 12 | British | pass | 45 | 0 |  |
| 2024 | 13 | Hungarian | pass | 40 | 0 |  |
| 2024 | 14 | Belgian | quarantined | 34 | 0 | 4 cars: phantom stint on lap 45 of 44 |
| 2024 | 15 | Dutch | pass | 26 | 0 |  |
| 2024 | 16 | Italian | pass | 30 | 0 |  |
| 2024 | 17 | Azerbaijan | pass | 22 | 0 |  |
| 2024 | 18 | Singapore | pass | 23 | 0 |  |
| 2024 | 19 | United States | pass | 23 | 0 |  |
| 2024 | 20 | Mexico City | pass | 21 | 0 |  |
| 2024 | 21 | São Paulo | pass | 35 | 0 |  |
| 2024 | 22 | Las Vegas | pass | 39 | 0 |  |
| 2024 | 23 | Qatar | quarantined | 60 | 0 | 2 lap-1 retirements: UNKNOWN compound, phantom stint |
| 2024 | 24 | Abu Dhabi | pass | 28 | 0 |  |

## 2026-11-05, refreshed 2026-12-23: Compound pace ordering, 2023-24

Refreshed on the 44 usable races of the 2026-12-23 audit (`notes/race_audit.csv`,
`notes/compound_pace_same_lap.csv`). The first run covered the 37 races usable then. These
checks still gate nothing.

Fresh-tyre check: `compound_pace_gaps`, laps with TyreLife up to 8, within-driver medians, 3s
total fuel effect, a pair needs 3 drivers. Same-lap check: `scripts/compound_pace_same_lap.py`,
lap_time ~ driver + lap + compound + age per compound, 95% bootstrap over drivers, flagged only
if the whole interval is backwards. Swap test: SOFT and HARD labels exchanged across the race.

| Check | Races tested | Flagged | Swapped labels flagged |
|---|---|---|---|
| Fresh-tyre, fuel corrected | 42 | 28 | 20 of 42 |
| Same-lap regression | 43 | 1 (Qatar 2023) | 6 of 43 |

Untestable: 2 races in the fresh-tyre check, 1 (Brazil 2024, all wet) in the same-lap check.

Fresh-tyre flags are not label errors. In 22 of the 28 flagged races the swapped labels pass
the check, so wrong labels look better than real ones. Fresh mediums sit about 19% into a
race on average and fresh hards 41% (first run, not recomputed), so the check mostly measures
when each tyre ran. 19 races stay flagged at fuel effects of 2, 3 and 4s; 34 are flagged at one
or more of them. Bahrain 2024 is flagged
despite its stops and compounds being checked.

The same-lap check removes that bias but has little power, so its 42 passes prove little.
Pooled over races, same-lap gaps have the right sign but are small:

| Pair | Races | Median gap | Share positive |
|---|---|---|---|
| Soft faster than medium | 21 | +0.03s | 52% |
| Medium faster than hard | 38 | +0.11s | 63% |
| Soft faster than hard | 20 | +0.12s | 65% |

Neither check verifies compound labels race by race.

## 2026-11-05: Wetness flags split, 9 races

`is_wet` is inter/wet compound only. `is_rain_reported` needs 2 consecutive rain samples and is
informational. Replaces the `is_wet` column in the 9-race table above, and that table's Canada
and Australia and Monaco rows predate the stint correction.

| Race | Laps | is_wet | is_rain_reported | Any flag |
|---|---|---|---|---|
| Spain 2024 | 1310 | 0 (was 20) | 0 | 167 (was 187) |
| Canada 2024 | 1272 | 846 (was 832) | 342 | 992 (was 993) |
| Brazil 2024 | 1137 | 1137 | 848 | 1137 |

Canada has 827 inter/wet laps on raw stints and 846 after correction, since in-laps get their
own tyres back. Other flag counts in the 9 races did not change.

Rain-reported laps on slicks stay in the dry model by default: 451 in usable races (British
2024 193, Dutch 2023 150, Belgian 2023 105, Canadian 2024 3).

## 2026-12-23: Data quality audit rerun, all 46 races of 2023-24

Setup: `scripts/audit_races.py` at commit 73ae51a,
full output in `notes/race_audit.csv` and `notes/stint_corrections.csv`. Changes since the
2026-11-05 run: Jolpica stops stand in where OpenF1 has no pit table (2023 rounds 1-6), stint
fixes are logged by kind (`off_by_one`, `red_flag_change`, `phantom_stint`, `dropped_car`),
red flags after the chequered flag are ignored, and races in `reference/manual_quarantine.csv`
are quarantined whatever the checks say.

| Metric | Value |
|---|---|
| Races audited | 46 |
| Pass | 28 |
| Corrected | 16 |
| Quarantined | 2 (both manual: Australia 2023, Canada 2023) |
| Usable races | 44 |
| Usable laps | 48,764 (45,774 not on inter/wet) |
| OpenF1 pit stops matching Jolpica | 1518 / 1518, over the 40 races with a pit table |
| Races with Jolpica as pit source | 6 (2023 rounds 1-6); their stop check is circular |

Corrections by kind:

| Kind | All races | Usable races |
|---|---|---|
| off_by_one | 206 | 121 |
| red_flag_change | 19 | 16 (all Monaco 2024, lap 1) |
| phantom_stint | 6 | 6 (Belgium 2024 4, Qatar 2024 2) |
| dropped_car | 21 | 20 |

Status changes against 2026-11-05 (37 to 44 usable):

| Race | Was | Now | Why |
|---|---|---|---|
| 2023 Bahrain, Saudi, Azerbaijan, Miami | quarantined | pass | Jolpica stops replace the missing pit table |
| 2023 Monaco | quarantined | corrected | same, plus 37 off_by_one against Jolpica stops |
| 2023 Australia | quarantined | quarantined | now for the manual reason, not the missing pit table |
| 2024 Belgium | quarantined | corrected | lap 45 stints of a 44-lap race logged as phantom_stint |
| 2024 Qatar | quarantined | corrected | 2 lap-1 retirements: phantom_stint + dropped_car, UNKNOWN never reaches laps |
| 10 races* | pass | corrected | only dropped_car: cars with no timed lap (DNS or lap-1 out) |

\* 2023 Belgian, Italian, Singapore, Qatar, São Paulo; 2024 Japanese, British, Mexico City,
São Paulo, Abu Dhabi. These cars contributed no laps before either.

Monaco 2024: 23 corrections before, now 16 red_flag_change (every lap-1 tyre swap under the red
flag) + 7 off_by_one (later stops, e.g. VER lap 52, HAM lap 51) + 4 dropped_car. The swapped
tyre's TyreLife counts from lap 1, the restart lap in OpenF1 (LEC HARD: 1, 2, 3).

TyreLife bias check: after an off_by_one fix, the next stint starts at OpenF1 age 0 in 74% of
164 cases and age 1 in 15%, against 9% age 1 for the other 1415 dry stints. No sign that the
fix leaves TyreLife a lap high.

| Year | Round | Race | Status | Pit source | Stops | off_by_one | red_flag | phantom | dropped |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | 1 | Bahrain | pass | Jolpica | 50 | 0 | 0 | 0 | 0 |
| 2023 | 2 | Saudi Arabian | pass | Jolpica | 24 | 0 | 0 | 0 | 0 |
| 2023 | 3 | Australian | quarantined | Jolpica | 65 | 54 | 3 | 0 | 1 |
| 2023 | 4 | Azerbaijan | pass | Jolpica | 23 | 0 | 0 | 0 | 0 |
| 2023 | 5 | Miami | pass | Jolpica | 20 | 0 | 0 | 0 | 0 |
| 2023 | 6 | Monaco | corrected | Jolpica | 37 | 37 | 0 | 0 | 0 |
| 2023 | 7 | Spanish | pass | OpenF1 | 43 | 0 | 0 | 0 | 0 |
| 2023 | 8 | Canadian | quarantined | OpenF1 | 33 | 31 | 0 | 0 | 0 |
| 2023 | 9 | Austrian | pass | OpenF1 | 63 | 0 | 0 | 0 | 0 |
| 2023 | 10 | British | pass | OpenF1 | 24 | 0 | 0 | 0 | 0 |
| 2023 | 11 | Hungarian | pass | OpenF1 | 36 | 0 | 0 | 0 | 0 |
| 2023 | 12 | Belgian | corrected | OpenF1 | 37 | 0 | 0 | 0 | 1 |
| 2023 | 13 | Dutch | pass | OpenF1 | 101 | 0 | 0 | 0 | 0 |
| 2023 | 14 | Italian | corrected | OpenF1 | 25 | 0 | 0 | 0 | 1 |
| 2023 | 15 | Singapore | corrected | OpenF1 | 25 | 0 | 0 | 0 | 1 |
| 2023 | 16 | Japanese | pass | OpenF1 | 43 | 0 | 0 | 0 | 0 |
| 2023 | 17 | Qatar | corrected | OpenF1 | 54 | 0 | 0 | 0 | 1 |
| 2023 | 18 | United States | pass | OpenF1 | 36 | 0 | 0 | 0 | 0 |
| 2023 | 19 | Mexico City | pass | OpenF1 | 38 | 0 | 0 | 0 | 0 |
| 2023 | 20 | São Paulo | corrected | OpenF1 | 67 | 0 | 0 | 0 | 3 |
| 2023 | 21 | Las Vegas | pass | OpenF1 | 31 | 0 | 0 | 0 | 0 |
| 2023 | 22 | Abu Dhabi | pass | OpenF1 | 37 | 0 | 0 | 0 | 0 |
| 2024 | 1 | Bahrain | pass | OpenF1 | 43 | 0 | 0 | 0 | 0 |
| 2024 | 2 | Saudi Arabian | pass | OpenF1 | 19 | 0 | 0 | 0 | 0 |
| 2024 | 3 | Australian | corrected | OpenF1 | 36 | 36 | 0 | 0 | 0 |
| 2024 | 4 | Japanese | corrected | OpenF1 | 54 | 0 | 0 | 0 | 2 |
| 2024 | 5 | Chinese | pass | OpenF1 | 40 | 0 | 0 | 0 | 0 |
| 2024 | 6 | Miami | pass | OpenF1 | 28 | 0 | 0 | 0 | 0 |
| 2024 | 7 | Emilia Romagna | pass | OpenF1 | 27 | 0 | 0 | 0 | 0 |
| 2024 | 8 | Monaco | corrected | OpenF1 | 23 | 7 | 16 | 0 | 4 |
| 2024 | 9 | Canadian | corrected | OpenF1 | 42 | 41 | 0 | 0 | 0 |
| 2024 | 10 | Spanish | pass | OpenF1 | 42 | 0 | 0 | 0 | 0 |
| 2024 | 11 | Austrian | pass | OpenF1 | 45 | 0 | 0 | 0 | 0 |
| 2024 | 12 | British | corrected | OpenF1 | 45 | 0 | 0 | 0 | 1 |
| 2024 | 13 | Hungarian | pass | OpenF1 | 40 | 0 | 0 | 0 | 0 |
| 2024 | 14 | Belgian | corrected | OpenF1 | 34 | 0 | 0 | 4 | 0 |
| 2024 | 15 | Dutch | pass | OpenF1 | 26 | 0 | 0 | 0 | 0 |
| 2024 | 16 | Italian | pass | OpenF1 | 30 | 0 | 0 | 0 | 0 |
| 2024 | 17 | Azerbaijan | pass | OpenF1 | 22 | 0 | 0 | 0 | 0 |
| 2024 | 18 | Singapore | pass | OpenF1 | 23 | 0 | 0 | 0 | 0 |
| 2024 | 19 | United States | pass | OpenF1 | 23 | 0 | 0 | 0 | 0 |
| 2024 | 20 | Mexico City | corrected | OpenF1 | 21 | 0 | 0 | 0 | 2 |
| 2024 | 21 | São Paulo | corrected | OpenF1 | 35 | 0 | 0 | 0 | 1 |
| 2024 | 22 | Las Vegas | pass | OpenF1 | 39 | 0 | 0 | 0 | 0 |
| 2024 | 23 | Qatar | corrected | OpenF1 | 60 | 0 | 0 | 2 | 2 |
| 2024 | 24 | Abu Dhabi | corrected | OpenF1 | 28 | 0 | 0 | 0 | 1 |

## 2026-12-23: Train/test split

Setup: `scripts/build_splits.py` from the 2026-12-23 audit, written to `splits.json`. Race level,
never lap level. Lap counts are laps not on inter/wet tyres, before any other flag.

| Group | Races | Laps | Notes |
|---|---|---|---|
| train | 35 | 37,420 | 2023 Bahrain to 2024 Dutch; 5 Jolpica-sourced; 481 rain-reported laps on slicks |
| test | 8 | 8,354 | 2024 Italy, Azerbaijan, Singapore, USA, Mexico City, Las Vegas, Qatar, Abu Dhabi |
| wet_check | 1 | | 2024 São Paulo, every lap on inter/wet |
| quarantined | 2 | | 2023 Australia, 2023 Canada |

All 8 test tracks also appear in the 2023 training races, so the test score measures a new race
at a known track, not a new track.

## 2026-12-23: Phase 1 CV, baselines and linear model

Setup: leave-one-race-out over the 35 training races (`scripts/phase1_cv.py`, summary by
`scripts/phase1_report.py`, full tables in `notes/phase1_cv_linear.md`). Test races not used.
Inputs use the trailing slow-lap flag; scoring uses all flags. Rain-reported laps are never
scored. Settings are picked on CV by mean per-race MAE, so the best CV numbers below are
slightly optimistic (best of 12 linear variants). MAE in seconds, ± one SE over races.

Reproduction of the quick check (centred-flag baselines, fuel left in): flat 0.803, global
slope 0.836, median per-race slope 0.820; second half: flat 0.847, median slope 0.870, own
first-half slope 0.694. Matches Pranav's numbers to within 0.001.

**Degradation error** (lap time minus the stint's first 3 usable laps; pre-race = only those
laps known; in-race = laps before the cut also known, wear slope updated with shrinkage):

| Model | Fuel in prediction | Pre-race, all laps | In-race, cut 25% | In-race, cut 50% |
|---|---|---|---|---|
| flat | none | 0.929 ± 0.162 | 0.808 | 0.766 |
| fuel-only | fixed 3s/race | 0.988 ± 0.124 | 0.905 | 0.729 |
| one average slope | fuel + wear as one slope | 0.958 ± 0.140 | 0.860 | 0.728 |
| linear, best pre-race (q=0, rain=1, track=1.0) | fitted trend, wear separate | 0.876 ± 0.151 | 0.792 | 0.753 |

- Pre-race, linear vs flat, paired: -0.053 ± 0.032 (19 of 35 races better). Not convincing.
- The in-race update is what helps: flat goes from 0.954 to 0.808 at the 25% cut and 0.958
  to 0.766 at 50%. Best shrink 10,000 (unshrunk is far worse at 25%: 2.01). The same-lap
  variant never beats the within-stint update.
- In-race, linear vs flat, paired: at best -0.020 ± 0.019. No real gain once the race's own
  laps are used.
- Linear only helps at known tracks (0.693 vs flat 0.720, 22 races); at the 13 new-track
  races it is no better than flat or one average slope.

**Stop step** (pace change across a stop, actual fuel-corrected at 3s/race, 889 stops in 33
races; 2 races have no stop with full windows):

| Model | Step MAE |
|---|---|
| flat (no change) | 1.118 ± 0.071 |
| one average slope (wear only) | 0.970 ± 0.065 |
| linear (q=1, rain=1, track=0.5) | 0.660 ± 0.060 |

Linear vs one average slope, paired: -0.310 ± 0.052 (26 of 33 races better). **Corrected
2026-12-23:** this gain does not come from the C-number offsets or per-compound wear. With
every lap treated as one compound the step MAE is 0.677 vs 0.685, so it comes from separating
tyre age from fuel. See "Phase 1 compound check" below.

**Absolute lap time after the cut**, conditional on the actual stops and compounds after it
(23,677 laps at 25%, 15,784 at 50%, 34 races):

| Model | Cut 25% | Cut 50% |
|---|---|---|
| naive (driver's last 5 laps) | 1.450 | 1.125 |
| naive + fixed fuel trend | 0.771 | 0.701 |
| linear (q=0, rain=0, track=1.0) | 0.734 | 0.602 |

Linear vs naive + fuel, paired: -0.037 ± 0.056 at 25% (not significant), -0.100 ± 0.038 at
50%. Most of the gap to the plain naive baseline is the fuel trend. Driver priors never help
at these cuts: CV picks prior weight 0.

**Other checks**
- Rain-reported training laps: including them looked slightly better on the mean (-0.022 ±
  0.015 pre-race). **Corrected 2026-12-23:** that is a one-race effect, see below. They stay
  excluded.
- Wet-tyre races: training without the 4 changes the 31 dry races' scores by under 0.005.
  The 4 races are just harder to score (in-race 0.77 with them, 0.62 without).
- Fitted fuel + track evolution: 3.75s over a race (physics alone about 3s).
- Wear curves for C1-C4 are smooth and concave, about +0.75s at age 10 and +1.4s at age 20.
  C5 has only 191 usable laps; its curve (+0.37s fresh, +3.7s at age 30) is noise and
  extrapolates past its 95th-percentile age of 22.

## 2026-12-23: Phase 1 compound check and one configuration

Setup: `scripts/phase1_compound.py`, full tables in `notes/phase1_compound.md`. Leave-one-race-
out over the 35 training races; test races not used. In-race: shrink 10,000, within-stint
update; absolute: same, driver prior weight 0. MAE in seconds, mean over races, each race's
two cuts averaged. Differences are per race, paired (negative = better), shown as mean ± SE,
median, races better.

**Rain-reported laps, per race.** The mean gain from including them is one race: British 2023
improves 0.53s pre-race at track weight 1.0 but 0.04s at weight 0, so it comes through
British 2024's track slope (193 rain-reported laps). The median race changes by -0.0003 to
-0.004s, and 18-20 of 35 races improve. Excluded.

**1. Ablation: compound terms on vs off** (q=1, rain=0, track=0.5, C5 separate, as first
fitted; "no compound" = every lap treated as C3). Reproduces Pranav's check exactly.

| Metric | Count | With | Without | With minus without | Median | Races better |
|---|---|---|---|---|---|---|
| Degradation, pre-race | 26,422 laps | 0.904 | 0.897 | +0.007 ± 0.004 | 0.000 | 15/35 |
| Degradation, in-race | 35,900 laps | 0.774 | 0.771 | +0.004 ± 0.004 | +0.001 | 16/35 |
| Stop step | 889 stops | 0.685 | 0.677 | +0.008 ± 0.004 | +0.003 | 15/33 |
| Stop step, compound change | 672 stops | 0.685 | 0.681 | +0.004 ± 0.004 | -0.000 | 17/33 |
| Absolute | 39,461 laps | 0.670 | 0.667 | +0.003 ± 0.007 | -0.002 | 18/34 |

Compound terms add nothing. The linear model's stop-step gain over the baselines comes from
separating tyre age from fuel. "Linear, no compound" is now a permanent baseline.

**2. One configuration on every metric**: linear, q=1, rain=0, track=0.5, C5 pooled into C4.
Against flat (naive + fixed fuel for absolute):

| Metric | Linear | Baseline | Diff | Median | Races better | No compound |
|---|---|---|---|---|---|---|
| Degradation, pre-race | 0.904 | 0.929 | -0.025 | -0.009 | 18/35 | 0.897 |
| Degradation, in-race | 0.774 | 0.787 | -0.013 | -0.002 | 19/35 | 0.771 |
| Stop step | 0.683 | 1.118 | -0.436 | -0.492 | 29/33 | 0.677 |
| Stop step, compound change | 0.683 | 1.116 | -0.434 | -0.439 | 28/33 | 0.681 |
| Absolute | 0.669 | 0.736 | -0.067 | -0.083 | 25/34 | 0.667 |

Pre-race linear vs flat has a median of -0.009 and only 18 of 35 races better, so a few races
drive the mean. Sensitivity, the best per-metric settings from the 15-variant run
(`notes/phase1_cv_linear.md`): pre-race degradation 0.876 (q=0, rain=1, track=1.0), stop step
0.660 (q=1, rain=1, track=0.5), absolute 0.734 / 0.602 at the 25% / 50% cuts (q=0, rain=0,
track=1.0, the per-cut values, not averaged). None changes a conclusion.

**3. Partial pooling (one time-boxed attempt).** Race slopes ridge-pooled (3,000 / 20,000 /
100,000, about 0.15x to 5x the median race's information), race-specific compound gaps
optionally pooled (10 / 60 / 400 or none, around their information of 60-85), C-number and
S/M/H versions, 24 variants, picked by CV on all stop steps. Race-specific gaps never help:
for every race ridge, every gap setting is worse than none. Picks: `cnumber race=3000
gap=none` and `sms race=3000 gap=none`.

Against linear, no compound, compound-change stops: C-number pick -0.018 ± 0.012 (median
-0.010, 20/33); S/M/H pick +0.003 ± 0.015 (median +0.005, 14/33). An attribution control,
pooled race slopes with no compound terms, scores 0.664; C-number vs that control is -0.001 ±
0.006 (median -0.003, 19/33). The small gain is all race-slope pooling (control vs no compound:
-0.017 ± 0.010, median -0.004, 20/33), not compound terms.

**Conclusion: the training races don't identify compound gaps.** Every compound term, global or
race-specific, C-number or S/M/H, lands within ±0.02s of none.
Fitted global gaps on all 35 races, fresh tyre vs the reference: C1 +0.02, C2 +0.08, C4(+C5)
-0.06s vs C3; S/M/H puts a fresh soft 0.13s *slower* than a medium and a hard 0.08s slower.
Too small and partly backwards to use in the simulator.

## 2026-12-23: Phase 1 LightGBM attempt (one time-boxed run), linear final

Setup: leave-one-race-out over the 35 training races; test set not run. Rules fixed in
`notes/decisions.md` before running. Script `scripts/phase1_boosting.py`, full tables in
`notes/phase1_boosting.md`. Fixed in-race settings: shrink 10,000, within-stint update,
driver prior weight 0. MAE in seconds, mean over races; differences paired by race.

**Base ridge check** (`scripts/phase1_ridge.py`, "linear, no compound" with race slopes
pooled, track weight 1.0, tried once):

| Race ridge | Pre-race degradation | Stop step | Absolute |
|---|---|---|---|
| 300 | 0.888 | 0.668 | 0.679 |
| 1,000 | 0.881 | 0.661 | 0.677 |
| 3,000 | 0.876 | 0.657 | 0.675 |

3,000 picked on stop step and fixed. Pooling is mixed against linear, no compound (track
0.5): better on stops (0.657 vs 0.677) and pre-race (0.876 vs 0.897), slightly worse on
absolute (+0.008, better in 10 of 34 races).

**LightGBM:** L1 objective, lr 0.03, L2 1.0, fitted on nested out-of-fold residuals of the
base (each training race's residuals from a base fitted without it and without the outer
held-out race), driver-within-race mean removed. Features: tyre age, age at stint start, race
fraction, race length, stint number, S/M/H, C-number (C5 to C4), start track and air temperature,
the base's race-slope prior. No IDs. 12 settings; the best by stop step + pre-race degradation
is num_leaves 7, min_child_samples 500, 100 trees. Bigger trees (31 leaves, 1,000 trees) get
worse on every metric.

Win rule against the base (picked setting):

| Metric | Base | LightGBM | Mean diff | SE | Median diff | Races better | Rule |
|---|---|---|---|---|---|---|---|
| Degradation, pre-race | 0.876 | 0.866 | -0.010 | 0.012 | +0.006 | 16/35 | fail |
| Degradation, in-race | 0.769 | 0.766 | -0.003 | 0.010 | +0.002 | 17/35 | - |
| Stop step | 0.657 | 0.661 | +0.004 | 0.006 | +0.001 | 16/33 | fail |
| Absolute | 0.675 | 0.657 | -0.017 | 0.012 | -0.018 | 23/34 | pass |

**Verdict: linear is final** (the base: linear, no compound, race ridge 3,000, track weight
1.0). LightGBM fails both required metrics; the median race is slightly worse on both. Its
absolute gain (-0.017 ± 0.012, 23/34) is under 1.5 SE, picked as the best of 12, and not
part of the rule, so it is noted, not acted on. No further variants.

Wear-curve check (picked setting, fitted on all 35 races, second stint from lap 20 of 57):
the base curve is concave (0.67s at age 10, 1.27s at 20, 1.89s at 35). LightGBM adds
0.03-0.06s up to age 25, then steepens it (+0.32s by age 35, where training laps are
few). Compound labels move it by under 0.015s. Monotonic and sensible, with no compound
signal.

**Signed stop residuals** (Phase 2 compound-gap evidence). Out-of-fold base with no compound
terms, so equal wear across compounds is assumed. Error = actual fuel-corrected step minus
predicted; regressed on an intercept + (new is c) − (old is c), medium the reference; 95%
interval from 2,000 bootstrap resamples of races. 889 stops, 33 races.

| Track weight | Hard vs medium | Soft vs medium | Intercept |
|---|---|---|---|
| 0.5 | +0.055 (-0.085 to +0.215) | +0.168 (+0.023 to +0.305) | -0.163 |
| 1.0 | +0.054 (-0.084 to +0.210) | +0.143 (0.000 to +0.271) | -0.141 |

The track-0.5 numbers match the review's (+0.05, +0.17). Reading: hard vs medium is probably
small in race pace. Soft slower than medium is backwards, likely confounded by when softs are
run (short stints, late or at tracks where they are not the race tyre), so it is not used as a
simulator prior. The negative intercept says new stints come out about 0.15s faster than the
base predicts whatever the compound, i.e. the step is underpredicted overall.

## 2026-12-23: Final model confirmed, checks before the test run

Final model (confirmed): linear, no compound, race slopes pooled at ridge 3,000, track weight
1.0, in-race shrink 10,000, within-stint update, driver prior weight 0. CV on the 35 training
races only; script `scripts/phase1_pretest_checks.py`.

**Stop-step bias is half fuel correction.** Actual steps are fuel-corrected at the fixed 3.0s
per race, but the model fits 3.74s (all 35 races; 3.60-3.80s across folds). Rescored with
each fold's fitted value, the mean step error (predicted minus actual, 889 stops) falls from
+0.135s to +0.070s (race-mean +0.119 to +0.053), and step MAE barely moves (0.657 to 0.655).
So about half of the "new stint faster than predicted" bias is the metric's fuel constant.
The metric is not changed, and the simulator gets no stop bonus.

**Far-off input laps don't matter.** Input laps over 5s slower than the driver's median lap of
the race: 64 of 31,286. Dropping them from training (scoring unchanged): pre-race degradation
0.8760 to 0.8767, stop step 0.6572 to 0.6562, absolute 0.6746 to 0.6733. Left in.

**Expected test result, written before the test run** (`notes/phase1_test_expected.md`). All 8
test tracks are in training, so the comparable CV is the 22 known-track training races.
`scripts/phase1_test.py --dry-run` runs the same scoring code on training folds and reproduces
the saved CV exactly (max per-race difference 0).

| Metric | Count | Final | vs flat / naive+fuel | vs linear, no compound |
|---|---|---|---|---|
| Degradation, pre-race | 17,274 laps | 0.840 | -0.085 ± 0.038 (14/22) | -0.030 ± 0.018 (12/22) |
| Degradation, in-race 25% | 13,870 laps | 0.726 | -0.022 ± 0.036 (15/22) | -0.003 ± 0.013 (10/22) |
| Degradation, in-race 50% | 9,213 laps | 0.657 | -0.036 ± 0.027 (14/22) | +0.003 ± 0.006 (10/22) |
| Stop step | 562 stops, 21 races | 0.687 | -0.536 ± 0.084 (18/21) | -0.027 ± 0.016 (11/21) |
| Absolute 25% | 15,400 laps | 0.754 | -0.001 ± 0.091 (14/22) | +0.012 ± 0.013 (9/22) |
| Absolute 50% | 10,185 laps | 0.633 | -0.082 ± 0.070 (15/22) | +0.011 ± 0.007 (8/22) |

Expected: clear wins over the baselines on stop step and pre-race degradation; in-race
degradation and absolute at 25% about level with flat and naive + fuel; against linear, no
compound, small gains on pre-race and stops and slightly worse absolute.

**Frozen-prior sensitivity skipped:** driver prior weight is 0, so freezing priors before Italy
2024 changes nothing.

## 2026-12-23: Phase 1 test result (one run)

Setup: final model (linear, no compound, race ridge 3,000, track weight 1.0, in-race shrink
10,000, within-stint update, driver prior weight 0) fitted on the 35 training races only and
scored once on the 8 test races (`scripts/phase1_test.py --test`). It ran first time, with no
crash and no rerun. **These are new races at known tracks**: every test track has a 2023 race in
training. **Absolute error is conditional on the actual stops and compounds after the cut.**
Full per-race and per-compound tables in `notes/phase1_test.md`. MAE in seconds, mean over
the 8 races; differences paired by race, with SE, median, races better and a 95% bootstrap
interval over races (10,000 resamples). Negative = final better.

| Metric | Count | Final (95%) | vs flat / naive+fuel | vs fuel-only | vs avg slope | vs linear, no compound |
|---|---|---|---|---|---|---|
| Degradation, pre-race | 6,091 laps | 0.663 (0.560-0.755) | -0.085 ± 0.060, med -0.024, 5/8 (-0.202 to +0.015) | -0.019 ± 0.065, 4/8 | +0.010 ± 0.042, 3/8 | -0.022 ± 0.018, med -0.009, 6/8 (-0.059 to +0.007) |
| Degradation, in-race 25% | 5,047 laps | 0.621 (0.539-0.701) | -0.082 ± 0.055, med -0.009, 6/8 (-0.197 to +0.003) | -0.061 ± 0.059, 5/8 | -0.021 ± 0.035, 5/8 | -0.021 ± 0.018, 6/8 |
| Degradation, in-race 50% | 3,357 laps | 0.617 (0.548-0.687) | -0.043 ± 0.030, med -0.031, 5/8 (-0.102 to +0.006) | **+0.061 ± 0.029, 2/8 (+0.015 to +0.118)** | **+0.052 ± 0.029, 2/8 (+0.003 to +0.108)** | -0.008 ± 0.004, 6/8 |
| Stop step | 162 stops | 0.566 (0.471-0.665) | -0.333 ± 0.127, med -0.295, 7/8 (-0.556 to -0.094) | same as flat | -0.158 ± 0.105, 6/8 | -0.023 ± 0.030, med -0.002, 5/8 |
| Absolute 25% | 5,578 laps | 0.606 (0.525-0.688) | -0.061 ± 0.027, med -0.069, 6/8 (-0.109 to -0.011) | | | -0.010 ± 0.014, 3/8 |
| Absolute 50% | 3,658 laps | 0.508 (0.452-0.561) | -0.157 ± 0.039, med -0.150, 8/8 (-0.230 to -0.090) | | | -0.001 ± 0.002, 4/8 |

Against naive (no fuel), absolute: -0.656 (25%) and -0.561 (50%), 8/8 each.

Per compound (pooled over laps or stops): pre-race degradation hard 0.646 (3,889 laps),
medium 0.655 (2,090), soft 0.921 (112, indicative only, worse than flat's 0.869). Absolute:
hard 0.551 (6,927), medium 0.566 (2,038), soft 0.908 (271, indicative only). Stop steps: 97
medium-to-hard, 30 hard-to-hard, 26 hard-to-medium; 7 stops involve softs (indicative only).

**Against the expected result** (CV on the 22 known-track training races):
- Raw MAE is lower on test for every model, the baselines too (flat pre-race 0.747 vs 0.925
  in CV). The test races are easier, so compare the gains, not the levels.
- Pre-race degradation vs flat: -0.085, as expected (-0.085). But the gains over fuel-only
  (-0.019 vs -0.143) and average slope (+0.010 vs -0.121) mostly vanish. **Worse than CV.**
- In-race degradation at 50%: **worse than CV, and a likely (not proven) weakness against the
  simple baselines.** Fuel-only and average slope beat the final model by 0.05-0.06s, in 6 of
  8 races (CV had the final model 0.06-0.09s better). The t-intervals include zero (below).
  Mexico City, Abu Dhabi and Singapore drive most of it: 0.43 of the 0.49s summed per-race loss
  vs fuel-only, 0.40 of 0.42 vs average slope (Mexico City alone +0.23 / +0.21).
- Stop step vs flat: -0.333 vs -0.536 expected. A smaller gain, still clear (7/8). Qatar
  (4 stops) is the one race where flat wins.
- Absolute vs naive + fuel: better than expected (-0.061 / -0.157 vs -0.001 / -0.082).
- Against linear, no compound: in line with CV on pre-race (-0.022 vs -0.030) and stops (-0.023
  vs -0.027), and level on absolute (expected slightly worse).

No tuning follows from this. Logged as found.

**95% t-intervals for the test differences** (added 2026-12-23, from the saved results in
`data/processed/phase1_test.parquet`; mean ± t(7 df) × SE over the 8 races). The percentile
bootstrap over 8 races in the table above is too narrow: with so few races it ignores the
uncertainty in the SE itself. Use these.

| Difference (final minus baseline) | Mean | 95% t-interval |
|---|---|---|
| Stop step vs flat | -0.333 | -0.635 to -0.032 |
| Stop step vs average slope | -0.158 | -0.407 to +0.091 |
| Stop step vs linear, no compound | -0.023 | -0.093 to +0.047 |
| Pre-race degradation vs flat | -0.085 | -0.228 to +0.058 |
| Pre-race degradation vs average slope | +0.010 | -0.088 to +0.108 |
| In-race 50% vs fuel-only | +0.061 | -0.007 to +0.129 |
| In-race 50% vs average slope | +0.052 | -0.015 to +0.120 |
| Absolute 25% vs naive + fuel | -0.061 | -0.125 to +0.003 |
| Absolute 50% vs naive + fuel | -0.157 | -0.250 to -0.065 |

Only stop step vs flat and absolute 50% vs naive + fuel exclude zero. The model doesn't beat
average slope on pre-race degradation (0.663 vs 0.653, better in 3 of 8 races).

## 2026-12-23: Phase 2 stage A, deterministic replay (hindsight mode): FAIL

Setup: rules fixed in `notes/decisions.md` before this run (commit ff63274). 31 dry training
races, cuts at 25% and 50%, each race the mean of its two cuts. Hindsight mode: actual stops,
compounds, tyre ages and SC/VSC/red timeline; lap times, pit loss and neutralised laps
predicted. Tyre model fitted on the other 34 training races, components on the other 30 dry
races. Script `scripts/phase2_stage_a.py`, full per-race table in `notes/phase2_stage_a.md`.
Position error over classified finishers running at the cut; gap error in seconds over
lead-lap finishers. Differences paired by race; negative = replay better.

| Metric | Replay | Pace-only | Diff (SE), median, better | Carry-forward | Diff (SE), median, better |
|---|---|---|---|---|---|
| Position MAE | 1.53 | 1.66 | -0.131 (0.070), -0.133, 22/31 **fail** | 1.92 | -0.388 (0.115), -0.389, 24/31 pass |
| Finish gap MAE (s) | 14.96 | 14.83 | +0.13 (1.05), -0.16, 16/31 **fail** | 23.14 | -8.18 (3.09), -11.27, 26/31 pass |
| Gap MAE at 75% (diagnostic) | 9.65 | 10.06 | -0.41 (0.32), 19/31 | 21.36 | -11.71 (2.11), 28/31 |
| Spearman (diagnostic) | 0.892 | 0.880 | +0.013 (0.007), 23/31 | 0.845 | +0.047 (0.015), 24/31 |

The replay beats carry-forward clearly but doesn't beat pace-only by the rule: on position it
is 1.9 SE better (22 of 31 races); on finish gap it is level.

Fitted components (all 31 dry races, for reference): neutralised-lap pace 1.46× green under
SC, 1.16× under VSC, 1.03× on the restart lap; green pit loss 18-30s by track (pooled 23.1s);
stop under SC 12.2s, under VSC 23.9s; SC train spacing 0.45s.

**Why the worst races miss:**
- **Monaco 2024 (replay gap error 59s vs pace-only 31s):** the in-race wear update estimates a
  *negative* wear slope from the early laps (g = -0.11 s/lap at the 25% cut, -0.08 at 50%). The
  within-stint update absorbs fuel burn, and early Monaco laps got faster. Carried forward as
  tyre wear, it makes Leclerc's 78-lap set 5s a lap faster than reality by the end. Hamilton
  and Verstappen lose that false benefit when their stop resets tyre age, so they are predicted
  about 3.5s a lap slower after it (+186s and +178s). Elsewhere g stays within -0.03 to +0.03.
  The quadratic wear curve also peaks near age 55 and falls beyond it, where training data
  are thin (99th percentile of age 42-50), which adds to Monaco's error.
- **Bahrain 2023 (50s, pace-only 48s), Hungary 2024 (26s), Spain 2023:** traffic in the driver
  offsets. Gasly, Tsunoda, Albon and Bottas lapped 2.5s slower before the 25% cut than after it,
  while Verstappen in clean air was only 0.7s slower. Offsets from laps before the cut assume
  the midfield stays stuck, which costs about 2s a lap over the rest of the race. Both models
  share it; this is stage A2's (traffic) problem.
- **Singapore 2023, Austria 2024:** incidents and penalties (out of scope), e.g. Verstappen's
  Austria 2024 collision damage: actual slower than predicted.

Diagnostic only, not a rule change: without Monaco 2024 the position comparison would pass
(-0.173 ± 0.058, 22/30), and finish gap would still fail (-0.79 ± 0.53, 16/30).

## 2026-12-23: Stage A fix attempt: still FAIL (finish gap); constrained tyre model kept

Setup: the one allowed fix, fixed in `notes/decisions.md` before running (commit b76c139).
Tyre wear plus the in-race update g × age made non-decreasing in tyre age (running maximum),
also used for the driver offsets. It changes laps after the cut in 16 of 62 race-cuts (g is
negative in 34 of 62). Same 31 races, rule and components (old VSC component). Run once
(`scripts/phase2_stage_a.py --fix`, `notes/phase2_stage_a_fix.md`).

| Metric | Fixed replay | Pace-only | Diff (SE), median, better | Carry-forward | Diff (SE), median, better |
|---|---|---|---|---|---|
| Position MAE | 1.48 | 1.66 | -0.180 (0.057), -0.150, 23/31 pass | 1.92 | -0.437 (0.101), -0.450, 24/31 pass |
| Finish gap MAE (s) | 13.86 | 14.83 | -0.97 (0.55), -0.27, 17/31 **fail** | 23.14 | -9.28 (2.49), -11.27, 26/31 pass |

Against the first stage A run: position 1.53 to 1.48, finish gap 14.96 to 13.86. Monaco 2024
drops from 59s to about 30s of gap error (Hamilton +68s, Verstappen +61s, from +186/+178).
The rest of Monaco's error is cruising leaders against fresh-tyre cars, which a flat wear
curve can't show.

**Stage A fails: the replay doesn't beat pace-only by our rule on finish gap error** (1.8 SE,
better in 17 of 31 races; the rule needs 2 SE and 60%). It passes on position. Per the
clarification in `notes/decisions.md`, the constrained tyre model is kept, since pace-only has
no tyre wear and can't compare strategies.

## 2026-12-23: VSC diagnosis: partial laps inflated the VSC stop loss

The first component labelled a lap VSC by the leader's lap window, so its 1.16 pace ratio
mixes partly neutralised laps, and a fully neutralised in-lap's real slowdown was booked as
pit loss (VSC stop 23.9s vs green 23.1s). Measured from each car's own neutralised seconds (31
dry training races; laps with any SC or red excluded):

| Share of own lap under VSC | Laps | Median ratio to green | IQR |
|---|---|---|---|
| 0 | 30,297 | 1.000 | 0.993-1.008 |
| 0-25% | 55 | 1.060 | 1.010-1.083 |
| 25-50% | 48 | 1.132 | 1.104-1.155 |
| 50-75% | 73 | 1.229 | 1.200-1.257 |
| 75-95% | 32 | 1.305 | 1.287-1.345 |
| 95-100% | 22 (3 races) | 1.380 | 1.366-1.442 |

Stop loss with each lap's VSC share accounted for (95% bootstrap over races):

| Stops | Count | Races | Median loss | 95% interval |
|---|---|---|---|---|
| Green | 850 | 31 | 23.01s | 21.96-24.17 |
| In-lap at least half under VSC | 15 | 4 | 18.93s | 13.22-26.81 |
| Partly under VSC | 25 | 7 | 14.28s | 12.76-32.81 |

A VSC stop is plausibly about 4s cheaper than a green one, but on 15 stops in 4 races the
interval overlaps green. Corrected component (used from A2 on): pace slope 0.38 in the VSC
share of the lap, stop loss reduced by 4.15s × the in-lap's VSC share (values on all 31 races;
refitted per fold).

**Traffic in the offsets (review check reproduced):** a car with all its usable pre-cut laps
within 2s of the car ahead is predicted 15.2s too slow at the finish relative to one with none
(stage A, slope within race-cut; positive in 27 of 31 races; within-race correlation 0.24).
With the fixed tyre model: 15.7s, 27/31, 0.30.

## 2026-12-23: Phase 2 stage A2, replay with traffic (hindsight mode): FAIL

Setup: rules fixed in `notes/decisions.md` before running (commit 282ab2e). A2 = fixed stage A
+ clean-air driver offsets + traffic (pass model, holding, dirty air) + time-based VSC.
31 dry training races, cuts at 25% and 50%, everything fitted without the replayed race.
Pace-only uses the same time-based VSC. Script `scripts/phase2_stage_a2.py`, full tables in
`notes/phase2_stage_a2.md`.

**Component checks (leave one race out).**
- Pass model: 6,677 green following laps within 1.0s, 904 passes. Brier 0.1015 vs base rate
  0.1276, -0.026 ± 0.007, better in 28 of 31 races. It passes on its own. Passing needs about
  1.5s a lap of pace advantage for P = 0.5 (1.16-1.66 by track).
- Dirty-air loss: fitted at 0.000s a lap (folds -0.014 to +0.017); no better than no loss on
  2,862 held-out laps (+0.001 ± 0.0005). **Correction (2026-12-23):** this does not mean
  traffic costs nothing. It covers only followers not expected to be faster than the car
  ahead, measured against driver levels that often already include traffic. Fitted with
  driver-within-race and race-lap effects on all usable laps, a lap starting within 1s of the
  car ahead costs +0.320s (race-clustered SE 0.027, positive in 31 of 31 races) and one within
  1-2s +0.157s (SE 0.016, 30 of 31); on first-quarter laps +0.298s and +0.160s.
- Held gap behind a slower car: 0.67s.

| A2 vs | Position MAE: A2 / baseline, diff (SE), better | Finish gap MAE (s): A2 / baseline, diff (SE), better |
|---|---|---|
| Pace-only | 1.61 / 1.67, -0.062 (0.067), 18/31 **fail** | 16.20 / 14.74, +1.46 (1.02), 12/31 **fail** |
| Carry-forward | 1.61 / 1.92, -0.305 (0.109), 20/31 pass | 16.20 / 23.14, -6.94 (2.45), 21/31 pass |
| Stage A fixed | 1.61 / 1.48, +0.131 (0.089), 12/31 | 16.20 / 13.86, +2.34 (0.78), 9/31 |

**A2 is worse than stage A fixed** on both metrics. Diagnostics (one change at a time, finish
gap MAE in seconds, negative = the change helps):

| Change | Position diff (SE), better | Finish gap diff (SE), better |
|---|---|---|
| Clean-air offsets, pace-only | +0.169 (0.046), 6/31 | +0.80 (0.46), 10/31 |
| Traffic on pace-only with clean-air offsets | -0.187 (0.061), 16/31 | -0.26 (0.30), 16/31 |
| Tyre model vs pace-only, both clean-air offsets | -0.245 (0.060), 26/31 | -1.70 (0.48), 22/31 |
| Traffic on the tyre model, clean-air offsets | +0.014 (0.095), 14/31 | **+2.36 (0.72), 9/31** |
| Time-based VSC (A2) | +0.001 (0.007) | -0.01 (0.16) |
| Time-based VSC (pace-only) | +0.014 (0.015) | -0.09 (0.25) |

- The tyre model is the one consistent gain (26/31 and 22/31 races).
- With the tyre model, clean-air offsets left finish gap level (-0.01s against fixed stage A;
  note this compares time-based with old VSC handling, whose effect is under 0.1s) and made
  position worse (+0.117, SE 0.036, better in only 6 of 31 races).
- The clean-air offsets make things worse. 589 of 1,198 driver-cuts have fewer than 5
  clean-air laps and use the fallback, which corrects nothing because the dirty-air loss is
  0. Those cars keep traffic in their offsets, and the traffic model then holds them again:
  the traffic-share slope of the finish error rises from 15.7s (fixed stage A) to 19.4s.
- The deterministic pass rule (pass only if P >= 0.5, i.e. about 1.5s a lap faster) holds
  moderately faster cars indefinitely, where in reality 13.5% of following laps end in a pass.
  It would allow only 199 (22.0%) of the 904 real passes.
- The VSC correction changes almost nothing (few VSC laps after the cuts).

Worst A2 races: Bahrain 2023 (50s; Gasly +72s, Tsunoda +64s, the traffic-bound midfield),
Hungary 2024 (32s; Pérez +92s, Russell +73s), Austria 2024 (26s; Verstappen -37s, collision
damage), São Paulo 2023 (25s, from 11s in stage A: Pérez, Tsunoda, Gasly, Stroll held), Singapore
2023 (23s; Alonso -62s, incident and penalty), Austria 2023 (21s; Stroll +58s, Russell +49s).

The one allowed A2 fix attempt has not been used; it is proposed for review first.

## 2026-12-23: Stage A2 fix attempt: PASS, becomes the simulator base

> On the original table. Official numbers since the lap-count correction: position MAE 1.434,
> gap MAE 12.52s, both rules still pass (section at the end).

Setup: the one allowed A2 fix, fixed in `notes/decisions.md` before running (commit 8c9b0ac):
cumulative pass rule + driver offsets from all usable pre-cut laps with fitted traffic costs
taken off. Time-based VSC, fixed tyre model, everything fitted without the replayed race,
same 31 dry training races and rule. Run once (`scripts/phase2_stage_a2_fix.py`, tables in
`notes/phase2_stage_a2_fix.md`).

**Component checks (leave one race out, before the replay run).**
- Traffic costs per fold: within 1s +0.320s (folds 0.305-0.329), 1-2s +0.157s (0.148-0.161).
  Held-out residual MAE after lap and driver effects: 0.3318 with the costs taken off vs 0.3408
  without, -0.0090 ± 0.0015, better in 27 of 31 races.
- Pass rules on the 2,600 actual following episodes (904 real passes): the cumulative rule
  predicts 507 passes (308 in episodes where one happened), against 217 (186) for the old
  P >= 0.5 rule. Per-race count error -12.8 vs -22.2.
  - **Correction (2026-12-23):** this count is biased low and the "under-predicts passing
    by about 44%" claim is withdrawn.
  - An episode ends when a pass happens, so a rule applied to the real episodes never sees
    the laps a car would have spent behind had it not passed. Σ(1 − Π(1 − p)) on the same
    truncated episodes is only 612/842 = 0.73 of the unbiased Σp, even if the pass model
    were exact. (Pranav estimates about 0.80; 0.73 is what these episodes give.)
  - The unbiased comparisons are Σp over real following laps, 842 vs 904 (−7%), and full
    simulated races, 991 vs 1,054 passes after the cut (−6%, deterministic rule).
  - The per-race count is still poor: randomised-PIT 80% coverage 0.613 in full races.

| A2 fix vs | Position MAE: fix / baseline, diff (SE), median, better | Finish gap MAE (s): fix / baseline, diff (SE), median, better |
|---|---|---|
| Pace-only | 1.42 / 1.67, -0.250 (0.051), -0.200, 26/31 **pass** | 12.45 / 14.74, -2.29 (0.48), -1.69, 27/31 **pass** |
| Carry-forward | 1.42 / 1.92, -0.494 (0.101), -0.450, 25/31 **pass** | 12.45 / 23.14, -10.69 (2.46), -12.61, 28/31 **pass** |
| Fixed stage A | 1.42 / 1.48, -0.057 (0.033), 19/31 | 12.45 / 13.86, -1.41 (0.43), 27/31 |

Diagnostics, one change at a time from fixed stage A with time-based VSC (explanation only):

| Change | Position diff (SE), better | Finish gap diff (SE), better | Traffic-share slope |
|---|---|---|---|
| None (fixed stage A, time-based VSC) | | | 16.0s |
| Costed offsets alone | -0.046 (0.026), 15/31 | -1.25 (0.43), 23/31 | 6.3s |
| Cumulative traffic alone | -0.041 (0.031), 17/31 | +0.30 (0.18), 11/31 | 16.7s |
| Both (A2 fix) | -0.067 (0.032), 21/31 | -1.30 (0.37), 27/31 | 7.5s |

- Most of the finish-gap gain comes from the traffic-costed offsets, which halve the bias
  against cars that start in traffic (slope 16.0s to 7.5s; within-race correlation 0.31 to
  0.15).
- The traffic simulation on its own still slightly hurts finish gap (+0.30s), and adds a
  little on position. Combined with the costed offsets it is level on gap with offsets alone
  (12.45 vs 12.51s) and best on position. Its total pass count is close (−6% in full races, see
  the correction above), but per-race counts are poorly calibrated, so the traffic model is
  weak, even though the combined replay passes.

Worst races (A2 fix finish gap error): Bahrain 2023 43s (traffic-bound midfield: Gasly +69s,
Bottas +55s, Tsunoda +55s, still too slow), Monaco 2024 30s (cruising leaders against
Hamilton's and Verstappen's fresh tyres, +77s/+69s), Hungary 2024 25s (Pérez +64s, Russell
+60s), Singapore 2023 23s (Alonso, Hülkenberg and Zhou incidents and penalties), Qatar 2023
16s, Australia 2024 14s.

## Phase 2 stage B: Monte Carlo, hindsight mode (2026-12-23): FAIL

**Setup:**
- 31 dry training races, cuts at 25% and 50%, 1,000 runs per race and cut, fixed seeds.
- Every component fitted leave-one-race-out around the A2 fix base. Rules fixed in
  decisions.md and notes/phase2_stage_b.md before running.
- Script `scripts/phase2_stage_b.py`; full report `notes/phase2_stage_b_result.md`; PIT
  plot `notes/figures/phase2_stage_b_pit.png`.
- With every component off the simulator equals the A2 replay on all 62 race-cuts (to 1e-9 s,
  asserted).
- Monza 2023 (202314): 7 cars have no lap-51 row and an empty lap-52 row (TotalLaps 52), so
  neither A2 nor the simulator gives them a finish time. They're left out of scoring, as A2's
  scoring already did. This is a pre-existing data quirk, not fixed here.

**Component checks** (held-out coverage of central 50/80/95%):

| Component | 50% | 80% | 95% | Result |
|---|---|---|---|---|
| Lap noise, single laps (28,932) | 0.501 | 0.800 | 0.950 | pass |
| Lap noise, stint means (1,525) | 0.501 | 0.775 | 0.941 | pass |
| Driver pace effect d (1,155) | 0.557 | 0.817 | 0.942 | pass |
| Race slope (62) | 0.629 | 0.839 | 0.935 | FAIL, flagged (too wide; mean slope error +0.006 s/lap per lap not modelled) |
| Pit loss (858 stops) | 0.350 | 0.684 | 0.928 | FAIL, flagged |
| Passing, actual episodes (31 races) | 0.161 | 0.226 | 0.258 | FAIL as computed (612 vs 904); biased low, see below |
| Retirements (62 race-cuts, rule 80% ±10) | 0.419 | 0.726 | 0.935 | pass (expected 65.9 vs 59) |

- **Driver pace shift:**
  - Reproduces Pranav's SDs: 0.355s (25% cut) and 0.315s (50% cut).
  - Split at 25%: τ = 0.255s, pre-cut error v_pre 0.056 s², post-cut noise 0.018 s².
  - Split at 50%: τ = 0.229s, v_pre 0.027 s², post-cut noise 0.025 s².
  - The iid σ²/n understates the pre-cut error by about 2× (serial correlation).
  - By pre-cut lap terciles the fitted variance tracks the observed one: 0.125/0.096/0.077 vs
    0.128/0.104/0.066.
- **Race slope SD:** 0.027 (25%) and 0.022 (50%) s/lap per lap of age.
- **Passing gate:**
  - As computed, it failed on (a): −32% on the actual episodes.
  - **Correction (2026-12-23):** (a) was the wrong test. Episodes end when a pass happens,
    so Σ(1 − Π(1 − p)) on real episodes is biased low (612/842 = 0.73 of the unbiased value
    even for an exact model). The unbiased totals are close:
    - Σp over real following laps: 842 vs 904 (−7%);
    - full simulated races: 992 vs 1,054 (−5.8%).
  - Random passing still fails the gate on (b) count coverage: per-race-cut counts 0.613 at
    80% (limit 0.70-0.90). So the decision doesn't change: the scored run uses the
    deterministic cumulative rule, flagged. That rule's full-race total is 991 (−6.0%).

**Scored run** (deterministic passing, all other components on):

| Rule | Positions | Finish gaps |
|---|---|---|
| Coverage 50/80/95% (margins ±8/±6/±4) | 0.531 / 0.815 / 0.969 (randomised PIT) **pass** | 0.546 / 0.802 / 0.936 **pass** |
| (a) vs deterministic A2 | RPS 0.0686 vs 0.0985, −0.030 (SE 0.004), 30/31 **pass** | CRPS 9.96 vs 12.45s, −2.49 (0.42), 29/31 **pass** |
| (b) vs A2 + past errors (95% upper < +5%) | 0.0686 vs 0.0748, upper −0.0023 < 0.0037 **pass** | 9.96 vs 9.59s, upper +1.02 > 0.48 **FAIL** |

- Raw position intervals (information only) cover 0.688 / 0.883 / 0.999.
- **Stage B fails on one condition: finish-gap CRPS against A2 plus its past errors.**
- **Diagnosis (explanation only):** the failure is a shift in location, not in spread.
  - A2's gap errors are centred (median +0.3s), but the simulation moves gaps up by a median
    3.9s (85% of cars).
  - 71% of actual gaps fall below the simulated median; the gap PIT histogram slopes down.
  - Cause: each run measures gaps to its own luckiest first finisher (A2's leader is that
    car in 60% of runs), so random pace pushes gaps up.
  - **Correction (2026-12-23): it is not slow stops.** Each component turned on alone (all
    31 races, 1,000 runs, the scored seeds) moves the simulated gap away from A2's by:

    | Component alone | Median shift | Mean shift | Share of cars moved up |
    |---|---|---|---|
    | All on | +3.91s | +5.63s | 85% |
    | Driver pace shift | +2.84s | +4.34s | 85% |
    | Lap noise | +1.19s | +1.68s | 74% |
    | Pit loss | 0.00s | +0.50s | 33% |
    | Race slope | 0.00s | +0.10s | 44% |
    | Retirements | 0.00s | −0.62s | 0% |

    Pranav's 11-race, 200-run check gave pace +3.5s, noise +1.2s and pit 0.0s; these
    numbers agree.
  - The coverage rule tolerates this because the intervals are wide; CRPS doesn't.
- **Spread by component** (mean predictive SD, each component on alone):
  - driver pace shift adds the most to finish gaps (13.7s of 17.1s all-on);
  - retirements add the most to positions (2.2 of 2.9 places);
  - pit loss 6.6s, lap noise 6.1s, slope 2.3s, passing 2.2s.
- **Worst races by gap CRPS:** Bahrain 2023 33.7s (A2 43.5s), Monaco 2024 28.7s, Hungary
  2024 20.6s, Singapore 2023 13.3s, Austria 2024 12.4s. These are the A2 worst races; the
  spread helps (A2 point CRPS is higher in every one) but doesn't cover the A2 misses
  there.
- The τ multiplier was not run. Pranav replaced it with the fix below.

## Phase 2 stage B fix: offset shrinkage and race-level pit loss (2026-12-23): PASS on the original table

> On the corrected table it fails the 50% gap limit by one car (0.581 vs 0.58) and is kept
> under the rule fixed before scoring. Official coverage: gaps 58/83/94%, positions 54/83/97%
> (section at the end).

**Setup:**
- Same 31 races, cuts, seeds, 1,000 runs and rules as stage B; deterministic passing; scored
  once, no other variants.
- Rules and the decided outcome were committed before scoring (0334323).
- Report: `notes/phase2_stage_b_fix_result.md`. Plot: `notes/figures/phase2_stage_b_fix_pit.png`.

**The two parts:**
1. Each car's pre-cut offset is shrunk towards the field mean before uncertainty is added.
   - λ = s² / (s² + v_pre).
   - The shift has mean −(1 − λ)(offset − field mean) and variance λ v_pre + τ².
   - τ² is refitted around the shrunk mean.
2. One race-level pit-loss error per run, plus stop residuals centred within each race.

**Component checks** (leave one race out, before scoring):

| Check | 50% | 80% | 95% | Result |
|---|---|---|---|---|
| Driver pace effect d, shrunk mean (1,155) | 0.558 | 0.825 | 0.944 | pass |
| Pit loss, race + stop draws (858 stops) | 0.529 | 0.817 | 0.965 | pass (first version 0.350/0.684/0.928) |

- **Shrinkage:**
  - Between-driver variance s² is 0.347 (25% cut) and 0.353 (50%), so λ has median 0.87
    and 0.93.
  - The post-cut shift regressed on the centred pre-cut offset gives slopes −0.161 and
    −0.092. Estimation error alone would give −0.146 and −0.075 (Pranav: −0.16/−0.09
    against −0.15/−0.08).
  - Held-out MSE change: −0.011 (SE 0.005; better in 21/31 races) and −0.003 (0.003; 18/31).
  - τ refitted: 0.253s and 0.228s.
- **Race-level pit loss:** SD 2.56s (mean +0.45s) over 31 races. Stop residuals within races:
  SD 7.09s.

**Scored run:**

| Rule | Positions | Finish gaps |
|---|---|---|
| Coverage 50/80/95% (±8/±6/±4) | 0.534 / 0.822 / 0.969 (randomised PIT) **pass** | 0.574 / 0.832 / 0.946 **pass** |
| (a) vs deterministic A2 | RPS 0.0687 vs 0.0985, −0.030 (SE 0.004), 30/31 **pass** | CRPS 9.11 vs 12.45s, −3.34 (0.49), 31/31 **pass** |
| (b) vs A2 + past errors (95% upper < +5%) | 0.0687 vs 0.0748, upper −0.0021 < 0.0037 **pass** | 9.11 vs 9.59s, −0.48 (0.31), upper +0.16 < 0.48, better in 17/31 **pass** |

- **Stage B fix: PASS.** By the rule decided before scoring, it becomes the hindsight
  simulator.
- Raw position intervals (information only): 0.694 / 0.890 / 1.000.
- By cut, gaps cover 0.589/0.855/0.953 at 25% and 0.560/0.809/0.940 at 50%. At 25% the 80%
  interval is slightly wide, but inside the margin.
- **Remaining location shift:** simulated median gaps sit +1.07s above A2's (median; +1.56s
  mean; 62% of cars). Before the fix it was +3.91s. 63% of actual gaps still fall below the
  simulated median.
- **Worst races by gap CRPS:** Bahrain 2023 29.2s (A2 43.5s), Monaco 2024 27.7s, Hungary
  2024 18.6s, Singapore 2023 14.0s, Austria 2024 11.0s. A2's big misses there (Gasly, Hamilton,
  Pérez) stay outside the 95% intervals.
- **Limitations:**
  - Passing is deterministic and its per-race counts are poorly calibrated.
  - The race-slope spread check was too wide (flagged).
  - Monza 2023 has 7 cars without a finish time (below).

## Lap-count check against the official classification (2026-12-23)

**Setup:** every race's lap table compared with Jolpica's laps per car. Script
`scripts/phase2_lap_count_check.py`; report `notes/phase2_lap_count_check.md`. Read-only:
nothing on disk changed.

**Monza 2023:**
- The official distance was 51 laps, but the table has TotalLaps 52.
- OpenF1 adds a row after each car's last lap: no lap time, and a LapStart after the
  chequered flag, so it's probably the lap after the finish.
- Seven finishers (P10-P16) are also missing their real lap-51 row, and their extra row is
  numbered 52.
- So these cars' plans have a missing lap and no finish time. A2's scoring dropped them
  without saying so, and stage B leaves them out the same way.

**Every race:**
- There are 151 rows past a car's official lap count across the 44 races (train, test,
  wet check). They're nearly all one trailing row per car, with no lap time; none is usable,
  so no model fit used them.
  - Exception: São Paulo 2024 car 27, which Jolpica lists with 0 laps.
- TotalLaps is one too high in 14 of the 35 training races (13 dry), wherever a lead-lap car
  has the extra row. No test or wet-check race is affected.
- The replay then simulates one extra lap in those races, the fuel fraction is slightly off,
  and some cut laps move by one.

**What a correction would change for A2** (in memory: drop rows past the official count,
set the official TotalLaps; fold models unchanged):
- Over all 31 races: position MAE 1.423 → 1.427, finish gap MAE 12.45 → 12.52s.
- 6 of 26 cut laps move by one, and Monza is scored on 18 cars instead of 11.
- A small effect, but it should be corrected in the data (Phase 0 cleaning) before the 2025
  holdout. Not changed in this step.

## Lap-count correction in Phase 0 cleaning, and reruns (2026-12-23)

**Correction** (`cleaning.align_to_classification`, called from `quality.load_model_laps`;
tests in `tests/test_cleaning_classification.py`):
- Rows past a car's official lap count (OpenF1's untimed trailing row) are dropped:
  101 rows in the training table, none timed or usable.
- TotalLaps is the official race distance (from the classification), not the highest lap
  number. 14 training races change by −1: 202302, 202305, 202306, 202309, 202310, 202314,
  202315, 202316, 202317, 202319, 202321, 202322, 202406, 202411.
- Monza 2023: 7 cars (2, 10, 18, 24, 40, 77, 81) had lap 51's time on their lap-50 row and
  no real lap 50. Restored from Jolpica's lap times: lap 50 gets its own time and a new lap
  51 row is added. Both rows are marked `is_restored` and are never usable for fitting or
  scoring laps; they only give these cars a finish time. Jolpica laps 50 + 51 reproduce the
  official finish within 0.03s for 5 of the 7. PIA and SAR are about 5s off, consistent with
  their 5s penalties (unverified).
- Training table 39274 → 39180 rows. Usable laps are unchanged apart from 202314, where
  input_ok changes on 5 rows and score_ok on 6.

**The simulator's tyre model was refitted** on the corrected table (Phase 1 final spec, all
35 training races):
- fuel/evolution 3.735 → 3.709s per race;
- wear slope 0.08203 → 0.08202, curvature unchanged to 1e-7;
- race and track slopes move by at most 1.5e-4;
- predicted curves on usable laps move by at most 0.026s (mean 0.013s), wear by at most
  0.006s.

**The Phase 1 test score stays as reported** (test set not rerun). It was computed before
this correction, so it describes the tyre model fitted on the uncorrected table.

**Reruns, same rules and seeds** (31 dry training races, LORO, cuts 25%/50%):

| Check | Before | After | Rule |
|---|---|---|---|
| A2 fix position MAE | 1.423 | 1.434 | - |
| A2 fix gap MAE | 12.45s | 12.52s | - |
| A2 vs pace-only, positions / gaps | pass / pass | pass / pass | unchanged |
| A2 vs carry-forward, positions / gaps | pass / pass | pass / pass | unchanged |
| Stage B fix: pace d coverage | 0.558/0.825/0.944 | 0.565/0.826/0.944 | pass → pass |
| Stage B fix: pit loss coverage | 0.529/0.817/0.965 | 0.531/0.816/0.964 | pass → pass |
| Stage B fix: positions coverage | 0.534/0.822/0.969 | 0.543/0.833/0.972 | pass → pass |
| Stage B fix: gap coverage | 0.574/0.832/0.946 | **0.581**/0.834/0.943 | **pass → FAIL** (50% band 0.42-0.58) |
| RPS: sim / A2 / A2 + errors | 0.0687 / 0.0985 / 0.0748 | 0.0684 / 0.0981 / 0.0744 | pass → pass |
| Gap CRPS: sim / A2 / A2 + errors | 9.11 / 12.45 / 9.59s | 9.11 / 12.52 / 9.70s | pass → pass |
| Gap CRPS (b): 95% upper vs limit | +0.165 < 0.479 | +0.049 < 0.485 | pass → pass |
| Car-cuts scored: positions / gaps | 1145 / 799 | 1158 / 813 | - |

- **Stage B fix: FAIL on the corrected table**, by one car: 472 of 813 lead-lap car-cuts fall
  inside the 50% gap interval, and the band allows 471. It passed on the original table.
- **Uncertainty of that 0.581:**
  - Treating cars as independent gives SE 0.017. That's too small, because cars in one race
    share its safety cars, pace and traffic.
  - Clustered by race (31 races): SE 0.029 (0.027 at 80%, 0.018 at 95%).
  - The simulation draws alone (1,000 runs per race-cut resampled, 300 bootstrap reps):
    SE 0.005 (0.003 at 80% and 95%).
  - So the miss is well within what the race sample allows. The draws aren't the reason.
- Most of the move is Monza 2023: its 14 newly scorable car-cuts land 10 inside. On the other
  781 car-cuts, 50% coverage goes 0.572 → 0.576; 21 cars flip in or out.
- **Kept as the hindsight simulator** under the rule fixed before scoring (decisions.md,
  stage B fix): if the fix fails, it's kept if both component checks pass, and they do (pace
  d 0.565/0.826/0.944, pit loss 0.531/0.816/0.964). Not a new exception or fix attempt; not
  rerun with other seeds. Measured coverage is shown with every range: **finish gaps
  58/83/94%, positions 54/83/97%** (nominal 50/80/95).
- **The corrected numbers are now the official ones.** The runs on the original table are
  kept for reference: `notes/phase2_stage_a2_fix_original.md`,
  `notes/phase2_stage_b_fix_result_original.md`. Current reports:
  `notes/phase2_stage_a2_fix.md`, `notes/phase2_stage_b_fix_result.md`.
- The stage B first version (`notes/phase2_stage_b_result.md`) and its passing gate stay on
  the original table and are not rerun; that version isn't used any more.

## Phase 2 stage C rechecks (2026-12-23): recheck 1 PASS, recheck 2 FAIL at the 65% cut, stage C stopped

**Setup:** stage C's simulator (lap noise per car by lap, pit residuals by stop number, base
compound settings m = 1.2 and gap 0.10 s/lap) on the corrected training table. 31 dry races,
1,000 runs, LORO. Recheck rule from decisions.md (50% gap coverage 0.42-0.60, set after seeing
0.581; every other limit and both score rules unchanged). Rules committed before the runs
(89ddfee, 8f1d372). Report: `notes/phase2_stage_c_result.md`.

| Recheck | Positions 50/80/95 | Gaps 50/80/95 | RPS sim / A2 / A2 + err | CRPS sim / A2 / A2 + err | Result |
|---|---|---|---|---|---|
| 1: cuts 25% + 50% | 0.538/0.827/0.971 | 0.569/0.828/0.940 | 0.0688 / 0.0981 / 0.0744 | 9.23 / 12.52 / 9.70 | pass |
| 2: cut 37.5% | 0.557/0.814/0.950 | 0.549/0.828/0.944 | 0.0652 / 0.0881 / 0.0676 | 8.76 / 11.97 / 9.15 | pass |
| 2: cut 65% | 0.504/0.796/0.945 | 0.519/**0.728**/**0.889** | 0.0507 / 0.0703 / 0.0553 | 7.56 / 10.05 / 7.87 | **FAIL** |

- At 65%, the gap intervals are too narrow at 80% (0.728, limit 0.74-0.86) and 95% (0.889,
  limit 0.91-0.99). Clustered SEs 0.047 and 0.029. Every score rule passes at every cut.
- The misses are mostly on one side: 7.2% of actual gaps fall below the simulated 2.5%
  quantile, against 3.7% above. That's the known upward gap shift, which weighs more with
  fewer laps left.
  - 80% gap coverage falls with the cut: 0.843 / 0.828 / 0.812 / 0.728 at 25 / 37.5 / 50 / 65%.
  - Four races account for much of it: Bahrain 2023, Austria 2024, Japan 2024 and Monaco 2024.
    Without them, 0.779/0.937. That's a diagnostic only, not a rule.
- Above 50% the variances are held at their 50% values (rule fixed before the run).
- **By the rule, stage C stops here.** The undercut check, the sanity check on the 586 stops
  and the worked examples were not run. Nothing fixed or tuned.

## Phase 2 stage C undercut check (2026-12-23): FAIL, not shown to work on 71 pairs

**Setup:**
- Plan cases on the corrected table (any car within 3s ahead at the start of A's in-lap; A
  stops 1-10 laps before B; both stops green; success = A ahead at the end of B's out-lap).
- Qatar 2023 excluded: 282 pairs in 28 races, 63.8% success.
- Scored only where the cut (A's in-lap) is in the 25-50% answer range: 71 pairs in 20 races,
  59.2% success.
- Stage C simulator: base compounds, stage C draws, 1,000 runs, folds without the race.
- Baselines leave one race out.
- Rules committed before the run (89ddfee, 57264c5).

| Brier, mean of 20 races | Value |
|---|---|
| Simulator | 0.1567 |
| Base rate | 0.2438 |
| Gap-only logistic | 0.2054 |

- **Against the base rate:** diff −0.0871, SE 0.0167 (5.2 SE), better in 17/20 races: pass.
- **Against the gap-only model:** diff −0.0487, SE 0.0294, better in 13/20 races. The 95%
  upper bound is +0.0127 against a limit of +0.0103 (5% of 0.2054): **FAIL**.
- **So the undercut simulation is not shown to work on 71 pairs.** It's better on average, but
  20 races can't rule out it being more than 5% worse than the gap-only model.
- Calibration (information):

| Simulated P | Pairs | Mean P | Actual |
|---|---|---|---|
| ≤ 0.2 | 2 | 0.187 | 0.500 |
| 0.2-0.4 | 15 | 0.352 | 0.133 |
| 0.4-0.6 | 19 | 0.501 | 0.526 |
| 0.6-0.8 | 22 | 0.697 | 0.773 |
| > 0.8 | 13 | 0.864 | 0.923 |

- **Information only, not scored** (cuts outside the range, never moved):
  - 50-65%: 36 pairs, 61.1% success, mean P 0.515, Brier 0.218;
  - before 25%: 175 pairs, 66.3% success, mean P 0.468, Brier 0.211.
- **Consequence (rule in phase2_stage_c.md section 5):**
  - no undercut or track-position answers;
  - stop-lap answers only for clear-air stops (45 of 586), flagged;
  - worked examples from those stops only.
  - Stage C stopped before the sanity check, as instructed. Nothing changed or rerun.

## Phase 2 stage C sanity check and worked examples (2026-12-23)

**Setup:**
- All 586 eligible stops in 30 dry training races (no Qatar 2023), cuts at 25-50%.
- Options at ±8 laps (12.0 per stop on average), 1,000 shared runs per comparison.
- Base compounds plus the six required settings, and fuel-only.
- Folds without the race. Rules committed before the run (89ddfee, 57264c5, 57ed06d).
- Full report: `notes/phase2_stage_c_result.md`.

**Stop rule: not triggered.** 6.1% of the 586 stops get "lap X would have been better"
(limit 25%). Half of those are SC-only.

| | Stops | a | b | c | Best shift mean / median (laps) |
|---|---|---|---|---|---|
| All | 586 | 6.1% | 70.6% | 23.2% | +0.50 / 0 |
| Clear air (answers allowed) | 45 | 6.7% | 48.9% | 44.4% | −1.31 / −2 |
| Not clear air | 541 | 6.1% | 72.5% | 21.4% | +0.65 / 0 |
| More than 8 simulated laps before the stop | 131 | 6.9% | 52.7% | 40.5% | −1.75 / −2 |
| The rest | 455 | 5.9% | 75.8% | 18.2% | +1.15 / +1 |

- **Best base-case gain:** median 0.38s, mean 1.14s.
- **A clearly better lap in one setting:** 13.1% in the base case alone, 10.4-19.3% across
  the required settings, 4.9% under fuel-only.
- **For comparison, Pranav's tyre-only check:** median gain 0.4s, mean shift +1.3 laps, 12%.
- **Verdict a:**
  - X is later than the actual lap in 21 of the 586 stops (3.6%) and earlier in 15 (2.6%).
  - In the 45 clear-air stops: later 1, earlier 2.
  - Verdict changes with P(faster finish time) alone: 14 of 586, and 0 of 45.
- **Lapped traffic:** 30 of the 45 clear-air stops have it nearby, not checked.
- **Red-flag truncation (found after the run, not fixed):**
  - In Mexico 2023 (red flag on lap 33) all 14 eligible stops are compared only to lap 32,
    the replay's last lap. Laps 33-71 never count, so an earlier stop banks fresh-tyre laps
    and gains.
  - Those 14 stops get 43% verdict a, against 5.2% in every other race. They give 6 of the 36
    verdict-a stops, and 1 of the 3 clear-air ones.
  - The option rule (out-lap before the replay's last lap) should have excluded comparisons
    cut short like this.
  - The stop rule result doesn't change: 5.2% without Mexico.

**Worked examples** (from the 45 clear-air stops; rule fixed before the sanity run; each
class had at least one stop, so no fallback was needed):
- **a: Leclerc, Mexico 2023, stop on lap 31.** "Lap 23 would have been better" (+9.9s, P 0.98,
  in every setting).
  - **This is an artifact of the red-flag truncation above:** the comparison ends at lap 32.
    Not a usable answer.
- **b: Gasly, Japan 2024, stop on lap 32.** "Lap 32 was among the best". The best option is
  lap 33 at +0.13s (P 0.59). Lapped traffic nearby, not checked.
- **c: Verstappen, Bahrain 2024, stop on lap 37.** "No clear best": laps 38-41 gain 0.5-0.9s
  with P about 0.8.
  - A lap is clearly better only under m 1.5, gap 0.0 and wear ×1.25, so the answer depends
    on the compound and wear assumptions.
  - Lapped traffic nearby, not checked.
- P(faster finish time) alone gives the same verdict in all three.

## Phase 2 stage C: sanity results filtered to stops that run to the real finish (2026-12-28)

**Setup:**
- The saved 2026-12-23 sanity results, filtered. Nothing rerun or overwritten.
- New eligibility rule (b3e8721): no red flag from the cut on, and the car still running at the
  end, on the lead lap or lapped, decided from lap times.
- **Both exclusions were added after seeing the sanity results**, because the comparisons were
  invalid (decisions.md, 2026-12-28). The rule was committed before the filter was applied.
- Same 1,000 shared runs, settings and folds as the original run. Training races only.

| Stops | n | a: lap X better | b: among the best | c: no clear best |
|---|---|---|---|---|
| Original | 586 | 36 (6.1%) | 414 (70.6%) | 136 (23.2%) |
| Out: red flag (Mexico 2023) | 14 | 6 (42.9%) | 3 (21.4%) | 5 (35.7%) |
| Out: not running at the end | 21 | 5 (23.8%) | 11 (52.4%) | 5 (23.8%) |
| **Eligible** | **551** | **25 (4.5%)** | **400 (72.6%)** | **126 (22.9%)** |
| Original, clear air | 45 | 3 (6.7%) | 22 (48.9%) | 20 (44.4%) |
| **Eligible, clear air** | **41** | **1 (2.4%)** | **20 (48.8%)** | **20 (48.8%)** |

- The 25% stop rule is still not triggered.
- The count is 551, not the 552-553 expected beforehand. Norris, Austria 2024 (two stops) is classified
  "Lapped" but stopped on lap 64 of 71, so a status check misses him.

| Breakdown | Original (586) | Eligible (551) |
|---|---|---|
| Verdict a that is safety car only | 18 of 36 (50%) | 16 of 25 (64%) |
| X later than the actual lap | 21 (3.6%) | 17 (3.1%) |
| X earlier | 15 (2.6%) | 8 (1.5%) |
| Late stops (more than 8 simulated laps before): a / b / c | 6.9 / 52.7 / 40.5% (131) | 6.3 / 54.0 / 39.7% (126) |
| The rest: a / b / c | 5.9 / 75.8 / 18.2% (455) | 4.0 / 78.1 / 17.9% (425) |
| Best shift, mean / median (laps) | +0.50 / 0 | +0.63 / 0 |
| Best base-case gain, median / mean | 0.38 / 1.14s | 0.36 / 1.01s |
| Clearly better lap in the base case alone | 13.1% | 10.7% |
| Verdict changes with P(faster finish time) alone | 14 | 14 |

- **Clear air (41):** the one verdict a is an earlier lap. No verdict changes with P(faster
  finish time) alone. 28 of the 41 have lapped traffic nearby, not checked.
- **Compound pairs (eligible):** verdict a is most common for hard to soft (14.8% of 27 stops, with
  63.0% "no clear best") and 5.6% for medium to hard (178, was 8.6% of 198). Full table in
  `notes/phase2_stage_c_result.md`.
- **Limit of the rule:** 166 of the 551 stops are by cars one or two laps down. Their simulated
  finish includes those laps, which they didn't drive.

**Worked examples** (the committed rule on the 41 eligible clear-air stops):
- **a: Alonso, Austria 2024, stop on lap 68 of 71.** "Lap 65 would have been better (better only
  because of the safety car)": +11.7s, 80% range +5.0 to +16.9, P 0.93, in every setting. Run
  once, saved to a new file.
  - **The stop may have been for the fastest lap, which finish time doesn't measure.** Alonso
    set the fastest lap of the race two laps later: 67.694s on lap 70, against Verstappen's
    67.719s. They finished 18th, a lap down. The data can't show intent.
  - **The label is too strong here.** Laps 64 (+8.6s) and 67 (+2.1s), green by the leader's laps,
    are clearly better in every setting too, so the VSC isn't the only reason. The committed rule checks lap X only.
    This is the only one of the 16 labelled verdicts where that happens; rule not changed.
  - Not stopping again isn't compared, since stage C fixes the number of stops.
- **b: Gasly, Japan 2024, lap 32,** and **c: Verstappen, Bahrain 2024, lap 37:** unchanged,
  reused as saved.
- **Leclerc, Mexico 2023: an invalid comparison, not an answer.** The comparison ended at the red
  flag. Kept for the log.

## Phase 2 stage C: closing summary (2026-12-28)

**Main finding: a clearly better stop lap is rare.** With hindsight, 4.5% of 551 stops had one that
held up under every compound and wear assumption, and 15 of those 25 needed a safety car
(16 carry the label; Alonso's had clearly better green laps too). In
72.6% the actual lap was among the best. The median best gain was 0.36s.

**What it can answer:** "Was lap X a good lap to stop?", in hindsight, for one driver's stop with the
same compounds and number of stops, when:
- the cut is at 25-50% distance, where the coverage checks pass;
- the driver is in clear air (41 of the 551 stops);
- the race ran to the finish without a red flag and the car was still running.

**What it can't answer:**
- **Undercuts and track position. FAIL:** beat the base rate (Brier 0.157 vs 0.244), but not
  shown to be as good as a gap-only model (95% upper bound +0.0127, limit +0.0103; 71 pairs,
  20 races).
- **Anything from a cut after 50% distance. FAIL at 65%:** finish-gap ranges too narrow
  (0.519/0.728/0.889 for 50/80/95%).
- 1 stop or 2, which compound, wet races, or how rivals would have reacted.
- What was knowable at the time. That needs forecast mode (`notes/phase2_forecast.md`, proposal
  only).

These are training-race results, each race simulated without itself. The sanity check looks
for model faults; it doesn't prove the answers right, since the stops not made can't be seen.

## Phase 2 forecast mode, step 1: the stop model on its own (2026-12-28): FAIL

**Setup:**
- Question: from the cut, when does each car stop next, and does it stop again?
- 30 dry training races (no Qatar 2023), cuts at 25% and 50%, 1,000 runs. Everything is fitted
  leaving one race out. No test races, no 2025 data.
- Rules, inputs and ridge strength committed before the model was fitted (68a69c4,
  `notes/phase2_forecast_step1.md`). Scored once.
- Full report: `notes/phase2_forecast_step1_result.md`.

| Check | Model | Baseline | Difference (SE) | Better in | Result |
|---|---|---|---|---|---|
| Next stop, MAE in laps, against A (the plan's fixed rule) | 5.71 | 6.30 | -0.59 (0.25) | **16/30** | **FAIL** (needs 18) |
| Next stop, MAE in laps, against B (median next stop) | 5.71 | 7.39 | -1.68 (0.47) | 25/30 | pass |
| Stops again, Brier | 0.131 | 0.163 | -0.033 (0.009) | 28/30 | pass |
| Next-stop coverage, 50/80/95% | 0.465/0.768/0.933 | | | | pass |

- **It fails on one condition.** Against A, the average gain is more than 2 SE (2.3), but it's better
  in 16 races and the rule needs 18. A few races with large gains carry the average.
- **Each cut (information):**

| Cut | Model | A | B | Stops again: model / baseline | Coverage |
|---|---|---|---|---|---|
| 25% | 6.59 | 6.81 (16/30) | 9.41 (26/30) | 0.081 / 0.089 (12/30) | 0.456/0.747/0.923 |
| 50% | 4.76 | 6.00 (21/29) | 4.98 (18/29) | 0.182 / 0.241 (27/30) | 0.473/0.789/0.943 |

- At the 25% cut the model adds little: it isn't shown to beat A, or the plain share of cars that
  stop again.
- **Stops per car after the cut** (actual / model / A): 1.26 / 1.29 / 1.22 at 25%, 0.66 / 0.69 / 0.60 at
  50%.
- **Share of stops under an SC or VSC** (actual / model): 10.0% / 12.2% at 25%, 5.7% / 14.3% at 50%. The
  safety cars are simulated at a pooled rate and weren't scored.
- **Without Mexico 2023:** the same result (15 of 29 against A).
- **Baselines:** Pranav's 11.3 laps (plain median) and 7.4 (B) reproduce. A is 6.30, against 6.7 for
  his simplified version.
- **Checked after the run:** the MAE figures recomputed separately match, and deleting everything after
  the cut changes none of the 60 race-cut forecasts.
- Not tuned, not rerun. Step 2 not started.

## Phase 2: preparing the 2025 holdout (2026-12-28), no 2025 data loaded

**Setup:** saved recheck 1 runs (31 dry training races, cuts at 25% and 50%, 1,000 runs, each race simulated
without itself). Nothing rerun. Full tables: `notes/phase2_holdout_2025_training.md`. Protocol:
`notes/phase2_holdout_2025.md`.

**The simulator against carrying the cut forward, plus past errors:**

| | Simulator | Carry-forward + past errors | Difference (95% interval) | 2 SE | Better in | Result |
|---|---|---|---|---|---|---|
| Positions (RPS) | 0.0688 | 0.0941 | -0.0254 (-0.0310 to -0.0197) | 0.0055 | 30/31 | PASS |
| Finish gaps (CRPS, s) | 9.23 | 12.37 | -3.15 (-5.90 to -0.40) | 2.69 | 26/31 | PASS |

**Expected chance of a PASS on 2025** (20,000 resamples of whole training races):

| | 20 races | 15 races |
|---|---|---|
| Position coverage | 0.91 | 0.86 |
| Finish-gap coverage | 0.50 | 0.45 |
| Finish gaps against A2 + past errors | 0.66 | 0.48 |
| All rules together | 0.32 | 0.20 |
| Undercut check | 0.30 | 0.21 |

Most of the rest is INCONCLUSIVE; a FAIL of all rules together has a chance of 0.02-0.03.

**Refit on the 43 usable races** (39 dry), settings frozen: fuel 3.68s per race, driver pace SD 0.248s / 0.240s
(25% / 50% cut), race slope SD 0.027 / 0.022, retirement rate 1.56 per 1,000 laps, 88 undercut pairs. Nothing
was scored on the 8 test races. The same code on the 35 training races reproduces the saved stage B and
stage C numbers.

**Dry run of the holdout script** (seven training races, after the freeze was committed): one quarantined, one wet,
one excluded by name, four simulated and scored, with the freeze check passing. The report is
`notes/phase2_holdout_2025_dryrun.md`. **Its numbers aren't a result:** the frozen model was fitted on those races.
`--audit` and `--score` both refuse, because no approval is committed.

## Phase 2: the 2025 holdout (2026-12-28): INCONCLUSIVE, not confirmed on 2025

**Setup:**
- One frozen simulator, fitted on the 43 usable 2023-24 races (39 dry). Nothing fitted or tuned on 2025.
- Hindsight mode: it's given the real stops and safety cars, so this isn't a test of forecasting.
- Cuts at 25% and 50% distance, 1,000 runs, scored once. Rules and limits were committed before any 2025 data was
  loaded (`notes/phase2_holdout_2025.md`); the amended race list was public before the score.
- Intervals are 95%, clustered by race. Report as the script wrote it: `notes/phase2_holdout_2025_result.md`.
- **Checked:** Pranav's reviewer recalculated the scores from the saved runs with separate code, and they match.
- Training numbers are from stage C's recheck 1 (31 dry races, each simulated without itself).

**Races: 16 of 24.** The other 8:

| Race | Why it was left out |
|---|---|
| Australia, Belgium, Las Vegas | Quarantined by the audit: tyre stints don't match the pit stops |
| Miami | Quarantined by the audit: only 55.5% of the laps have a row |
| Britain | Wet |
| Monaco, Qatar | Excluded by name before the audit: three sets required, and a 25-lap limit per set |
| **Canada** | **Removed after the audit but before scoring.** All cars drove through the pit lane behind the safety car, and those passes are logged as stops |

**The six rules: five pass, one is inconclusive, so all rules together are INCONCLUSIVE.** That isn't a pass.

| Coverage | Level | 2025 (95% interval) | Limits | 2025 result | Training |
|---|---|---|---|---|---|
| Positions | 50% | 0.574 (0.497 to 0.651) | 0.42-0.58 | PASS | 0.538 |
| | 80% | 0.848 (0.792 to 0.904) | 0.74-0.86 | PASS | 0.827 |
| | 95% | 0.965 (0.947 to 0.983) | 0.91-0.99 | PASS | 0.971 |
| Finish gaps | 50% | 0.563 (0.480 to 0.646) | 0.42-0.58 | PASS | 0.569 |
| | **80%** | **0.868 (0.811 to 0.925)** | 0.74-0.86 | **INCONCLUSIVE** | 0.828 |
| | 95% | 0.965 (0.931 to 1.000) | 0.91-0.99 | PASS | 0.940 |

| Rule | Simulator | Baseline | Difference (95% interval) | Better in | 2025 result | Training: simulator / baseline (better in) |
|---|---|---|---|---|---|---|
| Positions (a), better than a single replay (RPS) | 0.0735 | 0.1047 | -0.0312 (-0.0425 to -0.0199) | 15/16 | PASS | 0.0688 / 0.0981 (30/31) |
| Positions (b), no worse than replay + past errors (RPS) | 0.0735 | 0.0810 | -0.0075 (-0.0136 to -0.0014) | 13/16 | PASS | 0.0688 / 0.0744 |
| Finish gaps (a), better than a single replay (CRPS, s) | 8.93 | 12.61 | -3.68 (-5.26 to -2.10) | 14/16 | PASS | 9.23 / 12.52 (31/31) |
| Finish gaps (b), no worse than replay + past errors (CRPS, s) | 8.93 | 9.82 | -0.89 (-2.06 to +0.28) | 11/16 | PASS | 9.23 / 9.70 |

- **The miss:** the 80% finish-gap range held 0.868 of the real gaps (401 of 462), against a limit of 0.86. The ranges
  were slightly too wide.
- **Finish gaps against replay + past errors: no worse, not better.** The interval includes zero.

**Against carrying the order and gaps at the cut to the finish, plus past errors** (reported on its own):

| | Simulator | Carry-forward | Difference (95% interval) | Better in | 2025 result | Training |
|---|---|---|---|---|---|---|
| Positions (RPS) | 0.0735 | 0.1072 | -0.0337 (-0.0449 to -0.0225) | 15/16 | PASS | 0.0688 / 0.0941 (30/31) |
| Finish gaps (CRPS, s) | 8.93 | 13.85 | -4.92 (-7.81 to -2.02) | 15/16 | PASS | 9.23 / 12.37 (26/31) |

**Undercut check: INCONCLUSIVE.** 38 scored pairs in 15 races. Undercut and track-position answers stay closed.

| Brier | Simulator | Baseline | Difference (95% interval) | Better in | 2025 result | Training (71 pairs, 20 races) |
|---|---|---|---|---|---|---|
| Better than the base rate | 0.2141 | 0.2602 | -0.0462 (-0.1064 to +0.0141) | 9/15 | INCONCLUSIVE | 0.1567 / 0.2438 (17/20), pass |
| No worse than gap-only (margin +0.0123) | 0.2141 | 0.2465 | -0.0324 (-0.1220 to +0.0572) | 7/15 | INCONCLUSIVE | 0.1567 / 0.2054 (13/20), FAIL |

**By cut (information, not rules):**
- 25%: position coverage 0.586/0.861/0.974, finish gaps 0.576/0.879/0.978. Both position levels at 50% and 80%, and
  finish gaps at 80%, are above their limits.
- 50%: position coverage 0.561/0.834/0.956, finish gaps 0.550/0.857/0.952, all inside.
- Finish gaps (b) is inconclusive at the 50% cut alone (-0.38, -1.48 to +0.72).
- No race-cut was dropped and no car was left out.

**The holdout is spent:** no reruns, tuning or refitting on 2025.

## Phase 3: plain coverage of the ranges shown in the dashboard (2026-12-28)

**Setup:** the saved runs only, nothing simulated (`scripts/build_app_data.py --replay`). 31 training races (recheck 1) and the
16 races of the 2025 holdout, cuts at 25% and 50%.

Positions are whole numbers, so a shown 50% range holds more than 50% of the simulated results. The published coverage
corrects for that with a random draw for results on the edge of a range. Plain coverage counts them as inside.

| Finishing position | Published 50/80/95% | Plain, as shown |
|---|---|---|
| Training (1,158) | 0.538 / 0.827 / 0.971 | 0.699 / 0.886 / 0.998 |
| 2025 (598) | 0.574 / 0.848 / 0.965 | 0.734 / 0.908 / 0.995 |

- Finish gaps aren't whole numbers, so both figures are the same.
- **The published figures stay the result.** The plain ones only describe what a reader sees in the chart.
- **Found while building:** the scoring doesn't count the status "Withdrew" as a retirement. It affects one car in one training
  race-cut: Alonso, Mexico City 2023, 50% cut, placed 16th instead of 18th, which moves two others back a place. No 2025 car is
  affected. The scoring is frozen and wasn't changed.
