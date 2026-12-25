# comparison of two copies of a table

import duckdb

from late_columns.files import prepare_copies, quote_column
from late_columns.query import build_query, match_keys, unique_rows
from late_columns.verdict import (LATE_VERDICTS, build_groups, compute_z, find_final_outcomes, get_verdict,
                                  new_value_differs)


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


# an outcome with the name of another group would be counted twice
# rows only arrive at "open" if the copies are in the wrong order
def check_group_names(final):
    for name in ["open", "closed before"]:
        if name in final:
            raise ValueError(f"The final outcome {name} has the same name as a group of the report. "
                             "Check that the old copy is given first, or rename this outcome in the files")


# change rate of every column in every group, used for files and for databases
def build_report(rows, columns, final=None, running=None):
    if not rows:
        raise ValueError("No common rows in the two copies, check the key")
    check_outcomes(final, "new_outcome", rows)
    check_outcomes(running, "old_outcome", rows)

    # same copy twice
    if all(row["old_outcome"] == row["new_outcome"] for row in rows):
        raise ValueError("No row received a final outcome between the two copies")

    detected = find_final_outcomes(rows)
    final = final or detected
    check_group_names(final)
    not_final = [outcome for outcome in final if outcome not in detected]
    groups = build_groups(rows, final, running, len(columns))
    no_new_rows = [outcome for outcome in final if groups[outcome]["n_rows"] == 0]
    final = [outcome for outcome in final if groups[outcome]["n_rows"] > 0]
    if not final:
        hint = f", rows still leave {', '.join(not_final)}, so this is not a final outcome" if not_final else ""
        raise ValueError(f"No row received a final outcome between the two copies{hint}")

    n_rows = {}
    for name in final + ["open", "closed before"]:
        n_rows[name] = groups[name]["n_rows"]

    z = compute_z(len(columns) * len(final))
    results = []
    for i, column in enumerate(columns):
        result = {"column": column, "verdict": get_verdict(groups, final, i, z), "changed": {}, "filled": {}}
        for name in n_rows:
            if n_rows[name] > 0:
                result["changed"][name] = round(groups[name]["changed"][i] / n_rows[name], 4)
                result["filled"][name] = round(groups[name]["filled"][i] / n_rows[name], 4)
        results.append(result)
    return {"final_outcomes": final, "no_new_rows": no_new_rows, "not_final": not_final, "n_rows": n_rows,
            "columns": results}


# key and outcome of the rows with a unique key, enough to find the same row in the other copy
def select_keys(table, key, outcome):
    names = ", ".join(quote_column(column) for column in key)
    rows = f"(select row_in_file, {names}, {quote_column(outcome)} as outcome from {table})"
    return unique_rows(rows, key, '"', "varchar")


# rows that were open in the old copy, with their new outcome
# old_row and new_row are their positions in the files, new_outcomes has only the rows with a final outcome
def create_open_rows(con, key, outcome, final, running):
    con.execute(f"""
        create table open_rows as
        select o.row_in_file as old_row, n.row_in_file as new_row, n.outcome as outcome,
          list_contains(?, coalesce(n.outcome, '')) as is_final
        from {select_keys("old_copy", key, outcome)} o
        join {select_keys("new_copy", key, outcome)} n on {match_keys(key, '"')}
        where not list_contains(?, coalesce(o.outcome, ''))
          and (? is null or list_contains(?, o.outcome))
    """, [final, final, running, running])
    con.execute("create view new_outcomes as select old_row, new_row, outcome from open_rows where is_final")


# rows of the old copy that are not in the new copy, by their old outcome
# a table can lose rows because of their outcome, cancelled loans for example
def count_missing(con, key, outcome):
    counts = con.execute(f"""
        select o.outcome, count(*), count(*) filter (where n.row_in_file is null)
        from {select_keys("old_copy", key, outcome)} o
        left join {select_keys("new_copy", key, outcome)} n on {match_keys(key, '"')}
        group by 1 order by 3 desc, 1
    """).fetchall()
    return [{"outcome": name, "n_rows": n_rows, "missing": missing} for name, n_rows, missing in counts if missing > 0]


# three most common changes of a column as [old, new]
def get_examples(con, column):
    value = quote_column(column)
    changed = f"count(*) filter (where old_copy.{value} is distinct from new_copy.{value})"

    # every name with its table, a column of the files can be called old_row as well
    pairs = con.execute(f"""
        select old_file.{value}, new_file.{value}, {changed}
        from new_outcomes
        join old_copy on old_copy.row_in_file = new_outcomes.old_row
        join new_copy on new_copy.row_in_file = new_outcomes.new_row
        join old_file on old_file.row_in_file = new_outcomes.old_row
        join new_file on new_file.row_in_file = new_outcomes.new_row
        group by 1, 2
        having {changed} > 0
        order by 3 desc, 1, 2
        limit 3
    """).fetchall()
    return [[old, new] for old, new, _ in pairs]


# old and new value of a column for the rows that were open in the old copy, has_outcome marks the rows of one outcome
# the other rows are still open or have another outcome
def select_pairs(column, in_old_copy):
    value = quote_column(column)
    has_outcome = "coalesce(open_rows.is_final and open_rows.outcome = $outcome, false) as has_outcome"

    # a column that is only in the new copy has no old values, its cells count as empty before
    if not in_old_copy:
        return f"""
            select null as old_value, nullif(trim(new_file.{value}), '') as new_value, null as old_text,
              new_file.{value} as new_text, {has_outcome}
            from open_rows
            join new_file on new_file.row_in_file = open_rows.new_row
        """

    # every name with its table, a column of the files can be called old_row as well
    return f"""
        select old_copy.{value} as old_value, new_copy.{value} as new_value, old_file.{value} as old_text,
          new_file.{value} as new_text, {has_outcome}
        from open_rows
        join old_copy on old_copy.row_in_file = open_rows.old_row
        join new_copy on new_copy.row_in_file = open_rows.new_row
        join old_file on old_file.row_in_file = open_rows.old_row
        join new_file on new_file.row_in_file = open_rows.new_row
    """


# most common change of the rows with this outcome, and how often the same old value got the same new value
# returns the change as text and the counts for the rows with the outcome and for the other rows
def count_new_value(con, column, outcome, in_old_copy=True):
    return con.execute(f"""
        with pairs as ({select_pairs(column, in_old_copy)}),
        top_change as (
            select old_value, new_value, min(old_text) as old_text, min(new_text) as new_text
            from pairs
            where has_outcome and old_value is distinct from new_value
            group by 1, 2
            order by count(*) desc, 1, 2
            limit 1
        )
        select any_value(top_change.old_text), any_value(top_change.new_text),
          count(*) filter (where has_outcome and pairs.new_value is not distinct from top_change.new_value),
          count(*) filter (where has_outcome),
          count(*) filter (where not has_outcome and pairs.new_value is not distinct from top_change.new_value),
          count(*) filter (where not has_outcome)
        from pairs, top_change
        where pairs.old_value is not distinct from top_change.old_value
    """, {"outcome": outcome}).fetchone()


# cells that were empty and have a value now, a date or a name is different in every row
def count_filled(con, column, outcome, in_old_copy=True):
    return con.execute(f"""
        with pairs as ({select_pairs(column, in_old_copy)})
        select count(*) filter (where has_outcome and new_value is not null), count(*) filter (where has_outcome),
          count(*) filter (where not has_outcome and new_value is not null), count(*) filter (where not has_outcome)
        from pairs
        where old_value is null
    """, {"outcome": outcome}).fetchone()


def get_difference(value):
    return value["share"] - value["other_share"]


# two comparisons for every column of the new copy and every final outcome
# the interval of the new values is then at least as wide as the interval of the changes
def count_comparisons(report):
    n_columns = len(report["columns"]) + len(report["only_in_new_copy"])
    return 2 * n_columns * len(report["final_outcomes"])


# the number of changes says nothing about a column that changed in all groups or is only in the new copy
# such a column is listed if the same old value became another new value in the rows with an outcome,
# or if its empty cells were filled there
def check_new_values(con, report):
    always = [result["column"] for result in report["columns"] if result["verdict"] == "always"]
    z = compute_z(count_comparisons(report))
    found = []
    for column in always + report["only_in_new_copy"]:
        values = []
        for outcome in report["final_outcomes"]:
            old, new, *counts = count_new_value(con, column, outcome, column in always)
            changes = [[old, new, False, counts], [None, None, True, count_filled(con, column, outcome, column in always)]]
            for old, new, any_value, (count, n, other_count, other_n) in changes:
                if new_value_differs(count, n, other_count, other_n, z):
                    values.append({"column": column, "outcome": outcome, "old": old, "new": new, "any_value": any_value,
                                   "share": round(count / n, 4), "other_share": round(other_count / other_n, 4)})
        if values:   # the change with the largest difference
            found.append(max(values, key=get_difference))
    return sorted(found, key=get_difference, reverse=True)


# renamed maps the column names of the old copy to the names of the new copy
# filled is for an outcome like a closing date or a price, the column is empty until the outcome is known
# returns the report and the loaded copies, which effect.py and training_table.py use
def compare_files(old_path, new_path, key, outcome, final=None, running=None, renamed=None, filled=False):
    old_path, new_path = str(old_path), str(new_path)   # pathlib objects
    con = duckdb.connect(config={"memory_limit": "4GB"})

    # the progress bar leaves black lines in Colab
    progress_bar = con.execute("select current_setting('enable_progress_bar')").fetchone()[0]
    if progress_bar:
        con.execute("set enable_progress_bar = false")

    key, outcome, columns, kinds, info = prepare_copies(con, old_path, new_path, key, outcome, renamed or {},
                                                          filled)
    columns = [column for column in columns if column not in key + [outcome]]

    # comparison
    query = build_query("old_copy", "new_copy", key, outcome, columns, kinds)
    rows = parse_counts(con.execute(query).fetchall())
    n_common = sum(row["n_rows"] for row in rows)
    report = {**info, "rows_in_both": n_common, **build_report(rows, columns, final, running)}
    report["missing_rows"] = count_missing(con, key, outcome)

    # examples of the late columns
    create_open_rows(con, key, outcome, report["final_outcomes"] + report["no_new_rows"], running)
    for result in report["columns"]:
        if result["verdict"] in LATE_VERDICTS:
            result["examples"] = get_examples(con, result["column"])
    report["new_values"] = check_new_values(con, report)

    copies = {"con": con, "columns": columns, "kinds": kinds, "outcome": outcome}
    return report, copies
