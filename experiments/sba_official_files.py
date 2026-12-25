# do the two SBA files of 2026 have the same terms as the official files?
# they come from other projects, and small extracts of the official files are in three more public repositories
# python -m experiments.sba_official_files

import argparse
import os

import pandas as pd

from experiments.common import load_json, save_json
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

# counts of the two whole official files of 30 June 2026, published by another project
# record, the file of this project, and the first approval year of the official file
AEGIS = f"{GITHUB}/KorayAydin3k/AEGIS/547ca8f9dd2ac3bdd1a46239157274b77ab99324/benchmarks/sba_term_attempt_records"
RECORDS = [
    (f"{AEGIS}/P1-1.end.json", "sba_2026.parquet", 2010),
    (f"{AEGIS}/P2-1.end.json", "sba_2026_panel.parquet", 2020),
]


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


# loans and unusual terms of every status in a whole official file, some counts are not published
def load_published_counts(path):
    record = load_json(path)["publication"]
    counts = {}
    for status, shares in record["tier_2"]["earlier"]["term_shares"]["LoanStatus"].items():
        n_unusual = shares["not a multiple of 12"]["count"]
        counts[status] = {"n_loans": shares["rows"], "n_unusual": n_unusual if isinstance(n_unusual, int) else None}
    return record["earlier"]["file"], counts


# the same counts in a file of this project
def count_terms(loans, first_year):
    loans = loans[loans["ApprovalFY"] >= first_year]
    status = loans["LoanStatus"].replace("P I F", "PIF")
    is_unusual = loans["TermInMonths"].notna() & (loans["TermInMonths"] % 12 != 0)
    counts = {}
    for name in sorted(status.unique()):
        counts[name] = {"n_loans": int((status == name).sum()), "n_unusual": int((is_unusual & (status == name)).sum())}
    return counts


# published counts next to the counts of this project, and how many of them are equal
def compare_counts(official, here):
    n_compared, n_same = 0, 0
    for status in here:
        for name in ["n_loans", "n_unusual"]:
            if official[status][name] is not None:
                n_compared = n_compared + 1
                n_same = n_same + (official[status][name] == here[status][name])
        print(f"  {status}: official {official[status]['n_loans']:,} loans, {official[status]['n_unusual']} unusual terms, "
              f"here {here[status]['n_loans']:,} and {here[status]['n_unusual']:,}")
    return n_compared, n_same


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

    # counts of the whole official files
    published = []
    for url, file, first_year in RECORDS:
        path = os.path.join(args.data_dir, "sba_official", os.path.basename(url))
        download_file(url, path)
        official_file, official = load_published_counts(path)
        loans = pd.read_parquet(os.path.join(args.data_dir, file), columns=["ApprovalFY", "TermInMonths", "LoanStatus"])
        here = count_terms(loans, first_year)
        print(f"{official_file} and {file}")
        n_compared, n_same = compare_counts(official, here)
        print(f"  {n_same} of {n_compared} counts are equal")
        published.append({"official_file": official_file, "file": file, "official": official, "here": here,
                          "n_compared": n_compared, "n_same": n_same})
    save_json({"extracts": results, "terms": terms, "published_counts": published},
              os.path.join(args.out_dir, "sba_official_files.json"))


if __name__ == "__main__":
    main()
