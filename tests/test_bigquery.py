# same query in BigQuery, skipped without the emulator (https://github.com/goccy/bigquery-emulator)
# bigquery-emulator --project=test --dataset=loans
# BIGQUERY_EMULATOR_HOST=http://127.0.0.1:9050 python -m pytest tests/test_bigquery.py

import os

import pytest

bigquery = pytest.importorskip("google.cloud.bigquery")
from google.auth.credentials import AnonymousCredentials

from late_columns.bigquery import compare_tables, save_training_table
from late_columns.report import format_report
from synthetic_loans import make_rows

if "BIGQUERY_EMULATOR_HOST" not in os.environ:
    pytest.skip("BIGQUERY_EMULATOR_HOST is not set", allow_module_level=True)

TYPES = {"id": "INTEGER", "status": "STRING", "amount": "FLOAT", "opened": "DATE", "town": "STRING",
         "term": "INTEGER", "loss": "FLOAT", "balance": "FLOAT", "bank": "STRING"}
KEY = ["id", "amount"]
OLD = "test.loans.old_copy"
NEW = "test.loans.new_copy"
TRAINING = "test.loans.training"


def create_table(client, name, rows):
    fields = [bigquery.SchemaField(column, column_type) for column, column_type in TYPES.items()]
    fields.append(bigquery.SchemaField("payments", "FLOAT", mode="REPEATED"))
    client.delete_table(name, not_found_ok=True)
    table = client.create_table(bigquery.Table(name, schema=fields))

    typed_rows = []
    for row in rows:
        typed_rows.append({**row, "loss": row["loss"] or None, "payments": [1.5, 2.5]})
    errors = client.insert_rows_json(table, typed_rows)
    assert errors == []


# the values have types in a database, so both copies use the same format
@pytest.fixture
def client():
    client = bigquery.Client("test", credentials=AnonymousCredentials())
    old_rows, new_rows = make_rows()
    for old_row, new_row in zip(old_rows, new_rows):
        for column in ["amount", "opened", "town"]:
            new_row[column] = old_row[column]
    create_table(client, OLD, old_rows)
    create_table(client, NEW, new_rows)
    client.delete_table(TRAINING, not_found_ok=True)
    return client


def run_query(client, query):
    return [tuple(row.values()) for row in client.query_and_wait(query)]


def test_late_columns(client):
    report = compare_tables(client, OLD, NEW, KEY, "status")
    verdicts = {result["column"]: result["verdict"] for result in report["columns"]}
    assert verdicts == {"opened": "stable", "town": "stable", "term": "with_outcome", "loss": "with_outcome",
                        "balance": "until_outcome", "bank": "always"}
    assert report["rows_in_both"] == 500
    assert report["not_compared"] == ["payments"]
    assert "payments" in format_report(report)

    # the bank changes in all groups, its new values are only compared for files
    assert "new_values" not in report
    assert "were not compared" in format_report(report)


def test_training_table(client):
    save_training_table(client, OLD, NEW, KEY, "status", ["failed", "paid"], TRAINING)
    rows = run_query(client, "select status, count(*), min(term) from loans.training group by 1 order by 1")
    assert rows == [("failed", 100, 84), ("paid", 100, 84)]


@pytest.mark.parametrize("running, n_rows", [("running", 200), ("approved", 0)])
def test_running_filter(client, running, n_rows):
    save_training_table(client, OLD, NEW, KEY, "status", ["failed", "paid"], TRAINING, running=[running])
    assert run_query(client, "select count(*) from loans.training") == [(n_rows,)]
