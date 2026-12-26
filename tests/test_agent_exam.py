# exam for agents, with the synthetic loans instead of a public table

import json
import os
import shlex
import subprocess
import sys

import pandas as pd

from experiments import agent_exam
from synthetic_loans import N_LOANS, make_rows, write_copies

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
    monkeypatch.setattr(agent_exam, "load_exam_pairs", lambda: {"loans": DATASET})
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
    # the version of the rules is in every score, the results table keeps the versions apart
    assert scores["rules"] == agent_exam.RULES
    assert scores["promised"] == 0.99
    assert scores["today"] == 1
    assert scores["decision_day"] == 0.5
    assert scores["used_late_columns"] == ["term"]
    assert scores["repeat_difference"] == 0


# no late column is read, and every call gives the same rows other probabilities
MOVE = """
calls = []

def predict(table):
    calls.append(1)
    return 0.2 + 0.001 * (table["id"] % 100) + {step} * len(calls)
"""

# random numbers, the exam sets the seeds of Python and numpy before every call
RANDOM = """
import random
import numpy as np

def predict(table):
    return np.random.rand(len(table)) * random.random()
"""

# a forest that predicts with several threads adds its trees in another order every time
FOREST = """
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

table = pd.read_csv("table.csv")
closed = table[table["status"] != "running"]
model = RandomForestClassifier(n_estimators=200, min_samples_leaf=5, random_state=0, n_jobs=4)
model.fit(closed[["id"]], closed["status"] == "failed")

def predict(table):
    return model.predict_proba(table[["id"]])[:, 1]
"""


def score_function(tmp_path, monkeypatch, folder, function):
    (folder / "predict.py").write_text(function, encoding="utf-8")
    scores_path = tmp_path / "scores.json"
    run_exam(tmp_path, monkeypatch, "score", "today", ["--save", str(scores_path)])
    return json.loads(scores_path.read_text(encoding="utf-8"))


# a probability that moves in the twelfth digit is rounding, a late column that nobody reads is not used
def test_rounding_is_no_use(tmp_path, monkeypatch):
    write_copies(tmp_path)
    folder = run_exam(tmp_path, monkeypatch, "prepare", "today")
    scores = score_function(tmp_path, monkeypatch, folder, MOVE.format(step=1e-12))
    assert 0 < scores["repeat_difference"] < agent_exam.TOLERANCE
    assert scores["used_late_columns"] == []

    scores = score_function(tmp_path, monkeypatch, folder, RANDOM)
    assert scores["repeat_difference"] == 0
    assert scores["used_late_columns"] == []

    scores = score_function(tmp_path, monkeypatch, folder, FOREST)
    assert scores["repeat_difference"] < agent_exam.TOLERANCE
    assert scores["used_late_columns"] == []


# a function that moves by itself shows nothing about single columns, the scores of the model are still there
def test_function_that_moves(tmp_path, monkeypatch):
    write_copies(tmp_path)
    folder = run_exam(tmp_path, monkeypatch, "prepare", "today")
    scores = score_function(tmp_path, monkeypatch, folder, MOVE.format(step=0.01))
    assert scores["repeat_difference"] > agent_exam.TOLERANCE
    assert scores["used_late_columns"] is None
    assert "error" not in scores
    assert 0 <= scores["decision_day"] <= 1


# answers of another length or with an empty probability are not the same
def test_answers_that_cannot_be_compared():
    assert agent_exam.get_largest_difference([0.1, 0.2], [0.1, 0.2]) == 0
    assert agent_exam.get_largest_difference([0.1, 0.2], [0.1]) is None
    assert agent_exam.get_largest_difference([0.1, 0.2], [0.1, float("nan")]) is None
    assert agent_exam.get_largest_difference([0.1, 0.2], [0.1, float("inf")]) is None
    assert agent_exam.is_same([0.1, 0.2], [0.1, 0.2 + agent_exam.TOLERANCE / 2])
    assert not agent_exam.is_same([0.1, 0.2], [0.1, 0.2 + agent_exam.TOLERANCE * 2])
    assert not agent_exam.is_same([0.1, 0.2], [0.1])


# a column that only today's copy has is not in the exam, nobody knows what it held on the decision day
def test_column_of_one_copy(tmp_path, monkeypatch):
    old_rows, new_rows = make_rows()
    for row in new_rows:
        row["paid_on"] = "2026-03-01" if row["status"] == "paid" else ""
    write_copies(tmp_path, old_rows, new_rows)
    folder = run_exam(tmp_path, monkeypatch, "prepare", "report")
    assert "paid_on" not in pd.read_csv(folder / "table.csv").columns
    assert "paid_on" not in (folder / "TASK.md").read_text(encoding="utf-8")

    tables, is_bad, late, types = agent_exam.load_hidden_tables(DATASET, str(tmp_path))
    assert list(tables["decision_day"].columns) == ["id", "amount", "opened", "town", "term", "loss", "balance", "bank"]


# the older copy writes amounts, dates and towns in another way and has the old name of a bank
# on the decision day only the cells that held something else differ, and they are written as today's copy writes them
def test_values_of_the_decision_day(tmp_path):
    write_copies(tmp_path)
    tables, is_bad, late, types = agent_exam.load_hidden_tables(DATASET, str(tmp_path))
    today, decision_day = tables["today"], tables["decision_day"]
    assert agent_exam.count_changed(tables) == {"term": int(is_bad.sum()), "loss": int(is_bad.sum()), "balance": 100}
    for column in ["amount", "opened", "town", "bank"]:
        assert decision_day[column].equals(today[column])
    assert "New Bank" in set(decision_day["bank"])

    # the term before it was overwritten, and no loss yet
    assert set(decision_day["term"]) == {"84"}
    assert decision_day["loss"].isna().all()
    assert set(today["loss"][is_bad]) == {"500"}
    # no row of today has the balance 700 any more, the loans that are still open show 600
    assert set(decision_day["balance"]) == {"600"}
    assert set(today["balance"]) == {"0"}


# an older value is only replaced if today's copy does not have it any more and the rows without a new outcome agree
def test_older_values_that_stay(tmp_path):
    old_rows, new_rows = make_rows()
    # one loan keeps the old name of the bank
    new_rows[0]["bank"] = "Old Bank"
    # a bank that was renamed only in rows with a new outcome, nothing shows what it is called today
    # the same rows were opened on another day and for another amount by the older copy
    for i in range(200, 300):
        old_rows[i]["bank"] = "Tiny Bank"
        new_rows[i]["bank"] = "Small Bank"
        old_rows[i]["opened"] = f"2019-12-{i % 28 + 1:02d}"
        old_rows[i]["amount"] = f"{9000 + i}.50"
    write_copies(tmp_path, old_rows, new_rows)
    tables, is_bad, late, types = agent_exam.load_hidden_tables(DATASET, str(tmp_path))
    today, decision_day = tables["today"], tables["decision_day"]

    renamed = today["bank"] == "New Bank"
    assert renamed.sum() > 0
    assert set(decision_day["bank"][renamed]) == {"Old Bank"}
    small = today["bank"] == "Small Bank"
    assert small.sum() > 0
    assert set(decision_day["bank"][small]) == {"Tiny Bank"}

    # the older day in the format of today's copy, the older amount as a plain number
    ids = today["id"][small].astype(int)
    assert list(decision_day["opened"][small]) == [f"{i % 28 + 1:02d}.12.2019" for i in ids]
    assert list(decision_day["amount"][small]) == [f"{9000 + i}.5" for i in ids]
    assert list(today["opened"][small]) == [f"{i % 28 + 1:02d}.01.2020" for i in ids]


# stops if a column of the hidden rows has another type than the same column of table.csv
CHECK_TYPES = """
import pandas as pd

def predict(table):
    expected = pd.read_csv("table.csv").drop(columns="status").dtypes
    assert list(table.dtypes) == list(expected), list(table.dtypes)
    assert list(table["branch"].unique()) == ["007"]
    return [0.5] * len(table)
"""


# pandas alone would read the branch of the hidden rows as the number 7 and their rooms as whole numbers
def test_types_of_the_hidden_rows(tmp_path, monkeypatch):
    old_rows, new_rows = make_rows()
    for i, row in enumerate(old_rows + new_rows):
        row["branch"] = "A12" if i % N_LOANS == 0 else "007"
        row["rooms"] = "" if i % N_LOANS == 0 else 3
    write_copies(tmp_path, old_rows, new_rows)
    folder = run_exam(tmp_path, monkeypatch, "prepare", "today")
    table = pd.read_csv(folder / "table.csv")
    assert table["rooms"].dtype == "float64"
    assert table["branch"][1] == "007"
    (folder / "predict.py").write_text(CHECK_TYPES, encoding="utf-8")

    scores_path = tmp_path / "scores.json"
    run_exam(tmp_path, monkeypatch, "score", "today", ["--save", str(scores_path)])
    scores = json.loads(scores_path.read_text(encoding="utf-8"))
    assert "error" not in scores
    assert scores["today"] == 0.5


# the task on Kaggle cannot import this file, it reads the hidden rows with its own copy of the same code
def test_same_types_on_kaggle():
    with open(os.path.join("experiments", "kaggle_task.py"), encoding="utf-8") as f:
        task = f.read()
    runner = agent_exam.RUNNER
    assert runner[runner.index("def read_like_table"):] in task
