# do the two SBA files of 2026 have the same terms as the official files?
# they come from other projects, and small extracts of the official files are in three more public repositories
# python -m experiments.sba_official_files

import argparse
import os

import pandas as pd

from experiments.common import save_json
from experiments.download import download_file

GITHUB = "https://raw.githubusercontent.com"
ENTREPRENEURZ = f"{GITHUB}/datasheng/csc46000-team-project-the-entrepreneurz/648079f3114ff1f9e9b5ea72b651d29e4df7da3b"
LEDGER = f"{GITHUB}/lek-l/Main-street-ledger/f2eceee9ba685d674ab5028340c3444c8b64200e/tests/fixtures/raw/sba_foia"
ANALYST = f"{GITHUB}/zsu/data-analyst/686728d7154a19d35f1f2626865199e8f9e38101/tests/sources/sba/fixtures"

# official extract, its date, and the file of this project with the loans of the same years
EXTRACTS = [
    (f"{ENTREPRENEURZ}/foia-7a-fy2010-fy2019-asof-250930_sample.csv", "2025-09-30", "sba_2026.parquet"),
    (f"{ENTREPRENEURZ}/foia-7a-fy2020-present-asof-250930_sample.csv", "2025-09-30", "sba_2026_panel.parquet"),
    (f"{LEDGER}/FOIA_7a_FY2010_FY2019_asof_260930.csv", "2026-09-30", "sba_2026.parquet"),
    (f"{LEDGER}/FOIA_7a_FY2020_Present_asof_260930.csv", "2026-09-30", "sba_2026_panel.parquet"),
    (f"{ANALYST}/FOIA_7a_FY2020_Present_subset.csv", "2026-09-30", "sba_2026_panel.parquet"),
]
NAMES = {
    "sba_2026.parquet": ["ApprovalDate", "GrossApproval", "SBAGuaranteedApproval", "BorrState", "NaicsCode",
                         "TermInMonths", "LoanStatus"],
    "sba_2026_panel.parquet": ["approval_date", "GrossApproval", "SBAGuaranteedApproval", "BorrState", "naics6",
                               "TermInMonths", "LoanStatus"],
}
KEY = ["approvaldate", "grossapproval", "sbaguaranteedapproval", "borrstate", "naicscode"]


# same names and types in every file, loans that share their key are left out
def clean_loans(loans):
    loans = loans.rename(columns=str.lower).rename(columns={"approval_date": "approvaldate", "naics6": "naicscode"})
    loans["approvaldate"] = pd.to_datetime(loans["approvaldate"], format="mixed").dt.normalize()
    loans["naicscode"] = loans["naicscode"].astype(str).str.removesuffix(".0")
    for column in ["grossapproval", "sbaguaranteedapproval", "terminmonths"]:
        loans[column] = loans[column].astype(float)
    loans["loanstatus"] = loans["loanstatus"].replace("P I F", "PIF")
    return loans[KEY + ["terminmonths", "loanstatus"]].drop_duplicates(KEY, keep=False)


def compare_terms(official, loans):
    both = official.merge(loans, on=KEY, suffixes=("", "_here"))
    is_same = both["terminmonths"] == both["terminmonths_here"]
    has_failed = (both["loanstatus"] == "CHGOFF") & (both["loanstatus_here"] == "CHGOFF")
    return {
        "n_official": len(official),
        "n_loans": len(both),
        "n_same_term": int(is_same.sum()),
        "n_failed": int(has_failed.sum()),
        "n_failed_same_term": int((is_same & has_failed).sum()),
    }


# a term without full years is the sign of an overwritten term
def count_unusual_terms(official, status):
    terms = official.loc[official["loanstatus"] == status, "terminmonths"]
    return {"n_loans": len(terms), "n_unusual": int((terms % 12 != 0).sum())}


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results")
    return parser.parse_args()


def main():
    args = parse_args()
    results, extracts = [], []
    for url, date, file in EXTRACTS:
        path = os.path.join(args.data_dir, "sba_official", os.path.basename(url))
        download_file(url, path)
        official = clean_loans(pd.read_csv(path, dtype=str, skipinitialspace=True))
        loans = clean_loans(pd.read_parquet(os.path.join(args.data_dir, file), columns=NAMES[file]))
        extracts.append(official)

        counts = compare_terms(official, loans)
        results.append({"extract": os.path.basename(url), "date": date, "file": file, **counts})
        print(f"{os.path.basename(url)}: {counts['n_loans']} loans in both files, {counts['n_same_term']} with the same "
              f"term, {counts['n_failed_same_term']} of {counts['n_failed']} failed loans", flush=True)

    total = {name: sum(row[name] for row in results) for name in counts}
    print(f"All extracts: {total['n_loans']} loans in both files, {total['n_same_term']} with the same term, "
          f"{total['n_failed_same_term']} of {total['n_failed']} failed loans")

    # the extracts alone, without any file of this project
    official = pd.concat(extracts)
    terms = {status: count_unusual_terms(official, status) for status in ["CHGOFF", "PIF"]}
    for status, counts in terms.items():
        print(f"{status}: {counts['n_unusual']} of {counts['n_loans']} terms are not a number of full years")
    save_json({"extracts": results, "terms": terms}, os.path.join(args.out_dir, "sba_official_files.json"))


if __name__ == "__main__":
    main()
