# comparison of two BigQuery tables, the rows stay inside BigQuery
# python -m late_columns.bigquery project.loans.june_2024 project.loans.june_2026 --key id --outcome status

import argparse
import json

from google.cloud import bigquery

from late_columns.compare import build_report, parse_counts
from late_columns.query import build_query, match_keys, unique_rows
from late_columns.report import format_report

NUMBER_TYPES = ["INTEGER", "FLOAT", "NUMERIC", "BIGNUMERIC"]
OTHER_TYPES = ["STRING", "DATE", "DATETIME", "TIMESTAMP", "TIME", "BOOLEAN", "BYTES"]


def get_types(client, table):
    types = {}
    for field in client.get_table(table).schema:
        types[field.name] = "LIST" if field.mode == "REPEATED" else field.field_type
    return types


# kinds of the shared columns, plus the columns that are left out
def get_kinds(old_types, new_types):
    kinds = {}
    only_in_new_copy = []
    not_compared = []
    for column, new_type in new_types.items():
        old_type = old_types.get(column)
        if old_type is None:
            only_in_new_copy.append(column)
        elif old_type in NUMBER_TYPES and new_type in NUMBER_TYPES:
            kinds[column] = "number"
        elif old_type == new_type and new_type in OTHER_TYPES:
            kinds[column] = new_type
        else:
            not_compared.append(column)
    return kinds, only_in_new_copy, not_compared


def compare_tables(client, old_table, new_table, key, outcome, final=None, running=None):
    kinds, only_in_new_copy, not_compared = get_kinds(get_types(client, old_table), get_types(client, new_table))
    for column in key + [outcome]:
        if column not in kinds:
            raise ValueError(f"Column {column} is not in both tables, shared columns: {', '.join(kinds)}")

    columns = [column for column in kinds if column not in key + [outcome]]
    query = build_query(f"`{old_table}`", f"`{new_table}`", key, outcome, columns, kinds, mark="`", text_type="string")
    result = client.query_and_wait(query)
    rows = parse_counts([row.values() for row in result])
    return {
        "rows_in_both": sum(row["n_rows"] for row in rows),
        "only_in_new_copy": only_in_new_copy,
        "not_compared": not_compared,
        **build_report(rows, columns, final, running),
    }


# new outcomes with the old values, written to a new table
def save_training_table(client, old_table, new_table, key, outcome, final, target, running=None):
    old_rows = unique_rows(f"`{old_table}`", key, "`", "string")
    new_rows = unique_rows(f"`{new_table}`", key, "`", "string")
    old_outcome = f"coalesce(cast(o.`{outcome}` as string), '')"
    query = f"""
        create table `{target}` as
        select o.* replace (n.`{outcome}` as `{outcome}`)
        from {old_rows} o
        join {new_rows} n on {match_keys(key, "`")}
        where cast(n.`{outcome}` as string) in unnest(@final) and {old_outcome} not in unnest(@final)
    """
    parameters = [bigquery.ArrayQueryParameter("final", "STRING", final)]
    if running is not None:
        query += f" and {old_outcome} in unnest(@running)"
        parameters.append(bigquery.ArrayQueryParameter("running", "STRING", running))
    client.query_and_wait(query, job_config=bigquery.QueryJobConfig(query_parameters=parameters))


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("old", help="old table or snapshot, project.dataset.table")
    parser.add_argument("new", help="new table")
    parser.add_argument("--key", nargs="+", required=True, help="columns that identify a row")
    parser.add_argument("--outcome", required=True, help="outcome column")
    parser.add_argument("--final", nargs="+", help="final outcomes, detected if not given")
    parser.add_argument("--running", nargs="+", help="only rows with this outcome in the old table")
    parser.add_argument("--save", metavar="TABLE", help="write the training table")
    parser.add_argument("--json", metavar="FILE", help="write the report as json")
    return parser.parse_args()


def main():
    args = parse_args()
    client = bigquery.Client()

    report = compare_tables(client, args.old, args.new, args.key, args.outcome, args.final, args.running)
    print(format_report(report))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

    if args.save:
        save_training_table(client, args.old, args.new, args.key, args.outcome,
                            final=report["final_outcomes"] + report["no_new_rows"], target=args.save,
                            running=args.running)
        print(f"\nSaved training table to {args.save}")


if __name__ == "__main__":
    main()
