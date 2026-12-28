# Phase 3: a public dashboard

Written 2026-12-28. **Approved by Pranav on 2026-12-28 with changes, included below.** Built in stages, stopping after each one.
Times and sizes are measured on this machine unless marked as estimates.

## 1. Decisions

- Four pages. The main one is a race replay explorer.
- Saved runs only: `phase2_stage_c_recheck1.pkl` (31 training races, each simulated without itself) and `holdout_2025_result.pkl`
  (16 races). No new simulation. Saved 2025 runs may be shown but not rerun.
- Training and 2025 races are clearly labelled. Measured coverage is shown beside the ranges, and "not confirmed on 2025"
  wherever the simulator's answers appear.
- Nothing is simulated live. No RL.
- Small derived files may be committed in `app/data/`, listed by name, under 1 MB in total. No raw data, lap times, caches or
  pickles.
- MIT for the code, CC BY-NC-SA 4.0 for the derived data.

## 2. Pages

1. **Race replay explorer (landing page).** A short intro and the 2025 verdict on the first screen. Pick a race and a cut (25% or
   50%): each driver's simulated finishing-position range (50/80/95%) next to the actual finish, and finish-gap ranges for
   lead-lap cars.
2. **Was it a good lap to stop?** 41 answers. Every other stop says why it can't be answered.
3. **The 2025 results.** INCONCLUSIVE at the top, all six rules, the miss, race by race including the ones it lost, the undercut
   check, the 8 races left out, and training numbers beside 2025.
4. **Method and limits.** Data, model, hindsight mode, closed questions, sources and licences.

## 3. What the stop page can answer

| Stops in the 31 dry training races | |
|---|---|
| All | 1,117 |
| Comparable | 551 |
| **In clear air, so answered** | **41**, in 16 races and for 16 drivers |

- 20 were among the best laps, 20 have no clear best, and 1 had a clearly better lap (Alonso, Austria 2024, with two caveats).
- 28 of the 41 had lapped cars nearby, which the simulator doesn't model.
- It's called "best stop lap", not "best strategy": the number of stops, compounds and rivals stay as raced.
- No 2025 stops, and no 2023-24 test races.

## 4. Position ranges

Positions are whole numbers, so a shown range can hold more results than its label says. The published coverage uses a randomised
method that corrects for it. The page explains this and shows the plain coverage of the displayed ranges as well.

## 5. Files the app reads

| File | Contents | Bytes |
|---|---|---|
| `races.csv` | 47 races: training or 2025, cut laps, where the comparison ends | 2,404 |
| `replay.csv` | ranges and actual results, 1,756 car-cuts | 154,275 |
| `coverage.csv` | published and plain coverage | 2,983 |
| `stops.csv` | 1,117 stops: verdict or reason, caveats | 68,567 |
| `stop_gains.csv` | gain by stop lap and tyre setting, 41 stops | 176,369 |
| `rules.csv` | rules, carry-forward and undercut, 2025 and training | 1,817 |
| `results_2025_by_race.csv` | 2025 scores by race and cut | 4,007 |
| **Total** | | **410,422** |

`scripts/build_app_data.py` writes and checks them. The replay files take about 8 s, and the stop files about 2 minutes on 16
processes. The rules on what may be shown are in `src/pitwall/display.py`.

## 6. Running it publicly

- **Host:** Streamlit Community Cloud, from the public GitHub repo. Its docs list 0.078-2 CPU cores and 690 MB-2.7 GB of memory. An
  app sleeps after 12 hours without traffic until someone wakes it.
- **Why nothing runs live:** one stop answer takes 12-35 s here on one core. Reading a results file takes under 20 ms.
- **Data terms:** Jolpica states CC BY-NC-SA 4.0 for its data. OpenF1 shows that licence in its site footer but doesn't say it
  covers the data. Neither can grant Formula 1's own rights. See `DATA_NOTICE.md`. This isn't legal advice.
- No ads, payment, F1 logos or broadcast footage.
- Streamlit gets its own environment (`.venv-app`), so it can't change the frozen library versions.

## 7. Demo video (1:50)

The final script is in [demo_video.md](demo_video.md).

| Time | Shown | Said |
|---|---|---|
| 0:00-0:15 | Landing page | What it does, and that it's not confirmed on 2025 |
| 0:15-0:50 | One 2025 race at both cuts | How to read the ranges. Real stops and safety cars are given, so it's not a forecast |
| 0:50-1:15 | A stop with "no clear best", then a "can't answer" | Why it says so instead of guessing |
| 1:15-1:40 | 2025 results | 86.8% against a limit of 86%. It did beat a single replay and carry-forward |
| 1:40-1:50 | Limits and repo link | What's closed, and where the code is |

## 8. Stages

1. README fixes, licences, the files and their checks. **Stop.**
2. The four pages, run locally, with tests that no answer appears without its caveats. **Stop.**
3. Publish, with its own approval. **Stop.**
4. The video.

**Not in v1:** RL, forecasts, live races, undercut answers, 1 stop or 2, live simulation.
