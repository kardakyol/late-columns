# bug reports of Eclipse and Mozilla, every change of every field is known with its time
# so what late-columns says about a year can be compared with what really happened in the next one
# python -m experiments.bug_reports

import argparse
import calendar
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from experiments.common import load_json, save_json
from experiments.download import download_file
from late_columns.compare import compare_files
from late_columns.effect import (
    N_REPEATS,
    compute_auc,
    encode_features,
    evaluate_new_values,
    evaluate_old_values,
    fit_model,
    load_features,
    load_rows,
)
from late_columns.report import get_late_columns

# Lamkanfi, Perez, Demeyer, The Eclipse and Mozilla Defect Tracking Dataset, MSR 2013
URL = ("https://raw.githubusercontent.com/ansymo/msr2013-bug_dataset/f5084232f88b1b92d60c8492be5f0737fac320f7"
       "/data/v02/{project}/{field}.json")
FIELDS = ["assigned_to", "bug_status", "cc", "component", "op_sys", "priority", "product", "resolution", "severity",
          "short_desc", "version"]

# copies of 1 January, the first and the last year with enough reports
YEARS = {"eclipse": (2002, 2011), "mozilla": (2000, 2013)}
GOOD = ["FIXED"]   # every other resolution closes the report without a fix


# field -> report -> list of changes, reports has the person who opened it
def load_histories(project, data_dir):
    histories = {}
    for field in FIELDS + ["reports"]:
        path = os.path.join(data_dir, "bug_reports", project, f"{field}.json")
        download_file(URL.format(project=project, field=field), path)
        histories[field] = next(iter(load_json(path).values()))
    return histories


def get_moment(year):
    return calendar.timegm((year, 1, 1, 0, 0, 0))


# last value before a moment
def get_value(changes, moment):
    value = None
    for change in changes:
        if change["when"] < moment:
            value = change["what"]
    return value or None


# only the people that were added to the cc list are recorded, so they are counted
def count_people(changes, moment):
    return len([change for change in changes if change["when"] < moment and change["what"]])


# the table as it was on one day
# the opening date is left out, a model of last year has never seen the dates of this year
def build_copy(histories, moment):
    rows = []
    for number, report in histories["reports"].items():
        if report["opening"] >= moment:
            continue
        row = {"id": number, "reporter": f"person {report['reporter']}"}
        for field in FIELDS:
            row[field] = get_value(histories[field][number], moment)
        row["cc"] = count_people(histories["cc"][number], moment)
        if row["version"]:
            row["version"] = f"version {row['version']}"   # text in every copy
        rows.append(row)
    return pd.DataFrame(rows)


def write_copies(histories, project, data_dir):
    paths = {}
    first, last = YEARS[project]
    for year in range(first, last + 1):
        paths[year] = os.path.join(data_dir, "bug_reports", f"{project}_{year}.parquet")
        if not os.path.exists(paths[year]):
            build_copy(histories, get_moment(year)).to_parquet(paths[year], index=False)
    return paths


# reports that were open on 1 January of this year and closed one year later
def compare_years(paths, year):
    old, new = pd.read_parquet(paths[year]), pd.read_parquet(paths[year + 1])
    was_open = old.loc[old["resolution"].isna(), "id"]
    outcomes = sorted(new.loc[new["id"].isin(was_open), "resolution"].dropna().unique())
    bad = [outcome for outcome in outcomes if outcome not in GOOD]
    report, copies = compare_files(paths[year], paths[year + 1], ["id"], "resolution", final=GOOD + bad)

    # the status says that the report is closed, nobody trains on it
    copies["columns"] = [column for column in copies["columns"] if column != "bug_status"]
    return report, copies, bad


# when did the fields of the closed reports change?
# before the last resolution, in the same edit, or after it
def measure_moments(histories, copies, year):
    query = "select old_file.id from new_outcomes join old_file on old_file.row_in_file = new_outcomes.old_row"
    numbers = [row[0] for row in copies["con"].execute(query).fetchall()]
    start, end = get_moment(year), get_moment(year + 1)

    counts = {field: {"before": 0, "same_edit": 0, "after": 0} for field in FIELDS if field != "resolution"}
    for number in numbers:
        closed = max(change["when"] for change in histories["resolution"][number]
                     if change["when"] < end and change["what"])
        for field in counts:
            get_state = count_people if field == "cc" else get_value
            changes = histories[field][number]
            states = [get_state(changes, moment) for moment in [start, closed, closed + 1, end]]
            counts[field]["before"] += states[0] != states[1]
            counts[field]["same_edit"] += states[1] != states[2]
            counts[field]["after"] += states[2] != states[3]
    return {field: {moment: round(count / len(numbers), 4) for moment, count in shares.items()}
            for field, shares in counts.items()}


# what the comparison of two copies promises for the next year
def predict_scores(copies, late, bad):
    features = load_features(copies, GOOD, bad)
    all_columns = evaluate_new_values(features)
    without_late = evaluate_new_values(features, late)
    return {
        "paper": all_columns["test_new"],
        "all_columns": all_columns["test_old"],
        "without_late": without_late["test_old"],
        "old_values": evaluate_old_values(features),
    }


# train on the reports of one year, test on the reports of the next one
def train_and_test(train_rows, train_is_bad, test_rows, test_is_bad, kinds, columns):
    train, test, is_category = encode_features(train_rows[columns], test_rows[columns], kinds)
    predictions = np.zeros(len(test))
    for seed in range(N_REPEATS):
        model = fit_model(train, train_is_bad, is_category, seed)
        predictions += model.predict_proba(test)[:, 1] / N_REPEATS
    return compute_auc(test_is_bad, predictions)


# what the same models really do with the reports that are open on the day of the new copy
def measure_scores(copies, late, bad, next_copies, next_bad):
    old_rows, new_rows, is_bad = load_rows(copies, GOOD, bad)
    next_rows, _, next_is_bad = load_rows(next_copies, GOOD, next_bad)
    columns = copies["columns"]
    without_late = [column for column in columns if column not in late]
    return {
        "all_columns": train_and_test(new_rows, is_bad, next_rows, next_is_bad, copies["kinds"], columns),
        "without_late": train_and_test(new_rows, is_bad, next_rows, next_is_bad, copies["kinds"], without_late),
        "old_values": train_and_test(old_rows, is_bad, next_rows, next_is_bad, copies["kinds"], columns),
    }


def run_project(project, data_dir):
    histories = load_histories(project, data_dir)
    paths = write_copies(histories, project, data_dir)
    first, last = YEARS[project]

    results = []
    compared = {year: compare_years(paths, year) for year in range(first, last)}
    for year, (report, copies, bad) in compared.items():
        late = get_late_columns(report)
        result = {
            "project": project,
            "year": year,
            "n_rows": report["n_rows"],
            "verdicts": {row["column"]: row["verdict"] for row in report["columns"]},
            "moments": measure_moments(histories, copies, year),
            "predicted": predict_scores(copies, late, bad),
        }
        if year + 1 in compared:
            _, next_copies, next_bad = compared[year + 1]
            result["real"] = measure_scores(copies, late, bad, next_copies, next_bad)
            print(f"{project} {year}: paper {result['predicted']['paper'][0]:.3f}, "
                  f"predicted {result['predicted']['all_columns'][0]:.3f}, "
                  f"next year {result['real']['all_columns'][0]:.3f}, late: {', '.join(late)}", flush=True)
        results.append(result)
    return results


# score on paper, promised score and real score of every year
def plot_years(results, save_path):
    results = [result for result in results if "real" in result]
    projects = list(YEARS)
    n_years = [len([result for result in results if result["project"] == project]) for project in projects]

    fig, axes = plt.subplots(1, 2, figsize=(8, 4), sharey=True, width_ratios=n_years, layout="constrained")
    for ax, project in zip(axes, projects):
        rows = [result for result in results if result["project"] == project]
        years = [result["year"] + 1 for result in rows]   # year in which the model is used
        paper = [result["predicted"]["paper"][0] for result in rows]
        promised = [result["predicted"]["all_columns"][0] for result in rows]
        real = [result["real"]["all_columns"][0] for result in rows]
        ax.scatter(years, paper, s=45, color="#f47230", edgecolor="white", linewidth=1.5, zorder=3,
                   label="random split of the newer copy")
        ax.scatter(years, promised, s=45, color="#257de0", edgecolor="white", linewidth=1.5, zorder=3,
                   label="late-columns, two copies")
        ax.hlines(real, np.array(years) - 0.3, np.array(years) + 0.3, color="#191919", linewidth=2, zorder=2,
                  label="same model in the next year")

        ax.set_title(f"{project.capitalize()} bug reports", loc="left", fontsize=11, color="#191919")
        ax.set_xlim(years[0] - 0.6, years[-1] + 0.6)
        ax.set_xticks(years, [f"{year}" if i % 2 == 0 else "" for i, year in enumerate(years)])
        ax.set_ylim(0.5, 1)
        ax.set_yticks([0.5, 0.6, 0.7, 0.8, 0.9, 1])
        ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors="#666666", length=0)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#cccccc")
    axes[0].set_ylabel("AUC", color="#666666")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper left", ncols=3, frameon=False, fontsize=9, labelcolor="#666666")

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    fig.savefig(save_path, dpi=150)
    plt.close(fig)


# mean distance between the promised and the real AUC
def print_summary(results):
    results = [result for result in results if "real" in result]
    for promise, model in [("paper", "all_columns"), ("all_columns", "all_columns"),
                           ("without_late", "without_late"), ("old_values", "old_values")]:
        promised = np.array([result["predicted"][promise][0] for result in results])
        real = np.array([result["real"][model][0] for result in results])
        print(f"{promise:<14} promised {promised.mean():.3f}  real {real.mean():.3f}  "
              f"mean distance {np.abs(promised - real).mean():.3f}  ({len(results)} years)")


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results")
    parser.add_argument("--fig_dir", type=str, default="images")
    parser.add_argument("--saved_results", action="store_true", help="only the figure and the summary, from --out_dir")
    return parser.parse_args()


def main():
    args = parse_args()
    results_path = os.path.join(args.out_dir, "bug_reports.json")
    if args.saved_results:
        results = load_json(results_path)
    else:
        results = []
        for project in YEARS:
            results += run_project(project, args.data_dir)
        save_json(results, results_path)
    print_summary(results)
    plot_years(results, os.path.join(args.fig_dir, "next_year.png"))


if __name__ == "__main__":
    main()
