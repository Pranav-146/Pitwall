# Phase 1 CV: baselines and linear model

Leave-one-race-out over the 35 training races. Test races not used. Settings picked on the all-35 run by mean per-race MAE. MAE in seconds. In settings tables, -1 means the setting does not apply.

## Degradation error, pre-race, all scored laps

| Model | Race MAE | SE | Pooled MAE | Laps | Races | Fuel in prediction |
|---|---|---|---|---|---|---|
| linear q=0 rain=1 track=1.0 | 0.876 | 0.151 | 0.824 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| linear q=1 rain=1 track=1.0 | 0.880 | 0.152 | 0.826 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| linear q=1 rain=1 track=0.5 | 0.881 | 0.158 | 0.830 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| linear q=0 rain=1 track=0.5 | 0.888 | 0.160 | 0.841 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| linear q=0 rain=0 track=1.0 | 0.897 | 0.154 | 0.841 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| linear q=1 rain=0 track=1.0 | 0.902 | 0.155 | 0.843 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| linear q=1 rain=0 track=0.5 | 0.904 | 0.162 | 0.849 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| linear q=0 rain=0 track=0.5 | 0.908 | 0.164 | 0.857 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| linear q=1 rain=1 track=0.0 | 0.911 | 0.162 | 0.861 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| linear q=1 rain=0 track=0.0 | 0.928 | 0.169 | 0.877 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| flat | 0.929 | 0.162 | 0.881 | 26422 | 35.000 | no fuel, no wear |
| linear q=0 rain=1 track=0.0 | 0.938 | 0.169 | 0.892 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| linear q=0 rain=0 track=0.0 | 0.953 | 0.175 | 0.906 | 26422 | 35.000 | fuel and track evolution as a fitted trend, wear separate |
| avg_slope | 0.958 | 0.140 | 0.937 | 26422 | 35.000 | fuel and wear in one net slope |
| fuel_only | 0.988 | 0.124 | 0.960 | 26422 | 35.000 | fuel only, fixed 3s per race |

| Model | vs flat | SE | Races better | Races |
|---|---|---|---|---|
| linear q=0 rain=1 track=1.0 | -0.053 | 0.032 | 19 | 35 |
| linear q=1 rain=1 track=1.0 | -0.049 | 0.032 | 19 | 35 |
| linear q=1 rain=1 track=0.5 | -0.048 | 0.022 | 21 | 35 |
| linear q=0 rain=1 track=0.5 | -0.041 | 0.020 | 22 | 35 |
| linear q=0 rain=0 track=1.0 | -0.032 | 0.035 | 19 | 35 |
| linear q=1 rain=0 track=1.0 | -0.027 | 0.035 | 17 | 35 |
| linear q=1 rain=0 track=0.5 | -0.025 | 0.020 | 18 | 35 |
| linear q=0 rain=0 track=0.5 | -0.021 | 0.019 | 19 | 35 |
| linear q=1 rain=1 track=0.0 | -0.017 | 0.016 | 19 | 35 |
| linear q=1 rain=0 track=0.0 | -0.001 | 0.013 | 16 | 35 |
| flat | 0.000 | 0.000 | 0 | 35 |
| linear q=0 rain=1 track=0.0 | 0.009 | 0.021 | 17 | 35 |
| linear q=0 rain=0 track=0.0 | 0.024 | 0.021 | 18 | 35 |
| avg_slope | 0.030 | 0.046 | 16 | 35 |
| fuel_only | 0.059 | 0.066 | 13 | 35 |

## Degradation error from the cut lap on

In-race settings picked:

| Model | Shrink | SameLap | PriorLaps |
|---|---|---|---|
| avg_slope | 3000 | False | -1.000 |
| flat | 10000 | False | -1.000 |
| fuel_only | 3000 | False | -1.000 |
| linear q=0 rain=0 track=0.0 | 3000 | False | -1.000 |
| linear q=0 rain=0 track=0.5 | 10000 | False | -1.000 |
| linear q=0 rain=0 track=1.0 | 10000 | False | -1.000 |
| linear q=0 rain=1 track=0.0 | 3000 | False | -1.000 |
| linear q=0 rain=1 track=0.5 | 10000 | False | -1.000 |
| linear q=0 rain=1 track=1.0 | 10000 | False | -1.000 |
| linear q=1 rain=0 track=0.0 | 10000 | False | -1.000 |
| linear q=1 rain=0 track=0.5 | 10000 | False | -1.000 |
| linear q=1 rain=0 track=1.0 | 10000 | False | -1.000 |
| linear q=1 rain=1 track=0.0 | 10000 | False | -1.000 |
| linear q=1 rain=1 track=0.5 | 10000 | False | -1.000 |
| linear q=1 rain=1 track=1.0 | 10000 | False | -1.000 |

| Cut | Model+mode | Race MAE | SE | Pooled MAE | Laps | Races |
|---|---|---|---|---|---|---|
| 0.25 | avg_slope / in | 0.860 | 0.130 | 0.818 | 21376 | 35.000 |
| 0.25 | avg_slope / pre | 0.995 | 0.143 | 0.980 | 21376 | 35.000 |
| 0.25 | flat / in | 0.808 | 0.122 | 0.730 | 21376 | 35.000 |
| 0.25 | flat / pre | 0.954 | 0.167 | 0.911 | 21376 | 35.000 |
| 0.25 | fuel_only / in | 0.905 | 0.131 | 0.865 | 21376 | 35.000 |
| 0.25 | fuel_only / pre | 1.032 | 0.124 | 1.008 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=0 track=0.0 / in | 0.830 | 0.137 | 0.769 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=0 track=0.0 / pre | 0.982 | 0.183 | 0.939 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=0 track=0.5 / in | 0.797 | 0.123 | 0.715 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=0 track=0.5 / pre | 0.932 | 0.169 | 0.884 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=0 track=1.0 / in | 0.806 | 0.123 | 0.724 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=0 track=1.0 / pre | 0.921 | 0.157 | 0.867 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=1 track=0.0 / in | 0.830 | 0.136 | 0.771 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=1 track=0.0 / pre | 0.966 | 0.175 | 0.923 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=1 track=0.5 / in | 0.786 | 0.121 | 0.707 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=1 track=0.5 / pre | 0.910 | 0.164 | 0.866 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=1 track=1.0 / in | 0.792 | 0.120 | 0.714 | 21376 | 35.000 |
| 0.25 | linear q=0 rain=1 track=1.0 / pre | 0.898 | 0.153 | 0.849 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=0 track=0.0 / in | 0.806 | 0.127 | 0.725 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=0 track=0.0 / pre | 0.949 | 0.173 | 0.901 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=0 track=0.5 / in | 0.801 | 0.126 | 0.721 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=0 track=0.5 / pre | 0.923 | 0.165 | 0.870 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=0 track=1.0 / in | 0.817 | 0.126 | 0.737 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=0 track=1.0 / pre | 0.923 | 0.157 | 0.864 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=1 track=0.0 / in | 0.801 | 0.124 | 0.723 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=1 track=0.0 / pre | 0.931 | 0.166 | 0.883 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=1 track=0.5 / in | 0.791 | 0.124 | 0.715 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=1 track=0.5 / pre | 0.899 | 0.160 | 0.849 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=1 track=1.0 / in | 0.807 | 0.124 | 0.730 | 21376 | 35.000 |
| 0.25 | linear q=1 rain=1 track=1.0 / pre | 0.900 | 0.153 | 0.846 | 21376 | 35.000 |
| 0.5 | avg_slope / in | 0.728 | 0.111 | 0.668 | 14524 | 35.000 |
| 0.5 | avg_slope / pre | 1.006 | 0.144 | 1.000 | 14524 | 35.000 |
| 0.5 | flat / in | 0.766 | 0.123 | 0.704 | 14524 | 35.000 |
| 0.5 | flat / pre | 0.958 | 0.172 | 0.920 | 14524 | 35.000 |
| 0.5 | fuel_only / in | 0.729 | 0.108 | 0.669 | 14524 | 35.000 |
| 0.5 | fuel_only / pre | 1.046 | 0.123 | 1.033 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=0 track=0.0 / in | 0.748 | 0.124 | 0.683 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=0 track=0.0 / pre | 0.987 | 0.189 | 0.946 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=0 track=0.5 / in | 0.756 | 0.124 | 0.692 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=0 track=0.5 / pre | 0.926 | 0.173 | 0.882 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=0 track=1.0 / in | 0.756 | 0.123 | 0.692 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=0 track=1.0 / pre | 0.912 | 0.158 | 0.866 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=1 track=0.0 / in | 0.743 | 0.122 | 0.678 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=1 track=0.0 / pre | 0.968 | 0.181 | 0.927 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=1 track=0.5 / in | 0.750 | 0.122 | 0.686 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=1 track=0.5 / pre | 0.908 | 0.167 | 0.868 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=1 track=1.0 / in | 0.753 | 0.121 | 0.687 | 14524 | 35.000 |
| 0.5 | linear q=0 rain=1 track=1.0 / pre | 0.897 | 0.154 | 0.855 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=0 track=0.0 / in | 0.754 | 0.125 | 0.689 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=0 track=0.0 / pre | 0.943 | 0.174 | 0.898 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=0 track=0.5 / in | 0.747 | 0.125 | 0.683 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=0 track=0.5 / pre | 0.910 | 0.164 | 0.860 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=0 track=1.0 / in | 0.753 | 0.124 | 0.687 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=0 track=1.0 / pre | 0.909 | 0.154 | 0.855 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=1 track=0.0 / in | 0.747 | 0.122 | 0.682 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=1 track=0.0 / pre | 0.923 | 0.166 | 0.878 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=1 track=0.5 / in | 0.743 | 0.122 | 0.677 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=1 track=0.5 / pre | 0.890 | 0.159 | 0.844 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=1 track=1.0 / in | 0.751 | 0.122 | 0.684 | 14524 | 35.000 |
| 0.5 | linear q=1 rain=1 track=1.0 / pre | 0.895 | 0.151 | 0.845 | 14524 | 35.000 |

Paired against flat / pre at the same cut:

| Cut | Model | vs flat / pre | SE | Races better | Races |
|---|---|---|---|---|---|
| 0.25 | avg_slope / in | -0.094 | 0.059 | 18 | 35 |
| 0.25 | avg_slope / pre | 0.041 | 0.053 | 15 | 35 |
| 0.25 | flat / in | -0.146 | 0.094 | 24 | 35 |
| 0.25 | flat / pre | 0.000 | 0.000 | 0 | 35 |
| 0.25 | fuel_only / in | -0.049 | 0.059 | 14 | 35 |
| 0.25 | fuel_only / pre | 0.078 | 0.076 | 12 | 35 |
| 0.25 | linear q=0 rain=0 track=0.0 / in | -0.124 | 0.058 | 23 | 35 |
| 0.25 | linear q=0 rain=0 track=0.0 / pre | 0.028 | 0.024 | 18 | 35 |
| 0.25 | linear q=0 rain=0 track=0.5 / in | -0.157 | 0.096 | 22 | 35 |
| 0.25 | linear q=0 rain=0 track=0.5 / pre | -0.022 | 0.022 | 18 | 35 |
| 0.25 | linear q=0 rain=0 track=1.0 / in | -0.148 | 0.100 | 20 | 35 |
| 0.25 | linear q=0 rain=0 track=1.0 / pre | -0.033 | 0.041 | 19 | 35 |
| 0.25 | linear q=0 rain=1 track=0.0 / in | -0.124 | 0.058 | 22 | 35 |
| 0.25 | linear q=0 rain=1 track=0.0 / pre | 0.012 | 0.024 | 17 | 35 |
| 0.25 | linear q=0 rain=1 track=0.5 / in | -0.168 | 0.097 | 22 | 35 |
| 0.25 | linear q=0 rain=1 track=0.5 / pre | -0.044 | 0.023 | 20 | 35 |
| 0.25 | linear q=0 rain=1 track=1.0 / in | -0.162 | 0.099 | 19 | 35 |
| 0.25 | linear q=0 rain=1 track=1.0 / pre | -0.056 | 0.037 | 19 | 35 |
| 0.25 | linear q=1 rain=0 track=0.0 / in | -0.148 | 0.091 | 24 | 35 |
| 0.25 | linear q=1 rain=0 track=0.0 / pre | -0.005 | 0.015 | 16 | 35 |
| 0.25 | linear q=1 rain=0 track=0.5 / in | -0.153 | 0.091 | 23 | 35 |
| 0.25 | linear q=1 rain=0 track=0.5 / pre | -0.031 | 0.023 | 18 | 35 |
| 0.25 | linear q=1 rain=0 track=1.0 / in | -0.137 | 0.092 | 21 | 35 |
| 0.25 | linear q=1 rain=0 track=1.0 / pre | -0.031 | 0.041 | 18 | 35 |
| 0.25 | linear q=1 rain=1 track=0.0 / in | -0.153 | 0.092 | 22 | 35 |
| 0.25 | linear q=1 rain=1 track=0.0 / pre | -0.023 | 0.019 | 19 | 35 |
| 0.25 | linear q=1 rain=1 track=0.5 / in | -0.163 | 0.091 | 22 | 35 |
| 0.25 | linear q=1 rain=1 track=0.5 / pre | -0.055 | 0.026 | 21 | 35 |
| 0.25 | linear q=1 rain=1 track=1.0 / in | -0.147 | 0.091 | 20 | 35 |
| 0.25 | linear q=1 rain=1 track=1.0 / pre | -0.054 | 0.037 | 20 | 35 |
| 0.5 | avg_slope / in | -0.230 | 0.110 | 26 | 35 |
| 0.5 | avg_slope / pre | 0.048 | 0.060 | 16 | 35 |
| 0.5 | flat / in | -0.191 | 0.097 | 25 | 35 |
| 0.5 | flat / pre | 0.000 | 0.000 | 0 | 35 |
| 0.5 | fuel_only / in | -0.228 | 0.112 | 25 | 35 |
| 0.5 | fuel_only / pre | 0.088 | 0.087 | 12 | 35 |
| 0.5 | linear q=0 rain=0 track=0.0 / in | -0.210 | 0.108 | 25 | 35 |
| 0.5 | linear q=0 rain=0 track=0.0 / pre | 0.029 | 0.028 | 16 | 35 |
| 0.5 | linear q=0 rain=0 track=0.5 / in | -0.202 | 0.099 | 25 | 35 |
| 0.5 | linear q=0 rain=0 track=0.5 / pre | -0.032 | 0.024 | 18 | 35 |
| 0.5 | linear q=0 rain=0 track=1.0 / in | -0.201 | 0.103 | 25 | 35 |
| 0.5 | linear q=0 rain=0 track=1.0 / pre | -0.046 | 0.045 | 18 | 35 |
| 0.5 | linear q=0 rain=1 track=0.0 / in | -0.215 | 0.108 | 25 | 35 |
| 0.5 | linear q=0 rain=1 track=0.0 / pre | 0.010 | 0.029 | 17 | 35 |
| 0.5 | linear q=0 rain=1 track=0.5 / in | -0.207 | 0.100 | 24 | 35 |
| 0.5 | linear q=0 rain=1 track=0.5 / pre | -0.049 | 0.028 | 21 | 35 |
| 0.5 | linear q=0 rain=1 track=1.0 / in | -0.205 | 0.104 | 24 | 35 |
| 0.5 | linear q=0 rain=1 track=1.0 / pre | -0.061 | 0.046 | 19 | 35 |
| 0.5 | linear q=1 rain=0 track=0.0 / in | -0.204 | 0.105 | 27 | 35 |
| 0.5 | linear q=1 rain=0 track=0.0 / pre | -0.015 | 0.017 | 15 | 35 |
| 0.5 | linear q=1 rain=0 track=0.5 / in | -0.210 | 0.107 | 26 | 35 |
| 0.5 | linear q=1 rain=0 track=0.5 / pre | -0.048 | 0.029 | 17 | 35 |
| 0.5 | linear q=1 rain=0 track=1.0 / in | -0.205 | 0.109 | 25 | 35 |
| 0.5 | linear q=1 rain=0 track=1.0 / pre | -0.049 | 0.047 | 16 | 35 |
| 0.5 | linear q=1 rain=1 track=0.0 / in | -0.210 | 0.106 | 25 | 35 |
| 0.5 | linear q=1 rain=1 track=0.0 / pre | -0.035 | 0.025 | 18 | 35 |
| 0.5 | linear q=1 rain=1 track=0.5 / in | -0.215 | 0.108 | 25 | 35 |
| 0.5 | linear q=1 rain=1 track=0.5 / pre | -0.067 | 0.034 | 20 | 35 |
| 0.5 | linear q=1 rain=1 track=1.0 / in | -0.207 | 0.110 | 23 | 35 |
| 0.5 | linear q=1 rain=1 track=1.0 / pre | -0.063 | 0.050 | 19 | 35 |

## Stop step error, pre-race, all stops

Actual step fuel-corrected at 3s per race; predicted steps are fuel-free. In step tables, Laps counts stops.

| Model | Race MAE | SE | Pooled MAE | Laps | Races |
|---|---|---|---|---|---|
| linear q=1 rain=1 track=0.5 | 0.660 | 0.060 | 0.610 | 889 | 33.000 |
| linear q=1 rain=1 track=1.0 | 0.664 | 0.061 | 0.602 | 889 | 33.000 |
| linear q=0 rain=1 track=1.0 | 0.675 | 0.058 | 0.620 | 889 | 33.000 |
| linear q=0 rain=1 track=0.5 | 0.684 | 0.059 | 0.638 | 889 | 33.000 |
| linear q=1 rain=0 track=0.5 | 0.685 | 0.061 | 0.616 | 889 | 33.000 |
| linear q=1 rain=0 track=1.0 | 0.688 | 0.066 | 0.609 | 889 | 33.000 |
| linear q=0 rain=0 track=1.0 | 0.698 | 0.064 | 0.626 | 889 | 33.000 |
| linear q=0 rain=0 track=0.5 | 0.706 | 0.060 | 0.643 | 889 | 33.000 |
| linear q=1 rain=1 track=0.0 | 0.710 | 0.062 | 0.652 | 889 | 33.000 |
| linear q=1 rain=0 track=0.0 | 0.718 | 0.062 | 0.652 | 889 | 33.000 |
| linear q=0 rain=1 track=0.0 | 0.752 | 0.066 | 0.697 | 889 | 33.000 |
| linear q=0 rain=0 track=0.0 | 0.759 | 0.067 | 0.694 | 889 | 33.000 |
| avg_slope | 0.970 | 0.065 | 0.993 | 889 | 33.000 |
| fuel_only | 1.118 | 0.071 | 1.130 | 889 | 33.000 |
| flat | 1.118 | 0.071 | 1.130 | 889 | 33.000 |

| Model | vs flat | SE | Races better | Races |
|---|---|---|---|---|
| linear q=1 rain=1 track=0.5 | -0.458 | 0.058 | 30 | 33 |
| linear q=1 rain=1 track=1.0 | -0.454 | 0.061 | 29 | 33 |
| linear q=0 rain=1 track=1.0 | -0.443 | 0.057 | 30 | 33 |
| linear q=0 rain=1 track=0.5 | -0.435 | 0.053 | 31 | 33 |
| linear q=1 rain=0 track=0.5 | -0.433 | 0.066 | 29 | 33 |
| linear q=1 rain=0 track=1.0 | -0.430 | 0.072 | 29 | 33 |
| linear q=0 rain=0 track=1.0 | -0.421 | 0.068 | 30 | 33 |
| linear q=0 rain=0 track=0.5 | -0.412 | 0.060 | 29 | 33 |
| linear q=1 rain=1 track=0.0 | -0.408 | 0.060 | 28 | 33 |
| linear q=1 rain=0 track=0.0 | -0.401 | 0.063 | 28 | 33 |
| linear q=0 rain=1 track=0.0 | -0.366 | 0.055 | 29 | 33 |
| linear q=0 rain=0 track=0.0 | -0.360 | 0.059 | 28 | 33 |
| avg_slope | -0.148 | 0.023 | 31 | 33 |
| fuel_only | 0.000 | 0.000 | 0 | 33 |
| flat | 0.000 | 0.000 | 0 | 33 |

By compound change (stops pooled):

| Compound | Model | Race MAE | SE | Pooled MAE | Laps | Races |
|---|---|---|---|---|---|---|
| HARD>HARD | avg_slope | 1.019 | 0.124 | 1.058 | 142 | 17.000 |
| HARD>HARD | flat | 1.217 | 0.128 | 1.263 | 142 | 17.000 |
| HARD>HARD | linear q=0 rain=0 track=1.0 | 0.513 | 0.045 | 0.530 | 142 | 17.000 |
| HARD>HARD | linear q=1 rain=0 track=1.0 | 0.490 | 0.047 | 0.516 | 142 | 17.000 |
| HARD>MEDIUM | avg_slope | 1.201 | 0.141 | 1.130 | 128 | 26.000 |
| HARD>MEDIUM | flat | 1.415 | 0.173 | 1.299 | 128 | 26.000 |
| HARD>MEDIUM | linear q=0 rain=0 track=1.0 | 0.745 | 0.135 | 0.620 | 128 | 26.000 |
| HARD>MEDIUM | linear q=1 rain=0 track=1.0 | 0.740 | 0.137 | 0.616 | 128 | 26.000 |
| HARD>SOFT | avg_slope | 1.413 | 0.220 | 1.288 | 35.000 | 14.000 |
| HARD>SOFT | flat | 1.615 | 0.238 | 1.443 | 35.000 | 14.000 |
| HARD>SOFT | linear q=0 rain=0 track=1.0 | 0.875 | 0.168 | 0.714 | 35.000 | 14.000 |
| HARD>SOFT | linear q=1 rain=0 track=1.0 | 0.847 | 0.171 | 0.695 | 35.000 | 14.000 |
| MEDIUM>HARD | avg_slope | 0.836 | 0.082 | 0.842 | 335 | 29.000 |
| MEDIUM>HARD | flat | 0.958 | 0.097 | 0.950 | 335 | 29.000 |
| MEDIUM>HARD | linear q=0 rain=0 track=1.0 | 0.668 | 0.084 | 0.590 | 335 | 29.000 |
| MEDIUM>HARD | linear q=1 rain=0 track=1.0 | 0.668 | 0.090 | 0.571 | 335 | 29.000 |
| MEDIUM>MEDIUM | avg_slope | 0.949 | 0.103 | 0.856 | 51 | 12.000 |
| MEDIUM>MEDIUM | flat | 1.089 | 0.099 | 0.964 | 51 | 12.000 |
| MEDIUM>MEDIUM | linear q=0 rain=0 track=1.0 | 0.551 | 0.101 | 0.586 | 51 | 12.000 |
| MEDIUM>MEDIUM | linear q=1 rain=0 track=1.0 | 0.534 | 0.093 | 0.580 | 51 | 12.000 |
| MEDIUM>SOFT | avg_slope | 1.104 | 0.144 | 1.129 | 41.000 | 9.000 |
| MEDIUM>SOFT | flat | 1.282 | 0.121 | 1.312 | 41.000 | 9.000 |
| MEDIUM>SOFT | linear q=0 rain=0 track=1.0 | 0.635 | 0.120 | 0.650 | 41.000 | 9.000 |
| MEDIUM>SOFT | linear q=1 rain=0 track=1.0 | 0.606 | 0.100 | 0.632 | 41.000 | 9.000 |
| SOFT>HARD | avg_slope | 1.062 | 0.123 | 1.174 | 66 | 17.000 |
| SOFT>HARD | flat | 1.124 | 0.131 | 1.274 | 66 | 17.000 |
| SOFT>HARD | linear q=0 rain=0 track=1.0 | 0.871 | 0.177 | 0.751 | 66 | 17.000 |
| SOFT>HARD | linear q=1 rain=0 track=1.0 | 0.820 | 0.171 | 0.706 | 66 | 17.000 |
| SOFT>MEDIUM | avg_slope | 0.864 | 0.122 | 1.077 | 67 | 13.000 |
| SOFT>MEDIUM | flat | 0.997 | 0.113 | 1.189 | 67 | 13.000 |
| SOFT>MEDIUM | linear q=0 rain=0 track=1.0 | 0.840 | 0.159 | 0.813 | 67 | 13.000 |
| SOFT>MEDIUM | linear q=1 rain=0 track=1.0 | 0.796 | 0.148 | 0.789 | 67 | 13.000 |
| SOFT>SOFT | avg_slope | 0.862 | 0.198 | 0.868 | 24.000 | 5.000 |
| SOFT>SOFT | flat | 0.971 | 0.200 | 0.987 | 24.000 | 5.000 |
| SOFT>SOFT | linear q=0 rain=0 track=1.0 | 0.803 | 0.057 | 0.799 | 24.000 | 5.000 |
| SOFT>SOFT | linear q=1 rain=0 track=1.0 | 0.788 | 0.054 | 0.784 | 24.000 | 5.000 |

## Absolute lap time from the cut lap on

Conditional on the actual stops and compounds after the cut.

Settings picked:

| Model | Shrink | SameLap | PriorLaps |
|---|---|---|---|
| linear q=0 rain=0 track=0.0 | 10000 | False | 0.000 |
| linear q=0 rain=0 track=0.5 | 10000 | False | 0.000 |
| linear q=0 rain=0 track=1.0 | 10000 | False | 0.000 |
| linear q=0 rain=1 track=0.0 | 10000 | False | 0.000 |
| linear q=0 rain=1 track=0.5 | 10000 | False | 0.000 |
| linear q=0 rain=1 track=1.0 | 10000 | False | 0.000 |
| linear q=1 rain=0 track=0.0 | 10000 | False | 0.000 |
| linear q=1 rain=0 track=0.5 | 10000 | False | 0.000 |
| linear q=1 rain=0 track=1.0 | 10000 | False | 0.000 |
| linear q=1 rain=1 track=0.0 | 10000 | False | 0.000 |
| linear q=1 rain=1 track=0.5 | 10000 | False | 0.000 |
| linear q=1 rain=1 track=1.0 | 10000 | False | 0.000 |
| naive | -1.000 | -1 | -1.000 |
| naive_fuel | -1.000 | -1 | -1.000 |

| Cut | Model | Race MAE | SE | Pooled MAE | Laps | Races |
|---|---|---|---|---|---|---|
| 0.25 | linear q=0 rain=0 track=0.0 | 0.703 | 0.070 | 0.672 | 23677 | 34.000 |
| 0.25 | linear q=0 rain=0 track=0.5 | 0.707 | 0.071 | 0.679 | 23677 | 34.000 |
| 0.25 | linear q=0 rain=0 track=1.0 | 0.734 | 0.073 | 0.708 | 23677 | 34.000 |
| 0.25 | linear q=0 rain=1 track=0.0 | 0.712 | 0.069 | 0.685 | 23677 | 34.000 |
| 0.25 | linear q=0 rain=1 track=0.5 | 0.715 | 0.071 | 0.691 | 23677 | 34.000 |
| 0.25 | linear q=0 rain=1 track=1.0 | 0.742 | 0.073 | 0.719 | 23677 | 34.000 |
| 0.25 | linear q=1 rain=0 track=0.0 | 0.718 | 0.076 | 0.694 | 23677 | 34.000 |
| 0.25 | linear q=1 rain=0 track=0.5 | 0.728 | 0.078 | 0.706 | 23677 | 34.000 |
| 0.25 | linear q=1 rain=0 track=1.0 | 0.752 | 0.080 | 0.731 | 23677 | 34.000 |
| 0.25 | linear q=1 rain=1 track=0.0 | 0.729 | 0.076 | 0.710 | 23677 | 34.000 |
| 0.25 | linear q=1 rain=1 track=0.5 | 0.737 | 0.078 | 0.719 | 23677 | 34.000 |
| 0.25 | linear q=1 rain=1 track=1.0 | 0.762 | 0.081 | 0.744 | 23677 | 34.000 |
| 0.25 | naive | 1.450 | 0.081 | 1.411 | 23677 | 34.000 |
| 0.25 | naive_fuel | 0.771 | 0.045 | 0.760 | 23677 | 34.000 |
| 0.5 | linear q=0 rain=0 track=0.0 | 0.596 | 0.035 | 0.584 | 15784 | 34.000 |
| 0.5 | linear q=0 rain=0 track=0.5 | 0.594 | 0.037 | 0.583 | 15784 | 34.000 |
| 0.5 | linear q=0 rain=0 track=1.0 | 0.602 | 0.040 | 0.590 | 15784 | 34.000 |
| 0.5 | linear q=0 rain=1 track=0.0 | 0.602 | 0.035 | 0.591 | 15784 | 34.000 |
| 0.5 | linear q=0 rain=1 track=0.5 | 0.601 | 0.037 | 0.590 | 15784 | 34.000 |
| 0.5 | linear q=0 rain=1 track=1.0 | 0.610 | 0.039 | 0.599 | 15784 | 34.000 |
| 0.5 | linear q=1 rain=0 track=0.0 | 0.609 | 0.046 | 0.603 | 15784 | 34.000 |
| 0.5 | linear q=1 rain=0 track=0.5 | 0.611 | 0.048 | 0.606 | 15784 | 34.000 |
| 0.5 | linear q=1 rain=0 track=1.0 | 0.620 | 0.050 | 0.615 | 15784 | 34.000 |
| 0.5 | linear q=1 rain=1 track=0.0 | 0.618 | 0.047 | 0.612 | 15784 | 34.000 |
| 0.5 | linear q=1 rain=1 track=0.5 | 0.621 | 0.048 | 0.616 | 15784 | 34.000 |
| 0.5 | linear q=1 rain=1 track=1.0 | 0.631 | 0.050 | 0.625 | 15784 | 34.000 |
| 0.5 | naive | 1.125 | 0.059 | 1.083 | 15784 | 34.000 |
| 0.5 | naive_fuel | 0.701 | 0.033 | 0.699 | 15784 | 34.000 |

Paired against the naive baseline with a fixed fuel trend:

| Cut | Model | vs naive_fuel | SE | Races better | Races |
|---|---|---|---|---|---|
| 0.25 | linear q=0 rain=0 track=0.0 | -0.068 | 0.051 | 23 | 34 |
| 0.25 | linear q=0 rain=0 track=0.5 | -0.063 | 0.052 | 24 | 34 |
| 0.25 | linear q=0 rain=0 track=1.0 | -0.037 | 0.056 | 23 | 34 |
| 0.25 | linear q=0 rain=1 track=0.0 | -0.059 | 0.049 | 22 | 34 |
| 0.25 | linear q=0 rain=1 track=0.5 | -0.056 | 0.051 | 23 | 34 |
| 0.25 | linear q=0 rain=1 track=1.0 | -0.029 | 0.055 | 23 | 34 |
| 0.25 | linear q=1 rain=0 track=0.0 | -0.053 | 0.056 | 25 | 34 |
| 0.25 | linear q=1 rain=0 track=0.5 | -0.043 | 0.058 | 24 | 34 |
| 0.25 | linear q=1 rain=0 track=1.0 | -0.019 | 0.062 | 23 | 34 |
| 0.25 | linear q=1 rain=1 track=0.0 | -0.042 | 0.056 | 23 | 34 |
| 0.25 | linear q=1 rain=1 track=0.5 | -0.034 | 0.059 | 21 | 34 |
| 0.25 | linear q=1 rain=1 track=1.0 | -0.008 | 0.063 | 22 | 34 |
| 0.25 | naive | 0.679 | 0.067 | 2 | 34 |
| 0.25 | naive_fuel | 0.000 | 0.000 | 0 | 34 |
| 0.5 | linear q=0 rain=0 track=0.0 | -0.105 | 0.034 | 23 | 34 |
| 0.5 | linear q=0 rain=0 track=0.5 | -0.107 | 0.035 | 24 | 34 |
| 0.5 | linear q=0 rain=0 track=1.0 | -0.100 | 0.038 | 23 | 34 |
| 0.5 | linear q=0 rain=1 track=0.0 | -0.099 | 0.034 | 24 | 34 |
| 0.5 | linear q=0 rain=1 track=0.5 | -0.100 | 0.036 | 24 | 34 |
| 0.5 | linear q=0 rain=1 track=1.0 | -0.091 | 0.038 | 24 | 34 |
| 0.5 | linear q=1 rain=0 track=0.0 | -0.092 | 0.040 | 25 | 34 |
| 0.5 | linear q=1 rain=0 track=0.5 | -0.090 | 0.042 | 25 | 34 |
| 0.5 | linear q=1 rain=0 track=1.0 | -0.081 | 0.044 | 24 | 34 |
| 0.5 | linear q=1 rain=1 track=0.0 | -0.083 | 0.040 | 22 | 34 |
| 0.5 | linear q=1 rain=1 track=0.5 | -0.080 | 0.043 | 22 | 34 |
| 0.5 | linear q=1 rain=1 track=1.0 | -0.070 | 0.045 | 22 | 34 |
| 0.5 | naive | 0.423 | 0.056 | 6 | 34 |
| 0.5 | naive_fuel | 0.000 | 0.000 | 0 | 34 |

## Breakdowns (degradation, in-race, cuts pooled): linear q=1 rain=1 track=0.5 vs baselines

Known vs new track:

| Track | Model | Race MAE | SE | Pooled MAE | Laps | Races |
|---|---|---|---|---|---|---|
| known | avg_slope | 0.766 | 0.077 | 0.793 | 23083 | 22.000 |
| known | flat | 0.720 | 0.055 | 0.712 | 23083 | 22.000 |
| known | fuel_only | 0.795 | 0.081 | 0.826 | 23083 | 22.000 |
| known | linear q=1 rain=1 track=0.5 | 0.693 | 0.051 | 0.690 | 23083 | 22.000 |
| new | avg_slope | 0.841 | 0.192 | 0.693 | 12817 | 13.000 |
| new | flat | 0.901 | 0.213 | 0.731 | 12817 | 13.000 |
| new | fuel_only | 0.854 | 0.185 | 0.713 | 12817 | 13.000 |
| new | linear q=1 rain=1 track=0.5 | 0.892 | 0.217 | 0.717 | 12817 | 13.000 |

Wet-tyre races: all 35 vs trained and scored without the 4 (31), and the all-35 models scored on the 31 only:

| level_0 | Model | Race MAE | SE | Pooled MAE | Laps | Races |
|---|---|---|---|---|---|---|
| all35 | avg_slope | 0.794 | 0.085 | 0.757 | 35900 | 35.000 |
| all35 | flat | 0.787 | 0.086 | 0.719 | 35900 | 35.000 |
| all35 | fuel_only | 0.817 | 0.085 | 0.786 | 35900 | 35.000 |
| all35 | linear q=1 rain=1 track=0.5 | 0.767 | 0.087 | 0.700 | 35900 | 35.000 |
| all35 on 31 | avg_slope | 0.649 | 0.051 | 0.680 | 33419 | 31.000 |
| all35 on 31 | flat | 0.641 | 0.036 | 0.642 | 33419 | 31.000 |
| all35 on 31 | fuel_only | 0.677 | 0.055 | 0.710 | 33419 | 31.000 |
| all35 on 31 | linear q=1 rain=1 track=0.5 | 0.618 | 0.033 | 0.622 | 33419 | 31.000 |
| dry31 | avg_slope | 0.645 | 0.050 | 0.674 | 33419 | 31.000 |
| dry31 | flat | 0.641 | 0.036 | 0.642 | 33419 | 31.000 |
| dry31 | fuel_only | 0.677 | 0.055 | 0.710 | 33419 | 31.000 |
| dry31 | linear q=1 rain=1 track=0.5 | 0.617 | 0.033 | 0.620 | 33419 | 31.000 |

By compound:

| Compound | Model | Race MAE | SE | Pooled MAE | Laps | Races |
|---|---|---|---|---|---|---|
| HARD | avg_slope | 0.813 | 0.106 | 0.719 | 22725 | 34.000 |
| HARD | flat | 0.805 | 0.107 | 0.688 | 22725 | 34.000 |
| HARD | fuel_only | 0.837 | 0.106 | 0.750 | 22725 | 34.000 |
| HARD | linear q=1 rain=1 track=0.5 | 0.783 | 0.108 | 0.663 | 22725 | 34.000 |
| MEDIUM | avg_slope | 0.798 | 0.077 | 0.824 | 9686 | 34.000 |
| MEDIUM | flat | 0.786 | 0.086 | 0.799 | 9686 | 34.000 |
| MEDIUM | fuel_only | 0.817 | 0.077 | 0.844 | 9686 | 34.000 |
| MEDIUM | linear q=1 rain=1 track=0.5 | 0.758 | 0.084 | 0.778 | 9686 | 34.000 |
| SOFT | avg_slope | 0.816 | 0.094 | 0.820 | 3489 | 23.000 |
| SOFT | flat | 0.739 | 0.076 | 0.701 | 3489 | 23.000 |
| SOFT | fuel_only | 0.847 | 0.095 | 0.857 | 3489 | 23.000 |
| SOFT | linear q=1 rain=1 track=0.5 | 0.733 | 0.073 | 0.722 | 3489 | 23.000 |

Rain-reported ablation (training laps only; scoring never includes them):

| Model | vs linear q=1 rain=0 track=1.0 | SE | Races better | Races |
|---|---|---|---|---|
| linear q=1 rain=0 track=1.0 | 0.000 | 0.000 | 0 | 35 |
| linear q=1 rain=1 track=1.0 | -0.006 | 0.004 | 19 | 35 |

## Linear model wear curves (all 35 races, quadratic)

Compound offset + wear vs C3 at age 0, in seconds. * = beyond the 95th percentile of observed age for that C-number.

| index | age 1 | age 5 | age 10 | age 15 | age 20 | age 25 | age 30 | age 40 | laps | age p95 |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | +0.10 | +0.43 | +0.79 | +1.09 | +1.34 | +1.53 | +1.67 | +1.78* | 4130 | 32 |
| C2 | +0.15 | +0.46 | +0.81 | +1.13 | +1.43 | +1.69 | +1.92 | +2.29* | 6413 | 34 |
| C3 | +0.08 | +0.39 | +0.75 | +1.08 | +1.39 | +1.67 | +1.93 | +2.36* | 14208 | 37 |
| C4 | +0.03 | +0.34 | +0.71 | +1.04 | +1.34 | +1.60 | +1.83 | +2.19* | 6344 | 32 |
| C5 | +0.37 | +0.39 | +0.62 | +1.06 | +1.71 | +2.59* | +3.69* | +6.54* | 191 | 22 |

Fuel + track evolution over a full race: 3.75s. Race slope SD: 0.030 s/lap.

