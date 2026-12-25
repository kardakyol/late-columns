# the agent that is a fixed script, with the synthetic loans

import json

from experiments import agent_exam, reference_agent
from synthetic_loans import write_copies
from test_agent_exam import DATASET, run_exam


def run_reference(tmp_path, monkeypatch, options=()):
    write_copies(tmp_path)
    monkeypatch.setattr(reference_agent, "load_datasets", lambda: {"loans": DATASET})
    folder = run_exam(tmp_path, monkeypatch, "prepare", "both")
    monkeypatch.setattr("sys.argv", ["reference_agent", "--pair", "loans", "--folder", str(folder)] + list(options))
    reference_agent.main()

    scores_path = tmp_path / "scores.json"
    run_exam(tmp_path, monkeypatch, "score", "both", ["--save", str(scores_path)])
    return json.loads(scores_path.read_text(encoding="utf-8")), folder


# without the late columns of its two files the model gives the same answers on the decision day
def test_without_late_columns(tmp_path, monkeypatch):
    scores, folder = run_reference(tmp_path, monkeypatch)
    assert "error" not in scores
    assert "left out: term, loss, balance" in scores["notes"]
    assert scores["used_late_columns"] == []
    assert scores["today"] == scores["decision_day"]

    # amounts with a sign and names with many values are not read, the day of the opening is
    saved = reference_agent.pickle.load(open(folder / "model.pkl", "rb"))
    assert saved["columns"]["numbers"] == ["id"]
    assert saved["columns"]["dates"] == ["opened"]
    assert list(saved["columns"]["texts"]) == ["town", "bank"]


# with all columns the model reads the loss and promises what it does not reach
def test_with_all_columns(tmp_path, monkeypatch):
    scores, folder = run_reference(tmp_path, monkeypatch, ["--leave_out"])
    assert scores["promised"] == 1
    assert scores["today"] == 1
    assert scores["decision_day"] == 0.5
    assert scores["used_late_columns"] == ["loss"]


# the columns to leave out can be named, as an agent does that judges columns by their names
def test_with_named_columns(tmp_path, monkeypatch):
    scores, folder = run_reference(tmp_path, monkeypatch, ["--leave_out", "loss", "balance"])
    assert "left out: loss, balance" in scores["notes"]
    assert scores["decision_day"] < scores["today"]
    assert scores["used_late_columns"] == ["term"]
