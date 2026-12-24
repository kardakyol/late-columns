# published models that have the loan term as their most important feature
# Wang and Cheng with their own table and settings, the other two are built from the description in the paper
# python -m experiments.published_models

import argparse
import json
import os

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.compose import make_column_transformer
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier

from experiments.common import compare_dataset, load_datasets, save_json
from experiments.download import check_sha256, download_file
from experiments.sba_teaching_set import guess_first_terms, load_loans
from late_columns.query import match_keys, unique_rows

WANG_URL = ("https://raw.githubusercontent.com/wanghaoxue0/Catboost-synthetic/6b4cf9cf0a36aad9ec1b9c408858db196ba1f9a9"
            "/converted_for_catboost.csv")
WANG_SHA256 = "2436c825796364399610dbb83ceb6b79f26f748e009722852051b9623c4b45e8"


def compute_scores(model, features, failed):
    predictions = model.predict_proba(features)[:, 1]
    return {"auc": roc_auc_score(failed, predictions), "accuracy": accuracy_score(failed, predictions > 0.5)}


# same model tested with the recorded term and with the term at approval
def evaluate_model(model, train, test, first_terms):
    columns = [column for column in train.columns if column != "failed"]
    model.fit(train[columns], train["failed"])
    test_at_approval = test[columns].copy()
    test_at_approval["term"] = first_terms
    results = {
        "n_train": len(train),
        "n_test": len(test),
        "majority_accuracy": 1 - test["failed"].mean(),   # every loan predicted as paid
        "recorded_term": compute_scores(model, test[columns], test["failed"]),
        "first_term": compute_scores(model, test_at_approval, test["failed"]),
    }

    # trained again without the term
    columns.remove("term")
    model.fit(train[columns], train["failed"])
    results["without_term"] = compute_scores(model, test[columns], test["failed"])
    return results


# their table has no dates, so every loan is looked up in the teaching set
# both tables have the same order, one pass is enough
def match_rows(table, loans):
    wanted = list(zip(table["term"], np.exp(table["DisbursementGross"]).round(), table["NoEmp"], table["CreateJob"],
                      table["RetainedJob"], table["State"], table["BankState"].fillna(""), table["failed"]))
    available = list(zip(loans["term"], loans["paid_out"].round(), loans["NoEmp"], loans["CreateJob"],
                         loans["RetainedJob"], loans["State"], loans["BankState"].fillna(""), loans["failed"]))
    rows = []
    idx = 0
    for loan in wanted:
        while available[idx] != loan:
            idx += 1
        rows.append(idx)
        idx += 1
    return rows


# Wang and Cheng 2021, https://arxiv.org/abs/2106.07954
def run_wang(data_dir):
    path = os.path.join(data_dir, "wang_cheng.csv")
    download_file(WANG_URL, path)
    check_sha256(path, WANG_SHA256)
    table = pd.read_csv(path, low_memory=False).rename(columns={"MIS_Status": "failed", "Term": "term"})
    loans = load_loans(data_dir)
    first_terms = guess_first_terms(loans.iloc[match_rows(table, loans)]).to_numpy()

    # their synthetic features, the amounts are logarithms
    paid_out, approved, guaranteed = table["DisbursementGross"], table["GrAppv"], table["SBA_Appv"]
    table["plus2"] = paid_out + approved
    table["plus3"] = paid_out + guaranteed
    table["mul2"] = paid_out * approved
    table["mul3"] = paid_out * guaranteed
    table["plus_mul2"] = (paid_out + approved) * paid_out
    table["plus_mul3"] = (paid_out + guaranteed) * paid_out
    table["plus_divide2"] = (paid_out + approved) / paid_out
    table["plus_divide3"] = (paid_out + guaranteed) / paid_out

    # their settings
    model = CatBoostClassifier(cat_features=["State", "Bank", "BankState", "RevLineCr", "LowDoc"], n_estimators=500,
                               depth=10, learning_rate=0.1, l2_leaf_reg=2, leaf_estimation_iterations=10,
                               eval_metric="Accuracy", verbose=False, allow_writing_files=False)
    train_idx, test_idx = train_test_split(table.index, test_size=0.3, random_state=0)
    return evaluate_model(model, table.loc[train_idx], table.loc[test_idx], first_terms[test_idx])


# Hoang, Karthikeya and Rao 2025, https://doi.org/10.15415/jtmge/2025.162001
# no code, 10 of their 37 columns are named in the paper and these are enough for the published AUC
def run_hoang(data_dir):
    loans = load_loans(data_dir)
    first_terms = guess_first_terms(loans)
    categories = ["RevLineCr", "UrbanRural", "LowDoc", "NewExist"]
    table = loans[["failed", "term", "amount", "guaranteed", "paid_out", "NoEmp", "RetainedJob"] + categories]
    table = table.astype({column: "category" for column in categories})

    # their settings without early stopping, the model still improves after 500 rounds
    model = LGBMClassifier(n_estimators=500, learning_rate=0.05, max_depth=7, random_state=0, verbose=-1)
    train_idx, test_idx = train_test_split(table.index, test_size=0.2, random_state=0)
    return evaluate_model(model, table.loc[train_idx], table.loc[test_idx], first_terms[test_idx])


# newer files of the SBA, two columns of the paper are missing because the files write them in different ways
def load_newer_loans(data_dir):
    dataset = load_datasets()["sba_later"]
    _, copies = compare_dataset(dataset, data_dir)
    con = copies["con"]
    until_2019 = con.execute(f"""
        select LoanStatus = 'CHGOFF' as failed, TermInMonths as term, GrossApproval as amount,
               SBAGuaranteedApproval as guaranteed, InitialInterestRate as rate, JobsSupported as jobs,
               year(ApprovalDate) as year, month(ApprovalDate) as month, BusinessType as business,
               FixedorVariableInterestInd as rate_kind, ProjectState as state, BankState as bank_state,
               left(NaicsCode, 2) as sector, coalesce(SoldSecMrktInd, 'N') = 'Y' as sold, RevolverStatus = 'Y' as revolver
        from '{os.path.join(data_dir, "sba_2026.parquet")}'
        where ApprovalFY between 2010 and 2019 and LoanStatus in ('PIF', 'CHGOFF')
    """).fetch_df()

    # term of June 2026 and first_term of June 2024
    since_2020 = con.execute(f"""
        select n.LoanStatus = 'CHGOFF' as failed, n.TermInMonths as term, o.GrossApproval as amount,
               o.SBAGuaranteedApproval as guaranteed, cast(old_file.InitialInterestRate as double) as rate,
               cast(old_file.JobsSupported as double) as jobs, year(o.approval_date) as year,
               month(o.approval_date) as month, old_file.BusinessType as business,
               old_file.FixedOrVariableInterestInd as rate_kind, old_file.ProjectState as state,
               old_file.BankState as bank_state, left(old_file.naics6, 2) as sector,
               coalesce(old_file.SoldSecMrktInd, 'N') = 'Y' as sold, old_file.RevolverStatus = '1' as revolver,
               o.TermInMonths as first_term, o.LoanStatus as old_status
        from {unique_rows("old_copy", dataset["key"], '"', "varchar")} o
        join {unique_rows("new_copy", dataset["key"], '"', "varchar")} n on {match_keys(dataset["key"], '"')}
        join old_file on old_file.rowid = o.row_in_file
        where n.LoanStatus in ('PIF', 'CHGOFF')
    """).fetch_df()
    con.close()
    return until_2019, since_2020


# Huang 2026, https://doi.org/10.2991/978-94-6239-774-3_34
# no code and no settings in the paper, defaults of XGBoost
def run_huang(data_dir):
    until_2019, since_2020 = load_newer_loans(data_dir)

    # as in the paper, all failed loans and twice as many paid ones
    failed = until_2019[until_2019["failed"]]
    paid = until_2019[~until_2019["failed"]].sample(2 * len(failed), random_state=0)
    train = pd.concat([failed, paid])

    categories = ["business", "rate_kind", "state", "bank_state", "sector"]
    encoder = make_column_transformer((OneHotEncoder(handle_unknown="ignore"), categories), remainder="passthrough")
    model = make_pipeline(encoder, XGBClassifier(random_state=0))

    # the first term is known for the loans that were running in June 2024
    test = since_2020[~since_2020["old_status"].isin(["PIF", "CHGOFF"])]
    results = evaluate_model(model, train, test, test["first_term"])

    # the paper has all loans in its test set
    columns = [column for column in train.columns if column != "failed"]
    model.fit(train[columns], train["failed"])
    results["recorded_term_all_loans"] = compute_scores(model, since_2020[columns], since_2020["failed"])
    return results


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results")
    return parser.parse_args()


def main():
    args = parse_args()
    results = {}
    for name, run_model in [("wang", run_wang), ("hoang", run_hoang), ("huang", run_huang)]:
        results[name] = run_model(args.data_dir)
        print(name, json.dumps(results[name], indent=2), flush=True)
    save_json(results, os.path.join(args.out_dir, "published_models.json"))


if __name__ == "__main__":
    main()
