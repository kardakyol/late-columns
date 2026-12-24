# loan term in the SBA data of statistics courses and Kaggle, only one copy of it exists
# python -m experiments.sba_teaching_set

import argparse
import json
import os

import duckdb
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import roc_auc_score

from experiments.common import save_json
from experiments.download import check_sha256, download_file
from late_columns.effect import encode_features, evaluate_new_values, evaluate_old_values

URL = ("https://raw.githubusercontent.com/jpd4218/mgis355-p2-dipalma/9f29014d588639af79862db60bb8d10e42b1fab9"
       "/data/SBAnational.csv.gz")
SHA256 = "a150b2312598135ecd524ed0ab527f59534b42c84bfc6be82edf07e985f4b0b8"

USUAL_TERMS = [12, 24, 36, 48, 60, 72, 84, 120, 180, 240, 300]   # months
SAMPLE_SIZE = 100000   # loans for the model

# known on the day of the approval
FEATURES = {
    "State": "text", "BankState": "text", "sector": "text", "NewExist": "text", "UrbanRural": "text",
    "RevLineCr": "text", "LowDoc": "text", "ApprovalFY": "number", "NoEmp": "number", "CreateJob": "number",
    "RetainedJob": "number", "amount": "number", "guaranteed": "number", "term": "number",
}


def load_loans(data_dir):
    path = os.path.join(data_dir, "sba_teaching.csv.gz")
    download_file(URL, path)
    check_sha256(path, SHA256)
    return duckdb.sql(f"""
        select MIS_Status = 'CHGOFF' as failed,
               State, BankState, left(NAICS, 2) as sector, NewExist, UrbanRural, RevLineCr, LowDoc,
               try_cast(ApprovalFY as double) as ApprovalFY,
               try_cast(NoEmp as double) as NoEmp,
               try_cast(CreateJob as double) as CreateJob,
               try_cast(RetainedJob as double) as RetainedJob,
               try_cast(translate(GrAppv, '$, ', '') as double) as amount,
               try_cast(translate(SBA_Appv, '$, ', '') as double) as guaranteed,
               try_cast(translate(DisbursementGross, '$, ', '') as double) as paid_out,
               try_cast("Term" as double) as term,
               date_diff('month', try_strptime(DisbursementDate, '%d-%b-%y'),
                         try_strptime(ChgOffDate, '%d-%b-%y')) as months_lived
        from read_csv('{path}', all_varchar=true, header=true, delim=',', quote='"', escape='"', strict_mode=false)
        where MIS_Status in ('P I F', 'CHGOFF')
    """).df()


# longest usual term that fits into the months
def guess_term(months):
    fitting = [term for term in USUAL_TERMS if term <= months]
    if not fitting:
        return months
    return max(fitting)


# estimated term at approval, recorded term + months until the charge-off, rounded down to a usual term
def guess_first_terms(loans):
    months = loans["term"] + loans["months_lived"].clip(lower=0).fillna(0)
    return months.map(guess_term).astype(float)


def share_full_years(terms):
    return (terms % 12 == 0).mean()


# one or two months above a usual term, the first and the last month are only partly there
def share_near_usual_term(months):
    near = [term + 1 for term in USUAL_TERMS] + [term + 2 for term in USUAL_TERMS]
    return months.isin(near).mean()


# lower and upper estimate for the failed loans with a first term of 20 years or more
# upper: every loan with a sum of 240 months or more, some of these are shorter loans with a late charge-off
# lower: without these loans, their number is extrapolated from the decay just below 240 months
def estimate_long_loans(months):
    upper = (months >= 240).sum()
    lower = upper
    for window in [12, 18, 24]:
        n_earlier = months.between(240 - 2 * window, 239 - window).sum()
        n_later = months.between(240 - window, 239).sum()
        decay = n_later / n_earlier
        n_shorter = n_later * decay / (1 - decay)
        lower = min(lower, upper - n_shorter)
    return lower, upper


# one line without a model, every loan with a term of no full years is taken for a failed one
def evaluate_one_line(loans):
    guess = loans["term"] % 12 != 0
    failed = loans["failed"]
    return {
        "accuracy": (guess == failed).mean(),
        "auc": roc_auc_score(failed, guess),
        "found": guess[failed].mean(),
        "false_alarms": guess[~failed].mean(),
        "accuracy_always_paid": (~failed).mean(),
    }


def compute_statistics(loans):
    paid = loans[~loans["failed"]]
    failed = loans[loans["failed"] & (loans["months_lived"] >= 0)]
    months = failed["term"] + failed["months_lived"]

    # control, lifetime of another failed loan of the same year
    rng = np.random.default_rng(42)
    shuffled_lifetime = failed.groupby("ApprovalFY")["months_lived"].transform(lambda values: rng.permutation(values))
    shuffled_months = failed["term"] + shuffled_lifetime

    full_years = loans["term"] % 12 == 0
    is_long = loans["term"] >= 240
    n_long_paid = (paid["term"] >= 240).sum()
    lower, upper = estimate_long_loans(months)

    statistics = {
        "n_paid": len(paid),
        "n_failed": len(failed),
        "share_full_years_paid": share_full_years(paid["term"]),
        "share_full_years_failed": share_full_years(failed["term"]),
        "failure_rate_full_years": loans["failed"][full_years].mean(),
        "failure_rate_other_terms": loans["failed"][~full_years].mean(),
        "share_near_usual_term": share_near_usual_term(months),
        "share_near_usual_term_shuffled": share_near_usual_term(shuffled_months),
        "share_term_equals_lifetime": ((failed["term"] - failed["months_lived"]).abs() <= 2).mean(),
        "share_term_equals_lifetime_shuffled": ((failed["term"] - shuffled_lifetime).abs() <= 2).mean(),
        "correlation_term_lifetime": failed["term"].corr(failed["months_lived"]),
        "failure_rate_20_years": loans["failed"][is_long].mean(),
        "failure_rate_shorter": loans["failed"][~is_long].mean(),
        "failure_rate_20_years_estimated": [lower / (lower + n_long_paid), upper / (upper + n_long_paid)],
    }
    statistics = {key: np.round(value, 4).tolist() for key, value in statistics.items()}
    statistics["one_line"] = {key: round(float(value), 4) for key, value in evaluate_one_line(loans).items()}
    return statistics


# recorded term as new value, estimated first term as old value
def evaluate_term(loans):
    sample = loans.sample(SAMPLE_SIZE, random_state=42)
    new_rows = sample[list(FEATURES)]
    old_rows = new_rows.copy()
    old_rows["term"] = guess_first_terms(sample)

    old, new, is_category = encode_features(old_rows, new_rows, FEATURES)
    features = {"columns": list(FEATURES), "old": old, "new": new, "is_category": is_category,
                "is_bad": sample["failed"].to_numpy()}
    return {
        "all_columns": evaluate_new_values(features),
        "without_term": evaluate_new_values(features, ["term"]),
        "estimated_first_term": evaluate_old_values(features),
    }


# share of the loans per month
def plot_terms(loans, save_path):
    paid = loans[~loans["failed"]]
    failed = loans[loans["failed"] & (loans["months_lived"] >= 0)]
    panels = [
        ("Paid loans, recorded term", paid["term"], "#257de0"),
        ("Failed loans, recorded term", failed["term"], "#f47230"),
        ("Failed loans, recorded term + months until the charge-off", failed["term"] + failed["months_lived"], "#f47230"),
    ]

    fig, axes = plt.subplots(3, 1, figsize=(8, 6), sharex=True, sharey=True, layout="constrained")
    for ax, (title, months, color) in zip(axes, panels):
        shares = 100 * months.value_counts(normalize=True)
        shares = shares[(shares.index >= 0) & (shares.index <= 320)]
        ax.bar(shares.index, shares, width=1.2, color=color)
        ax.set_title(title, loc="left", fontsize=11, color="#191919")
        ax.set_ylim(0, 36)
        ax.set_yticks([0, 10, 20, 30], ["0%", "10%", "20%", "30%"])
        ax.set_xticks([60, 84, 120, 180, 240, 300])
        ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors="#666666", length=0, labelbottom=True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#cccccc")

    # labels for the peaks
    for years in [5, 7, 10, 15, 20, 25]:
        share = 100 * (paid["term"] == 12 * years).mean()
        axes[0].annotate(f"{years} years", (12 * years, share), (0, 3), textcoords="offset points", ha="center",
                         fontsize=9, color="#666666")
    axes[2].annotate("85 and 86 months", (87, 16), (4, 0), textcoords="offset points", fontsize=9, color="#666666")
    axes[2].set_xlabel("months", color="#666666")

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    fig.savefig(save_path, dpi=150)
    plt.close(fig)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results")
    parser.add_argument("--fig_dir", type=str, default="images")
    return parser.parse_args()


def main():
    args = parse_args()
    loans = load_loans(args.data_dir)
    plot_terms(loans, os.path.join(args.fig_dir, "teaching_set_terms.png"))

    results = compute_statistics(loans)
    print(json.dumps(results, indent=2), flush=True)

    results.update(evaluate_term(loans))
    for name in ["all_columns", "without_term"]:
        print(f"{name}: test new {results[name]['test_new'][0]:.3f}  test old {results[name]['test_old'][0]:.3f}")
    print(f"estimated_first_term: {results['estimated_first_term'][0]:.3f}")
    save_json(results, os.path.join(args.out_dir, "sba_teaching_set.json"))


if __name__ == "__main__":
    main()
