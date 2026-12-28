# Pitwall v1.0.0

Pitwall is an F1 race simulator that works in hindsight. It takes a real race from 25% or 50% distance, simulates the rest 1,000 times and shows where each car could have finished, next to where it really finished.

**Not confirmed on 2025.** In a one-time test on 16 unseen races, the overall result was **INCONCLUSIVE**: its 80% ranges for finish gaps held 86.8% of real gaps, over the 86% limit.

**Try it:** [pitwall-replay.streamlit.app](https://pitwall-replay.streamlit.app)

## What it does

- **Race replays:** simulated ranges for finishing position and finish gap in 47 races, 31 from 2023-24 and 16 from 2025.
- **"Was it a good lap to stop?":** answers for 41 of 1,117 stops, all in training races and in clear air.
- **The dashboard:** four pages that read saved results. Nothing is simulated live.
- **The code behind it:** data checks and cleaning, a tyre model, the race simulator and its evaluation.

## Measured results

**On 16 unseen races from 2025, scored once with the rules fixed beforehand:**

| | Simulator | Single replay | Lower error | Better in |
|---|---|---|---|---|
| Finishing positions (RPS) | 0.0735 | 0.1047 | 30% | 15 of 16 races |
| Finish gaps (CRPS) | 8.9 s | 12.6 s | 29% | 14 of 16 races |

RPS and CRPS score the whole range of simulated results against the real one. Lower is better, and they aren't accuracy percentages. A single replay is one simulated race with no randomness.

| Real results inside the range | 50% range | 80% range | 95% range |
|---|---|---|---|
| Finishing position | 57.4% | 84.8% | 96.5% |
| Finish gap | 56.3% | **86.8%, over the limit** | 96.5% |
| Limits | 42-58% | 74-86% | 91-99% |

- Against a single replay with its own past errors added, it's no worse on finish gaps (8.9 s against 9.8 s). It isn't shown to be better.
- **Stop laps, on training races:** of the 41 answered stops, the actual lap was among the best in 20, 20 have no clear best, and in 1 another lap was clearly better.

Every metric, with its date and setup, is in [RESULTS.md](https://github.com/Pranav-146/Pitwall/blob/v1.0.0/RESULTS.md).

## Known limits

- **Hindsight only.** The simulator is given the real pit stops and safety cars. It isn't a forecast.
- **Starts at 25-50% of the race.** Starting at 65% failed its check on training races.
- **No undercut or track-position answers.** That check failed on training races and was inconclusive on 2025.
- **No answers on** 1 stop or 2, which compound, wet races, or how rivals would have reacted.
- **Safety cars:** the time lost stopping under one is poorly determined (4.9 s in the model, about -4.8 s without the laps in two races where cars drove through the pit lane).
- **Lapped cars aren't modelled.** 28 of the 41 answered stops had some nearby.
- **Tyre compounds:** the data can't show how much they differ, so stop answers are tested under seven assumptions.
- **8 of the 24 races in 2025 weren't used:** four had faulty data, one was wet, two had special tyre rules, and Canada was removed after the data check but before scoring.
- **2025 is now used up.** The simulator won't be tuned or rerun on it.

## Running it

Needs Python 3.12. The simulator and the dashboard have separate environments: see the [README](https://github.com/Pranav-146/Pitwall/blob/v1.0.0/README.md#setup). Race data isn't included, and the scripts download it.

The code is under MIT and the derived data under CC BY-NC-SA 4.0. Pitwall is unofficial and not associated with Formula 1.
