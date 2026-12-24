# training table for models that predict which SBA loans fail
# loans running on 30 June 2024 with the values of that day and their status on 30 June 2026
# python -m experiments.sba_running_loans

import argparse
import os

from sklearn.metrics import average_precision_score

from experiments.common import compare_dataset, load_datasets
from late_columns.effect import compute_auc, cross_validate, encode_features
from late_columns.query import match_keys, unique_rows

# names and addresses of the borrowers are left out
COLUMNS = {
    "ApprovalDate": "date", "FirstDisbursementDate": "date",
    "GrossApproval": "number", "SBAGuaranteedApproval": "number", "TermInMonths": "number",
    "InitialInterestRate": "number", "RevolverStatus": "number", "JobsSupported": "number",
    "FixedOrVariableInterestInd": "text", "DeliveryMethod": "text", "SubProgram": "text", "SoldSecMrktInd": "text",
    "NaicsCode": "text", "FranchiseCode": "text", "BusinessType": "text", "BorrState": "text", "ProjectState": "text",
    "BankName": "text", "BankState": "text",
}
RENAMED = {"ApprovalDate": "approval_date", "NaicsCode": "naics6"}   # key columns, named as in the new copy

# EXEMPT is a running loan, COMMIT is approved but not paid out
STATUS = """case {} when 'EXEMPT' then 'running' when 'COMMIT' then 'not paid out yet'
                    when 'PIF' then 'paid back' when 'CHGOFF' then 'charged off' end"""


def load_running_loans(con, key):
    values = []
    for column, kind in COLUMNS.items():
        value = f"old_file.{RENAMED.get(column, column)}"
        if kind == "date":
            value = f"cast(strptime({value}, '%m/%d/%Y') as date)"
        elif kind == "number":
            value = f"cast({value} as double)"
        else:
            value = f"nullif(trim({value}), '')"
        values.append(f"{value} as {column}")

    old_rows = unique_rows("old_copy", key, '"', "varchar")
    new_rows = unique_rows("new_copy", key, '"', "varchar")
    return con.execute(f"""
        select {', '.join(values)},
               {STATUS.format('o.LoanStatus')} as StatusJune2024,
               {STATUS.format('n.LoanStatus')} as StatusJune2026,
               n.TermInMonths as new_term
        from {old_rows} o
        join {new_rows} n on {match_keys(key, '"')}
        join old_file on old_file.rowid = o.row_in_file
        where o.LoanStatus in ('EXEMPT', 'COMMIT')
        order by o.row_in_file
    """).fetch_df()


# effect of a single late column, only the term is taken from the new copy
def evaluate_late_term(loans, new_term):
    old_rows = loans[list(COLUMNS)]
    new_rows = old_rows.assign(TermInMonths=new_term)
    old, new, is_category = encode_features(old_rows, new_rows, COLUMNS)
    failed = (loans["StatusJune2026"] == "charged off").to_numpy()

    runs = [
        ("old term", old, old),
        ("new term, test on new term", new, new),
        ("new term, test on old term", new, old),
    ]
    print(f"\n  {'Trained on':<30}{'AUC':<24}{'Average precision'}")
    for title, train_features, test_features in runs:
        predictions = cross_validate(train_features, test_features, failed, is_category)
        auc, lower, upper = compute_auc(failed, predictions)
        precision = average_precision_score(failed, predictions)
        print(f"  {title:<30}{auc:.3f} [{lower:.3f}-{upper:.3f}]   {precision:.3f}", flush=True)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    return parser.parse_args()


def main():
    args = parse_args()
    dataset = load_datasets()["sba_later"]
    _, copies = compare_dataset(dataset, args.data_dir)
    con = copies["con"]
    loans = load_running_loans(con, dataset["key"])
    n_running = con.execute("select count(*) from old_copy where LoanStatus in ('EXEMPT', 'COMMIT')").fetchone()[0]
    con.close()

    # loans without a match were cancelled, or a part of their key is different in the new copy
    new_term = loans.pop("new_term")
    loans = loans.astype({"TermInMonths": int, "RevolverStatus": int, "JobsSupported": int})
    save_path = os.path.join(args.data_dir, "sba_running_loans.parquet")
    loans.to_parquet(save_path, index=False)
    print(f"Saved {len(loans):,} of {n_running:,} running loans to {save_path}")
    for status, count in loans["StatusJune2026"].value_counts().items():
        print(f"  {status:<18}{count:>8,}  {count / len(loans):.1%}")

    evaluate_late_term(loans, new_term)


if __name__ == "__main__":
    main()
