# comparison of two copies of a table

import duckdb

from late_columns.files import prepare_copies, quote_column
from late_columns.query import build_query, match_keys, unique_rows
from late_columns.verdict import LATE_VERDICTS, build_groups, find_final_outcomes, get_verdict


# query result to dictionaries
def parse_counts(result):
    rows = []
    for old_outcome, new_outcome, n_rows, *counts in result:
        rows.append({
            "old_outcome": old_outcome,
            "new_outcome": new_outcome,
            "n_rows": n_rows,
            "changed": counts[0::2],
            "filled": counts[1::2],
        })
    return rows


# with a wrong name every row would count as open
def check_outcomes(names, side, rows):
    known = sorted({str(row[side]) for row in rows})
    for name in names or []:
        if name not in known:
            raise ValueError(f"Unknown outcome {name}, available outcomes: {', '.join(known[:20])}")


# change rate of every column in every group, used for files and for databases
def build_report(rows, columns, final=None, running=None):
    if not rows:
        raise ValueError("No common rows in the two copies, check the key")
    check_outcomes(final, "new_outcome", rows)
    check_outcomes(running, "old_outcome", rows)

    final = final or find_final_outcomes(rows)
    groups = build_groups(rows, final, running, len(columns))
    final = [outcome for outcome in final if groups[outcome]["n_rows"] > 0]
    if not final:
        raise ValueError("No row received a final outcome between the two copies")

    n_rows = {}
    for name in final + ["open", "closed before"]:
        n_rows[name] = groups[name]["n_rows"]

    results = []
    for i, column in enumerate(columns):
        result = {"column": column, "verdict": get_verdict(groups, final, i), "changed": {}, "filled": {}}
        for name in n_rows:
            if n_rows[name] > 0:
                result["changed"][name] = round(groups[name]["changed"][i] / n_rows[name], 4)
                result["filled"][name] = round(groups[name]["filled"][i] / n_rows[name], 4)
        results.append(result)
    return {"final_outcomes": final, "n_rows": n_rows, "columns": results}


# rows with a new final outcome, old_row and new_row are their positions in the files
def create_new_outcomes(con, key, outcome, final, running):
    names = ", ".join(quote_column(column) for column in key)
    rows = f"select row_in_file, {names}, {quote_column(outcome)} as outcome from"
    old_rows = unique_rows(f"({rows} old_copy)", key, '"', "varchar")
    new_rows = unique_rows(f"({rows} new_copy)", key, '"', "varchar")
    con.execute(f"""
        create table new_outcomes as
        select o.row_in_file as old_row, n.row_in_file as new_row, n.outcome as outcome
        from {old_rows} o
        join {new_rows} n on {match_keys(key, '"')}
        where list_contains(?, n.outcome)
          and not list_contains(?, coalesce(o.outcome, ''))
          and (? is null or list_contains(?, o.outcome))
    """, [final, final, running, running])


# three most common changes of a column as [old, new]
def get_examples(con, column):
    value = quote_column(column)
    pairs = con.execute(f"""
        select old_file.{value}, new_file.{value},
               count(*) filter (where old_copy.{value} is distinct from new_copy.{value}) as n_changed
        from new_outcomes
        join old_copy on old_copy.row_in_file = old_row
        join new_copy on new_copy.row_in_file = new_row
        join old_file on old_file.rowid = old_row
        join new_file on new_file.rowid = new_row
        group by 1, 2
        having n_changed > 0
        order by n_changed desc, 1, 2
        limit 3
    """).fetchall()
    return [[old, new] for old, new, _ in pairs]


# renamed maps the column names of the old copy to the names of the new copy
# returns the report and the loaded copies, which effect.py and training_table.py use
def compare_files(old_path, new_path, key, outcome, final=None, running=None, renamed=None):
    con = duckdb.connect(config={"memory_limit": "4GB"})

    # the progress bar leaves black lines in Colab
    progress_bar = con.execute("select current_setting('enable_progress_bar')").fetchone()[0]
    if progress_bar:
        con.execute("set enable_progress_bar = false")

    columns, kinds, info = prepare_copies(con, old_path, new_path, key, outcome, renamed or {})
    columns = [column for column in columns if column not in key + [outcome]]

    # comparison
    query = build_query("old_copy", "new_copy", key, outcome, columns, kinds)
    rows = parse_counts(con.execute(query).fetchall())
    n_common = sum(row["n_rows"] for row in rows)
    report = {**info, "rows_in_both": n_common, **build_report(rows, columns, final, running)}

    # examples of the late columns
    create_new_outcomes(con, key, outcome, report["final_outcomes"], running)
    for result in report["columns"]:
        if result["verdict"] in LATE_VERDICTS:
            result["examples"] = get_examples(con, result["column"])

    copies = {"con": con, "columns": columns, "kinds": kinds}
    return report, copies
