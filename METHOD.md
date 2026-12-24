# Method

This file has the reasons for the method, the problems that appeared during the experiments, and the analysis of the loan term in the SBA data.

---

## Two copies instead of one

A late column cannot be identified with certainty in a single copy. A column may predict the outcome well because it was written after it, or because it is informative, such as the interest rate that the bank sets before the payout.

Tools for a single copy look for columns that predict the outcome too well, and targetleak was used as a baseline for them. In the older SBA pair it also finds the loan term. In the newer pair it does not, since half of the failed loans still have the old value and the term alone is not predictive enough. On LendingClub several late columns are only weakly predictive on their own, but together they give an AUC of 0.99 on the new values. The [PaMIR paper](https://arxiv.org/abs/2610.03259) reports the same for the loans of Bondora. Only one of its 31 late columns has an AUC above 0.95 on its own, and the other 30 together reach 1.00.

The older copy also contains the old values, which cannot be recovered from a single copy.

---

## Groups and verdicts

The number of changes alone is not enough. A quarter of all SBA loans have another bank name in the newer copy because of mergers. The share of changed values is therefore computed for several groups of rows.

| Group | Rows |
|---|---|
| one group per final outcome | outcome set between the copies |
| open | no final outcome in the new copy |
| closed before | final outcome already in the old copy |

| Verdict | Condition |
|---|---|
| with_outcome (late) | changes more often with a new outcome than in the open rows and in the closed rows |
| until_outcome (late) | changes in open rows and in rows with a new outcome, but not in closed rows |
| always | changes in more than 1% of all rows, without a relation to the outcome |
| stable | changes in 1% of all rows or fewer, without a relation to the outcome |

### Costs that change after the outcome

The collection costs of a defaulted Bondora loan change for years after the default. They changed for 25% of the loans that defaulted between 2017 and 2018, for 33% of the loans that had defaulted before, and for none of the 8,468 loans that had been repaid before. The first version compared only with all closed rows and missed these columns. A column is now also late if it changes more often than in the open rows and than in the closed rows with every other outcome. These rows are equally old, so age does not explain the difference.

In the ten pairs available at that time this changed one verdict. The TESS disposition of the ExoFOP table was `PC` (planet candidate) and is `EB` (eclipsing binary) in 225 of the 405 new false positives. It is also overwritten in candidates that were decided long ago. Without the late columns the AUC was 0.98 on the new values and 0.86 on the old values, and with this change it is 0.89 and 0.86.

### Threshold

The first rule was a difference of more than one percentage point with 95% confidence. With thousands of rows almost every column passes this test. In the older SBA pair the name of the industry changed for 11% of the paid loans and for 7% of the closed ones. The odds ratio therefore has to be above three as well. It is 77 for the loan term (87% against 8%) and 1.6 for the name of the industry.

The value of three was chosen on the SBA and LendingClub data and was not changed later. Groups with fewer than 20 rows are not judged. The comparison stops with an error if the name of an outcome does not exist, or if no row got its outcome between the copies. Otherwise every row would count as open and no column as late.

### Copies without closed rows

If fewer than 20 rows had a final outcome in the old copy, there is no reference for changes that have nothing to do with the outcome. A column is then late if it changes in more than 1% of the rows with a new outcome, with 95% confidence. This includes a column that changes in every row, such as the date of the export, since it cannot be told from a column that changes until the outcome. A needless warning costs less than a missed late column, and the report has a line about this case.

---

## Reading the files

The two copies are often saved by different programs, so the same value can have two formats. The type of a column is detected on 5,000 cells, and numbers, dates and texts are normalised before the comparison. These inputs caused mistakes and are covered by the tests.

| Input | Problem | Handling |
|---|---|---|
| `Dec-11` and `Dec-2011` | read as December of the year 11 | formats with short years are tried first |
| `20120.806572591906` and `20120.80657` | more than 5,000 amounts of LendingClub counted as changed | rounded to the digits of the shorter copy |
| title line above the header | read as a table with one column | header line is detected |
| `25,26,52` | read as the number 252652 | lists are texts |
| empty text in Parquet, empty cell in CSV | columns with empty cells counted as changed | both are empty |
| cells with many values separated by `\|` | `\|` taken as the delimiter of the file | delimiter that gives most rows the same number of cells |
| `April 21, 2020` and `April 2020` | two formats in one column | two date formats per column, compared by month if the day is missing |
| `Completed` and `COMPLETED` | no trial counted as closed before | upper and lower case are equal |
| `BBB+` and `BBB-` | equal, since only letters and digits were compared | `+ - < > =` are compared as well |
| `1—7`, `180 +` and `1-7`, `180+` | days of delay changed for every Bondora loan | spaces and the type of dash are ignored in texts without letters |
| `"Borrower's Obligation"` | DuckDB detected `'` as the escape sign, about 100 SBA loans were lost | escape sign fixed to `"` |
| `07/31/2022 12:00:00 AM` | every date of the World Bank counted as changed | format added |
| `0` and `0.35`, ids with 18 digits, `20200421` and `20200422` | equal after rounding | zeros do not count for the number of decimals, long ids are texts, tolerance of 0.5 at most |
| "Unicode text" of Excel, which is UTF-16 | not read | encoding detected from the first bytes |
| `.xlsx` file, folder, file with random bytes | stopped with a traceback | error message with the reason |
| old copy in Windows-1254, new copy in UTF-8 | `Þiþli` and `Şişli` counted as a change | the report says that one copy was read as Latin-1 |
| columns called `old_row` or `outcome` | stopped with a traceback, since the queries use these names | every name is written with its table |
| column called `rowid`, as in a NASA table | hides the row number of DuckDB, so rows were matched by the values of this column | own row numbers are stored |
| `--key ID` for the column `id` | column not found | upper and lower case are equal |
| copies in the wrong order, with `open` as a status | `open` shown as two groups | stopped with an error |

The last eight rows were found after the experiments, the first of them while reading the code again and the others in a test with 46 unusual inputs. Seven of them did not occur in the datasets.

The column `rowid` is in the NASA table of the Exoplanet Archive. Its values are unique, so the rows were matched correctly, but their order was the order of these values as text. With the stored row numbers the rows are in the order of the file, the folds of the cross-validation are different, and the AUC values of this table changed by less than 0.01. No verdict changed, and the results of the other pairs are the same as before.

---

## SQL query

All counts come from a single SQL query. DuckDB runs it on files, and BigQuery runs the same query on its tables, so no row has to leave the data warehouse. Snowflake and Databricks also support `is distinct from` and `qualify`, but the query was not tested there. The columns of a database have types, so nothing has to be detected. Lists and other types that cannot be compared are named in the report.

The tests use an [emulator](https://github.com/goccy/bigquery-emulator). The comparison was also run once in BigQuery on 24 December 2026, in the free [sandbox](https://docs.cloud.google.com/bigquery/docs/sandbox). For the 213,061 SBA loans every share in all 11 columns was the same as for the files, and the query took 1.4 seconds. The commands for the training table and the snapshot were tested as well, the snapshot with one minute instead of six days.

The time was measured with a synthetic loan table of 20 columns on four cores.

| Rows | Files | Disk space | BigQuery |
|---|---|---|---|
| 1 million | 12 s | | |
| 10 million | 86 s | 5 GB | |
| 20 million | 227 s | 15 GB | 3.5 s |

DuckDB may use 4 GB of memory and writes the rest to the disk. Two other versions of the query were tried. The first one finds duplicate keys in another way, it is a little faster and needs more disk space. The second one compares six columns at a time, it needs less disk space and is a little slower. The simple version was kept.

---

## Labels

For Kickstarter and the two NASA tables the labels were written before the first run. Some of them were wrong. The photo and the exchange rate of a Kickstarter project were labelled as not late, but people change the photo only while the project is running, and Kickstarter updates the rate only until the end. They count as false alarms, since the labels were not changed after the first run.

The labels of Bondora come from [PaMIR](https://github.com/zypl-ai/pamir). The first run found 19 of 25, 24 of 30 and 25 of 30 late columns. Seven of the 17 missed columns were mistakes of the method, the collection costs and the dashes described above. After the corrections it is 22, 27 and 26. Only the first numbers are an independent test.

The complaints and the World Bank loans were added after the method was fixed. Their labels were written from the official descriptions and committed before the first run. They are less independent than the labels of PaMIR, since the descriptions had to be translated into yes and no. The World Bank file could not be read at first because of the escape sign. After this correction 8 of 15 late columns were found, and the correction of the date format did not change the result.

The table of the NFL games was added later, as a table from another field. The [repository](https://github.com/nflverse/nfldata) of the table has a commit for almost every hour since 2019, so there is a copy for any day. The older copies are the last ones before 1 September 2024 and 1 September 2025, a few days before the first game, and the newer ones are from the day after the Super Bowl. The labels were written from the description of the table and committed before the first run. The question is what was known on 1 September, so a column is late if its value can still change after this day. For seven columns with ids the description does not say when they are given, and they are marked as unsure.

More of them would be found if a column that changes only in open rows also counted as late. In all datasets together this gives five more late columns and three more false alarms. The rule was not changed, since the answers were already known.

Older copies can also answer open questions about a dataset. The notes of the benchmark [TabArena](https://github.com/TabArena/data-foundry) say that a single copy of the Bondora loans cannot show whether default dates are written backwards. `python -m experiments.bondora_checks` compares the copies for this. 19,122 loans got a default date between two copies, and none of these dates is before the day of the older copy.

---

## Tests without labels

Most labels were written by the author of the tool, so they can contain the same mistakes as the tool. Two further tests do not need any labels. Their questions and goals were fixed before the first run.

### Placebo outcomes

The rows that were closed before already had their outcome in the old copy. Some of them are drawn at random and treated as if they had just received it. Nothing in these rows can change because of the outcome, so every late column is a false alarm. This is repeated 1,000 times for each pair with at least 5,000 closed rows, with groups of 20, 50, 200 and 1,000 rows. The goal is a false alarm in at most 5 of 100 tables. The first rule, which used one 95% interval per column and no minimum of changed rows, is measured as well.

### Bug reports with a full history

The [dataset](https://github.com/ansymo/msr2013-bug_dataset) of Lamkanfi, Perez and Demeyer (MSR 2013) has the bug reports of Eclipse and Mozilla with every change of every field and its time. The table of any day can therefore be rebuilt. One copy is made for 1 January of every year, which gives nine pairs for Eclipse and 13 for Mozilla. The outcome is the resolution, and a report was either closed with a fix or without one.

1. When did a late column change? The history shows whether a field changed before the last resolution, in the same edit, or after it.
2. Is the promised score right? Two copies give the AUC that a model should have on the values of the day of the prediction. The same model is then used on all reports that are open on the day of the new copy, and their outcomes are known one year later. This is possible for 20 of the 22 pairs. The goal is a mean distance of at most 0.05 between the promised and the real AUC.

The status of a report is compared, but no model uses it, since it says that the report is closed. The opening date is left out because a model of last year knows no dates of this year.

---

## Test on new and old values

Both numbers use the same rows, the same folds and the same models. Only the values of the test rows are different, so the difference can only come from the late values. The model on the old values is trained on the old values and tested on the old values of other rows.

---

## Loan term of the SBA data

`python -m experiments.sba_term` prints the numbers of this section, and `python -m experiments.sba_teaching_set` the ones of the course data.

### New value of the term

In the newer pair 2,609 of the 4,870 failed loans have a different term, and it is shorter for 2,555 of them. The new value is close to the number of months that were left at the charge-off. The correlation is 0.85, and for half of the loans the new value is 2 to 6 months higher. The older pair gives the same result.

Two other projects assume that the new value is the time until the charge-off. In this case the term of a failed loan would be equal to the months since the payout. In the course data only 4% of the failed loans are within two months of this value, and 5% if every loan gets the lifetime of another failed loan of the same year.

The correlation between term and lifetime is close to zero (0.05 in the course data, -0.07 and -0.15 in the two pairs), which looks as if nothing was overwritten. Longer loans have more months left, but they also live longer, and the two effects cancel each other. For the overwritten loans of ten years the correlation is -0.57 and -0.60.

### Time of the change

14,063 loans had failed before the older copies were made, and only 5 of them have a different term now. The term is therefore overwritten at the charge-off or before it. There are two reasons why only 54% of the failed loans changed in the newer pair.

- Some terms were overwritten before June 2024. Of the loans that failed until June 2025, 1,335 of 1,957 have a different term, and 495 of the others already had a term without full years in the older copy. Among all running loans the share is 9%. In the older pair there was enough time between the copy and the charge-offs, and 306 of 309 terms changed.
- The change became rare at the end of 2025. It affects 94% of the loans that failed in November 2025, 55% in December, 36% in January 2026 and about 20% since then. The older pair falls from 28 of 34 in the second half of 2025 to 21 of 63 in 2026.

Two events happened shortly before. On 1 November 2025 [new rules](https://www.sba.gov/document/information-notice-5000-872353-issuance-sop-50-57-4-7a-loan-servicing-liquidation) for loans in trouble came into force, with a new status before the charge-off. Until 12 November 2025 the government was [shut down for 43 days](https://windsoradvantage.com/news/sba-shutdown-ends-official-re-opening-guidance-for-7a-and-504-lenders). The time fits, but it is not known whether one of them is the reason.

A possible explanation for the change itself is that the bank writes the remaining term into the same field when it asks for the guarantee, a few months before the charge-off. Half of the loans that failed in the second half of 2024 already had a term without full years in June 2024. This fits, but it is not a proof.

The file of 2026 has no date for the charge-off, only the number of months since the approval. With 30.44 days per month every loan gives a whole number of days, so the date can be calculated. Only one of the 4,870 loans was charged off during the shutdown, which supports these dates.

### Term at approval in the course data

Only one copy of the course data exists. 87% of the paid loans have a term of full years, but only 11% of the failed ones, which is close to chance. If the recorded term is the time that was left, the sum of term and lifetime must give the first term. A third of the 157,175 failed loans have a sum of 85 or 86 months, just above the most common term of seven years. For 42% the sum is one or two months above a usual term, and for 9% if every loan gets the lifetime of another failed loan of the same year.

The term at approval is estimated as the longest usual term that fits into this sum. In the two pairs of copies the earlier term is known. The estimate is exactly right for 83% of the overwritten loans in both pairs. In the newer pair it is within one year for 91% of them, and the recorded value for 7%.

### Failure rate of long loans

The article of the course data reports that 1.64% of the loans of 20 years or more failed, and 21.16% of the others. The numbers here are 1.63% and 20.81%. Only 2,465 failed loans have such a term in the data, but for 7,952 the sum of term and lifetime is 20 years or more. With all of these the failure rate is 5%. Some of them were shorter loans with a late charge-off. Their number was extrapolated from the decay just below 240 months, which gives 2.8% to 3.7%, depending on the window. Long loans were safer than short ones, but less than the article reports. The newer pair has only 33 failed loans with 20 years or more, which is too few for a check.

### Published models

The table of Wang and Cheng has no dates, so its 221,498 loans were looked up in the course data, which has the same order. With their code, table and split the accuracy is 95.84%, as in the paper. The second paper used 37 columns and names ten of them, and these ten reach its AUC. With four more columns it is 0.97 with the recorded term and 0.57 with the estimated one. The third paper does not give its settings, so the defaults of XGBoost were used. Two of its columns are missing here, because the files before and after 2020 write them in different ways.

The estimate matters for the first two models. If the months are added without rounding down to a usual term, the second model has an AUC of 0.88 instead of 0.53. A third of the failed loans then have 85 or 86 months, and hardly any loan has such a term at approval, so the model recognises them. The third model uses the real terms of June 2024.

---

## Browser page

The page in page/ has no server. Pyodide runs Python and DuckDB inside the browser and loads the files of late_columns/ without changes, so a table does not have to leave the computer.

The page showed a mistake that the tests had not found. The query for the examples joined the copies on "value is different", which is true for almost every pair of rows. The older DuckDB of Pyodide needed more than 24 GB for the Kickstarter table. The condition is now part of the count and the query takes less than a second. The tests are run with both DuckDB versions.

A second mistake was in the page itself and was found in a test with a browser. Every step sent its request to Python and took the next answer that arrived. With two steps at the same time the answers were mixed up. A click on the download during the training left the page waiting for the models forever, and a second file that was selected during the reading of the first pair showed the columns of the wrong pair. A step now waits for the step before it, and the answer for files that are no longer selected is dropped.

---

## Language model baseline

The columns are given in a different order in every round, and the majority of three rounds counts. The labels are the verdicts of the comparison. With the tool the model receives the same comparison, so it only has to read the report. The AUC comes from a classifier without the columns that the language model named, so it does not depend on these labels.

The first report had the late columns only in its tables, and the 3B model skipped 13 of the 31 late columns that the ExoFOP table had at that time. The AUC was then 1.00 on the new values and 0.48 on the old ones. Since then the rules are given as the system message and the report ends with a list of all late columns. With the system message alone the model found 29 of 32, measured with an earlier wording of the report. With the list it finds 31.

Alone the 3B model gets the rules and the columns in one message, because with a system message it called every column of the older SBA pair late. The 8B model needs the system message. Without it, it writes its reasoning first, and the first answer was not finished after six minutes on a CPU.

The server also has a tool that writes the training table itself, so an agent does not have to copy any column names.

---

## Related work

### Loan term of the SBA data

- [cedar-credit-risk](https://github.com/deardanny/cedar-credit-risk) compared the SBA files of June and September 2026 earlier. It reports that the term is overwritten when a loan fails and that the new value looks like the remaining term.
- Several projects found in a single copy that the term is not reliable and removed it from their models. With the newer SBA files these are [sba-pd-validation](https://github.com/m-demirdoven/sba-pd-validation), [smb-credit-pd-lgd](https://github.com/guptagaurav-info/smb-credit-pd-lgd), [sba-7a-lending-intelligence](https://github.com/ftkiranraj08/sba-7a-lending-intelligence) and a [guide of Hyperresearch](https://hyperresearch.ai/guides/sba-7a-loan-default-rates). With the course data these are [risk-quant-ml-lab](https://github.com/davgonme-lab/risk-quant-ml-lab), [sba-risk](https://github.com/oli27l/sba-risk), [4705_group_project](https://github.com/bmajkut9/4705_group_project) and [mgis355-p2-dipalma](https://github.com/jpd4218/mgis355-p2-dipalma), which is also the source of the course data used here.
- [PaMIR](https://arxiv.org/abs/2610.03259) removes the term as well. In its part of the course data 87.7% of the loans failed if the term was not a multiple of 12 months, and 3.6% of the others.

### Comparison of copies

- [matthewgg22/SBA](https://github.com/matthewgg22/SBA) and [ML-Pilot](https://github.com/Harsh-Yadav-664/ML-Pilot) check for changing columns inside a larger project.
- [datadiffer](https://github.com/gauthierpiarrette/datadiffer) compares any two tables and reports in which part of the rows most changes are. It is made for data pipelines and does not consider outcomes or models.
- [TransmogrifAI](https://docs.transmogrif.ai/en/0.5.0/automl-capabilities) by Salesforce compares finished rows with open rows to find columns that are filled in after the outcome. It uses the distribution of a column and not the same row on two days.
- [targetleak](https://github.com/ShriyansBharuka/TargetLeak), DataRobot and H2O look for columns in a single copy that predict the outcome too well.
- Feature stores such as Feast and tools such as [Timefence](https://github.com/timefence/timefence) build point-in-time tables if every change was recorded from the beginning.
- In finance, downloads of the same database have been compared for a long time. [Ljungqvist, Malloy and Marston](https://doi.org/10.1111/j.1540-6261.2009.01484.x) (2009) found changes in up to 22% of the old analyst recommendations. [Berg, Fabisik and Sautner](https://www.ecgi.global/publications/working-papers/is-history-repeating-itself-the-unpredictable-past-of-esg-ratings) (2021) found a link between ESG ratings and stock returns only in the rewritten data. Economists keep [real-time data sets](https://econpapers.repec.org/paper/fipfedpwp/99-4.htm) for the same reason.
- In medicine, [Cho, Zhao and Lo](https://arxiv.org/abs/2612.06081) rebuilt 255,479 clinical trials as they were at the end of every quarter. In 56% of these moments the number of patients differed from the last version of the record.
- A [study of electricity data](https://arxiv.org/abs/2610.25389) compared two downloads of the same numbers and found later changes.

A tool that compares two copies of a table to find what changed with the outcome was not found.
