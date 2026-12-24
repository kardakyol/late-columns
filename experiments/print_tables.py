# markdown tables of RESULTS.md, read from results/

import argparse
import os

from experiments.common import load_datasets, load_json


def load_results(out_dir, name):
    path = os.path.join(out_dir, name)
    if not os.path.exists(path):
        return None
    return load_json(path)


def format_scores(scores):
    return f"{scores['test_new'][0]:.2f} / {scores['test_old'][0]:.2f}"


# late columns found
def print_label_table(datasets, out_dir):
    print("| Dataset | Old copy | New copy | Late columns found | False alarms |")
    print("|---|---|---|---|---|")
    for name, dataset in datasets.items():
        counts = load_results(out_dir, f"{name}_labels.json")
        if counts is None:
            continue
        n_found = len(counts["found"])
        n_late = n_found + len(counts["missed"])
        n_false = len(counts["false_alarms"])
        n_clean = n_false + len(counts["clean"])
        print(f"| {dataset['title']} | {dataset['old']['date']} | {dataset['new']['date']} | "
              f"{n_found} of {n_late} | {n_false} of {n_clean} |")


# AUC on the new values / on the old values
def print_effect_table(datasets, out_dir):
    print("| Dataset | Rows | All columns | Without targetleak findings | Without late columns | Old values |")
    print("|---|---|---|---|---|---|")
    for name, dataset in datasets.items():
        results = load_results(out_dir, f"{name}_effect.json")
        if results is None:
            continue
        cells = [format_scores(results["excluded"][key]) for key in ["none", "targetleak", "late_columns"]]
        cells.append(f"{results['old_values'][0]:.2f}")
        print(f"| {dataset['title']} | {results['n_rows']:,} | {' | '.join(cells)} |")


# language model alone and with the tool
def print_llm_table(datasets, out_dir, model):
    print("| Dataset | Found alone | Found with the tool | AUC alone | AUC with the tool |")
    print("|---|---|---|---|---|")
    n_false = {"alone": 0, "with_tool": 0}
    n_stable = {"alone": 0, "with_tool": 0}
    for name, dataset in datasets.items():
        found = []
        scores = []
        for mode in ["alone", "with_tool"]:
            results = load_results(out_dir, os.path.join("llm", f"{name}_{model}_{mode}.json"))
            if results is None:
                found.append("")
                scores.append("")
                continue
            n_false[mode] += len(results["false_alarms"])
            n_stable[mode] += results["n_stable"]
            found.append(f"{len(results['found'])} of {len(results['found']) + len(results['missed'])}")
            scores.append(format_scores(results["effect"]))
        if any(found):
            print(f"| {dataset['title']} | {' | '.join(found + scores)} |")

    for mode in n_false:
        if n_stable[mode] > 0:
            print(f"{mode}: {n_false[mode]} false alarms in {n_stable[mode]} stable columns")


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out_dir", type=str, default="results")
    return parser.parse_args()


def main():
    args = parse_args()
    datasets = load_datasets()
    print_label_table(datasets, args.out_dir)
    print()
    print_effect_table(datasets, args.out_dir)
    for model in ["ministral-3-3b", "ministral-3-8b"]:
        print(f"\n{model}")
        print_llm_table(datasets, args.out_dir, model)


if __name__ == "__main__":
    main()
