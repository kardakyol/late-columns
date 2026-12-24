# python side of the page, called by worker.js

import json

import duckdb

from late_columns.compare import compare_files
from late_columns.files import get_columns, load_table, quote_column
from late_columns.report import get_late_columns
from late_columns.training_table import save_training_table

MAX_OUTCOMES = 30   # columns with more values are not offered as outcome

last = {}   # last comparison, used by the model and the training table


# shared columns with their values, possible keys are marked
def inspect_files(old_path, new_path):
    con = duckdb.connect()
    load_table(con, old_path, "old_file")
    load_table(con, new_path, "new_file")
    old_columns = {column.lower(): column for column in get_columns(con, "old_file")}

    columns = []
    for column in get_columns(con, "new_file"):
        if column.lower() not in old_columns:
            continue

        # a key has no value twice
        is_key = True
        for table, name in [("old_file", old_columns[column.lower()]), ("new_file", column)]:
            query = f"select count(*), count(distinct {quote_column(name)}) from {table}"
            n_rows, n_values = con.execute(query).fetchone()
            is_key = is_key and n_rows == n_values

        values = []
        if n_values <= MAX_OUTCOMES:
            name = quote_column(column)
            query = f"select {name}, count(*) from new_file where {name} is not null group by 1 order by 2 desc, 1"
            values = [[value, count] for value, count in con.execute(query).fetchall()]
        columns.append({"name": column, "is_key": is_key, "values": values})
    con.close()
    return json.dumps(columns)


def run_comparison(old_path, new_path, key, outcome, good, bad):
    if "copies" in last:
        last["copies"]["con"].close()
    report, copies = compare_files(old_path, new_path, key, outcome, final=good + bad)
    last.update(report=report, copies=copies, outcome=outcome, good=good, bad=bad)
    return json.dumps(report, default=str)


def run_model():
    from late_columns.effect import measure_effect   # scikit-learn is loaded later than the page
    late = get_late_columns(last["report"])
    return json.dumps(measure_effect(last["copies"], late, last["good"], last["bad"]))


def save_table(path):
    return save_training_table(last["copies"], last["outcome"], path)
