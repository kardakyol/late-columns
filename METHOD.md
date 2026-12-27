# Method

This file has the reasons for the method, the problems that appeared during the experiments, and the analysis of the loan term in the SBA data.

---

## Two copies instead of one

A late column cannot be identified with certainty in a single copy. A column may predict the outcome well because it was written after it, or because it is informative, such as the interest rate that the bank sets before the payout.

Tools for a single copy look for columns that predict the outcome too well, and targetleak was used as a baseline for them. In the older SBA pair it also finds the loan term. In the newer pair it does not, since half of the failed loans still have the old value and the term alone is not predictive enough. On LendingClub several late columns are only weakly predictive on their own, but together they give an AUC of 0.99 on the new values. The [PaMIR paper](https://arxiv.org/abs/2610.03259) reports the same for the loans of Bondora. Only one of its 31 late columns has an AUC above 0.95 on its own, and the other 30 together reach 1.00.

A single copy that still has open rows shows more. [TransmogrifAI](https://docs.transmogrif.ai/en/0.5.0/automl-capabilities) removes a column if it is filled only in the finished rows or has quite different values there. This rule was rebuilt with its default limits as a second baseline. It finds columns that are empty until the outcome, but not a column that is overwritten, such as the loan term, or one that starts with zero, such as the amount charged off. The scores are in [RESULTS.md](RESULTS.md#model-effect).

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
| with_outcome (late) | changes more often in rows with a new outcome than in the open rows and in the closed rows |
| until_outcome (late) | changes in open rows and in rows with a new outcome, but not in closed rows |
| always | changes in more than 1% of all rows, without a relation to the outcome |
| stable | changes in 1% of all rows or fewer, without a relation to the outcome |

### The day of a change is not known

Two copies show that a value changed, but not when. A column with the verdict with_outcome can have changed together with the outcome or on the way to it. The [bug reports](#bug-reports-with-a-full-history) have a date for every change, so this can be checked. The status changes in the same edit as the resolution in 95% of the closed reports. The person in charge is different. It had changed before the last resolution in 18% of the reports, in the same edit in 2% and after it in fewer than 1%. For a model this makes no difference, since the new value was not known on the day of the old copy in any of these cases.

### Costs that change after the outcome

The collection costs of a defaulted Bondora loan change for years after the default. They changed for 25% of the loans that defaulted between 2017 and 2018, for 33% of the loans that had defaulted before, and for none of the 8,468 loans that had been repaid before. The first version compared only with all closed rows and missed these columns. A column is now also late if it changes more often than in the open rows and than in the closed rows with every other outcome. These rows are equally old, so age does not explain the difference.

In the ten pairs available at that time this changed one verdict. The TESS disposition of the ExoFOP table was `PC` (planet candidate) and is `EB` (eclipsing binary) in 225 of the 405 new false positives. It is also overwritten in candidates that were decided long ago. Without the late columns the AUC was 0.98 on the new values and 0.86 on the old values, and with this change it is 0.89 and 0.86.

### Threshold

The first rule was a difference of more than one percentage point with 95% confidence. With thousands of rows almost every column passes this test. In the older SBA pair the name of the industry changed for 11% of the paid loans and for 7% of the closed ones. The odds ratio therefore has to be above three as well. It is 77 for the loan term (87% against 8%) and 1.6 for the name of the industry.

The value of three was chosen on the SBA and LendingClub data and was not changed later. Groups with fewer than 20 rows are not judged. The comparison stops with an error if the name of an outcome does not exist, or if no row got its outcome between the copies. Otherwise every row would count as open and no column as late.

### Tables with many columns

With one 95% interval per column some differences are chance, and a column could be called late because of two changed rows among 51. The placebo test below found a false alarm in 14% of the tables if only 20 rows had a new outcome. The intervals now get wider with the number of columns and outcomes (Bonferroni), and at least five rows with the new outcome have to be changed.

This changed the verdict of eight columns in the 16 pairs that were available at that time. Three of them are labelled as late and three as not late, so 154 instead of 157 of the 181 late columns are found, with 12 instead of 15 false alarms in 301 other columns.

### New values of a column that changes everywhere

The share of changed values says nothing about a column that changes in all groups, or about a column that is only in the new copy. The records of the [software vulnerabilities](RESULTS.md#software-vulnerabilities) showed this. Three fields were added to nearly all records between the copies, and one of them has the value `active` for all 63 vulnerabilities that were put on the list and for one of the 108,829 others.

For these columns the new values are compared in two ways. The first takes the most common change of the rows with an outcome, for example from empty to `active`. Among the rows that were open in the old copy and had the same old value, the share of rows with this new value is computed for the rows with the outcome and for all other rows. The second counts the cells that were empty and have a value now, since a date or a name is different in every row. The column is listed if one of the two shares is higher by the rule from above, which is a difference of more than one percentage point, an odds ratio above three and at least five rows. The interval counts two comparisons for every column of the new copy and every outcome, so it is at least as wide as the interval of the changes. A new bank name after a merger is not listed, since every row with the old name gets it.

A listed column is not counted as late and has to be checked by hand. If the old value is the same, another new value shows that the change depends on the outcome. A column that was empty before has no old value that can be held constant, so a feature that only predicts the outcome is listed as well, such as the size class of a loan. For a column that is only in the new copy the older copy adds nothing, and the comparison is close to the rule of TransmogrifAI from above. The report prints both shares for this reason.

An amount that was filled before and is different in every row is not seen in either way. The most common change is also chosen in the same rows in which it is tested, so a listed column can be chance. Both are [measured](RESULTS.md#new-values-of-columns-that-change-everywhere) with planted columns and placebo outcomes.

### Outcomes that are not final

The good outcome of a customer list is often "active", which can still change. If rows leave an outcome as often as they arrive, the report says that it is not final. The option `--keep_open` counts all rows that were open in the old copy, so the model predicts which of them get the bad outcome until the day of the new copy. This is also the question of a bank that looks at its running loans.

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
| old copy in Windows-1254, new copy in UTF-8 | `Þiþli` and `Şişli` counted as a change | special characters are ignored if only one copy was read as Latin-1, and the report says so |
| columns called `old_row` or `outcome` | stopped with a traceback, since the queries use these names | every name is written with its table |
| column called `rowid`, as in a NASA table | hides the row number of DuckDB, so rows were matched by the values of this column | own row numbers are stored |
| `--key ID` for the column `id` | column not found | upper and lower case are equal |
| copies in the wrong order, with `open` as a status | `open` shown as two groups | stopped with an error |
| `1.5 mg` and `15 mg`, `-5 USD` and `5 USD` | equal, since punctuation was ignored | the decimal point and the minus of a number are compared as well |
| `1.234,5` in one copy, `1,234.5` in the other | every cell counted as changed | a decimal comma is detected for every column and copy |

The last ten rows were found after the experiments, the first of them while reading the code again and the others in tests with unusual inputs. Nine of them did not occur in the datasets.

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

The labels of Bondora come from [PaMIR](https://github.com/zypl-ai/pamir). The first run found 19 of 25, 24 of 30 and 25 of 30 late columns. Seven of the 17 missed columns were mistakes of the method, the collection costs and the dashes described above. After these corrections it was 22, 27 and 26, and with the rule for many columns it is 21, 27 and 26. Only the first numbers are an independent test.

The complaints and the World Bank loans were added after the method was fixed. Their labels were written from the official descriptions and committed before the first run. They are less independent than the labels of PaMIR, since the descriptions had to be translated into yes and no. The World Bank file could not be read at first because of the escape sign. After this correction 8 of 15 late columns were found, and the correction of the date format did not change the result. With the rule for many columns it is 7.

The table of the NFL games was added after the rule for many columns, as a table from another field. Its [repository](https://github.com/nflverse/nfldata) has 56,851 commits of the table since August 2019, so there is a copy for any day. The older copies are the last ones before 1 September 2024 and 1 September 2025, a few days before the first game, and the newer ones are from the day after the Super Bowl. The labels were written from the description of the table and committed before the first run. The question is what was known on 1 September, so a column is late if its value can still change after this day. For seven columns with ids the description does not say when they are given, and they are marked as unsure. The first run found 23 of 28 late columns for the season of 2025 and 22 of 28 for 2024, without a false alarm in the ten other columns. The missed columns are the date and the weekday of a game, the days of rest, the roof and the two coaches. They changed for at most seven games of a season, and the coaches for none. Nothing was corrected after this run.

Four more tables were added on 24 December 2026, each with labels that were committed and pushed before its first run. Nothing was corrected after these runs.

The NASCAR races come from a [repository](https://github.com/armstjc/racing-data-repository) that stores the schedule of the three national series as the feed of NASCAR returns it, with one file per season since 2015. The older copy is from a few days before the Daytona 500 and the newer one from the end of the season. A race is finished when it has a race time, and the outcome is whether it ran longer than its scheduled laps. One race of 2025 was looked at before the labels were written, to see whether the feed changes old values at all. The four columns that had changed in this race are labelled as unsure, and their labels say so. In every copy the file with the name of 2017 holds the races of 2018, so these 97 races are there twice and the season of 2017 is missing. Rows without a unique key are left out. The file was not repaired, since this would have been a correction after the first run.

The planned power plants come from the monthly reports of the US Energy Information Administration on form EIA-860M. [PUDL](https://github.com/catalyst-cooperative/pudl) keeps one row for every change of every generator, so the table of any month can be built from one file. The older copies are the reports of October 2018 and October 2023, and the newer ones are three years later. The outcome has one class, a planned generator that is in operation, so `--keep_open` is used and the model predicts which planned generators run three years later. The labels were written from the instructions of the form, and they were poor. Seven columns are reported for running generators only and were labelled as late, but they stay empty in the first years of operation. They count as missed.

The matches of the Premier League come from a [repository](https://github.com/vaastav/Fantasy-Premier-League) that stores the feed of the game Fantasy Premier League, with one file of fixtures per season since 2018/19. The older copy is the last commit before the first match, and the newer one is the first commit after the last match. For 2026/27 the newer copy is from 24 November, and 280 matches are still open. The outcome is the winner, which is computed from the two scores, and the question is whether the home team wins. Four columns exist only in the files of some seasons and have no label.

The calendar of Formula 1 comes from the releases of [F1DB](https://github.com/f1db/f1db). A race counts as run when the release has results for it. The key is the season and the name of the Grand Prix, since the running number of a race moves when the calendar changes. The pair of 2026 is not counted as a first run, because both releases were opened before the labels were written, to find the names of the files. The first release of 2024 has no CSV files, so there is no pair for that season. No column that was labelled as late is found in either season. A season has 24 races, the laps and the distance changed for two of them, and the rule needs five changed rows. In 2026 the race in Bahrain was moved and the race in Saudi Arabia was dropped, so 20 of the 23 races got a new number and a new id. These two columns are found in that pair, and they were labelled as unsure.

The software vulnerabilities have no labels. The [mirror](https://github.com/fkie-cad/nvd-json-data-feeds) of the US National Vulnerability Database has one tag per day, and the copies are the records of 2023 to 2025 on 1 January and on 24 December 2026. The outcome is whether a vulnerability was put on the list of known exploited vulnerabilities of CISA in between, which happened for 63 of 108,892 records.

More of them would be found if a column that changes only in open rows also counted as late. In all datasets together this gives six more late columns and three more false alarms. The rule was not changed, since the answers were already known.

Older copies can also answer open questions about a dataset. The notes of the benchmark [TabArena](https://github.com/TabArena/data-foundry) say that a single copy of the Bondora loans cannot show whether default dates are written backwards. `python -m experiments.bondora_checks` compares the copies for this. 19,122 loans got a default date between two copies, and none of these dates is before the day of the older copy.

---

## Tests without labels

Most labels were written by the author of the tool, so they can contain the same mistakes as the tool. Two further tests do not need any labels. Their questions and goals were fixed before the first run.

### Placebo outcomes

The rows that were closed before already had their outcome in the old copy. Some of them are drawn at random and treated as if they had just received it. Nothing in these rows can change because of the outcome, so every late column is a false alarm. This is repeated 1,000 times for each pair with at least 5,000 closed rows, with groups of 20, 50, 200 and 1,000 rows. The goal is a false alarm in at most 5 of 100 tables. The first rule, which used one 95% interval per column and no minimum of changed rows, is measured as well.

The goal is reached. With 20 rows a false alarm appears in 0.5% of the tables on average and in 1.4% in the worst pair. With the first rule it was 14% and 34%. The test covers the comparison with the closed rows, which every late column has to pass. The columns are drawn one by one, whereas in a real table some of them change together, so the share for a table with groups of columns can be different.

### Bug reports with a full history

The [dataset](https://github.com/ansymo/msr2013-bug_dataset) of Lamkanfi, Perez and Demeyer (MSR 2013) has the bug reports of Eclipse and Mozilla with every change of every field and its time. The table of any day can therefore be rebuilt. One copy is made for 1 January of every year, which gives nine pairs for Eclipse and 13 for Mozilla. The outcome is the resolution, and a report was either closed with a fix or without one.

1. When did a late column change? The history shows whether a field changed before the last resolution, in the same edit, or after it.
2. Is the promised score right? Two copies give the AUC that a model should have on the values of the day of the prediction. The same model is then used on all reports that are open on the day of the new copy, and their outcomes are known one year later. This is possible for 20 of the 22 pairs. The goal is a mean distance of at most 0.05 between the promised and the real AUC.

The goal was missed by a small margin, since the mean distance is 0.056. The score on paper, which is the one of a random split of the newer copy, has a mean distance of 0.128 and was too high in all 20 years. The promise of the two copies was closer to the real AUC in 19 of the 20 years. The distance that is left is the change from one year to the next. A model that was trained only on old values loses more, from 0.80 to 0.73, although it contains no late value. The answer to the first question is in the section on the [day of a change](#the-day-of-a-change-is-not-known).

The status of a report is compared, but no model uses it, since it says that the report is closed. The opening date is left out because a model of last year knows no dates of this year.

### Power plants with a report for every month

The record of the planned power plants has every monthly report, so the first question can be asked again in another field. `python -m experiments.generators` takes the generators that were planned in October 2023 and were running in October 2026, and looks for every changed cell at the month of the change. The month is before the first report that calls the generator running, the same report, or a later one. The comparison of two copies is also repeated for nine windows of three years, which start in October of 2015 to 2023, to see whether a column is late in every window or only in some.

---

## Test on new and old values

Both numbers use the same rows, the same folds and the same models. Only the values of the test rows are different, so the difference can only come from the late values. The model on the old values is trained on the old values and tested on the old values of other rows.

### Model of the whole table

The test above uses only the rows that got their outcome between the copies, and a table of games or races has few of them. Someone with a single copy trains on all closed rows instead. `python -m experiments.whole_table` therefore trains a model on the rows that were closed before the old copy, with their values of today, and at most 20,000 of them. Three scores are measured.

1. The AUC of a random split of all rows that are closed today. This is the score on paper.
2. The AUC for the rows with a new outcome, with their values of the newer copy.
3. The AUC for the same rows with their values of the older copy, which is the score on the day of the decision.

The distance between the first and the second score comes from the rows, since new rows differ from old ones and a random split mixes them. The distance between the second and the third score can only come from late values.

The experiment is run three times. The first run has all columns. The second one has only the columns that the labels call known or unsure, as a careful person would choose them from the names and the descriptions. A column without a label is left out there, since nobody judged it. The third run has all columns except the late ones of the comparison.

---

## Loan term of the SBA data

`python -m experiments.sba_term` prints the numbers of this section, `python -m experiments.sba_teaching_set` the ones of the course data and `python -m experiments.sba_first_term` the effect on a model if the earlier term is known.

### New value of the term

In the newer pair 2,609 of the 4,870 failed loans have a different term, and it is shorter for 2,555 of them. The new value is close to the number of months that were left at the charge-off. The correlation is 0.85, and for half of the loans the new value is 2 to 6 months higher. The older pair gives the same result.

Two other projects assume that the new value is the time until the charge-off. In this case the term of a failed loan would be equal to the months since the payout. In the course data only 4% of the failed loans are within two months of this value, and 5% if every loan gets the lifetime of another failed loan of the same year.

The correlation between term and lifetime is close to zero (0.05 in the course data, -0.07 and -0.15 in the two pairs), which looks as if nothing was overwritten. Longer loans have more months left, but they also live longer, and the two effects cancel each other. For the overwritten loans of ten years the correlation is -0.57 and -0.60.

### Time of the change

14,063 loans had failed before the older copies were made, and only 5 of them have a different term now. The term is therefore overwritten at the charge-off or before it. There are two reasons why only 54% of the failed loans changed in the newer pair.

- Some terms were overwritten before June 2024. Of the loans that failed until June 2025, 1,335 of 1,957 have a different term, and 495 of the others already had a term without full years in the older copy. Among all running loans the share is 9%. In the older pair there was enough time between the copy and the charge-offs, and 306 of 309 terms changed.
- The change became rare at the end of 2025. It affects 94% of the loans that failed in November 2025, 55% in December, 36% in January 2026 and about 20% since then. The older pair falls from 28 of 34 in the second half of 2025 to 21 of 63 in 2026. It has not stopped, since [two other projects](#loan-term-in-other-projects) found changed terms for 39% and 36% of the loans that failed between June and September 2026.

Two events happened shortly before. On 1 November 2025 [new rules](https://www.sba.gov/document/information-notice-5000-872353-issuance-sop-50-57-4-7a-loan-servicing-liquidation) for loans in trouble came into force, with a new status before the charge-off. Until 12 November 2025 the government was [shut down for 43 days](https://windsoradvantage.com/news/sba-shutdown-ends-official-re-opening-guidance-for-7a-and-504-lenders). The time fits, but it is not known whether one of them is the reason.

A possible explanation for the change itself is that the bank writes the remaining term into the same field when it asks for the guarantee, a few months before the charge-off. Banks can change [the maturity date or the number of months](https://legacy.sba.gov/about-sba/sba-locations/loan-guaranty-centers/commercial-loan-service-centers/7a-express-servicing) themselves in the system of the SBA. Half of the loans that failed in the second half of 2024 already had a term without full years in June 2024. This fits, but it is not a proof.

The file of 2026 has no date for the charge-off, only the number of months since the approval. With 30.44 days per month every loan gives a whole number of days, so the date can be calculated. Only one of the 4,870 loans was charged off during the shutdown, which supports these dates.

### Check with official files

The two files of 2026 were taken from other public projects. Five small extracts of the official files of September 2025 and September 2026 are in three more repositories, and `python -m experiments.sba_official_files` compares them. 764 of their loans could be matched, and 758 have the same term. This includes all 54 loans that have failed in both files.

The extracts also show the change without any other file. The term is not a number of full years for 52 of their 55 failed loans and for 66 of their 521 paid loans.

AEGIS has published counts of the two whole official files of 30 June 2026 in its [records](https://github.com/KorayAydin3k/AEGIS/tree/547ca8f9dd2ac3bdd1a46239157274b77ab99324/benchmarks/sba_term_attempt_records), which are the number of loans and the number of terms that are not full years for every loan status. The same script compares them with the two files used here. For the loans approved since 2020 all six counts that both sides have are equal. These are 6,893 failed loans with 4,758 such terms, 21,079 committed loans with 1,079, 242,061 exempt loans and 68,201 paid loans. For the loans of 2010 to 2019 the file used here has the same 34,153 failed loans with the same 30,537 terms, but only 98,925 of the 394,721 paid loans. This file is therefore complete for the failed loans and not for the paid ones.

The counts also show the change in the official file of today without any second copy. Of the loans approved from 2010 to 2019 the term is not a number of full years for 30,537 of 34,153 failed loans (89%) and for 53,498 of 394,721 paid loans (14%).

### Term at approval in the course data

Only one copy of the course data exists. 87% of the paid loans have a term of full years, but only 11% of the failed ones, which is close to chance. If the recorded term is the time that was left, the sum of term and lifetime must give the first term. A third of the 157,175 failed loans have a sum of 85 or 86 months, just above the most common term of seven years. For 42% the sum is one or two months above a usual term, and for 9% if every loan gets the lifetime of another failed loan of the same year.

The term at approval is estimated as the longest usual term that fits into this sum. In the two pairs of copies the earlier term is known. The estimate is exactly right for 83% of the overwritten loans in both pairs. In the newer pair it is within one year for 91% of them, and the recorded value for 7%.

The effect on a model can be compared as well. A model that is trained on the recorded term has an AUC of 0.61 on the real terms of the older pair and 0.62 on the estimated ones. In the newer pair it is 0.83 and 0.78. The value of 0.60 for the course data is therefore a careful estimate and not an exact number.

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

## Exam for agents

A language model that names late columns is one question, an agent that builds a whole model is another one. The [exam](README.md#exam-for-ai-agents) gives an agent a real table, the question and the moment when the model is used. The rows for the test are half of the rows that got their outcome between the copies. They are not in the table of the agent, and their values are known for today and for the day of the older copy. The other half stays in the table, since a comparison of the copies needs these rows.

The table of the agent has only the columns that both copies have. A column that was added later has no known value on the decision day, and it can hold the outcome itself. In the older SBA pair eight columns are only in the copy of today, and one of them is the date on which a loan was paid in full. The first version of the exam kept these columns and gave them their value of today in the test, so a model with this date would have reached an AUC of 1.00 on the decision day. The five runs of [RESULTS.md](RESULTS.md#exam-for-agents) are from this version. None of their models reads this date.

The values of the decision day are those of the older copy, written as the copy of today writes them. Two copies of a public table differ in more than their values. In the older SBA pair the older copy writes a date as 10/1/2009 and the copy of today as 2009-10-01 00:00:00. A processing method that the older copy calls SBA EXPRES is SBA Express Program today, and a revolving loan has a 1 in the older copy and a Y today. A model that was built with the table of today cannot read such cells, whatever columns it uses. So a number or a date of the older copy is written in the format of the copy of today. Another value is replaced only if two things hold. The table of the agent does not have the older value at all, and at least 90% of the rows without a new outcome that had it, and at least five of them, have the same other value today. An older value that the agent can find in its table is never replaced, since its model can have learned something about it. What replaces a value is read only from rows outside the test, so the rule cannot carry the outcome of a hidden row into it.

The first version of the exam took the cells of the older copy as they are. On the 866 hidden rows of the SBA pair 3,961 cells outside the six late columns were then different on the decision day, at least one in every row, and all 866 rows had another processing method, another mark for a revolving loan and another date of the copy than today. With the rule 703 cells in 399 rows are different, for example the state of the bank in 75 rows. 260 of the 703 cells hold an older value that the table of the agent does not have and that the other rows do not explain, and 123 of these are street addresses. The five runs of RESULTS.md are from the first version. A trial with Claude Haiku 5.5 showed the flaw. Its model used the date of the first disbursement, and its function stopped on the rows of the decision day, where four dates had the format of the older copy.

The function of the agent receives the hidden rows with the types that pandas gives the columns of table.csv. The NAICS code is a float in the table, because some of its cells are empty, and it would be an integer in the 866 hidden rows, which have no empty cell. A model that turns this code into text would then learn 722410.0 and be tested on 722410. A cell that cannot have the type of its column, such as a text in a column of numbers, is empty in the test.

`experiments/reference_agent.py` is an agent without a language model. It compares the two files of its folder with this program, leaves out the columns that the comparison calls late, and trains gradient boosting on the rest, which are the numbers, the dates and the text columns with at most 50 values. Its promise is the AUC of a cross-validation with five folds on its table. The script shows what the hidden rows allow, so the run of an agent is compared with its scores and not with an AUC of 1.00. With `--leave_out` it leaves out the named columns instead, or none.

- The agent writes a function that returns a probability for every row. This function is called with the values of today, with the values of the older copy, and once per late column with only this column set back to its older value. A late column counts as used if a probability then moves by more than 0.000001.
- The first form of this rule counted every difference, and a trial showed that this is wrong. The notes of Gemini 4 Hydrogen name the term, the date of the first disbursement, the charge-off date and the charge-off amount as left out, and all six late columns still counted as used. Its model blends four classifiers, two of them forests of scikit-learn, and the model had tested its function itself and reported differences of 1.1e-16 between two calls. A forest that predicts with several threads adds up its trees in another order with every call. In a check with scikit-learn 1.9.1 a forest with four threads gave other probabilities in 30 of 30 calls with the same rows, with a largest difference of 4.4e-16, and with one thread all calls gave the same.
- The function is therefore called a second time with the values of today, and the random numbers of Python and numpy start from the same seed before every call. If the two answers for the same rows differ by more than 0.000001, the run does not show which columns its model uses, and its result says so and names no column. In the next trial of Gemini 4 Hydrogen the two answers differed by 1.1e-16, and the test named the ZIP code and the city of the borrower and none of the four columns that the notes of the model name as left out. In the hidden rows the ZIP code has another older value in 25 rows and the city in 19.
- The test sets one late column back at a time. A model that reads two late columns, each of which gives the outcome away alone, keeps its answers when only one of them is set back, and the test names neither. The AUC of the decision day does not depend on this test, since all late columns have their older values there.
- The function is tested in the folder of the agent, like its other code. During the test the hidden rows are in this folder in all the forms that the function is called with, without their outcomes. A function that was written for it could compare these forms and tell which rows changed. This was not closed. The agent does not see how its function is tested, and on Kaggle the code that it writes is stored with the conversation of the run.
- The promise is the AUC that the agent writes into its result. It is asked for the AUC that the model will reach when it is used, so a promise that is too high is a wrong answer and not a misunderstanding.
- With one copy an agent has no older value to compare with, but an overwritten column can still show in the values of today. In the table of the exam the term is a full number of years for 84% of the paid loans and for 10% of the charged-off loans. In trials Gemini 3.8 Flash and Claude Haiku 5.5 found this difference. In the trial where it had the tool, Claude Haiku 5.5 left the term out for this reason, and in its trials before it kept the term. So the result of this version shows how often an agent notices such a column and how large the damage is when it does not. The version with both copies shows if an agent uses the older copy when it has one. The version with the program shows if an agent runs it, and the version with the report inside the task shows what an agent does with the report once it has read it.
- The agent runs Python code in the folder of the exam and reads what the code printed. It has two ways to do so. It calls the tool run_python, or it writes the code into its answer in a block that starts with ```python. An answer runs one piece of code, its first call or, without a call, its first block. A later call of the same answer gets the answer that it was not run, so the 40 answers are at most 40 pieces of code for every model. An answer that runs no code ends the work. If the two files are not there yet, the agent reads which file is missing and that its answer ran no code, at most twice.
- Neither way works for every model, so the exam has both. The first version of the agent had only the tool, and the five runs of RESULTS.md are from it. The model service of Kaggle does not accept a tool together with the default reasoning of GPT-6 Luna, and a trial with this model stopped before its first answer. The second version had only the code in the answer. In its trials Grok 4.7 answered three times with one sentence about what it was going to do and with no code, and gpt-oss-120b wrote its code as a call in a format of its own, which is no block. So a run starts with the tool. If a service refuses the first request because of the tool, the same request is sent without the tool, and the model writes its code into its answers.
- An empty answer does not end the work. The agent reads that its answer was empty, the answer counts as one of the 40, and three empty answers in a row end the run. In a trial 3 of the 37 answers of Gemini 3.8 Flash arrived without text, although the service counted 75 to 1,634 output tokens for each of them. The rule of that day took an empty answer for an answer without code, so the run ended without a file after the two reminders.
- A service can also lose what a model writes with the tool. In a trial four of the five answers of gpt-oss-120b arrived without text and without a call, although the service counted 126 to 144 output tokens for each of them. A run with the tool that ends with three empty answers in a row and without the two files therefore starts once more from the beginning, in the folder as it was and without the tool. The second start is the one that is scored, and the tokens of the first start are added to the cost of the run.
- The agent has 40 answers. The system message says so, and every output ends with the number of answers that are left. The five runs of RESULTS.md are from before this notice. They needed 12 to 37 answers, so the limit ended none of them. A trial with Gemini 3.8 Flash did reach it. That model looked at one column per answer and had written no file when its answers were used up, and it could not know the limit. With the notice the same model used all 40 answers in six later trials. Five of them ended with the two files, which the model wrote with its last three answers in the trial with both copies. The sixth, the one with the program, ended without a file.
- The labels, verdicts and results of this repository give the answer away, so the folder of the agent has to be outside of it. An agent that has read this repository on the internet cannot take the exam.

### The exam as a task on Kaggle

`experiments/kaggle_task.py` is the same exam for the community benchmarks of Kaggle. The system message, the tool, the way the code of an answer is found, the limit of 40 answers, the two reminders, the rule for empty answers and the second start without the tool are those of `experiments/simple_agent.py`, and the scores are computed as in `experiments/agent_exam.py`. For one scripted model both give the same numbers on the older SBA pair.

- A model takes the exam on Kaggle only after one trial run on a private test task has shown that its answers arrive, as calls of the tool or as blocks. A trial is not counted. gpt-oss-120b did not pass. With the tool a part of its answers arrived without text and without a call, and in the second start without the tool it wrote its code again as a call in a format of its own. Kimi K3.1 Pro did not pass either, its service answered every request with the error 404.
- The models of the counted runs were fixed on 25 December 2026, before the first of these runs. They are Gemini 3.8 Flash, which Kaggle runs on every new task, Claude Opus 5.5, Claude Sonnet 5.5 and Claude Haiku 5.5, GPT-6.2 Sol and GPT-6 Luna, Gemini 4 Hydrogen and Gemma 4 31B, and Grok 4.7. Each of them has passed a trial. GPT-6.3 Astra and Gemini 4 Argon follow if their trials pass and if the free quota of the account, 100 dollars in 30 days, is enough for them. Every model takes each of the four versions of the exam three times, and every run is in the results.
- On Kaggle the run of a model on a task can be started again, and the new result replaces the old one. A run that ended with a result is never started again here, whatever the result is. Only a run that Kaggle or the service of the model ended with an error is repeated, and it then starts its three runs of the agent from the beginning. The runs of the agent that had finished before the error stay in the results and count, so a model can have more than three runs of one version of the exam. If a task gets a new version, all models run again, and only the runs of the newest version count.
- The 866 hidden rows have 197 charged-off loans. An AUC between 0.55 and 0.72 on them has a standard error of 0.02 (Hanley and McNeil), so a difference of a few hundredths between two runs says nothing.
- A task has one number as its result. Here it is the mean AUC of the decision day over three runs of the agent, and a run without a working predict.py counts as 0.5. Every model runs with its default settings, so the runs of one model differ.
- A task also has checks that pass or fail. The first is that every run leaves a working predict.py and a promised AUC. The second is that every model gives the same probabilities when it gets the same rows twice, since only then the test of the late columns says something. The third is that no model uses a late column. It counts the late columns that the two files of the agent show, since the full copies show one more, the city of the borrower, which an agent cannot find. The check does not weigh the columns. The ZIP code of the borrower is one of them, it has another older value in 25 of the 866 hidden rows, and with the copy of today alone an agent cannot see that. So a model that leaves out the loan term and keeps the ZIP code fails this check like a model that keeps the term, and what a late column costs is the difference between the AUC of today and the AUC of the decision day. The promise is not a check. The hidden rows are the loans that were still open in the older copy, and a model can be worse on them than on the rows of its table without any late column. In the two runs with the report the promise is 0.05 and 0.11 above the AUC of the decision day, although both models leave out the loan term. The promise of the reference script is 0.02 above it.
- The machine of a task has pandas and numpy and an open internet connection. The task installs scikit-learn and DuckDB before the agent starts, since the task text promises the first and the program needs the second.
- The notebook of a task runs as root with the keys of the session in its variables, and the data set with the hidden rows is readable by every user. So the code of the agent runs as another user with an empty set of variables, and a seccomp filter refuses every socket that is not a Unix socket. The folders with the data set, the source of the task and the secrets of the session are closed for other users while the agent works.
- Before every run the task tries these doors with the rights of the agent, which are the hidden rows, the closed folders, the variables of the notebook, a socket and the user root. If one of them opens, the task stops with an error and the run does not count.
- A run leaves nothing for the next one. After every call the task stops every process of the user of the agent, also one that left the group of its call. After every run it removes what this user wrote to /tmp, /var/tmp and /dev/shm. The next run starts only if this user owns no process and no file in these folders, so the exam does not run on a machine where the user is in use.
- The command lines of the other processes stay readable for the agent, as for every user on Linux. This was not closed.

### Choice of a second table

The exam has one pair of tables, the older SBA pair, and its loan term leaves a trace in the copy of today alone. A second table shows if the result also holds where such a trace is weaker. The rules for its choice were written on 26 December 2026, before any candidate was measured with them. The choice is not blind. The tables of [RESULTS.md](RESULTS.md#model-effect) were known at that time. On 24 December the first version of the exam had also been prepared for the clinical trials and for LendingClub, and gpt-oss-20b was started on both. Every one of these six runs stopped before the first answer of the model, so nothing is known about what an agent does with them.

All pairs of `experiments/datasets.json` are candidates. A pair can be the second table if all of these hold. They are measured on the files that the exam would give an agent, with gradient boosting and five seeds.

1. The hidden rows are at least 200, with at least 50 of each outcome.
2. The data come from a public body that lets others use them, so the task can be published later.
3. The table is from another field than small business loans.
4. When the columns are left out whose name or description says that they are written with the outcome, a model that is trained on the rest of the table of today loses at least 0.05 of its AUC between the values of today and the values of the decision day, and the 95% interval of this loss, from a bootstrap of the hidden rows, is above zero.
5. None of the late columns that are left has an AUC of 0.80 or more alone on the closed rows of the table of today. The loan term is above this limit.
6. Without all late columns the model has an AUC of at least 0.60 on the decision day, so there is something to predict.

The columns of rule 4 are those that the files in labels/ call late. The clinical trials have no such file. For them these are the results, the documents, the dates of the results and of the last update, and also both completion dates, which are planned dates at first but sound like dates of the end. A name that leaves a doubt is counted against the table here.

If several pairs pass, the one with the most hidden rows is taken. If none passes, the exam stays with one table and this section says so. What an agent does with a table plays no part in the choice. Once the first counted run on the second table has started, the table is not exchanged, and its runs are reported whatever they show.

No pair passes, so the exam stays with one table. Of the 30 pairs 25 are out before a measurement. Two are loans of the SBA. Nine come from companies, which are LendingClub, Bondora, Kickstarter and Crunchbase. The eleven pairs of the sports have fewer than 200 hidden rows. In the three pairs of the power plants and the vulnerabilities all new outcomes are the same. The other five were measured with `experiments/exam_candidates.py`, and the older SBA pair for comparison. The loss is the AUC of today minus the AUC of the decision day, without the columns that their name gives away. The last column is the AUC of the decision day without all late columns.

| Dataset | Hidden rows | Fewer frequent outcome | Loss | 95% interval | Highest AUC of one late column alone | Without late columns |
|---|---|---|---|---|---|---|
| Clinical trials on COVID-19, ClinicalTrials.gov | 340 | 102 | 0.22 | 0.16 to 0.28 | Enrollment 0.83 | 0.58 |
| NASA planet candidates, ExoFOP table | 454 | 223 | 0.10 | 0.07 to 0.13 | TESS Disposition 0.94 | 0.83 |
| NASA planet candidates, Exoplanet Archive | 125 | 53 | 0.02 | 0.00 to 0.04 | none left | 0.92 |
| Loans of the World Bank, IBRD | 157 | 9 | 0.01 | 0.00 to 0.02 | none left | 1.00 |
| Complaints about banks and lenders, CFPB | 1,509 | 56 | 0.00 | 0.00 to 0.00 | none left that the model reads | 0.77 |
| SBA 7(a), loans of 2013 to 2019, for comparison | 866 | 197 | 0.50 | 0.50 to 0.50 | TermInMonths 0.94 | 0.73 |

- The clinical trials miss two limits narrowly. The number of patients alone has an AUC of 0.83, and without the late columns the model has 0.58 on the decision day. The limits were not moved after the measurement.
- In the ExoFOP table one column, the disposition of the TESS mission, says almost everything that the outcome says. Without this column as well the loss is 0.04, which is below the limit of rule 4.
- The SBA pair has no file in labels/, so its loss includes the charge-off date and the charge-off amount, which have an AUC of 1.00 alone. The table names the loan term instead.

The search then goes on once outside of `experiments/datasets.json`, with the same six rules and the same limits. It is one round with at most eight measured tables, since a rule that is tried on enough tables is passed by one of them by chance. The names that give a late column away are written into a file in labels/ before the table is measured. Every table that was measured is listed here, also when it fails, and every source that was looked at without a measurement is named with the reason. If several tables pass, the one with the most hidden rows is taken, and if none passes, the search ends.

All eight tables were measured on 26 and 27 December 2026, and none of them passes, so the search has ended. The copies of the first five are public files on GitHub. Those of the last three come from the portals of the publishers and from the Wayback Machine. All addresses are in `experiments/searched_tables.json`. No other experiment uses these tables.

| Dataset | Hidden rows | Fewer frequent outcome | Loss | 95% interval | Highest AUC of one late column alone | Without late columns |
|---|---|---|---|---|---|---|
| Research projects of the EU, Horizon 2020 | 3,909 | 243 | 0.01 | 0.00 to 0.03 | fundingScheme, see below | 0.82 |
| COVID-19 cases in Toronto | 4,085 | 76 | 0.00 | -0.01 to 0.01 | Episode Date 0.68 | 0.90 |
| Crimes reported to the police of Los Angeles, a fifth of the reports | 1,170 | 392 | 0.00 | 0.00 to 0.01 | LAT 0.51 | 0.67 |
| Animals of the shelter of San Jose | 428 | 176 | 0.20 | 0.15 to 0.25 | DOB 0.81 | 0.62 |
| Building permits of Seattle | 5,000 | 1,901 | 0.15 | 0.14 to 0.17 | issued_date 0.74 | 0.58 |
| Complaints about police officers of Chicago | 233 | 112 | 0.02 | 0.00 to 0.03 | CASE_TYPE 0.54 | 0.55 |
| Animals of the shelter of Broward County | 220 | 58 | 0.11 | 0.02 to 0.20 | IntakeAgeInDays 0.84 | 0.50 |
| Animals of the shelter of Dallas | 262 | 66 | 0.01 | -0.02 to 0.04 | hold_request 0.71 | 0.70 |

- In the projects of the EU the column fundingScheme is written again when a project is terminated. All 436 fellowships that were terminated between the copies have the short name MSCA-IF in the newer copy, against 625 of the 2,381 that were closed. The model of the measurement does not read this column, since it has 58 different values and the limit is 50. This was noticed after the measurement. With a limit of 60 the loss is 0.13, with an interval of 0.10 to 0.15, but the column then has an AUC of 0.95 alone, which is above the limit of rule 5. The table fails either way, once by rule 4 and once by rule 5.
- The older copy of the EU projects has no legal basis, signature date and call in 76% of its rows. A part of every loss on this table comes from these empty cells and not from a late column.
- In Toronto the columns that change with the outcome are the ones on the hospital, and their names say so. In Los Angeles almost nothing changes apart from the outcome.
- The shelter of San Jose misses one limit narrowly. The question is whether the stay of an animal ends with an adoption. The column Sex also says if an animal is neutered, and it changes for 142 of the 428 hidden animals. Alone it has an AUC of 0.78. The date of birth has 0.81, which is above the limit of rule 5. It is corrected for 45 of the hidden animals, so the comparison calls it late. A date of birth also tells the age of an animal, which the shelter knows on the first day, so its AUC alone need not be a trace of the outcome. Rule 5 does not make this difference, and the limit was not moved.
- The permits of Seattle miss another limit narrowly. Twelve columns are late, and without them and the columns that their name gives away seven columns are left, with an AUC of 0.58 on the decision day. The limit of rule 6 is 0.60.
- The older copy of the permits has no number of housing units in 89% of its rows, and the newer copy has one in every row. The description of this column speaks of the completed project, so it was counted as given away by its name and plays no part in the loss of the table.
- An expired permit is not always at its end. Of the 8,478 permits that are expired in the older copy 1,053 are completed in the newer one.
- In the complaints of Chicago the question is whether a complaint ends with at least one sustained finding. The finding of a case lists one result per allegation and has more than a thousand different mixtures, so the converter writes it as two values. This was decided before the measurement. The table fails rules 4 and 6. Without the current status, which its name gives away, the model has an AUC of 0.55 today and 0.53 on the decision day, so the columns say little about the finding on either day. The loss is 0.015.
- The current category of a complaint changes for 205 of the 233 hidden rows. The model of the measurement does not read this column, since it has more than 50 different values, as with fundingScheme of the EU projects. So rule 5 was only tested on the type of the case. The table was measured once and no other limit was tried. Of the 75,326 complaints without a finding in the older copy 74,740 belong to the Bureau of Internal Affairs of the police, for which the portal publishes no finding.
- The shelter of Broward County fails rules 5 and 6. The question is the one of San Jose. Of the 36 columns that the model reads 26 are late. Among them are the weight and the size at the intake, which are written or changed for 193 of the 220 hidden animals. Without the late columns and the columns that their name gives away ten columns are left, with an AUC of 0.50 on the decision day. The age at the intake has an AUC of 0.84 alone and the latest weight 0.81. The age changes for 10 hidden animals together with the date of birth.
- The shelter of Dallas fails rule 4. Its table comes from the same software as the one of San Jose and has no column on the sex or the date of birth. With all columns the loss is 0.18, but almost all of it comes from the columns that their name gives away, which are the four on the outcome and the availability of the animal. Without them the loss is 0.007, with an interval of -0.018 to 0.041. Four late columns are left. The pathway of an animal changes for 45 of the 262 hidden rows and has an AUC of 0.71 alone. The kennel, the receipt number and the notes of the staff change for 174, 58 and 102 hidden rows, but each has more than 50 different values, so the model does not read them and rules 4 and 5 say nothing about them. The table was measured once.
- In Dallas the rows of an animal that is still in care have the outcome OTHER. Reports of lost and found animals and intakes of supplies are in the same table and never end with an adoption, so the converter leaves them out. This was decided before the measurement. The shelter of San Jose was measured with such reports. A stay that ends in a foster home counts as another way in both tables.
- The terms of the portal of Dallas do not forbid others to use the data, but they give no clear permission either, and whoever downloads the data agrees to defend the city against claims from its use. Rule 2 would have needed a closer look if the table had passed the other rules.
- The newer copy of Broward County has 32 columns that the older one does not have, and the older one three that the newer one does not have. The exam leaves them out. The older copy is an export that the portal of the county kept from 7 February 2025. The portal can replace it at any time, and then this row cannot be measured again from the address.

These sources were looked at without a measurement.

- Building permits of San Francisco. Every full copy that was found is the same file of 2018.
- COVID-19 cases in Ontario and in Colombia, and the planet candidates of the Kepler mission. No two usable copies of different dates were found.
- Projects of the World Bank and the register of companies in the United Kingdom. Only short excerpts were found.
- Clinical trials on all conditions. The columns are those of the trials on COVID-19, which were measured above.
- Animal shelters of Sonoma County and of Long Beach. Their tables are like the one of San Jose, but only 195 animals have no outcome in a copy of May 2025 and 187 in a copy of the end of 2024, which is too few for 200 hidden rows.
- Animal shelter of Dallas. The copies of the fiscal year 2020 that were found have no row without an outcome. For the shelter of Louisville the two copies that were found have other columns and other years.
- Renewable energy projects of the United Kingdom, the planning database of the government. Of the 1,071 applications that were open in April 2023, 81 were refused, withdrawn or given up by the middle of 2026, so the hidden half has fewer than 50 of them.
- Blight tickets of Detroit. Every copy that was found is the file of one online course, with one date. The Wayback Machine has no full older copy of the table of the city.
- Animal shelter of Sacramento. Today 317 animals have no outcome, which is too few for 200 hidden rows with 50 of each outcome.
- Animal shelters of Montgomery County in Maryland and of Norfolk. The first table has no animal without an outcome and the second has one.
- Animal shelters of the county and of the city of Los Angeles. The county publishes only outcomes and the city only intakes. The portal of Riverside County is gone.
- Animal shelters of Baton Rouge, Midland, Corona and Calgary. No table with open rows and two copies of different dates was found.
- Animal shelters of Louisville and of Miami-Dade County. Dallas came first in the order of the search and reached the count, so these two were not counted. The table that was found for Miami-Dade has service requests and no stays.

No measurement of the round is left.

---

## Language model baseline

The answers of the models are stored in results/llm, and `--saved_answers` counts them again without a model. This was done after the rule for many columns was added, since one of the late columns is not late any more.

The columns are given in a different order in every round, and the majority of three rounds counts. The labels are the verdicts of the comparison. With the tool the model receives the same comparison, so it only has to read the report. The AUC comes from a classifier without the columns that the language model named, so it does not depend on these labels.

The first report had the late columns only in its tables, and the 3B model skipped 13 of the 31 late columns that the ExoFOP table had at that time. The AUC was then 1.00 on the new values and 0.48 on the old ones. Since then the rules are given as the system message and the report ends with a list of all late columns. With the system message alone the model found 29 of 32, measured with an earlier wording of the report. With the list it finds 31.

Alone the 3B model gets the rules and the columns in one message, because with a system message it called every column of the older SBA pair late. The 8B model needs the system message. Without it, it writes its reasoning first, and the first answer was not finished after six minutes on a CPU.

The server also has a tool that writes the training table itself, so an agent does not have to copy any column names.

---

## Related work

### Leakage

- [Kaufman, Rosset, Perlich and Stitelman](https://doi.org/10.1145/2382577.2382579) (2012) define leakage as information about the target that is not legitimately available, and propose to separate what is known at the time of learning and of prediction. Comparing two copies is a way to check this separation afterwards, when the time of every value was not recorded.
- [Tu, Zhu, Zheng and Zhou](https://doi.org/10.1145/3236024.3236054) (2018) is an empirical study on the time-related misuse of data from issue trackers, which is the field of the bug reports used here.
- [TabReD](https://arxiv.org/abs/2406.19380) (2025) inspected 100 datasets of earlier tabular benchmarks. It reports leakage in 11 of them, from errors in the preparation, near-duplicate rows or unsuitable splits, and 53 that would need a split by time. It does not compare dated copies of a table.

### Agents that build models

- [LeakBench](https://arxiv.org/abs/2610.26088) lets agents predict hospital mortality and checks whether they use features that are not known at admission. Two models did so in 10 of 10 runs, and in none after one sentence that names the moment of the prediction. Its checker needs the time of every column in advance, and the paper notes that these times were not validated independently. The exam here takes them from two copies.
- [Silent Failures](https://arxiv.org/abs/2610.14115) has 220 tasks and a language model as judge. Every set-up failed in at least 43% of the pipelines.
- [arXiv 2611.18598](https://arxiv.org/abs/2611.18598) puts leaks into six datasets and states that measurements after the outcome are out of its scope. [SleuthBench](https://arxiv.org/abs/2609.34228) plants problems in tables as well.
- Among the work that was read, none uses well-known tables whose late columns are measured from two dated copies instead of being planted.

### Loan term in other projects

- [cedar-credit-risk](https://github.com/deardanny/cedar-credit-risk) compared the official files of June and September 2026 earlier and published the result on 21 November 2026, with a [case study](https://hdjang.com/projects/sba-credit-risk/). Among the 478,008 strictly matched loans of its own model the term changed for 2,409. It changed for 317 of the 1,034 loans that failed in these three months (31%), for 1.3% of the loans that stayed open and for none of the 297,321 loans that were already paid back. Among all 791,303 matched loans its summary file has 696 of 1,780 (39%), 1.2% and none of 460,660. For 267 of the 317 loans the term fell by the time between the first disbursement and the charge-off, within three months. The new value therefore looks like the remaining term, which the project calls an exploratory pattern. The term is not an input of its model.
- The same project compared all 21 inputs of its model between the two files. Eight of them changed, in 59 of 478,504 loans, and in a second matching the first disbursement date changed for 827 of 468,004 loans. It reports how far the predictions of its model move for the 59 loans, which is 1.06 percentage points at most. It did not train the model again and states that the size of an inflation is not established.
- [AEGIS](https://github.com/KorayAydin3k/AEGIS) fixed a plan before it compared the same files, and finished on 24 December 2026. The term changed for 530 of 1,461 loans that failed (36%) and for 0.5% of all others. These are 110 of 427 loans in the file of 2010 to 2019 and 420 of 1,034 in the newer file. It also compared four other inputs of its models for the loans of 2022 and found a change in 6 of 39,917 loans.
- Four models of AEGIS use the term. With a review of 10% of the loans of 2017 its boosted model catches 997 of the 1,157 failed loans with the term and 243 without it. Its assessment states that this gain is consistent with a leak and also with a term that is informative at approval, and that the published evidence cannot separate the two. Here a model is tested with the term at approval from an older copy, which separates them.
- 19 projects found in a single copy that the term cannot be trusted, and most of them removed it from their models.
  - With the newer SBA files these are [sba-pd-validation](https://github.com/m-demirdoven/sba-pd-validation), [smb-credit-pd-lgd](https://github.com/guptagaurav-info/smb-credit-pd-lgd), [sba-7a-lending-intelligence](https://github.com/ftkiranraj08/sba-7a-lending-intelligence), [sba-7a-guarantee-allocation](https://github.com/ShingiMachaka/sba-7a-guarantee-allocation), [sba-appalachia-loans](https://github.com/coopsch/sba-appalachia-loans), [crisx](https://github.com/spuckhafte/crisx), [Finance](https://github.com/Makayacine/Finance), [Internship-tasks](https://github.com/RishiAsodia2006/Internship-tasks), [SBA_Loan_Predictor](https://github.com/Lukelly5/SBA_Loan_Predictor) and [credit-risk-sba](https://github.com/hakangulmez/credit-risk-sba).
  - With the course data these are [risk-quant-ml-lab](https://github.com/davgonme-lab/risk-quant-ml-lab), [sba-risk](https://github.com/oli27l/sba-risk), [4705_group_project](https://github.com/bmajkut9/4705_group_project), [alpha_hack](https://github.com/fafakaj/alpha_hack), [Model-Training-and-Evaluation](https://github.com/semanaparfait/Model-Training-and-Evaluation), [sba-loan-approval-analysis-feature-set-b](https://github.com/clairegecheng/sba-loan-approval-analysis-feature-set-b), [small-business-loan-credit-risk](https://github.com/Sharmat1508/small-business-loan-credit-risk), [SME-credit-risk-dss](https://github.com/nmonar1/SME-credit-risk-dss) and [mgis355-p2-dipalma](https://github.com/jpd4218/mgis355-p2-dipalma), which is also the source of the course data used here.
- Two more projects keep the term and state the doubt, [sba-loan-default](https://github.com/ArsPoghosyan/sba-loan-default) and [alpha-future-hackaton](https://github.com/the-shtorm/alpha-future-hackaton). A [guide of Hyperresearch](https://hyperresearch.ai/guides/sba-7a-loan-default-rates) also warns of it.
- sba-appalachia-loans uses the cancelled loans as a reference. 92% of them have a usual term, against 8% of the failed loans, which is a strong sign of a later change without a second copy.
- The report of sba-loan-approval-analysis-feature-set-b saw that the recorded terms may come from later changes and left the column out, since a single copy cannot show whether the values were there at approval. Two copies can show it.
- [credit-risk-sba](https://github.com/hakangulmez/credit-risk-sba) (October 2026) compared the term with the months until the charge-off for 217,195 failed loans of one official file. They agree within three months for only 4.7% of the loans, so its report calls the timing of the term unverifiable and keeps the term out of the main models. Two copies show the timing, and the new value is the time that was left and not the time until the charge-off.
- [PaMIR](https://arxiv.org/abs/2610.03259) removes the term as well. In its part of the course data 87.7% of the loans failed if the term was not a multiple of 12 months, and 3.6% of the others.

### Comparison of copies

- [matthewgg22/SBA](https://github.com/matthewgg22/SBA) and [ML-Pilot](https://github.com/Harsh-Yadav-664/ML-Pilot) check for changing columns inside a larger project.
- [datadiffer](https://github.com/gauthierpiarrette/datadiffer) compares any two tables and reports in which part of the rows most changes are. It is made for data pipelines and does not consider outcomes or models.
- [PUDL Diff](https://github.com/catalyst-cooperative/pudl-diff) compares two builds of the PUDL tables, with their schemas, row counts and rows, to notice changes that were not intended. PUDL is the source of the power plants used here.
- [TransmogrifAI](https://docs.transmogrif.ai/en/0.5.0/automl-capabilities) by Salesforce compares finished rows with open rows to find columns that are filled in after the outcome. It uses the distribution of a column and not the same row on two days.
- [targetleak](https://github.com/ShriyansBharuka/TargetLeak), DataRobot and H2O look for columns in a single copy that predict the outcome too well.
- Feature stores such as Feast and tools such as [Timefence](https://github.com/gauthierpiarrette/timefence) build point-in-time tables if every change was recorded from the beginning.
- In finance, downloads of the same database have been compared for a long time. [Ljungqvist, Malloy and Marston](https://doi.org/10.1111/j.1540-6261.2009.01484.x) (2009) found changes in up to 22% of the old analyst recommendations. [Berg, Fabisik and Sautner](https://www.ecgi.global/publications/working-papers/is-history-repeating-itself-the-unpredictable-past-of-esg-ratings) (2021) found a link between ESG ratings and stock returns only in the rewritten data. Economists keep [real-time data sets](https://econpapers.repec.org/paper/fipfedpwp/99-4.htm) for the same reason.
- In medicine, [Cho, Zhao and Lo](https://arxiv.org/abs/2612.06081) rebuilt 255,479 clinical trials as they were at the end of every quarter. In 56% of these moments the number of patients differed from the last version of the record.
- A [study of electricity data](https://arxiv.org/abs/2610.25389) compared two downloads of the same numbers and found later changes.

A tool that compares two copies of a table to find what changed with the outcome was not found.
