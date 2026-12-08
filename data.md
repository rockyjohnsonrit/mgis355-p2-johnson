# Data note

**Source, license, how obtained.** TODO (student): fill in each line; where unknown, say so.
- Lahman Baseball Database (Batting.csv through 2025, People.csv): downloaded from SABR; SABR's page names no license (contact lahmandb@sabr.org). An earlier note calling it CC BY-SA 3.0 came from memory and is unverified.
- MLB salary workbook, 2000-2026 (27 sheets, one per year): from Cot's Baseball Contracts (part of Baseball Prospectus). BP's terms (baseballprospectus.com/terms-and-conditions, read 2026-12-08) prohibit copying protected material except for fair use, which they describe as including noncommercial research, and ask that author and source be cited; commercial use needs written permission. Whether posting the cleaned files publicly is allowed has not been confirmed. TODO (student): download date. Cleaned into `data/Salaries_2000_2026.csv`.
- 2026 batting for the 2027 rows: Baseball Savant custom leaderboard (baseballsavant.mlb.com), batters with 250+ plate appearances (318 hitters), CSV downloaded 2026-12-08. `data/savant_hitters_2026.csv`. TODO (student): note the site's terms of use.
- An earlier 2026 qualified-hitters list (134 hitters, source not recorded, `data/qualified_hitters_2026.csv`) now only supplies team labels for some hitters.
- League minimum/average salary series: AP (2000-2025); 2000-2012 checked against Edmonds, E.P., "MLB Minimum and Average Salaries 1967-2012", Notre Dame Law School NDLScholarship (2012), open access. 2026 minimum from AP; the 2026 average is an estimate (2025 value x AP's +3.4%). `data/league_salary_index.csv`.
- SABR "MLB Annual Salary Leaders since 1874" (Haupert): used only as a check on top salaries.

- MLB extensions 2000-2027 and the MLB Free Agency 1991-2027 workbook (tabs 2000-2027 used, Google Sheets): from Cot's Baseball Contracts, under the same Baseball Prospectus terms as the salary workbook above. Used only for contract tags in the app and a reality check, not as model features. `data/contract_status_2027.csv`.

- Fielding Run Value 2016-2026: Baseball Savant fielding-run-value leaderboard, all fielders (7,020 fielder-seasons), pulled through my browser 2026-12-08. `data/savant_frv_2016_2026.csv`. TODO (student): note the site's terms of use. Not a model feature: used for the app's defence note and one check (`build_defense.py`). Linked to salary rows by name; shared names are skipped.

**Real names.** The professor said in class that using real player names was fine (TODO (student): date ____). Names and IDs are display and join keys only; they are not model features.

**Rows and columns.** `data/master_salary_batting_2000_2026.csv`: 10,856 hitter-seasons with a salary (2,163 players, years 2000-2020 and 2022-2026), 73 columns. The grain filter (250+ PA last season, 3+ years since debut, paid more than 1.5x the league minimum that season) leaves 5,450 rows (1,150 players). Players appear about five times each.

**Problems the files hid, and what was done.**
1. Salary workbook layout: title rows, a summary block beside the data, salary stored as numbers on some sheets and text on others, 3,976 blank (void) salaries, repeated rows, traded players listed twice, manager and note rows. Parsed per sheet, dropped void salaries, manager and summary rows, kept the higher row for traded players.
2. No player IDs in the workbook: joined to Lahman by name with suffixes, initials, accents and spelling variants (Yuniel/Yunel, Benjie/Bengie). 425 rows stayed unmatched (269 no match, 59 ambiguous, 57 summary rows, 40 managers) and were dropped.
3. The 2020 season had 60 games: its stats are short and it distorts 2021 and the 2022 look-back, so 2021 salary years are excluded.
4. Early workbook sheets list fewer players than the league: averages computed from them ran about 22% high in 2000-2001; replaced by the official league-average series.
5. The first 2026 list had no HBP, SF or SH, so plate appearances had to be estimated and ran low (about 8 per player, up to 25). Replaced with Savant data that includes them.
6. Lahman's Salaries table ends in 2016, which is why the workbook was needed.
7. Salary is season-start base pay: no contract length or total value.
