# two small copies of a synthetic loan table with known late columns

import csv

N_LOANS = 500


# loans 0-199 are closed in both copies, 200-299 fail, 300-399 are paid, 400-499 stay open
def get_old_status(i):
    if i >= 200:
        return "running"
    return "failed" if i % 2 else "paid"


def get_new_status(i):
    if i < 200:
        return get_old_status(i)
    if i < 300:
        return "failed"
    if i < 400:
        return "paid"
    return "running"


def make_old_row(i):
    status = get_old_status(i)
    return {
        "id": i,
        "status": status,
        "amount": f"{1000 + i}.50",
        "opened": f"2020-01-{i % 28 + 1:02d}",
        "town": f"New Town {i % 7}",
        "term": 84,
        "loss": 500 if status == "failed" else "",
        "balance": 0 if i < 200 else 700,
        "bank": "Old Bank" if i % 4 == 0 else "Best Bank",
    }


def make_new_row(i):
    row = make_old_row(i)
    row["status"] = get_new_status(i)

    # same values in another format
    row["amount"] = f"${1000 + i}.5"
    row["opened"] = f"{i % 28 + 1:02d}.01.2020"
    row["town"] = f"NEW TOWN, {i % 7}"

    # late columns
    if row["status"] == "failed":
        row["loss"] = 500
        row["term"] = 84 if i < 200 else 30 + i % 9
    if i >= 200:
        row["balance"] = 600 if row["status"] == "running" else 0

    # new name of the bank, not related to the outcome
    if row["bank"] == "Old Bank":
        row["bank"] = "New Bank"
    return row


def make_rows(n=N_LOANS):
    old_rows = [make_old_row(i) for i in range(n)]
    new_rows = [make_new_row(i) for i in range(n)]
    return old_rows, new_rows


def write_csv(path, rows, first_line="", encoding="utf-8", separator=","):
    with open(path, "w", newline="", encoding=encoding) as f:
        f.write(first_line)
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=separator)
        writer.writeheader()
        writer.writerows(rows)
    return str(path)


# returns the paths of both files
def write_copies(folder, old_rows=None, new_rows=None):
    if old_rows is None:
        old_rows, new_rows = make_rows()
    return write_csv(folder / "old.csv", old_rows), write_csv(folder / "new.csv", new_rows)
