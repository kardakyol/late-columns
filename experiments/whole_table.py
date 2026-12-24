# a model that is trained on every closed row of the newer copy, as someone with a single copy would train it
# the score on paper is the one of a random split, then the model is used on the rows with a new outcome
# once with all columns, once with the columns that the labels do not call late, once without the late columns of the tool
# python -m experiments.whole_table --datasets nascar_2025 nfl_2025

import argparse
import os

import numpy as np
import pandas as pd

from experiments.common import compare_dataset, load_datasets, save_json
from experiments.evaluate_labels import load_labels
from late_columns.compare import match_keys, select_keys
from late_columns.effect import N_REPEATS, compute_auc, cross_validate, encode_features, fit_model, load_rows
from late_columns.files import quote_column
from late_columns.report import get_late_columns

MAX_CLOSED_ROWS = 20000   # a random sample of the rows that were closed before is enough


# rows that already had their outcome in the old copy, with the values of the new copy
def load_closed_rows(copies, dataset):
    key, outcome = dataset["key"], dataset["outcome"]
    names = ", ".join(f"new_copy.{quote_column(column)}" for column in copies["columns"])
    query = f"""
        select {names}, n.outcome as outcome_of_row
        from {select_keys("old_copy", key, outcome)} o
        join {select_keys("new_copy", key, outcome)} n on {match_keys(key, '"')}
        join new_copy on new_copy.row_in_file = n.row_in_file
        where list_contains(?, coalesce(o.outcome, '')) and list_contains(?, coalesce(n.outcome, ''))
        order by n.row_in_file
    """
    final = dataset["good"] + dataset["bad"]
    rows = copies["con"].execute(query, [final, final]).fetch_df()
    if len(rows) > MAX_CLOSED_ROWS:
        rows = rows.sample(MAX_CLOSED_ROWS, random_state=0).sort_index()
    is_bad = rows.pop("outcome_of_row").isin(dataset["bad"]).to_numpy()
    return rows, is_bad


# trained on the closed rows, used on other rows, mean of the repeats
def predict(train_features, is_bad, is_category, test_features):
    predictions = []
    for seed in range(N_REPEATS):
        model = fit_model(train_features, is_bad, is_category, seed)
        predictions.append(model.predict_proba(test_features)[:, 1])
    return np.mean(predictions, axis=0)


# excluded has a list of columns for every line of the result
def measure_whole_table(closed_rows, closed_is_bad, old_rows, new_rows, is_bad, kinds, excluded):
    # the closed rows have the same values in both tables, so that every category gets one number
    old, new, is_category = encode_features(pd.concat([closed_rows, old_rows], ignore_index=True),
                                            pd.concat([closed_rows, new_rows], ignore_index=True), kinds)
    n_closed = len(closed_rows)
    all_is_bad = np.concatenate([closed_is_bad, is_bad])
    results = {"n_closed": n_closed, "n_new_outcomes": len(is_bad), "n_bad": int(is_bad.sum()), "excluded": {}}
    for name, columns in excluded.items():
        keep = np.array([column not in columns for column in closed_rows.columns])
        closed = new[:n_closed, keep]
        results["excluded"][name] = {
            "columns": columns,
            # random split of all rows that are closed in the new copy
            "paper": compute_auc(all_is_bad, cross_validate(new[:, keep], new[:, keep], all_is_bad, is_category[keep])),
            # rows with a new outcome, with the values of the new and of the old copy
            "new_values": compute_auc(is_bad, predict(closed, closed_is_bad, is_category[keep], new[n_closed:, keep])),
            "old_values": compute_auc(is_bad, predict(closed, closed_is_bad, is_category[keep], old[n_closed:, keep])),
        }
    return results


def run_dataset(dataset, data_dir):
    report, copies = compare_dataset(dataset, data_dir)
    old_rows, new_rows, is_bad = load_rows(copies, dataset["good"], dataset["bad"])
    closed_rows, closed_is_bad = load_closed_rows(copies, dataset)
    copies["con"].close()
    excluded = {"none": []}
    if "labels" in dataset:
        # what a careful person drops, the labels were written before the first run
        # only columns with the label no or unsure are kept, a column without a label was not judged by anybody
        labels = load_labels(dataset["labels"])
        excluded["labelled_late"] = [column for column in copies["columns"] if labels.get(column) not in ["no", "unsure"]]
    excluded["late_columns"] = get_late_columns(report)
    return measure_whole_table(closed_rows, closed_is_bad, old_rows, new_rows, is_bad, copies["kinds"], excluded)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results")
    parser.add_argument("--datasets", nargs="+", required=True, help="names from datasets.json")
    return parser.parse_args()


def main():
    args = parse_args()
    datasets = load_datasets()
    for name in args.datasets:
        print(datasets[name]["title"], flush=True)
        results = run_dataset(datasets[name], args.data_dir)
        print(f"  {results['n_closed']} rows closed before, {results['n_new_outcomes']} new outcomes", flush=True)
        for excluded, scores in results["excluded"].items():
            print(f"  excluded {excluded:<14} paper {scores['paper'][0]:.3f}  new values {scores['new_values'][0]:.3f}  "
                  f"old values {scores['old_values'][0]:.3f}", flush=True)
        save_json(results, os.path.join(args.out_dir, f"{name}_whole_table.json"))


if __name__ == "__main__":
    main()
