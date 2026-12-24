# comparison inside BigQuery, checked against the comparison of the files
# runs in the free sandbox, all tables are deleted at the end
# python -m experiments.bigquery_check my-project

import argparse
import os
import tempfile
import time

from google.cloud import bigquery

from experiments.common import compare_dataset, load_datasets
from late_columns.bigquery import compare_tables
from late_columns.report import format_report


# old_copy and new_copy have the same formats for dates and numbers, the files do not
def upload_copies(client, con, dataset_id):
    config = bigquery.LoadJobConfig(source_format="PARQUET")
    with tempfile.TemporaryDirectory() as folder:
        for name in ["old_copy", "new_copy"]:
            path = os.path.join(folder, f"{name}.parquet")
            con.execute(f"copy (select * exclude (row_in_file) from {name}) to '{path}'")
            with open(path, "rb") as f:
                client.load_table_from_file(f, f"{dataset_id}.{name}", job_config=config).result()


def find_differences(file_report, table_report):
    differences = []
    if file_report["n_rows"] != table_report["n_rows"]:
        differences.append("number of rows")
    table_results = {result["column"]: result for result in table_report["columns"]}
    for result in file_report["columns"]:
        other = table_results[result["column"]]
        if any(result[key] != other[key] for key in ["verdict", "changed", "filled"]):
            differences.append(result["column"])
    return differences


# number between 0 and 1 per loan, the same in every run
def random_number(seed):
    return f"(abs(mod(farm_fingerprint(concat(cast(i as string), '-{seed}')), 1000003)) / 1000003)"


# synthetic loans on one day
# closed_share is the part of the loans that is closed, open_balance the part of the amount that is still owed
# 60% of the loans that fail after the first day get a new term
def create_loans(client, table, n_loans, day, closed_share, open_balance):
    is_closed = f"when_closed < {closed_share}"
    client.query_and_wait(f"""
        create table `{table}` as
        with numbers as (
          select thousands * 1000 + ones as i
          from unnest(generate_array(0, {n_loans // 1000 - 1})) as thousands
          cross join unnest(generate_array(0, 999)) as ones
        ),
        loans as (
          select i as loan_id,
            date_add(date '2015-01-01', interval cast({random_number(1)} * 3000 as int64) day) as approved_on,
            round(5000 + {random_number(2)} * 500000, 2) as amount,
            [60, 84, 120, 240, 300][offset(cast(floor({random_number(3)} * 5) as int64))] as first_term,
            round(3 + {random_number(4)} * 9, 2) as rate,
            concat('S', cast(cast({random_number(5)} * 50 as int64) as string)) as state,
            100000 + cast({random_number(6)} * 800000 as int64) as industry,
            concat('Bank ', cast(cast({random_number(7)} * 2000 as int64) as string)) as bank,
            concat('City ', cast(cast({random_number(8)} * 10000 as int64) as string)) as city,
            cast({random_number(9)} * 200 as int64) as employees,
            300 + cast({random_number(10)} * 550 as int64) as credit_score,
            ['equipment', 'building', 'debt', 'stock', 'start', 'other']
              [offset(cast(floor({random_number(11)} * 6) as int64))] as purpose,
            format('%05d', cast({random_number(12)} * 99999 as int64)) as zip,
            if({random_number(13)} < 0.1, 'yes', 'no') as franchise,
            round(0.5 + {random_number(14)} * 0.4, 2) as guarantee,
            {random_number(20)} as when_closed,
            {random_number(21)} < 0.2 as has_failed,
            {random_number(22)} < 0.6 as gets_new_term,
            {random_number(23)} as recovered
          from numbers
        )
        select * except (first_term, when_closed, has_failed, gets_new_term, recovered),
          if({is_closed} and when_closed >= 0.3 and has_failed and gets_new_term,
             cast(first_term * recovered as int64), first_term) as term,
          case when not {is_closed} then 'running' when has_failed then 'failed' else 'paid' end as status,
          if({is_closed}, date_add(date '2021-06-30', interval cast(when_closed * 3652 as int64) day), null) as closed_on,
          if({is_closed} and has_failed, round(amount * recovered, 2), null) as loss,
          if({is_closed}, 0, round(amount * {open_balance} * recovered, 2)) as balance,
          date '{day}' as updated_on
        from loans
    """)


# same loans in the files and in BigQuery
def run_sba_check(client, dataset_id, data_dir):
    sba = load_datasets()["sba_later"]
    file_report, copies = compare_dataset(sba, data_dir)
    upload_copies(client, copies["con"], dataset_id)
    copies["con"].close()

    t0 = time.time()
    table_report = compare_tables(client, f"{dataset_id}.old_copy", f"{dataset_id}.new_copy", sba["key"], sba["outcome"],
                                  final=sba["good"] + sba["bad"])
    print(f"{table_report['rows_in_both']:,} SBA loans, {time.time() - t0:.1f} s")
    print(f"Columns with another result than the files: {find_differences(file_report, table_report) or 'none'}")


def run_large_tables(client, dataset_id, n_loans):
    create_loans(client, f"{dataset_id}.old_loans", n_loans, "2024-06-30", closed_share=0.3, open_balance=0.8)
    create_loans(client, f"{dataset_id}.new_loans", n_loans, "2026-06-30", closed_share=0.5, open_balance=0.5)
    t0 = time.time()
    report = compare_tables(client, f"{dataset_id}.old_loans", f"{dataset_id}.new_loans", ["loan_id"], "status",
                            final=["paid", "failed"])
    print(f"\n{report['rows_in_both']:,} synthetic loans, {time.time() - t0:.1f} s\n")
    print(format_report(report))


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", help="project in Google Cloud")
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--n_loans", type=int, default=20_000_000, help="rows of the synthetic tables")
    return parser.parse_args()


def main():
    args = parse_args()
    client = bigquery.Client(args.project)
    dataset_id = f"{args.project}.late_columns_test"
    client.create_dataset(dataset_id)   # fails if the name is already used
    try:
        run_sba_check(client, dataset_id, args.data_dir)
        run_large_tables(client, dataset_id, args.n_loans)
    finally:
        client.delete_dataset(dataset_id, delete_contents=True)


if __name__ == "__main__":
    main()
