# open questions about the Bondora loans in the notes of the TabArena benchmark, they need more than one copy
# default dates written backwards, ratings calculated again, debts of the borrowers updated
# python -m experiments.bondora_checks

import argparse
import os

import duckdb

from experiments.common import load_json

PAIRS = [("2016", "2017"), ("2017", "2018"), ("2018", "2021")]
RATING_COLUMNS = ["Rating", "Interest", "ProbabilityOfDefault", "ExpectedLoss", "LossGivenDefault", "ExpectedReturn"]
DEBT_COLUMNS = ["ExistingLiabilities", "LiabilitiesTotal"]


def join_copies(con, old_path, new_path):
    debts = ", ".join(f"try_cast(o.{column} as double) as old_{column}, try_cast(n.{column} as double) as new_{column}"
                      for column in DEBT_COLUMNS)
    con.execute(f"""
        create or replace table loans as
        select cast(o.LoanDate as date) + interval 12 month as year_later,
               cast(o.ReportAsOfEOD as date) as old_date,
               cast(o.DefaultDate as date) as old_default,
               cast(n.DefaultDate as date) as new_default,
               try_cast(o.ExpectedReturn as double) as old_return,
               try_cast(n.ExpectedReturn as double) as new_return,
               try_cast(n.Interest as double) / 100 - try_cast(n.ExpectedLoss as double) as interest_minus_loss,
               {debts}
        from '{old_path}' o join '{new_path}' n using (LoanId)
    """)


# a new default date should not be older than the old copy
def check_default_dates(con):
    n_new, n_backwards = con.execute("""
        select count(*), count(*) filter (new_default <= old_date) from loans
        where old_default is null and new_default is not null
    """).fetchone()
    n_old, n_moved = con.execute("""
        select count(*), count(*) filter (new_default is distinct from old_default) from loans
        where old_default is not null
    """).fetchone()

    # default within 12 months, loans that were at least 12 months old in the old copy
    n_loans, n_label_changed = con.execute("""
        select count(*),
               count(*) filter (coalesce(old_default <= year_later, false) <> coalesce(new_default <= year_later, false))
        from loans where year_later < old_date
    """).fetchone()
    print(f"  {n_new} new default dates, {n_backwards} of them before the old copy")
    print(f"  {n_moved} of {n_old} old default dates changed")
    print(f"  default within 12 months changed for {n_label_changed} of {n_loans} loans")


def check_ratings(con, report):
    n_rows = report["n_rows"]
    for result in report["columns"]:
        if result["column"] in RATING_COLUMNS:
            n_changed = sum(share * n_rows[group] for group, share in result["changed"].items())
            print(f"  {result['column']} changed in {100 * n_changed / sum(n_rows.values()):.1f}% of the loans")

    # the expected return was replaced by another formula
    n_changed, n_formula = con.execute("""
        select count(*), count(*) filter (abs(new_return - interest_minus_loss) < 0.0001) from loans
        where new_return <> old_return
    """).fetchone()
    if n_changed > 0:
        print(f"  {n_formula} of {n_changed} new expected returns are the interest rate minus the expected loss")


def check_debts(con):
    for column in DEBT_COLUMNS:
        n_loans, n_smaller, n_larger, n_was_zero = con.execute(f"""
            select count(*),
                   count(*) filter (new_{column} < old_{column}),
                   count(*) filter (new_{column} > old_{column}),
                   count(*) filter (new_{column} > old_{column} and old_{column} = 0)
            from loans
        """).fetchone()
        print(f"  {column} smaller in {n_smaller} and larger in {n_larger} of {n_loans} loans, {n_was_zero} of them were 0")


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results", help="folder with the results of evaluate_labels")
    return parser.parse_args()


def main():
    args = parse_args()
    con = duckdb.connect()
    for old, new in PAIRS:
        print(f"{old} to {new}")
        join_copies(con, os.path.join(args.data_dir, f"bondora_{old}.parquet"),
                    os.path.join(args.data_dir, f"bondora_{new}.parquet"))
        check_default_dates(con)
        check_ratings(con, load_json(os.path.join(args.out_dir, f"bondora_{old}.json")))
        check_debts(con)


if __name__ == "__main__":
    main()
