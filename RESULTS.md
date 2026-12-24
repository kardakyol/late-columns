# Results

All numbers come from the JSON files in results/, the tables are printed with `python -m experiments.print_tables`. The addresses of the copies are in experiments/datasets.json.

---

## Late columns found

Every column was labelled as late or not before the first run, the labels are in labels/. The threshold of the method was chosen on the SBA and LendingClub data, so LendingClub is not an independent test and SBA has no labels. The rule for tables with many columns was added after the first twelve pairs were known, see [METHOD.md](METHOD.md#tables-with-many-columns), so only the two NFL pairs are a first run of the current method.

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
| All pairs | | | 199 of 237 | 12 of 321 |

### Labels of the Bondora loans

The labels of Bondora are independent of this project. The benchmark [PaMIR](https://github.com/zypl-ai/pamir) removes 31 columns that a lender does not know on the day of the decision and keeps 46. The first run found 68 of the 85 late columns in these three pairs and showed two mistakes in the method. The table has the numbers after the corrections.

Nine of the eleven missed columns are the three amounts that investors offered before a loan was paid out. They never change afterwards, so they cannot be found by comparing copies. The tenth is a column that Bondora stopped updating in 2018. The last one is the principal written off, which changed for 41 of 2,840 defaulted loans in the first pair and is found in the other two.

### Labels from official descriptions

The complaints and the World Bank loans were added after the first corrections. Their labels were written from the official descriptions of the [CFPB](https://github.com/cfpb/api/blob/b9cd0b7cc49ae2e76178982bbd0b75a192872526/ccdb/fields.html) and of the [World Bank](https://github.com/ritwikrathore/smartquery/blob/1b0d01ee30fe396c0ae71d752f763d5d261f8671/assets/database_metadata.json). The first run found 4 of 4 and 8 of 15 late columns, and with the rule for many columns it is 7 of 15. The World Bank file could not be read at first, see [METHOD.md](METHOD.md#labels).

Four of the eight missed World Bank columns changed for 1% of the loans or fewer in more than four years. The other four change mostly while a loan is being paid out. Almost all loans with a new outcome were paid back and only 16 were cancelled, which is too few for a verdict.

The NFL games are the last table that was added, and nothing was corrected after the first run. The missed columns are the date and the weekday of a game, the days of rest, the roof and the two coaches. They changed for at most seven games of a season, and the coaches for none.

### Other missed columns and false alarms

- Eight columns of the other datasets were missed. Seven of them changed in at most 22 rows with a new outcome, three of these in none. The eighth is the modification date of the ExoFOP table, which changed in every row.
- Kickstarter updates the exchange rate only while a project is running. It was labelled as not late, so it counts as a false alarm.
- In the first Bondora pair half of the running loans have a smaller number of earlier debts in the new copy, and none has a larger one.
- The company name is a false alarm in the complaints. Green Tree became Ditech and OneWest became CIT Bank between the copies, and Green Tree had more open complaints than others.
- The clinical trials are not in this table. The change of their number of patients was known before the first run, so the test would not be fair.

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

- With all columns the AUC on the new values is the highest in every pair, but on the old values it is close to 0.5 in 11 of the 17 pairs. The loans of the World Bank are missing here, since only 16 of them had a bad outcome.
- These values close to 0.5 are the worst case. One late column that reveals the outcome is enough for them, such as the amount charged off or the score of a game, and most people would remove it because of its name. The loan term shows the effect of a single column that nobody would remove by its name, see [below](#term-at-approval).
- Training on the old values gives the best AUC in 15 of the 17 pairs. In eight of them the intervals do not overlap, in the others the difference may be due to chance. Removing a column also removes what was already known, such as the amount that a project had collected by that day.
- A single copy is sometimes enough. In the older SBA pair targetleak also finds the loan term, and for ExoFOP its choice is better than removing all late columns. In the newer SBA pair it misses the term, and the AUC is 0.92 on the new values and 0.81 on the old values. On LendingClub it finds 4 of the 12 late columns, and the AUC is 0.99 on the new values and 0.72 on the old values. The two larger Bondora pairs are similar.
- The rule for open rows finds the default date and the recoveries of the Bondora loans, which are empty until the outcome. In 13 of the 17 pairs the AUC on the old values stays the same within 0.01, because most late columns have a value before the outcome.
- With the columns that PaMIR keeps, the AUC is 0.80, 0.81 and 0.80 in the three Bondora pairs, on the new and on the old values. Without the columns found by the comparison it is 0.82 in all three, and no knowledge about the columns is needed.
- The two seasons of the NFL are small. On 1 September, before the first game, a model with an AUC of 0.59 or 0.55 is close to guessing. With the final table it seems to be perfect, since the result of the game is in it.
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

- In no pair does another changed column know more about the outcome in its new value. This is a check of the verdicts that needs no labels, and it found no harmful column that the method had missed.
- Many late columns know no more than before, for example 11 of the 15 of the last Kickstarter pair. The amount that a project had collected on the day of the old copy already said almost everything. These columns are not harmful alone, but their new value does not exist on the day of the prediction.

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
