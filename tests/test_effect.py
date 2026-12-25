# model scores with and without the late columns

import random

import pytest

from late_columns.compare import compare_files
from late_columns.effect import evaluate_new_values, evaluate_old_values, load_features, measure_effect
from late_columns.report import format_effect, format_report, get_late_columns, says_more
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


# every score is rewritten, but those of the failed loans get lower, the change rate alone cannot show it
def test_single_columns(tmp_path):
    old_rows, new_rows = make_loans_with_income()
    rng = random.Random(7)
    for old_row, new_row in zip(old_rows, new_rows):
        old_row["score"] = rng.randint(500, 700)
        new_row["score"] = old_row["score"] + (rng.randint(1, 50) if new_row["status"] == "paid" else -rng.randint(1, 50))
    for i in range(5000, 5300):   # closed before
        row = {"id": i, "status": "paid", "income": 2000, "term": 60, "town": "town 1"}
        old_rows.append({**row, "score": 600})
        new_rows.append({**row, "score": 601})
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, copies = compare_files(old, new, ["id"], "status", final=["failed", "paid"])
    late = get_late_columns(report)
    assert late == ["term"]

    effect = measure_effect(copies, report, ["paid"], ["failed"])
    assert list(effect["single_columns"]) == ["term", "score"]
    assert says_more(effect["single_columns"]["term"]) and says_more(effect["single_columns"]["score"])
    assert "check these by hand: score" in format_effect(effect, ["failed"], late)


# 100 loans are still running, they count as not failed
def test_keep_open(tmp_path):
    old, new = write_copies(tmp_path)
    report, copies = compare_files(old, new, ["id"], "status", final=["failed", "paid"])
    effect = measure_effect(copies, report, ["paid"], ["failed"], keep_open=True)
    assert effect["n_rows"] == 300
    assert effect["n_bad"] == 100


# a loan that was sold before the old copy is closed, although no loan was sold between the copies
def test_outcome_without_new_rows(tmp_path):
    old_rows, new_rows = make_rows()
    for i in range(50):
        old_rows[i]["status"] = new_rows[i]["status"] = "sold"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, copies = compare_files(old, new, ["id"], "status", final=["failed", "paid", "sold"])
    assert report["n_rows"] == {"failed": 100, "paid": 100, "open": 100, "closed before": 200}
    assert "No row received these outcomes between the copies: sold" in format_report(report)
    assert len(load_features(copies, ["paid", "sold"], ["failed"])["is_bad"]) == 200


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
    report, copies = compare_files(old, new, ["id"], "status", final=["failed", "paid"])
    with pytest.raises(ValueError, match="0 good and 10 bad"):
        measure_effect(copies, report, ["paid"], ["failed"])
