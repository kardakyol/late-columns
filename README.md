# late-columns

Target leakage detection by comparing two dated copies of the same table.

In a table with outcomes, some columns are filled in or overwritten when the outcome is known. A model trained on the current copy learns from these values, although they are not available when the model is used. late-columns compares the current copy with an older one, lists the columns that changed with the outcome, measures their effect on a model, and writes a training table with the new outcomes and the old values.

It runs on the command line, in the browser, in BigQuery and as an MCP server.

---

## Loan term in the SBA data

The US Small Business Administration (SBA) publishes its 7(a) loans. Between June 2024 and June 2026 the loan term changed for 54% of the loans that failed and for 3% of the loans that were paid back. The new value is close to the number of months that were left when the loan failed. The official description of the column is only "Length of loan term".

The [version of this data for statistics courses](https://doi.org/10.1080/10691898.2018.1434342), with 899,164 loans and also popular on Kaggle, has the same problem.

![Histograms of the loan term in three panels. Paid loans have usual terms such as 5, 7 and 10 years. The recorded terms of failed loans are spread over all months. With the months until the charge-off added, a third of the failed loans have 85 or 86 months.](images/teaching_set_terms.png)

Paid loans have usual terms such as 5, 7 or 10 years, whereas the recorded terms of failed loans are spread over all months. When the months until the charge-off are added, the usual terms appear again. Among the loans with a term of full years 2.5% failed, and among all other loans 58.6%.

```python
loans["MIS_Status"].eq("CHGOFF").groupby(loans["Term"] % 12 == 0).mean()
```

The table shows the effect on a model. In the last column the same model is tested with the term at approval, since only this value is known when the decision is made.

| Features | AUC, recorded term | AUC, term at approval |
|---|---|---|
| All columns known at approval | 0.98 | 0.60 |
| Without the term | 0.83 | 0.83 |

The term at approval is an estimate here, since only one copy of the course data exists. In the newer SBA files the earlier term is known, and the same estimate is exactly right for 83% of the changed loans.

Three published models ([2021](https://arxiv.org/abs/2106.07954), [2025](https://doi.org/10.15415/jtmge/2025.162001), [2026](https://doi.org/10.2991/978-94-6239-774-3_34)) have the term as their most important feature. Rebuilt with the recorded term, they reach almost the same AUC as in the papers (0.99, 0.97 and 0.92). With the term at approval the AUC is 0.63, 0.53 and 0.75. The official description does not mention that the term is overwritten, and this is hard to see in a single copy. The details are in [RESULTS.md](RESULTS.md#published-models).

`python -m experiments.sba_running_loans` writes a table with 184,324 loans that were running in June 2024, with the values of that day and the status of June 2026.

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
| --good, --bad | outcomes for a small model, prints its AUC with and without the late columns |
| --save | training table, .csv or .parquet |
| --features | features of an existing model, exit code 1 if one of them is late and 2 if this cannot be checked |
| --rename | columns with another name in the old copy, OLD=NEW |
| --final, --running | final outcomes (detected if not given) and outcomes of the running rows |
| --json | report as JSON |

The copies are .csv or .parquet files, and .csv.gz is read as well. Separator, header line and encoding are detected.

A clone of this repository has two small synthetic copies for a first run, which takes about 15 seconds.

```
late-columns page/example/loans_june_2025.csv page/example/loans_june_2026.csv \
  --key loan_id --outcome status --good paid --bad failed
```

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

Changed with the outcome (late, do not train on the new values)

Column                PIF  CHGOFF  open  closed before  Examples
GrossChargeOffAmount   0%    100%    0%             2%  0 -> 25000, 0 -> 100000
TermInMonths           3%     54%    6%           0.0%  60 -> 59, 120 -> 95

Changed in all groups (not caused by the outcome)

Column           PIF  CHGOFF  open  closed before  Examples
BankName         10%      9%    9%            11%
BankFDICNumber    6%      5%    6%             6%
BankState         4%      4%    5%             4%
FranchiseName     4%      2%    4%             4%
as_of           100%    100%  100%           100%

Stable columns: BankNCUANumber, ApprovalFY, FranchiseCode, JobsSupported
...

Model effect, AUC with 95% interval (39,982 rows, 4,870 CHGOFF)

trained on                    test on new values     test on old values
new values                    0.999 [0.999-1.000]    0.513 [0.504-0.521]
new values, no late columns   0.792 [0.786-0.799]    0.786 [0.780-0.792]
old values                                           0.839 [0.834-0.844]

Saved 39,982 rows to training.csv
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

The comparison is a single SQL query, so the rows stay inside BigQuery.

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

---

## Method

1. Rows that are in both copies are divided into groups. There is one group per final outcome that was set between the copies, one for the open rows and one for the rows that were closed before.
2. For every column the share of changed values is computed in every group. Different formats of the same value, such as `$1,250.0` and `1250`, do not count as a change.
3. A column is late if it changes much more often in rows with a new outcome than in the open rows and in the closed rows. It is also late if it changes in the open rows and stops with the outcome, such as the amount paid so far.
4. A column that changes in all groups is not caused by the outcome, such as a bank name after a merger.

Much more often means a difference of more than one percentage point with 95% confidence and an odds ratio above three. The reasons are in [METHOD.md](METHOD.md).

---

## Results

The method was tested on 16 pairs of copies from public tables. Six of them are shown here, all others are in [RESULTS.md](RESULTS.md). The first number is the AUC on the new values and the second one the AUC of the same model on the old values, which are the ones available before the outcome.

| Dataset | Rows | All columns | Without late columns | Old values |
|---|---|---|---|---|
| SBA 7(a), loans of 2020 to 2024 | 39,982 | 1.00 / 0.51 | 0.79 / 0.79 | 0.84 |
| LendingClub, personal loans | 14,048 | 1.00 / 0.77 | 0.75 / 0.75 | 0.83 |
| Bondora, P2P loans, 2018 to 2021 | 19,658 | 1.00 / 0.50 | 0.82 / 0.82 | 0.90 |
| Kickstarter projects, winter 2026 | 1,114 | 1.00 / 0.49 | 0.83 / 0.84 | 0.99 |
| NASA planet candidates, ExoFOP table | 908 | 1.00 / 0.47 | 0.89 / 0.86 | 0.96 |
| Clinical trials on COVID-19, ClinicalTrials.gov | 680 | 0.82 / 0.60 | 0.61 / 0.55 | 0.61 |

- With all columns the AUC on the old values is close to 0.5 in nine of fifteen pairs. The loans of the World Bank have too few bad outcomes for a model.
- Training on the old values gives the best AUC in fourteen of fifteen pairs, although four of these differences may be due to chance. In the complaints about banks it is 0.01 behind, which may also be due to chance.
- The labels of the Bondora loans come from the benchmark [PaMIR](https://github.com/zypl-ai/pamir). The first run found 68 of 85 late columns and showed two mistakes in the method. After the corrections it finds 75, with 2 false alarms in 135 other columns.
- Two tables were added after the method was fixed, with labels written before the first run. It found 4 of 4 late columns in the complaints and 8 of 15 in the loans of the World Bank, with 1 false alarm in 25 other columns.
- [targetleak](https://github.com/ShriyansBharuka/TargetLeak) needs only one copy. It finds the loan term in the older SBA pair but not in the newer one, where the AUC is 0.92 on the new values and 0.81 on the old values.
- Ministral 3 3B, an open language model, finds 27 of 73 late columns from their names, example values and descriptions, and never the loan term. With the MCP server it finds 72. The table is in [RESULTS.md](RESULTS.md#language-model-baseline).

---

## Late columns of public tables

[DATASETS.md](DATASETS.md) lists the late columns of the ten public tables behind these results, with the verdict for every pair of copies. Every pair can be checked with one command, which downloads both copies and prints the report.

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

## Repository layout

```
late_columns/   comparison, model, training table, command line, BigQuery, MCP server
experiments/    downloads and experiments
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
| results/sba_teaching_set.json, images/teaching_set_terms.png | python -m experiments.sba_teaching_set |
| results/published_models.json | python -m experiments.published_models |
| results/llm/\*_alone.json | python -m experiments.llm_baseline --datasets sba |
| results/llm/\*_with_tool.json | python -m experiments.llm_baseline --with_tool --datasets sba |
| data/sba_running_loans.parquet | python -m experiments.sba_running_loans |
| analysis of the loan term, printed | python -m experiments.sba_term |
| open questions about Bondora, printed | python -m experiments.bondora_checks |
| comparison inside BigQuery, printed | python -m experiments.bigquery_check my-project |
| tables of RESULTS.md, printed | python -m experiments.print_tables |
| tables of DATASETS.md, printed, and results/late_columns.csv | python -m experiments.dataset_list |
| report of one pair with both downloads, printed | python -m experiments.show_pair sba_later |

The download is about 1.8 GB, most of it Kickstarter. The data belongs to its publishers, so this repository contains only the addresses (experiments/datasets.json) and the results.

The language model needs [Ollama](https://ollama.com/library/ministral-3) or another server with the OpenAI API. The 8B model was run with `--model ministral-3:8b --system_rules`.

---

## Notes for anyone using this code

### Old values are the values on the day of the old copy

They are the values of the decision only if the model is used on that day. A change between the application and the old copy is not visible. In the SBA file of June 2024 some loans that were in trouble already have their new term.

### The training table is not a random sample

It contains only the rows that got their outcome between the copies, so its share of bad outcomes is not the share of all rows. A model trained on it can rank the rows by risk, but its scores are not probabilities.

### Some columns cannot be judged

At least 20 rows per outcome are needed, and a column that exists only in the new copy cannot be judged. Both are reported. If the formats of the two exports are too different, a column seems to change in all groups, such as the age groups of the clinical trials.

### Closed rows are the reference

If the old copy has no rows with a final outcome, a column that changes in every row is listed as late as well, such as the date of the export. The report has a line about this.

### The older SBA pair is incomplete

The copy of 2019 has no loans that were being paid back at that time, and the copy of 2026 has more failed loans than the full file. The newer pair has all loans.

### Large tables belong in BigQuery

With four cores, one million rows with 20 columns take about 12 seconds. 20 million rows take four minutes, 4 GB of memory and 15 GB of disk space, whereas BigQuery needed 3.5 seconds.

---

## Related work

- [cedar-credit-risk](https://github.com/deardanny/cedar-credit-risk) compared two copies of the SBA files earlier. It reports that the term is overwritten when a loan fails and that the new value looks like the remaining term.
- Several other projects found in a single copy that the term is not reliable and removed it, among them the benchmark [PaMIR](https://arxiv.org/abs/2610.03259).
- [datadiffer](https://github.com/gauthierpiarrette/datadiffer) compares any two tables. It is made for data pipelines and does not consider outcomes or models.
- [TransmogrifAI](https://docs.transmogrif.ai/en/0.5.0/automl-capabilities) compares finished with open rows to find columns that are filled in after the outcome. It uses the distribution of a column and not the same row on two days.
- Feature stores and [Timefence](https://github.com/timefence/timefence) build point-in-time tables if every change was recorded from the beginning.

The full list, with earlier work from finance, economics and medicine, is in [METHOD.md](METHOD.md#related-work).
