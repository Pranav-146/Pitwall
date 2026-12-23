# Phase 1 test result (one run)

Final model fitted on the 35 training races only, scored once on the 8 test races. These are new races at known tracks: every test track has at least one training race. Absolute error is conditional on the actual stops and compounds after the cut.
MAE in seconds, mean over races. Paired differences as mean ± SE, median, races better, 95% bootstrap interval over the 8 races (10000 resamples). Negative = final better.

## Overall

| Metric | Baseline | Races | Count | Final | Final 95% | Baseline MAE | Mean diff | SE | Median diff | Races better | Diff 95% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| degradation, pre-race | flat | 8 | 6091 laps | 0.663 | 0.560 to 0.755 | 0.747 | -0.085 | 0.060 | -0.024 | 5/8 | -0.202 to +0.015 |
| degradation, pre-race | fuel_only | 8 | 6091 laps | 0.663 | 0.560 to 0.755 | 0.682 | -0.019 | 0.065 | -0.008 | 4/8 | -0.143 to +0.097 |
| degradation, pre-race | avg_slope | 8 | 6091 laps | 0.663 | 0.560 to 0.755 | 0.653 | 0.010 | 0.042 | 0.015 | 3/8 | -0.063 to +0.091 |
| degradation, pre-race | linear, no compound | 8 | 6091 laps | 0.663 | 0.560 to 0.755 | 0.685 | -0.022 | 0.018 | -0.009 | 6/8 | -0.059 to +0.007 |
| degradation, in-race 25% | flat | 8 | 5047 laps | 0.621 | 0.539 to 0.701 | 0.703 | -0.082 | 0.055 | -0.009 | 6/8 | -0.197 to +0.003 |
| degradation, in-race 25% | fuel_only | 8 | 5047 laps | 0.621 | 0.539 to 0.701 | 0.682 | -0.061 | 0.059 | -0.029 | 5/8 | -0.169 to +0.044 |
| degradation, in-race 25% | avg_slope | 8 | 5047 laps | 0.621 | 0.539 to 0.701 | 0.642 | -0.021 | 0.035 | -0.030 | 5/8 | -0.084 to +0.045 |
| degradation, in-race 25% | linear, no compound | 8 | 5047 laps | 0.621 | 0.539 to 0.701 | 0.642 | -0.021 | 0.018 | -0.008 | 6/8 | -0.059 to +0.004 |
| degradation, in-race 50% | flat | 8 | 3357 laps | 0.617 | 0.548 to 0.687 | 0.660 | -0.043 | 0.030 | -0.031 | 5/8 | -0.102 to +0.006 |
| degradation, in-race 50% | fuel_only | 8 | 3357 laps | 0.617 | 0.548 to 0.687 | 0.556 | 0.061 | 0.029 | 0.035 | 2/8 | +0.015 to +0.118 |
| degradation, in-race 50% | avg_slope | 8 | 3357 laps | 0.617 | 0.548 to 0.687 | 0.564 | 0.052 | 0.029 | 0.034 | 2/8 | +0.003 to +0.108 |
| degradation, in-race 50% | linear, no compound | 8 | 3357 laps | 0.617 | 0.548 to 0.687 | 0.625 | -0.008 | 0.004 | -0.009 | 6/8 | -0.015 to -0.001 |
| stop step | flat | 8 | 162 stops | 0.566 | 0.471 to 0.665 | 0.900 | -0.333 | 0.127 | -0.295 | 7/8 | -0.556 to -0.094 |
| stop step | fuel_only | 8 | 162 stops | 0.566 | 0.471 to 0.665 | 0.900 | -0.333 | 0.127 | -0.295 | 7/8 | -0.558 to -0.096 |
| stop step | avg_slope | 8 | 162 stops | 0.566 | 0.471 to 0.665 | 0.725 | -0.158 | 0.105 | -0.113 | 6/8 | -0.356 to +0.031 |
| stop step | linear, no compound | 8 | 162 stops | 0.566 | 0.471 to 0.665 | 0.590 | -0.023 | 0.030 | -0.002 | 5/8 | -0.083 to +0.021 |
| absolute 25% | naive | 8 | 5578 laps | 0.606 | 0.525 to 0.688 | 1.262 | -0.656 | 0.109 | -0.709 | 8/8 | -0.843 to -0.443 |
| absolute 25% | naive_fuel | 8 | 5578 laps | 0.606 | 0.525 to 0.688 | 0.667 | -0.061 | 0.027 | -0.069 | 6/8 | -0.109 to -0.011 |
| absolute 25% | linear, no compound | 8 | 5578 laps | 0.606 | 0.525 to 0.688 | 0.616 | -0.010 | 0.014 | 0.003 | 3/8 | -0.039 to +0.006 |
| absolute 50% | naive | 8 | 3658 laps | 0.508 | 0.452 to 0.561 | 1.069 | -0.561 | 0.073 | -0.479 | 8/8 | -0.704 to -0.442 |
| absolute 50% | naive_fuel | 8 | 3658 laps | 0.508 | 0.452 to 0.561 | 0.665 | -0.157 | 0.039 | -0.150 | 8/8 | -0.230 to -0.090 |
| absolute 50% | linear, no compound | 8 | 3658 laps | 0.508 | 0.452 to 0.561 | 0.508 | -0.001 | 0.002 | 0.000 | 4/8 | -0.004 to +0.003 |

## Per race

| Metric | Italian 2024 | Azerbaijan 2024 | Singapore 2024 | United States 2024 | Mexico City 2024 | Las Vegas 2024 | Qatar 2024 | Abu Dhabi 2024 |
|---|---|---|---|---|---|---|---|---|
| degradation, pre-race: final | 0.561 | 0.751 | 0.724 | 0.724 | 0.551 | 0.720 | 0.877 | 0.394 |
| degradation, pre-race: flat | 0.604 | 1.059 | 0.663 | 0.666 | 0.539 | 0.778 | 1.270 | 0.400 |
| degradation, pre-race: no compound | 0.566 | 0.799 | 0.715 | 0.691 | 0.563 | 0.733 | 1.015 | 0.394 |
| degradation, pre-race: n | 751 | 757 | 942 | 768 | 901 | 648 | 565 | 759 |
| degradation, in-race 25%: final | 0.487 | 0.623 | 0.685 | 0.669 | 0.585 | 0.681 | 0.819 | 0.420 |
| degradation, in-race 25%: flat | 0.496 | 0.838 | 0.660 | 0.636 | 0.585 | 0.743 | 1.235 | 0.430 |
| degradation, in-race 25%: no compound | 0.486 | 0.643 | 0.685 | 0.644 | 0.602 | 0.695 | 0.959 | 0.421 |
| degradation, in-race 25%: n | 598 | 613 | 736 | 676 | 780 | 532 | 463 | 649 |
| degradation, in-race 50%: final | 0.546 | 0.664 | 0.744 | 0.543 | 0.761 | 0.678 | 0.491 | 0.506 |
| degradation, in-race 50%: flat | 0.598 | 0.877 | 0.705 | 0.538 | 0.719 | 0.738 | 0.590 | 0.515 |
| degradation, in-race 50%: no compound | 0.550 | 0.688 | 0.740 | 0.537 | 0.776 | 0.691 | 0.509 | 0.508 |
| degradation, in-race 50%: n | 418 | 424 | 490 | 451 | 533 | 369 | 237 | 435 |
| stop step: final | 0.510 | 0.484 | 0.570 | 0.698 | 0.461 | 0.656 | 0.818 | 0.335 |
| stop step: flat | 0.796 | 0.750 | 1.359 | 0.822 | 1.252 | 0.958 | 0.495 | 0.767 |
| stop step: no compound | 0.511 | 0.490 | 0.566 | 0.632 | 0.513 | 0.636 | 1.032 | 0.337 |
| stop step: n | 29 | 16 | 20 | 21 | 19 | 33 | 4 | 20 |
| absolute 25%: final | 0.437 | 0.696 | 0.812 | 0.608 | 0.511 | 0.620 | 0.687 | 0.475 |
| absolute 25%: naive_fuel | 0.558 | 0.722 | 0.948 | 0.564 | 0.551 | 0.769 | 0.650 | 0.574 |
| absolute 25%: no compound | 0.433 | 0.687 | 0.819 | 0.596 | 0.509 | 0.620 | 0.795 | 0.472 |
| absolute 25%: n | 678 | 660 | 796 | 742 | 839 | 631 | 521 | 711 |
| absolute 50%: final | 0.415 | 0.582 | 0.607 | 0.460 | 0.471 | 0.591 | 0.545 | 0.389 |
| absolute 50%: naive_fuel | 0.666 | 0.735 | 0.950 | 0.608 | 0.537 | 0.671 | 0.545 | 0.607 |
| absolute 50%: no compound | 0.415 | 0.591 | 0.607 | 0.459 | 0.481 | 0.588 | 0.535 | 0.389 |
| absolute 50%: n | 455 | 434 | 535 | 498 | 560 | 421 | 290 | 465 |

## Per compound

Degradation, pre-race (pooled MAE over laps or stops):

| Compound | Count | final | flat | linear, no compound | Note |
|---|---|---|---|---|---|
| HARD | 3889 | 0.646 | 0.715 | 0.659 |  |
| MEDIUM | 2090 | 0.655 | 0.730 | 0.681 |  |
| SOFT | 112 | 0.921 | 0.869 | 0.900 | indicative only (few softs) |

Stop step (old>new) (pooled MAE over laps or stops):

| Compound | Count | final | flat | linear, no compound | Note |
|---|---|---|---|---|---|
| HARD>HARD | 30 | 0.431 | 0.897 | 0.431 |  |
| HARD>MEDIUM | 26 | 0.629 | 1.300 | 0.639 |  |
| HARD>SOFT | 1 | 0.505 | 1.629 | 0.276 | indicative only (few softs) |
| MEDIUM>HARD | 97 | 0.557 | 0.831 | 0.556 |  |
| MEDIUM>MEDIUM | 2 | 0.742 | 1.337 | 0.700 |  |
| MEDIUM>SOFT | 4 | 0.480 | 1.384 | 0.505 | indicative only (few softs) |
| SOFT>HARD | 1 | 1.373 | 0.361 | 1.347 | indicative only (few softs) |
| SOFT>MEDIUM | 1 | 0.336 | 0.731 | 0.348 | indicative only (few softs) |

Absolute, both cuts (pooled MAE over laps or stops):

| Compound | Count | final | naive_fuel | linear, no compound | Note |
|---|---|---|---|---|---|
| HARD | 6927 | 0.551 | 0.643 | 0.551 |  |
| MEDIUM | 2038 | 0.566 | 0.692 | 0.586 |  |
| SOFT | 271 | 0.908 | 1.155 | 0.911 | indicative only (few softs) |

