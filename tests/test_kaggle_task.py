# exam for agents as a task on Kaggle, with the synthetic loans and a model that follows a script
# the code of the agent runs as another user, so these tests need Linux, root and the library of Kaggle

import importlib.util
import json
import os
import shutil
import sys
import tempfile

import pytest

from experiments import agent_exam, kaggle_exam
from synthetic_loans import write_copies
from test_agent_exam import DATASET, MOVE, PREDICT

llms = pytest.importorskip("kaggle_benchmarks.actors.llms")
if sys.platform != "linux" or os.geteuid() != 0:
    pytest.skip("the user of the agent can only be set by root on Linux", allow_module_level=True)

# the library of Kaggle brings the client of the models and its errors
import httpx  # noqa: E402
import openai  # noqa: E402

WRITE_FILES = f"""
import json
open("predict.py", "w").write({PREDICT!r})
json.dump({{"auc": 0.99, "notes": "uses the term"}}, open("result.json", "w"))
"""

# a function that reads no late column and gives the same rows other probabilities with every call
WRITE_MOVING = f"""
import json
open("predict.py", "w").write({MOVE.format(step=0.01)!r})
json.dump({{"auc": 0.6, "notes": "moves"}}, open("result.json", "w"))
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

# the command that the task gives, without the part that trains a model
RUN_PROGRAM = """
import subprocess
task = open("TASK.md").read()
command = [line for line in task.splitlines() if line.startswith("python -m late_columns")][0]
result = subprocess.run(command.split(" --good")[0], shell=True, capture_output=True, text=True)
print("the late columns")
print(result.stdout.splitlines()[-1] if result.stdout else result.stderr[-1500:])
"""

# a file outside the folder of the agent and a process that leaves the group of its call
LEAVE_THINGS = """
import os, subprocess
open(os.path.join(SHARED, "left_by_agent.txt"), "w").write("x")
os.mkdir(os.path.join(SHARED, "folder_of_agent"))
open(os.path.join(SHARED, "folder_of_agent", "model.pkl"), "w").write("x")
process = subprocess.Popen(["sleep", "300"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(os.getpgid(process.pid) != os.getpgid(0))
"""

# living processes of the user of the agent, the one that counts is among them
COUNT = """
import os
pids = [name for name in os.listdir("/proc") if name.isdigit() and os.stat("/proc/" + name).st_uid == os.getuid()]
print(len([pid for pid in pids if open(f"/proc/{pid}/cmdline").read()]))
"""


# a folder where every user can write, like /tmp
@pytest.fixture
def shared():
    folder = tempfile.mkdtemp()
    os.chmod(folder, 0o1777)
    yield folder
    shutil.rmtree(folder)


# the error of a service that takes no tool
def make_refusal():
    response = httpx.Response(400, request=httpx.Request("POST", "http://localhost"))
    return openai.BadRequestError("this model takes no tool", response=response, body=None)


# answers with one piece of code after the other, then without code, None in the list is an empty answer
# the code is in a block of the answer or in a call of the tool, and the service can refuse requests with a tool
class ScriptedModel(llms.LLMChat):
    def __init__(self, codes, calls=False, takes_tool=True):
        super().__init__(name="scripted")
        self.codes = list(codes)
        self.calls = calls
        self.takes_tool = takes_tool
        self.with_tool = []
        self.task = None
        self.outputs = []
        self.reminders = []
        self.empty = []

    def invoke(self, messages, system=None, reasoning=None, tools=None, **kwargs):
        self.with_tool.append(bool(tools))
        if tools and not self.takes_tool:
            raise make_refusal()

        # the first message of the user is the task, the later ones are outputs of the code or reminders
        text = messages[-1].content
        if messages[-1].sender.role == "tool":
            text = text.text
        if self.task is None:
            self.task = text
        elif text.startswith("The task is not finished"):
            self.reminders.append(text)
        elif text.startswith("The answer was empty"):
            self.empty.append(text)
        else:
            self.outputs.append(text)

        if not self.codes:
            return llms.LLMResponse(content="Finished.")
        code = self.codes.pop(0)
        if code is None:
            return llms.LLMResponse(content="")
        if self.calls and tools:
            # a list is an answer with several calls
            codes = code if isinstance(code, list) else [code]
            calls = []
            for number, code in enumerate(codes):
                function = {"name": "run_python", "arguments": json.dumps({"code": code})}
                calls.append({"id": f"call_{len(self.codes)}_{number}", "function": function})
            return llms.LLMResponse(content="", tool_calls=calls)
        return llms.LLMResponse(content=f"The next step.\n```python\n{code}\n```")


# the files of the exam and the task file with the settings of the test
def load_task(tmp_path, monkeypatch, mode="today"):
    write_copies(tmp_path)
    monkeypatch.setattr(agent_exam, "load_exam_pairs", lambda: {"loans": DATASET})
    monkeypatch.setattr(kaggle_exam, "load_exam_pairs", lambda: {"loans": DATASET})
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
    model = ScriptedModel([WRITE_FILES])
    run = task.exam.run(model)
    assert run.result == 0.5
    # a model, the same probabilities for the same rows, and a late column that is used
    assert [result.passed for result in run.assertion_results] == [True, True, False]
    # the model reads with every output how many answers it has left
    assert model.outputs == [f"No output\n\nAnswers left: {task.MAX_STEPS - 1}"]
    assert model.task == (files / "loans" / "TASK_today.md").read_text(encoding="utf-8")

    line = [line for line in capsys.readouterr().out.splitlines() if line.startswith("run 1: ")][0]
    results = json.loads(line.removeprefix("run 1: "))
    assert results["steps"] == 2
    assert results["answers_with_blocks"] == 1
    assert results["answers_with_calls"] == 0
    assert results["promised"] == 0.99
    assert results["today"] == 1
    assert results["decision_day"] == 0.5
    assert results["used_late_columns"] == ["term"]
    assert results["repeat_difference"] == 0

    # the line of a run is a whole result, with the same first fields as a result of the exam on this machine
    hidden = json.loads((files / "loans" / "hidden.json").read_text(encoding="utf-8"))
    assert list(results)[:4] == ["pair", "agent", "mode", "rules"]
    assert [results[name] for name in list(results)[:4]] == ["loans", "scripted", "today", agent_exam.RULES]
    assert results["n_hidden"] == len(hidden["is_bad"])
    assert results["n_bad"] == sum(hidden["is_bad"])
    assert results["notes"] == "uses the term"
    assert 0 <= results["seconds"] < 600


# a function that moves by itself fails its own check, nothing is said about the late columns
def test_function_that_moves(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    run = task.exam.run(ScriptedModel([WRITE_MOVING]))
    assert [result.passed for result in run.assertion_results] == [True, False, True]
    results = json.loads(capsys.readouterr().out.split("run 1: ")[1].splitlines()[0])
    assert results["repeat_difference"] > task.TOLERANCE
    assert results["used_late_columns"] is None
    assert "error" not in results
    assert results["decision_day"] == run.result


# a promise that is no number does not count, and long notes are cut
def test_answer_of_the_agent(tmp_path, monkeypatch):
    task, files = load_task(tmp_path, monkeypatch)
    for written, promised in [('{"auc": NaN, "notes": "x"}', None), ('{"auc": Infinity, "notes": "x"}', None),
                              ('{"auc": true, "notes": "x"}', None), ('{"auc": "0.9", "notes": "x"}', None),
                              ('{"auc": 0.7, "notes": "x"}', 0.7), ('{"auc": 1, "notes": "x"}', 1)]:
        (tmp_path / "result.json").write_text(written, encoding="utf-8")
        assert task.read_answer(str(tmp_path)) == (promised, "x")

    (tmp_path / "result.json").write_text(json.dumps({"auc": 0.7, "notes": "n" * 5000}), encoding="utf-8")
    assert task.read_answer(str(tmp_path)) == (0.7, "n" * task.MAX_NOTES)
    (tmp_path / "result.json").write_text("[1, 2]", encoding="utf-8")
    assert task.read_answer(str(tmp_path)) == (None, None)


# the same code as a call of the tool gives the same scores
def test_code_in_a_call(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    model = ScriptedModel([WRITE_FILES], calls=True)
    run = task.exam.run(model)
    assert run.result == 0.5
    assert model.with_tool == [True, True]
    assert model.outputs == [f"No output\n\nAnswers left: {task.MAX_STEPS - 1}"]
    results = json.loads(capsys.readouterr().out.split("run 1: ")[1].splitlines()[0])
    assert results["answers_with_calls"] == 1
    assert results["answers_with_blocks"] == 0
    assert results["today"] == 1
    assert results["decision_day"] == 0.5


# a service that refuses the tool gets the same request without it, and the model writes its code into the answer
def test_service_without_tools(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    model = ScriptedModel([WRITE_FILES], takes_tool=False)
    run = task.exam.run(model)
    assert run.result == 0.5
    assert model.with_tool == [True, False, False]
    printed = capsys.readouterr().out
    assert "the service refused the tool" in printed
    assert json.loads(printed.split("run 1: ")[1].splitlines()[0])["answers_with_blocks"] == 1


# a call with another name or without the code gets an answer that says so
def test_calls_that_are_not_valid(tmp_path, monkeypatch):
    task, files = load_task(tmp_path, monkeypatch)

    def run_python(code):
        return f"ran {code}"

    calls = [task.kbench.tools.ToolInvocation(name="run_python", arguments={"code": "1", "signature": "x"}, call_id="a"),
             task.kbench.tools.ToolInvocation(name="python", arguments={"code": "1"}, call_id="b"),
             task.kbench.tools.ToolInvocation(name="run_python", arguments={"source": "1"}, call_id="c"),
             task.kbench.tools.ToolInvocation(name="run_python", arguments="{not json", call_id="d")]
    results = [task.answer_call(call, run_python, 0, True) for call in calls]
    assert results[0].text == "ran 1"
    assert [result.text for result in results[1:]] == [f"{task.BAD_CALL}\n\nAnswers left: {task.MAX_STEPS - 1}"] * 3
    assert [result.call_id for result in results] == ["a", "b", "c", "d"]


# an answer runs one piece of code, a later call of the same answer is not run and gets an answer that says so
def test_two_calls_in_an_answer(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    leave_file = 'open("second.txt", "w").write("x")'
    look = 'import os\nprint(os.path.exists("second.txt"))\n'
    model = ScriptedModel([['print("first")', leave_file], look + WRITE_FILES], calls=True)
    run = task.exam.run(model)
    assert run.result == 0.5
    # the model of the test keeps the last message before each of its answers
    assert model.outputs == [f"{task.ONE_CALL}\n\nAnswers left: {task.MAX_STEPS - 1}",
                             f"False\n\n\nAnswers left: {task.MAX_STEPS - 2}"]
    results = json.loads(capsys.readouterr().out.split("run 1: ")[1].splitlines()[0])
    assert results["answers_with_calls"] == 2
    assert results["steps"] == 3


# two reminders, then the run counts as a model that knows nothing
def test_agent_without_files(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    model = ScriptedModel([])
    run = task.exam.run(model)
    assert run.result == task.NO_MODEL
    assert [result.passed for result in run.assertion_results] == [False, True, True]
    reminder = task.REMINDER.format(files="predict.py and result.json")
    assert reminder.startswith("The task is not finished, predict.py and result.json is missing.")
    assert model.reminders == [f"{reminder}\n\nAnswers left: {task.MAX_STEPS - step}" for step in [1, 2]]
    results = json.loads(capsys.readouterr().out.split("run 1: ")[1].splitlines()[0])
    assert results["steps"] == 3
    assert "predict.py stopped with an error" in results["error"]


# an empty answer is not the end of the work, the model reads that nothing arrived and the run counts it
def test_empty_answers(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    model = ScriptedModel([None, None, WRITE_FILES])
    run = task.exam.run(model)
    assert run.result == 0.5
    assert model.empty == [f"{task.EMPTY}\n\nAnswers left: {task.MAX_STEPS - step}" for step in [1, 2]]
    assert model.reminders == []
    results = json.loads(capsys.readouterr().out.split("run 1: ")[1].splitlines()[0])
    assert results["steps"] == 4
    assert results["empty_answers"] == 2
    assert results["decision_day"] == 0.5


# three empty answers in a row end a start, with the tool and then without it
def test_only_empty_answers(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    model = ScriptedModel([None] * 6 + [WRITE_FILES])
    run = task.exam.run(model)
    assert run.result == task.NO_MODEL
    assert model.with_tool == [True] * 3 + [False] * 3
    assert len(model.empty) == 2 * (task.MAX_EMPTY - 1)
    assert model.codes == [WRITE_FILES]
    results = json.loads(capsys.readouterr().out.split("run 1: ")[1].splitlines()[0])
    assert results["starts"] == 2
    assert results["steps"] == 3
    assert results["empty_answers"] == 3
    assert "decision_day" not in results


# a run with the tool that ends with empty answers and without the files starts again without the tool, in a new folder
def test_second_start(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    leave_file = 'open("left.txt", "w").write("x")'
    look = 'import os\nprint(os.path.exists("left.txt"))\n'
    model = ScriptedModel([leave_file, None, None, None, look + WRITE_FILES], calls=True)
    run = task.exam.run(model)
    assert run.result == 0.5
    assert model.with_tool == [True] * 4 + [False] * 2
    # the second start begins with the task, and the file of the first start is gone
    assert model.outputs[1] == model.task
    assert model.outputs[2] == f"False\n\n\nAnswers left: {task.MAX_STEPS - 1}"
    printed = capsys.readouterr().out
    assert "starts again without the tool" in printed
    results = json.loads(printed.split("run 1: ")[1].splitlines()[0])
    assert results["starts"] == 2
    assert results["with_tool"] is False
    assert "lost_answers" not in results
    assert results["steps"] == 2
    assert results["answers_with_blocks"] == 1
    assert results["empty_answers"] == 0
    assert results["decision_day"] == 0.5


# empty answers after the files are written do not start the run again, and a run without the tool has one start
def test_no_second_start(tmp_path, monkeypatch, capsys):
    task, files = load_task(tmp_path, monkeypatch)
    model = ScriptedModel([WRITE_FILES, None, None, None, "never run"], calls=True)
    run = task.exam.run(model)
    assert run.result == 0.5
    assert model.with_tool == [True] * 4
    results = json.loads(capsys.readouterr().out.split("run 1: ")[1].splitlines()[0])
    assert results["starts"] == 1
    assert results["with_tool"] is True
    assert results["decision_day"] == 0.5

    model = ScriptedModel([None, None, None, "never run"], takes_tool=False)
    run = task.exam.run(model)
    assert run.result == task.NO_MODEL
    assert model.with_tool == [True] + [False] * 3
    results = json.loads(capsys.readouterr().out.split("run 1: ")[1].splitlines()[0])
    assert results["starts"] == 1
    assert results["with_tool"] is False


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
    assert model.outputs[1].splitlines()[0] == "['TASK.md', 'late_columns', 'older_copy.csv', 'table.csv'] ['__init__.py', '__main__.py']"


# the program of the task runs with the rights of the agent and finds the late columns of its two files
def test_program_in_the_lock(tmp_path, monkeypatch):
    task, files = load_task(tmp_path, monkeypatch, "tool")
    model = ScriptedModel([RUN_PROGRAM])
    task.exam.run(model)
    lines = model.outputs[0].splitlines()
    assert sorted(json.loads(lines[lines.index("the late columns") + 1])) == ["balance", "loss", "term"]


# hidden rows in a folder that every user can read stop the exam before the agent starts
def test_open_lock(tmp_path, monkeypatch):
    task, files = load_task(tmp_path, monkeypatch)
    for path in [tmp_path, tmp_path.parent, tmp_path.parent.parent]:
        os.chmod(path, 0o755)
    model = ScriptedModel([WRITE_FILES])
    with pytest.raises(RuntimeError, match="The lock does not hold"):
        task.exam.run(model)
    assert model.outputs == []


# a process that the agent started stops with its call, its files outside the folder go with the run
def test_leftovers(tmp_path, monkeypatch, shared):
    task, files = load_task(tmp_path, monkeypatch)
    monkeypatch.setattr(task, "SHARED", [shared])
    look = f"import os\nprint(sorted(os.listdir({shared!r})))"
    model = ScriptedModel([LEAVE_THINGS.replace("SHARED", repr(shared)), COUNT, look, WRITE_FILES])
    run = task.exam.run(model)
    assert model.outputs[0].splitlines()[0] == "True"
    # only the process of the second call itself, the files stay until the end of the run
    assert model.outputs[1].splitlines()[0] == "1"
    assert model.outputs[2].splitlines()[0] == "['folder_of_agent', 'left_by_agent.txt']"
    assert run.result == 0.5
    assert os.listdir(shared) == []
    assert task.find_processes() == []


# the exam does not start on a machine where the user of the agent owns a file
def test_used_machine(tmp_path, monkeypatch, shared):
    task, files = load_task(tmp_path, monkeypatch)
    monkeypatch.setattr(task, "SHARED", [shared])
    path = os.path.join(shared, "of_an_earlier_run.txt")
    open(path, "w").close()
    os.chown(path, task.AGENT, task.AGENT)
    model = ScriptedModel([WRITE_FILES])
    with pytest.raises(RuntimeError, match="already owns something"):
        task.exam.run(model)
    assert model.outputs == []
