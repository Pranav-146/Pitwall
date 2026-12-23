# Phase 1 compound check

Leave-one-race-out over the 35 training races; test races not used. In-race: shrink 10,000, within-stint update; absolute: same, driver prior weight 0. MAE in seconds, mean over races (each race's two cuts averaged). Differences are per race, paired; negative = better.

## 1. Ablation: compound terms on vs off

linear q=1, rain=0, track=0.5, C5 separate (the configuration as first fitted). Difference = with minus without compound terms.

| Metric | Count | With compound | No compound | Mean diff | SE | Median diff | Races better |
|---|---|---|---|---|---|---|---|
| degradation, pre-race | 26422 laps | 0.904 | 0.897 | 0.007 | 0.004 | 0.000 | 15/35 |
| degradation, in-race | 35900 laps | 0.774 | 0.771 | 0.004 | 0.004 | 0.001 | 16/35 |
| stop step | 889 stops | 0.685 | 0.677 | 0.008 | 0.004 | 0.003 | 15/33 |
| stop step, compound change | 672 stops | 0.685 | 0.681 | 0.004 | 0.004 | -0.000 | 17/33 |
| stop step, same compound | 217 stops | 0.595 | 0.584 | 0.012 | 0.009 | 0.006 | 7/23 |
| absolute | 78922 laps | 0.670 | 0.667 | 0.003 | 0.007 | -0.002 | 18/34 |

## 2. One configuration on every metric

linear = q=1, rain=0, track=0.5, C5 pooled into C4. Baseline is flat, or naive + fixed fuel for absolute.

| Metric | Count | linear | no compound | flat/naive+fuel | fuel_only | avg_slope | vs baseline: mean | vs baseline: median | vs baseline: better | vs no compound: mean | vs no compound: median | vs no compound: better |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| degradation, pre-race | 26422 laps | 0.904 | 0.897 | 0.929 | 0.988 | 0.958 | -0.025 | -0.009 | 18/35 | 0.007 | 0.001 | 16/35 |
| degradation, in-race | 35900 laps | 0.774 | 0.771 | 0.787 | 0.840 | 0.804 | -0.013 | -0.002 | 19/35 | 0.004 | 0.001 | 15/35 |
| stop step | 889 stops | 0.683 | 0.677 | 1.118 | 1.118 | 0.970 | -0.436 | -0.492 | 29/33 | 0.006 | 0.001 | 15/33 |
| stop step, compound change | 672 stops | 0.683 | 0.681 | 1.116 | 1.116 | 0.978 | -0.434 | -0.439 | 28/33 | 0.002 | -0.004 | 17/33 |
| stop step, same compound | 217 stops | 0.594 | 0.584 | 1.149 | 1.149 | 0.975 | -0.555 | -0.585 | 21/23 | 0.011 | 0.004 | 6/23 |
| absolute | 78922 laps | 0.669 | 0.667 | 0.736 | nan | nan | -0.067 | -0.083 | 25/34 | 0.002 | -0.002 | 18/34 |

## 3. Partial pooling

Race slopes and (optionally) race-specific compound gaps shrunk by ridge penalties; track weight 1.0, since the pooling now does the shrinking. Mean per-race MAE:

| Model | degradation, pre-race | degradation, in-race | stop step | stop step, compound change | stop step, same compound | absolute |
|---|---|---|---|---|---|---|
| pooled none race=3000 | 0.876 | 0.769 | 0.657 | 0.664 | 0.571 | 0.675 |
| pooled cnumber race=3000 gap=none | 0.878 | 0.771 | 0.660 | 0.663 | 0.579 | 0.677 |
| pooled cnumber race=3000 gap=10 | 0.881 | 0.773 | 0.672 | 0.678 | 0.582 | 0.691 |
| pooled cnumber race=3000 gap=60 | 0.879 | 0.771 | 0.662 | 0.667 | 0.580 | 0.679 |
| pooled cnumber race=3000 gap=400 | 0.878 | 0.771 | 0.660 | 0.664 | 0.579 | 0.676 |
| pooled cnumber race=20000 gap=none | 0.880 | 0.768 | 0.664 | 0.673 | 0.574 | 0.672 |
| pooled cnumber race=20000 gap=10 | 0.883 | 0.770 | 0.677 | 0.689 | 0.577 | 0.684 |
| pooled cnumber race=20000 gap=60 | 0.881 | 0.768 | 0.667 | 0.677 | 0.575 | 0.673 |
| pooled cnumber race=20000 gap=400 | 0.880 | 0.768 | 0.665 | 0.674 | 0.575 | 0.671 |
| pooled cnumber race=100000 gap=none | 0.891 | 0.772 | 0.676 | 0.685 | 0.582 | 0.671 |
| pooled cnumber race=100000 gap=10 | 0.892 | 0.772 | 0.689 | 0.700 | 0.585 | 0.682 |
| pooled cnumber race=100000 gap=60 | 0.891 | 0.772 | 0.680 | 0.690 | 0.583 | 0.672 |
| pooled cnumber race=100000 gap=400 | 0.891 | 0.772 | 0.676 | 0.686 | 0.582 | 0.671 |
| pooled sms race=3000 gap=none | 0.882 | 0.772 | 0.679 | 0.684 | 0.587 | 0.682 |
| pooled sms race=3000 gap=10 | 0.885 | 0.774 | 0.697 | 0.703 | 0.595 | 0.693 |
| pooled sms race=3000 gap=60 | 0.883 | 0.772 | 0.685 | 0.690 | 0.592 | 0.682 |
| pooled sms race=3000 gap=400 | 0.882 | 0.772 | 0.680 | 0.685 | 0.589 | 0.681 |
| pooled sms race=20000 gap=none | 0.883 | 0.770 | 0.682 | 0.689 | 0.591 | 0.678 |
| pooled sms race=20000 gap=10 | 0.886 | 0.771 | 0.700 | 0.706 | 0.598 | 0.689 |
| pooled sms race=20000 gap=60 | 0.884 | 0.770 | 0.689 | 0.695 | 0.595 | 0.679 |
| pooled sms race=20000 gap=400 | 0.883 | 0.770 | 0.684 | 0.690 | 0.593 | 0.678 |
| pooled sms race=100000 gap=none | 0.892 | 0.775 | 0.693 | 0.701 | 0.600 | 0.680 |
| pooled sms race=100000 gap=10 | 0.895 | 0.775 | 0.708 | 0.715 | 0.605 | 0.689 |
| pooled sms race=100000 gap=60 | 0.894 | 0.775 | 0.700 | 0.706 | 0.603 | 0.680 |
| pooled sms race=100000 gap=400 | 0.892 | 0.775 | 0.695 | 0.702 | 0.601 | 0.679 |

Picked by CV on all stop steps: C-number `pooled cnumber race=3000 gap=none`, S/M/H `pooled sms race=3000 gap=none`.

Against linear, no compound:

| Model | Metric | Count | MAE | No compound | Mean diff | SE | Median diff | Races better |
|---|---|---|---|---|---|---|---|---|
| pooled cnumber race=3000 gap=none | degradation, pre-race | 26422 laps | 0.878 | 0.897 | -0.018 | 0.011 | -0.003 | 21/35 |
| pooled cnumber race=3000 gap=none | degradation, in-race | 35900 laps | 0.771 | 0.771 | 0.000 | 0.006 | 0.000 | 17/35 |
| pooled cnumber race=3000 gap=none | stop step | 889 stops | 0.660 | 0.677 | -0.017 | 0.011 | -0.008 | 19/33 |
| pooled cnumber race=3000 gap=none | stop step, compound change | 672 stops | 0.663 | 0.681 | -0.018 | 0.012 | -0.010 | 20/33 |
| pooled cnumber race=3000 gap=none | stop step, same compound | 217 stops | 0.579 | 0.584 | -0.005 | 0.008 | 0.005 | 11/23 |
| pooled cnumber race=3000 gap=none | absolute | 78922 laps | 0.677 | 0.667 | 0.010 | 0.006 | -0.002 | 18/34 |
| pooled sms race=3000 gap=none | degradation, pre-race | 26422 laps | 0.882 | 0.897 | -0.015 | 0.013 | -0.002 | 20/35 |
| pooled sms race=3000 gap=none | degradation, in-race | 35900 laps | 0.772 | 0.771 | 0.002 | 0.007 | -0.002 | 19/35 |
| pooled sms race=3000 gap=none | stop step | 889 stops | 0.679 | 0.677 | 0.002 | 0.014 | 0.003 | 16/33 |
| pooled sms race=3000 gap=none | stop step, compound change | 672 stops | 0.684 | 0.681 | 0.003 | 0.015 | 0.005 | 14/33 |
| pooled sms race=3000 gap=none | stop step, same compound | 217 stops | 0.587 | 0.584 | 0.004 | 0.010 | 0.002 | 10/23 |
| pooled sms race=3000 gap=none | absolute | 78922 laps | 0.682 | 0.667 | 0.015 | 0.009 | 0.004 | 12/34 |

Attribution control: the same race-slope pooling (3,000, track weight 1.0) with no compound terms.

| Metric | Control MAE | C-number pick vs control: Mean diff | C-number pick vs control: SE | C-number pick vs control: Median diff | C-number pick vs control: Races better | control vs no compound: Mean diff | control vs no compound: SE | control vs no compound: Median diff | control vs no compound: Races better |
|---|---|---|---|---|---|---|---|---|---|
| degradation, pre-race | 0.876 | 0.002 | 0.003 | 0.001 | 14/35 | -0.021 | 0.011 | -0.007 | 20/35 |
| degradation, in-race | 0.769 | 0.002 | 0.003 | 0.000 | 15/35 | -0.002 | 0.006 | -0.001 | 19/35 |
| stop step | 0.657 | 0.003 | 0.006 | -0.001 | 18/33 | -0.020 | 0.010 | -0.007 | 20/33 |
| stop step, compound change | 0.664 | -0.001 | 0.006 | -0.003 | 19/33 | -0.017 | 0.010 | -0.004 | 20/33 |
| stop step, same compound | 0.571 | 0.008 | 0.008 | 0.001 | 11/23 | -0.013 | 0.010 | -0.005 | 13/23 |
| absolute | 0.675 | 0.002 | 0.006 | -0.003 | 18/34 | 0.008 | 0.006 | 0.003 | 10/34 |

Stop step MAE by compound change (stops pooled):

| Compound | linear | linear, no compound | pooled cnumber race=3000 gap=none | pooled sms race=3000 gap=none | Stops |
|---|---|---|---|---|---|
| HARD>HARD | 0.543 | 0.534 | 0.508 | 0.504 | 142 |
| HARD>MEDIUM | 0.620 | 0.627 | 0.614 | 0.617 | 128 |
| HARD>SOFT | 0.673 | 0.673 | 0.672 | 0.683 | 35 |
| MEDIUM>HARD | 0.577 | 0.581 | 0.562 | 0.588 | 335 |
| MEDIUM>MEDIUM | 0.562 | 0.562 | 0.572 | 0.574 | 51 |
| MEDIUM>SOFT | 0.630 | 0.642 | 0.634 | 0.650 | 41 |
| SOFT>HARD | 0.743 | 0.729 | 0.698 | 0.759 | 66 |
| SOFT>MEDIUM | 0.757 | 0.734 | 0.764 | 0.781 | 67 |
| SOFT>SOFT | 0.780 | 0.717 | 0.733 | 0.797 | 24 |

