# new value of the loan term when an SBA loan fails
# python -m experiments.sba_term

import argparse

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from experiments.common import compare_dataset, load_datasets
from experiments.sba_teaching_set import guess_term
from late_columns.query import match_keys, unique_rows

# months from the approval to the charge-off
MONTHS_LIVED = {
    "sba": "date_diff('month', new_copy.ApprovalDate, new_copy.ChargeOffDate)",
    "sba_later": "cast(new_file.months_to_chgoff as double)",
}

# the newer file has only the number of months, with 30.44 days per month every loan gives a whole number of days
DAYS_LIVED = "cast(round(cast(new_file.months_to_chgoff as double) * 30.44) as integer)"
CHARGE_OFF_DATE = {
    "sba": "new_copy.ChargeOffDate",
    "sba_later": f"new_copy.approval_date + to_days({DAYS_LIVED})",
}

MIN_FAILED = 20   # failed loans of a bank or a programme needed for a share

PERIODS = [
    ("until June 2025", "2000-01-01", "2025-07-01"),
    ("July to December 2025", "2025-07-01", "2026-01-01"),
    ("2026", "2026-01-01", "2027-01-01"),
]


# old copy o and new copy n of the same loans
def join_copies(key):
    old_rows = unique_rows("old_copy", key, '"', "varchar")
    new_rows = unique_rows("new_copy", key, '"', "varchar")
    same_keys = match_keys(key, '"')
    return f"from {old_rows} o join {new_rows} n on {same_keys}"


# loans that failed between the copies
def load_failed_loans(con, name):
    return con.execute(f"""
        select old_copy.TermInMonths as old_term, new_copy.TermInMonths as new_term,
               {MONTHS_LIVED[name]} as months_lived, {CHARGE_OFF_DATE[name]} as failed_on
        from new_outcomes
        join old_copy on old_copy.row_in_file = old_row
        join new_copy on new_copy.row_in_file = new_row
        join new_file on new_file.rowid = new_row
        where new_outcomes.outcome = 'CHGOFF'
    """).fetch_df()


# loans that were running in the old copy
def load_running_loans(con, key):
    return con.execute(f"""
        select o.TermInMonths as old_term, n.TermInMonths as new_term, o.GrossApproval as amount,
               o.ApprovalFY as year, n.LoanStatus = 'CHGOFF' as failed
        {join_copies(key)}
        where o.LoanStatus in ('EXEMPT', 'COMMIT')
          and o.TermInMonths > 0 and n.TermInMonths > 0 and o.GrossApproval > 0
    """).fetch_df()


# new term against the months that were left at the charge-off
def print_new_term(loans):
    changed = loans[loans["old_term"] != loans["new_term"]]
    n_shorter = (changed["new_term"] < changed["old_term"]).sum()
    months_left = changed["old_term"] - changed["months_lived"]
    difference = changed["new_term"] - months_left
    print(f"  term changed in {len(changed)} of {len(loans)} failed loans, shorter in {n_shorter}")
    print(f"  correlation new term and months left     {changed['new_term'].corr(months_left):.2f}")
    print(f"  new term minus months left               median {difference.median():.0f}, "
          f"quartiles {difference.quantile(0.25):.0f} and {difference.quantile(0.75):.0f}")

    # close to zero over all loans, long loans have more months left but also live longer
    ten_years = changed[changed["old_term"] == 120]
    print(f"  correlation new term and months lived    {loans['new_term'].corr(loans['months_lived']):.2f}")
    print(f"  same for the {len(ten_years)} changed 10-year loans     "
          f"{ten_years['new_term'].corr(ten_years['months_lived']):.2f}")


# the first term is known here, so the estimate of the teaching set can be checked
def print_first_term_check(loans):
    changed = loans[loans["old_term"] != loans["new_term"]]
    estimate = (changed["new_term"] + changed["months_lived"]).map(guess_term)
    exact = (estimate == changed["old_term"]).mean()
    near = ((estimate - changed["old_term"]).abs() <= 12).mean()
    near_recorded = ((changed["new_term"] - changed["old_term"]).abs() <= 12).mean()
    print(f"  estimated first term                     exact {exact:.0%}, within a year {near:.0%}")
    print(f"  recorded new term                        within a year {near_recorded:.0%}")

    long_loans = loans[loans["old_term"] >= 240]
    n_shorter = (long_loans["new_term"] < 240).sum()
    print(f"  failed loans with 20 years or more       {len(long_loans)}, {n_shorter} have less now")


# is the term changed before or after the charge-off, and since when
def print_timing(con, key, loans):
    n_loans, n_changed = con.execute(f"""
        select count(*), count(*) filter (o.TermInMonths is distinct from n.TermInMonths)
        {join_copies(key)}
        where o.LoanStatus = 'CHGOFF' and n.LoanStatus = 'CHGOFF'
    """).fetchone()
    print(f"  failed before the old copy               {n_changed} of {n_loans:,} changed")

    # no full years in the old copy, probably changed before that copy
    is_changed = loans["old_term"] != loans["new_term"]
    no_full_years = loans["old_term"] % 12 != 0
    for title, start, end in PERIODS:
        in_period = (loans["failed_on"] >= start) & (loans["failed_on"] < end)
        n_earlier = (in_period & ~is_changed & no_full_years).sum()
        print(f"  failed {title:<33} {is_changed[in_period].sum():,} of {in_period.sum():,} changed, "
              f"{n_earlier} others without full years in the old copy")

    # monthly rates, months with less than 50 loans are skipped
    recent = loans[loans["failed_on"] >= "2025-07-01"]
    for month, rows in recent.groupby(recent["failed_on"].dt.strftime("%Y-%m")):
        if len(rows) >= 50:
            rate = (rows["old_term"] != rows["new_term"]).mean()
            print(f"    {month}  {rate:.0%} of {len(rows)}")

    # check of the calculated dates, almost nothing was processed in these weeks
    in_shutdown = loans["failed_on"].between("2025-10-01", "2025-11-12")
    print(f"  failed during the government shutdown    {in_shutdown.sum()}")


# failure rate if every loan had twice the term, logistic regression on term, amount and year
def predict_double_term(loans, term):
    features = pd.get_dummies(loans["year"], prefix="year", dtype=float)
    features["amount"] = np.log2(loans["amount"])
    features["term"] = np.log2(loans[term])
    model = LogisticRegression(alpha=0, max_iter=1000).fit(features, loans["failed"])

    features["term"] += 1
    return model.predict_proba(features)[:, 1].mean()


def print_running_loans(con, key, loans):
    running = load_running_loans(con, key)
    print(f"  loans running in the old copy            {len(running):,}, {running['failed'].mean():.1%} failed since then")
    print(f"  failure rate with twice the term         {predict_double_term(running, 'new_term'):.1%} with the new terms, "
          f"{predict_double_term(running, 'old_term'):.1%} with the old terms")

    failed_soon = loans[loans["failed_on"] < "2025-01-01"]
    print(f"  no full years in the old copy            {(running['old_term'] % 12 != 0).mean():.0%} of the running loans, "
          f"{(failed_soon['old_term'] % 12 != 0).mean():.0%} of the {len(failed_soon)} that failed in the next six months")


# visible in the new copy alone
def print_full_years(con):
    closed = con.execute("""
        select LoanStatus = 'CHGOFF' as failed, try_cast(TermInMonths as double) % 12 = 0 as full_years
        from new_file where LoanStatus in ('PIF', 'CHGOFF')
    """).fetch_df()
    full_years = closed.groupby("failed")["full_years"].mean()
    failure_rate = closed.groupby("full_years")["failed"].mean()
    print(f"  term of full years in the new copy       {full_years[False]:.0%} of the paid and "
          f"{full_years[True]:.0%} of the failed loans")
    print(f"  failure rate in the new copy             {failure_rate[True]:.0%} with full years, "
          f"{failure_rate[False]:.0%} with other terms")


# does the change depend on the bank, the programme, the amount or the sale of the loan?
# a share is printed for groups with enough failed loans
def print_groups(con):
    failed = con.execute("""
        select old_copy.BankName as bank, new_file.proc as programme, new_file.size_b as amount, new_file.sold as sold,
               old_copy.TermInMonths is distinct from new_copy.TermInMonths as is_changed
        from new_outcomes
        join old_copy on old_copy.row_in_file = old_row
        join new_copy on new_copy.row_in_file = new_row
        join new_file on new_file.rowid = new_row
        where new_outcomes.outcome = 'CHGOFF'
    """).fetch_df()
    for column in ["bank", "programme", "amount", "sold"]:
        groups = failed.groupby(column)["is_changed"].agg(["size", "mean"])
        groups = groups[groups["size"] >= MIN_FAILED]
        print(f"  changed terms by {column:<25}{len(groups)} groups with {MIN_FAILED} failed loans or more, "
              f"from {groups['mean'].min():.0%} to {groups['mean'].max():.0%}, "
              f"they have {groups['size'].sum():,} of the {len(failed):,} failed loans")


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    return parser.parse_args()


def main():
    args = parse_args()
    datasets = load_datasets()
    for name in ["sba", "sba_later"]:
        dataset = datasets[name]
        _, copies = compare_dataset(dataset, args.data_dir)
        con = copies["con"]
        loans = load_failed_loans(con, name)

        print(f"\n{dataset['title']}")
        print_new_term(loans)
        print_first_term_check(loans)
        print_timing(con, dataset["key"], loans)

        # the old copy of the first pair has only a part of the running loans
        if name == "sba_later":
            print_running_loans(con, dataset["key"], loans)
            print_full_years(con)
            print_groups(con)
        con.close()


if __name__ == "__main__":
    main()
