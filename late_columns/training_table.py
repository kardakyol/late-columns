# training table with the new outcomes and the old values

from late_columns.files import quote_column, quote_path


# one row per new outcome, all other cells as they are in the old file
# with keep_open also the rows without a final outcome, otherwise the table only knows rows that closed quickly
def save_training_table(copies, path, keep_open=False):
    con = copies["con"]
    outcome = quote_column(copies["outcome"])
    rows = "open_rows" if keep_open else "new_outcomes"
    query = f"""
        select old_file.* exclude (row_in_file) replace (trim(new_file.{outcome}) as {outcome})
        from {rows}
        join old_file on old_file.row_in_file = {rows}.old_row
        join new_file on new_file.row_in_file = {rows}.new_row
        order by {rows}.old_row
    """
    con.execute(f"copy ({query}) to {quote_path(path)}")
    return con.execute(f"select count(*) from {rows}").fetchone()[0]
