# false alarms of the rule, measured with placebo outcomes
# rows that already had an outcome in the old copy cannot change because of it any more
# some of them are drawn at random and treated as if they had just received it, every late column is a false alarm
# reads the counts in results/, python -m experiments.placebo

import argparse
import os

import numpy as np

from experiments.common import load_datasets, load_json, save_json
from late_columns.verdict import MIN_CHANGED, changes_more, compute_z

GROUP_SIZES = [20, 50, 200, 1000]
N_DRAWS = 1000
MIN_CLOSED = 5000   # smaller tables do not have enough closed rows


# number of changed values per column among the rows that were closed before
def load_closed_rows(name, results_dir):
    report = load_json(os.path.join(results_dir, f"{name}.json"))
    n_rows = report["n_rows"]["closed before"]
    rates = [result["changed"].get("closed before", 0) for result in report["columns"]]
    n_changed = np.round(np.array(rates) * n_rows).astype(int)
    return n_changed, n_rows


# share of the draws with at least one late column, and late columns per 100 columns
# the columns are drawn one by one, in a real table some of them change together
def count_false_alarms(n_changed, n_rows, group_size, z, min_changed, rng):
    n_columns = len(n_changed)
    draws = rng.hypergeometric(n_changed, n_rows - n_changed, group_size, size=(N_DRAWS, n_columns))
    n_late = np.zeros(N_DRAWS)
    for draw in range(N_DRAWS):
        group = {"n_rows": group_size, "changed": draws[draw].tolist()}
        others = {"n_rows": n_rows - group_size, "changed": (n_changed - draws[draw]).tolist()}
        for i in range(n_columns):
            if group["changed"][i] >= min_changed and changes_more(group, others, i, z):
                n_late[draw] += 1
    return float((n_late > 0).mean()), float(100 * n_late.mean() / n_columns)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results_dir", type=str, default="results")
    return parser.parse_args()


def main():
    args = parse_args()
    rng = np.random.default_rng(42)
    tables = {}
    for name in load_datasets():
        n_changed, n_rows = load_closed_rows(name, args.results_dir)
        if n_rows >= MIN_CLOSED:
            tables[name] = (n_changed, n_rows)
    print(f"{len(tables)} pairs with at least {MIN_CLOSED:,} closed rows, {N_DRAWS:,} draws for each")

    results = {"tables": list(tables), "group_sizes": {}}
    for group_size in GROUP_SIZES:
        scores = {"single_interval": [], "used_rule": []}
        for n_changed, n_rows in tables.values():
            # the rule before the correction, one 95% interval per column and no minimum of changed rows
            scores["single_interval"].append(count_false_alarms(n_changed, n_rows, group_size, 1.96, 1, rng))
            z = compute_z(len(n_changed))
            scores["used_rule"].append(count_false_alarms(n_changed, n_rows, group_size, z, MIN_CHANGED, rng))

        results["group_sizes"][group_size] = {}
        for rule, values in scores.items():
            tables_with_alarm, alarms_per_100 = np.mean(values, axis=0)
            worst = max(share for share, _ in values)   # pair with the most false alarms
            results["group_sizes"][group_size][rule] = {
                "tables_with_a_false_alarm": round(float(tables_with_alarm), 4),
                "worst_pair": round(float(worst), 4),
                "false_alarms_per_100_columns": round(float(alarms_per_100), 4),
            }
            print(f"{group_size:>5} rows, {rule:<16} a false alarm in {100 * tables_with_alarm:.1f}% of the tables, "
                  f"{100 * worst:.1f}% in the worst pair, {alarms_per_100:.2f} per 100 columns")
    save_json(results, os.path.join(args.results_dir, "placebo.json"))


if __name__ == "__main__":
    main()
