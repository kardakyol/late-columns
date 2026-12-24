# model scores with and without the late columns

import random

import pytest

from late_columns.compare import compare_files
from late_columns.effect import evaluate_new_values, evaluate_old_values, load_features, measure_effect
from late_columns.report import get_late_columns
from synthetic_loans import make_rows, write_copies


# income is a weak real feature, the term is overwritten when a loan fails
def make_loans_with_income(n=1200):
    rng = random.Random(42)
    old_rows = []
    new_rows = []
    for i in range(n):
        income = rng.randint(1000, 5000)
        risk = 0.6 if income < 3000 else 0.3
        fails = rng.random() < risk
        term = rng.choice([60, 84, 120])
        new_term = rng.randint(1, 50) if fails else term
        town = f"town {i % 5}"
        status = "failed" if fails else "paid"
        old_rows.append({"id": i, "status": "running", "income": income, "term": term, "town": town})
        new_rows.append({"id": i, "status": status, "income": income, "term": new_term, "town": town})
    return old_rows, new_rows


def test_late_term(tmp_path):
    old, new = write_copies(tmp_path, *make_loans_with_income())
    report, copies = compare_files(old, new, ["id"], "status", final=["failed", "paid"])
    late = get_late_columns(report)
    assert late == ["term"]

    features = load_features(copies, ["paid"], ["failed"])
    assert features["is_bad"].sum() == report["n_rows"]["failed"]

    # perfect on the new values, close to random on the old values
    all_columns = evaluate_new_values(features)
    assert all_columns["test_new"][0] > 0.99
    assert all_columns["test_old"][0] < 0.6

    # no other column changed
    without_late = evaluate_new_values(features, late)
    assert abs(without_late["test_new"][0] - without_late["test_old"][0]) < 0.001

    assert 0.58 < evaluate_old_values(features)[0] < 0.72


# columns with the names that the queries use
def test_names_of_the_queries(tmp_path):
    old_rows, new_rows = make_loans_with_income()
    for row in old_rows + new_rows:
        row["outcome"] = row.pop("term")
        row["old_row"] = row.pop("income")
        row["new_row"] = row.pop("town")
        row["rowid"] = 7
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, copies = compare_files(old, new, ["id"], "status", final=["failed", "paid"])
    assert get_late_columns(report) == ["outcome"]

    features = load_features(copies, ["paid"], ["failed"])
    assert features["columns"] == ["outcome", "old_row", "new_row", "rowid"]
    assert features["old"][:5, 0].tolist() == [float(row["outcome"]) for row in old_rows[:5]]
    assert features["new"][:5, 1].tolist() == [float(row["old_row"]) for row in new_rows[:5]]


# 10 failed and no paid loans
def test_too_few_outcomes(tmp_path):
    old, new = write_copies(tmp_path, *make_rows(210))
    _, copies = compare_files(old, new, ["id"], "status", final=["failed", "paid"])
    with pytest.raises(ValueError, match="0 good and 10 bad"):
        measure_effect(copies, [], ["paid"], ["failed"])
