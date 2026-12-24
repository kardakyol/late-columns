# late columns of clean and messy files

import pandas as pd
import pytest

from late_columns.compare import compare_files
from late_columns.verdict import LATE_VERDICTS
from synthetic_loans import N_LOANS, make_new_row, make_old_row, make_rows, write_copies, write_csv

EXPECTED = {"term": "with_outcome", "loss": "with_outcome", "balance": "until_outcome"}


def get_late(report):
    late = {}
    for result in report["columns"]:
        if result["verdict"] in LATE_VERDICTS:
            late[result["column"]] = result["verdict"]
    return late


def get_result(report, column):
    for result in report["columns"]:
        if result["column"] == column:
            return result


def test_late_columns(tmp_path):
    old, new = write_copies(tmp_path)
    report, _ = compare_files(old, new, ["id"], "status")
    assert report["final_outcomes"] == ["failed", "paid"]
    assert report["n_rows"] == {"failed": 100, "paid": 100, "open": 100, "closed before": 200}
    assert get_late(report) == EXPECTED


def test_change_rates(tmp_path):
    old, new = write_copies(tmp_path)
    report, _ = compare_files(old, new, ["id"], "status")

    term = get_result(report, "term")
    assert term["changed"] == {"failed": 1, "paid": 0, "open": 0, "closed before": 0}
    assert term["filled"]["failed"] == 0   # overwritten, not filled
    assert all(before == "84" and int(now) < 40 for before, now in term["examples"])

    assert get_result(report, "loss")["filled"]["failed"] == 1
    assert get_result(report, "bank")["changed"]["closed before"] == 0.25
    assert get_result(report, "bank")["verdict"] == "always"
    assert get_result(report, "town")["verdict"] == "stable"


# line above the header, latin-1 and a broken line
def test_messy_files(tmp_path):
    old_rows, new_rows = make_rows()
    old_rows[3]["town"] = "Şanlıurfa"
    new_rows[3]["town"] = "Málaga"
    old = write_csv(tmp_path / "old.csv", old_rows, first_line="Downloaded on 1 May 2020\n")
    new = write_csv(tmp_path / "new.csv", new_rows, encoding="latin-1")
    with open(new, "a", encoding="latin-1") as f:
        f.write("this line is broken\n")

    report, _ = compare_files(old, new, ["id"], "status")
    assert report["rows_in_both"] == 500
    assert report["broken_lines"] == 1
    assert "term" in get_late(report)


# DuckDB can take the apostrophe for the escape sign and drop it, needs some thousand rows
def test_apostrophe_in_column_name(tmp_path):
    old_rows, new_rows = make_rows(3000)
    for row in old_rows + new_rows:
        row["borrower's debt"] = row.pop("balance")
        row["note"] = "it's a small loan, paid monthly"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_late(report)["borrower's debt"] == "until_outcome"


def test_duplicate_key(tmp_path):
    old_rows, new_rows = make_rows()
    old, new = write_copies(tmp_path, old_rows + [make_old_row(7)], new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert report["rows_in_both"] == 499
    assert report["rows_without_unique_key"] == 2


def test_renamed_and_new_columns(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows:
        row["months"] = row.pop("term")
        row["LOSS"] = row.pop("loss")
    for row in new_rows:
        row["closed_on"] = "2021-01-01"
    old, new = write_copies(tmp_path, old_rows, new_rows)

    report, _ = compare_files(old, new, ["id"], "status", renamed={"months": "term"})
    assert get_late(report)["term"] == "with_outcome"
    assert get_late(report)["loss"] == "with_outcome"
    assert report["only_in_new_copy"] == ["closed_on"]


@pytest.mark.parametrize("n_new_outcomes", [5, 19])
def test_too_few_outcomes(tmp_path, n_new_outcomes):
    old, new = write_copies(tmp_path, *make_rows(200 + n_new_outcomes))
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_late(report) == {}


def test_wrong_names(tmp_path):
    old, new = write_copies(tmp_path)
    with pytest.raises(ValueError, match="Column state is not in both copies"):
        compare_files(old, new, ["id"], "state")
    with pytest.raises(ValueError, match="Column months not found in the old copy"):
        compare_files(old, new, ["id"], "status", renamed={"months": "term"})
    with pytest.raises(ValueError, match="Unknown outcome Paid, available outcomes: failed, paid, running"):
        compare_files(old, new, ["id"], "status", final=["Paid", "failed"])


def test_same_copy_twice(tmp_path):
    old, _ = write_copies(tmp_path)
    with pytest.raises(ValueError, match="No row received a final outcome"):
        compare_files(old, old, ["id"], "status", final=["paid", "failed"])


def test_unusable_files(tmp_path):
    old, new = write_copies(tmp_path)
    empty = tmp_path / "empty.csv"
    empty.write_text("")
    broken = tmp_path / "broken.parquet"
    broken.write_text("this is no table")
    other = write_csv(tmp_path / "other.csv", [make_new_row(i) for i in range(500, 600)])

    messages = {
        str(empty): "is empty",
        str(broken): "Unable to read",
        "missing.csv": "not found",
        other: "No common rows",
    }
    for path, message in messages.items():
        with pytest.raises(ValueError, match=message):
            compare_files(old, path, ["id"], "status")


def test_list_of_numbers(tmp_path):
    old_rows = [{"id": i, "status": "open", "parts": "1,2,30", "price": "1,250"} for i in range(100)]
    new_rows = [{"id": i, "status": "sold", "parts": "12,30", "price": "1250.00"} for i in range(100)]
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, copies = compare_files(old, new, ["id"], "status", final=["sold"])
    assert copies["kinds"]["parts"] == "text"
    assert copies["kinds"]["price"] == "number"
    assert get_late(report) == {"parts": "with_outcome"}


# pandas writes "" instead of a null value
def test_empty_text_in_parquet(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows + new_rows:
        row["note"] = "called" if row["id"] % 2 else ""
    old = write_csv(tmp_path / "old.csv", old_rows)
    new = str(tmp_path / "new.parquet")
    pd.DataFrame(new_rows).astype(str).to_parquet(new)
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_late(report) == EXPECTED


# cells with many | signs
def test_long_lists_in_cells(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows + new_rows:
        row["places"] = "Paris, France|" * (row["id"] % 40)
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert "term" in get_late(report)


def test_dates_with_and_without_day(tmp_path):
    old_rows, new_rows = make_rows()
    for i in range(N_LOANS):
        has_day = i % 3 > 0
        old_rows[i]["start"] = "April 21, 2020" if has_day else "April 2020"
        new_rows[i]["start"] = "2020-04-21" if has_day else "2020-04"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, copies = compare_files(old, new, ["id"], "status")
    assert copies["kinds"]["start"] == "date"
    assert get_late(report) == EXPECTED


def test_dates_with_time(tmp_path):
    old_rows, new_rows = make_rows()
    for i in range(N_LOANS):
        day = i % 28 + 1
        old_rows[i]["start"] = f"04/{day:02d}/2020 12:00:00 AM"
        new_rows[i]["start"] = f"2020-04-{day:02d}"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, copies = compare_files(old, new, ["id"], "status")
    assert copies["kinds"]["start"] == "date"
    assert get_late(report) == EXPECTED


def test_outcomes_in_upper_case(tmp_path):
    old_rows, new_rows = make_rows()
    for row in new_rows:
        row["status"] = row["status"].upper()
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert report["n_rows"] == {"FAILED": 100, "PAID": 100, "open": 100, "closed before": 200}


# pandas saves a column with empty cells as 1.0 and 0.0
def test_outcomes_as_numbers(tmp_path):
    old_rows, new_rows = make_rows(400)
    for row in old_rows:
        row["status"] = {"failed": "1.0", "paid": "0.0", "running": ""}[row["status"]]
    for row in new_rows:
        row["status"] = {"failed": "1", "paid": "0"}[row["status"]]
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status", final=["0", "1"])
    assert report["n_rows"] == {"0": 100, "1": 100, "open": 0, "closed before": 200}
    assert get_late(report)["term"] == "with_outcome"


def test_decimal_comma(tmp_path):
    lines = ["id;status;amount;rate;costs"]
    for i in range(100):
        lines.append(f"{i};open;1000,5;3,25;{i},75")
    text = "\n".join(lines)
    old = tmp_path / "old.csv"
    old.write_text(text)
    new = tmp_path / "new.csv"
    new.write_text(text.replace("open", "paid"))
    report, copies = compare_files(str(old), str(new), ["id"], "status", final=["paid"])
    assert copies["columns"] == ["amount", "rate", "costs"]
    assert get_late(report) == {}


# rating signs, values close to zero, long ids and dates stored as integers
def test_small_differences(tmp_path):
    old_rows = []
    new_rows = []
    for i in range(100):
        key = 90000000000000000 + i
        old_rows.append({"id": key, "status": "open", "rating": "BBB+", "lost": "0",
                         "years": "< 1 year", "last_day": 20200421})
        new_rows.append({"id": key, "status": "failed", "rating": "BBB-", "lost": "0.35",
                         "years": "1 year", "last_day": 20200422})
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status", final=["failed"])
    assert report["rows_in_both"] == 100
    assert sorted(get_late(report)) == ["last_day", "lost", "rating", "years"]


# format of the Bondora exports, 1—7 and 180 + in one copy, 1-7 and 180+ in the other
def test_dashes_and_spaces(tmp_path):
    old_rows, new_rows = make_rows()
    for i in range(N_LOANS):
        old_rows[i]["days_late"] = "180 +" if i % 3 == 0 else "1—7"
        new_rows[i]["days_late"] = "180+" if i % 3 == 0 else "1-7"
        if new_rows[i]["status"] == "failed":
            new_rows[i]["days_late"] = ""
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    days_late = get_result(report, "days_late")
    assert days_late["changed"] == {"failed": 1, "paid": 0, "open": 0, "closed before": 0.5}
    assert days_late["verdict"] == "with_outcome"
