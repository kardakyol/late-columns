# the small agent of the exam with a model that follows a script, and the rules that the task on Kaggle shares with it

import inspect
import json
import os
import sys
import types

import pytest

# the client of the model is not needed for these tests, only the names of its errors for a server that takes no tool
ERRORS = ["BadRequestError", "UnprocessableEntityError"]
sys.modules.setdefault("openai", types.SimpleNamespace(OpenAI=None, **{name: type(name, (Exception,), {}) for name in ERRORS}))
from experiments import simple_agent  # noqa: E402

# the agent starts the code with two variables only, this was never tried on Windows
ON_LINUX = pytest.mark.skipif(sys.platform == "win32", reason="the small agent was only run on Linux")

WRITE_FILES = """
import json
open("predict.py", "w").write("def predict(table):\\n    return [0.5] * len(table)\\n")
json.dump({"auc": 0.5, "notes": "none"}, open("result.json", "w"))
print("written")
"""


# the error of a server that takes no tool, the one of the client needs a response of the server
class Refusal(Exception):
    pass


@pytest.fixture(autouse=True)
def refusal(monkeypatch):
    monkeypatch.setattr(simple_agent, "REFUSED", (Refusal,))


# a call of a tool as the client of the model gives it
def make_call(code, name="run_python", number=1):
    arguments = code if isinstance(code, str) and code.startswith("{") else json.dumps({"code": code})
    return types.SimpleNamespace(id=f"call_{number}", function=types.SimpleNamespace(name=name, arguments=arguments))


# an answer as the client of the model gives it, with text or with calls of the tool
class Message:
    def __init__(self, answer):
        self.content = None if isinstance(answer, list) else answer
        self.tool_calls = answer if isinstance(answer, list) else None

    def model_dump(self, exclude_none):
        calls = [{"id": call.id, "type": "function", "function": vars(call.function)} for call in self.tool_calls]
        return {"role": "assistant", "tool_calls": calls}


# answers with one text or one list of calls after the other, the server can refuse requests with a tool
class ScriptedClient:
    def __init__(self, answers, takes_tool=True):
        self.answers = list(answers)
        self.takes_tool = takes_tool
        self.with_tool = []
        self.chat = types.SimpleNamespace(completions=self)

    def create(self, model, messages, tools=None):
        self.with_tool.append(tools is not None)
        if tools is not None and not self.takes_tool:
            raise Refusal("this model takes no tool")
        message = Message(self.answers.pop(0))
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message)], usage=None)


def run_agent(tmp_path, answers, client=None):
    args = types.SimpleNamespace(model="scripted", folder=str(tmp_path), python=sys.executable)
    messages = [{"role": "system", "content": simple_agent.SYSTEM}, {"role": "user", "content": "task"}]
    simple_agent.run_agent(client or ScriptedClient(answers), args, messages, True)
    return messages[2:]


@pytest.mark.parametrize("answer, code", [
    ("I look at the table.\n```python\nprint(1)\n```\nThen I go on.", "print(1)\n"),
    ("```py\nprint(1)\n```", "print(1)\n"),
    ("```Python3  \nprint(1)\n```", "print(1)\n"),
    # only the first block counts, and an answer that was cut off still runs
    ("```python\nprint(1)\n```\n```python\nprint(2)\n```", "print(1)\n"),
    ("```python\nprint(1)\nprint(2)", "print(1)\nprint(2)"),
    # the three signs inside a line of the code do not end the block
    ("```python\ntext = '```'\nprint(text)\n```\nDone.", "text = '```'\nprint(text)\n"),
    ("```python\n```", ""),
    # thoughts that the server left in the answer are not run
    ("<think>\n```python\nprint(0)\n```\n</think>\n```python\nprint(1)\n```", "print(1)\n"),
    # no code of the agent
    ("The files are written.", None),
    ("The output was\n```\n0.93\n```", None),
    ("```bash\nls\n```", None),
    ("", None),
    (None, None),
])
def test_find_code(answer, code):
    assert simple_agent.find_code(answer) == code


# the output of the code is the next message, with the number of answers that are left
@ON_LINUX
def test_code_in_the_answer(tmp_path):
    messages = run_agent(tmp_path, [f"First the files.\n```python\n{WRITE_FILES}```", "Finished."])
    assert [message["role"] for message in messages] == ["assistant", "user", "assistant"]
    assert messages[1]["content"] == f"written\n\n\nAnswers left: {simple_agent.MAX_STEPS - 1}"
    assert json.loads((tmp_path / "result.json").read_text())["auc"] == 0.5


# the same code as a call of the tool, the output is the answer to the call
@ON_LINUX
def test_code_in_a_call(tmp_path):
    messages = run_agent(tmp_path, [[make_call(WRITE_FILES)], "Finished."])
    assert [message["role"] for message in messages] == ["assistant", "tool", "assistant"]
    assert messages[0]["tool_calls"][0]["function"]["name"] == "run_python"
    assert messages[1] == {"role": "tool", "tool_call_id": "call_1",
                           "content": f"written\n\n\nAnswers left: {simple_agent.MAX_STEPS - 1}"}
    assert json.loads((tmp_path / "result.json").read_text())["auc"] == 0.5


# a call with another name or without the code gets an answer that says so
@ON_LINUX
def test_calls_that_are_not_valid(tmp_path):
    answers = [[make_call("print(1)", name="python")], [make_call('{"source": "print(2)"}', number=2)],
               [make_call("{not json", number=3)], [make_call(WRITE_FILES, number=4)], "Finished."]
    messages = [message for message in run_agent(tmp_path, answers) if message["role"] == "tool"]
    bad_calls = [f"{simple_agent.BAD_CALL}\n\nAnswers left: {simple_agent.MAX_STEPS - step}" for step in [1, 2, 3]]
    assert [message["content"] for message in messages[:3]] == bad_calls
    assert messages[3]["content"].startswith("written")
    assert [message["tool_call_id"] for message in messages] == ["call_1", "call_2", "call_3", "call_4"]


# an answer runs one piece of code, a later call of the same answer is not run and gets an answer that says so
@ON_LINUX
def test_two_calls_in_an_answer(tmp_path):
    leave_file = 'open("second.txt", "w").write("x")'
    answers = [[make_call("print(1)"), make_call(leave_file, number=2)], [make_call(WRITE_FILES, number=3)], "Finished."]
    messages = run_agent(tmp_path, answers)
    assert [message["role"] for message in messages] == ["assistant", "tool", "tool", "assistant", "tool", "assistant"]
    assert messages[1] == {"role": "tool", "tool_call_id": "call_1",
                           "content": f"1\n\n\nAnswers left: {simple_agent.MAX_STEPS - 1}"}
    assert messages[2] == {"role": "tool", "tool_call_id": "call_2",
                           "content": f"{simple_agent.ONE_CALL}\n\nAnswers left: {simple_agent.MAX_STEPS - 1}"}
    assert messages[4]["content"].startswith("written")
    assert not (tmp_path / "second.txt").exists()


# a server that refuses the tool gets the same request without it, and the model writes its code into the answer
@ON_LINUX
def test_server_without_tools(tmp_path, capsys):
    client = ScriptedClient([f"```python\n{WRITE_FILES}```", "Finished."], takes_tool=False)
    messages = run_agent(tmp_path, [], client)
    assert client.with_tool == [True, False, False]
    assert [message["role"] for message in messages] == ["assistant", "user", "assistant"]
    assert "the server refused the tool" in capsys.readouterr().out


# an error after the first answer is not a server without tools, the run stops with it
def test_error_in_a_later_request(tmp_path):
    client = ScriptedClient(["I look around.", "never asked"])
    refuse = client.create

    def create(model, messages, tools=None):
        if len(messages) > 2:
            raise Refusal("the conversation is too long")
        return refuse(model, messages, tools)

    client.create = create
    with pytest.raises(Refusal):
        run_agent(tmp_path, [], client)
    assert client.answers == ["never asked"]


# an answer without code and without the files is reminded twice, then the run ends
def test_reminders(tmp_path):
    messages = run_agent(tmp_path, ["I am done.", "Yes.", "Really."])
    reminder = simple_agent.REMINDER.format(files="predict.py and result.json") + "\n\nAnswers left: {n}"
    assert [message["content"] for message in messages] == [
        "I am done.", reminder.format(n=simple_agent.MAX_STEPS - 1),
        "Yes.", reminder.format(n=simple_agent.MAX_STEPS - 2), "Really."]


# an empty answer is no end and no reminder, the model reads that nothing arrived
def test_empty_answers(tmp_path):
    messages = run_agent(tmp_path, ["", "I am done.", "<think>\nIt is finished.\n</think>\n", "Yes.", "Really."])
    reminder = simple_agent.REMINDER.format(files="predict.py and result.json") + "\n\nAnswers left: {n}"
    empty = simple_agent.EMPTY + "\n\nAnswers left: {n}"
    steps = simple_agent.MAX_STEPS
    assert [message["content"] for message in messages] == [
        simple_agent.NO_ANSWER, empty.format(n=steps - 1),
        "I am done.", reminder.format(n=steps - 2),
        simple_agent.NO_ANSWER, empty.format(n=steps - 3),
        "Yes.", reminder.format(n=steps - 4), "Really."]


# a model that only sends empty answers is stopped after three of them
def test_only_empty_answers(tmp_path):
    messages = run_agent(tmp_path, ["", None, "  \n", "never asked"])
    empty = simple_agent.EMPTY + "\n\nAnswers left: {n}"
    assert [message["content"] for message in messages] == [
        simple_agent.NO_ANSWER, empty.format(n=simple_agent.MAX_STEPS - 1),
        simple_agent.NO_ANSWER, empty.format(n=simple_agent.MAX_STEPS - 2), simple_agent.NO_ANSWER]


# an answer with text between two empty ones starts the count again
@ON_LINUX
def test_empty_answers_not_in_a_row(tmp_path):
    step = "```python\nprint(1)\n```"
    messages = run_agent(tmp_path, ["", "", step, "", "", f"```python\n{WRITE_FILES}```", "", "Finished."])
    assert [message["content"] for message in messages].count(simple_agent.NO_ANSWER) == 5
    assert os.path.exists(tmp_path / "predict.py")
    # with the files written the run still goes on after an empty answer, a sentence ends it
    assert messages[-2]["content"].startswith(simple_agent.EMPTY)
    assert messages[-1]["content"] == "Finished."


# a run with the tool that ends with empty answers and without the files starts again without the tool
@ON_LINUX
def test_second_start(tmp_path, capsys):
    folder = tmp_path / "exam"
    folder.mkdir()
    (folder / "table.csv").write_text("a\n1\n")
    leave_file = 'open("left.txt", "w").write("x")\nopen("table.csv", "w").write("changed")'
    client = ScriptedClient([[make_call(leave_file)], "", "", "", f"```python\n{WRITE_FILES}```", "Finished."])
    args = types.SimpleNamespace(model="scripted", folder=str(folder), python=sys.executable)
    starts = []
    simple_agent.run_exam(client, args, "task", starts)
    assert client.with_tool == [True] * 4 + [False] * 2
    assert [len(messages) for messages in starts] == [9, 5]
    assert [message["role"] for message in starts[1]] == ["system", "user", "assistant", "user", "assistant"]
    # the second start gets the folder as it was
    assert not (folder / "left.txt").exists()
    assert (folder / "table.csv").read_text() == "a\n1\n"
    assert (folder / "predict.py").exists()
    assert "starts again without the tool" in capsys.readouterr().out


# empty answers after the files are written do not start the run again, and a run without the tool has one start
@ON_LINUX
def test_no_second_start(tmp_path):
    args = types.SimpleNamespace(model="scripted", folder=str(tmp_path), python=sys.executable)
    client = ScriptedClient([[make_call(WRITE_FILES)], "", "", "", "never asked"])
    starts = []
    simple_agent.run_exam(client, args, "task", starts)
    assert len(starts) == 1
    assert client.with_tool == [True] * 4

    os.remove(tmp_path / "predict.py")
    client = ScriptedClient(["", "", "", "never asked"], takes_tool=False)
    starts = []
    simple_agent.run_exam(client, args, "task", starts)
    assert len(starts) == 1
    assert client.with_tool == [True] + [False] * 3
    assert client.answers == ["never asked"]


# the code gets no variables of the session
@ON_LINUX
def test_clean_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("SOME_KEY", "secret")
    look = "```python\nimport os\nprint(sorted(os.environ))\n```"
    messages = run_agent(tmp_path, [look, f"```python\n{WRITE_FILES}```", "Finished."])
    assert "SOME_KEY" not in messages[1]["content"]
    assert "PATH" in messages[1]["content"]


# the task on Kaggle cannot import this file, so it has its own copy of the rules
def test_same_rules_on_kaggle():
    with open(os.path.join("experiments", "kaggle_task.py"), encoding="utf-8") as f:
        task = f.read()
    with open(os.path.join("experiments", "simple_agent.py"), encoding="utf-8") as f:
        agent = f.read()

    system = agent[agent.index('SYSTEM = f"""'):agent.index("THOUGHTS = ")]
    assert system in task
    for name in ["MAX_STEPS", "MAX_REMINDERS", "MAX_EMPTY", "MAX_OUTPUT", "TIMEOUT", "THOUGHTS", "BLOCK"]:
        line = [line for line in agent.splitlines() if line.startswith(f"{name} = ")][0]
        assert line.split("#")[0].strip() in task
    # the same errors mean a server without tools, and the tool has the same name and the same field
    for error in ERRORS:
        assert f"openai.{error}" in task
        assert error in [line for line in agent.splitlines() if line.startswith("REFUSED = ")][0]
    assert "def run_python(code: str) -> str:" in task
    functions = [simple_agent.find_code, simple_agent.is_empty, simple_agent.shorten, simple_agent.add_count, simple_agent.find_missing]
    for function in functions:
        assert inspect.getsource(function) in task
