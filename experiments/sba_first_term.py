# effect of the overwritten loan term, on the SBA loans whose earlier term is known
# the course data has only one copy, so its first term is an estimate, here the estimate is compared with the real one
# python -m experiments.sba_first_term

import argparse
import os

from experiments.common import compare_dataset, load_datasets, save_json
from experiments.sba_teaching_set import guess_term
from experiments.sba_term import MONTHS_LIVED
from late_columns.effect import compute_auc, cross_validate, encode_features, evaluate_new_values, evaluate_old_values

# known on the day of the approval, as in the experiment with the course data
FEATURES = {
    "BorrState": "text", "BankState": "text", "sector": "text", "BusinessType": "text", "ApprovalFY": "number",
    "JobsSupported": "number", "GrossApproval": "number", "SBAGuaranteedApproval": "number", "term": "number",
}
INDUSTRY = {"sba": "NaicsCode", "sba_later": "naics6"}


# loans that were closed between the copies, all values from the old copy except the new term
def load_closed_loans(con, name):
    return con.execute(f"""
        select new_outcomes.outcome = 'CHGOFF' as failed,
               old_copy.TermInMonths as old_term, new_copy.TermInMonths as new_term, {MONTHS_LIVED[name]} as months_lived,
               old_copy.BorrState, old_copy.BankState, left(old_file.{INDUSTRY[name]}, 2) as sector,
               old_file.BusinessType as BusinessType,
               old_copy.ApprovalFY, old_copy.JobsSupported, old_copy.GrossApproval, old_copy.SBAGuaranteedApproval
        from new_outcomes
        join old_copy on old_copy.row_in_file = new_outcomes.old_row
        join new_copy on new_copy.row_in_file = new_outcomes.new_row
        join old_file on old_file.row_in_file = new_outcomes.old_row
        join new_file on new_file.row_in_file = new_outcomes.new_row
        where old_copy.TermInMonths > 0 and new_copy.TermInMonths > 0
        order by new_outcomes.old_row
    """).fetch_df()


# recorded term + months until the charge-off, rounded down to a usual term, as for the course data
def estimate_first_terms(loans):
    months_lived = loans["months_lived"].where(loans["failed"], 0).clip(lower=0).fillna(0)
    return (loans["new_term"] + months_lived).map(guess_term).astype(float)


def build_features(loans, old_term):
    columns = list(FEATURES)
    new_rows = loans.rename(columns={"new_term": "term"})[columns]
    old_rows = loans.assign(term=old_term)[columns]
    old, new, is_category = encode_features(old_rows, new_rows, FEATURES)
    return {"columns": columns, "old": old, "new": new, "is_category": is_category, "is_bad": loans["failed"].to_numpy()}


def run_pair(name, dataset, data_dir):
    _, copies = compare_dataset(dataset, data_dir)
    loans = load_closed_loans(copies["con"], name)
    copies["con"].close()

    features = build_features(loans, loans["old_term"])
    estimated = build_features(loans, estimate_first_terms(loans))
    is_bad = features["is_bad"]
    is_changed = (loans["old_term"] != loans["new_term"]).to_numpy()
    scores = cross_validate(estimated["new"], estimated["old"], is_bad, estimated["is_category"])
    return {
        "n_loans": len(loans),
        "n_failed": int(is_bad.sum()),
        "share_overwritten_failed": round(float(is_changed[is_bad].mean()), 4),
        "share_overwritten_paid": round(float(is_changed[~is_bad].mean()), 4),
        "all_columns": evaluate_new_values(features),
        "all_columns_estimated_term": compute_auc(is_bad, scores),
        "without_term": evaluate_new_values(features, ["term"])["test_new"],
        "old_values": evaluate_old_values(features),
    }


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results")
    return parser.parse_args()


def main():
    args = parse_args()
    datasets = load_datasets()
    results = {}
    for name in ["sba", "sba_later"]:
        results[name] = run_pair(name, datasets[name], args.data_dir)
        scores = results[name]
        print(f"{datasets[name]['title']}, {scores['n_loans']:,} loans, {scores['n_failed']:,} failed")
        print(f"  new term {scores['all_columns']['test_new'][0]:.3f}  earlier term {scores['all_columns']['test_old'][0]:.3f}  "
              f"estimated term {scores['all_columns_estimated_term'][0]:.3f}")
        print(f"  without the term {scores['without_term'][0]:.3f}  trained on the earlier term {scores['old_values'][0]:.3f}",
              flush=True)
    save_json(results, os.path.join(args.out_dir, "sba_first_term.json"))


if __name__ == "__main__":
    main()
