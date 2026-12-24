# AUC with all columns, without the late columns, with the old values, and of every changed column alone
# python -m experiments.model_effect --datasets sba tess

import argparse
import os

import targetleak

from experiments.common import compare_dataset, load_datasets, save_json
from late_columns.effect import evaluate_columns, evaluate_new_values, evaluate_old_values, load_features
from late_columns.files import quote_column
from late_columns.report import get_late_columns, says_more

MAX_ROWS = 20000   # for targetleak


# baseline with a single copy, targetleak 0.3.2 looks for columns that predict the outcome too well
# it gets all closed rows of the new copy
def run_targetleak(copies, dataset):
    outcome = quote_column(dataset["outcome"])
    names = ", ".join(quote_column(column) for column in copies["columns"])
    rows = f"(select {outcome} as is_bad, {names} from new_copy where list_contains(?, {outcome}))"
    query = f"select * from {rows} using sample {MAX_ROWS} rows (reservoir, 42)"
    table = copies["con"].execute(query, [dataset["good"] + dataset["bad"]]).fetch_df()
    table["is_bad"] = table["is_bad"].isin(dataset["bad"]).astype(int)

    findings = targetleak.analyse(table, target="is_bad")
    flagged = {finding.column for finding in findings if finding.severity in ["critical", "warning"]}
    return [column for column in copies["columns"] if column in flagged]


def run_dataset(dataset, data_dir):
    report, copies = compare_dataset(dataset, data_dir)
    excluded = {
        "none": [],
        "targetleak": run_targetleak(copies, dataset),
        "late_columns": [column for column in copies["columns"] if column in get_late_columns(report)],
    }
    features = load_features(copies, dataset["good"], dataset["bad"])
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
