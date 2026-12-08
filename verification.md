# Verification log

## Two traced numbers (reproduced in `model.ipynb`, Step 14, without the model or the app's code)
1. **Mike Trout's 2026 line shown in the app: 22 HR, 54 RBI, .242 AVG.** Traced to `data/savant_hitters_2026.csv`: 22 HR, 54 RBI, 124 H / 513 AB = .242. Matched.
2. **Mookie Betts, 2024 actual pay in 2026 dollars, shown as $31.9M in the season-by-season table ("Other hitters" tab).** Traced to the cleaned salary table ($30,416,667 in 2024) x (2026 average $4,882,170 / 2024 average $4,655,366) = $31.90M. Matched.
Also traced outside the repo (raw Lahman Batting file, not shipped): Soto's 2025 OPS by hand .9206 = master table; Trout's .7972 = master table (HR 43/26, RBI 105/64 match).

## One leakage check (Step 11, validation years 2015-2018)
- **Most suspicious feature for Output 1: `career_H`** (the feature the model leans on most: permutation importance .054). Refit without it: validation log MAE .358 -> .366; without any RBI feature .358. No meaningful drop, so neither is carrying the model; that is not proof of innocence, but both are totals from earlier seasons, known on offer day, and other features cover them.
- **Output 2's last year's salary:** .252 -> .360 without it. A big drop, but not leakage: last year's salary is known on offer day. It is a persistence feature, which is why Output 2 is labeled "expected salary", not "worth".
- Shuffled-label sanity check (validation): fitting on shuffled salaries scored .749 against .358 for the real model: the score is not a pipeline artifact.
- **Row selection uses the target.** Seasons paid 1.5x the minimum or less are left out. Salary chooses rows only, never a feature, but it removes some hard cases, so the scores apply only to hitters paid above that line.

## Other checks
- 300 random rows (6+ years since debut) recomputed from raw Batting using only seasons before the salary year (separate code): 3,300 values, 0 mismatches. Hide-the-future check on 100 rows: 0 failures.
- Saved models reloaded and compared with in-memory predictions: difference 0.0 (Step 13). The app refuses to run if scikit-learn differs from the version in `model_info.json`.
- Lowest salary per year in the cleaned data equals the official minimum in 26 of 27 years (2005: $300,000 vs $316,000 official; not investigated).
- League salary table 2000-2011 matches Edmonds exactly (and the 2012 minimum); highest hitter salary per year vs SABR: exact 2009-2013 and 2018, within about $1M 2001-2005 and 2008, 15% above SABR in 2006-2007 (probably deferrals/average value; not verified).
- Past-season lookup added (notebook Step 15): after rerunning the notebook, the earlier prediction files and test metrics were unchanged (difference 0.0).

- 2027 rows rebuilt from Savant (`build_2027_offers.py`): 280 hitters, of which the app shows the 245 with 3+ years since debut; 38 of 318 left out (no 2026 salary match or no earlier MLB record). For the original 50, HR, RBI, H, 2026 salary, age and career HR matched; one strikeout total differed by 1.
- Spot check of 49 random Savant player-seasons from 2015-2025 against Lahman (G, AB, H, HR, RBI, BB, SO): 47 exact, 2 off by 1 in G, AB or SO.
- The tested models and test scores are unchanged by the new 2026 data.

- **Change of training group (Dec 8).** The first version trained on 6+ years since debut. A side test on validation years only (2015-2018) showed training on 3+ cut the typical miss for 3-5 year hitters from 1.76x to 1.41x (stats only) while 6+ hitters moved from 1.50x to 1.53x. The group was changed to 3+ with minimum-salary seasons removed, the models refit, and the test years scored again. This is a second look at the test years; the earlier 6+ scores were Output 1 $4.97M and Output 2 $3.16M, not comparable because the hitters differ.
- Free agent reality check (after testing; nothing tuned on it): 30 hitters with 2026 major league free agent deals and a tested 2026 row. Against average annual value, typical miss $7.2M (Output 1), $5.8M (Output 2), $6.5M (repeat last year); actual minus estimate averaged +$4.7M and +$3.1M; 5 of 30 were above 1.5x Output 2. Against season salary (the model's target) Output 2's average gap was +$0.5M.
- 2027 forward check (signings listed as of 12/2/26): 15 hitters in the app with a 2026-27 major league free agent deal. Against average annual value, typical miss $3.8M (Output 2), $4.2M (Output 1), $5.2M (repeat 2026 salary); deals averaged $2.0M above Output 2; 3 of 15 were above 1.5x. Small sample.
- App (final version): 245 hitters for 2027 (70 made 1.5x the minimum or less in 2026, hidden by default) and 112 past-season lookups run with no errors and no "nan"/"None" in the page text. A $60M ask for Arenado shows "Walk away or counter" at 2.77x; Betts's 2024 pay shows $31.9M.
- **Season values corrected (Dec 8).** The first chart showed each season's estimate made *before* that season. It now shows the value of the record *including* that season, against that season's pay (`build_season_values.py`, notebook Step 15). Checks: 37 feature columns for 7,783 hitter-seasons equal the master table's rows for the following year, 0 mismatches; the 2026 values equal the app's headline worth for all 213 hitters (difference 0.0); model numbers unchanged. App run for 213 hitters and 138 lookups with no errors.
- **Early-career values are rough.** Jackson Chourio's 2025 season values at $1.8M (record through 2025, age 22 to 23, two years since debut), well outside what the models learned from; the app draws such points hollow.
- **Does defence explain the misses? (`build_defense.py`, test years, nothing tuned or refit).** 1,372 of 1,408 test rows had a Fielding Run Value for the season before. Actual pay averaged 1.33x the stats-only estimate for strong fielders (+5 runs or more, n=296) and 1.03x for weak ones (-5 or worse, n=239): a ratio of 1.29 (95% interval 1.17 to 1.43, resampling players). For Output 2 the ratio was 1.21 (1.12 to 1.30). The correlation is weak (0.16), so defence explains only a small part of the misses, and this is an association, not proof of cause. It is reported as a limit and shown as a note in the app; adding it as a feature was not possible with this split, because the data starts in 2016 and training runs 2000-2018.
- **The stats estimate runs low on recent salaries.** On the test years actual pay was above Output 1 for 65% of rows (median 1.17x), against 50% (1.00x) on the training years. Nothing was recalibrated; it is shown as a limit.

- **2027 list used the wrong cutoff (fixed Dec 8).** The models use 250+ plate appearances but the first 2026 Savant file held only 300+, so qualifying hitters such as Aaron Judge were missing. I noticed Judge was not there. Re-pulled at 250+: the 267 rows already held are identical, the list went from 213 to 245, and the models, test scores and earlier estimates did not change.

## Not verified
Accuracy of the salary workbook (source not recorded); the 2026 league average is an estimate; Lahman license.

## Reproducibility note
The notebook was run under the pinned versions (scikit-learn 1.6.1, pandas 2.3.3, numpy 2.0.2); a second run gave identical numbers. All reported numbers are from the pinned run.
