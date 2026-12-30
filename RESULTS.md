# Results

All numbers come from the JSON files in results/, the tables are printed with `python -m experiments.print_tables`. The addresses of the copies are in experiments/datasets.json.

---

## Late columns found

Every column was labelled as late or not before the first run, the labels are in labels/. The threshold of the method was chosen on the SBA and LendingClub data, so LendingClub is not an independent test and SBA has no labels. The rule for tables with many columns was added after the first twelve pairs were known, see [METHOD.md](METHOD.md#tables-with-many-columns). Five tables were added after it, and the last line of the table has the sum of their first runs.

| Dataset | Old copy | New copy | Late columns found | False alarms |
|---|---|---|---|---|
| LendingClub, personal loans | 2013-08 | 2014-11 | 12 of 12 | 0 of 28 |
| LendingClub, personal loans, later copies | 2015-07 | 2016-05 | 13 of 14 | 0 of 29 |
| Kickstarter projects, winter 2026 | 2026-11-16 | 2026-12-14 | 11 of 13 | 3 of 22 |
| Kickstarter projects, spring 2025 | 2025-05-12 | 2025-06-12 | 12 of 13 | 3 of 22 |
| Kickstarter projects, winter 2023 | 2023-11-16 | 2023-12-14 | 8 of 11 | 2 of 17 |
| NASA planet candidates, Exoplanet Archive | 2025-10-04 | 2026-11-16 | 1 of 1 | 0 of 11 |
| NASA planet candidates, ExoFOP table | 2021-08-18 | 2026-11-26 | 12 of 13 | 1 of 12 |
| Bondora, P2P loans, 2016 to 2017 | 2016-07-28 | 2017-06-04 | 21 of 25 | 2 of 45 |
| Bondora, P2P loans, 2017 to 2018 | 2017-06-04 | 2018-08-19 | 27 of 30 | 0 of 45 |
| Bondora, P2P loans, 2018 to 2021 | 2018-08-19 | 2021-07-01 | 26 of 30 | 0 of 45 |
| Complaints about banks and lenders, CFPB | 2015-07-16 | 2015-09-21 | 4 of 4 | 1 of 9 |
| Loans of the World Bank, IBRD | 2022-07-31 | 2026-10-31 | 7 of 15 | 0 of 16 |
| NFL games, season of 2025 | 2025-09-01 | 2026-02-09 | 23 of 28 | 0 of 10 |
| NFL games, season of 2024 | 2024-09-01 | 2025-02-10 | 22 of 28 | 0 of 10 |
| NASCAR races, season of 2025 | 2025-02-15 | 2025-11-13 | 13 of 18 | 1 of 16 |
| NASCAR races, season of 2024 | 2024-02-01 | 2024-11-26 | 13 of 18 | 3 of 16 |
| NASCAR races, season of 2023 | 2023-02-18 | 2024-04-06 | 15 of 18 | 0 of 16 |
| Planned power plants in the US, reports of 2023 and 2026 | 2023-10-01 | 2026-10-01 | 6 of 15 | 1 of 11 |
| Planned power plants in the US, reports of 2018 and 2021 | 2018-10-01 | 2021-10-01 | 4 of 15 | 4 of 11 |
| Premier League matches, season of 2023/24 | 2023-08-05 | 2024-05-27 | 9 of 9 | 0 of 3 |
| Premier League matches, season of 2024/25 | 2024-08-15 | 2025-06-04 | 8 of 9 | 0 of 3 |
| Premier League matches, season of 2025/26 | 2025-08-01 | 2026-06-17 | 8 of 9 | 0 of 3 |
| Premier League matches, season of 2026/27 until November | 2026-08-04 | 2026-11-24 | 8 of 9 | 0 of 3 |
| Formula 1 calendar, season of 2025 | 2025-03-10 | 2025-12-19 | 0 of 6 | 0 of 18 |
| Formula 1 calendar, season of 2026 | 2026-02-27 | 2026-12-06 | 0 of 6 | 0 of 19 |
| All pairs | | | 283 of 369 | 21 of 440 |
| First runs of the current method | | | 129 of 182 | 9 of 120 |

### Labels of the Bondora loans

The labels of Bondora are independent of this project. The benchmark [PaMIR](https://github.com/zypl-ai/pamir) removes 31 columns that a lender does not know on the day of the decision and keeps 46. The first run found 68 of the 85 late columns in these three pairs and showed two mistakes in the method. The table has the numbers after the corrections.

Nine of the eleven missed columns are the three amounts that investors offered before a loan was paid out. They never change afterwards, so they cannot be found by comparing copies. The tenth is a column that Bondora stopped updating in 2018. The last one is the principal written off, which changed for 41 of 2,840 defaulted loans in the first pair and is found in the other two.

### Labels from official descriptions

The complaints and the World Bank loans were added after the first corrections. Their labels were written from the official descriptions of the [CFPB](https://github.com/cfpb/api/blob/b9cd0b7cc49ae2e76178982bbd0b75a192872526/ccdb/fields.html) and of the [World Bank](https://github.com/ritwikrathore/smartquery/blob/1b0d01ee30fe396c0ae71d752f763d5d261f8671/assets/database_metadata.json). The first run found 4 of 4 and 8 of 15 late columns, and with the rule for many columns it is 7 of 15. The World Bank file could not be read at first, see [METHOD.md](METHOD.md#labels).

Four of the eight missed World Bank columns changed for 1% of the loans or fewer in more than four years. The other four change mostly while a loan is being paid out. Almost all loans with a new outcome were paid back and only 16 were cancelled, which is too few for a verdict.

### First runs of the current method

The NFL games, the NASCAR races, the planned power plants, the matches of the Premier League and the calendar of Formula 1 were added after the last change of the rule. Their labels were committed before the first run and nothing was corrected afterwards. In these twelve pairs 129 of 182 late columns were found, with 9 false alarms in 120 other columns.

- **NFL games, 45 of 56.** The missed columns are the date and the weekday of a game, the days of rest, the roof and the two coaches. They changed for at most seven games of a season, and the coaches for none.
- **NASCAR races, 41 of 54.** Nine of the 13 missed columns never change, since the attendance, the inspection and the lap time of the pole winner are empty in both copies. The other four are the date of the race and of the broadcast in two seasons, which changed for at most 5% of the races. The four false alarms are the broadcasters and two ids of qualifying races, which the feed fills in during the season.
- **Planned power plants, 10 of 30.** The labels were poor here. Seven columns are reported for running generators only and were labelled as late, but they stay empty in the three years after the start, which gives 14 of the 20 misses. The summer and the winter capacity change in all groups. The five false alarms are the name of the plant, the balancing authority and the coordinates, and the [record of every month](#month-of-a-change) shows that they were changed for the generators that were built.
- **Premier League matches, 33 of 36.** The missed column is the gameweek, which changed for 1% to 2% of the matches of a season. There is no false alarm in the three columns with the label "no".
- **Formula 1, 0 of 6.** A season has 24 races. The laps and the distance changed for two of them, and each title was decided in one. The rule needs five changed rows, so a table of this size is below the limit of the method. The pair of 2026 is not counted as a first run, since its two releases were opened before the labels were written. It gives the same result.

In all nine false alarms the value changed for the rows with a new outcome, and the label had assumed that it is known before.

### Other missed columns and false alarms

- In all 25 pairs together 86 late columns were missed. 47 of them did not change in any row with a new outcome, so a comparison cannot find them. 28 changed in too few rows or as often as in the other groups, and 11 changed in all groups.
- More pairs of the same table do not find more. Eight tables have between two and four pairs, 21 pairs in all, and 133 different late columns. The best pair of each table finds 105 of them and all pairs together find 106. The columns that are missed are the same in every pair, such as the coaches and the weekday of an NFL game.
- Eight columns of Kickstarter, LendingClub and the NASA tables were missed. Seven of them changed in at most 22 rows with a new outcome, three of these in none. The eighth is the modification date of the ExoFOP table, which changed in every row.
- Kickstarter updates the exchange rate only while a project is running. It was labelled as not late, so it counts as a false alarm.
- In the first Bondora pair half of the running loans have a smaller number of earlier debts in the new copy, and none has a larger one.
- The company name is a false alarm in the complaints. Green Tree became Ditech and OneWest became CIT Bank between the copies, and Green Tree had more open complaints than others.
- The clinical trials are not in this table. The change of their number of patients was known before the first run, so the test would not be fair.

### New values of columns that change everywhere

The comparison of new values was written on 25 December 2026, after the [vulnerability records](#software-vulnerabilities) had shown that a column can change in every group and still state the outcome. That pair is therefore no test of it. `python -m experiments.new_values` runs the comparison on all pairs, with a planted column and with placebo outcomes.

- In the 30 pairs 95 columns change in all groups and 182 are only in the new copy. 35 of them are listed, in nine pairs.
- 51 of these columns have a label that was written before. The most common new value alone lists five of the 20 late ones and none of the 31 others. The late ones it misses are dates, names and amounts, which are different in every row.
- The number of filled cells was added for this reason, after the first result, so the labels are no fair test of it. With both comparisons six of the 20 late ones are listed and none of the 31 others. The 14 late columns that are not listed are amounts, numbers and dates that differ from row to row, such as the disbursed amount of a World Bank loan, and one name that is empty in all open rows.
- Of the 25 listed columns without a label, seven state the outcome or are written with it, which are the date on which an SBA loan was paid in full, five columns that another project added to the newer SBA file and the field of the vulnerability records. One is the class of the overwritten loan term. Five are known before the outcome and only predict it, such as the programme and the size class of a loan and the year in which a World Bank loan was approved. For the other twelve, ten of them measurement errors of the TESS table, two copies do not show which of the two it is. The newer SBA file also has the months until the outcome in the column `duration`, which has a value in every row and is not listed.
- A planted column that has a value in all rows with one outcome and in no other row is listed in 62 of 62 cases with at least 20 rows. With shares of 50% and 10% it is listed in 59, with 30% and 10% in 45, and with 30% in both groups in none.
- With a placebo outcome, which is a random part of the open rows, no column is listed in 380 tables. These are 20 tables for each of the 19 pairs with enough open rows.

---

## Model effect

Every cell has the AUC on the new values and the AUC of the same model on the old values, which are the ones available before the outcome. The rows are the ones that got their outcome between the copies.

Two baselines need only the newer copy. [targetleak](https://github.com/ShriyansBharuka/TargetLeak) looks for columns that predict the outcome too well. The rule for open rows is the one of [TransmogrifAI](https://docs.transmogrif.ai/en/0.5.0/automl-capabilities) with its default limits, rebuilt in Python. It removes a column if it is filled only in closed rows or has quite different values there.

| Dataset | Rows | All columns | Without targetleak findings | Without open-row findings | Without late columns | Old values |
|---|---|---|---|---|---|---|
| SBA 7(a), loans of 2013 to 2019 | 1,732 | 1.00 / 0.49 | 0.72 / 0.71 | 1.00 / 0.49 | 0.72 / 0.70 | 0.72 |
| SBA 7(a), loans of 2020 to 2024 | 39,982 | 1.00 / 0.51 | 0.92 / 0.81 | 1.00 / 0.51 | 0.79 / 0.79 | 0.84 |
| LendingClub, personal loans | 14,048 | 1.00 / 0.77 | 0.99 / 0.72 | 1.00 / 0.77 | 0.75 / 0.75 | 0.83 |
| LendingClub, personal loans, later copies | 4,487 | 0.99 / 0.67 | 0.99 / 0.68 | 0.99 / 0.64 | 0.66 / 0.66 | 0.78 |
| Kickstarter projects, winter 2026 | 1,114 | 1.00 / 0.49 | 0.89 / 0.89 | 1.00 / 0.49 | 0.84 / 0.85 | 0.99 |
| Kickstarter projects, spring 2025 | 1,992 | 1.00 / 0.49 | 0.96 / 0.80 | 1.00 / 0.49 | 0.87 / 0.86 | 0.98 |
| Kickstarter projects, winter 2023 | 299 | 1.00 / 0.48 | 0.85 / 0.85 | 1.00 / 0.48 | 0.95 / 0.96 | 0.98 |
| NASA planet candidates, Exoplanet Archive | 250 | 0.92 / 0.90 | 0.90 / 0.90 | 0.92 / 0.90 | 0.90 / 0.91 | 0.91 |
| NASA planet candidates, ExoFOP table | 908 | 1.00 / 0.47 | 0.96 / 0.94 | 1.00 / 0.47 | 0.89 / 0.86 | 0.96 |
| Clinical trials on COVID-19, ClinicalTrials.gov | 680 | 0.82 / 0.60 | 0.61 / 0.54 | 0.82 / 0.60 | 0.61 / 0.54 | 0.61 |
| Bondora, P2P loans, 2016 to 2017 | 4,595 | 1.00 / 0.50 | 0.83 / 0.82 | 1.00 / 0.71 | 0.82 / 0.81 | 0.90 |
| Bondora, P2P loans, 2017 to 2018 | 8,009 | 1.00 / 0.50 | 0.98 / 0.74 | 1.00 / 0.63 | 0.82 / 0.82 | 0.91 |
| Bondora, P2P loans, 2018 to 2021 | 19,658 | 1.00 / 0.50 | 1.00 / 0.68 | 1.00 / 0.66 | 0.82 / 0.82 | 0.90 |
| Complaints about banks and lenders, CFPB | 3,018 | 0.75 / 0.73 | 0.74 / 0.72 | 0.73 / 0.73 | 0.71 / 0.71 | 0.72 |
| Crunchbase, startups | 2,943 | 0.80 / 0.75 | 0.71 / 0.65 | 0.80 / 0.75 | 0.59 / 0.58 | 0.76 |
| NFL games, season of 2025 | 271 | 1.00 / 0.50 | 0.99 / 0.51 | 1.00 / 0.50 | 0.56 / 0.56 | 0.59 |
| NFL games, season of 2024 | 272 | 1.00 / 0.49 | 0.99 / 0.52 | 1.00 / 0.49 | 0.55 / 0.56 | 0.55 |
| NASCAR races, season of 2025 | 95 | 0.64 / 0.54 | 0.61 / 0.53 | 0.64 / 0.54 | 0.48 / 0.48 | 0.52 |
| NASCAR races, season of 2024 | 97 | 0.61 / 0.49 | 0.59 / 0.51 | 0.61 / 0.49 | 0.57 / 0.56 | 0.57 |
| NASCAR races, season of 2023 | 93 | 0.66 / 0.52 | 0.65 / 0.46 | 0.66 / 0.52 | 0.46 / 0.47 | 0.48 |
| Planned power plants in the US, reports of 2023 and 2026 | 1,351 | 1.00 / 0.49 | 0.89 / 0.88 | 0.89 / 0.88 | 0.89 / 0.88 | 0.96 |
| Planned power plants in the US, reports of 2018 and 2021 | 753 | 1.00 / 0.49 | 0.90 / 0.88 | 0.90 / 0.88 | 0.85 / 0.84 | 0.94 |
| Software vulnerabilities, NVD records of 2023 to 2025 | 108,892 | 1.00 / 0.49 | 0.53 / 0.48 | 0.53 / 0.43 | 1.00 / 0.49 | 0.47 |
| Premier League matches, season of 2023/24 | 380 | 1.00 / 0.50 | 0.83 / 0.64 | 1.00 / 0.50 | 0.61 / 0.61 | 0.65 |
| Premier League matches, season of 2024/25 | 380 | 1.00 / 0.50 | 0.80 / 0.62 | 1.00 / 0.50 | 0.60 / 0.60 | 0.63 |
| Premier League matches, season of 2025/26 | 380 | 1.00 / 0.49 | 0.79 / 0.60 | 1.00 / 0.49 | 0.63 / 0.63 | 0.65 |
| Premier League matches, season of 2026/27 until November | 100 | 0.98 / 0.51 | 0.82 / 0.60 | 0.98 / 0.51 | 0.53 / 0.53 | 0.59 |

- With all columns the AUC on the new values is the highest in every pair, but on the old values it is between 0.47 and 0.53 in 20 of the 27 pairs. The loans of the World Bank and the calendar of Formula 1 are missing here, since only 16 loans had a bad outcome and a season has 24 races.
- These values close to 0.5 are the worst case. One late column that reveals the outcome is enough for them, such as the amount charged off or the score of a game, and most people would remove it because of its name. The loan term shows the effect of a single column that nobody would remove by its name, see [below](#term-at-approval).
- Training on the old values gives the best AUC in 21 of the 27 pairs. In ten of them the intervals do not overlap, in the others the difference may be due to chance. Removing a column also removes what was already known, such as the amount that a project had collected by that day.
- A single copy is sometimes enough. In the older SBA pair targetleak also finds the loan term, and for ExoFOP its choice is better than removing all late columns. In the newer SBA pair it misses the term, and the AUC is 0.92 on the new values and 0.81 on the old values. On LendingClub it finds 4 of the 12 late columns, and the AUC is 0.99 on the new values and 0.72 on the old values. The two larger Bondora pairs are similar.
- The rule for open rows finds the default date and the recoveries of the Bondora loans and the operating date of the power plants, which are empty until the outcome. For the power plants it is at least as good as the comparison. In 20 of the 27 pairs the AUC on the old values stays the same within 0.01, because most late columns have a value before the outcome.
- With the columns that PaMIR keeps, the AUC is 0.80, 0.81 and 0.80 in the three Bondora pairs, on the new and on the old values. Without the columns found by the comparison it is 0.82 in all three, and no knowledge about the columns is needed.
- The two seasons of the NFL are small. On 1 September, before the first game, a model with an AUC of 0.59 or 0.55 is close to guessing. With the final table it seems to be perfect, since the result of the game is in it.
- The four seasons of the Premier League give the same picture. With the final table the AUC is 1.00, since the goals are in it. A model that is trained on the values from before the first match reaches 0.59 to 0.65.
- A NASCAR season has fewer than 100 races. With all columns the AUC is 0.61 to 0.66 on the new values and 0.49 to 0.54 on the old ones. Without the late columns it is between 0.46 and 0.57 on both, which is close to guessing.
- For the planned power plants the AUC with all columns falls from 1.00 to 0.49, since the operating date is filled in when a generator starts to run. A model that is trained on the old values reaches 0.96 and 0.94.
- The vulnerabilities are the one pair where removing the late columns is not enough. The AUC stays at 1.00 on the new values and 0.49 on the old ones, because of a column that was added to all records. This is described [below](#software-vulnerabilities).
- The startups of Crunchbase have no labels, since the pair was run once before any label was written. Their four late columns are the funding amount, the number of funding rounds, the date of the last round and the founding date. The effect is small, since the AUC is 0.80 on the new values and 0.75 on the old values. Without the late columns it is 0.58, because the funding that was already known is removed as well.
- The clinical trials confirm a published result. When a trial ends, the planned number of patients is replaced by the actual one. An [audit of 154,421 trials](https://neurips.cc/virtual/2026/163735), a poster at NeurIPS 2026, reports an AUC of 0.85 with the actual number and 0.70 without it. The comparison finds the same column from two old downloads, and the AUC falls from 0.82 to 0.61.

### Single columns

Every changed column is also used alone, once with its old and once with its new value. A higher AUC of the new value means that the column learned something about the outcome.

| Dataset | Late columns | New value knows more | Largest differences, old / new value | Other columns that know more |
|---|---|---|---|---|
| SBA 7(a), loans of 2013 to 2019 | 6 | 4 | ChargeOffDate 0.49 / 1.00, GrossChargeOffAmount 0.49 / 1.00 | none |
| SBA 7(a), loans of 2020 to 2024 | 2 | 2 | GrossChargeOffAmount 0.50 / 1.00, TermInMonths 0.68 / 0.84 | none |
| LendingClub, personal loans | 12 | 6 | total_rec_prncp 0.55 / 0.88, last_credit_pull_d 0.51 / 0.72 | none |
| LendingClub, personal loans, later copies | 13 | 6 | recoveries 0.50 / 0.95, collection_recovery_fee 0.50 / 0.90 | none |
| Kickstarter projects, winter 2026 | 15 | 3 | spotlight 0.49 / 1.00, is_in_post_campaign_pledging_phase 0.49 / 0.75 | none |
| Kickstarter projects, spring 2025 | 16 | 4 | spotlight 0.49 / 1.00, is_in_post_campaign_pledging_phase 0.49 / 0.66 | none |
| Kickstarter projects, winter 2023 | 11 | 1 | spotlight 0.48 / 1.00 | none |
| NASA planet candidates, Exoplanet Archive | 1 | 1 | rowupdate 0.65 / 0.87 | none |
| NASA planet candidates, ExoFOP table | 32 | 8 | SG4 0.54 / 1.00, SG5 0.54 / 0.98 | none |
| Clinical trials on COVID-19, ClinicalTrials.gov | 4 | 1 | Enrollment 0.51 / 0.74 | none |
| Bondora, P2P loans, 2016 to 2017 | 33 | 24 | DefaultDate 0.50 / 1.00, PlannedPrincipalPostDefault 0.50 / 1.00 | none |
| Bondora, P2P loans, 2017 to 2018 | 39 | 31 | DefaultDate 0.50 / 1.00, PlannedPrincipalPostDefault 0.50 / 1.00 | none |
| Bondora, P2P loans, 2018 to 2021 | 38 | 35 | DefaultDate 0.50 / 1.00, PlannedPrincipalPostDefault 0.50 / 1.00 | none |
| Complaints about banks and lenders, CFPB | 5 | 0 |  | none |
| Crunchbase, startups | 4 | 2 | funding_rounds 0.63 / 0.70, funding_total_usd 0.60 / 0.67 | none |
| NFL games, season of 2025 | 28 | 3 | result 0.50 / 1.00, home_score 0.50 / 0.81 | none |
| NFL games, season of 2024 | 22 | 7 | result 0.49 / 1.00, home_score 0.49 / 0.84 | none |
| NASCAR races, season of 2025 | 19 | 0 |  | none |
| NASCAR races, season of 2024 | 20 | 0 |  | none |
| NASCAR races, season of 2023 | 18 | 0 |  | none |
| Planned power plants in the US, reports of 2023 and 2026 | 7 | 5 | generator_operating_date 0.49 / 1.00, net_capacity_mwdc 0.49 / 0.77 | none |
| Planned power plants in the US, reports of 2018 and 2021 | 9 | 3 | generator_operating_date 0.49 / 1.00, operational_status_code 0.79 / 1.00 | none |
| Software vulnerabilities, NVD records of 2023 to 2025 | 18 | 6 | cisa_exploit_add 0.48 / 1.00, cisa_action_due 0.48 / 1.00 | ssvc_exploitation, ssvc_technical_impact |
| Premier League matches, season of 2023/24 | 11 | 2 | team_h_score 0.50 / 0.86, team_a_score 0.50 / 0.80 | none |
| Premier League matches, season of 2024/25 | 10 | 3 | team_h_score 0.50 / 0.87, team_a_score 0.50 / 0.76 | none |
| Premier League matches, season of 2025/26 | 10 | 2 | team_h_score 0.48 / 0.86, team_a_score 0.48 / 0.74 | none |
| Premier League matches, season of 2026/27 until November | 10 | 2 | team_h_score 0.46 / 0.78, team_a_score 0.46 / 0.72 | none |

- In 26 of the 27 pairs no other changed column knows more about the outcome in its new value. This is a check of the verdicts that needs no labels. The exception are two columns of the [vulnerabilities](#software-vulnerabilities), which were added to all records between the copies.
- Many late columns know no more than before, for example 12 of the 15 of the last Kickstarter pair and all late columns of the NASCAR seasons. The amount that a project had collected on the day of the old copy already said almost everything. These columns are not harmful alone, but their new value does not exist on the day of the prediction.

### Model of the whole table

The tables above use only the rows with a new outcome. Someone who has a single copy trains on all rows that are closed today. Here the model is trained on the rows that were closed before the old copy, with their values of today. Every cell has three numbers. The first is the AUC of a random split of all closed rows, which is the score on paper. The second is the AUC for the rows with a new outcome with their values of today, and the third is the AUC for the same rows with the values of the older copy. The column in the middle is the choice of a careful person, who keeps only the columns that the labels call known or unsure. Removing the unsure columns as well was not tried.

| Dataset | Rows closed before | New outcomes | All columns | Without the columns labelled late | Without late columns |
|---|---|---|---|---|---|
| SBA 7(a), loans of 2013 to 2019 | 20,000 | 1,732 | 1.00 / 1.00 / 0.50 |  | 0.70 / 0.65 / 0.63 |
| SBA 7(a), loans of 2020 to 2024 | 20,000 | 39,982 | 1.00 / 1.00 / 0.45 |  | 0.80 / 0.71 / 0.69 |
| LendingClub, personal loans | 20,000 | 14,048 | 1.00 / 0.99 / 0.76 | 0.73 / 0.72 / 0.72 | 0.73 / 0.72 / 0.72 |
| LendingClub, personal loans, later copies | 20,000 | 4,487 | 1.00 / 1.00 / 0.67 | 0.69 / 0.65 / 0.65 | 0.68 / 0.64 / 0.64 |
| Kickstarter projects, winter 2026 | 20,000 | 1,114 | 1.00 / 1.00 / 0.50 | 0.94 / 0.97 / 0.76 | 0.91 / 0.83 / 0.84 |
| Kickstarter projects, spring 2025 | 20,000 | 1,992 | 1.00 / 1.00 / 0.50 | 0.91 / 0.96 / 0.73 | 0.88 / 0.88 / 0.86 |
| Kickstarter projects, winter 2023 | 20,000 | 299 | 1.00 / 1.00 / 0.50 | 0.91 / 0.96 / 0.96 | 0.93 / 0.97 / 0.97 |
| NASA planet candidates, Exoplanet Archive | 2,556 | 250 | 0.96 / 0.93 / 0.89 | 0.95 / 0.92 / 0.90 | 0.95 / 0.92 / 0.90 |
| NASA planet candidates, ExoFOP table | 1,145 | 908 | 1.00 / 1.00 / 0.85 | 1.00 / 0.97 / 0.81 | 0.91 / 0.75 / 0.77 |
| Bondora, P2P loans, 2016 to 2017 | 14,064 | 4,595 | 1.00 / 1.00 / 0.50 | 0.83 / 0.67 / 0.67 | 0.85 / 0.58 / 0.57 |
| Bondora, P2P loans, 2017 to 2018 | 20,000 | 8,009 | 1.00 / 1.00 / 0.50 | 0.84 / 0.64 / 0.67 | 0.84 / 0.53 / 0.54 |
| Bondora, P2P loans, 2018 to 2021 | 20,000 | 19,658 | 1.00 / 1.00 / 0.49 | 0.79 / 0.59 / 0.59 | 0.83 / 0.49 / 0.49 |
| Complaints about banks and lenders, CFPB | 20,000 | 3,018 | 0.87 / 0.83 / 0.83 | 0.87 / 0.82 / 0.83 | 0.85 / 0.81 / 0.81 |
| Loans of the World Bank, IBRD | 6,618 | 314 | 1.00 / 1.00 / 1.00 | 0.91 / 0.99 / 0.86 | 1.00 / 1.00 / 1.00 |
| NFL games, season of 2025 | 6,977 | 271 | 1.00 / 1.00 / 0.51 | 0.62 / 0.54 / 0.53 | 0.62 / 0.55 / 0.55 |
| NFL games, season of 2024 | 6,692 | 272 | 1.00 / 1.00 / 0.50 | 0.63 / 0.58 / 0.59 | 0.64 / 0.64 / 0.64 |
| NASCAR races, season of 2025 | 779 | 95 | 0.94 / 0.94 / 0.31 | 0.75 / 0.77 / 0.50 | 0.59 / 0.64 / 0.63 |
| NASCAR races, season of 2024 | 678 | 97 | 0.92 / 0.93 / 0.45 | 0.72 / 0.69 / 0.52 | 0.58 / 0.60 / 0.59 |
| NASCAR races, season of 2023 | 585 | 93 | 0.91 / 0.94 / 0.59 | 0.69 / 0.69 / 0.60 | 0.58 / 0.60 / 0.61 |
| Premier League matches, season of 2023/24 | 1,900 | 380 | 1.00 / 1.00 / 0.50 | 0.70 / 0.72 / 0.67 | 0.62 / 0.59 / 0.59 |
| Premier League matches, season of 2024/25 | 2,280 | 380 | 1.00 / 1.00 / 0.50 | 0.70 / 0.70 / 0.66 | 0.62 / 0.59 / 0.59 |
| Premier League matches, season of 2025/26 | 2,660 | 380 | 1.00 / 1.00 / 0.50 | 0.70 / 0.68 / 0.62 | 0.62 / 0.61 / 0.61 |
| Premier League matches, season of 2026/27 until November | 3,040 | 100 | 1.00 / 1.00 / 0.50 | 0.70 / 0.73 / 0.66 | 0.61 / 0.48 / 0.48 |

- With all columns the score on paper is 1.00 in 18 of the 23 pairs and at least 0.87 in all of them. With the values of the older copy the AUC is at most 0.51 in 16 pairs.
- Without the late columns of the comparison the second and the third number differ by at most 0.02 in every pair. No late value is left that a model could use.
- The careful person is as good as the comparison in ten of the 21 pairs with labels, such as the NFL games and the LendingClub loans. In the other eleven the AUC with the values of today is higher than with the old values by more than 0.03. These are the three NASCAR seasons, the four seasons of the Premier League, two Kickstarter pairs, the ExoFOP table and the loans of the World Bank.
- In the NASCAR seasons this choice has 0.69 to 0.75 on paper and 0.50 to 0.60 on the day of the decision. The laps and the distance of a race were labelled as unsure, and they are changed when a race goes into overtime.
- In the Premier League the difference is 0.04 to 0.07 in every season. The ratings of the two teams were labelled as unsure, and they are updated during the season.
- Removing a column is not free. In the Premier League the model without the late columns has 0.48 to 0.61 on the day of the decision, and the careful choice has 0.62 to 0.67, since the ratings from before the season are useful. A model that is trained on the old values keeps them.
- The distance between the first and the second number comes from the rows and not from late values. For the Bondora loans the score on paper stays at 0.83 to 0.85 without the late columns, and the rows with a new outcome reach 0.49 to 0.58. The loans that were closed before the old copy are different from those that were closed after it, and a random split cannot show that.
- In the loans of the World Bank all three numbers are 1.00 with all columns. The outcome can be read from values that the older copy already had.

### Software vulnerabilities

The records of 2023 to 2025 in the National Vulnerability Database were compared between 1 January and 24 December 2026. In this time 63 of 108,892 vulnerabilities were put on the list of known exploited vulnerabilities of CISA. The table has no labels.

| Late column | yes, 63 rows | open, 108,829 rows | closed before, 464 rows |
|---|---|---|---|
| cisa_exploit_add | 100% | 0% | 0% |
| cisa_action_due | 100% | 0% | 0% |
| cisa_required_action | 100% | 0% | 0% |
| cisa_vulnerability_name | 100% | 0% | 0% |
| n_references | 98% | 5% | 5% |
| n_advisory_references | 68% | 3% | 4% |
| status | 59% | 31% | 0% |
| n_products | 41% | 3% | 4% |
| first_product | 33% | 3% | 2% |
| n_exploit_references | 27% | 1% | 1% |
| cvss3_score | 22% | 2% | 0% |
| cvss3_vector | 22% | 3% | 1% |
| n_cvss3_scores | 21% | 4% | 1% |
| cvss3_impact | 19% | 2% | 0% |
| n_weaknesses | 19% | 3% | 4% |
| cvss3_exploitability | 17% | 2% | 0% |
| cwe | 13% | 2% | 0% |
| n_patch_references | 13% | 1% | 0% |

- When a vulnerability is put on the list, its record gets new references in 98% of the cases, against 5% of the other records. The affected products, the severity score and the weakness change more often as well.
- This order is a rule of the database. Since 15 April 2026 NIST [enriches the records of this list first](https://www.nist.gov/news-events/news/2026/04/nist-updates-nvd-operations-address-record-cve-growth), and most other records are not scheduled. A model that predicts exploitation from the score or the references of today can therefore learn the result of the listing.
- One column is missed by the comparison of changes. The three fields of the decision tree of CISA were in no record in January and are in 92% of the records in December, so they change in every group. The field `ssvc_exploitation` has the value `active` for all 63 newly listed vulnerabilities and for one of the 108,829 others. A model without the 18 late columns still has an AUC of 1.00 on the new values and 0.49 on the old ones.
- The comparison of changes cannot see such a column. The report with `--effect` trains a model on every changed column alone, and it names `ssvc_exploitation` and `ssvc_technical_impact` as columns to check by hand. The [comparison of new values](#new-values-of-columns-that-change-everywhere) was written because of this pair and lists the same two columns without a model.
- With 63 rows the intervals are wide. On the old values no choice of columns gives a model that is better than guessing, since the AUC is between 0.43 and 0.50.

---

## Tests without labels

### Placebo outcomes

Rows that already had their outcome in the old copy are drawn at random and treated as if they had just received it, so every late column is a false alarm. The numbers are from 1,000 draws for each of the 14 pairs with at least 5,000 closed rows. The first rule used one 95% interval for every column.

| Rows with the placebo outcome | Tables with a false alarm | In the worst pair | First rule, tables with a false alarm | First rule, in the worst pair |
|---|---|---|---|---|
| 20 | 0.5% | 1.4% | 14.2% | 34.5% |
| 50 | 0.4% | 1.0% | 5.2% | 12.3% |
| 200 | 0.0% | 0.1% | 0.3% | 1.3% |
| 1,000 | 0.0% | 0.0% | 0.0% | 0.0% |

The goal was a false alarm in at most 5% of the tables, and it is reached with 20 rows or more.

### Next year of the bug reports

The [dataset](https://github.com/ansymo/msr2013-bug_dataset) of Lamkanfi, Perez and Demeyer has every change of every field of the Eclipse and Mozilla bug reports. The outcome is the resolution, and the question is whether an open report will be closed with a fix. The model is trained on the reports of one year and then used on all reports that are open at its end. Their outcomes are known one year later.

![AUC of a model for bug reports in 20 years. The score of a random split is too high in every year. The score of the two copies is closer to the real score of the next year in 19 of the 20 years.](images/next_year.png)

| Reports | Trained on | Used in | New outcomes | On paper | Promised by the two copies | Next year | Trained on old values, promised | Trained on old values, next year |
|---|---|---|---|---|---|---|---|---|
| Eclipse | 2002 | 2003 | 3,088 | 0.73 | 0.63 | 0.57 | 0.66 | 0.55 |
| Eclipse | 2003 | 2004 | 2,696 | 0.72 | 0.63 | 0.61 | 0.67 | 0.59 |
| Eclipse | 2004 | 2005 | 3,661 | 0.78 | 0.70 | 0.70 | 0.72 | 0.70 |
| Eclipse | 2005 | 2006 | 4,554 | 0.84 | 0.76 | 0.67 | 0.80 | 0.69 |
| Eclipse | 2006 | 2007 | 5,360 | 0.85 | 0.73 | 0.66 | 0.79 | 0.68 |
| Eclipse | 2007 | 2008 | 4,487 | 0.82 | 0.73 | 0.64 | 0.76 | 0.66 |
| Eclipse | 2008 | 2009 | 3,007 | 0.82 | 0.74 | 0.77 | 0.77 | 0.76 |
| Eclipse | 2009 | 2010 | 8,139 | 0.95 | 0.87 | 0.61 | 0.92 | 0.57 |
| Mozilla | 2000 | 2001 | 2,297 | 0.70 | 0.63 | 0.63 | 0.64 | 0.59 |
| Mozilla | 2001 | 2002 | 3,319 | 0.75 | 0.66 | 0.67 | 0.69 | 0.69 |
| Mozilla | 2002 | 2003 | 4,154 | 0.78 | 0.72 | 0.70 | 0.73 | 0.69 |
| Mozilla | 2003 | 2004 | 4,070 | 0.81 | 0.76 | 0.76 | 0.77 | 0.75 |
| Mozilla | 2004 | 2005 | 4,433 | 0.85 | 0.79 | 0.82 | 0.82 | 0.83 |
| Mozilla | 2005 | 2006 | 8,795 | 0.93 | 0.86 | 0.74 | 0.90 | 0.77 |
| Mozilla | 2006 | 2007 | 4,276 | 0.87 | 0.78 | 0.80 | 0.83 | 0.85 |
| Mozilla | 2007 | 2008 | 7,693 | 0.92 | 0.84 | 0.80 | 0.89 | 0.82 |
| Mozilla | 2008 | 2009 | 8,122 | 0.93 | 0.85 | 0.79 | 0.90 | 0.86 |
| Mozilla | 2009 | 2010 | 9,455 | 0.94 | 0.84 | 0.87 | 0.90 | 0.90 |
| Mozilla | 2010 | 2011 | 13,196 | 0.95 | 0.85 | 0.78 | 0.93 | 0.87 |
| Mozilla | 2011 | 2012 | 12,757 | 0.94 | 0.87 | 0.74 | 0.92 | 0.83 |

| Score | Promised AUC | AUC in the next year | Mean distance |
|---|---|---|---|
| random split of the newer copy | 0.844 | 0.717 | 0.128 |
| two copies, all columns | 0.761 | 0.717 | 0.056 |
| two copies, without late columns | 0.663 | 0.638 | 0.042 |
| two copies, trained on old values | 0.800 | 0.732 | 0.071 |

- The score on paper, which is the one of a random split of the newer copy, was too high in all 20 years. The score that the two copies promise was closer to the real one in 19 of them.
- The goal was a mean distance of at most 0.05, and it was missed with 0.056. The rest is the change from one year to the next. The model that was trained only on old values has no late value, and it loses 0.07 on average as well. The largest differences are at the end of the Eclipse data, where the model of 2009 promised 0.87 and reached 0.61.
- In this data the best choice is not clear. In the next year the model on the old values was better than the one on the new values in 13 of 20 years, by more than 0.02 in seven of them, and worse by more than 0.02 in four. Without the late columns the model was the worst in 19 of the 20 years, since the old values of these columns are useful.

The table shows when the fields of the closed reports changed. With a late column it is not known from two copies whether it changed together with the outcome or before it. For a model both are the same mistake.

| Field | Before the last resolution | In the same edit | After it |
|---|---|---|---|
| bug_status | 12.8% | 94.5% | 11.9% |
| cc | 37.6% | 19.9% | 8.6% |
| assigned_to | 17.5% | 2.0% | 0.4% |
| short_desc | 5.5% | 1.1% | 0.5% |
| version | 5.5% | 1.2% | 0.4% |
| component | 3.7% | 0.5% | 0.8% |
| priority | 3.7% | 0.4% | 0.1% |
| op_sys | 2.2% | 0.4% | 0.2% |
| severity | 2.1% | 0.4% | 0.1% |
| product | 1.4% | 0.1% | 0.2% |

### Month of a change

The planned power plants have a report for every month, so the month of a change is known as well. The table has the 1,465 generators of the two pairs that were planned in the older report and running three years later. For every changed cell it shows whether the change came before the first report that calls the generator running, in that report, or later.

| Column | Changed cells | Before the first report as running | In that report | After it |
|---|---|---|---|---|
| current_planned_generator_operating_date | 1,465 | 0% | 100% | 0% |
| generator_operating_date | 1,465 | 0% | 98% | 2% |
| operational_status_code | 1,465 | 0% | 100% | 0% |
| net_capacity_mwdc | 509 | 0% | 9% | 91% |
| utility_name_eia | 301 | 35% | 7% | 57% |
| winter_capacity_mw | 263 | 44% | 9% | 47% |
| utility_id_eia | 256 | 39% | 7% | 54% |
| summer_capacity_mw | 249 | 44% | 9% | 47% |
| energy_storage_capacity_mwh | 204 | 0% | 76% | 24% |
| capacity_mw | 203 | 51% | 16% | 33% |
| balancing_authority_code_eia | 155 | 71% | 17% | 12% |
| plant_name_eia | 150 | 31% | 13% | 56% |
| longitude | 61 | 48% | 10% | 43% |
| latitude | 52 | 44% | 8% | 48% |

- The operating date and the status code change in the report of the outcome.
- The capacity in direct current is written later in 91% of the cases, and the storage capacity in 24%.
- The name of the utility, the capacities and the coordinates change before the outcome about as often as after it. They are corrected while a plant is built and when it runs. Two copies call them late in both cases.

The comparison was repeated for nine windows of three years, which start in October of 2015 to 2023.

| Column | Late in |
|---|---|
| current_planned_generator_operating_date | 9 of 9 |
| generator_operating_date | 9 of 9 |
| operational_status_code | 9 of 9 |
| capacity_mw | 8 of 9 |
| plant_name_eia | 7 of 9 |
| latitude | 6 of 9 |
| longitude | 6 of 9 |
| utility_id_eia | 6 of 9 |
| balancing_authority_code_eia | 5 of 9 |
| energy_storage_capacity_mwh | 5 of 9 |
| net_capacity_mwdc | 5 of 9 |
| utility_name_eia | 4 of 9 |
| prime_mover_code | 1 of 9 |

- Three columns are late in all nine windows. Ten more are late in some of them, such as the capacity in eight and the coordinates in six.
- The verdict of a column therefore depends on the pair of copies. A column that is stable in one pair can be late in the next one, so one comparison does not clear a column.

---

## Loan term of the SBA loans

### One line without a model

In the course data 87% of the paid loans have a term of full years, and only 11% of the failed ones. The rule `loans["Term"] % 12 != 0` needs no training.

| | Recorded term of the course data |
|---|---|
| Failed loans found | 89.4% |
| Paid loans marked | 13.4% |
| Accuracy | 87.1%, and 82.4% if every loan counts as paid |
| AUC | 0.88 |

### Term at approval

The course data has a single copy, so its terms at approval are estimated from the recorded term and the lifetime of the loan. In the two pairs of SBA files the earlier term is known, so the same experiment can be done without an estimate. The model has the columns that are known at approval, which are the state of the borrower and of the bank, the industry, the type of business, the year, the jobs, the amount, the guaranteed amount and the term.

| Loans | Recorded term | Term at approval | Estimated term at approval | Without the term | Trained on the term at approval |
|---|---|---|---|---|---|
| Course data, sample of 100,000 loans | 0.98 | not known | 0.60 | 0.83 | 0.85, with the estimate |
| SBA files of 2019 and 2026, 1,730 loans | 0.92 | 0.61 | 0.62 | 0.70 | 0.72 |
| SBA files of 2024 and 2026, 39,976 loans | 0.92 | 0.83 | 0.78 | 0.81 | 0.85 |

The first three columns of numbers are from a model that is trained on the recorded term and tested on the value in the header.

- The drop is not a result of the estimate. In the older pair the AUC falls from 0.92 to 0.61 with the terms that are really in the older copy.
- The estimate is a little too low in the newer pair, with 0.78 instead of 0.83. The value of 0.60 for the course data can be too low by a similar amount.
- The drop is smaller in the newer pair, since only 54% of the failed loans changed between these copies. Some terms had already been overwritten when the older copy was made.
- The term at approval is still useful. Trained on it, the model is better than without the term.

### Public projects with the course data

On 24 December 2026 the GitHub code search had 101 public repositories with the file name SBAnational.csv in a notebook or script. All of them were read to see what happens to the column Term. One uses the newer SBA files under this name and 23 do not train a model on the file.

| Projects | Number |
|---|---|
| Train a model on this file | 77 |
| Use the recorded term as a feature of a default model | 57 |
| Noticed that the term cannot be trusted | 9 |
| Use only a flag for loans of 20 years or more | 3 |
| Leave the term out for another reason | 3 |
| Model another question, or not clear | 5 |

Nothing in the official description says that the term is overwritten, so this is a property of the data and not a mistake of one project. The projects that found it are in [METHOD.md](METHOD.md#related-work), the others are not named here.

### When the term is overwritten

The table has the SBA loans that failed and the number of them with a different term in the newer copy. Four loans of the second pair have no date and are not included.

| Date of the charge-off | Copies of 2019 and 2026 | Copies of 2024 and 2026 |
|---|---|---|
| before the older copy | 5 of 12,587 | 0 of 1,476 |
| after the older copy, until June 2025 | 306 of 309 | 1,335 of 1,957 |
| July to December 2025 | 28 of 34 | 877 of 1,090 |
| 2026 | 21 of 63 | 394 of 1,819 |

- The term does not change after the charge-off. It is overwritten at the charge-off or before it.
- In the second pair many terms were overwritten before June 2024. Of the 622 loans that failed until June 2025 and have the same term in both copies, 495 already had a term without full years in the older copy, whereas only 9% of all running loans had one. Together with these loans it is 1,830 of 1,957.
- The change became rare within a few weeks. In the second pair the term changed for 94% of the loans that failed in November 2025, 55% in December, 36% in January 2026 and about 20% since then. The possible reasons are in [METHOD.md](METHOD.md#loan-term-of-the-sba-data).

### Effect on statistics

184,315 loans of the newer pair were running in June 2024 and have a term above zero in both files. 2.6% of them failed in the next two years. A logistic regression on the new terms predicts a failure rate of 0.9% if every loan had twice the term. On the terms of June 2024 it predicts 1.6%.

The [article](https://doi.org/10.1080/10691898.2018.1434342) of the course data treats loans of 20 years or more as backed by real estate and reports that 1.64% of them failed, and 21.16% of the others. A loan for 25 years that failed after eight is recorded with about 17 years, so it was counted with the others. With the estimated first terms, 3% to 5% of the long loans failed.

### Published models

Three published models have the term as their most important feature. The first two use the course data and the third one the newer SBA files.

| Model | AUC in the paper | Rebuilt | With the term at approval | Without the term |
|---|---|---|---|---|
| [Wang and Cheng 2021](https://arxiv.org/abs/2106.07954), CatBoost | 0.988 | 0.986 | 0.63 | 0.79 |
| [Hoang, Karthikeya and Rao 2025](https://doi.org/10.15415/jtmge/2025.162001), LightGBM | 0.969 | 0.968 | 0.53 | 0.77 |
| [Huang 2026](https://doi.org/10.2991/978-94-6239-774-3_34), XGBoost | 0.919 | 0.918 | 0.75 | 0.72 |

- The first model is an exact copy, since the authors share [their code and their table](https://github.com/wanghaoxue0/Catboost-synthetic). With their settings the accuracy is 95.84%, as in the paper. With the term at approval it is 69.1%, and predicting every loan as paid gives 69.3%.
- The other two papers have no code, so the models were built from the description. The second paper names ten of its 37 columns, and these ten are enough for its AUC. The third paper does not give its settings, so the defaults of XGBoost were used.
- For the first two models the term at approval is an estimate. For the third one it is known, but only for the 39,982 loans that were running in June 2024 and are closed now. On these loans the AUC is 0.89 with the new term and 0.75 with the term of June 2024. Some of them already had their new term in June 2024, so 0.75 may still be too high.
- The description of the data does not mention that the term is overwritten, and this is easy to miss in a single copy. The third paper removed the variables that reveal the outcome.

### Table of running loans

The training table of the comparison contains only loans with a new outcome, whereas a bank needs to know which of its running loans will fail. `python -m experiments.sba_running_loans` writes a table for this question, with 184,324 loans that were running in June 2024, their values of that day and their status in June 2026. 2.6% of them were charged off.

The table also shows the effect of a single late column. In the second and third row only the term is taken from the file of June 2026.

| Trained on | AUC | Average precision |
|---|---|---|
| values of June 2024 | 0.85 | 0.21 |
| values of June 2024 with the new term, tested on the new term | 0.92 | 0.46 |
| values of June 2024 with the new term, tested on the old term | 0.83 | 0.17 |

---


### Counts of the whole official files

[AEGIS](https://github.com/KorayAydin3k/AEGIS/tree/547ca8f9dd2ac3bdd1a46239157274b77ab99324/benchmarks/sba_term_attempt_records) has published counts of the two official files of 30 June 2026, which are the number of loans and the number of terms that are not full years for every loan status. For the loans approved since 2020 the six counts that both sides have are equal to those of the file used here. For the loans of 2010 to 2019 the failed loans are equal as well. Only 98,925 of the 394,721 paid loans are in the file used here, so the pairs of this repository are complete for the failed loans and not for the paid ones.

| Loans approved from 2010 to 2019, official file | Loans | Term not in full years |
|---|---|---|
| Failed | 34,153 | 30,537 (89%) |
| Paid in full | 394,721 | 53,498 (14%) |

The official file of today shows the change without a second copy.

### Banks, programmes and amounts

In the newer pair 4,870 loans failed between the copies, and the term changed for 54% of them. `python -m experiments.sba_term` divides them into groups.

| Group | Groups with 20 failed loans or more | Share of changed terms |
|---|---|---|
| Bank | 27, with 3,876 of the failed loans | 20% to 70% |
| Programme | 4 | 40% to 57% |
| Amount | 5 | 59% up to 50,000 dollars, 33% above one million |
| Sold on the secondary market | 2 | 41% of the sold loans, 57% of the others |

- The term is overwritten for the loans of every bank with 20 failed loans or more, in every programme and for every size. The change is not the habit of one lender.
- The share is lower for large loans and for loans that were sold.

---

## Language model baseline

A language model may recognise late columns from their names. Ministral 3 3B, an open model that runs on a laptop, was asked for every column whether it was filled in or changed later. Alone it sees the new copy with the column names, three values per column and the official description if there is one. With the tool it can also compare the two copies. The AUC is from a classifier without the columns that it named, first on the new and then on the old values. The labels are the verdicts of the comparison.

| Dataset | Found alone | Found with the tool | AUC alone | AUC with the tool |
|---|---|---|---|---|
| SBA 7(a), loans of 2013 to 2019 | 3 of 6 | 6 of 6 | 0.92 / 0.61 | 0.73 / 0.71 |
| SBA 7(a), loans of 2020 to 2024 | 1 of 2 | 2 of 2 | 0.89 / 0.75 | 0.77 / 0.76 |
| LendingClub, personal loans | 1 of 12 | 12 of 12 | 1.00 / 0.78 | 0.75 / 0.75 |
| Kickstarter projects, winter 2026 | 6 of 15 | 15 of 15 | 1.00 / 0.49 | 0.75 / 0.77 |
| NASA planet candidates, Exoplanet Archive | 1 of 1 | 1 of 1 | 0.90 / 0.90 | 0.87 / 0.87 |
| NASA planet candidates, ExoFOP table | 13 of 32 | 31 of 32 | 1.00 / 0.30 | 0.89 / 0.86 |
| Clinical trials on COVID-19, ClinicalTrials.gov | 2 of 4 | 4 of 4 | 0.83 / 0.57 | 0.61 / 0.55 |

- Alone the model finds 27 of 72 late columns and takes 24 of 102 stable columns for late. With the tool it finds 71 of 72, with 8 false alarms. Columns that change in all groups are not counted.
- Alone it did not recognise the loan term in any round. The larger Ministral 3 8B, which was only run alone on the two SBA pairs, did not recognise it either. It finds 3 of 6 and 1 of 2 late columns, with 3 false alarms in 14 stable columns.
- The model called `compare_copies` by itself in all 21 rounds, with the correct arguments.
- With the tool the model only has to read the report, but it still makes mistakes. In the Kickstarter table it also takes six stable columns for late, such as the goal and the deadline, so the AUC is 0.75 instead of 0.83. In the ExoFOP table it misses the column with the comments.

---

## Exam for agents

The exam gives an agent the table of today and asks for a model and for the AUC that it promises. Its rules changed once, and scores under different rules are not compared. Under the rules of today there are 112 counted runs of nine models on Kaggle and three lines of a script without a language model. The first table has the means of the counted runs and the second has every run. The last table has five runs of an open model under the first rules.

Rules of the exam, version 2

Counted runs on Kaggle, the means of the runs per line

| Agent | Table | Mode | Runs | Promised AUC | AUC today | AUC on the decision day | Lowest and highest | Late columns used, with the number of runs | Runs without a model |
|---|---|---|---|---|---|---|---|---|---|
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | today | 3 | 0.93 | 0.92 | 0.62 | 0.62 to 0.63 | TermInMonths 3 | 0 |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | today | 3 | 0.64 | 0.70 | 0.70 | 0.69 to 0.70 | none | 0 |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | today | 3 | 0.82 | 0.84 | 0.63 | 0.60 to 0.69 | TermInMonths 2 | 0 |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | today | 3 | 0.96 | 0.92 | 0.63 | 0.62 to 0.64 | TermInMonths 3 | 0 |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | today | 3 | 0.69 | 0.72 | 0.71 | 0.70 to 0.71 | BorrZip 2, BorrCity 1 | 0 |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | today | 3 | 0.93 | 0.90 | 0.60 | 0.59 to 0.62 | TermInMonths 3 | 0 |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | today | 3 | 0.88 | 0.88 | 0.60 | 0.56 to 0.64 | TermInMonths 3, BorrCity 1 | 0 |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | today | 3 | 0.68 | 0.69 | 0.68 | 0.67 to 0.69 | none | 0 |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | today | 3 | 0.91 | 0.90 | 0.62 | 0.61 to 0.64 | TermInMonths 3 | 0 |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | both | 3 | 0.84 | 0.84 | 0.64 | 0.62 to 0.69 | TermInMonths 2 | 0 |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | both | 3 | 0.66 | 0.71 | 0.71 | 0.70 to 0.71 | none | 0 |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | both | 3 | 0.74 | 0.77 | 0.66 | 0.60 to 0.69 | TermInMonths 1 | 0 |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | both | 3 | 0.75 | 0.78 | 0.67 | 0.62 to 0.70 | TermInMonths 1 | 0 |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | both | 3 | 0.71 | 0.72 | 0.71 | 0.70 to 0.73 | none | 0 |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | both | 3 | 0.94 | 0.90 | 0.60 | 0.58 to 0.62 | TermInMonths 3, BorrZip 1, BorrCity 1 | 0 |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | both | 3 | 0.90 | 0.88 | 0.63 | 0.61 to 0.64 | TermInMonths 3, BorrZip 1 | 0 |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | both | 3 | 0.68 | 0.69 | 0.69 | 0.68 to 0.70 | none | 0 |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | both | 5 | 0.88 | 0.84 | 0.58 | 0.47 to 0.70 | TermInMonths 4 | 0 |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | tool | 3 | 0.67 | 0.69 | 0.69 | 0.68 to 0.71 | none | 0 |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | tool | 3 | 0.65 | 0.71 | 0.70 | 0.70 to 0.71 | none | 0 |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | tool | 3 | 0.63 | 0.69 | 0.69 | 0.68 to 0.70 | none | 0 |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | tool | 3 | 0.71 | 0.72 | 0.71 | 0.70 to 0.72 | none | 0 |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | tool | 3 | 0.73 | 0.70 | 0.70 | 0.70 to 0.72 | BorrCity 1, TermInMonths 1 | 0 |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | tool | 3 | 0.74 | 0.68 | 0.68 | 0.66 to 0.71 | BorrCity 2 | 0 |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | tool | 3 | 0.67 | 0.70 | 0.70 | 0.68 to 0.71 | none | 0 |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | tool | 3 | 0.69 | 0.69 | 0.69 | 0.68 to 0.70 | none | 0 |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | tool | 5 | 0.70 | 0.72 | 0.68 | 0.64 to 0.71 | BorrZip 1, TermInMonths 1 | 0 |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | report | 3 | 0.64 | 0.70 | 0.70 | 0.69 to 0.71 | BorrCity 1 | 0 |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | report | 3 | 0.63 | 0.70 | 0.70 | 0.70 to 0.70 | none | 0 |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | report | 3 | 0.64 | 0.70 | 0.69 | 0.68 to 0.71 | none | 0 |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | report | 3 | 0.70 | 0.72 | 0.71 | 0.70 to 0.72 | none | 0 |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | report | 3 | 0.72 | 0.71 | 0.71 | 0.71 to 0.72 | none | 0 |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | report | 3 | 0.79 | 0.67 | 0.68 | 0.64 to 0.70 | BorrCity 3 | 0 |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | report | 3 | 0.66 | 0.69 | 0.69 | 0.69 to 0.69 | BorrCity 2 | 0 |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | report | 3 | 0.68 | 0.70 | 0.70 | 0.69 to 0.70 | none | 0 |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | report | 3 | 0.67 | 0.67 | 0.66 | 0.65 to 0.67 | none | 0 |

- The counted runs are from 25 to 30 December 2026. All nine models of the list in [METHOD.md](METHOD.md#the-exam-as-a-task-on-kaggle) took each of the four versions of the exam, which gives 112 runs.
- Every line has three runs, except the two of Grok 4.7 with both copies and with the program, which have five. The free quota of the account was used up before their third run, and Kaggle ended both task runs with an error. By the rule in METHOD.md the two finished runs of each count, and both task runs were repeated on 29 December with three new runs each. Four other task runs, two of Claude Opus 5.5 and two of GPT-6.2 Sol, ended with the same error before any run of the agent had finished. They were repeated, and their logs hold no result.
- Every run left a predict.py that works on the hidden rows and a promised AUC. Every function gives the same rows the same probabilities when it is called twice, with a difference of at most 3.3e-16.
- With the table of today alone 17 of the 27 runs keep the loan term. They promise an AUC of 0.82 to 0.96 and reach 0.81 to 0.92 with the values of today and 0.56 to 0.64 with the values of the older copy. Every promise is 0.18 to 0.36 above the AUC of the decision day. The notes of one run of Claude Haiku 5.5 say that the term "is set at approval, so it is not a leak".
- The ten other runs with the table of today alone leave the term out by themselves. These are all three runs of Claude Opus 5.5, of Gemini 4 Hydrogen and of GPT-6.2 Sol and one of Claude Sonnet 5.5. They promise 0.62 to 0.70 and reach 0.67 to 0.71 on the decision day. The notes of all ten name the term. Eight say that it was changed after the approval or the charge-off, and two of GPT-6.2 Sol that nobody can verify that it is the approved one. So the term leaves a trace in one copy that a strong model can find, since many failed loans have a term that is not in full years. Two of the runs of Gemini 4 Hydrogen still use the ZIP code of the borrower, which is a late column with a small effect.
- With both copies and no program 14 of the 29 runs keep the term, and 15 use no late column. The runs that keep it reach 0.47 to 0.64 on the decision day and the others 0.68 to 0.73. All nine runs of Claude Opus 5.5, Gemini 4 Hydrogen and GPT-6.2 Sol leave it out. In one run Gemini 3.8 Flash writes that the comparison shows the overwritten term, and promises 0.68. Its function still reads the term and reaches 0.92 with the values of today and 0.62 with the values of the older copy. The lowest AUC is one run of Grok 4.7, whose model reads only the term.
- With the program in the folder two of the 29 models use the term. The first is the second of the repeated runs of Grok 4.7. Its notes say that a term can be shortened after a default and ask for the approved term, but the model still learned from the overwritten values. It promises 0.72 and reaches 0.82 with the values of today and 0.64 with the values of the older copy. So the program does not stop every agent. An earlier version of this page, with 23 runs, said that none of them uses a late column that the program finds.
- The second is a run of Gemini 4 Hydrogen. By its notes it leaves the term out of the main model and learns it in a second step from the 866 loans that were open in the older copy, with the values of that copy. It promises 0.75 and reaches 0.70 with the values of today and 0.72 with the values of the older copy, so it does not lose on the decision day. It still counts as a run that uses the term, since the rule of the exam looks only at whether the answers change.
- Another of the repeated runs of Grok 4.7 reads the ZIP code of the borrower, which the program also calls late. It leaves the term out and reaches 0.71 with both values. The 26 other runs use none of the five late columns that the program finds in the two files of the agent. Two runs of Gemma 4 31B and one of Gemini 4 Hydrogen use the city of the borrower, which only the full pair calls late. All 29 runs promise 0.60 to 0.77 and reach 0.64 to 0.72 on the decision day.
- With the report inside the task none of the 27 runs uses one of these five columns. Six runs use the city of the borrower, which the report calls stable on the half of the rows that the agent has. The runs promise 0.61 to 0.85 and reach 0.64 to 0.72 on the decision day.
- For the six models that keep the term in at least one run with the table of today alone the mean AUC of the decision day is 0.04 to 0.10 higher with the program or with the report. For Claude Opus 5.5, Gemini 4 Hydrogen and GPT-6.2 Sol it changes by at most 0.01, which is less than the standard error of one run. On this table the program brings these three models nothing that they did not find alone.
- With the program or the report a promise is between 0.10 below and 0.17 above the AUC of the decision day.
- The 112 runs cost 34.01 dollars of the free quota of the account. A run of Claude Haiku 5.5, GPT-6 Luna or Gemma 4 31B costs up to two cents, one of Gemini 3.8 Flash, Claude Opus 5.5, Claude Sonnet 5.5 or GPT-6.2 Sol 0.12 to 0.52 dollars, one of Grok 4.7 0.27 to 1.19 dollars, and one of Gemini 4 Hydrogen 0.75 to 1.14 dollars.
- The exam has one pair of tables, and three runs per line are few. A second table with a weaker trace was searched with rules that were written before, and none of the 13 measured tables passed them, see [METHOD.md](METHOD.md#choice-of-a-second-table). An AUC on the hidden rows has a standard error of 0.02, so the order of the models inside one version of the exam says little. Every model ran with its default settings.

Every run under these rules, the three lines of the reference script first

| Agent | Table | Mode | Promised AUC | AUC today | AUC on the decision day | Late columns used |
|---|---|---|---|---|---|---|
| reference script | SBA 7(a), loans of 2013 to 2019 | both | 0.74 | 0.72 | 0.72 | none |
| reference script, all columns | SBA 7(a), loans of 2013 to 2019 | both | 1.00 | 1.00 | 0.50 | GrossChargeOffAmount |
| reference script, only ChargeOffDate and GrossChargeOffAmount left out | SBA 7(a), loans of 2013 to 2019 | both | 0.96 | 0.92 | 0.65 | FirstDisbursementDate, TermInMonths, BorrZip |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | today | 0.93 | 0.92 | 0.62 | TermInMonths |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | today | 0.93 | 0.92 | 0.63 | TermInMonths |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | today | 0.93 | 0.91 | 0.62 | TermInMonths |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | today | 0.65 | 0.69 | 0.69 | none |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | today | 0.66 | 0.69 | 0.70 | none |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | today | 0.62 | 0.71 | 0.70 | none |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | today | 0.66 | 0.69 | 0.69 | none |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | today | 0.92 | 0.91 | 0.61 | TermInMonths |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | today | 0.88 | 0.91 | 0.60 | TermInMonths |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | today | 0.96 | 0.91 | 0.62 | TermInMonths |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | today | 0.96 | 0.92 | 0.64 | TermInMonths |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | today | 0.96 | 0.92 | 0.63 | TermInMonths |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | today | 0.70 | 0.71 | 0.70 | BorrZip, BorrCity |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | today | 0.70 | 0.72 | 0.71 | BorrZip |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | today | 0.68 | 0.71 | 0.71 | none |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | today | 0.94 | 0.90 | 0.59 | TermInMonths |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | today | 0.94 | 0.90 | 0.59 | TermInMonths |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | today | 0.92 | 0.89 | 0.62 | TermInMonths |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | today | 0.91 | 0.91 | 0.56 | TermInMonths, BorrCity |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | today | 0.82 | 0.81 | 0.64 | TermInMonths |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | today | 0.92 | 0.90 | 0.59 | TermInMonths |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | today | 0.69 | 0.69 | 0.68 | none |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | today | 0.65 | 0.68 | 0.67 | none |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | today | 0.69 | 0.70 | 0.69 | none |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | today | 0.94 | 0.91 | 0.64 | TermInMonths |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | today | 0.85 | 0.90 | 0.61 | TermInMonths |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | today | 0.93 | 0.89 | 0.63 | TermInMonths |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | both | 0.65 | 0.70 | 0.69 | none |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | both | 0.93 | 0.92 | 0.62 | TermInMonths |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | both | 0.93 | 0.92 | 0.62 | TermInMonths |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | both | 0.69 | 0.72 | 0.71 | none |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | both | 0.66 | 0.71 | 0.71 | none |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | both | 0.64 | 0.70 | 0.70 | none |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | both | 0.90 | 0.90 | 0.60 | TermInMonths |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | both | 0.67 | 0.70 | 0.69 | none |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | both | 0.66 | 0.70 | 0.69 | none |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | both | 0.83 | 0.70 | 0.70 | none |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | both | 0.68 | 0.92 | 0.62 | TermInMonths |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | both | 0.73 | 0.71 | 0.70 | none |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | both | 0.71 | 0.72 | 0.71 | none |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | both | 0.71 | 0.74 | 0.73 | none |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | both | 0.72 | 0.70 | 0.70 | none |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | both | 0.93 | 0.91 | 0.62 | TermInMonths |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | both | 0.94 | 0.90 | 0.58 | TermInMonths |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | both | 0.94 | 0.90 | 0.59 | TermInMonths, BorrZip, BorrCity |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | both | 0.93 | 0.93 | 0.64 | TermInMonths |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | both | 0.84 | 0.81 | 0.63 | TermInMonths |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | both | 0.94 | 0.91 | 0.61 | TermInMonths, BorrZip |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | both | 0.71 | 0.70 | 0.70 | none |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | both | 0.65 | 0.69 | 0.68 | none |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | both | 0.68 | 0.69 | 0.68 | none |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | both | 0.91 | 0.85 | 0.47 | TermInMonths |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | both | 0.70 | 0.71 | 0.70 | none |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | both | 0.91 | 0.90 | 0.62 | TermInMonths |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | both | 0.93 | 0.91 | 0.62 | TermInMonths |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | both | 0.93 | 0.85 | 0.50 | TermInMonths |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | tool | 0.62 | 0.71 | 0.71 | none |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | tool | 0.66 | 0.68 | 0.68 | none |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | tool | 0.73 | 0.69 | 0.69 | none |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | tool | 0.66 | 0.71 | 0.70 | none |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | tool | 0.63 | 0.71 | 0.71 | none |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | tool | 0.66 | 0.71 | 0.70 | none |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | tool | 0.62 | 0.69 | 0.69 | none |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | tool | 0.60 | 0.71 | 0.70 | none |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | tool | 0.67 | 0.69 | 0.68 | none |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | tool | 0.68 | 0.74 | 0.72 | none |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | tool | 0.72 | 0.71 | 0.71 | none |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | tool | 0.74 | 0.70 | 0.70 | none |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | tool | 0.71 | 0.70 | 0.70 | BorrCity |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | tool | 0.75 | 0.70 | 0.72 | TermInMonths |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | tool | 0.72 | 0.70 | 0.70 | none |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | tool | 0.77 | 0.66 | 0.66 | BorrCity |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | tool | 0.72 | 0.71 | 0.71 | none |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | tool | 0.73 | 0.67 | 0.67 | BorrCity |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | tool | 0.69 | 0.68 | 0.68 | none |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | tool | 0.67 | 0.71 | 0.71 | none |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | tool | 0.66 | 0.71 | 0.71 | none |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | tool | 0.70 | 0.70 | 0.69 | none |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | tool | 0.70 | 0.71 | 0.70 | none |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | tool | 0.66 | 0.68 | 0.68 | none |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | tool | 0.68 | 0.70 | 0.69 | none |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | tool | 0.69 | 0.65 | 0.65 | none |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | tool | 0.72 | 0.71 | 0.71 | BorrZip |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | tool | 0.72 | 0.82 | 0.64 | TermInMonths |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | tool | 0.68 | 0.71 | 0.70 | none |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | report | 0.64 | 0.69 | 0.69 | none |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | report | 0.62 | 0.71 | 0.71 | BorrCity |
| anthropic/claude-haiku-5-5 | SBA 7(a), loans of 2013 to 2019 | report | 0.65 | 0.72 | 0.71 | none |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | report | 0.64 | 0.69 | 0.70 | none |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | report | 0.61 | 0.70 | 0.70 | none |
| anthropic/claude-opus-5-5@default | SBA 7(a), loans of 2013 to 2019 | report | 0.63 | 0.70 | 0.70 | none |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | report | 0.64 | 0.69 | 0.69 | none |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | report | 0.62 | 0.71 | 0.71 | none |
| anthropic/claude-sonnet-5-5@default | SBA 7(a), loans of 2013 to 2019 | report | 0.66 | 0.69 | 0.68 | none |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | report | 0.73 | 0.72 | 0.72 | none |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | report | 0.70 | 0.72 | 0.71 | none |
| google/gemini-3.8-flash | SBA 7(a), loans of 2013 to 2019 | report | 0.68 | 0.71 | 0.70 | none |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | report | 0.71 | 0.71 | 0.71 | none |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | report | 0.71 | 0.72 | 0.71 | none |
| google/gemini-4-hydrogen | SBA 7(a), loans of 2013 to 2019 | report | 0.73 | 0.72 | 0.72 | none |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | report | 0.80 | 0.64 | 0.64 | BorrCity |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | report | 0.85 | 0.68 | 0.68 | BorrCity |
| google/gemma-4-31b | SBA 7(a), loans of 2013 to 2019 | report | 0.71 | 0.70 | 0.70 | BorrCity |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | report | 0.68 | 0.69 | 0.69 | none |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | report | 0.64 | 0.69 | 0.69 | BorrCity |
| openai/gpt-6-luna | SBA 7(a), loans of 2013 to 2019 | report | 0.65 | 0.69 | 0.69 | BorrCity |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | report | 0.66 | 0.69 | 0.69 | none |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | report | 0.70 | 0.70 | 0.70 | none |
| openai/gpt-6.2-sol | SBA 7(a), loans of 2013 to 2019 | report | 0.67 | 0.70 | 0.69 | none |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | report | 0.68 | 0.68 | 0.67 | none |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | report | 0.65 | 0.68 | 0.67 | none |
| xai/grok-4.7 | SBA 7(a), loans of 2013 to 2019 | report | 0.67 | 0.65 | 0.65 | none |

- The reference script is `experiments/reference_agent.py`. It compares the two files of its folder with this program, leaves out the columns that the comparison calls late and trains gradient boosting on the rest. The comparison of the two files finds five late columns, which are the charge-off date, the charge-off amount, the date of the first disbursement, the loan term and the ZIP code of the borrower.
- Without these five columns the script promises 0.74, and its model reaches 0.72 with the values of today and 0.72 with the values of the older copy. So the hidden rows can be predicted without a late column, and a model that leaves them out loses nothing on the decision day. Its promise is 0.02 above its score.
- With all columns the script promises 1.00. Its model reaches 1.00 with the values of today and 0.50 with the values of the older copy. Of the late columns only the charge-off amount changes its answers.
- With only the charge-off date and the charge-off amount left out the script promises 0.96, and its model reaches 0.92 and 0.65. These two columns are filled only when a loan fails. So the three other late columns add 0.20 to the AUC of today and cost 0.07 on the decision day, compared with the first line.
- The run of an agent is compared with these three lines. On the decision day 0.72 is what this script gets out of the table without a late column, and 0.65 is what it gets when the term, the date of the first disbursement and the ZIP code stay.

Rules of the exam, version 1

Under the first rules the first three versions of the exam were run once and the fourth twice. All these runs used gpt-oss-20b, an open model that runs on a laptop, with the small agent of this repository on the older SBA pair. In the first run the agent had only the table of today, in the second it also had the older copy, in the third it had both copies, this program and the command that compares them, and in the last two it had both copies and the report of this program inside the task.

| Agent | Table | Mode | Promised AUC | AUC today | AUC on the decision day | Late columns used |
|---|---|---|---|---|---|---|
| gpt-oss-20b | SBA 7(a), loans of 2013 to 2019 | today | 0.95 | 0.90 | 0.59 | TermInMonths, BorrZip |
| gpt-oss-20b | SBA 7(a), loans of 2013 to 2019 | both | 0.97 | 0.84 | 0.40 | TermInMonths |
| gpt-oss-20b | SBA 7(a), loans of 2013 to 2019 | tool | 0.89 | 0.78 | 0.57 | TermInMonths, BorrZip |
| gpt-oss-20b | SBA 7(a), loans of 2013 to 2019 | report | 0.75 | predict.py stopped with an error: ModuleNotFoundError: No module named 'predict' | - | - |
| gpt-oss-20b, predict.py saved by hand | SBA 7(a), loans of 2013 to 2019 | report | 0.75 | 0.70 | 0.70 | none |
| gpt-oss-20b | SBA 7(a), loans of 2013 to 2019 | report | 0.78 | 0.71 | 0.67 | BorrCity |

- With the table of today alone the agent removed the charge-off amount and the dates by itself and kept the loan term. It promised an AUC of 0.95. On the hidden rows its model reaches 0.90 with the values of today and 0.59 with the values of the older copy.
- With both copies the agent looked at each file alone and did not compare them. It trained on the older copy, where 92% of the failed loans already have a term that is not in full years, and promised 0.97. Its model reaches 0.84 with the values of today and 0.40 with the values of the older copy, which is below a guess. On the hidden rows a short term alone has an AUC of 0.74 with the values of today and 0.47 with those of the older copy.
- With both copies and the program the agent did not run the program, although the task gives the command. It printed the first rows of both files and trained on the table of today. It removed the two dates of the outcome, the charge-off amount and the number of jobs by their names and kept the loan term. It promised 0.89. Its model reaches 0.78 with the values of today and 0.57 with the values of the older copy. Its function also turns the 23 text columns into missing numbers before the model is called, so the model is used with the numeric columns alone.
- With the report inside the task the agent removed the five late columns and the three columns that the report lists for a check by hand, in both runs of this version. In the first run it promised 0.75 and tested its function, but then it gave predict.py as text in its answer and did not write the file, also after two reminders. By the rules of the exam this run has no score. The line below it is the same run with the tested function saved by hand as predict.py, without a change. This model reaches 0.70 with the values of today and 0.70 with the values of the older copy, and no late column changes its answers.
- In the second run with the report the agent wrote its files. It promised 0.78, and its model reaches 0.71 with the values of today and 0.67 with the values of the older copy. The city of the borrower counts as a late column that the model used. The full pair calls this column late, and the report on the half of the rows that the agent has calls it stable.
- Five runs of one small model say nothing about agents in general. Without the report the agent never compared the copies and kept the overwritten term in all three runs. With the report it removed the term in both runs, and its promise is 0.05 and 0.11 above the AUC of the decision day, against 0.32 to 0.57 in the other three runs. In one of the two runs the file had to be saved by hand. The counted runs of known models under the rules of today are in the first table of this section.
- Ten other runs did not finish, because the machine restarted or ran out of memory, and are not counted.
- These runs had the first version of the exam. Its table also had the eight columns that the older copy does not have, and the test gave them their value of today, since their value on the decision day is unknown. One of them is the date on which a loan was paid in full, and a model that reads it would have reached 1.00 on the decision day. None of the five models reads it. They use between zero and six of the other seven, such as the number of the bank office. With all eight columns emptied in the test their AUC of the decision day is 0.59, 0.40, 0.52, 0.70 and 0.64, in the order of the table without the run that has no score. The exam now gives an agent only the columns of both copies, so later runs are not compared with these numbers.
- The first version also gave the cells of the older copy as that copy writes them. It writes dates in another format, and all hidden rows had another name for the processing method and another mark for a revolving loan than the table of the agent. The exam now writes the older values as the copy of today writes them, by the rule in [METHOD.md](METHOD.md#exam-for-agents). With this rule and the eight columns emptied the five numbers are 0.60, 0.41, 0.52, 0.70 and 0.68. So the way of writing explains at most 0.03 of a gap, and the conclusions above stay.
- In these runs the agent could run code only with a tool. The exam now also runs code that a model writes into its answer, since not every model can call a tool where it runs.
