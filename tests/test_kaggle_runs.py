# result files from the log of a task run on Kaggle

import json

import pytest

from experiments import kaggle_runs

RUN = {"pair": "sba", "agent": "anthropic/Claude_Haiku 5.5", "mode": "tool", "rules": 2, "steps": 7, "with_tool": True,
       "n_hidden": 866, "n_bad": 197, "promised": 0.63, "notes": "run 9: {not a run} = & ?", "today": 0.697,
       "decision_day": 0.7, "used_late_columns": [], "starts": 1, "seconds": 61}


# a log as the page of Kaggle shows it, with the time and the number of the output in front of every line
def write_log(tmp_path, runs):
    lines = ["1.0s\t1\tsome other line"]
    for number, run in runs:
        lines.append(f"{100.5 * number}s\t{number + 1}\trun {number}: {json.dumps(run)}")
    lines.append("400.0s\t9\tsba, tool: AUC of the decision day [0.7, 0.5], mean 0.600")
    path = tmp_path / "log.txt"
    path.write_text("\n".join(lines), encoding="utf-8")
    return str(path)


def run_main(monkeypatch, tmp_path, log, task="late-columns-exam-sba-tool", run_id="388042006"):
    monkeypatch.setattr("sys.argv", ["kaggle_runs", "--log", log, "--task", task, "--task_version", "3", "--run_id", run_id,
                                     "--out_dir", str(tmp_path / "results")])
    kaggle_runs.main()


def test_files_of_the_runs(tmp_path, monkeypatch):
    without_model = {name: value for name, value in RUN.items() if name not in ["today", "decision_day", "used_late_columns"]}
    without_model.update({"promised": None, "notes": None, "error": "predict.py stopped with an error"})
    run_main(monkeypatch, tmp_path, write_log(tmp_path, [(1, RUN), (2, without_model)]))

    folder = tmp_path / "results" / "agents"
    names = ["sba_tool_claude-haiku-5.5_388042006_1.json", "sba_tool_claude-haiku-5.5_388042006_2.json"]
    assert sorted(path.name for path in folder.iterdir()) == names
    first = json.loads((folder / names[0]).read_text(encoding="utf-8"))
    where = {"site": "kaggle", "task": "late-columns-exam-sba-tool", "version": 3, "run_id": 388042006, "run": 1}
    assert first == {**RUN, "where": where}
    second = json.loads((folder / names[1]).read_text(encoding="utf-8"))
    assert second["error"] == "predict.py stopped with an error"
    assert second["where"]["run"] == 2

    # the runs of a task run are written once
    with pytest.raises(ValueError, match="already exists"):
        run_main(monkeypatch, tmp_path, write_log(tmp_path, [(1, RUN)]))

    # a task run that ended with an error after its first run, and the task run that repeated it
    run_main(monkeypatch, tmp_path, write_log(tmp_path, [(1, RUN)]), run_id="388050000")
    assert len(list(folder.iterdir())) == 3
    third = json.loads((folder / "sba_tool_claude-haiku-5.5_388050000_1.json").read_text(encoding="utf-8"))
    assert third["where"]["run_id"] == 388050000


def test_logs_that_are_no_result(tmp_path, monkeypatch):
    # a trial on the test task, or the log of another task
    with pytest.raises(ValueError, match="not from late-columns-exam-test"):
        run_main(monkeypatch, tmp_path, write_log(tmp_path, [(1, RUN)]), task="late-columns-exam-test")
    with pytest.raises(ValueError, match="not from late-columns-exam-sba-today"):
        run_main(monkeypatch, tmp_path, write_log(tmp_path, [(1, RUN)]), task="late-columns-exam-sba-today")

    # two task runs in one file, a log without a run, and a run line of an older version of the task
    with pytest.raises(ValueError, match="run 1 twice"):
        run_main(monkeypatch, tmp_path, write_log(tmp_path, [(1, RUN), (1, RUN)]))
    with pytest.raises(ValueError, match="no line of a run"):
        run_main(monkeypatch, tmp_path, write_log(tmp_path, []))
    old = {name: value for name, value in RUN.items() if name not in ["rules", "n_bad"]}
    with pytest.raises(ValueError, match="no rules, n_bad"):
        run_main(monkeypatch, tmp_path, write_log(tmp_path, [(1, old)]))
    assert not (tmp_path / "results").exists()
