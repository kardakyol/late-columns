# markdown tables of RESULTS.md, read from results/

import argparse
import os

import numpy as np

from experiments.common import load_datasets, load_json
from late_columns.report import says_more
from late_columns.verdict import LATE_VERDICTS

EXCLUDED = ["none", "targetleak", "open_rows", "late_columns"]
LLM_MODELS = ["ministral-3-3b", "ministral-3-8b", "gpt-oss-20b"]
MIN_CHANGED_CELLS = 50   # columns of the power plants with fewer changed cells are not printed
EXAM_MODES = ["today", "both", "tool", "report"]
NO_MODEL = 0.5           # AUC of a run of the exam without a working predict.py, as in the task on Kaggle


def load_results(out_dir, name):
    path = os.path.join(out_dir, name)
    if not os.path.exists(path):
        return None
    return load_json(path)


def format_scores(scores):
    return f"{scores['test_new'][0]:.2f} / {scores['test_old'][0]:.2f}"


def print_header(names):
    print(f"\n| {' | '.join(names)} |")
    print("|---|" + "---|" * (len(names) - 1))


# late columns found
def print_label_table(datasets, out_dir):
    print_header(["Dataset", "Old copy", "New copy", "Late columns found", "False alarms"])
    keys = ["found", "missed", "false_alarms", "clean"]
    totals = {"All pairs": dict.fromkeys(keys, 0), "First runs of the current method": dict.fromkeys(keys, 0)}
    for name, dataset in datasets.items():
        counts = load_results(out_dir, f"{name}_labels.json")
        if counts is None:
            continue
        n = {key: len(counts[key]) for key in keys}
        for title, total in totals.items():
            if title == "All pairs" or dataset.get("first_run"):
                for key in keys:
                    total[key] += n[key]
        print(f"| {dataset['title']} | {dataset['old']['date']} | {dataset['new']['date']} | "
              f"{n['found']} of {n['found'] + n['missed']} | {n['false_alarms']} of {n['false_alarms'] + n['clean']} |")
    for title, total in totals.items():
        print(f"| {title} | | | {total['found']} of {total['found'] + total['missed']} | "
              f"{total['false_alarms']} of {total['false_alarms'] + total['clean']} |")


# AUC on the new values / on the old values
def print_effect_table(datasets, out_dir):
    print_header(["Dataset", "Rows", "All columns", "Without targetleak findings", "Without open-row findings",
                  "Without late columns", "Old values"])
    for name, dataset in datasets.items():
        results = load_results(out_dir, f"{name}_effect.json")
        if results is None:
            continue
        cells = [format_scores(results["excluded"][key]) for key in EXCLUDED]
        cells.append(f"{results['old_values'][0]:.2f}")
        print(f"| {dataset['title']} | {results['n_rows']:,} | {' | '.join(cells)} |")


# a model of the whole table, AUC of a random split / of the new outcomes with new values / with old values
def print_whole_table(datasets, out_dir):
    print_header(["Dataset", "Rows closed before", "New outcomes", "All columns", "Without the columns labelled late",
                  "Without late columns"])
    for name, dataset in datasets.items():
        results = load_results(out_dir, f"{name}_whole_table.json")
        if results is None:
            continue
        cells = []
        for key in ["none", "labelled_late", "late_columns"]:
            scores = results["excluded"].get(key)   # tables without labels have two of the three
            if scores is None:
                cells.append("")
            else:
                cells.append(f"{scores['paper'][0]:.2f} / {scores['new_values'][0]:.2f} / {scores['old_values'][0]:.2f}")
        print(f"| {dataset['title']} | {results['n_closed']:,} | {results['n_new_outcomes']:,} | {' | '.join(cells)} |")


# models with one changed column, AUC with its old value / with its new value
def print_single_columns_table(datasets, out_dir):
    print_header(["Dataset", "Late columns", "New value knows more", "Largest differences, old / new value",
                  "Other columns that know more"])
    for name, dataset in datasets.items():
        results = load_results(out_dir, f"{name}_effect.json")
        if results is None:
            continue
        late = results["excluded"]["late_columns"]["columns"]
        scores = results["single_columns"]
        knows_more = [column for column in scores if says_more(scores[column])]
        knows_more.sort(key=lambda column: scores[column]["old"][0] - scores[column]["new"][0])
        harmful = [column for column in knows_more if column in late]
        others = [column for column in knows_more if column not in late]
        largest = [f"{column} {scores[column]['old'][0]:.2f} / {scores[column]['new'][0]:.2f}" for column in harmful[:2]]
        print(f"| {dataset['title']} | {len(late)} | {len(harmful)} | {', '.join(largest)} | {', '.join(others) or 'none'} |")


# false alarms among rows that already had their outcome
def print_placebo_table(out_dir):
    results = load_results(out_dir, "placebo.json")
    print_header(["Rows with the placebo outcome", "Tables with a false alarm", "In the worst pair",
                  "First rule, tables with a false alarm", "First rule, in the worst pair"])
    for size, scores in results["group_sizes"].items():
        cells = []
        for rule in ["used_rule", "single_interval"]:
            cells.append(f"{100 * scores[rule]['tables_with_a_false_alarm']:.1f}%")
            cells.append(f"{100 * scores[rule]['worst_pair']:.1f}%")
        print(f"| {int(size):,} | {' | '.join(cells)} |")


# when the fields of a bug report changed, share of the closed reports
def print_moments_table(pairs):
    print_header(["Field", "Before the last resolution", "In the same edit", "After it"])
    n_closed = []
    for pair in pairs:
        n_rows = pair["n_rows"]
        n_closed.append(sum(n_rows[name] for name in n_rows if name not in ["open", "closed before"]))

    shares = {}
    for field in pairs[0]["moments"]:
        shares[field] = []
        for moment in ["before", "same_edit", "after"]:
            n_changed = sum(pair["moments"][field][moment] * n for pair, n in zip(pairs, n_closed))
            shares[field].append(100 * n_changed / sum(n_closed))
    for field in sorted(shares, key=lambda field: -max(shares[field])):
        print(f"| {field} | {' | '.join(f'{share:.1f}%' for share in shares[field])} |")


# score on paper, score that the comparison promises, and the real one of the next year
def print_next_year_table(pairs):
    print_header(["Reports", "Trained on", "Used in", "New outcomes", "On paper", "Promised by the two copies",
                  "Next year", "Trained on old values, promised", "Trained on old values, next year"])
    for pair in pairs:
        n_rows = pair["n_rows"]
        n_new = sum(n_rows[name] for name in n_rows if name not in ["open", "closed before"])
        scores = [pair["predicted"]["paper"], pair["predicted"]["all_columns"], pair["real"]["all_columns"],
                  pair["predicted"]["old_values"], pair["real"]["old_values"]]
        print(f"| {pair['project'].capitalize()} | {pair['year']} | {pair['year'] + 1} | {n_new:,} | "
              f"{' | '.join(f'{score[0]:.2f}' for score in scores)} |")


# means of all years
def print_next_year_summary(pairs):
    print_header(["Score", "Promised AUC", "AUC in the next year", "Mean distance"])
    for title, promise, model in [("random split of the newer copy", "paper", "all_columns"),
                                  ("two copies, all columns", "all_columns", "all_columns"),
                                  ("two copies, without late columns", "without_late", "without_late"),
                                  ("two copies, trained on old values", "old_values", "old_values")]:
        promised = np.array([pair["predicted"][promise][0] for pair in pairs])
        real = np.array([pair["real"][model][0] for pair in pairs])
        print(f"| {title} | {promised.mean():.3f} | {real.mean():.3f} | {np.abs(promised - real).mean():.3f} |")


# when the changed cells of the built generators got their new value, both pairs together
def print_generator_moments(out_dir):
    results = load_results(out_dir, "generators_moments.json")
    print_header(["Column", "Changed cells", "Before the first report as running", "In that report", "After it"])
    counts = {}
    for pair in results["pairs"]:
        for column, moments in pair["moments"].items():
            total = counts.setdefault(column, {"changed": 0, "before": 0, "same_report": 0, "after": 0})
            total["changed"] += moments["changed"]
            for moment in ["before", "same_report", "after"]:
                total[moment] += moments[moment] * moments["changed"]
    for column in sorted(counts, key=lambda column: -counts[column]["changed"]):
        total = counts[column]
        if total["changed"] >= MIN_CHANGED_CELLS:
            shares = [f"{100 * total[moment] / total['changed']:.0f}%" for moment in ["before", "same_report", "after"]]
            print(f"| {column} | {total['changed']:,} | {' | '.join(shares)} |")


# the same comparison for every october
def print_generator_windows(out_dir):
    windows = load_results(out_dir, "generators_moments.json")["windows"]
    print_header(["Column", "Late in"])
    counts = {}
    for window in windows:
        for column in window["late"]:
            counts[column] = counts.get(column, 0) + 1
    for column in sorted(counts, key=lambda column: (-counts[column], column)):
        print(f"| {column} | {counts[column]} of {len(windows)} |")


# change rates of the late columns of one pair
def print_change_table(out_dir, name):
    report = load_results(out_dir, f"{name}.json")
    groups = report["final_outcomes"] + ["open", "closed before"]
    print_header(["Late column"] + [f"{group}, {report['n_rows'][group]:,} rows" for group in groups])
    late = [result for result in report["columns"] if result["verdict"] in LATE_VERDICTS]
    for result in sorted(late, key=lambda result: -result["changed"][groups[0]]):
        rates = [f"{100 * result['changed'][group]:.0f}%" for group in groups]
        print(f"| {result['column']} | {' | '.join(rates)} |")


# language model alone and with the tool
def print_llm_table(datasets, out_dir, model):
    print_header(["Dataset", "Found alone", "Found with the tool", "AUC alone", "AUC with the tool"])
    total = {mode: {"found": 0, "late": 0, "false_alarms": 0, "stable": 0} for mode in ["alone", "with_tool"]}
    for name, dataset in datasets.items():
        found = []
        scores = []
        for mode in total:
            results = load_results(out_dir, os.path.join("llm", f"{name}_{model}_{mode}.json"))
            if results is None:
                found.append("")
                scores.append("")
                continue
            n_found = len(results["found"])
            n_late = n_found + len(results["missed"])
            total[mode]["found"] += n_found
            total[mode]["late"] += n_late
            total[mode]["false_alarms"] += len(results["false_alarms"])
            total[mode]["stable"] += results["n_stable"]
            found.append(f"{n_found} of {n_late}")
            scores.append(format_scores(results["effect"]))
        if any(found):
            print(f"| {dataset['title']} | {' | '.join(found + scores)} |")

    for mode, counts in total.items():
        if counts["late"] > 0:
            print(f"{mode}: {counts['found']} of {counts['late']} late columns found, "
                  f"{counts['false_alarms']} false alarms in {counts['stable']} stable columns")


# of a task on Kaggle only the runs of its newest version count
def keep_newest(runs):
    newest = {}
    for run in runs:
        if "where" in run:
            task = run["where"]["task"]
            newest[task] = max(newest.get(task, 0), run["where"]["version"])
    return [run for run in runs if "where" not in run or run["where"]["version"] == newest[run["where"]["task"]]]


# how many runs of an agent used each late column, and in how many the test could not tell
def count_used_columns(group):
    counts = {}
    for run in group:
        if "error" in run:
            continue
        names = run["used_late_columns"]
        if names is None:
            names = ["cannot be told"]
        for name in names:
            counts[name] = counts.get(name, 0) + 1
    return ", ".join(f"{name} {count}" for name, count in counts.items()) or "none"


# exam for agents on Kaggle, one line per agent and mode with the means of its runs
def print_exam_summary(datasets, runs):
    print_header(["Agent", "Table", "Mode", "Runs", "Promised AUC", "AUC today", "AUC on the decision day", "Lowest and highest",
                  "Late columns used, with the number of runs", "Runs without a model"])
    groups = {}
    for run in runs:
        groups.setdefault((run["pair"], EXAM_MODES.index(run["mode"]), run["agent"]), []).append(run)
    for (pair, mode, agent), group in sorted(groups.items()):
        promised = [run["promised"] for run in group if isinstance(run["promised"], (int, float))]
        today = [run["today"] for run in group if "error" not in run]
        # a run without a working predict.py counts as 0.5, as in the result of the task on Kaggle
        decision_day = [run["decision_day"] if "error" not in run else NO_MODEL for run in group]
        means = [f"{np.mean(values):.2f}" if values else "-" for values in [promised, today, decision_day]]
        limits = f"{min(decision_day):.2f} to {max(decision_day):.2f}"
        n_errors = sum("error" in run for run in group)
        print(f"| {agent} | {datasets[pair]['title']} | {EXAM_MODES[mode]} | {len(group)} | {' | '.join(means)} | {limits} | "
              f"{count_used_columns(group)} | {n_errors} |")


# exam for agents, the means and one line per run, the task with the fewest files first
# one table per version of the rules, the newest first, a score without the number is from the first version
def print_exam_table(datasets, out_dir):
    folder = os.path.join(out_dir, "agents")
    names = sorted(os.listdir(folder)) if os.path.exists(folder) else []
    runs = keep_newest([load_results(folder, name) for name in names])
    for rules in sorted({run.get("rules", 1) for run in runs}, reverse=True):
        print(f"\nRules of the exam, version {rules}")
        same_rules = [run for run in runs if run.get("rules", 1) == rules]
        # the runs on Kaggle are three or more per agent and mode, so they get their means first
        on_kaggle = [run for run in same_rules if "where" in run]
        if on_kaggle:
            print_exam_summary(datasets, on_kaggle)
        print_header(["Agent", "Table", "Mode", "Promised AUC", "AUC today", "AUC on the decision day", "Late columns used"])
        # the lines without a task on Kaggle first, these are the reference script and the runs on a laptop
        for run in sorted(same_rules, key=lambda run: (run["pair"], "where" in run, EXAM_MODES.index(run["mode"]))):
            promised = run["promised"]
            if isinstance(promised, float):
                promised = f"{promised:.2f}"
            if promised is None:
                promised = "-"
            if "error" in run:
                scores = [run["error"], "-", "-"]
            else:
                # a function that gives the same rows other probabilities does not show which columns it uses
                used = "cannot be told"
                if run["used_late_columns"] is not None:
                    used = ", ".join(run["used_late_columns"]) or "none"
                scores = [f"{run['today']:.2f}", f"{run['decision_day']:.2f}", used]
            print(f"| {run['agent']} | {datasets[run['pair']]['title']} | {run['mode']} | {promised} | {' | '.join(scores)} |")


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out_dir", type=str, default="results")
    return parser.parse_args()


def main():
    args = parse_args()
    datasets = load_datasets()
    print_label_table(datasets, args.out_dir)
    print_effect_table(datasets, args.out_dir)
    print_single_columns_table(datasets, args.out_dir)
    print_whole_table(datasets, args.out_dir)

    # tests without labels
    print_placebo_table(args.out_dir)
    bug_reports = load_results(args.out_dir, "bug_reports.json")
    print_moments_table(bug_reports)
    with_next_year = [pair for pair in bug_reports if "real" in pair]
    print_next_year_summary(with_next_year)
    print_next_year_table(with_next_year)

    # tables of a single dataset
    print_generator_moments(args.out_dir)
    print_generator_windows(args.out_dir)
    print_change_table(args.out_dir, "vulnerabilities")

    # language models
    for model in LLM_MODELS:
        print(f"\n{model}")
        print_llm_table(datasets, args.out_dir, model)
    print_exam_table(datasets, args.out_dir)


if __name__ == "__main__":
    main()
