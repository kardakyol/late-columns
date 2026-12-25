# new outcomes with the old values

import csv
import random

from late_columns.compare import compare_files
from late_columns.training_table import save_training_table
from synthetic_loans import make_rows, write_copies


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_old_values(tmp_path):
    old, new = write_copies(tmp_path)
    path = str(tmp_path / "training.csv")
    _, copies = compare_files(old, new, ["id"], "status")
    n_rows = save_training_table(copies, path)

    rows = read_csv(path)
    assert n_rows == len(rows) == 200
    assert {row["status"] for row in rows[:100]} == {"failed"}
    assert {row["status"] for row in rows[100:]} == {"paid"}
    for i, row in zip(range(200, 400), rows):
        assert row["id"] == str(i)
        assert row["term"] == "84"
        assert row["amount"] == f"{1000 + i}.50"


# 100 loans are still running
def test_keep_open(tmp_path):
    old, new = write_copies(tmp_path)
    path = str(tmp_path / "training.csv")
    _, copies = compare_files(old, new, ["id"], "status")
    assert save_training_table(copies, path, keep_open=True) == 300

    rows = read_csv(path)
    assert [row["status"] for row in rows] == ["failed"] * 100 + ["paid"] * 100 + ["running"] * 100
    assert {row["balance"] for row in rows} == {"700"}


# the dates of the new copy are kept
def test_filled_outcome(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows + new_rows:
        row["closed_on"] = "" if row.pop("status") == "running" else "2021-02-03"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    path = str(tmp_path / "training.csv")
    _, copies = compare_files(old, new, ["id"], "closed_on", filled=True)
    assert save_training_table(copies, path) == 200
    assert {row["closed_on"] for row in read_csv(path)} == {"2021-02-03"}


# columns with the names that the queries use, and the outcome in another spelling
def test_names_of_the_queries(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows + new_rows:
        row["old_row"] = row.pop("term")
        row["outcome"] = row.pop("town")
        row["rowid"] = row["id"] % 3
    old, new = write_copies(tmp_path, old_rows, new_rows)
    path = str(tmp_path / "training.csv")
    _, copies = compare_files(old, new, ["id"], "STATUS")
    save_training_table(copies, path)

    rows = read_csv(path)
    assert list(rows[0]) == list(old_rows[0])
    assert [row["id"] for row in rows] == [str(i) for i in range(200, 400)]
    assert {row["old_row"] for row in rows} == {"84"}
    assert {row["status"] for row in rows} == {"failed", "paid"}
    assert all(int(row["rowid"]) == int(row["id"]) % 3 for row in rows)


# rows are matched by their position, also in a file that DuckDB reads in parallel
def test_large_shuffled_files(tmp_path):
    numbers = list(range(200, 200000))
    random.Random(42).shuffle(numbers)
    old_rows = [{"number": i, "state": "open", "price": i * 2} for i in numbers]
    random.Random(43).shuffle(numbers)
    new_rows = [{"number": i, "state": "sold" if i % 3 == 0 else "open", "price": 1} for i in numbers]
    old, new = write_copies(tmp_path, old_rows, new_rows)

    path = str(tmp_path / "training.csv")
    _, copies = compare_files(old, new, ["number"], "state", final=["sold"])
    save_training_table(copies, path)

    rows = read_csv(path)
    assert len(rows) == len([i for i in numbers if i % 3 == 0])
    assert all(int(row["price"]) == 2 * int(row["number"]) for row in rows)
