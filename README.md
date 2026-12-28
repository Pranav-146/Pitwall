# Pitwall

Data-driven F1 race strategy simulator. It aims to answer "was pitting on lap 22 optimal?",
"would the undercut have worked?" and "1-stop or 2-stop?" on real timing data, validated
against real races.

Work in progress. Phase 0 (data loading, audit, cleaning, train/test split) is done. Phase 1
(tyre degradation model) is done and scored once on the held-out test set. Phase 2 (Monte
Carlo race simulator) is in progress. See [RESULTS.md](RESULTS.md) for every metric and
[notes/](notes/) for data quirks and decisions.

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

## Phase 2 so far: race replay (training races only)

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
- These are cross-validated scores on training races (each race replayed with everything
  fitted without it), reached after several logged attempts (stage A, its fix, A2, its fix),
  so they are not a clean out-of-sample result. The final check is the 2025 holdout, which
  hasn't been touched.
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
| Another lap would have been clearly better | 4.5% (15 of 25 needed a safety car) |

- **It can answer** whether a stop lap was good in hindsight, for a driver in clear air (41 of the
  551 stops), with the same compounds and number of stops, starting from 25-50% distance.
- **It can't answer:**
  - undercuts or track position: that check **failed**. It beat the base rate but wasn't shown to be
    as good as a simple gap-only model (71 pairs);
  - anything starting after 50% distance: the 65% check **failed**, with ranges that were too narrow;
  - 1 stop or 2, which compound, wet races, rivals' reactions, or what was knowable at the time.
- Stops cut short by a red flag, or by the car retiring, were excluded after the first results
  (586 stops, 6.1% clearly better) because those comparisons were invalid.

**Forecast mode** ("what should you expect from here?") isn't built. Its first step, a model of when
cars stop next, **failed** its check: it beat the simple fixed rule on average (5.7 vs 6.3 laps of
error) but in only 16 of 30 races, and the rule set beforehand needed 18.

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
