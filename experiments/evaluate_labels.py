# late columns of every dataset, compared with the labels
# python -m experiments.evaluate_labels --datasets sba tess

import argparse
import csv
import os

from experiments.common import compare_dataset, load_datasets, save_json
from late_columns.verdict import LATE_VERDICTS


# yes, no or unsure for every column, written before the first run
def load_labels(name):
    with open(os.path.join("labels", f"{name}.csv"), encoding="utf-8", newline="") as f:
        return {row["column"]: row["late"] for row in csv.DictReader(f)}


def compare_with_labels(report, labels):
    counts = {"found": [], "missed": [], "false_alarms": [], "clean": [], "unsure_and_found": [], "no_label": []}
    for result in report["columns"]:
        column = result["column"]
        is_late = result["verdict"] in LATE_VERDICTS
        label = labels.get(column)
        if label is None:
            counts["no_label"].append(column)
        elif label == "yes":
            counts["found" if is_late else "missed"].append(column)
        elif label == "no":
            counts["false_alarms" if is_late else "clean"].append(column)
        elif is_late:
            counts["unsure_and_found"].append(column)
    return counts


def print_summary(name, counts):
    n_late = len(counts["found"]) + len(counts["missed"])
    n_clean = len(counts["false_alarms"]) + len(counts["clean"])
    print(f"{name}: {len(counts['found'])} of {n_late} late columns found, "
          f"{len(counts['false_alarms'])} false alarms in {n_clean} other columns")
    for key in ["missed", "false_alarms", "unsure_and_found", "no_label"]:
        if counts[key]:
            print(f"  {key}: {', '.join(counts[key])}")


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
        dataset = datasets[name]
        report, copies = compare_dataset(dataset, args.data_dir)
        copies["con"].close()

        # no cells of the datasets in this repo
        for result in report["columns"]:
            result.pop("examples", None)
        save_json(report, os.path.join(args.out_dir, f"{name}.json"))

        if "labels" in dataset:
            counts = compare_with_labels(report, load_labels(dataset["labels"]))
            save_json(counts, os.path.join(args.out_dir, f"{name}_labels.json"))
            print_summary(name, counts)


if __name__ == "__main__":
    main()
