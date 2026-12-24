# AUC with all columns, without the late columns, with the old values, and of every changed column alone
# python -m experiments.model_effect --datasets sba tess

import argparse
import os

import numpy as np
import pandas as pd
import targetleak
from scipy.spatial.distance import jensenshannon

from experiments.common import compare_dataset, load_datasets, save_json
from late_columns.effect import evaluate_columns, evaluate_new_values, evaluate_old_values, load_features
from late_columns.files import quote_column
from late_columns.report import get_late_columns, says_more

MAX_ROWS = 20000   # for the two baselines

# limits of the RawFeatureFilter in TransmogrifAI
MIN_OPEN_ROWS = 500
MIN_FILL_RATE = 0.001
MAX_FILL_DIFFERENCE = 0.9
MAX_FILL_RATIO = 20
MAX_DIVERGENCE = 0.9
MAX_CORRELATION = 0.95
N_BINS = 100


# outcomes of the rows that a model is trained on
# with keep_open the question is which open rows get the bad outcome, so the open rows belong to them
def get_used_outcomes(dataset):
    outcomes = dataset["good"] + dataset["bad"]
    if dataset.get("keep_open"):
        outcomes = outcomes + dataset["running"]
    return outcomes


# baseline with a single copy, targetleak 0.3.2 looks for columns that predict the outcome too well
# it gets all closed rows of the new copy
def run_targetleak(copies, dataset):
    outcome = quote_column(dataset["outcome"])
    names = ", ".join(quote_column(column) for column in copies["columns"])
    rows = f"(select {outcome} as is_bad, {names} from new_copy where list_contains(?, {outcome}))"
    query = f"select * from {rows} using sample {MAX_ROWS} rows (reservoir, 42)"
    table = copies["con"].execute(query, [get_used_outcomes(dataset)]).fetch_df()
    table["is_bad"] = table["is_bad"].isin(dataset["bad"]).astype(int)

    findings = targetleak.analyse(table, target="is_bad")
    flagged = {finding.column for finding in findings if finding.severity in ["critical", "warning"]}
    return [column for column in copies["columns"] if column in flagged]


# share of the values in every bin, texts are divided into bins by their hash
def compute_bins(values, all_values, kind):
    values, all_values = values.dropna(), all_values.dropna()
    if kind == "text":
        bins = pd.util.hash_array(values.to_numpy(dtype=object)) % N_BINS
        counts = np.bincount(bins.astype(int), minlength=N_BINS)
    else:
        numbers = all_values.astype("int64") if kind == "date" else all_values.astype(float)
        edges = np.linspace(numbers.min(), numbers.max(), N_BINS + 1)
        counts, _ = np.histogram(values.astype(numbers.dtype), bins=edges)
    return counts / max(counts.sum(), 1)


# baseline with a single copy that also has open rows, the rule of the RawFeatureFilter in TransmogrifAI
# a column that is filled only in closed rows, or has quite different values there, is removed
def run_open_rows_filter(copies, dataset):
    final = dataset["good"] + dataset["bad"]
    outcome = quote_column(dataset["outcome"])
    names = ", ".join(quote_column(column) for column in copies["columns"])
    tables = {}
    for name, condition in [("closed", ""), ("open", "not")]:
        rows = f"(select {outcome} as is_bad, {names} from new_copy where {condition} list_contains(?, coalesce({outcome}, '')))"
        query = f"select * from {rows} using sample {MAX_ROWS} rows (reservoir, 42)"
        tables[name] = copies["con"].execute(query, [final]).fetch_df()
    closed_rows, open_rows = tables["closed"], tables["open"]

    # a table like the power plants has more than open and final rows, retired ones for example
    if dataset.get("keep_open"):
        open_rows = open_rows[open_rows["is_bad"].isin(dataset["running"])]
    if len(open_rows) < MIN_OPEN_ROWS:
        return []
    is_bad = closed_rows["is_bad"].isin(dataset["bad"]).to_numpy()

    flagged = []
    for column in copies["columns"]:
        closed_values, open_values = closed_rows[column], open_rows[column]
        fill_rates = [closed_values.notna().mean(), open_values.notna().mean()]
        lower, higher = min(fill_rates), max(fill_rates)
        is_late = lower < MIN_FILL_RATE or higher - lower > MAX_FILL_DIFFERENCE or higher / lower > MAX_FILL_RATIO

        # is the outcome known from the empty cells?
        is_empty = closed_values.isna().to_numpy()
        if 0 < is_empty.sum() < len(is_empty):
            is_late = is_late or abs(np.corrcoef(is_empty, is_bad)[0, 1]) > MAX_CORRELATION

        if not is_late:
            all_values = pd.concat([closed_values, open_values])
            kind = copies["kinds"][column]
            closed_bins = compute_bins(closed_values, all_values, kind)
            open_bins = compute_bins(open_values, all_values, kind)
            is_late = jensenshannon(closed_bins, open_bins, base=2) ** 2 > MAX_DIVERGENCE
        if is_late:
            flagged.append(column)
    return flagged


def run_dataset(dataset, data_dir):
    report, copies = compare_dataset(dataset, data_dir)
    excluded = {
        "none": [],
        "targetleak": run_targetleak(copies, dataset),
        "open_rows": run_open_rows_filter(copies, dataset),
        "late_columns": [column for column in copies["columns"] if column in get_late_columns(report)],
    }
    features = load_features(copies, dataset["good"], dataset["bad"], dataset.get("keep_open", False))
    copies["con"].close()

    n_rows = len(features["is_bad"])
    n_bad = int(features["is_bad"].sum())
    print(f"  {n_rows} rows, {n_bad} bad outcomes", flush=True)

    results = {"n_rows": n_rows, "n_bad": n_bad, "excluded": {}}
    for name, columns in excluded.items():
        scores = evaluate_new_values(features, columns)
        results["excluded"][name] = {"columns": columns, **scores}
        print(f"  excluded {name:<14} test new {scores['test_new'][0]:.3f}  test old {scores['test_old'][0]:.3f}",
              flush=True)

    results["old_values"] = evaluate_old_values(features)
    print(f"  trained on old values                    test old {results['old_values'][0]:.3f}", flush=True)

    # single columns
    changed = [result["column"] for result in report["columns"] if result["verdict"] != "stable"]
    results["single_columns"] = evaluate_columns(features, changed)
    late = excluded["late_columns"]
    harmful = [column for column in changed if says_more(results["single_columns"][column])]
    print(f"  {len([column for column in late if column in harmful])} of {len(late)} late columns know more than before, "
          f"others that know more: {', '.join(column for column in harmful if column not in late) or 'none'}")
    return results


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results")
    parser.add_argument("--datasets", nargs="+", default=None, help="names from datasets.json, all if not given")
    return parser.parse_args()


def main():
    args = parse_args()
    datasets = load_datasets()
    for name in args.datasets or datasets:
        print(name, flush=True)
        results = run_dataset(datasets[name], args.data_dir)
        save_json(results, os.path.join(args.out_dir, f"{name}_effect.json"))


if __name__ == "__main__":
    main()
