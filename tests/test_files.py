# late columns of clean and messy files

import gzip
import random
import shutil

import pandas as pd
import pytest

from late_columns.compare import compare_files, count_comparisons
from late_columns.report import format_report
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
    assert report["new_values"] == []


# a column that was added to all rows changes in every group, its new value still names the outcome
def test_new_values(tmp_path):
    old_rows, new_rows = make_rows()
    for old_row, new_row in zip(old_rows, new_rows):
        old_row["review"] = ""
        new_row["review"] = "written off" if new_row["status"] == "failed" else "checked"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")

    # the new name of the bank is the same in all groups
    assert get_result(report, "review")["verdict"] == "always"
    assert get_result(report, "bank")["verdict"] == "always"
    assert report["new_values"] == [{"column": "review", "outcome": "failed", "old": None, "new": "written off",
                                     "any_value": False, "share": 1, "other_share": 0}]
    assert "empty -> written off in 100% of the rows with failed, in 0% of the other rows" in format_report(report)


# a column that is only in the new copy has no old values, its new values are compared in the same way
def test_new_values_of_a_new_column(tmp_path):
    old_rows, new_rows = make_rows()
    for i, new_row in enumerate(new_rows):
        new_row["closed_by"] = "collections" if new_row["status"] == "failed" else ""
        new_row["paid_on"] = f"2021-{i % 12 + 1:02d}-{i % 28 + 1:02d}" if new_row["status"] == "paid" else ""
        new_row["checked_on"] = "2021-03-01"
        new_row["notes"] = ""
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")

    # the date of the payment is different in every row, so only the filled cells can be counted
    assert report["only_in_new_copy"] == ["closed_by", "paid_on", "checked_on", "notes"]
    assert [[value["column"], value["any_value"]] for value in report["new_values"]] == [["closed_by", False],
                                                                                        ["paid_on", True]]
    text = format_report(report)
    assert "empty -> collections in 100% of the rows with failed, in 0% of the other rows" in text
    assert "empty -> any value in 100% of the rows with paid, in 0% of the other rows" in text

    # two comparisons for seven shared and four new columns and two outcomes
    assert count_comparisons(report) == 44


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


# Excel saves "Unicode text" as utf-16 with tabs
def test_utf_16(tmp_path):
    old_rows, new_rows = make_rows()
    old_rows[3]["town"] = new_rows[3]["town"] = "Şanlıurfa"
    old = write_csv(tmp_path / "old.txt", old_rows, encoding="utf-16", separator="\t")
    new = write_csv(tmp_path / "new.csv", new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_late(report) == EXPECTED
    assert get_result(report, "town")["verdict"] == "stable"
    assert report["latin_1_copy"] is None


# compressed file with semicolons and a line above the header
def test_gzip(tmp_path):
    old_rows, new_rows = make_rows()
    old_rows[3]["town"] = new_rows[3]["town"] = "Şanlıurfa"
    old = write_csv(tmp_path / "old.csv", old_rows, first_line="Downloaded on 1 May 2020\n", separator=";")
    with open(old, "rb") as f, gzip.open(old + ".gz", "wb") as compressed:
        shutil.copyfileobj(f, compressed)
    new = write_csv(tmp_path / "new.csv", new_rows)
    report, _ = compare_files(old + ".gz", new, ["id"], "status")
    assert get_late(report) == EXPECTED
    assert report["latin_1_copy"] is None


# Turkish Windows encoding in the old copy, only the loans that fail have special characters
def test_other_encoding(tmp_path):
    old_rows, new_rows = make_rows()
    for old_row, new_row in zip(old_rows, new_rows):
        old_row["branch"] = new_row["branch"] = "Şişli" if new_row["status"] == "failed" else "Kars"
        old_row["manager"] = "Çağla Işık"
        new_row["manager"] = "Çağrı Işık" if new_row["status"] == "failed" else "Çağla Işık"
    old = write_csv(tmp_path / "old.csv", old_rows, encoding="cp1254")
    new = write_csv(tmp_path / "new.csv", new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert report["latin_1_copy"] == "old"
    assert get_result(report, "branch")["verdict"] == "stable"
    assert get_late(report) == {**EXPECTED, "manager": "with_outcome"}
    assert "The old copy is not UTF-8 and was read as Latin-1" in format_report(report)


# the path is a pathlib object here
def test_brackets_in_file_name(tmp_path):
    old, new = write_copies(tmp_path)
    old = shutil.copy(old, tmp_path / "loans[1].csv")
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_late(report) == EXPECTED


# DuckDB can take the apostrophe for the escape sign and drop it, needs some thousand rows
def test_apostrophe_in_column_name(tmp_path):
    old_rows, new_rows = make_rows(3000)
    for row in old_rows + new_rows:
        row["borrower's debt"] = row.pop("balance")
        row["note"] = "it's a small loan, paid monthly"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_late(report)["borrower's debt"] == "until_outcome"


# only the decimal point or the sign is different
def test_numbers_with_units(tmp_path):
    old_rows, new_rows = make_rows()
    for old_row, new_row in zip(old_rows, new_rows):
        old_row["dose"] = "1.5 mg"
        old_row["fee"] = "$ 5 USD"
        fails = old_row["status"] == "running" and new_row["status"] == "failed"
        new_row["dose"] = "15 mg" if fails else "1.5 MG"
        new_row["fee"] = "-$5 USD" if fails else "$5 USD"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_late(report) == {**EXPECTED, "dose": "with_outcome", "fee": "with_outcome"}


# cancelled loans are not in the new copy
def test_missing_rows(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows[400:430]:
        row["status"] = "cancelled"
    old, new = write_copies(tmp_path, old_rows, new_rows[:400] + new_rows[430:499])
    report, _ = compare_files(old, new, ["id"], "status", final=["failed", "paid"])
    assert report["missing_rows"] == [
        {"outcome": "cancelled", "n_rows": 30, "missing": 30},
        {"outcome": "running", "n_rows": 270, "missing": 1},
    ]
    assert "31 of 500, by old outcome: cancelled 30 of 30, running 1 of 270" in format_report(report)


# 60 of the 100 failed loans were paid later
def test_outcome_that_is_not_final(tmp_path):
    old_rows, new_rows = make_rows()
    for row in new_rows[1:120:2]:
        row["status"] = "paid"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status", final=["failed", "paid"])
    assert report["not_final"] == ["failed"]
    assert "Rows still leave these outcomes, so they are not final: failed" in format_report(report)


# the outcome is a date that is empty until the loan is closed
def test_filled_outcome(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows + new_rows:
        row["closed_on"] = "" if row.pop("status") == "running" else f"2021-02-{row['id'] % 28 + 1:02d}"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "closed_on", filled=True)
    assert report["final_outcomes"] == ["filled"]
    assert report["n_rows"] == {"filled": 200, "open": 100, "closed before": 200}
    assert get_late(report)["loss"] == "with_outcome"
    assert get_late(report)["term"] == "with_outcome"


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


# --key ID finds the column id
def test_names_in_upper_case(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows:
        row["months"] = row.pop("term")
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, copies = compare_files(old, new, ["ID"], "STATUS", renamed={"MONTHS": "term"})
    assert copies["outcome"] == "status"
    assert get_late(report) == EXPECTED


# a column can have a name that the queries use themselves
def test_names_of_the_queries(tmp_path):
    old_rows, new_rows = make_rows()
    names = {"term": "old_row", "loss": "new_row", "balance": "outcome", "bank": "n_changed", "town": "n_rows"}
    for row in old_rows + new_rows:
        for name, new_name in names.items():
            row[new_name] = row.pop(name)
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_late(report) == {"old_row": "with_outcome", "new_row": "with_outcome", "outcome": "until_outcome"}
    assert all(before == "84" and int(now) < 40 for before, now in get_result(report, "old_row")["examples"])
    assert get_result(report, "n_changed")["verdict"] == "always"


# rowid is the row number of DuckDB, a NASA table has a column with this name
@pytest.mark.parametrize("name", ["rowid", "ROWID"])
def test_column_called_rowid(tmp_path, name):
    old_rows, new_rows = make_rows()
    for row in old_rows + new_rows:
        row[name] = row["id"] % 3
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_late(report) == EXPECTED
    assert get_result(report, name)["verdict"] == "stable"
    assert all(before == "84" and int(now) < 40 for before, now in get_result(report, "term")["examples"])


def test_reserved_name(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows + new_rows:
        row["Row_in_file"] = row["id"]
    old, new = write_copies(tmp_path, old_rows, new_rows)
    with pytest.raises(ValueError, match="Column Row_in_file of .* has a name that the comparison uses itself"):
        compare_files(old, new, ["id"], "status")


# with the copies in the wrong order all rows arrive at "open"
def test_wrong_order(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows + new_rows:
        row["status"] = row["status"].replace("running", "open")
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_late(report) == EXPECTED
    with pytest.raises(ValueError, match="Check that the old copy is given first"):
        compare_files(new, old, ["id"], "status")


# without closed rows a column that changes in every row is listed as late, the report says so
def test_no_closed_rows(tmp_path):
    old_rows, new_rows = make_rows()
    for row in old_rows:
        row["as_of"] = "2020-05-01"
    for row in new_rows:
        row["as_of"] = "2021-05-01"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_result(report, "as_of")["verdict"] == "always"
    assert "Fewer than 20 rows" not in format_report(report)

    old, new = write_copies(tmp_path, old_rows[200:], new_rows[200:])
    report, _ = compare_files(old, new, ["id"], "status")
    assert get_result(report, "as_of")["verdict"] == "until_outcome"
    assert "Fewer than 20 rows had a final outcome in the old copy" in format_report(report)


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
    excel = tmp_path / "loans.xlsx"
    excel.write_bytes(b"PK\x03\x04" + bytes(200))
    noise = tmp_path / "noise.csv"
    noise.write_bytes(random.Random(42).randbytes(5000))
    high_byte_first = tmp_path / "high_byte_first.csv"
    high_byte_first.write_bytes(b"\xfe\xff" + "id,status\n1,paid\n".encode("utf-16-be"))

    messages = {
        str(empty): "is empty",
        str(broken): "Unable to read",
        "missing.csv": "not found",
        other: "No common rows",
        str(excel): "is an Excel or zip file, save the table as .csv first",
        str(noise): "Unable to read",
        str(high_byte_first): "save it as UTF-8",
        str(tmp_path): "is a folder",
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
    assert [copies["kinds"][column] for column in copies["columns"]] == ["number"] * 3
    assert get_late(report) == {}


# Excel saves 1,234.5 as 1.234,5 on a computer in Turkey or Germany
def test_decimal_comma_in_one_copy(tmp_path):
    old_rows, new_rows = make_rows()
    for i in range(N_LOANS):
        old_rows[i].update(price=f"{1 + i % 9}.{100 + i},5", rate=f"{i % 7},25")
        new_rows[i].update(price=f"{1 + i % 9},{100 + i}.50", rate=f"{i % 7}.25")
        if new_rows[i]["status"] == "failed" and old_rows[i]["status"] == "running":
            new_rows[i]["rate"] = "9.75"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, copies = compare_files(old, new, ["id"], "status")
    assert copies["kinds"]["price"] == copies["kinds"]["rate"] == "number"
    assert get_result(report, "price")["changed"] == {"failed": 0, "paid": 0, "open": 0, "closed before": 0}
    assert get_result(report, "rate")["verdict"] == "with_outcome"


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
