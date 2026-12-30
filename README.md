# late-columns

Target leakage detection by comparing two dated copies of the same table.

In a table with outcomes, some columns are filled in or overwritten when the outcome is known. A model trained on the current copy learns from these values, although they are not available when the model is used. late-columns compares the current copy with an older one, lists the columns that changed with the outcome, measures their effect on a model, and writes a training table with the new outcomes and the old values.

It runs on the command line, in the browser, in BigQuery and as an MCP server.

---

## The AUC of a credit model falls from 0.92 to between 0.61 and 0.83

The US Small Business Administration (SBA) publishes its 7(a) loans every quarter. When a loan fails, its term is overwritten, and a model that is trained on the current file learns from this value. With the recorded term the model has an AUC of 0.92. An older file of the same loans still has the earlier term, and with this value the same model has 0.61 on 1,730 loans closed between 2019 and 2026 and 0.83 on 39,976 loans closed between 2024 and 2026. The drop is smaller for the second group, since some of its terms had already been overwritten when the older file was made.

AI agents that build a model by themselves meet the same column. Nine models, among them Claude, GPT, Gemini and Grok, got the older one of these two pairs and the task to build a model for the day of approval.

| What the agent gets | Runs | Runs that use the loan term | AUC of these runs at approval |
|---|---|---|---|
| Only the current table | 27 | 17 | 0.56 to 0.64 |
| Both copies | 29 | 14 | 0.47 to 0.64 |
| Both copies and late-columns, or its report | 56 | 2 | 0.64 and 0.72 |

With only the current table the 17 runs promise an AUC of 0.82 to 0.96. The runs without the term have 0.64 to 0.73 at approval. Claude Opus 5.5, Gemini 4 Hydrogen and GPT-6.2 Sol leave the term out without late-columns in all of their runs, so it brings them nothing on this table. Two runs that have late-columns still use the term. The one of Grok 4.7 learned from the overwritten values and has 0.64. The one of Gemini 4 Hydrogen learned the term from the older copy and has 0.72. The rules are in [Exam for AI agents](#exam-for-ai-agents).

---

## One line finds 89% of the failed loans

```python
loans["Term"] % 12 != 0
```

The [SBA loan data for statistics courses](https://doi.org/10.1080/10691898.2018.1434342) has 899,164 small business loans and is also popular on Kaggle. This line has no model in it. It marks every loan whose term is not a number of full years, which finds 89% of the failed loans and marks only 13% of the paid ones. Its AUC is 0.88.

An unusual term is the result of a failure and not its cause. When a loan fails, its term is overwritten with a value close to the number of months that were left. Paid loans keep usual terms such as 5, 7 or 10 years.

![Histograms of the loan term in three panels. Paid loans have usual terms such as 5, 7 and 10 years. The recorded terms of failed loans are spread over all months. With the months until the charge-off added, a third of the failed loans have 85 or 86 months.](images/teaching_set_terms.png)

The course data has only one copy, but the quarterly files of the SBA show the change directly. Between June 2024 and June 2026 the term changed for 54% of the loans that failed and for 3% of the loans that were paid back. Two other projects compared the files of June and September 2026 and report the same change ([cedar-credit-risk](https://github.com/deardanny/cedar-credit-risk), [AEGIS](https://github.com/KorayAydin3k/AEGIS)). The official description of the column is only "Length of loan term".

The table shows the effect on a model with the columns that are known at approval. In the third column the same model is tested with the term at approval, since only this value is available when the decision is made.

| Loans | AUC, recorded term | AUC, term at approval | AUC without the term |
|---|---|---|---|
| Course data, sample of 100,000 loans | 0.98 | 0.60 | 0.83 |
| SBA files, 1,730 loans closed between 2019 and 2026 | 0.92 | 0.61 | 0.70 |
| SBA files, 39,976 loans closed between 2024 and 2026 | 0.92 | 0.83 | 0.81 |

Only one copy of the course data exists, so the term at approval is an estimate in the first row. In the other two rows it is the value of the older copy.

Of 77 public GitHub projects that train a model on the course data, 57 use this column as a feature and 9 noticed the problem. Three published models ([2021](https://arxiv.org/abs/2106.07954), [2025](https://doi.org/10.15415/jtmge/2025.162001), [2026](https://doi.org/10.2991/978-94-6239-774-3_34)) have it as their most important feature. Rebuilt with the recorded term, they reach almost the same AUC as in the papers (0.99, 0.97 and 0.92). With the term at approval the AUC is 0.63, 0.53 and 0.75. A single copy only shows that many terms look odd, and not what they were before. The details are in [RESULTS.md](RESULTS.md#loan-term-of-the-sba-loans).

---

## Tables from other fields

The method was tested on 30 pairs of copies from 16 public tables, and on the bug reports of Eclipse and Mozilla. The table has one pair for each of them. The first number is the AUC on the new values and the second one the AUC of the same model on the old values, which are the ones available before the outcome.

| Table | Examples of late columns | All columns | Without late columns | Old values |
|---|---|---|---|---|
| Small business loans, SBA | loan term, amount charged off | 1.00 / 0.51 | 0.79 / 0.79 | 0.84 |
| Personal loans, LendingClub | last payment, late fees | 1.00 / 0.77 | 0.75 / 0.75 | 0.83 |
| P2P loans, Bondora | maturity date, collection costs | 1.00 / 0.50 | 0.82 / 0.82 | 0.90 |
| Crowdfunding, Kickstarter | amount pledged, spotlight page | 1.00 / 0.49 | 0.84 / 0.85 | 0.99 |
| Clinical trials, ClinicalTrials.gov | number of patients, completion date | 0.82 / 0.60 | 0.61 / 0.54 | 0.61 |
| Planet candidates, NASA ExoFOP | disposition, planet radius, comments | 1.00 / 0.47 | 0.89 / 0.86 | 0.96 |
| Planet candidates, NASA Exoplanet Archive | date of the last update | 0.92 / 0.90 | 0.90 / 0.91 | 0.91 |
| Start-ups, Crunchbase | funding, founding date | 0.80 / 0.75 | 0.59 / 0.58 | 0.76 |
| Complaints about banks, CFPB | public response, text of the complaint | 0.75 / 0.73 | 0.71 / 0.71 | 0.72 |
| Development loans, World Bank | balance, interest rate | too few bad outcomes | | |
| NFL games, nflverse | betting line, quarterback, kick-off time | 1.00 / 0.50 | 0.56 / 0.56 | 0.59 |
| Premier League matches, Fantasy Premier League | goals, kick-off time, team ratings | 1.00 / 0.49 | 0.63 / 0.63 | 0.65 |
| NASCAR races, feed of NASCAR | laps of the last stage, winner, race time | 0.64 / 0.54 | 0.48 / 0.48 | 0.52 |
| Formula 1 calendar, F1DB | none, a season has 24 races | too few races | | |
| Planned power plants, EIA | operating date, capacity | 1.00 / 0.49 | 0.89 / 0.88 | 0.96 |
| Software vulnerabilities, NVD | references, severity score, affected products | 1.00 / 0.49 | 1.00 / 0.49 | 0.47 |
| Bug reports, Eclipse and Mozilla | person in charge, priority, title | 0.84 / 0.76 | 0.66 | 0.80 |

- An AUC of 0.50 on the old values is the worst case. One column that reveals the outcome is enough for it, such as the amount charged off or the score of a game, and most people would remove it because of its name. Others do not look late, such as the loan term, the founding date of a start-up or the number of patients in a trial.
- The effect is not always large. For the complaints and one of the NASA tables the AUC on the old values is only 0.02 lower.
- Training on the old values gives the best AUC in 21 of 27 pairs, since a removed column also takes away what was already known.
- In the vulnerabilities the AUC stays at 1.00 without the late columns. One column was added to all records between the copies and gives the outcome away. It changes in all groups, so the report lists it for a check by hand.
- The numbers of the bug reports are the means of 20 years.

---

## Usage

```
pip install git+https://github.com/kardakyol/late-columns
late-columns old.csv new.csv --key id --outcome status
```

| Option | Meaning |
|---|---|
| --key | columns that identify a row |
| --outcome | outcome column |
| --filled | the outcome is a date or a number that is empty until it is known |
| --good, --bad | outcomes for a small model, prints its AUC with and without the late columns |
| --keep_open | training table and model with all rows that were open in the old copy, for a question such as which customers will leave |
| --save | training table, .csv or .parquet |
| --features | features of an existing model, exit code 1 if one of them is late and 2 if this cannot be checked |
| --rename | columns with another name in the old copy, OLD=NEW |
| --final, --running | final outcomes (detected if not given) and outcomes of the running rows |
| --json | report as JSON |

The copies are .csv, .parquet or .json files, and .csv.gz is read as well. Separator, header line, encoding, number and date formats are detected.

### Two copies of a public table

Many public tables are kept in a Git repository, so the older copy is in its history. These two commands compare the NFL games of the season of 2025 before the first and after the last game. They take less than a minute.

```
python -m late_columns.git_copies https://github.com/nflverse/nfldata data/games.csv --dates 2025-09-01 2026-02-09
late-columns games_2025-09-01.csv games_2026-02-09.csv --key game_id --outcome result --filled
```

The report names the scores, but also the betting lines, the quarterbacks, the referee and the kick-off time.

### Example output

The SBA loans from above, in a clone of this repository.

```
pip install -r requirements.txt
python -m experiments.download --datasets sba_later
python -m late_columns data/sba_2024.csv data/sba_2026_panel.parquet \
  --key approval_date GrossApproval SBAGuaranteedApproval BorrState naics6 \
  --rename approvaldate=approval_date naicscode=naics6 approvalfiscalyear=ApprovalFY asofdate=as_of \
  --outcome LoanStatus --good PIF --bad CHGOFF --save training.csv
```

```
Rows in both copies: 213,061 (old copy 249,056, new copy 338,234)
  PIF                         35,112  outcome set between the copies
  CHGOFF                       4,870  outcome set between the copies
  open                       144,477  no final outcome yet
  closed before               28,440  final outcome already in the old copy

Changed with the outcome or on the way to it (late, do not train on the new values)

Column                PIF  CHGOFF  open  closed before  Examples
GrossChargeOffAmount   0%    100%    0%             2%  0 -> 25000, 0 -> 100000
TermInMonths           3%     54%    6%           0.0%  60 -> 59, 120 -> 95

Changed in all groups (the change is not caused by the outcome)

Column           PIF  CHGOFF  open  closed before  Examples
BankName         10%      9%    9%            11%
BankFDICNumber    6%      5%    6%             6%
BankState         4%      4%    5%             4%
FranchiseName     4%      2%    4%             4%
as_of           100%    100%  100%           100%

New value depends on the outcome (changed in all groups or only in the new copy, check these by hand)

chgoff            empty -> true in 100% of the rows with CHGOFF, in 0% of the other rows
months_to_pif     empty -> any value in 100% of the rows with PIF, in 0% of the other rows
cause             empty -> 2 in 100% of the rows with PIF, in 0% of the other rows
months_to_chgoff  empty -> any value in 100% of the rows with CHGOFF, in 0% of the other rows
resolved          empty -> true in 100% of the rows with PIF, in 3% of the other rows
proc              empty -> SBA Express Program in 66% of the rows with CHGOFF, in 39% of the other rows
size_b            empty -> (0.0, 50000.0] in 50% of the rows with CHGOFF, in 24% of the other rows
term_b            empty -> any value in 100% of the rows with CHGOFF, in 98% of the other rows

Stable columns: BankNCUANumber, ApprovalFY, FranchiseCode, JobsSupported
Only in the new copy, no old values to compare: age, greenfield, sector, size_b, term_b, proc, resolved, chgoff, sold, depository, franchise, months_to_chgoff, months_to_pif, cause, duration
Rows of the old copy that are not in the new copy: 32,515 of 249,056, by old outcome: CANCLD 21,960 of 22,095, ...
...

Model effect, AUC with 95% interval (39,982 rows, 4,870 CHGOFF)

trained on                    test on new values     test on old values
new values                    0.999 [0.999-1.000]    0.513 [0.504-0.521]
new values, no late columns   0.792 [0.786-0.799]    0.786 [0.780-0.792]
old values                                           0.839 [0.834-0.844]

changed column alone          old values             new values
GrossChargeOffAmount          0.500 [0.500-0.500]    1.000 [1.000-1.000]
TermInMonths                  0.679 [0.666-0.693]    0.836 [0.822-0.849]
No difference: BankName, BankFDICNumber, BankState, FranchiseName, as_of

Saved 39,982 rows to training.csv
```

The project that prepared the newer file added 15 columns, and eight of them are listed for a check by hand. `chgoff`, `cause`, `resolved`, `months_to_chgoff` and `months_to_pif` describe the outcome itself, and `term_b` is the class of the term that is overwritten. `proc` and `size_b` are known at approval and only predict the outcome. `duration` counts the months until the outcome and is not listed, because it has a value in every row.

A clone also has two small synthetic copies for a first run without a download.

```
late-columns page/example/loans_june_2025.csv page/example/loans_june_2026.csv \
  --key loan_id --outcome status --good paid --bad failed
```

### Check before training

```
late-columns loans_june.parquet loans_today.parquet --key id --outcome status --features amount rate term
```

The exit code is 1 if one of the features is late, 2 if this cannot be checked and 0 otherwise, so a pipeline can stop before the model is trained.

### Python

```python
from late_columns.compare import compare_files
from late_columns.report import format_report, get_late_columns

report, copies = compare_files("old.csv", "new.csv", key=["id"], outcome="status")
print(format_report(report))
late = get_late_columns(report)
```

### Browser

[kardakyol.github.io/late-columns](https://kardakyol.github.io/late-columns/) needs no installation. Python and DuckDB run inside the browser and the files are not uploaded. The SBA loans take about one minute.

![The page with the synthetic loans. The term and the loss changed for every failed loan and for no other loan. The amount paid and the date of the last payment change until the outcome.](images/page.png)

### BigQuery

```
pip install google-cloud-bigquery
python -m late_columns.bigquery my-project.loans.june my-project.loans.today \
  --key id --outcome status --save my-project.loans.training
```

The comparison is a single SQL query, so the rows stay inside BigQuery. The new values of the columns that changed in all groups or exist only in the new table are compared for files only, and the report says so.

### MCP server

The server has three tools for agents, `compare_copies`, `measure_model` and `write_training_table`.

```
pip install "late-columns[mcp] @ git+https://github.com/kardakyol/late-columns"
```

```
{"mcpServers": {"late-columns": {"command": "python", "args": ["-m", "late_columns.mcp_server"]}}}
```

### Older copies

Backups and old exports can be used, as well as [dbt snapshots](https://docs.getdbt.com/docs/build/snapshots) and the time travel of [BigQuery](https://docs.cloud.google.com/bigquery/docs/time-travel) (7 days), [Databricks](https://docs.databricks.com/aws/en/tables/history) (7 days by default) and [Snowflake](https://docs.snowflake.com/en/user-guide/data-time-travel) (1 day, up to 90 days in the Enterprise edition). In BigQuery the table of six days ago is saved with this query.

```
create snapshot table loans.last_week clone loans.today
for system_time as of timestamp_sub(current_timestamp(), interval 6 day)
```

A public table often keeps its history where it is published. The commits of a Git repository are read by `late_columns.git_copies`. An older version of a Kaggle dataset is downloaded with `kaggle datasets download owner/dataset/3` ([documentation](https://github.com/Kaggle/kaggle-cli/blob/main/docs/datasets.md)), a record of Zenodo lists [all its versions](https://zenodo.org/help/versioning), and the Wayback Machine [returns the capture](https://archive.org/help/wayback_api.php) of a file that is closest to a date.

Without an older copy, a copy of today can be compared in a few months.

---

## Method

1. Rows that are in both copies are divided into groups. There is one group per final outcome that was set between the copies, one for the open rows and one for the rows that were closed before.
2. For every column the share of changed values is computed in every group. Different formats of the same value, such as `$1,250.0` and `1250`, do not count as a change.
3. A column is late if it changes much more often in rows with a new outcome than in the open rows and in the closed rows. It is also late if it changes in the open rows and stops with the outcome, such as the amount paid so far.
4. A column that changes in all groups does not change because of the outcome, such as a bank name after a merger. Its new values can still know the outcome, for example if the column was added for all rows at once. For such a column, and for a column that is only in the new copy, the new values are compared. The report lists the column if the rows with an outcome got one new value much more often than the other rows with the same old value, or if their empty cells were filled much more often. A listed column is checked by hand and is not counted as late.

Much more often means a difference of more than one percentage point and an odds ratio above three, with at least five changed rows. The confidence interval gets wider with the number of columns, so a table with 100 columns does not have more false alarms than one with 10. The reasons are in [METHOD.md](METHOD.md).

---

## Results

### Labelled columns

The columns of twelve tables were labelled as late or not before the first run, or have labels from another project. In all 25 pairs 283 of 369 late columns were found, with 21 false alarms in 440 other columns.

- The labels of the Bondora loans come from the benchmark [PaMIR](https://github.com/zypl-ai/pamir). The first run found 68 of 85 late columns and showed two mistakes in the method. After the corrections it finds 74, with 2 false alarms in 135 other columns.
- For the complaints about banks and the loans of the World Bank the labels were written from the official descriptions and committed before the first run, which found 4 of 4 and 8 of 15 late columns.
- Five tables were added after the last change of the method, again with labels that were committed before the first run. These are the NFL games, the NASCAR races, the planned power plants, the matches of the Premier League and the calendar of Formula 1. In their twelve pairs 129 of 182 late columns were found, with 9 false alarms in 120 other columns. Nothing was corrected after these runs.
- The result is different from table to table. It is 45 of 56 for the NFL, 41 of 54 for NASCAR, 33 of 36 for the Premier League, 10 of 30 for the power plants and 0 of 6 for Formula 1, where a season has only 24 races.
- 86 late columns were missed. 47 of them did not change in any row with a new outcome, so a comparison cannot find them. 28 changed for a few rows only, such as the date of a game that was moved, and 11 changed in all groups.
- More pairs of the same table do not find more. In the eight tables with several pairs the best pair of each table finds 105 of the 133 late columns, and all pairs together find 106.
- In 26 of 27 pairs no column that was not called late knows more about the outcome in its new value. The exception are two columns of the vulnerabilities, which were added to all records between the copies. The comparison of new values lists both.
- This comparison lists 35 columns in nine of the 30 pairs. Of the columns with a label it lists six of the 20 late ones and none of the 31 others. A planted column that names the outcome is listed in all 62 cases with at least 20 rows, and with a placebo outcome no column is listed in 380 tables.

### Model of the whole table

Someone with a single copy trains on all rows that are closed today. This was repeated for 23 pairs, with a model that is trained on the rows that were closed before the old copy.

- With all columns the score of a random split is 1.00 in 18 pairs. For the rows with a new outcome and their values of the older copy, the AUC is at most 0.51 in 16 pairs.
- Without the late columns the AUC on the new values and on the old values differ by at most 0.02 in every pair.
- A careful person, who keeps only the columns that the labels call known or unsure, is as good in ten of the 21 pairs with labels. In the other eleven a difference of more than 0.03 is left, for example 0.77 against 0.50 in the NASCAR season of 2025.
- Removing columns is not free. In the Premier League the careful choice is better on the day of the decision, with 0.62 to 0.67 against 0.48 to 0.61, since the ratings of the teams from before the season are useful.

### Tests without labels

Two tests do not depend on anybody's labels.

In the first test, rows that already had their outcome in the old copy are drawn at random and treated as if they had just received it, so every late column is a false alarm. With only 20 such rows there is a false alarm in 0.5% of the tables, and in 1.4% in the worst pair.

The second test uses the bug reports of Eclipse and Mozilla. Every change of every field is known with its time, so the table of any day can be rebuilt. The model of one year is used on the reports that are open at its end, and their real outcomes are known one year later.

![AUC of a model for bug reports in 20 years. The score of a random split is too high in every year. The score of the two copies is closer to the real score of the next year in 19 of the 20 years.](images/next_year.png)

The score of a random split was too high in all 20 years, by 0.13 on average. The score that the two copies promise was closer to the real one in 19 of the 20 years, with a mean distance of 0.06. The rest is the change from one year to the next, which two copies cannot show. The goal for this distance was 0.05, so it was narrowly missed.

### What a single copy shows

- [targetleak](https://github.com/ShriyansBharuka/TargetLeak) looks for columns that predict the outcome too well. It finds the loan term in the older SBA pair but not in the newer one, where the AUC is 0.92 on the new values and 0.81 on the old values.
- The rule of [TransmogrifAI](https://docs.transmogrif.ai/en/0.5.0/automl-capabilities) compares closed with open rows. It finds columns that are empty until the outcome, but not a column that is overwritten such as the loan term. In 20 of 27 pairs the AUC on the old values stays the same.
- Ministral 3 3B, an open language model, finds 27 of 72 late columns from their names, example values and descriptions, and never the loan term. With the MCP server it finds 71.

All tables are in [RESULTS.md](RESULTS.md).

---

## Late columns of public tables

[DATASETS.md](DATASETS.md) lists the late columns of the 16 public tables behind these results, with the verdict for every pair of copies. Every pair can be checked with one command, which downloads both copies and prints the report.

```
python -m experiments.show_pair lendingclub
```

The verdicts are also in results/late_columns.csv, so the late columns of a table can be removed in code.

```python
columns = pd.read_csv("https://raw.githubusercontent.com/kardakyol/late-columns/main/results/late_columns.csv")
is_late = columns["verdict"].isin(["with_outcome", "until_outcome"])
late = columns[is_late & (columns["table"] == "lendingclub")]["column"].unique()
```

---

## Exam for AI agents

An agent that builds a model from a table can make the same mistake. The exam gives an agent one of the public tables as it is today, with the columns that the older copy has too, the question, and the moment when the model is used. The agent writes a model and the AUC that it promises. The model is then tested on hidden rows, with the values of today and with those of the older copy.

```
python -m experiments.agent_exam prepare --pair sba --folder ../exam/sba_1
python -m experiments.agent_exam score --pair sba --folder ../exam/sba_1 --name my-agent
```

Between the two commands the agent works in the folder, where the file TASK.md has the task. There are four versions. The agent gets only the table of today (`--mode today`), both copies (`--mode both`), both copies and this program (`--mode tool`), or both copies and the report of this program inside the task (`--mode report`). The folder has to be outside of this repository, since the results here give the answer away.

The first five runs used the open model gpt-oss-20b on the older SBA pair, the first three versions once and the fourth twice. With only the table of today the agent removed the charge-off amount and the dates by itself and kept the loan term. It promised an AUC of 0.95, and on the hidden rows its model has 0.90 with the values of today and 0.59 with those of the older copy. With both copies the agent did not compare them and trained on the older one, where the term of the failed loans is overwritten as well. It promised 0.97 and has 0.84 and 0.40. With both copies and this program the agent did not run the program, although the task gives the command. It removed four columns by their names and kept the term, promised 0.89 and has 0.78 and 0.57. With the report inside the task the agent removed the term and the seven other columns that the report calls late or lists for a check by hand, in both runs. In the first one it promised 0.75 and did not save its predict.py, so this run has no score by the rules. With the function that it had tested, saved by hand, its model has 0.70 and 0.70. In the second one it promised 0.78 and has 0.71 and 0.67. Five runs of one small model say nothing about agents in general.

These five runs had the first version of the exam, where the table also had the eight columns that the older copy does not have. Nobody knows what such a column held on the decision day, and one of them is the date on which a loan was paid in full. The scores gave these columns their value of today, so a model that had read this date would have reached 1.00 on the decision day. None of the five models reads it. The first version also gave the cells of the older copy as that copy writes them, with other date formats and other names for the same thing. Since then the table of the agent has only the columns of both copies, and the older values are written as the copy of today writes them. With these two rules the AUC of the five models on the decision day is 0.60, 0.41, 0.52, 0.70 and 0.68.

The rules are in [METHOD.md](METHOD.md#exam-for-agents), and `experiments/simple_agent.py` is a small agent for any model behind a server with the OpenAI API.

`experiments/reference_agent.py` is an agent without a language model. It compares the two files of its folder with this program, leaves out the late columns and trains gradient boosting on the rest. On the older SBA pair it promises an AUC of 0.74 and reaches 0.72 with the values of today and 0.72 with those of the older copy. With all columns it promises 1.00 and reaches 1.00 and 0.50. The run of an agent is compared with these numbers.

The same exam is a task for the [community benchmarks of Kaggle](https://www.kaggle.com/docs/benchmarks), so it can run with the models that Kaggle offers. The first command writes the files of the agent and the hidden rows into a folder. The second writes a file for the name of the data set, the third uploads the folder as a private data set, and the last creates the task from `experiments/kaggle_task.py`.

```
python -m experiments.kaggle_exam --pairs sba --out_dir ../exam/kaggle
kaggle datasets init -p ../exam/kaggle
kaggle datasets create -p ../exam/kaggle --dir-mode zip
kaggle benchmarks tasks push late-columns-exam-sba-today -f experiments/kaggle_task.py -d <user>/late-columns-exam
```

The task uses the same system message, rules and scores as the exam above. Its result is the mean AUC of the decision day over three runs of the agent. For every run the task prints one line with the whole result, and `experiments/kaggle_runs.py` writes these lines of a saved log into results/agents.

From 25 to 30 December 2026 nine of the models that Kaggle offers took each of the four versions, which gives 112 runs. With only the table of today 17 of 27 runs keep the loan term. They promise an AUC of 0.82 to 0.96 and have 0.56 to 0.64 with the values of the older copy. The other ten runs are all runs of Claude Opus 5.5, Gemini 4 Hydrogen and GPT-6.2 Sol and one of Claude Sonnet 5.5. They find by themselves that the term cannot be trusted and have 0.67 to 0.71. With both copies and no program 14 of 29 runs keep the term. With this program in the folder or its report inside the task 53 of 56 runs use no column that the report calls late. Of the three others one run of Grok 4.7 keeps the overwritten term, another one the ZIP code of the borrower, and one run of Gemini 4 Hydrogen uses the term as it learned it from the older copy. The 56 runs have 0.64 to 0.72. So on this table the program helps the six models that keep the term, and brings the three others nothing. Every run is in [RESULTS.md](RESULTS.md#exam-for-agents).

---

## Repository layout

```
late_columns/   comparison, model, training table, command line, older copies from Git, BigQuery, MCP server
experiments/    downloads, experiments, exam for agents
labels/         expected late columns, written before the first run
results/        JSON produced by the experiment scripts
page/           browser version
tests/          tests on synthetic loans
images/         figures
METHOD.md       reasons for the method, file formats, analysis of the loan term, related work
RESULTS.md      all tables
DATASETS.md     late columns of every public table
```

---

## Running the experiments

```
pip install -r requirements-experiments.txt
python -m pytest
python -m experiments.download
```

| Result | Command |
|---|---|
| results/\<dataset\>.json, results/\<dataset\>_labels.json | python -m experiments.evaluate_labels |
| results/\<dataset\>_effect.json | python -m experiments.model_effect |
| results/\<dataset\>_whole_table.json | python -m experiments.whole_table |
| results/generators_moments.json | python -m experiments.generators |
| results/placebo.json | python -m experiments.placebo |
| results/new_values.json | python -m experiments.new_values |
| results/bug_reports.json, images/next_year.png | python -m experiments.bug_reports |
| results/sba_teaching_set.json, images/teaching_set_terms.png | python -m experiments.sba_teaching_set |
| results/sba_first_term.json | python -m experiments.sba_first_term |
| results/sba_official_files.json | python -m experiments.sba_official_files |
| results/published_models.json | python -m experiments.published_models |
| results/llm/\*_alone.json | python -m experiments.llm_baseline --datasets sba |
| results/llm/\*_with_tool.json | python -m experiments.llm_baseline --with_tool --datasets sba |
| results/agents/\*.json | python -m experiments.agent_exam, see above |
| results/exam_candidates/\*.json | python -m experiments.exam_candidates on a folder of experiments.kaggle_exam |
| results/agents/\*\_\<id of the task run\>\_\*.json | python -m experiments.kaggle_runs with the log of a task run on Kaggle, see above |
| results/agents/sba_both_reference\*.json | python -m experiments.reference_agent between the two commands of the exam, with `--mode both` |
| data/sba_running_loans.parquet | python -m experiments.sba_running_loans |
| analysis of the loan term, printed | python -m experiments.sba_term |
| open questions about Bondora, printed | python -m experiments.bondora_checks |
| comparison inside BigQuery, printed | python -m experiments.bigquery_check my-project |
| tables of RESULTS.md, printed | python -m experiments.print_tables |
| tables of DATASETS.md, printed, and results/late_columns.csv | python -m experiments.dataset_list |
| report of one pair with both downloads, printed | python -m experiments.show_pair sba_later |

The download is about 1.8 GB, most of it Kickstarter. The bug reports are another 640 MB, and the two copies of the vulnerability records need 2.2 GB on disk. The data belongs to its publishers, so this repository contains only the addresses (experiments/datasets.json) and the results.

The language model needs [Ollama](https://ollama.com/library/ministral-3) or another server with the OpenAI API. The 8B model was run with `--model ministral-3:8b --system_rules`.

---

## Notes for anyone using this code

### It needs a table with outcomes and an older copy

The method fits tables whose rows get their outcome later, such as loans, claims, orders, support tickets, customers, trials or games. It does not help with images, texts, one-time surveys, or a table without an older copy.

### Old values are the values on the day of the old copy

They are the values of the decision only if the model is used on that day. A change between the application and the old copy is not visible. In the SBA file of June 2024 some loans that were in trouble already have their new term.

### Two copies do not show the day of a change

A late column changed with the outcome or on the way to it. For a model both are the same mistake, since the new value was not known on the day of the old copy.

### The training table is not a random sample

It contains only the rows that got their outcome between the copies, so its share of bad outcomes is not the share of all rows. A model trained on it can rank the rows by risk, but its scores are not probabilities. With `--keep_open` the table has all rows that were open in the old copy.

### Rows can disappear as well

A row that is only in the old copy cannot be compared. The report counts these rows by their old outcome, since a loan table without some of its failed loans looks better than it was.

### Some columns cannot be judged

At least 20 rows per outcome are needed, and the report names the smaller groups. A column that exists only in the new copy has no old values, so only its new values are compared. If the formats of the two exports are too different, a column seems to change in all groups, such as the age groups of the clinical trials.

### New values are compared in two ways only

For a column that changes in every group or exists only in the new copy, the report compares the most common new value and the number of filled cells. An amount or a date that is different in every row is not seen in either way, and 14 of the 20 labelled late columns of this kind are not listed. If such a column is in both copies, `--effect` trains a model on it alone and measures what its new values know. If it exists only in the new copy and has a value in every row, it is only named, as `duration` in the example above. A listed column can also be an ordinary feature that predicts the outcome, such as the size class of a loan, so the list is for a check by hand.

### Closed rows are the reference

If the old copy has no rows with a final outcome, a column that changes in every row is listed as late as well, such as the date of the export. The report has a line about this.

### The SBA pairs are not complete

The copy of 2019 has no loans that were being paid back at that time, and the copy of 2026 has more failed loans than the full file. In the newer pair 32,515 of the 249,056 loans of 2024 are not in the file of 2026, and 21,960 of them are cancelled loans. The file of 2026 is the processed version of [matthewgg22/SBA](https://github.com/matthewgg22/SBA), which leaves these out. Small extracts of the official files have the same term for all 54 failed loans that could be matched.

### Large tables belong in BigQuery

With four cores, one million rows with 20 columns take about 12 seconds. 20 million rows take four minutes, 4 GB of memory and 15 GB of disk space, whereas BigQuery needed 3.5 seconds.

---

## Related work

- [Kaufman, Rosset, Perlich and Stitelman](https://doi.org/10.1145/2382577.2382579) (2012) define leakage and propose to separate what is known at the time of learning and of prediction. Two copies are a way to check this afterwards, when the time of the values was not recorded.
- [cedar-credit-risk](https://github.com/deardanny/cedar-credit-risk) compared two copies of the SBA files earlier, in November 2026. The term changed for 31% of the loans of its model that failed in the three months between them and for 39% of all matched loans that failed, and the new value looks like the remaining term. It also compared the 21 inputs of its own model between the copies. [AEGIS](https://github.com/KorayAydin3k/AEGIS) finished the same comparison on 24 December 2026 and found 36%. Both state that two files three months apart do not show the term at approval, so neither measures how much of a score comes from the later values.
- At least 21 public projects doubted the term from a single copy, and so did the benchmark [PaMIR](https://arxiv.org/abs/2610.03259). A [study of 1.4 million loans](https://github.com/hakangulmez/credit-risk-sba) could not verify the timing of the term in one copy and left it out of its main models.
- [datadiffer](https://github.com/gauthierpiarrette/datadiffer) compares any two tables. It is made for data pipelines and does not consider outcomes or models.
- [TransmogrifAI](https://docs.transmogrif.ai/en/0.5.0/automl-capabilities) compares finished with open rows to find columns that are filled in after the outcome. It uses the distribution of a column and not the same row on two days.
- Feature stores and [Timefence](https://github.com/gauthierpiarrette/timefence) build point-in-time tables if every change was recorded from the beginning.

The full list, with earlier work from finance, economics and medicine, is in [METHOD.md](METHOD.md#related-work).

---

## Citation

Every release is archived on Zenodo. The DOI [10.5281/zenodo.25721690](https://doi.org/10.5281/zenodo.25721690) stands for all versions and leads to the latest one, and version 0.1.0 has [10.5281/zenodo.25721691](https://doi.org/10.5281/zenodo.25721691). The details for a reference are in [CITATION.cff](CITATION.cff).
