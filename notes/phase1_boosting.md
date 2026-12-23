# Phase 1 LightGBM attempt

Leave-one-race-out over the 35 training races; test races not used. Base = linear, no compound, race slopes pooled at ridge 3,000, track weight 1.0. LightGBM (L1 objective, lr 0.03, L2 1.0) on nested out-of-fold residuals of the base, driver-within-race mean removed. In-race: shrink 10,000, within-stint update; absolute: same, driver prior weight 0. MAE in seconds, mean over races. Differences paired by race; negative = better.

## Settings (mean per-race MAE)

Base: degradation, pre-race 0.876, degradation, in-race 0.769, stop step 0.657, stop step, compound change 0.664, stop step, same compound 0.571, absolute 0.675

Linear, no compound: degradation, pre-race 0.897, degradation, in-race 0.771, stop step 0.677, stop step, compound change 0.681, stop step, same compound 0.584, absolute 0.667

| Model | degradation, pre-race | degradation, in-race | stop step | stop step, compound change | stop step, same compound | absolute | Pick score |
|---|---|---|---|---|---|---|---|
| lgbm leaves=7 child=100 trees=100 | 0.872 | 0.769 | 0.664 | 0.671 | 0.575 | 0.669 | 1.536 |
| lgbm leaves=7 child=100 trees=300 | 0.881 | 0.781 | 0.663 | 0.670 | 0.575 | 0.672 | 1.543 |
| lgbm leaves=7 child=100 trees=1000 | 0.872 | 0.778 | 0.668 | 0.671 | 0.598 | 0.675 | 1.541 |
| lgbm leaves=7 child=500 trees=100 | 0.866 | 0.766 | 0.661 | 0.668 | 0.569 | 0.657 | 1.527 |
| lgbm leaves=7 child=500 trees=300 | 0.868 | 0.765 | 0.666 | 0.675 | 0.565 | 0.656 | 1.534 |
| lgbm leaves=7 child=500 trees=1000 | 0.866 | 0.761 | 0.667 | 0.677 | 0.562 | 0.670 | 1.533 |
| lgbm leaves=31 child=100 trees=100 | 0.875 | 0.774 | 0.675 | 0.684 | 0.582 | 0.679 | 1.550 |
| lgbm leaves=31 child=100 trees=300 | 0.880 | 0.778 | 0.676 | 0.684 | 0.586 | 0.694 | 1.557 |
| lgbm leaves=31 child=100 trees=1000 | 0.912 | 0.804 | 0.697 | 0.699 | 0.627 | 0.722 | 1.609 |
| lgbm leaves=31 child=500 trees=100 | 0.876 | 0.769 | 0.665 | 0.673 | 0.571 | 0.678 | 1.540 |
| lgbm leaves=31 child=500 trees=300 | 0.874 | 0.766 | 0.672 | 0.679 | 0.583 | 0.688 | 1.546 |
| lgbm leaves=31 child=500 trees=1000 | 0.871 | 0.766 | 0.686 | 0.691 | 0.604 | 0.709 | 1.557 |

Picked: `lgbm leaves=7 child=500 trees=100`.

## Win rule against the base

Pass needs stop step and pre-race degradation each better by more than 2 SE and in at least 60% of races, and absolute not worse by more than 1 SE.

| Metric | Base MAE | LightGBM MAE | Mean diff | SE | Median diff | Races better | Rule |
|---|---|---|---|---|---|---|---|
| degradation, pre-race | 0.876 | 0.866 | -0.010 | 0.012 | 0.006 | 16/35 | FAIL |
| degradation, in-race | 0.769 | 0.766 | -0.003 | 0.010 | 0.002 | 17/35 | - |
| stop step | 0.657 | 0.661 | 0.004 | 0.006 | 0.001 | 16/33 | FAIL |
| stop step, compound change | 0.664 | 0.668 | 0.004 | 0.006 | -0.002 | 17/33 | - |
| stop step, same compound | 0.571 | 0.569 | -0.002 | 0.005 | 0.001 | 11/23 | - |
| absolute | 0.675 | 0.657 | -0.017 | 0.012 | -0.018 | 23/34 | pass |

**Verdict: linear is final.**

Picked LightGBM against linear, no compound (track 0.5):

| Metric | Mean diff | SE | Median diff | Races better |
|---|---|---|---|---|
| degradation, pre-race | -0.031 | 0.018 | -0.007 | 20/35 |
| degradation, in-race | -0.005 | 0.011 | 0.002 | 17/35 |
| stop step | -0.016 | 0.014 | -0.012 | 19/33 |
| stop step, compound change | -0.013 | 0.014 | -0.008 | 20/33 |
| stop step, same compound | -0.014 | 0.013 | -0.012 | 13/23 |
| absolute | -0.010 | 0.011 | -0.017 | 21/34 |

## Wear curves (picked setting, fitted on all 35 races)

Predicted wear relative to age 1, second stint from lap 20 of a 57-lap race, median start temperatures, pooled race slope. Base has one curve for all compounds.

| Age | Base HARD | Base MEDIUM | Base SOFT | LightGBM HARD | LightGBM MEDIUM | LightGBM SOFT |
|---|---|---|---|---|---|---|
| 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| 5 | 0.310 | 0.310 | 0.310 | 0.335 | 0.335 | 0.343 |
| 10 | 0.666 | 0.666 | 0.666 | 0.701 | 0.701 | 0.716 |
| 15 | 0.984 | 0.984 | 0.984 | 1.034 | 1.034 | 1.041 |
| 20 | 1.266 | 1.266 | 1.266 | 1.322 | 1.322 | 1.328 |
| 25 | 1.511 | 1.511 | 1.511 | 1.555 | 1.555 | 1.561 |
| 30 | 1.719 | 1.719 | 1.719 | 1.864 | 1.864 | 1.877 |
| 35 | 1.891 | 1.891 | 1.891 | 2.213 | 2.213 | 2.226 |


## Signed stop residuals by compound change

Out-of-fold base (pooled none race=3000) with no compound terms, so every compound is assumed to wear the same. Error = actual fuel-corrected step minus predicted step; regressed on an intercept plus (new is c) minus (old is c) for hard and soft, medium the reference. 95% intervals from 2000 bootstrap resamples of races.

Track weight 0.5: 889 stops, 33 races.

| Term | Estimate | 95% low | 95% high |
|---|---|---|---|
| intercept | -0.163 | -0.299 | -0.009 |
| hard vs medium | 0.055 | -0.085 | 0.215 |
| soft vs medium | 0.168 | 0.023 | 0.305 |

Track weight 1.0: 889 stops, 33 races.

| Term | Estimate | 95% low | 95% high |
|---|---|---|---|
| intercept | -0.141 | -0.278 | 0.003 |
| hard vs medium | 0.054 | -0.084 | 0.210 |
| soft vs medium | 0.143 | 0.000 | 0.271 |

