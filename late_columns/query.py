# sql query that compares two copies of a table, for DuckDB and BigQuery


# BigQuery quotes names with a backtick, the others with double quotes
def quote_name(name, mark):
    return mark + name.replace(mark, mark + mark) + mark


# rows with a unique key, cast to text because BigQuery cannot partition by decimals
def unique_rows(table, key, mark, text_type):
    names = ", ".join(f"cast({quote_name(column, mark)} as {text_type})" for column in key)
    return f"(select * from {table} qualify count(*) over (partition by {names}) = 1)"


# join condition, o is the old copy and n the new copy
def match_keys(key, mark):
    conditions = []
    for column in key:
        name = quote_name(column, mark)
        conditions.append(f"o.{name} = n.{name}")
    return " and ".join(conditions)


# numbers get a small tolerance because some copies store fewer digits
# max 0.5, otherwise dates stored as integers (20200421 and 20200422) would be equal
def changed_condition(old_value, new_value, kind):
    condition = f"{old_value} is distinct from {new_value}"
    if kind == "number":
        tolerance = f"least(1e-7 * abs({old_value}), 0.5)"
        condition += f" and coalesce(abs({old_value} - {new_value}) > {tolerance}, true)"
    return condition


# one row per pair of old and new outcome
# changed_i is the number of changed values in column i, filled_i the number of values that were empty before
def build_query(old_table, new_table, key, outcome, columns, kinds, mark='"', text_type="varchar"):
    outcome = quote_name(outcome, mark)
    lines = [
        f"select cast(o.{outcome} as {text_type}) as old_outcome,",
        f"  cast(n.{outcome} as {text_type}) as new_outcome,",
        "  count(*) as n_rows",
    ]

    for i, column in enumerate(columns):
        old_value = "o." + quote_name(column, mark)
        new_value = "n." + quote_name(column, mark)
        changed = changed_condition(old_value, new_value, kinds[column])
        filled = f"{old_value} is null and {new_value} is not null"
        lines.append(f"  , sum(case when {changed} then 1 else 0 end) as changed_{i}")
        lines.append(f"  , sum(case when {filled} then 1 else 0 end) as filled_{i}")

    lines.append(f"from {unique_rows(old_table, key, mark, text_type)} o")
    lines.append(f"join {unique_rows(new_table, key, mark, text_type)} n on {match_keys(key, mark)}")
    lines.append("group by 1, 2")
    return "\n".join(lines)
