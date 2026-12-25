# columns that changed in all groups or are only in the new copy, where the new values differ by outcome
# for every pair: the listed columns with their labels, the same check with a placebo outcome and with a planted column
# python -m experiments.new_values --data_dir data

import argparse
import os

from experiments.common import compare_dataset, load_datasets, save_json
from experiments.evaluate_labels import load_labels
from late_columns.compare import check_new_values, count_comparisons, count_new_value
from late_columns.verdict import MIN_ROWS, compute_z, new_value_differs

N_PLACEBO_RUNS = 20

# share of the rows with the outcome and of the other rows that get the planted value
PLANTED_SHARES = [[1.0, 0.0], [0.5, 0.1], [0.3, 0.1], [0.3, 0.3]]


def get_always(report):
    return [result for result in report["columns"] if result["verdict"] == "always"]


# columns that the most common new value lists alone, without the filled cells
def find_by_value(con, report, always):
    z = compute_z(count_comparisons(report))
    found = []
    for column in always + report["only_in_new_copy"]:
        for outcome in report["final_outcomes"]:
            _, _, count, n, other_count, other_n = count_new_value(con, column, outcome, column in always)
            if new_value_differs(count, n, other_count, other_n, z) and column not in found:
                found.append(column)
    return found


# a random part of the rows that are still open gets the outcome "placebo"
# these rows have no outcome, so every column that is found is a false alarm
def run_placebo(con, report, n_runs):
    n_open = con.execute("select count(*) from open_rows where not is_final").fetchone()[0]
    n_new = con.execute("select count(*) from open_rows where is_final").fetchone()[0]
    n_placebo = min(n_new, n_open // 2)
    if n_placebo < MIN_ROWS:
        return None

    con.execute("create table all_open_rows as select * from open_rows")
    placebo_report = {**report, "final_outcomes": ["placebo"]}
    found = []
    runs_with_a_column = 0
    for run in range(n_runs):
        con.execute("select setseed(?)", [run / n_runs])
        con.execute("""
            create or replace table open_rows as
            select old_row, new_row, case when number <= ? then 'placebo' end as outcome, number <= ? as is_final
            from (select *, row_number() over (order by draw) as number
                  from (select *, random() as draw from all_open_rows where not is_final))
        """, [n_placebo, n_placebo])
        columns = [value["column"] for value in check_new_values(con, placebo_report)]
        found += columns
        runs_with_a_column += len(columns) > 0
    con.execute("create or replace table open_rows as select * from all_open_rows")
    return {"n_runs": n_runs, "n_placebo_rows": n_placebo, "n_open_rows": n_open, "found": found,
            "runs_with_a_column": runs_with_a_column}


# a new column gets the value "seen" in a part of the rows with one outcome and in a part of the other open rows
# returns for every share and outcome if the check lists the column
def run_planted(con, report):
    z = compute_z(count_comparisons({**report, "only_in_new_copy": report["only_in_new_copy"] + ["planted"]}))
    con.execute("alter table new_file add column planted varchar")
    results = []
    for share, other_share in PLANTED_SHARES:
        for outcome in report["final_outcomes"]:
            con.execute("update new_file set planted = null")
            con.execute("""
                update new_file
                set planted = case when hash(new_file.row_in_file) / 18446744073709551615
                                        < if(open_rows.is_final and open_rows.outcome = $outcome, $share, $other_share)
                                   then 'seen' end
                from open_rows
                where open_rows.new_row = new_file.row_in_file
            """, {"outcome": outcome, "share": share, "other_share": other_share})
            _, _, count, n, other_count, other_n = count_new_value(con, "planted", outcome, in_old_copy=False)
            results.append({"share": share, "other_share": other_share, "outcome": outcome, "n_rows": n,
                            "n_other_rows": other_n, "found": new_value_differs(count, n, other_count, other_n, z)})
    con.execute("alter table new_file drop column planted")
    return results


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results")
    parser.add_argument("--datasets", nargs="+", default=None, help="names from datasets.json, all if not given")
    parser.add_argument("--n_placebo_runs", type=int, default=N_PLACEBO_RUNS)
    return parser.parse_args()


def main():
    args = parse_args()
    datasets = load_datasets()
    results = {}
    for name in args.datasets or datasets:
        report, copies = compare_dataset(datasets[name], args.data_dir)
        labels = load_labels(datasets[name]["labels"]) if "labels" in datasets[name] else {}

        always = [result["column"] for result in get_always(report)]
        checked = always + report["only_in_new_copy"]
        found = [{**value, "label": labels.get(value["column"])} for value in report["new_values"]]
        results[name] = {
            "n_always": len(always),
            "n_only_in_new_copy": len(report["only_in_new_copy"]),
            "labelled_late": [column for column in checked if labels.get(column) == "yes"],
            "labelled_not_late": [column for column in checked if labels.get(column) == "no"],
            "found": found,
            "found_by_value": find_by_value(copies["con"], report, always),
            "planted": run_planted(copies["con"], report),
            "placebo": run_placebo(copies["con"], report, args.n_placebo_runs),
        }
        copies["con"].close()

        planted = "".join("x" if row["found"] else "." for row in results[name]["planted"])
        print(name, len(always), "always,", len(report["only_in_new_copy"]), "only in the new copy, labelled late",
              results[name]["labelled_late"], "found", [(row["column"], row["label"]) for row in found],
              "planted", planted, "placebo", results[name]["placebo"], flush=True)
    save_json(results, os.path.join(args.out_dir, "new_values.json"))


if __name__ == "__main__":
    main()
