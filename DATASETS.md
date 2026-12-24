# Late columns of public tables

A late column is filled in or overwritten when the outcome of a row is known. A model that is trained on the current copy of a table learns from these values, although they are not available when the model is used. This file lists public tables that were compared in two dated copies with late-columns, the columns that were found and their effect on a model.

Every pair of copies can be checked with one command in a clone of this repository. The command downloads both copies, compares them and prints the report with the AUC of a model.

```
pip install -r requirements-experiments.txt
python -m experiments.show_pair sba_later
```

The verdict of every compared column is also in [results/late_columns.csv](results/late_columns.csv), with one line per column and pair of copies.

---

## Overview

A gradient boosting model is trained on the new copy with all columns, on the rows that got their outcome between the copies. Its AUC is measured on the new values and on the values of the old copy, which are the ones available before the outcome. The last column has the AUC of a model that is trained on the old values.

| Table | Copies | New outcomes | Late columns | AUC, new values | AUC, old values | Trained on old values |
|---|---|---|---|---|---|---|
| SBA 7(a) loans | 2019-09-30 and 2026-06-30 | 1,732 | 6 | 1.00 | 0.49 | 0.72 |
| SBA 7(a) loans | 2024-06-30 and 2026-06-30 | 39,982 | 2 | 1.00 | 0.51 | 0.84 |
| LendingClub, personal loans of 2007 to 2011 | 2013-08 and 2014-11 | 14,048 | 12 | 1.00 | 0.77 | 0.83 |
| LendingClub, personal loans of 2007 to 2011 | 2015-07 and 2016-05 | 4,487 | 13 | 0.99 | 0.67 | 0.78 |
| Kickstarter projects | 2023-11-16 and 2023-12-14 | 299 | 11 | 1.00 | 0.48 | 0.98 |
| Kickstarter projects | 2025-05-12 and 2025-06-12 | 1,992 | 16 | 1.00 | 0.49 | 0.98 |
| Kickstarter projects | 2026-11-16 and 2026-12-14 | 1,114 | 15 | 1.00 | 0.49 | 0.99 |
| NASA planet candidates, Exoplanet Archive | 2025-10-04 and 2026-11-16 | 250 | 1 | 0.92 | 0.90 | 0.91 |
| NASA planet candidates, ExoFOP table | 2021-08-18 and 2026-11-26 | 908 | 32 | 1.00 | 0.47 | 0.96 |
| Clinical trials on COVID-19 | 2021-04-14 and 2024-03-10 | 680 | 4 | 0.82 | 0.60 | 0.61 |
| Bondora, P2P loans | 2016-07-28 and 2017-06-04 | 4,595 | 33 | 1.00 | 0.50 | 0.90 |
| Bondora, P2P loans | 2017-06-04 and 2018-08-19 | 8,009 | 39 | 1.00 | 0.50 | 0.91 |
| Bondora, P2P loans | 2018-08-19 and 2021-07-01 | 19,658 | 38 | 1.00 | 0.50 | 0.90 |
| Complaints about banks and lenders, CFPB | 2015-07-16 and 2015-09-21 | 3,018 | 5 | 0.75 | 0.73 | 0.72 |
| Loans of the World Bank, IBRD | 2022-07-31 and 2026-10-31 | 314 | 7 | - | - | - |
| Crunchbase, startups | 2013-10 and 2015-12-04 | 2,943 | 4 | 0.80 | 0.75 | 0.76 |
| NFL games | 2024-09-01 and 2025-02-10 | 272 | 22 | 1.00 | 0.49 | 0.55 |
| NFL games | 2025-09-01 and 2026-02-09 | 271 | 28 | 1.00 | 0.50 | 0.59 |

- With all columns the AUC on the new values is 0.99 or 1.00 in 13 of the 17 pairs with a model. On the old values it is between 0.47 and 0.51 in 11 of them. One column that reveals the outcome is enough for this, such as the amount charged off or the score of a game.
- The loans of the World Bank have only 16 bad outcomes, which is too few for a model.
- The number of late columns contains the false alarms, which have the label "no" in the tables below.

---

## Reading the tables

The tables below have one line per column and one column per pair of copies.

| Cell | Meaning |
|---|---|
| with the outcome | late, the value changes much more often in rows with a new outcome than in the other rows |
| until the outcome | late, the value changes while a row is open and stops with the outcome |
| in all groups | the value changes without a relation to the outcome |
| stable | the value changes in 1% of all rows or fewer |
| only in the new copy | not judged, since there is no old value |
| only in the old copy, not in these copies | not compared |

The percentage is the highest share of changed values among the new outcomes. A table lists every column that is late in at least one pair.

The last column has the label of the column if the table has labels. They were written before the first run, from the description of the data or from another project, and are in [labels/](labels/). A late column with the label "no" is a false alarm, or the label was wrong. A column with the label "yes" that is not late was missed, and these columns are listed as well. The counts are in [RESULTS.md](RESULTS.md#late-columns-found).

---

## SBA 7(a) loans

The table comes from [the US Small Business Administration](https://data.sba.gov/dataset/7-a-504-foia). The outcome column is `LoanStatus`, and the question is whether a small business loan will be paid back (PIF) or charged off (CHGOFF).

| Column | 2019-09-30 and 2026-06-30 | 2024-06-30 and 2026-06-30 |
|---|---|---|
| ChargeOffDate | with the outcome, 100% | only in the old copy |
| GrossChargeOffAmount | with the outcome, 100% | with the outcome, 100% |
| FirstDisbursementDate | until the outcome, 98% | only in the old copy |
| TermInMonths | with the outcome, 87% | with the outcome, 54% |
| BorrZip | with the outcome, 6% | only in the old copy |
| BorrCity | with the outcome, 5% | only in the old copy |

```
python -m experiments.show_pair sba
python -m experiments.show_pair sba_later
```

- The new value of the term is close to the number of months that were left when the loan failed, see [RESULTS.md](RESULTS.md#loan-term-of-the-sba-loans). The version of this data for statistics courses exists in a single copy, so it is not a pair of this list, but its terms show the same pattern.
- The older pair is incomplete, since the copy of 2019 has no loans that were being paid back at that time.
- The table has no labels.

## LendingClub, personal loans of 2007 to 2011

The table comes from LendingClub. The outcome column is `loan_status`, and the question is whether a personal loan will be paid back or charged off.

| Column | 2013-08 and 2014-11 | 2015-07 and 2016-05 | Labelled as late |
|---|---|---|---|
| last_pymnt_amnt | with the outcome, 100% | with the outcome, 100% | yes |
| next_pymnt_d | with the outcome, 100% | until the outcome, 100% | yes |
| out_prncp | with the outcome, 100% | until the outcome, 100% | yes |
| out_prncp_inv | with the outcome, 100% | until the outcome, 100% | yes |
| total_pymnt | with the outcome, 100% | until the outcome, 100% | yes |
| total_pymnt_inv | with the outcome, 100% | until the outcome, 100% | yes |
| total_rec_int | with the outcome, 100% | until the outcome, 100% | yes |
| total_rec_prncp | with the outcome, 100% | until the outcome, 100% | yes |
| last_credit_pull_d | with the outcome, 100% | until the outcome, 99% | yes |
| last_pymnt_d | with the outcome, 99% | until the outcome, 99% | yes |
| recoveries | only in the new copy | with the outcome, 92% | yes |
| collection_recovery_fee | only in the new copy | with the outcome, 83% | yes |
| total_rec_late_fee | with the outcome, 6% | with the outcome, 8% | yes |
| pymnt_plan | with the outcome, 4% | stable | yes |
| last_fico_range_high | only in the old copy | not in these copies | yes |
| last_fico_range_low | only in the old copy | not in these copies | yes |

```
python -m experiments.show_pair lendingclub
python -m experiments.show_pair lendingclub_later
```

- LendingClub called the file LoanStats3a.csv.
- The threshold of the method was chosen on these two pairs and on the SBA loans, so they are not an independent test.

## Kickstarter projects

The table comes from [Web Robots](https://webrobots.io/kickstarter-datasets/). The outcome column is `state`, and the question is whether a Kickstarter project will reach its goal.

| Column | 2023-11-16 and 2023-12-14 | 2025-05-12 and 2025-06-12 | 2026-11-16 and 2026-12-14 | Labelled as late |
|---|---|---|---|---|
| is_starrable | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | yes |
| name | stable | with the outcome, 100% | stable | yes |
| spotlight | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | yes |
| state_changed_at | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | yes |
| converted_pledged_amount | with the outcome, 97% | with the outcome, 99% | with the outcome, 98% | yes |
| percent_funded | only in the new copy | with the outcome, 98% | with the outcome, 98% | yes |
| pledged | with the outcome, 95% | with the outcome, 98% | with the outcome, 98% | yes |
| usd_pledged | with the outcome, 95% | with the outcome, 98% | with the outcome, 98% | yes |
| backers_count | with the outcome, 92% | with the outcome, 97% | with the outcome, 96% | yes |
| source_url | stable | with the outcome, 65% | with the outcome, 48% | no |
| is_in_post_campaign_pledging_phase | not in these copies | with the outcome, 35% | with the outcome, 52% | yes |
| usd_exchange_rate | until the outcome, 45% | until the outcome, 47% | until the outcome, 46% | no |
| profile | with the outcome, 40% | with the outcome, 26% | with the outcome, 27% | yes |
| photo | until the outcome, 12% | until the outcome, 14% | until the outcome, 12% | no |
| blurb | until the outcome, 3% | until the outcome, 6% | until the outcome, 3% | unsure |
| staff_pick | stable | until the outcome, 3% | until the outcome, 4% | yes |
| disable_communication | stable | stable | stable | yes |

```
python -m experiments.show_pair kickstarter_2023
python -m experiments.show_pair kickstarter_2025
python -m experiments.show_pair kickstarter_2026
```

- Web Robots collects all projects once a month, so both copies of every pair come from the same source.
- The photo and the exchange rate were labelled as not late. People change the photo only while a project is running, and Kickstarter updates the rate only until the end, so these two labels were wrong.
- Kickstarter adds "(Canceled)" to the name of a cancelled project.

## NASA planet candidates, Exoplanet Archive

The table comes from [the NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/cgi-bin/TblView/nph-tblView?app=ExoTbls&config=TOI). The outcome column is `tfopwg_disp`, and the question is whether a planet candidate is a real planet (CP, KP) or a false alarm (FP, FA).

| Column | 2025-10-04 and 2026-11-16 | Labelled as late |
|---|---|---|
| rowupdate | with the outcome, 100% | yes |

```
python -m experiments.show_pair tess
```

- The transit values, such as the period and the depth, changed in all groups, so they are not late in this pair.

## NASA planet candidates, ExoFOP table

The table comes from [ExoFOP-TESS](https://exofop.ipac.caltech.edu/tess/). The outcome column is `TFOPWG Disposition`, and the question is whether a planet candidate is a real planet (CP, KP) or a false alarm (FP, FA).

| Column | 2021-08-18 and 2026-11-26 | Labelled as late |
|---|---|---|
| Master | with the outcome, 100% | yes |
| SG3 | with the outcome, 100% | yes |
| SG5 | with the outcome, 100% | yes |
| SG2 | with the outcome, 97% | yes |
| SG4 | with the outcome, 97% | yes |
| Period (days) err | until the outcome, 96% | unsure |
| Epoch (BJD) err | until the outcome, 96% | unsure |
| TSM | until the outcome, 95% | unsure |
| Date TOI Updated (UTC) | until the outcome, 93% | yes |
| Duration (hours) err | with the outcome, 91% | unsure |
| Source | until the outcome, 91% | unsure |
| Planet Radius (R_Earth) | with the outcome, 89% | unsure |
| Planet Radius (R_Earth) err | with the outcome, 89% | unsure |
| SG1B | with the outcome, 89% | yes |
| Period (days) | until the outcome, 88% | unsure |
| Duration (hours) | until the outcome, 88% | unsure |
| SG1A | with the outcome, 86% | yes |
| Depth (mmag) err | until the outcome, 85% | unsure |
| Depth (ppm) err | until the outcome, 85% | unsure |
| Planet SNR | until the outcome, 85% | unsure |
| Sectors | until the outcome, 85% | no |
| Depth (mmag) | until the outcome, 85% | unsure |
| Depth (ppm) | until the outcome, 85% | unsure |
| Planet Equil Temp (K) | until the outcome, 85% | unsure |
| Planet Insolation (Earth Flux) | until the outcome, 84% | unsure |
| Time Series Observations | until the outcome, 77% | yes |
| Comments | with the outcome, 76% | yes |
| Spectroscopy Observations | with the outcome, 76% | yes |
| Imaging Observations | until the outcome, 67% | yes |
| Stellar Radius (R_Sun) err | with the outcome, 67% | unsure |
| TESS Disposition | with the outcome, 59% | unsure |
| Stellar log(g) (cm/s^2) err | with the outcome, 25% | unsure |
| Date Modified | in all groups | yes |
| Planet Name | only in the new copy | yes |

```
python -m experiments.show_pair exofop
```

- The values that can be measured again were labelled as unsure.
- The TESS disposition is also overwritten in candidates that were decided long ago, see [METHOD.md](METHOD.md#costs-that-change-after-the-outcome).

## Clinical trials on COVID-19

The table comes from [ClinicalTrials.gov](https://clinicaltrials.gov/). The outcome column is `Status`, and the question is whether a clinical trial will be completed (COMPLETED) or stopped early (TERMINATED, WITHDRAWN).

| Column | 2021-04-14 and 2024-03-10 |
|---|---|
| Enrollment | with the outcome, 100% |
| Completion Date | with the outcome, 92% |
| Start Date | with the outcome, 43% |
| Interventions | until the outcome, 15% |

```
python -m experiments.show_pair trials
```

- When a trial ends, the planned number of patients in `Enrollment` is replaced by the actual one. This was known before the first run, so the table has no labels.

## Bondora, P2P loans

The table comes from [Bondora](https://goandgrow.eu/en/public-reports/). The outcome column is `Outcome`, and the question is whether a personal loan of the platform Bondora will be repaid or default.

| Column | 2016-07-28 and 2017-06-04 | 2017-06-04 and 2018-08-19 | 2018-08-19 and 2021-07-01 | Labelled as late |
|---|---|---|---|---|
| DefaultDate | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | no label |
| EAD1 | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | yes |
| EAD2 | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | yes |
| InterestRecovery | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | yes |
| LastPaymentOn | until the outcome, 99% | until the outcome, 100% | until the outcome, 100% | no label |
| PlannedInterestPostDefault | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | yes |
| PlannedPrincipalPostDefault | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | yes |
| PrincipalRecovery | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | yes |
| Status | with the outcome, 100% | with the outcome, 100% | with the outcome, 100% | no label |
| NextPaymentDate | only in the new copy | until the outcome, 100% | until the outcome, 100% | no label |
| NextPaymentNr | only in the new copy | with the outcome, 100% | with the outcome, 100% | yes |
| PrincipalBalance | until the outcome, 99% | until the outcome, 100% | until the outcome, 100% | yes |
| PrincipalPaymentsMade | until the outcome, 99% | until the outcome, 100% | until the outcome, 100% | yes |
| NrOfScheduledPayments | only in the new copy | with the outcome, 100% | with the outcome, 100% | yes |
| StageActiveSince | with the outcome, 96% | with the outcome, 97% | with the outcome, 100% | no label |
| PlannedInterestTillDate | until the outcome, 98% | until the outcome, 100% | with the outcome, 100% | yes |
| InterestAndPenaltyPaymentsMade | until the outcome, 99% | until the outcome, 100% | until the outcome, 100% | yes |
| PlannedPrincipalTillDate | until the outcome, 98% | until the outcome, 100% | stable | yes |
| ContractEndDate | with the outcome, 100% | with the outcome, 98% | with the outcome, 98% | no label |
| WorseLateCategory | with the outcome, 67% | with the outcome, 98% | with the outcome, 100% | yes |
| CurrentDebtDaysSecondary | with the outcome, 99% | with the outcome, 99% | with the outcome, 99% | yes |
| CurrentDebtDaysPrimary | with the outcome, 98% | with the outcome, 97% | with the outcome, 99% | yes |
| ActiveLateCategory | with the outcome, 98% | with the outcome, 97% | with the outcome, 99% | yes |
| InterestAndPenaltyBalance | with the outcome, 98% | with the outcome, 97% | with the outcome, 92% | yes |
| PrincipalOverdueBySchedule | until the outcome, 96% | with the outcome, 92% | with the outcome, 88% | yes |
| ActiveLateLastPaymentCategory | only in the new copy | with the outcome, 95% | with the outcome, 94% | yes |
| RecoveryStage | with the outcome, 94% | with the outcome, 90% | with the outcome, 92% | yes |
| DebtOccuredOn | with the outcome, 79% | with the outcome, 78% | with the outcome, 86% | no label |
| DebtOccuredOnForSecondary | with the outcome, 70% | until the outcome, 73% | with the outcome, 82% | no label |
| InterestAndPenaltyDebtServicingCost | only in the new copy | with the outcome, 25% | with the outcome, 68% | yes |
| ExistingLiabilities | until the outcome, 62% | stable | stable | no |
| ReScheduledOn | only in the new copy | until the outcome, 34% | until the outcome, 49% | no label |
| MaturityDate_Last | until the outcome, 24% | until the outcome, 27% | until the outcome, 44% | no label |
| Restructured | until the outcome, 13% | until the outcome, 14% | until the outcome, 28% | yes |
| PrincipalWriteOffs | stable | with the outcome, 2% | with the outcome, 26% | yes |
| InterestAndPenaltyWriteOffs | with the outcome, 5% | with the outcome, 3% | with the outcome, 25% | yes |
| GracePeriodEnd | until the outcome, 12% | until the outcome, 13% | until the outcome, 24% | no label |
| GracePeriodStart | until the outcome, 12% | until the outcome, 13% | until the outcome, 24% | no label |
| PrincipalDebtServicingCost | only in the new copy | with the outcome, 2% | with the outcome, 22% | yes |
| ActiveScheduleFirstPaymentReached | until the outcome, 17% | until the outcome, 15% | until the outcome, 17% | yes |
| MonthlyPayment | until the outcome, 5% | in all groups | stable | no |
| BidsApi | stable | stable | stable | yes |
| BidsManual | stable | stable | stable | yes |
| BidsPortfolioManager | stable | stable | stable | yes |
| LoanCancelled | not in these copies | not in these copies | not in these copies | yes |

```
python -m experiments.show_pair bondora_2016
python -m experiments.show_pair bondora_2017
python -m experiments.show_pair bondora_2018
```

- The labels come from the benchmark [PaMIR](https://github.com/zypl-ai/pamir), which removes the columns that a lender does not know on the day of the decision. The columns that PaMIR does not name have no label.
- The three amounts that investors offered (`BidsApi`, `BidsManual`, `BidsPortfolioManager`) do not change after the payout, so they cannot be found by comparing copies.

## Complaints about banks and lenders, CFPB

The table comes from [the Consumer Financial Protection Bureau](https://www.consumerfinance.gov/data-research/consumer-complaints/). The outcome column is `Company response to consumer`, and the question is whether a complaint about a bank ends with money for the consumer (Closed with monetary relief).

| Column | 2015-07-16 and 2015-09-21 | Labelled as late |
|---|---|---|
| Company public response | with the outcome, 68% | yes |
| Consumer disputed? | with the outcome, 46% | yes |
| Consumer complaint narrative | with the outcome, 42% | yes |
| Timely response? | with the outcome, 24% | yes |
| Company | with the outcome, 8% | no |

```
python -m experiments.show_pair complaints
```

- The company name is a false alarm. Green Tree became Ditech and OneWest became CIT Bank between the copies, and Green Tree had more open complaints than others.

## Loans of the World Bank, IBRD

The table comes from [the World Bank](https://financesone.worldbank.org/ibrd-statement-of-loans-and-guarantees-latest-available-snapshot/DS00047). The outcome column is `Loan Status`, and the question is whether a loan of the World Bank will be paid back (Fully Repaid) or cancelled (Fully Cancelled, Terminated).

| Column | 2022-07-31 and 2026-10-31 | Labelled as late |
|---|---|---|
| Borrower's Obligation (US$) | until the outcome, 85% | yes |
| Due to IBRD (US$) | until the outcome, 85% | yes |
| Loans Held (US$) | until the outcome, 85% | yes |
| Repaid to IBRD (US$) | until the outcome, 84% | yes |
| Interest Rate | with the outcome, 33% | yes |
| Undisbursed Amount (US$) | until the outcome, 4% | yes |
| Last Disbursement Date | until the outcome, 3% | yes |
| Cancelled Amount (US$) | in all groups | yes |
| Closed Date (Most Recent) | in all groups | yes |
| Disbursed Amount (US$) | in all groups | yes |
| Due 3rd Party (US$) | stable | yes |
| Exchange Adjustment (US$) | in all groups | yes |
| Last Repayment Date | stable | yes |
| Repaid 3rd Party (US$) | stable | yes |
| Sold 3rd Party (US$) | stable | yes |

```
python -m experiments.show_pair world_bank
```

- Only 16 of the 314 loans with a new outcome were cancelled or terminated, which is too few for a verdict on these outcomes and for a model.
- Four of the eight missed columns changed for 1% of the loans or fewer in more than four years.

## Crunchbase, startups

The table comes from Crunchbase. The outcome column is `status`, and the question is whether a startup will be acquired or go public (acquired, ipo) or close (closed).

| Column | 2013-10 and 2015-12-04 |
|---|---|
| funding_total_usd | until the outcome, 73% |
| funding_rounds | until the outcome, 71% |
| last_funding_at | until the outcome, 56% |
| founded_at | until the outcome, 20% |

```
python -m experiments.show_pair crunchbase
```

- The copies are the exports of October 2013 and of 4 December 2015. According to the repositories that keep them, Crunchbase offered the first one under CC-BY and the second one under CC-BY-NC.
- The address of a company starts with `/company/` in the first export and with `/organization/` in the second one, so only its last part is used as the key.
- The effect on the model is small. A model trained on the old values has an AUC of 0.76, and without the four late columns it is 0.59 on the new values, since the funding of October 2013 is removed as well.
- The number of funding rounds also changed for 30% of the companies that already had their outcome in October 2013. Most of them have no round after October 2013 in the new copy, so earlier rounds were added later.
- The pair was run once before any label was written, so the table has no labels.

## NFL games

The table comes from [nflverse](https://github.com/nflverse/nfldata). The outcome column is `winner`, and the question is whether the home team wins an NFL game (home) or the away team (away).

| Column | 2024-09-01 and 2025-02-10 | 2025-09-01 and 2026-02-09 | Labelled as late |
|---|---|---|---|
| away_moneyline | with the outcome, 100% | with the outcome, 99% | yes |
| away_score | with the outcome, 100% | with the outcome, 100% | yes |
| ftn | stable | with the outcome, 100% | unsure |
| gsis | stable | with the outcome, 100% | unsure |
| home_moneyline | with the outcome, 100% | with the outcome, 99% | yes |
| home_score | with the outcome, 100% | with the outcome, 100% | yes |
| overtime | with the outcome, 100% | with the outcome, 100% | yes |
| pff | stable | with the outcome, 100% | unsure |
| referee | with the outcome, 100% | with the outcome, 100% | yes |
| result | with the outcome, 100% | with the outcome, 100% | yes |
| total | with the outcome, 100% | with the outcome, 100% | yes |
| away_spread_odds | with the outcome, 99% | with the outcome, 87% | yes |
| home_spread_odds | with the outcome, 99% | with the outcome, 87% | yes |
| total_line | with the outcome, 98% | with the outcome, 88% | yes |
| over_odds | with the outcome, 98% | with the outcome, 81% | yes |
| spread_line | with the outcome, 98% | with the outcome, 92% | yes |
| under_odds | with the outcome, 98% | with the outcome, 81% | yes |
| home_qb_id | with the outcome, 89% | with the outcome, 90% | yes |
| home_qb_name | with the outcome, 89% | with the outcome, 90% | yes |
| away_qb_id | with the outcome, 90% | with the outcome, 89% | yes |
| away_qb_name | with the outcome, 90% | with the outcome, 90% | yes |
| temp | with the outcome, 64% | with the outcome, 66% | yes |
| wind | with the outcome, 64% | with the outcome, 66% | yes |
| old_game_id | stable | with the outcome, 15% | unsure |
| gametime | with the outcome, 12% | with the outcome, 8% | yes |
| pfr | stable | with the outcome, 9% | unsure |
| away_rest | stable | with the outcome, 8% | yes |
| home_rest | with the outcome, 6% | with the outcome, 7% | yes |
| away_coach | stable | stable | yes |
| gameday | stable | stable | yes |
| home_coach | stable | stable | yes |
| roof | stable | stable | yes |
| weekday | stable | stable | yes |

```
python -m experiments.show_pair nfl_2024
python -m experiments.show_pair nfl_2025
```

- The repository has 56,851 commits of this table since August 2019, so there is a pair for any two days. Two commands are enough for it, see [README.md](README.md#two-copies-of-a-public-table).
- This pair answers the question what was known on 1 September, a few days before the first game. For a model that is used on the day of a game, the older copy has to be the one of that morning.
- On 1 September 2024 only 32 of the 272 games had a betting line. One year later all games had one, and 30 of them already had a quarterback for the home team.
- The outcome is computed from the result of the game, and a tie counts as open.

---

## Notes for anyone using this list

### A verdict belongs to a pair of copies

The same column can be late in one pair and stable in another one, since the verdict depends on the rows that got their outcome between the two days. `pymnt_plan` of LendingClub is late in the first pair and stable in the second one.

### Columns that keep their value are not found

A column that is unknown at the decision but already has its final value in the old copy does not change between the copies, such as the amounts that investors offered for a Bondora loan. A column that exists only in the new copy cannot be judged either.

### The AUC belongs to all columns together

The list does not say how much a single column contributes. The AUC of every changed column alone, with its old and with its new value, is in results/ and in [RESULTS.md](RESULTS.md#single-columns). For the loan term of the SBA loans there are further [experiments](RESULTS.md#loan-term-of-the-sba-loans).

### Old values are the values on the day of the old copy

They are the values of the decision only if the model is used on that day. A change between the decision and the old copy is not visible.

### The data stays with its publishers

This repository contains only the addresses of the copies ([experiments/datasets.json](experiments/datasets.json)), the names of the columns and the results. The Kickstarter copies come from Web Robots, and almost all other copies from public repositories on GitHub.

---

## Adding a table

A table needs two dated copies with public addresses, the key columns, the outcome column and the final outcomes.

1. The pair is added to experiments/datasets.json and the table to experiments/tables.json.
2. The labels of the columns are written from the description of the data and committed before the first run. A table can be listed without labels, but it is then not a test of the method.
3. `python -m experiments.evaluate_labels --datasets name` and `python -m experiments.model_effect --datasets name` write the results.
4. `python -m experiments.dataset_list` prints the tables of this file and writes results/late_columns.csv.

A table with two public copies that is missing here can be reported in an issue.

---

## Related lists

- [TabReD](https://arxiv.org/abs/2406.19380) inspected 100 datasets of earlier tabular benchmarks and reports data leakage in 11 of them.
- [Kapoor and Narayanan](https://reproducible.cs.princeton.edu/) list 41 papers from 30 fields in which errors were found. These errors affect 648 papers.
- The benchmarks [PaMIR](https://arxiv.org/abs/2610.03259) and [TabArena](https://github.com/TabArena/data-foundry) keep notes on the columns of their datasets. The Bondora labels of this list come from PaMIR.

The verdicts in this file come from two dated copies and not from the description of the columns. A table can therefore only be listed if an older copy exists.
