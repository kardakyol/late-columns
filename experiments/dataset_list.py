# tables of DATASETS.md and results/late_columns.csv, read from results/
# python -m experiments.dataset_list

import argparse
import csv
import os

from experiments.common import load_datasets, load_json
from experiments.evaluate_labels import load_labels
from late_columns.report import format_share
from late_columns.verdict import LATE_VERDICTS, MIN_ROWS

VERDICT_TEXTS = {
    "with_outcome": "with the outcome",
    "until_outcome": "until the outcome",
    "always": "in all groups",
    "stable": "stable",
}


def load_tables():
    return load_json(os.path.join("experiments", "tables.json"))


# report and model effect of every pair, a pair with too few outcomes has no model effect
def load_pairs(tables, out_dir):
    pairs = {}
    for table in tables.values():
        for name in table["pairs"]:
            pairs[name] = {"report": load_json(os.path.join(out_dir, f"{name}.json")), "effect": None}
            effect_path = os.path.join(out_dir, f"{name}_effect.json")
            if os.path.exists(effect_path):
                pairs[name]["effect"] = load_json(effect_path)
    return pairs


# highest change rate among the new outcomes, groups that are too small are not judged
def get_share_with_outcome(result, report):
    shares = []
    for outcome in report["final_outcomes"]:
        if report["n_rows"][outcome] >= MIN_ROWS:
            shares.append(result["changed"][outcome])
    return max(shares, default=None)


def get_late_results(report):
    return [result for result in report["columns"] if result["verdict"] in LATE_VERDICTS]


# one line per pair of copies
def format_overview(tables, datasets, pairs):
    header = ["Table", "Copies", "New outcomes", "Late columns", "AUC, new values", "AUC, old values",
              "Trained on old values"]
    text = [f"| {' | '.join(header)} |", "|---|" + "---|" * (len(header) - 1)]
    for table in tables.values():
        for name in table["pairs"]:
            dataset = datasets[name]
            report = pairs[name]["report"]
            effect = pairs[name]["effect"]
            n_new = sum(report["n_rows"][outcome] for outcome in report["final_outcomes"])

            scores = ["-", "-", "-"]
            if effect is not None:
                all_columns = effect["excluded"]["none"]
                scores = [f"{all_columns['test_new'][0]:.2f}", f"{all_columns['test_old'][0]:.2f}",
                          f"{effect['old_values'][0]:.2f}"]

            text.append(f"| {table['title']} | {dataset['old']['date']} and {dataset['new']['date']} | {n_new:,} | "
                        f"{len(get_late_results(report))} | {' | '.join(scores)} |")
    return "\n".join(text)


# verdict of one column in one pair
def format_verdict(column, report):
    for result in report["columns"]:
        if result["column"] == column:
            text = VERDICT_TEXTS[result["verdict"]]
            if result["verdict"] in LATE_VERDICTS:
                text += f", {format_share(get_share_with_outcome(result, report))}"
            return text

    # the two files do not always write a name with the same capitals
    for key, text in [("only_in_new_copy", "only in the new copy"), ("only_in_old_copy", "only in the old copy")]:
        if column.lower() in [name.lower() for name in report[key]]:
            return text
    return "not in these copies"


# labels of a table, empty if it has none
def load_table_labels(table, datasets):
    first = datasets[table["pairs"][0]]
    if "labels" not in first:
        return {}
    return load_labels(first["labels"])


# columns that are late in at least one pair, the highest change rate first
# columns that were labelled as late and not found follow at the end
def get_listed_columns(table, datasets, pairs, labels):
    highest = {}
    for name in table["pairs"]:
        report = pairs[name]["report"]
        for result in get_late_results(report):
            share = get_share_with_outcome(result, report)
            highest[result["column"]] = max(share, highest.get(result["column"], 0))

    outcome = datasets[table["pairs"][0]]["outcome"]
    for column, label in labels.items():
        if label == "yes" and column != outcome and column not in highest:
            highest[column] = 0
    return sorted(highest, key=lambda column: (-highest[column], column))


# source, outcome, late columns of every pair and the commands
def format_table(table, datasets, pairs):
    first = datasets[table["pairs"][0]]
    labels = load_table_labels(table, datasets)
    publisher = table["publisher"]
    if "page" in table:
        publisher = f"[{publisher}]({table['page']})"
    text = [f"## {table['title']}",
            "",
            f"The table comes from {publisher}. The outcome column is `{first['outcome']}`, "
            f"and the question is {first['question']}.",
            ""]

    # one column per pair, the label only if the table has labels
    header = [f"{datasets[name]['old']['date']} and {datasets[name]['new']['date']}" for name in table["pairs"]]
    if labels:
        header.append("Labelled as late")
    text.append(f"| Column | {' | '.join(header)} |")
    text.append("|---|" + "---|" * len(header))
    for column in get_listed_columns(table, datasets, pairs, labels):
        cells = [format_verdict(column, pairs[name]["report"]) for name in table["pairs"]]
        if labels:
            cells.append(labels.get(column, "no label"))
        text.append(f"| {column} | {' | '.join(cells)} |")

    text.append("")
    text.append("```")
    for name in table["pairs"]:
        text.append(f"python -m experiments.show_pair {name}")
    text.append("```")
    return "\n".join(text)


# every compared column of every pair, for anyone who wants to filter the columns in code
def save_columns(tables, datasets, pairs, out_dir):
    path = os.path.join(out_dir, "late_columns.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["table", "pair", "old_copy", "new_copy", "column", "verdict",
                         "changed_with_outcome", "changed_open", "changed_closed_before", "labelled_as_late"])
        for table_name, table in tables.items():
            labels = load_table_labels(table, datasets)
            for name in table["pairs"]:
                dataset = datasets[name]
                report = pairs[name]["report"]
                # a pair without open rows or without rows that were closed before has no share for that group
                for result in report["columns"]:
                    writer.writerow([table_name, name, dataset["old"]["date"], dataset["new"]["date"],
                                     result["column"], result["verdict"], get_share_with_outcome(result, report),
                                     result["changed"].get("open"), result["changed"].get("closed before"),
                                     labels.get(result["column"])])
    print(f"Saved {path}")


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out_dir", type=str, default="results")
    return parser.parse_args()


def main():
    args = parse_args()
    tables = load_tables()
    datasets = load_datasets()
    pairs = load_pairs(tables, args.out_dir)

    save_columns(tables, datasets, pairs, args.out_dir)
    print()
    print(format_overview(tables, datasets, pairs))
    for table in tables.values():
        print()
        print(format_table(table, datasets, pairs))


if __name__ == "__main__":
    main()
