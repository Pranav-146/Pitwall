# Forecast mode, step 1: the stop model (rules)

Written 2026-12-28, committed before the model was fitted on any real race. Replaces the step 1
check in `phase2_forecast.md`. Only step 1 is approved. Steps 2 and 3 stay a proposal.

Code: `src/pitwall/stops.py`, `scripts/phase2_forecast_step1.py`, `tests/test_stops.py`.

**Question:** standing at the cut, when does each car stop next, if it stops again at all?

**Races:** the 30 dry training races without Qatar 2023, cuts at 25% and 50%, 1,000 runs, fixed
seeds. Everything is fitted leaving one race out. No test races, no 2025 data.

## 1. The model

The chance that a car stops at the end of a lap: a logistic regression, one for all cars.

**Inputs (fixed, nothing selected):**
- tyre age / typical age at a stop for that compound (capped at 2), and its square;
- reach: the age the set would have at the flag / typical age (capped at 4);
- laps left, as a share of race distance; and laps left within the last ten;
- SC out; VSC out (by the leader's lap);
- whether the car still needs a second dry compound, alone and times the distance done.

**Regularisation (fixed):** ridge 1.0 on standardised inputs, intercept free.

**Typical age at a stop:** the median over green stops, by compound, as a share of race distance.
The track's own value is shrunk towards the pooled one, which counts as one race. For the rows of
a training race, that race is left out of its own typical ages too.

**Fitted on:** every lap from the 25% cut to the second-last lap, in the other 29 races.
- A stop with a red in- or out-lap is left out, with that lap. The laps before it stay in, as a
  stint with no stop seen. The set fitted under the red starts a new stint.
- A retired car's laps stay in up to the one before its last.

**Simulation:** lap by lap from the cut.
- After a stop, the next compound is drawn from the other races' changes from that compound (one
  added to each count), on a new set.
- **Two-compound rule:** a car that still needs a second compound can't refit the same one, and must
  stop by the second-last lap.
- Monaco 2024's lap-1 red-flag tyre changes aren't in the lap table. The compounds taken off are
  read from the raw stints. They were known long before the cut.

**Safety cars.** The model has SC and VSC as inputs, and a forecast can't read the real ones, so it
needs simulated ones. They're drawn from the other races: a constant chance per lap from lap 2, and
the lengths seen. If one is out at the cut (3 of the 60 race-cuts), its remaining length is drawn
from lengths longer than it has already run. **This is only an input here. It isn't scored, and
step 2's check isn't run.**

**Every prediction is "if the car keeps running and there's no red flag".** Neither is simulated.

## 2. Baselines (all leaving one race out)

- **A: the plan's fixed rule** (`phase2_plan.md` section 4).
  - Next stop: when the set reaches the typical age above. If it's already older, at the cut.
  - Remaining stops: none if the current set can reach the flag within the longest typical stint and
    no second compound is needed. Otherwise as many as it takes.
  - Longest typical stint: the 90th percentile of tyre age at the end of a stint, final stints
    included, shrunk like the typical age, for the compound where it's longest.
  - Next compound: the most common change from the current one, pooled over tracks, because most
    left-out races have no other race at their track.
  - Safety cars: a stop is brought forward if one is out and the stop is at most k laps away. k is
    fitted on the other races (0 to 20, most decisions right on the first lap of each SC or VSC). A
    future safety car isn't known, so this only matters when one is out at the cut.
- **B: the median next green stop after the same cut in the other races.** Same track if there is
  one, otherwise pooled, as a share of distance.
- **Stops again:** the share of cars stopping again after the same cut in the other races (mean over
  races).
- **Dropped: the plain median stop lap.** At the 50% cut it has already passed for 89% of scored
  stops.

**Checked before the commit, without fitting the model** (next green stop, MAE by race):

| Baseline | Both cuts | 25% | 50% |
|---|---|---|---|
| Plain median (dropped) | 11.30 | 9.39 | 14.88 |
| A: fixed rule | 6.30 | 6.81 | 6.00 |
| B: median next stop | 7.39 | 9.41 | 4.98 |

These match Pranav's 11.3 and 7.4. A is a little stronger than his simplified version (6.7).

## 3. What is scored, and cars that are cut off

**Counts:** no further stop for 59 of 570 cars at 25% and 214 of 558 at 50%, including 8 and 14 that
retired first. Another 4 cars at the 25% cut (Mexico 2023) had made no stop before the red flag.

**Cut off** means the car retired, or the red flag came, before any stop was seen. "Retired" is decided
from lap times, as in stage C. A stop with a red in- or out-lap doesn't count as a stop. A car that
stopped first and retired later isn't cut off.

| Score | Cars | A car that was cut off |
|---|---|---|
| Next-stop MAE | next stop with green in- and out-laps: 432 + 311 | left out: no stop was seen |
| Stops again, Brier | every car not cut off: 558 + 544 | left out, in the score and in its baseline: the outcome isn't known |
| Next-stop coverage | every car: 570 + 558 | kept: all that's known is "not by lap c" |

- Leaving cars out of the Brier score favours slightly high stopping shares, since a car that stops
  and then retires stays in. It's the same for the model and the baseline, and affects 26 of 1,128.
- c is the lap before a retired car's last lap, or two laps before the first red lap.

**Single prediction (for the MAE):** the median next-stop lap, given that the car stops again.
- Model: the median over the runs in which it stops.
- A: the lap its rule gives for the next stop, even when it says no more stops are needed.
- B: the median, which is already over cars that stopped.

**Coverage:** randomised PIT, because laps are whole numbers.
- Outcomes in order: each lap from the cut to the second-last, then **"no further stop" last**. A car
  that ran to the end without stopping gets a value drawn between P(it stops again) and 1.
- A car cut off after lap c gets one drawn between P(stopped by lap c) and 1. That assumes the model
  is right beyond c, so coverage without these cars is reported too.
- All next stops count here, including those under an SC or VSC.

## 4. Pass (all needed)

Averages are over each race's scored cars, both cuts together, then over races. Differences are
paired by race.
- **Next-stop MAE** better than A **and** better than B, each by more than 2 SE and in at least 18 of
  30 races.
- **Stops again**, Brier better than its baseline by the same rule.
- **Next-stop coverage** within ±8/±6/±4 points at 50/80/95%.

**Information only:** each cut on its own, stops per car against actual, the share of stops under an
SC or VSC, and results without Mexico 2023.

**Scored once.** If it fails: stop and show Pranav. No tuning, no step 2. The model replaces the
plan's fixed rule only if it passes.

## 5. Tests

- Garbage or deleted rows after the cut, and a different race-control future, change nothing. A
  different tyre history before the cut does.
- Changing or deleting the left-out race changes no fitted input, typical ages included. The same
  change in a race that is used does.
- The two-compound rule holds in every run.
- **Not tested here:** whether Phase 0's stint corrections use later laps (test 4 in
  `phase2_forecast.md`, planned with step 3).
