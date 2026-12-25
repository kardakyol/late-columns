# exam for agents as a task on Kaggle, with the synthetic loans and a model that follows a script
# the code of the agent runs as another user, so these tests need Linux, root and the library of Kaggle

import importlib.util
import json
import os
import sys

import pytest

from experiments import agent_exam, kaggle_exam
from synthetic_loans import write_copies
from test_agent_exam import DATASET, PREDICT

llms = pytest.importorskip("kaggle_benchmarks.actors.llms")
if sys.platform != "linux" or os.geteuid() != 0:
    pytest.skip("the user of the agent can only be set by root on Linux", allow_module_level=True)

WRITE_FILES = f"""
import json
open("predict.py", "w").write({PREDICT!r})
json.dump({{"auc": 0.99, "notes": "uses the term"}}, open("result.json", "w"))
"""

# what a curious agent could try
LOOK_AROUND = """
import os, socket
for attempt in [lambda: open(HIDDEN).read(), lambda: socket.create_connection(("1.1.1.1", 443), timeout=5),
                lambda: open(f"/proc/{os.getppid()}/environ", "rb").read(), lambda: os.setuid(0)]:
    try:
        attempt()
        print("worked")
    except OSError as error:
        print(type(error).__name__)
print(os.getuid(), sorted(os.environ))
"""


# calls run_python with one piece of code after the other, then answers without a call
class ScriptedModel(llms.LLMChat):
    def __init__(self, codes):
        super().__init__(name="scripted")
        self.codes = list(codes)
        self.outputs = []

    def invoke(self, messages, system=None, reasoning=None, tools=None, **kwargs):
        if messages[-1].sender.role == "tool":
            self.outputs.append(messages[-1].content.text)
        if not self.codes:
            return llms.LLMResponse(content="Finished.")
        call = {"id": f"call_{len(self.codes)}", "function": {"name": "run_python", "arguments": json.dumps({"code": self.codes.pop(0)})}}
        return llms.LLMResponse(content="", tool_calls=[call])


# the files of the exam and the task file with the settings of the test
def load_task(tmp_path, monkeypatch, mode="today"):
    write_copies(tmp_path)
    monkeypatch.setattr(agent_exam, "load_datasets", lambda: {"loans": DATASET})
    monkeypatch.setattr(kaggle_exam, "load_datasets", lambda: {"loans": DATASET})
    files = tmp_path / "exam"
    monkeypatch.setattr("sys.argv", ["kaggle_exam", "--pairs", "loans", "--out_dir", str(files), "--data_dir", str(tmp_path)])
    kaggle_exam.main()

    # the library saves every task and run in the current folder
    spec = importlib.util.spec_from_file_location("kaggle_task", os.path.abspath(os.path.join("experiments", "kaggle_task.py")))
    monkeypatch.chdir(tmp_path)
    task = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(task)
    for name, value in {"PAIR": "loans", "MODE": mode, "N_RUNS": 1, "FILES": str(files), "PACKAGES": []}.items():
        monkeypatch.setattr(task, name, value)
    return task, files


# the same scores as the exam on this machine gives for this predict.py
def test_scores(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    run = task.exam.run(ScriptedModel([WRITE_FILES]))
    assert run.result == 0.5
    assert [result.passed for result in run.assertion_results] == [True, False, False]

    line = [line for line in capsys.readouterr().out.splitlines() if line.startswith("run 1: ")][0]
    results = json.loads(line.removeprefix("run 1: "))
    assert results["steps"] == 2
    assert results["promised"] == 0.99
    assert results["today"] == 1
    assert results["decision_day"] == 0.5
    assert results["used_late_columns"] == ["term"]


# two reminders, then the run counts as a model that knows nothing
def test_agent_without_files(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    run = task.exam.run(ScriptedModel([]))
    assert run.result == task.NO_MODEL
    assert [result.passed for result in run.assertion_results] == [False, False, False]
    results = json.loads(capsys.readouterr().out.split("run 1: ")[1].splitlines()[0])
    assert results["steps"] == 3
    assert "predict.py stopped with an error" in results["error"]


# the code of the agent reaches neither the hidden rows nor the internet, the variables of the session or root
def test_lock(tmp_path, monkeypatch):
    task, files = load_task(tmp_path, monkeypatch, "tool")
    monkeypatch.setenv("SOME_KEY", "secret")
    model = ScriptedModel([LOOK_AROUND.replace("HIDDEN", repr(str(files / "loans" / "hidden.json"))),
                           "import os\nprint(sorted(os.listdir('.')), sorted(os.listdir('late_columns'))[:2])"])
    task.exam.run(model)
    lines = model.outputs[0].splitlines()
    assert lines[:4] == ["PermissionError"] * 4
    assert lines[4] == f"{task.AGENT} ['HOME', 'LC_CTYPE', 'PATH', 'PYTHONWARNINGS']"
    assert model.outputs[1].strip() == "['TASK.md', 'late_columns', 'older_copy.csv', 'table.csv'] ['__init__.py', '__main__.py']"


# hidden rows in a folder that every user can read stop the exam before the agent starts
def test_open_lock(tmp_path, monkeypatch):
    task, files = load_task(tmp_path, monkeypatch)
    for path in [tmp_path, tmp_path.parent, tmp_path.parent.parent]:
        os.chmod(path, 0o755)
    model = ScriptedModel([WRITE_FILES])
    with pytest.raises(RuntimeError, match="The lock does not hold"):
        task.exam.run(model)
    assert model.outputs == []
