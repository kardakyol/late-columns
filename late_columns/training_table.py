# training table with the new outcomes and the old values

from late_columns.files import quote_column, quote_path


# one row per new outcome, all other cells as they are in the old file
def save_training_table(copies, outcome, path):
    con = copies["con"]
    query = f"""
        select old_file.* replace (new_outcomes.outcome as {quote_column(outcome)})
        from new_outcomes join old_file on old_file.rowid = old_row
        order by old_row
    """
    con.execute(f"copy ({query}) to {quote_path(path)}")
    return con.execute("select count(*) from new_outcomes").fetchone()[0]
