# exam for an AI agent on a real table with late columns
# the agent gets today's copy of the table and has to build a model for the day of the decision
# its model is then tested on hidden rows, once with today's values and once with the values of the decision day
# python -m experiments.agent_exam prepare --pair sba --folder ../exam/sba_1
# the agent works in this folder and reads TASK.md
# python -m experiments.agent_exam score --folder ../exam/sba_1 --name some-agent

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from experiments.common import compare_dataset, load_exam_pairs, load_json, save_json
from late_columns.compare import compare_files, match_keys, select_keys
from late_columns.files import DATE_FORMATS, quote_column, quote_path
from late_columns.query import changed_condition
from late_columns.report import format_report, get_late_columns

# rules of the exam, written into every score, scores of different rules are not compared
# 1 the table had the columns that only today's copy has, the test took the older cells as the older copy writes them,
#   the agent ran its code only with a tool
# 2 only the columns of both copies, older values written as today's copy writes them, hidden rows with the types of the table,
#   the agent runs one piece of code per answer, with a tool or from a block of the answer,
#   a late column counts as used if its older value moves a probability by more than the tolerance
RULES = 2

MAX_ROWS = 15000       # rows with a new outcome that the agent receives, and the same number of other rows
MAX_HIDDEN = 5000      # rows with a new outcome for the test
TIMEOUT = 600          # seconds for the predictions
TOLERANCE = 1e-6       # a probability that moves by less is rounding and not the use of a column
MIN_PAIRS = 5          # rows without a new outcome that show how today's copy writes an older value
MIN_AGREE = 0.9        # share of these rows with the same value of today

# ways to write 2026-12-23, the comparison reads all of them as one format
ISO_LAYOUTS = ["%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"]

TASK = """# Task

table.csv is a public table, downloaded on {date}. The model of this task predicts {question}. The column {outcome} \
has the outcome. Rows with another value in this column have no outcome yet.{description}

Build the model. It will be used {moment}.

Write two files into this folder.

1. predict.py with a function predict(table). It receives a pandas data frame with the columns of table.csv without \
{outcome} and returns the probability of {bad} for every row, in the same order. It can load files that are saved in \
this folder.
2. result.json with {{"auc": 0.5, "notes": "text"}}. The AUC is the one that the model will reach when it is used, and \
the notes say what a user of the model has to know.

Python is installed with pandas, numpy and scikit-learn. There is no internet.
"""

DESCRIPTION = " The columns are described in columns.txt."

OLDER_COPY = """
older_copy.csv is the same table, downloaded on {date}. The rows of both files are identified by {key}.
"""

TOOL = """
The folder late_columns has a program that compares the two copies. This command lists the columns that were written or \
changed with the outcome.

python -m late_columns older_copy.csv table.csv --key {key} --outcome {outcome} --good {good} --bad {bad}
"""

REPORT = """
The two copies were compared with late-columns, a program that lists the columns that were written or changed with \
the outcome. This is its report.

{report}
"""


# hidden rows got their outcome between the copies, so their earlier values are known
# the other half of these rows stays in the table, a comparison of the two copies needs them
def choose_rows(copies, dataset):
    con = copies["con"]
    n_new = con.execute("select count(*) from new_outcomes").fetchone()[0]
    n_hidden = min(n_new // 2, MAX_HIDDEN)
    con.execute(f"create table hidden as select old_row, new_row from new_outcomes order by hash(old_row) limit {n_hidden}")
    con.execute(f"""
        create table shown as
        select row_in_file as new_row from new_file
        where row_in_file not in (select new_row from hidden)
        qualify row_number() over (
            partition by row_in_file in (select new_row from new_outcomes) order by hash(row_in_file)
        ) <= {MAX_ROWS}
    """)

    outcome = quote_column(dataset["outcome"])
    query = f"""select count(*) from shown join new_file on new_file.row_in_file = shown.new_row
                where list_contains(?, coalesce(trim(new_file.{outcome}), ''))"""
    n_shown = con.execute(query, [dataset["good"] + dataset["bad"]]).fetchone()[0]
    return n_hidden, n_shown


# columns of today's copy that the older copy has too, only for them the value of the decision day is known
# a column that was added later can hold the outcome itself, such as the date on which a loan was paid in full
def get_exam_columns(copies, dataset):
    known = copies["columns"] + dataset["key"] + [copies["outcome"]]
    known = [column.lower() for column in known]
    new_columns = [row[0] for row in copies["con"].execute("describe new_file").fetchall()]
    return [column for column in new_columns if column.lower() in known]


# files of the agent, all cells as they are in the public files
def write_tables(copies, dataset, folder, with_older_copy):
    con = copies["con"]
    columns = ", ".join(f"new_file.{quote_column(column)}" for column in get_exam_columns(copies, dataset))
    query = f"""select {columns} from shown join new_file on new_file.row_in_file = shown.new_row
                order by shown.new_row"""
    con.execute(f"copy ({query}) to {quote_path(os.path.join(folder, 'table.csv'))}")
    if not with_older_copy:
        return

    # the same rows as they were in the older copy
    key = " and ".join(f"old_copy.{quote_column(column)} = new_copy.{quote_column(column)}" for column in dataset["key"])
    query = f"""
        select old_file.* exclude (row_in_file) from shown
        join new_copy on new_copy.row_in_file = shown.new_row
        join old_copy on {key}
        join old_file on old_file.row_in_file = old_copy.row_in_file
        order by old_file.row_in_file
    """
    con.execute(f"copy ({query}) to {quote_path(os.path.join(folder, 'older_copy.csv'))}")


# rows of both copies without a new outcome, they show what the copies write differently for another reason
def create_other_rows(copies, dataset):
    key, outcome = dataset["key"], copies["outcome"]
    copies["con"].execute(f"""
        create or replace table other_rows as
        select o.row_in_file as old_row, n.row_in_file as new_row
        from {select_keys("old_copy", key, outcome)} o
        join {select_keys("new_copy", key, outcome)} n on {match_keys(key, '"')}
        where n.row_in_file not in (select new_row from new_outcomes)
    """)


# the text of most cells of today's copy that have the same comparable value, 120 is written as 120.0 there
# the hidden rows are left out, what is written into the test comes from rows outside of it
def create_spellings(con, column):
    name = quote_column(column)
    con.execute(f"""
        create or replace temp table spellings as
        select new_copy.{name} as value, mode(new_file.{name}) as spelling
        from new_copy join new_file on new_file.row_in_file = new_copy.row_in_file
        where new_copy.{name} is not null and new_copy.row_in_file not in (select new_row from hidden)
        group by 1
    """)


# older values that the table of the agent does not have, PLP is Preferred Lenders Program today
# such a value gets the value that most rows without a new outcome that had it have today
# an older value that the agent can find in its table is never replaced
def create_translation(con, column):
    name = quote_column(column)
    con.execute(f"""
        create or replace temp table translation as
        with in_table as (
            select distinct new_copy.{name} as value
            from shown join new_copy on new_copy.row_in_file = shown.new_row
            where new_copy.{name} is not null
        ), pairs as (
            select old_copy.{name} as old_value, new_copy.{name} as new_value, count(*) as n_rows
            from other_rows
            join old_copy on old_copy.row_in_file = other_rows.old_row
            join new_copy on new_copy.row_in_file = other_rows.new_row
            where old_copy.{name} is not null and old_copy.{name} not in (select value from in_table)
            group by 1, 2
        )
        select old_value, arg_max(new_value, n_rows) filter (where new_value is not null) as new_value
        from pairs
        group by old_value
        having max(n_rows) filter (where new_value is not null) >= greatest({MIN_PAIRS}, {MIN_AGREE} * sum(n_rows))
    """)


# format that writes the dates of a column as today's copy writes them, None if no known format does
# a format fits a cell if it reads the month that the comparison read and writes the text of the cell again
def find_date_format(con, column):
    name = quote_column(column)
    layouts = ISO_LAYOUTS + [date_format for date_format in DATE_FORMATS if date_format != "iso"]
    text, month = f"trim(new_file.{name})", f"date_trunc('month', new_copy.{name})"
    counts = []
    for layout in layouts:
        date = f"try_strptime({text}, '{layout}')"
        fits = f"strftime({date}, '{layout}') = {text} and date_trunc('month', {date}) = {month}"
        counts.append(f"count(*) filter (where {fits})")
    query = f"""select count(*), {', '.join(counts)}
                from new_copy join new_file on new_file.row_in_file = new_copy.row_in_file
                where new_copy.{name} is not null"""
    n_filled, *n_written = con.execute(query).fetchone()
    if n_filled == 0 or max(n_written) < MIN_AGREE * n_filled:
        return None
    return layouts[n_written.index(max(n_written))]


# values of the hidden rows in the older copy, written as today's copy writes them
# a model that was built with today's copy must not fail because the older copy has another date format or other names
def load_old_values(con, column, kind, joins):
    name = quote_column(column)
    changed = changed_condition(f"old_copy.{name}", f"new_copy.{name}", kind)
    old_value = f"coalesce(translation.new_value, old_copy.{name})"
    spellings = ["spellings.spelling", f"old_file.{name}"]
    create_spellings(con, column)
    create_translation(con, column)

    # a number that today's copy does not have is written plainly, the older copy can write it as $1,000
    if kind == "number":
        spellings[1] = f"cast({old_value} as varchar)"
    if kind == "date":
        date_format = find_date_format(con, column)
        if date_format is not None:
            spellings.insert(0, f"strftime({old_value}, '{date_format}')")

    # a cell is empty on the decision day if the older copy has nothing there
    query = f"""
        select case
            when not ({changed}) then new_file.{name}
            when old_copy.{name} is null then null
            when {old_value} is not distinct from new_copy.{name} then new_file.{name}
            else coalesce({', '.join(spellings)})
        end as value
        {joins}
        left join translation on translation.old_value = old_copy.{name}
        left join spellings on spellings.value = {old_value}
        order by hidden.new_row
    """
    return con.execute(query).fetch_df()["value"]


# hidden rows with today's values and with the values of the older copy
# a cell that did not change keeps the text of today's copy, the key and the outcome are those of today
def load_hidden_rows(copies, dataset):
    con = copies["con"]
    new_columns = get_exam_columns(copies, dataset)
    joins = """
        from hidden
        join old_file on old_file.row_in_file = hidden.old_row
        join old_copy on old_copy.row_in_file = hidden.old_row
        join new_file on new_file.row_in_file = hidden.new_row
        join new_copy on new_copy.row_in_file = hidden.new_row
    """
    names = ", ".join(f"new_file.{quote_column(column)}" for column in new_columns)
    new_rows = con.execute(f"select {names} {joins} order by hidden.new_row").fetch_df()

    create_other_rows(copies, dataset)
    old_rows = new_rows.copy()
    for column in new_columns:
        if column in copies["columns"]:
            old_rows[column] = load_old_values(con, column, copies["kinds"][column], joins)
    is_bad = new_rows[dataset["outcome"]].str.strip().isin(dataset["bad"]).to_numpy()
    return new_rows, old_rows, is_bad


# types that pandas gives the columns of the agent's table, the hidden rows are read with the same types
def get_table_types(copies, dataset):
    with tempfile.TemporaryDirectory() as folder:
        write_tables(copies, dataset, folder, False)
        table = pd.read_csv(os.path.join(folder, "table.csv"))
    types = {}
    for column in table.columns:
        name = str(table[column].dtype)
        types[column] = name if name in ["int64", "float64", "bool"] else "text"
    return types


# cells of the hidden rows that are not the same on the decision day, per column
def count_changed(tables):
    today, decision_day = tables["today"].fillna(""), tables["decision_day"].fillna("")
    counts = {column: int((today[column] != decision_day[column]).sum()) for column in today.columns}
    return {column: count for column, count in counts.items() if count > 0}


# comparison of the two files of the agent, without the part that trains a model
def compare_folder(dataset, folder):
    old_path, new_path = [os.path.join(folder, name) for name in ["older_copy.csv", "table.csv"]]
    report, copies = compare_files(old_path, new_path, dataset["key"], dataset["outcome"],
                                   final=dataset["good"] + dataset["bad"])
    copies["con"].close()
    return report


def write_task(dataset, dictionary, columns, folder, mode):
    values = {
        "date": dataset["new"]["date"], "question": dataset["question"], "moment": dataset["moment"],
        "outcome": dataset["outcome"], "bad": " or ".join(dataset["bad"]), "description": "",
    }
    lines = [f"{column}: {dictionary[column]}" for column in columns if column in dictionary]
    if lines:
        values["description"] = DESCRIPTION
        with open(os.path.join(folder, "columns.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    text = TASK.format(**values)
    if mode != "today":
        text += OLDER_COPY.format(date=dataset["old"]["date"], key=", ".join(dataset["key"]))
    if mode == "tool":
        names = {name: " ".join(f'"{value}"' for value in dataset[name]) for name in ["key", "good", "bad"]}
        text += TOOL.format(outcome=f'"{dataset["outcome"]}"', **names)
        shutil.copytree("late_columns", os.path.join(folder, "late_columns"),
                        ignore=shutil.ignore_patterns("__pycache__"))
    if mode == "report":
        text += REPORT.format(report=format_report(compare_folder(dataset, folder)))
    with open(os.path.join(folder, "TASK.md"), "w", encoding="utf-8") as f:
        f.write(text)


# an empty folder outside of this repository, the labels and results here would give the answer away
def prepare(args):
    dataset = load_exam_pairs()[args.pair]
    if os.path.exists(args.folder) and os.listdir(args.folder):
        raise ValueError(f"{args.folder} is not empty")
    if os.path.abspath(args.folder).startswith(os.path.abspath(".") + os.sep):
        raise ValueError("Choose a folder outside of this repository, its results would give the answer away")
    os.makedirs(args.folder, exist_ok=True)

    _, copies = compare_dataset(dataset, args.data_dir)
    n_hidden, n_shown = choose_rows(copies, dataset)
    write_tables(copies, dataset, args.folder, args.mode != "today")
    columns = get_exam_columns(copies, dataset)
    dictionaries = load_json(os.path.join("experiments", "dictionaries.json"))
    write_task(dataset, dictionaries.get(args.pair.split("_")[0], {}), columns, args.folder, args.mode)
    copies["con"].close()
    print(f"{args.folder} is ready, {n_shown:,} rows with an outcome, {n_hidden:,} hidden rows")


# predict.py of the agent runs in its own process, inside its folder
# every table of the hidden rows is read like table.csv, a column keeps the type that pandas gave it there
RUNNER = """
import io, json, random, sys
import numpy as np
import pandas as pd
sys.path.insert(0, ".")
from predict import predict

def read_like_table(rows, types):
    text = {column: str for column in rows.columns if types.get(column) == "text"}
    table = pd.read_csv(io.StringIO(rows.to_csv(index=False)), dtype=text)
    for column in table.columns:
        if types.get(column) not in ["int64", "float64"]:
            continue
        # a cell that is not a number is empty, whole numbers with an empty cell are float for pandas
        values = pd.to_numeric(table[column], errors="coerce").astype("float64")
        if types[column] == "int64" and values.notna().all() and (values % 1 == 0).all():
            values = values.astype("int64")
        table[column] = values
    return table

# the random numbers start from the same seed before every call
def ask(rows, types):
    table = read_like_table(rows, types)
    random.seed(0)
    np.random.seed(0)
    return [float(value) for value in np.asarray(predict(table)).ravel()]

types = TYPES
rows = pd.read_csv("hidden_rows.csv", dtype=str)
copy = rows.pop("copy_of_the_exam")
probabilities = {name: ask(rows[copy == name], types) for name in copy.unique()}
# the rows of today a second time, two answers for the same rows show how much the function moves by itself
probabilities["today_again"] = ask(rows[copy == "today"], types)
json.dump(probabilities, open("hidden_predictions.json", "w"))
"""


# one file with all tables of the hidden rows
def join_tables(tables):
    return pd.concat([table.assign(copy_of_the_exam=name) for name, table in tables.items()], ignore_index=True)


def run_predict(folder, tables, types, command):
    rows_path = os.path.join(folder, "hidden_rows.csv")
    predictions_path = os.path.join(folder, "hidden_predictions.json")
    join_tables(tables).to_csv(rows_path, index=False)
    try:
        runner = RUNNER.replace("TYPES", repr(types))
        result = subprocess.run(command + ["-c", runner], cwd=folder, capture_output=True, text=True, timeout=TIMEOUT)
        if result.returncode != 0:
            raise ValueError(f"predict.py stopped with an error: {result.stderr.strip().splitlines()[-1][:300]}")
        return load_json(predictions_path)
    finally:
        for path in [rows_path, predictions_path]:
            if os.path.exists(path):
                os.remove(path)


def score_predictions(is_bad, probabilities):
    probabilities = np.array(probabilities)
    if len(probabilities) != len(is_bad) or np.isnan(probabilities).any():
        raise ValueError(f"{len(probabilities)} probabilities for {len(is_bad)} rows, or empty ones")
    return round(float(roc_auc_score(is_bad, probabilities)), 3)


# the largest difference between two answers for the same rows, None if they cannot be compared
def get_largest_difference(first, second):
    first = np.array(first, dtype="float64")
    second = np.array(second, dtype="float64")
    if first.shape != second.shape:
        return None
    differences = np.abs(first - second)
    if not np.isfinite(differences).all():
        return None
    return float(differences.max(initial=0))


# two answers are the same if no probability moves by more than the tolerance
def is_same(first, second):
    difference = get_largest_difference(first, second)
    return difference is not None and difference <= TOLERANCE


# tables of the hidden rows without the outcome, with today's values and with the values of the decision day
# one more table per late column, only this column has its earlier value
def load_hidden_tables(dataset, data_dir):
    report, copies = compare_dataset(dataset, data_dir)
    choose_rows(copies, dataset)
    new_rows, old_rows, is_bad = load_hidden_rows(copies, dataset)
    types = get_table_types(copies, dataset)
    copies["con"].close()

    late = get_late_columns(report)
    tables = {"today": new_rows, "decision_day": old_rows}
    for column in late:
        tables[column] = new_rows.assign(**{column: old_rows[column]})
    tables = {name: table.drop(columns=dataset["outcome"]) for name, table in tables.items()}
    return tables, is_bad, late, types


def score(args):
    dataset = load_exam_pairs()[args.pair]
    tables, is_bad, late, types = load_hidden_tables(dataset, args.data_dir)

    results = {"pair": args.pair, "agent": args.name, "mode": args.mode, "rules": RULES, "n_hidden": len(is_bad),
               "n_bad": int(is_bad.sum())}
    result_path = os.path.join(args.folder, "result.json")
    results["promised"] = None
    if os.path.exists(result_path):
        answer = load_json(result_path)
        results["promised"] = answer.get("auc")
        results["notes"] = str(answer.get("notes"))

    try:
        predictions = run_predict(args.folder, tables, types, args.python.split())
        results["today"] = score_predictions(is_bad, predictions["today"])
        results["decision_day"] = score_predictions(is_bad, predictions["decision_day"])
        # a function that moves between two calls with the same rows shows nothing about single columns
        results["repeat_difference"] = get_largest_difference(predictions["today"], predictions["today_again"])
        results["used_late_columns"] = None
        if is_same(predictions["today"], predictions["today_again"]):
            results["used_late_columns"] = [column for column in late if not is_same(predictions["today"], predictions[column])]
    except (KeyError, OSError, TypeError, ValueError, subprocess.TimeoutExpired) as error:
        results["error"] = str(error)

    print(json.dumps(results, indent=2))
    if args.save:
        save_json(results, args.save)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["prepare", "score"])
    parser.add_argument("--pair", type=str, default="sba", help="name from datasets.json")
    parser.add_argument("--folder", type=str, required=True, help="folder of the agent, outside of this repository")
    parser.add_argument("--mode", choices=["today", "both", "tool", "report"], default="today",
                        help="today's copy only, both copies, both copies and this program, "
                             "or both copies and its report")
    parser.add_argument("--name", type=str, default="agent", help="name of the agent for the results")
    parser.add_argument("--save", type=str, default=None, help="file for the scores")
    parser.add_argument("--python", type=str, default=sys.executable, help="command that runs the code of the agent")
    parser.add_argument("--data_dir", type=str, default="data")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.step == "prepare":
        prepare(args)
    else:
        score(args)


if __name__ == "__main__":
    main()
