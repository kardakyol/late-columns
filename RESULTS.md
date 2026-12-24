# Results

All numbers come from the JSON files in results/, the tables are printed with `python -m experiments.print_tables`. The addresses of the copies are in experiments/datasets.json.

---

## Late columns found

Every column was labelled as late or not before the first run, the labels are in labels/. The threshold of the method was chosen on the SBA and LendingClub data, so LendingClub is not an independent test and SBA has no labels.

| Dataset | Old copy | New copy | Late columns found | False alarms |
|---|---|---|---|---|
| LendingClub, personal loans (used for the threshold) | 2013-08 | 2014-11 | 12 of 12 | 0 of 28 |
| LendingClub, later copies (used for the threshold) | 2015-07 | 2016-05 | 13 of 14 | 0 of 29 |
| Kickstarter projects | 2026-11-16 | 2026-12-14 | 11 of 13 | 3 of 22 |
| Kickstarter projects | 2025-05-12 | 2025-06-12 | 12 of 13 | 3 of 22 |
| Kickstarter projects | 2023-11-16 | 2023-12-14 | 9 of 11 | 3 of 17 |
| NASA planet candidates, Exoplanet Archive | 2025-10-04 | 2026-11-16 | 1 of 1 | 0 of 11 |
| NASA planet candidates, ExoFOP | 2021-08-18 | 2026-11-26 | 12 of 13 | 1 of 12 |
| Bondora, P2P loans (labels of PaMIR) | 2016-07-28 | 2017-06-04 | 22 of 25 | 2 of 45 |
| Bondora, P2P loans (labels of PaMIR) | 2017-06-04 | 2018-08-19 | 27 of 30 | 0 of 45 |
| Bondora, P2P loans (labels of PaMIR) | 2018-08-19 | 2021-07-01 | 26 of 30 | 0 of 45 |
| Complaints about banks, CFPB | 2015-07-16 | 2015-09-21 | 4 of 4 | 1 of 9 |
| Loans of the World Bank, IBRD | 2022-07-31 | 2026-10-31 | 8 of 15 | 0 of 16 |

### Labels of the Bondora loans

The labels of Bondora are independent of this project. The benchmark [PaMIR](https://github.com/zypl-ai/pamir) removes 31 columns that a lender does not know on the day of the decision and keeps 46. The first run found 68 of the 85 late columns in these three pairs and showed two mistakes in the method. The table has the numbers after the corrections, which did not change the results of the other datasets.

Nine of the ten missed columns are the three amounts that investors offered before a loan was paid out. They never change afterwards, so they cannot be found by comparing copies. The tenth is a column that Bondora stopped updating in 2018.

### Labels from official descriptions

The complaints and the World Bank loans were added after the method was fixed. Their labels were written from the official descriptions of the [CFPB](https://github.com/cfpb/api/blob/b9cd0b7cc49ae2e76178982bbd0b75a192872526/ccdb/fields.html) and of the [World Bank](https://github.com/ritwikrathore/smartquery/blob/1b0d01ee30fe396c0ae71d752f763d5d261f8671/assets/database_metadata.json), and the numbers are from the first run. The World Bank file could not be read at first, see [METHOD.md](METHOD.md#labels).

Four of the seven missed World Bank columns changed for 1% of the loans or fewer in more than four years. The other three change mostly while a loan is being paid out. Almost all loans with a new outcome were paid back and only 16 were cancelled, which is too few for a verdict.

### Other missed columns and false alarms

- Seven columns of the other datasets were missed. Six of them changed in 22 rows or fewer, three of these in none. The seventh is the modification date of the ExoFOP table, which changed in every row.
- Kickstarter updates the exchange rate only while a project is running. It was labelled as not late, so it counts as a false alarm.
- In the first Bondora pair half of the running loans have a smaller number of earlier debts in the new copy, and none has a larger one.
- The company name is a false alarm in the complaints. Green Tree became Ditech and OneWest became CIT Bank between the copies, and Green Tree had more open complaints than others.
- The clinical trials are not in this table. The change of their number of patients was known before the first run, so the test would not be fair.

---

## Model effect

Every cell has the AUC on the new values and the AUC of the same model on the old values, which are the ones available before the outcome. The rows are the ones that got their outcome between the copies. [targetleak](https://github.com/ShriyansBharuka/TargetLeak) is a tool for a single copy that looks for columns that predict the outcome too well.

| Dataset | Rows | All columns | Without targetleak findings | Without late columns | Old values |
|---|---|---|---|---|---|
| SBA 7(a), loans of 2013 to 2019 | 1,732 | 1.00 / 0.49 | 0.72 / 0.71 | 0.72 / 0.70 | 0.72 |
| SBA 7(a), loans of 2020 to 2024 | 39,982 | 1.00 / 0.51 | 0.92 / 0.81 | 0.79 / 0.79 | 0.84 |
| LendingClub, personal loans | 14,048 | 1.00 / 0.77 | 0.99 / 0.72 | 0.75 / 0.75 | 0.83 |
| LendingClub, personal loans, later copies | 4,487 | 0.99 / 0.67 | 0.99 / 0.68 | 0.66 / 0.66 | 0.78 |
| Kickstarter projects, winter 2026 | 1,114 | 1.00 / 0.49 | 0.89 / 0.88 | 0.83 / 0.84 | 0.99 |
| Kickstarter projects, spring 2025 | 1,992 | 1.00 / 0.49 | 0.96 / 0.83 | 0.83 / 0.82 | 0.98 |
| Kickstarter projects, winter 2023 | 299 | 1.00 / 0.47 | 0.84 / 0.84 | 0.95 / 0.95 | 0.98 |
| NASA planet candidates, Exoplanet Archive | 250 | 0.92 / 0.90 | 0.90 / 0.90 | 0.90 / 0.91 | 0.91 |
| NASA planet candidates, ExoFOP table | 908 | 1.00 / 0.47 | 0.96 / 0.94 | 0.89 / 0.86 | 0.96 |
| Clinical trials on COVID-19, ClinicalTrials.gov | 680 | 0.82 / 0.60 | 0.61 / 0.54 | 0.61 / 0.55 | 0.61 |
| Bondora, P2P loans, 2016 to 2017 | 4,595 | 1.00 / 0.50 | 0.83 / 0.82 | 0.82 / 0.81 | 0.90 |
| Bondora, P2P loans, 2017 to 2018 | 8,009 | 1.00 / 0.50 | 0.98 / 0.74 | 0.82 / 0.82 | 0.91 |
| Bondora, P2P loans, 2018 to 2021 | 19,658 | 1.00 / 0.50 | 1.00 / 0.68 | 0.82 / 0.82 | 0.90 |
| Complaints about banks, CFPB | 3,018 | 0.75 / 0.73 | 0.74 / 0.72 | 0.71 / 0.71 | 0.72 |
| Crunchbase, startups | 2,943 | 0.80 / 0.75 | 0.71 / 0.65 | 0.59 / 0.58 | 0.76 |

- With all columns the AUC on the new values is the highest in every pair, but on the old values it is close to 0.5 in nine of the fifteen pairs. The loans of the World Bank are missing here, since only 16 of them had a bad outcome.
- Training on the old values gives the best AUC in fourteen of the fifteen pairs. In the older SBA pair, the first NASA table, the clinical trials and the startups the difference may be due to chance. In the complaints the new values are ahead by 0.01, which may also be due to chance, since only 116 of these customers received money. Removing a column also removes what was already known, such as the amount that a project had collected by that day.
- A single copy is sometimes enough. In the older SBA pair targetleak also finds the loan term, and for ExoFOP its choice is better than removing all late columns. In the newer SBA pair it misses the term, and the AUC is 0.92 on the new values and 0.81 on the old values. On LendingClub it finds 4 of the 12 late columns, and the AUC is 0.99 on the new values and 0.72 on the old values. The two larger Bondora pairs are similar.
- With the columns that PaMIR keeps, the AUC is 0.80, 0.81 and 0.80 in the three Bondora pairs, on the new and on the old values. Without the columns found by the comparison it is 0.82 in all three, and no knowledge about the columns is needed.
- The startups of Crunchbase have no labels, since the pair was run once before any label was written. Their four late columns are the funding amount, the number of funding rounds, the date of the last round and the founding date. The effect is small, since the AUC is 0.80 on the new values and 0.75 on the old values. Without the late columns it is 0.59, because the funding that was already known is removed as well.
- The clinical trials confirm a published result. When a trial ends, the planned number of patients is replaced by the actual one. An [audit of 154,421 trials](https://neurips.cc/virtual/2026/163735), a poster at NeurIPS 2026, reports an AUC of 0.85 with the actual number and 0.70 without it. The comparison finds the same column from two old downloads, and the AUC falls from 0.82 to 0.61.

---

## Loan term of the SBA loans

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

A language model may recognise late columns from their names. Ministral 3 3B, an open model that runs on a laptop, was asked for every column whether it was filled in or changed later. Alone it sees the new copy with the column names, three values per column and the official description if there is one. With the tool it can also compare the two copies. The AUC is from a classifier without the columns that it named, first on the new and then on the old values.

| Dataset | Found alone | Found with the tool | AUC alone | AUC with the tool |
|---|---|---|---|---|
| SBA 7(a), loans of 2013 to 2019 | 3 of 6 | 6 of 6 | 0.92 / 0.61 | 0.73 / 0.71 |
| SBA 7(a), loans of 2020 to 2024 | 1 of 2 | 2 of 2 | 0.89 / 0.75 | 0.77 / 0.76 |
| LendingClub, personal loans | 1 of 12 | 12 of 12 | 1.00 / 0.78 | 0.75 / 0.75 |
| Kickstarter projects, winter 2026 | 6 of 15 | 15 of 15 | 1.00 / 0.49 | 0.75 / 0.76 |
| NASA planet candidates, Exoplanet Archive | 1 of 1 | 1 of 1 | 0.90 / 0.90 | 0.87 / 0.87 |
| NASA planet candidates, ExoFOP table | 13 of 32 | 31 of 32 | 1.00 / 0.30 | 0.89 / 0.86 |
| Clinical trials on COVID-19, ClinicalTrials.gov | 2 of 5 | 5 of 5 | 0.83 / 0.57 | 0.61 / 0.55 |

- Alone the model finds 27 of 73 late columns and takes 24 of 102 stable columns for late. With the tool it finds 72 of 73, with 8 false alarms. Columns that change in all groups are not counted.
- Alone it did not recognise the loan term in any round. The larger Ministral 3 8B, which was only run alone on the two SBA pairs, did not recognise it either. It finds 3 of 6 and 1 of 2 late columns, with 3 false alarms in 14 stable columns.
- The model called `compare_copies` by itself in all 21 rounds, with the correct arguments.
- With the tool the model only has to read the report, but it still makes mistakes. In the Kickstarter table it also takes six stable columns for late, such as the goal and the deadline, so the AUC is 0.75 instead of 0.83. In the ExoFOP table it misses the column with the comments.
