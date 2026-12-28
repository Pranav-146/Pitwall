# Pitwall

Pitwall replays real F1 races 1,000 times from a chosen lap and shows where each car could have finished, next to where it
really finished.

[![The replay page: simulated finishing ranges for the 2025 Chinese GP, with each driver's real result marked](figures/dashboard_replay.png)](https://pitwall-replay.streamlit.app)

**Live dashboard:** [pitwall-replay.streamlit.app](https://pitwall-replay.streamlit.app), or [run it locally](#dashboard).
If the site is asleep, press the wake-up button and give it a moment.

**What was built**
- **Audited data** for the 2023-25 seasons, with every pit stop checked against a second source.
- **A tyre model** that separates tyre wear from fuel burn.
- **A race simulator** that runs each race 1,000 times, with traffic, passing, safety cars and retirements.
- **A one-time test on 2025:** the simulator and the scoring rules were frozen first, then scored once.

**Key results, on 16 unseen races from 2025**
- **Finishing positions: 30% lower error** (RPS, 0.0735 against 0.1047) than a single replay (one simulated race with no
  randomness), and better in 15 of 16 races.
- **Finish gaps: 29% lower error** (CRPS, 8.9 s against 12.6 s), and better in 14 of 16.
- **RPS and CRPS score the whole range of simulated results** against the real one, and lower is better. They aren't accuracy
  percentages: 30% lower error doesn't mean 30% more results were right.
- **But the simulator is not confirmed on 2025. The overall result is INCONCLUSIVE:** its 80% ranges for finish gaps
  were slightly too wide. They held 86.8% of the real gaps, against a limit of 86%.
- **This is hindsight, not a forecast.** The simulator is given the real pit stops and safety cars.

More detail: [the 2025 test](#phase-2-the-2025-holdout) · [what it can and can't answer](#what-it-can-and-cant-answer) ·
[every metric](RESULTS.md) · [decisions and data notes](notes/)

## Demo

https://github.com/user-attachments/assets/d2b66c1a-51c0-4a64-a796-866786e30f2b

A 94-second silent, captioned video, recorded against the app running locally: a 2025 race replay with one miss, a stop with no
clear best, a stop it won't answer, and the 2025 result (INCONCLUSIVE).

---

## How it fits together

```mermaid
flowchart TD
    A["Data<br/>OpenF1 and Jolpica"] --> B["Checks and cleaning"]
    B --> C["Tyre model"]
    B --> D["Race simulator<br/>1,000 runs per race"]
    C --> D
    D --> E["Evaluation<br/>training races, then 2025 once"]
    E --> F["Saved files<br/>app/data"]
    F --> G["Dashboard<br/>reads the files only"]
```

## Aim and status

Pitwall aims to answer "was pitting on lap 22 optimal?", "would the undercut have worked?" and "1-stop or 2-stop?" on real
timing data, checked against real races. So far it can answer only part of the first question.

Phases 0 (data loading, audit, cleaning, train/test split), 1 (tyre degradation model) and 2 (Monte Carlo race simulator) are
done. Phase 3 (a [dashboard](#dashboard)) is live at
[pitwall-replay.streamlit.app](https://pitwall-replay.streamlit.app).

**v1 is complete as of 2026-12-28.** Not in v1:
- forecasts;
- undercut answers;
- 1 stop or 2;
- reinforcement learning (RL).

## Phase 1: tyre degradation model

Final model: a fixed-effects linear model with one wear curve for every compound, race slopes
partially pooled, and the wear slope updated in-race from laps before the cut. Picked by
leave-one-race-out CV on the 35 training races, then scored once on the 8 test races (2024
Italy to Abu Dhabi). Three metrics: degradation within a stint, the pace change across a pit
stop, and absolute lap time after a cut lap (MAE in seconds, mean over races).

| Test (8 races), MAE in s | Final model | No change | Average slope | Recent laps + fixed fuel |
|---|---|---|---|---|
| Stop step | 0.566 | 0.900 (final better in 7/8) | 0.725 (6/8) | |
| Degradation, pre-race | 0.663 | 0.747 (5/8) | 0.653 (3/8) | |
| Absolute lap time, from half distance | 0.508 | | | 0.665 (8/8) |

The model clearly beats "no change" on pit stop steps. It does **not** beat one average slope
on pre-race degradation.

- Separating tyre age from fuel is what works. Fixed effects for each lap of each race absorb
  fuel and track evolution, so wear comes from cars on different tyre ages on the same lap.
- Compound terms add nothing. The training races don't identify compound gaps, so the
  simulator takes them from a documented prior with a stated range.
- Gradient boosting (LightGBM on out-of-fold residuals) didn't beat the linear model by the
  rule fixed before running it.
- Where it falls short: late in a race, a fixed fuel slope predicts within-stint degradation
  better than the fitted model on 6 of 8 test races. That is a likely weakness, not a proven
  one: the 95% interval includes zero, and three races (Mexico City, Abu Dhabi, Singapore)
  drive most of it. Pre-race gains over simple slopes were much smaller on test than in CV.
- These are new races at known tracks (all 8 test tracks appear in 2023), and absolute error
  is conditional on the actual stops and compounds.

## Phase 2: the 2025 holdout

The simulator was fitted on 2023-24, frozen, and scored once on 2025. The scoring rules and limits were
fixed before any 2025 data was loaded. One rule about which races to use, the one that removed Canada, was
added later: after the data audit and before scoring.

**Result: INCONCLUSIVE, so not confirmed on 2025.** The rule it missed is finish-gap coverage, at the
80% level. INCONCLUSIVE means the limit was missed, and 16 races are too few to say whether the
ranges are really outside it.

| Share of real results inside the range | 50% range | 80% range | 95% range |
|---|---|---|---|
| Finishing position | 57.4% | 84.8% | 96.5% |
| Finish gap | 56.3% | **86.8%, over the limit** | 96.5% |
| Limits | 42-58% | 74-86% | 91-99% |

**What did hold up** (lower is better; positions scored with RPS, finish gaps with CRPS in seconds):

| | Simulator | Single replay | Carry-forward + past errors |
|---|---|---|---|
| Positions | 0.0735 | 0.1047 (simulator better in 15 of 16) | 0.1072 (15 of 16) |
| Finish gaps | 8.9 s | 12.6 s (14 of 16) | 13.8 s (15 of 16) |

- Against a tougher baseline, the single replay with its own past errors added, it's **no worse** on
  finish gaps (8.9 s vs 9.8 s). It isn't shown to be better, because the interval includes zero.
- **The undercut check was also inconclusive** (38 pairs in 15 races), so undercut answers stay closed.
- **16 of 24 races were used.** Four had faulty data, one was wet, and Monaco and Qatar had special tyre
  rules. Canada was removed after the data audit but before scoring, because cars following the safety
  car through the pit lane were logged as stopping.
- 2025 is now spent. The simulator won't be tuned or rerun on it.

## What it can and can't answer

**It can answer** "was lap X a good lap to stop?", in hindsight, with the same compounds and number of
stops. These limits all apply:
- **Cuts at 25-50% of the race only.** Starting later failed its check on training races.
- **Clear air only:** no car on the same lap within 3 seconds. That's 41 of the 551 stops tested. Even then, 28
  of the 41 had lapped cars nearby, which the simulator doesn't model.
- **Safety-car answers carry a caveat.** The time lost stopping under a safety car is poorly determined: the
  model uses 4.9 s, but it would be about −4.8 s without the laps in two races where cars were sent
  through the pit lane.

**Why only 41 stops have an answer.** The 31 dry training races have 1,117 stops:

| Stops | | Why |
|---|---|---|
| 566 | Can't be compared | 248 not green (at or next to a safety car, VSC or red flag), 218 too early (before 25% of the race), 54 tyre limit (sets limited to 18 laps), 24 not running at the end, 15 red flag later in the race, 7 no other lap to compare |
| 510 | Compared, but no answer given | Traffic: another car on the same lap within 3 seconds, so the result depends on track position |
| **41** | **Answered** | Clear air |

Each stop is counted once, under the first reason that applies. The 510 and 41 make up the 551 stops tested.

**It can't answer:**
- undercuts or track position;
- 1 stop or 2, which compound, wet races, or how rivals would have reacted;
- what was knowable at the time. It isn't a forecast.

**These answers come from a simulator that is not confirmed on 2025 (finish-gap coverage at the 80%
level).**

## Phase 2: race replay (training races only)

The simulator replays a race from 25% or 50% distance with the actual stops and safety cars
(hindsight mode), and is checked against two baselines with the same information: the
order and gaps at the cut carried forward, and each car's recent median lap ("pace-only").

- With traffic-corrected driver pace and a simple passing model, the replay beats both
  baselines by our rule (more than 2 SE, in at least 60% of races): finishing position
  error 1.43 vs 1.69 places for pace-only (better in 26 of 31 races), finish gap error 12.5s
  vs 14.8s (27 of 31). Carry-forward is 1.93 places and 23.2s.
- Most of that gain comes from taking the time lost in traffic out of each driver's pace
  estimate. The passing model's total is close: summed pass probabilities on real following
  laps give 835 against 897 real passes (−7%), and full simulated races gave 991 against
  1,054 after the cut (−6%, on the table before the lap-count correction below). But it gets the number of passes per race wrong too often
  (only 61% of race-cuts inside the 80% range), so track-position answers are still rough.
- Without the traffic correction, the replay didn't beat pace-only on finish gap error
  (13.9s vs 14.8s, 1.8 SE).
- These scores are on training races (each race replayed with everything
  fitted without it), reached after several logged attempts (stage A, its fix, A2, its fix),
  so they are not a clean out-of-sample result. The 2025 holdout above is
  the check on unseen races.
- Monte Carlo ranges (hindsight mode, 1,000 runs per race, after one logged fix). Measured
  coverage of the 50/80/95% ranges, shown with every range: **finishing position 54/83/97%,
  finish gap 58/83/94%**.
  - The fix passed every rule on the original table. After the lap-count correction it misses
    one limit by one car: 50% gap coverage 0.581 against a 0.42-0.58 band (SE 0.029 clustered
    by race). It's kept as the simulator under the rule fixed before scoring (both of its
    component checks pass), and the miss is flagged.
  - They clearly beat the single replay prediction (finish gap CRPS 9.1s vs 12.5s, better in
    31 of 31 races).
  - They're no worse than that prediction with its own past errors added (9.1s vs 9.7s).
- The fix shrinks each driver's early-race pace estimate towards the field average before
  adding uncertainty. Simulated gaps still sit about 1s too large on average. Passing stays
  deterministic, because its per-race pass counts aren't well calibrated.

## Phase 2 stage C: "was lap X the right lap to stop?" (training races, hindsight)

One driver's stop is moved by up to 8 laps and everything else stays as raced.

**Main finding: a clearly better stop lap is rare.** Across 551 stops in 29 dry races:

| Verdict | Share |
|---|---|
| The actual lap was among the best | 72.6% |
| No clear best (depends on the tyre assumptions) | 22.9% |
| Another lap would have been clearly better | 4.5% (15 of 25 needed a safety car, so the caveat above applies) |

- In clear air, the only case it may answer, the numbers are small: of 41 stops, 20 were among the best, 20
  had no clear best and 1 had a clearly better lap.
- On training races, the undercut check **failed**: it beat the base rate but wasn't shown to be as good as a
  simple gap-only model (71 pairs). The check starting at 65% distance also **failed**, with ranges that were
  too narrow.
- Stops cut short by a red flag, or by the car retiring, were excluded after the first results
  (586 stops, 6.1% clearly better) because those comparisons were invalid.

**Tested, didn't pass:** forecast mode, dropped for v1 after its stop-timing model beat a fixed rule in only 16 of 30 races (18 needed).

## Data

OpenF1 for laps, stints, pit stops, weather and race control. Jolpica (the Ergast successor)
gives an independent check of every pit stop. Every race of 2023-24 is audited before it can
reach a model:

| | Races |
|---|---|
| Audited | 46 |
| Pass | 28 |
| Corrected with logged fixes only | 16 |
| Quarantined | 2 |
| Usable | 44 (48,764 laps) |

Fixes are limited to four logged kinds (one-lap-early stint ends, red-flag tyre swaps, phantom
stints, cars with no timed lap). Any other fault quarantines the race. Cleaning adds one
boolean flag column per rule. The one deletion is OpenF1's untimed row after each car's last
lap: laps are aligned to the official classification, so race distance is the official one,
and Monza 2023's seven lost final laps are restored from Jolpica's lap times (never used for
fitting or lap scoring).

Split by race: 35 training races (2023 Bahrain to 2024 Dutch), 8 test races (2024 Italy to
Abu Dhabi), with 2024 São Paulo held out as a wet check. Every test track also appears in 2023,
so the test score measures a new race at a known track.

## Setup

Needs **Python 3.12**.

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m pip install -e .
.venv/Scripts/python -m pytest
.venv/Scripts/python scripts/audit_races.py     # rebuilds notes/race_audit.csv
.venv/Scripts/python scripts/build_splits.py    # rebuilds splits.json
.venv/Scripts/python scripts/phase0_stint_pace.py
```

OpenF1 is locked during live F1 sessions. Raw pulls are cached in `data/raw/` (gitignored),
so each race needs the API once.

![Stint pace](figures/phase0_stint_pace_bahrain_2024.png)

## Dashboard

Four pages: race replays, "was it a good lap to stop?", the 2025 results, and method and limits. It reads only the seven
small files in `app/data/`. Nothing is simulated or downloaded, and it doesn't need the simulator's packages.

```
python -m venv .venv-app
.venv-app/Scripts/python -m pip install -r app/requirements-dev.txt
.venv-app/Scripts/python -m streamlit run app/streamlit_app.py --server.address localhost
.venv-app/Scripts/python -m pytest app/tests -n 8
```

A link can open a chosen race and cut: `?race=202502&cut=50` is the 2025 Chinese GP from half distance.

`scripts/build_app_data.py` rebuilds the files from the saved runs and checks them.

## Licence

The code is under the [MIT licence](LICENSE). The derived data is under CC BY-NC-SA 4.0. The data comes from OpenF1 and
Jolpica: see the [data notice](DATA_NOTICE.md) for credits, terms and what was changed.

Pitwall is unofficial and is not associated with Formula 1.
