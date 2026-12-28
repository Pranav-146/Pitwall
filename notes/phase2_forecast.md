# Proposal: forecast mode

Written 2026-12-28. Proposal only: nothing here is built, fitted or scored. The counts below
describe training races (the 30 dry ones without Qatar 2023), to show how much data each part
would have. No test races and no 2025 data were used.

**Recommendation:** build it in three steps, and stop at the first one that fails. Step 1 (a
pit-stop timing model, checked on its own) is cheap and decides whether the rest is worth it.

## 1. What changes from hindsight mode

Hindsight mode asks "given the race that happened, was this the right lap?". Forecast mode
asks "standing at the cut, what should you expect?". Everything after the cut that hindsight
mode reads from the real race has to be simulated or left out.

| Information | Known at the cut | After the cut |
|---|---|---|
| Order, gaps, laps down | yes, at the start of the cut lap | simulated |
| Tyre compound and age, compounds already used | yes | follows from the simulated stops |
| Driver pace, wear update | from laps before the cut | drawn, as in stage B |
| Every car's stops and next compounds | past stops only | **simulated** (stop model) |
| Safety cars and VSCs | whether one is out now | **simulated** (start and duration) |
| Red flags | past ones only | **not simulated in v1** (section 2) |
| Retirements | cars already out | drawn, as in stage B |
| Pit loss, passing, lap noise | fitted on other races | drawn, as in stage B (passing stays deterministic) |
| Race distance | the **scheduled** distance | the official distance is only known afterwards |
| Weather | last reading before the cut | assumed dry |

**Leaks that already exist in hindsight mode and must be closed:**
- `replay._plan` and `montecarlo.prepare` read the actual stops, compounds and tyre ages.
- `strategy.longest_stints` is computed over all races, including the one being simulated.
- `TotalLaps` comes from the official classification.
- The stint and lap corrections in Phase 0 use the whole race, so a stint row before the cut
  may have been fixed using later laps.
- **One can't be closed:** the race list itself is chosen on races that stayed dry. Every
  forecast is "given that it stays dry", and says so.

## 2. The parts and how each is fitted

Every part is fitted leaving one race out: nothing from the simulated race goes into its fit.

**Pit-stop timing (new, the main risk).**
- One model for every car: the chance of stopping on each lap, a logistic regression.
- Inputs, all known at the start of that lap in the simulation:
  - tyre age divided by the typical stint length for that compound;
  - laps left;
  - whether an SC or a VSC is out;
  - whether the car still has to use a second dry compound.
- Typical stint length: the track's median, shrunk towards a pooled share of race distance.
  This matters because 14 of the 22 tracks have only one race here, so a left-out race often
  has no other race at its track.
- The next compound is drawn from how often other races went from one compound to the next,
  with the two-compound rule enforced.
- This would replace the fixed stop rule in `phase2_plan.md` section 4. A fixed rule stops every
  car on the same lap in every run, so its ranges would be too narrow. **Needs approval.**
- **Red-flag stops are excluded.** 73 of the 1,063 stops have a red in-lap or out-lap (Mexico
  2023, São Paulo 2023, Japan 2024). A free tyre change isn't a decision to pit.
  - The laps before the red stay in the fit, as a stint that was cut off without a stop.
    Dropping them too would bias stint lengths.
  - The set fitted under the red starts a new stint.
- Data: 815 stops with green in- and out-laps, and 139 with the in-lap under SC or VSC.

**Safety cars and VSCs.**
- A constant chance per lap of each starting, pooled over tracks, from lap 2 on. No track term:
  there are only 10 SCs and 9 VSCs in about 1,755 race laps.
- Duration is drawn from the other races' durations. If one is already out at the cut (3 of the
  60 race-cuts), its remaining length is drawn from durations longer than it has already
  lasted.
- No link between a retirement and a safety car in v1. Stated as a limitation.

**Red flags.**
- Not simulated in v1. One race in 30 has a red flag after the 25% cut. The 95% interval on
  that rate is about 0.1% to 17%, so any fitted chance would be a guess.
- Each answer gives that rate and says that a red flag isn't included.

**Unchanged from stage B and C:** tyre model, driver pace, race slope, lap noise, pit loss,
retirements, passing, base compound settings.

**The driver being asked about.** Their real stops after the cut are also future information.
The user has to state the plan ("medium to hard, one more stop"). It can't be read from the
race.

## 3. Checks, fixed in advance

These become binding once approved and committed, before the first run. Each runs once.
Training races only: 30 races, cuts at 25% and 50%, 1,000 runs, fixed seeds.

**Step 1: stop model on its own.**
- Scored on each running car's next stop after the cut.
- Baseline: the track's median stop lap from the other races (pooled share of distance if there
  is none).
- Pass, both needed:
  - error in the next stop lap (MAE, green stops) lower by more than 2 SE, paired by race, and
    in at least 18 of 30 races;
  - the ranges for the next stop lap, over all stops except red-flag ones, cover within ±8/±6/±4
    points of 50/80/95%.
- Reported, not scored: number of stops per car, and the share of stops made under an SC or VSC.

**Step 2: safety cars.** Calibration only: simulated against actual SC and VSC counts and
neutralised laps.
- There's no "beats the baseline" test, because the model *is* the pooled rate.
- 11 of the 30 races have an SC, VSC or red flag starting after the 25% cut, and 6 after the 50% cut. That's
  too few to show skill, so this can catch a gross error and nothing finer.

**Step 3: the full forecast.**

| Check | Rule |
|---|---|
| Position coverage, 50/80/95% | within ±8/±6/±4 points |
| Finish-gap coverage, 50/80/95% | within ±8/±6/±4 points (the original 0.42-0.58 at 50%, not the relaxed 0.60) |
| Each cut on its own | reported; a cut that fails gives no answers |
| (a) against the same replay with no safety cars and every car stopping at the baseline lap (one prediction, no range) | better by more than 2 SE, in at least 18 of 30 races |
| (b) against that prediction plus its past errors on other races | 95% upper bound of the difference below +5% of its score |
| (c) against carrying the order and gaps forward, plus past errors | better by more than 2 SE, in at least 18 of 30 races |

- Scores: RPS for positions, CRPS for finish gaps, averaged per race. All of (a), (b) and (c)
  are needed for both scores.
- **All 30 races count, including Mexico 2023.** Leaving out red-flag races would use
  knowledge of the future. Results without it are shown as information. Forecasts are scored
  against the official finish, not the order at the red flag.
- Hindsight scores on the same races are shown next to the forecast's. The difference is the
  cost of not knowing the future.
- If a step fails: stop and report. One logged fix attempt at most, as in the plan.

**A pass wouldn't validate strategy answers.** It would show that the ranges are honest for
the strategies actually raced. What would have happened otherwise can't be observed.

## 4. Leakage test

For the same race, cut and seed, the forecast must be **identical, bit for bit**, when:
1. everything from the cut lap on is replaced with garbage: lap times, stops, compounds, tyre
   ages, flags and gaps. Only the cut lap's start times and each car's tyre at that moment stay;
2. every row after the cut lap is deleted;
3. the race-control timeline after the cut, the results and the official distance are replaced;
4. the lap table is rebuilt from raw data cut off at the cut, for a few races. This is the
   only one that catches the Phase 0 leak in section 1. If it fails, the size of the difference is
   reported before anything is scored.

Two controls, so the test can't pass by accident:
- changing one lap **before** the cut must change the forecast;
- hindsight mode must **fail** tests 1 to 3.

A fifth check: the simulated race's ID must be missing from every fitted part's input, the
longest-stint table included.

And one for the engine: given the real stops and the real safety-car timeline, it must
reproduce hindsight mode exactly.

## 5. What it could answer that hindsight mode can't

- "On lap 20, knowing only what the team knew, which stop lap looked best?"
- "Was that stop a good decision, or a lucky one?" Forecast and hindsight answers side by side.
- "What is it worth to wait a few laps in case of a safety car?"
- "What finishing range should this car have expected from here?"

**Still not answerable:** undercuts and track position (the check failed), how a rival would
react, 1 stop or 2, which compound to fit, wet races, and anything after a red flag.

**What to expect:** in hindsight, only 4.5% of stops had a clearly better lap. A forecast adds
uncertainty, so "no clear best" should be even more common. The useful outputs would be the
expected range and the value of waiting, not a single best lap.

## 6. The smallest version worth building

1. The stop model and its check (step 1). No simulator changes.
2. If that passes: an engine where each run has its own safety cars and stops. Today every run
   shares one timeline and one set of stops, so this is the largest piece of work.
3. The leakage tests, then the scored run (step 3).
4. If that passes: one question type. One driver, one stop lap moved, plan stated by the
   user, clear-air stops only, cuts at 25-50%.

**Left out of v1:** red flags, track-specific safety-car rates, retirements causing safety cars,
rivals reacting to each other, stop-count and compound choice, undercut answers, weather, tyre
sets left, pre-race forecasts, and any fix to the passing model.

## 7. Decisions needed

1. Replace the fixed stop rule in the plan with the stop model above?
2. Approve the checks in section 3, including scoring Mexico 2023?
3. **Order against the 2025 holdout.** 2025 can only be used once. If forecast mode is ever to be
   checked on it, it has to be built and frozen **before** the 2025 run. Running 2025 first
   means forecast mode never gets a clean check.
