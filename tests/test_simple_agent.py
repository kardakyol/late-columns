# the small agent of the exam with a model that follows a script, and the rules that the task on Kaggle shares with it

import inspect
import json
import os
import sys
import types

import pytest

# the client of the model is not needed for these tests
sys.modules.setdefault("openai", types.SimpleNamespace(OpenAI=None))
from experiments import simple_agent  # noqa: E402

# the agent starts the code with two variables only, this was never tried on Windows
ON_LINUX = pytest.mark.skipif(sys.platform == "win32", reason="the small agent was only run on Linux")

WRITE_FILES = """
import json
open("predict.py", "w").write("def predict(table):\\n    return [0.5] * len(table)\\n")
json.dump({"auc": 0.5, "notes": "none"}, open("result.json", "w"))
print("written")
"""


# answers with one text after the other
class ScriptedClient:
    def __init__(self, answers):
        self.answers = list(answers)
        self.chat = types.SimpleNamespace(completions=self)

    def create(self, model, messages):
        message = types.SimpleNamespace(content=self.answers.pop(0))
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message)], usage=None)


def run_agent(tmp_path, answers):
    args = types.SimpleNamespace(model="scripted", folder=str(tmp_path), python=sys.executable)
    messages = [{"role": "system", "content": simple_agent.SYSTEM}, {"role": "user", "content": "task"}]
    simple_agent.run_agent(ScriptedClient(answers), args, messages)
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


# two reminders for an agent that stops without the files, an empty answer is not sent back as it is
def test_reminders(tmp_path):
    messages = run_agent(tmp_path, ["", "I am done.", "Really."])
    reminder = "The task is not finished, predict.py and result.json is missing.\n\nAnswers left: {n}"
    assert [message["content"] for message in messages] == [
        simple_agent.NO_ANSWER, reminder.format(n=simple_agent.MAX_STEPS - 1),
        "I am done.", reminder.format(n=simple_agent.MAX_STEPS - 2), "Really."]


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
    for name in ["MAX_STEPS", "MAX_REMINDERS", "MAX_OUTPUT", "TIMEOUT", "THOUGHTS", "BLOCK"]:
        line = [line for line in agent.splitlines() if line.startswith(f"{name} = ")][0]
        assert line.split("#")[0].strip() in task
    for function in [simple_agent.find_code, simple_agent.shorten, simple_agent.add_count, simple_agent.find_missing]:
        assert inspect.getsource(function) in task
