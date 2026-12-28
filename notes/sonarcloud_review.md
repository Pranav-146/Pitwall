# SonarCloud review

The 43 open findings on SonarCloud on 2026-12-28, for commit `9316679`. Line numbers are from that commit.

- **3 fixed in code:** S930 in `scripts/audit_races.py:54` and `scripts/report_flags.py:80` (one `pd.set_option` call per option), and
  S3699 in `scripts/phase1_report.py:199` (`main()` without `sys.exit`).
- **40 left as they are**, listed below with a suggested status. 18 are in frozen files, which can't be edited.
- **None is a real bug.** No suppressions or exclusions were added, and the quality gate's settings are unchanged.
- **Marked on SonarCloud on 2026-12-28:** Pranav marked all 43 open findings as Accepted, in one bulk change. That includes:
  - the 8 suggested below as "False positive". Those reasons still stand, and the suggested statuses are kept as they were;
  - the 3 fixed in code, which now show as Fixed, after the scan of commit `2e3b802`.
- **6 more came from that scan**, all in the new workflow file. Pranav marked them as Accepted too: see the last section.

| Rule | Findings | Suggested |
|---|---|---|
| S5135, pickle loading | 29 | Accepted |
| S5644, item access | 4 | False positive |
| S1244, float comparison | 7 | 4 False positive, 3 Accepted |

"Frozen" means the file is listed under "code" in `reference/holdout_2025_frozen.json`.

## S5135: pickle loading (29)

Loading a pickle can run code, so it's only safe with files you trust. The same reason covers all 29:
- the files are written by this project's own scripts, to `data/processed/`;
- `data/` is gitignored, and no pickle is in the repo;
- the dashboard never loads one. It reads the seven CSV files in `app/data/`.

**Don't load a pickle that someone sends you.** The last column says which file each line loads.

| File | Line | Frozen | Suggested status | Reason |
|---|---|---|---|---|
| `scripts/build_app_data.py` | 190 | no | Accepted | Recheck 1 runs, written by `phase2_stage_c.py`. |
| `scripts/build_app_data.py` | 259 | no | Accepted | Undercut check, written by `phase2_stage_c.py`. |
| `scripts/build_app_data.py` | 322 | no | Accepted | Undercut check, written by `phase2_stage_c.py`. |
| `scripts/phase2_forecast_step1.py` | 158 | no | Accepted | Forecast step 1 results, written by this script. |
| `scripts/phase2_holdout.py` | 290 | yes | Accepted | The frozen 2025 bundle, written by this script. |
| `scripts/phase2_holdout.py` | 319 | yes | Accepted | The frozen 2025 bundle, written by this script. |
| `scripts/phase2_stage_b.py` | 71 | yes | Accepted | Fold fits, written by this script. |
| `scripts/phase2_stage_b.py` | 693 | yes | Accepted | Component checks, written by this script. |
| `scripts/phase2_stage_b.py` | 760 | yes | Accepted | Component checks, written by this script. |
| `scripts/phase2_stage_b.py` | 761 | yes | Accepted | Fix checks, written by this script. |
| `scripts/phase2_stage_b.py` | 763 | yes | Accepted | Our own first stage B run, kept under a new name. |
| `scripts/phase2_stage_b.py` | 765 | yes | Accepted | Fix run, written by this script. |
| `scripts/phase2_stage_b.py` | 783 | yes | Accepted | Component checks, written by this script. |
| `scripts/phase2_stage_b.py` | 837 | yes | Accepted | Component checks, written by this script. |
| `scripts/phase2_stage_b.py` | 839 | yes | Accepted | Stage B run, written by this script. |
| `scripts/phase2_stage_c.py` | 187 | no | Accepted | Recheck 1 runs, written by this script. |
| `scripts/phase2_stage_c.py` | 191 | no | Accepted | Recheck 2 runs, written by this script. |
| `scripts/phase2_stage_c.py` | 200 | no | Accepted | One named step's results, written by this script. |
| `scripts/phase2_stage_c.py` | 400 | no | Accepted | Stop comparisons, written by this script. |
| `scripts/phase2_stage_c.py` | 425 | no | Accepted | Stop comparisons, written by this script. |
| `scripts/phase2_stage_c.py` | 426 | no | Accepted | Undercut check, written by this script. |
| `scripts/phase2_stage_c.py` | 446 | no | Accepted | Example stops, written by this script. |
| `scripts/phase2_stage_c.py` | 447 | no | Accepted | Undercut check, written by this script. |
| `scripts/phase2_stage_c.py` | 489 | no | Accepted | Recheck 1 runs, written by this script. |
| `scripts/phase2_stage_c.py` | 497 | no | Accepted | Recheck 2 runs, written by this script. |
| `scripts/phase2_stage_c.py` | 504 | no | Accepted | Undercut check, written by this script. |
| `scripts/phase2_stage_c.py` | 526 | no | Accepted | Stop comparisons, written by this script. |
| `scripts/phase2_stage_c.py` | 531 | no | Accepted | Example stops, written by this script. |
| `scripts/phase2_stage_c.py` | 532 | no | Accepted | Filtered example stops, written by this script. |

## S5644: item access (4)

Four findings on the same line, one for each `per[...]`.

| File | Line | Frozen | Suggested status | Reason |
|---|---|---|---|---|
| `src/pitwall/holdout.py` | 218 | yes | False positive | `per` is a pandas DataFrame (`groupby("r").mean()`), so `per["Sim"]` works. |
| `src/pitwall/holdout.py` | 218 | yes | False positive | `per` is a pandas DataFrame (`groupby("r").mean()`), so `per["Sim"]` works. |
| `src/pitwall/holdout.py` | 218 | yes | False positive | `per` is a pandas DataFrame (`groupby("r").mean()`), so `per["Sim"]` works. |
| `src/pitwall/holdout.py` | 218 | yes | False positive | `per` is a pandas DataFrame (`groupby("r").mean()`), so `per["Sim"]` works. |

## S1244: float comparison (7)

**Three of these compare a computed value, not an exact setting**, so they're "Accepted" rather than "False positive". Each only skips
work, and the full formula gives the same answer at that value, apart from rounding. For `cut_weight`, every race length from 44 to 78
laps gives exactly 0.0 and 1.0 at the two cut laps, and a value strictly between them for every lap in between.

| File | Line | Frozen | Suggested status | Reason |
|---|---|---|---|---|
| `app/views/replay.py` | 33 | no | False positive | `cut` is one of the two menu values, 0.25 or 0.5. Both are exact in floating point. |
| `scripts/phase2_stage_c.py` | 83 | no | Accepted | **Computed**, not a setting: `cut_weight` clips to 0-1. It gives exactly 0.0 at or before the 25% cut lap, and the line is only a shortcut. |
| `scripts/phase2_stage_c.py` | 85 | no | Accepted | **Computed**, as above: exactly 1.0 at or after the 50% cut lap, and only a shortcut. |
| `scripts/phase2_stage_c.py` | 161 | no | False positive | `lv` comes from the constant `LEVELS = (0.5, 0.8, 0.95)`. It's never computed. |
| `src/pitwall/montecarlo.py` | 214 | yes | False positive | `gap` is an exact setting: 0.0, 0.1 or 0.4. At 0.0 the skipped step would add nothing. |
| `src/pitwall/replay.py` | 61 | yes | Accepted | **Computed**: `factor` is `wear_scale * m ** (-step)`. It's a shortcut: at 1.0 the full formula gives the same wear, apart from rounding. |
| `src/pitwall/replay.py` | 497 | yes | False positive | `gap`, as above. |

## S8541 and S8544: package installs in the workflow (6)

Found by the scan of commit `2e3b802` on 2026-12-28, in the workflow that runs the tests on GitHub. They aren't part of the 43 above.
Pranav marked all six as Accepted.

The reason is the same for all six: the workflow has read-only access to a public repo and no secrets of its own, so a bad package could
do little there. **The risk is small but not zero:** the project job pins only its main packages, not the ones they pull in.

- **S8541:** without `--only-binary :all:`, pip can run a package's setup script.
- **S8544:** the installed versions aren't fully locked.

| File | Line | Frozen | Status | Rules |
|---|---|---|---|---|
| `.github/workflows/tests.yml` | 33 | no | Accepted | S8541, S8544 |
| `.github/workflows/tests.yml` | 34 | no | Accepted | S8541, S8544 |
| `.github/workflows/tests.yml` | 52 | no | Accepted | S8541, S8544 |
