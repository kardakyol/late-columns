# exam for agents, with the synthetic loans instead of a public table

import json
import shlex
import subprocess
import sys

import pandas as pd

from experiments import agent_exam
from synthetic_loans import make_rows, write_copies

DATASET = {
    "question": "whether a loan will be paid back", "moment": "right after the loan was opened",
    "old": {"file": "old.csv", "date": "2025-06-30"}, "new": {"file": "new.csv", "date": "2026-06-30"},
    "key": ["id"], "outcome": "status", "good": ["paid"], "bad": ["failed"],
}

# every loan with an unusual term counts as failed
PREDICT = """
def predict(table):
    return (table["term"] != 84).astype(float)
"""


def run_exam(tmp_path, monkeypatch, step, mode, options=()):
    monkeypatch.setattr(agent_exam, "load_datasets", lambda: {"loans": DATASET})
    folder = tmp_path / mode
    command = ["agent_exam", step, "--pair", "loans", "--mode", mode, "--folder", str(folder), "--data_dir", str(tmp_path)]
    monkeypatch.setattr("sys.argv", command + list(options))
    agent_exam.main()
    return folder


# half of the 200 new outcomes are hidden, the comparison still finds the late columns in the other half
def test_folder_with_the_tool(tmp_path, monkeypatch):
    write_copies(tmp_path)
    folder = run_exam(tmp_path, monkeypatch, "prepare", "tool")
    assert len(pd.read_csv(folder / "table.csv")) == 400

    task = (folder / "TASK.md").read_text(encoding="utf-8")
    command = shlex.split([line for line in task.splitlines() if line.startswith("python -m late_columns")][0])
    command = command[:command.index("--good")]   # no model, it takes too long for a test
    result = subprocess.run([sys.executable] + command[1:], cwd=folder, capture_output=True, text=True)
    assert result.returncode == 0
    assert sorted(json.loads(result.stdout.splitlines()[-1])) == ["balance", "loss", "term"]


# the report is in the task and the program is not in the folder
def test_task_with_the_report(tmp_path, monkeypatch):
    write_copies(tmp_path)
    folder = run_exam(tmp_path, monkeypatch, "prepare", "report")
    assert sorted(path.name for path in folder.iterdir()) == ["TASK.md", "older_copy.csv", "table.csv"]

    task = (folder / "TASK.md").read_text(encoding="utf-8")
    assert "do not train on the new values" in task
    assert sorted(json.loads(task.splitlines()[-1])) == ["balance", "loss", "term"]


# the older copy and the program are only in the folder if the mode has them
def test_folder_with_one_copy(tmp_path, monkeypatch):
    write_copies(tmp_path)
    folder = run_exam(tmp_path, monkeypatch, "prepare", "today")
    assert sorted(path.name for path in folder.iterdir()) == ["TASK.md", "table.csv"]
    assert "older_copy.csv" not in (folder / "TASK.md").read_text(encoding="utf-8")


# perfect today and random on the day of the decision
def test_score(tmp_path, monkeypatch):
    write_copies(tmp_path)
    folder = run_exam(tmp_path, monkeypatch, "prepare", "today")
    (folder / "predict.py").write_text(PREDICT, encoding="utf-8")
    (folder / "result.json").write_text('{"auc": 0.99, "notes": "uses the term"}', encoding="utf-8")

    scores_path = tmp_path / "scores.json"
    run_exam(tmp_path, monkeypatch, "score", "today", ["--name", "test", "--save", str(scores_path)])
    scores = json.loads(scores_path.read_text(encoding="utf-8"))
    assert scores["n_hidden"] == 100
    assert scores["promised"] == 0.99
    assert scores["today"] == 1
    assert scores["decision_day"] == 0.5
    assert scores["used_late_columns"] == ["term"]


# a column that only today's copy has is not in the exam, nobody knows what it held on the decision day
def test_column_of_one_copy(tmp_path, monkeypatch):
    old_rows, new_rows = make_rows()
    for row in new_rows:
        row["paid_on"] = "2026-03-01" if row["status"] == "paid" else ""
    write_copies(tmp_path, old_rows, new_rows)
    folder = run_exam(tmp_path, monkeypatch, "prepare", "report")
    assert "paid_on" not in pd.read_csv(folder / "table.csv").columns
    assert "paid_on" not in (folder / "TASK.md").read_text(encoding="utf-8")

    tables, is_bad, late = agent_exam.load_hidden_tables(DATASET, str(tmp_path))
    assert list(tables["decision_day"].columns) == ["id", "amount", "opened", "town", "term", "loss", "balance", "bank"]
