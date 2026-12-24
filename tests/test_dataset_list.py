# DATASETS.md and results/late_columns.csv have to follow the results

import csv
import os

from experiments.common import load_datasets
from experiments.dataset_list import format_overview, format_table, load_pairs, load_tables, save_columns
from late_columns.verdict import LATE_VERDICTS


def load_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# every pair of datasets.json belongs to one table
def test_pairs():
    tables = load_tables()
    names = []
    for table in tables.values():
        names += table["pairs"]
    assert sorted(names) == sorted(load_datasets())


def test_list_is_up_to_date():
    tables = load_tables()
    datasets = load_datasets()
    pairs = load_pairs(tables, "results")

    text = load_text("DATASETS.md")
    assert format_overview(tables, datasets, pairs) in text
    for table in tables.values():
        assert format_table(table, datasets, pairs) in text


def test_csv_is_up_to_date(tmp_path):
    tables = load_tables()
    datasets = load_datasets()
    pairs = load_pairs(tables, "results")

    save_columns(tables, datasets, pairs, tmp_path)
    saved = load_text(os.path.join(tmp_path, "late_columns.csv"))
    assert saved == load_text(os.path.join("results", "late_columns.csv"))


# the loan term of the newer SBA pair, 54% of the failed loans
def test_loan_term():
    with open(os.path.join("results", "late_columns.csv"), encoding="utf-8", newline="") as f:
        rows = [row for row in csv.DictReader(f) if row["pair"] == "sba_later"]

    late = {row["column"]: row for row in rows if row["verdict"] in LATE_VERDICTS}
    assert sorted(late) == ["GrossChargeOffAmount", "TermInMonths"]
    assert late["TermInMonths"]["changed_with_outcome"] == "0.5357"
    assert late["TermInMonths"]["changed_closed_before"] == "0.0004"
