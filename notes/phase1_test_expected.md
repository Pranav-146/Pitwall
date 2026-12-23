# Phase 1 expected test result (written before the test run)

Leave-one-race-out CV on the training races through `scripts/phase1_test.py`'s own scoring code. Test races not loaded. MAE in seconds, mean over races; paired differences as mean ± SE, median, races better (negative = final better).

Dry-run check, same code reproduces the saved CV per race:

- degradation, pre-race, final: 0.8760 (saved CV 0.8760, max per-race diff 0.0e+00)
- degradation, pre-race, linear, no compound: 0.8968 (saved CV 0.8968, max per-race diff 0.0e+00)
- degradation, pre-race, flat: 0.9289 (saved CV 0.9289, max per-race diff 0.0e+00)
- in-race (cuts averaged), final: 0.7689 (saved CV 0.7689, max per-race diff 0.0e+00)
- in-race (cuts averaged), linear, no compound: 0.7706 (saved CV 0.7706, max per-race diff 0.0e+00)
- in-race (cuts averaged), flat: 0.7872 (saved CV 0.7872, max per-race diff 0.0e+00)
- stop step, final: 0.6572 (saved CV 0.6572, max per-race diff 0.0e+00)
- stop step, linear, no compound: 0.6768 (saved CV 0.6768, max per-race diff 0.0e+00)
- stop step, flat: 1.1183 (saved CV 1.1183, max per-race diff 0.0e+00)
- absolute (cuts averaged), final: 0.6746 (saved CV 0.6746, max per-race diff 0.0e+00)
- absolute (cuts averaged), linear, no compound: 0.6670 (saved CV 0.6670, max per-race diff 0.0e+00)

## Expected: CV on the 22 known-track training races

All 8 test tracks have a training race, so these are the comparable CV numbers.

| Metric | Baseline | Races | Count | Final | Baseline MAE | Mean diff | SE | Median diff | Races better |
|---|---|---|---|---|---|---|---|---|---|
| degradation, pre-race | flat | 22 | 17274 laps | 0.840 | 0.925 | -0.085 | 0.038 | -0.049 | 14/22 |
| degradation, pre-race | fuel_only | 22 | 17274 laps | 0.840 | 0.983 | -0.143 | 0.067 | -0.218 | 15/22 |
| degradation, pre-race | avg_slope | 22 | 17274 laps | 0.840 | 0.961 | -0.121 | 0.050 | -0.159 | 15/22 |
| degradation, pre-race | linear, no compound | 22 | 17274 laps | 0.840 | 0.870 | -0.030 | 0.018 | -0.007 | 12/22 |
| degradation, in-race 25% | flat | 22 | 13870 laps | 0.726 | 0.747 | -0.022 | 0.036 | -0.022 | 15/22 |
| degradation, in-race 25% | fuel_only | 22 | 13870 laps | 0.726 | 0.866 | -0.140 | 0.046 | -0.186 | 15/22 |
| degradation, in-race 25% | avg_slope | 22 | 13870 laps | 0.726 | 0.806 | -0.080 | 0.041 | -0.116 | 14/22 |
| degradation, in-race 25% | linear, no compound | 22 | 13870 laps | 0.726 | 0.729 | -0.003 | 0.013 | 0.002 | 10/22 |
| degradation, in-race 50% | flat | 22 | 9213 laps | 0.657 | 0.693 | -0.036 | 0.027 | -0.006 | 14/22 |
| degradation, in-race 50% | fuel_only | 22 | 9213 laps | 0.657 | 0.742 | -0.085 | 0.027 | -0.089 | 16/22 |
| degradation, in-race 50% | avg_slope | 22 | 9213 laps | 0.657 | 0.720 | -0.063 | 0.020 | -0.063 | 18/22 |
| degradation, in-race 50% | linear, no compound | 22 | 9213 laps | 0.657 | 0.654 | 0.003 | 0.006 | 0.001 | 10/22 |
| stop step | flat | 21 | 562 stops | 0.687 | 1.224 | -0.536 | 0.084 | -0.680 | 18/21 |
| stop step | fuel_only | 21 | 562 stops | 0.687 | 1.224 | -0.536 | 0.084 | -0.680 | 18/21 |
| stop step | avg_slope | 21 | 562 stops | 0.687 | 1.063 | -0.376 | 0.078 | -0.518 | 18/21 |
| stop step | linear, no compound | 21 | 562 stops | 0.687 | 0.715 | -0.027 | 0.016 | -0.007 | 11/21 |
| absolute 25% | naive | 22 | 15400 laps | 0.754 | 1.496 | -0.742 | 0.105 | -0.773 | 21/22 |
| absolute 25% | naive_fuel | 22 | 15400 laps | 0.754 | 0.755 | -0.001 | 0.091 | -0.084 | 14/22 |
| absolute 25% | linear, no compound | 22 | 15400 laps | 0.754 | 0.743 | 0.012 | 0.013 | 0.004 | 9/22 |
| absolute 50% | naive | 22 | 10185 laps | 0.633 | 1.183 | -0.550 | 0.095 | -0.585 | 19/22 |
| absolute 50% | naive_fuel | 22 | 10185 laps | 0.633 | 0.715 | -0.082 | 0.070 | -0.113 | 15/22 |
| absolute 50% | linear, no compound | 22 | 10185 laps | 0.633 | 0.623 | 0.011 | 0.007 | 0.003 | 8/22 |

## For reference: CV on all 35 training races

| Metric | Baseline | Races | Count | Final | Baseline MAE | Mean diff | SE | Median diff | Races better |
|---|---|---|---|---|---|---|---|---|---|
| degradation, pre-race | flat | 35 | 26422 laps | 0.876 | 0.929 | -0.053 | 0.026 | 0.003 | 17/35 |
| degradation, pre-race | fuel_only | 35 | 26422 laps | 0.876 | 0.988 | -0.112 | 0.055 | -0.213 | 23/35 |
| degradation, pre-race | avg_slope | 35 | 26422 laps | 0.876 | 0.958 | -0.083 | 0.042 | -0.111 | 22/35 |
| degradation, pre-race | linear, no compound | 35 | 26422 laps | 0.876 | 0.897 | -0.021 | 0.011 | -0.007 | 20/35 |
| degradation, in-race 25% | flat | 35 | 21376 laps | 0.795 | 0.808 | -0.013 | 0.024 | -0.002 | 18/35 |
| degradation, in-race 25% | fuel_only | 35 | 21376 laps | 0.795 | 0.902 | -0.107 | 0.042 | -0.145 | 24/35 |
| degradation, in-race 25% | avg_slope | 35 | 21376 laps | 0.795 | 0.848 | -0.052 | 0.034 | -0.064 | 21/35 |
| degradation, in-race 25% | linear, no compound | 35 | 21376 laps | 0.795 | 0.799 | -0.003 | 0.008 | -0.002 | 19/35 |
| degradation, in-race 50% | flat | 35 | 14524 laps | 0.743 | 0.766 | -0.024 | 0.019 | -0.003 | 19/35 |
| degradation, in-race 50% | fuel_only | 35 | 14524 laps | 0.743 | 0.778 | -0.036 | 0.030 | -0.032 | 21/35 |
| degradation, in-race 50% | avg_slope | 35 | 14524 laps | 0.743 | 0.761 | -0.018 | 0.023 | -0.035 | 21/35 |
| degradation, in-race 50% | linear, no compound | 35 | 14524 laps | 0.743 | 0.743 | -0.000 | 0.004 | -0.000 | 19/35 |
| stop step | flat | 33 | 889 stops | 0.657 | 1.118 | -0.461 | 0.062 | -0.502 | 29/33 |
| stop step | fuel_only | 33 | 889 stops | 0.657 | 1.118 | -0.461 | 0.062 | -0.502 | 29/33 |
| stop step | avg_slope | 33 | 889 stops | 0.657 | 0.970 | -0.313 | 0.056 | -0.296 | 27/33 |
| stop step | linear, no compound | 33 | 889 stops | 0.657 | 0.677 | -0.020 | 0.010 | -0.007 | 20/33 |
| absolute 25% | naive | 34 | 23677 laps | 0.734 | 1.450 | -0.716 | 0.087 | -0.801 | 31/34 |
| absolute 25% | naive_fuel | 34 | 23677 laps | 0.734 | 0.771 | -0.037 | 0.061 | -0.086 | 22/34 |
| absolute 25% | linear, no compound | 34 | 23677 laps | 0.734 | 0.726 | 0.008 | 0.009 | 0.003 | 13/34 |
| absolute 50% | naive | 34 | 15784 laps | 0.615 | 1.125 | -0.510 | 0.067 | -0.560 | 30/34 |
| absolute 50% | naive_fuel | 34 | 15784 laps | 0.615 | 0.701 | -0.086 | 0.047 | -0.110 | 25/34 |
| absolute 50% | linear, no compound | 34 | 15784 laps | 0.615 | 0.608 | 0.007 | 0.004 | 0.002 | 13/34 |
