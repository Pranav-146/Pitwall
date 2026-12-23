# Lap-count check against the official classification

Every race's lap table against Jolpica's laps per car. Read-only: nothing on disk changed.

| Group | RaceId | Track | TotalLaps | Official | ExtraRows | ExtraRowsTimed | ExtraRowsUsable | MissingRows |
|---|---|---|---|---|---|---|---|---|
| train | 202301 | Bahrain | 57 | 57 | 3 | 0 | 0 | 0 |
| train | 202302 | Saudi Arabian | 51 | 50 | 3 | 0 | 0 | 0 |
| train | 202304 | Azerbaijan | 51 | 51 | 2 | 0 | 0 | 0 |
| train | 202305 | Miami | 58 | 57 | 1 | 0 | 0 | 0 |
| train | 202306 | Monaco | 79 | 78 | 3 | 0 | 0 | 0 |
| train | 202307 | Spanish | 66 | 66 | 0 | 0 | 0 | 0 |
| train | 202309 | Austrian | 72 | 71 | 2 | 0 | 0 | 0 |
| train | 202310 | British | 53 | 52 | 4 | 0 | 0 | 0 |
| train | 202311 | Hungarian | 70 | 70 | 3 | 0 | 0 | 0 |
| train | 202312 | Belgian | 44 | 44 | 1 | 0 | 0 | 0 |
| train | 202313 | Dutch | 72 | 72 | 3 | 0 | 0 | 0 |
| train | 202314 | Italian | 52 | 51 | 19 | 0 | 0 | 7 |
| train | 202315 | Singapore | 63 | 62 | 6 | 0 | 0 | 0 |
| train | 202316 | Japanese | 54 | 53 | 6 | 0 | 0 | 0 |
| train | 202317 | Qatar | 58 | 57 | 3 | 0 | 0 | 0 |
| train | 202318 | United States | 56 | 56 | 3 | 0 | 0 | 0 |
| train | 202319 | Mexico City | 72 | 71 | 6 | 0 | 0 | 0 |
| train | 202320 | São Paulo | 71 | 71 | 3 | 0 | 0 | 0 |
| train | 202321 | Las Vegas | 51 | 50 | 6 | 0 | 0 | 0 |
| train | 202322 | Abu Dhabi | 59 | 58 | 2 | 0 | 0 | 0 |
| train | 202401 | Bahrain | 57 | 57 | 0 | 0 | 0 | 0 |
| train | 202402 | Saudi Arabian | 50 | 50 | 2 | 0 | 0 | 0 |
| train | 202403 | Australian | 58 | 58 | 3 | 0 | 0 | 0 |
| train | 202404 | Japanese | 53 | 53 | 1 | 0 | 0 | 0 |
| train | 202405 | Chinese | 56 | 56 | 3 | 0 | 0 | 0 |
| train | 202406 | Miami | 58 | 57 | 2 | 0 | 0 | 0 |
| train | 202407 | Emilia Romagna | 63 | 63 | 1 | 0 | 0 | 0 |
| train | 202408 | Monaco | 78 | 78 | 0 | 0 | 0 | 0 |
| train | 202409 | Canadian | 70 | 70 | 5 | 0 | 0 | 0 |
| train | 202410 | Spanish | 66 | 66 | 0 | 0 | 0 | 0 |
| train | 202411 | Austrian | 72 | 71 | 2 | 0 | 0 | 0 |
| train | 202412 | British | 52 | 52 | 1 | 0 | 0 | 0 |
| train | 202413 | Hungarian | 70 | 70 | 1 | 0 | 0 | 0 |
| train | 202414 | Belgian | 44 | 44 | 1 | 0 | 0 | 0 |
| train | 202415 | Dutch | 72 | 72 | 0 | 0 | 0 | 0 |
| test | 202416 | Italian | 53 | 53 | 1 | 0 | 0 | 0 |
| test | 202417 | Azerbaijan | 51 | 51 | 4 | 0 | 0 | 0 |
| test | 202418 | Singapore | 62 | 62 | 2 | 0 | 0 | 0 |
| test | 202419 | United States | 56 | 56 | 1 | 0 | 0 | 0 |
| test | 202420 | Mexico City | 71 | 71 | 1 | 0 | 0 | 0 |
| test | 202422 | Las Vegas | 50 | 50 | 2 | 0 | 0 | 0 |
| test | 202423 | Qatar | 57 | 57 | 3 | 0 | 0 | 0 |
| test | 202424 | Abu Dhabi | 58 | 58 | 3 | 0 | 0 | 0 |
| wet_check | 202421 | São Paulo | 69 | 69 | 33 | 30 | 0 | 0 |

- Rows past a car's official lap count: 151; with a lap time: 30; usable for any fit: 0.
- TotalLaps one above the official distance in 14 of 35 training races, 13 of them dry (the dry ones are listed below; the 14th is Monaco 2023, a wet race); none in the test or wet-check races. (Corrected 2026-12-23: this line first said 13 of 35, counting only the dry races.)
- This note describes the table before the Phase 0 correction of 2026-12-23. After it, no race differs.

## What correcting it would change for the A2 fix (training races with the wrong TotalLaps)

Correction in memory: drop the trailing rows and set TotalLaps to the official distance. Fold models unchanged (their only use of TotalLaps is the fuel fraction).

| index | RaceId | Cut | CutLap | PosMAE | GapMAE | Cars | CutLapFixed | PosMAEFixed | GapMAEFixed | CarsFixed |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 202302 | 0.250 | 13 | 1.889 | 9.364 | 18 | 13 | 1.889 | 9.631 | 18 |
| 1 | 202302 | 0.500 | 26 | 0.778 | 5.532 | 18 | 25 | 0.778 | 5.496 | 18 |
| 2 | 202305 | 0.250 | 15 | 1.600 | 9.996 | 20 | 15 | 1.600 | 10.483 | 20 |
| 3 | 202305 | 0.500 | 29 | 1.400 | 6.291 | 20 | 29 | 1.400 | 6.425 | 20 |
| 4 | 202309 | 0.250 | 18 | 1.895 | 14.734 | 19 | 18 | 2.000 | 14.699 | 19 |
| 5 | 202309 | 0.500 | 36 | 1.368 | 10.645 | 19 | 36 | 1.474 | 10.966 | 19 |
| 6 | 202310 | 0.250 | 14 | 2.235 | 4.203 | 17 | 13 | 2.353 | 4.182 | 17 |
| 7 | 202310 | 0.500 | 27 | 2.000 | 3.145 | 17 | 26 | 1.882 | 3.282 | 17 |
| 8 | 202314 | 0.250 | 13 | 0.545 | 5.173 | 11 | 13 | 1.000 | 5.466 | 18 |
| 9 | 202314 | 0.500 | 26 | 0.545 | 5.930 | 11 | 26 | 1.000 | 6.856 | 18 |
| 10 | 202315 | 0.250 | 16 | 3.200 | 25.485 | 15 | 16 | 3.200 | 25.836 | 15 |
| 11 | 202315 | 0.500 | 32 | 2.533 | 20.249 | 15 | 31 | 2.667 | 20.411 | 15 |
| 12 | 202316 | 0.250 | 14 | 0.933 | 9.451 | 15 | 14 | 0.933 | 9.211 | 15 |
| 13 | 202316 | 0.500 | 27 | 0.800 | 5.987 | 15 | 27 | 0.933 | 6.399 | 15 |
| 14 | 202317 | 0.250 | 15 | 2.706 | 18.720 | 17 | 15 | 2.235 | 18.150 | 17 |
| 15 | 202317 | 0.500 | 29 | 1.647 | 12.375 | 17 | 29 | 1.647 | 12.483 | 17 |
| 16 | 202319 | 0.250 | 18 | 0.556 | 4.527 | 18 | 18 | 0.556 | 5.210 | 18 |
| 17 | 202319 | 0.500 | 36 | 2.000 | 17.320 | 15 | 36 | 1.867 | 16.824 | 15 |
| 18 | 202321 | 0.250 | 13 | 3.765 | 13.452 | 17 | 13 | 3.765 | 13.572 | 17 |
| 19 | 202321 | 0.500 | 26 | 1.882 | 8.162 | 17 | 25 | 1.765 | 8.252 | 17 |
| 20 | 202322 | 0.250 | 15 | 1.895 | 10.071 | 19 | 15 | 1.895 | 10.234 | 19 |
| 21 | 202322 | 0.500 | 30 | 0.947 | 7.294 | 19 | 29 | 0.632 | 10.567 | 19 |
| 22 | 202406 | 0.250 | 15 | 2.526 | 10.585 | 19 | 15 | 2.526 | 10.990 | 19 |
| 23 | 202406 | 0.500 | 29 | 2.421 | 9.643 | 19 | 29 | 2.316 | 9.932 | 19 |
| 24 | 202411 | 0.250 | 18 | 2.400 | 12.567 | 20 | 18 | 2.400 | 10.830 | 20 |
| 25 | 202411 | 0.500 | 36 | 3.000 | 15.416 | 20 | 36 | 3.000 | 13.829 | 20 |

- Mean over all 31 races: position MAE 1.423 -> 1.427, finish gap MAE 12.45 -> 12.52s.
- Cut laps that move: 6 of 26. Cars scored: 447 -> 461.
