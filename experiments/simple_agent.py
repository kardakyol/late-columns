# small agent for the exam, for any model behind a server with the OpenAI API
# the model runs python code in the folder of the exam and gets the output back
# it calls the tool run_python or writes the code into its answer, since not every model and not every server has tools
# python -m experiments.simple_agent --folder ../exam/sba_1 --model gpt-oss-20b --url http://127.0.0.1:8080/v1

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

from openai import BadRequestError, OpenAI, UnprocessableEntityError

from experiments.common import save_json

MAX_STEPS = 40
MAX_REMINDERS = 2
MAX_EMPTY = 3       # empty answers in a row that end a run
MAX_OUTPUT = 4000   # characters of an output that the model sees
TIMEOUT = 600       # seconds per block
REFUSED = (BadRequestError, UnprocessableEntityError)    # answers of a server that takes no tool

SYSTEM = f"""You are a data scientist. The files of the task are in the current folder. You work by running Python \
code in this folder. If you have the tool run_python, call it with the code. If you do not have this tool, write the \
code into your answer, in a block that starts with ```python and ends with ```. An answer runs one piece of code, only \
its first call or its first block. The next message is what the code printed. Every piece of code runs in a new Python \
process, so save in files what you need later. You have {MAX_STEPS} answers for the task, and every output ends with \
the number of answers that are left. Answer without code when the task is finished."""

REMINDER = "The task is not finished, {files} is missing. The answer ran no code, it had no call of run_python and no \
block that starts with ```python."
EMPTY = "The answer was empty. Run code with a call of run_python or with a block that starts with ```python and ends \
with ```, or say in a sentence that the task is finished."
NO_ANSWER = "(empty answer)"
BAD_CALL = "The call is not valid, the tool is run_python and it needs the text field code."
ONE_CALL = "This call was not run, an answer runs only its first call."
TOOL_TEXT = "Runs Python code in the folder of the task and returns the printed output."

THOUGHTS = re.compile(r"<think>.*?</think>", re.DOTALL)
# a block ends with ``` at the beginning of a line, the code itself can have the three signs inside a line
BLOCK = re.compile(r"```(?:python3?|py)[ \t]*\r?\n(.*?)(?:^[ \t]*```|\Z)", re.DOTALL | re.IGNORECASE | re.MULTILINE)

TOOLS = [{
    "type": "function",
    "function": {
        "name": "run_python",
        "description": TOOL_TEXT,
        "parameters": {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]},
    },
}]


# code of the first python block of an answer, None if the answer has none
# some servers put the thoughts of a model into the answer, a block in there is not run
def find_code(answer):
    block = BLOCK.search(THOUGHTS.sub("", answer or ""))
    return block.group(1) if block else None


# an answer without text, thoughts that the server left in the answer do not count as text
def is_empty(answer):
    return not THOUGHTS.sub("", answer or "").strip()


# beginning and end of a long output
def shorten(text):
    if len(text) <= MAX_OUTPUT:
        return text
    half = MAX_OUTPUT // 2
    return f"{text[:half]}\n... {len(text) - MAX_OUTPUT} characters left out ...\n{text[-half:]}"


# the code gets no variables of this process, they can contain keys
def run_python(code, folder, command):
    env = {"PATH": os.environ["PATH"], "HOME": os.path.abspath(folder), "PYTHONWARNINGS": "ignore"}
    try:
        result = subprocess.run(command + ["-c", code], cwd=folder, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return f"Stopped after {TIMEOUT} seconds"
    return shorten(result.stdout + result.stderr) or "No output"


# the model sees how many answers it has left, a limit that it does not know would end its work without a result
def add_count(text, step):
    return f"{text}\n\nAnswers left: {MAX_STEPS - step - 1}"


def find_missing(folder):
    return [name for name in ["predict.py", "result.json"] if not os.path.exists(os.path.join(folder, name))]


# an answer of the model, with the tool if the server of the model takes one
def ask(client, args, messages, with_tool, step):
    if with_tool:
        try:
            return client.chat.completions.create(model=args.model, messages=messages, tools=TOOLS), True
        except REFUSED as error:
            # only the first request shows if the server takes a tool, a later error is another problem
            if step > 0:
                raise
            print(f"the server refused the tool, the model writes its code into its answers: {str(error)[:300]}", flush=True)
    return client.chat.completions.create(model=args.model, messages=messages), False


# output of the first call of an answer, or what is wrong with the call, a later call is not run
def answer_call(call, args, step, is_first):
    if not is_first:
        return add_count(ONE_CALL, step)
    try:
        code = json.loads(call.function.arguments)["code"]
    except (KeyError, TypeError, ValueError):
        code = None
    if call.function.name != "run_python" or not isinstance(code, str):
        return add_count(BAD_CALL, step)
    return add_count(run_python(code, args.folder, args.python.split()), step)


# one start of a run, the answer says if the server lost what the model wrote with the tool
def run_agent(client, args, messages, with_tool):
    n_reminders = 0
    n_empty = 0
    for step in range(MAX_STEPS):
        t0 = time.time()
        response, with_tool = ask(client, args, messages, with_tool, step)
        message = response.choices[0].message
        answer = message.content or ""
        calls = message.tool_calls or []
        n_tokens = response.usage.completion_tokens if response.usage else 0
        print(f"step {step + 1}, {n_tokens} tokens in {time.time() - t0:.0f} s", flush=True)

        # an answer without text and without a call is not the end of the work, the model reads that nothing arrived
        if not calls and is_empty(answer):
            # an empty message in the conversation is refused by some services
            messages.append({"role": "assistant", "content": NO_ANSWER})
            n_empty += 1
            if n_empty == MAX_EMPTY:
                # with the tool, a run that ends with empty answers and without the files did not get what the model wrote
                return with_tool and len(find_missing(args.folder)) > 0
            messages.append({"role": "user", "content": add_count(EMPTY, step)})
            continue
        n_empty = 0

        # code as a call of the tool, every call gets an answer and only the first one is run
        if calls:
            messages.append(message.model_dump(exclude_none=True))
            for number, call in enumerate(calls):
                content = answer_call(call, args, step, number == 0)
                messages.append({"role": "tool", "tool_call_id": call.id, "content": content})
            continue
        messages.append({"role": "assistant", "content": answer})

        # code as a block in the text, or finished, or an answer without the files
        code = find_code(answer)
        if code is None:
            missing = find_missing(args.folder)
            if not missing or n_reminders == MAX_REMINDERS:
                return False
            messages.append({"role": "user", "content": add_count(REMINDER.format(files=" and ".join(missing)), step)})
            n_reminders += 1
            continue

        output = run_python(code, args.folder, args.python.split())
        messages.append({"role": "user", "content": add_count(output, step)})
    return False


# a run starts with the tool, and once more from the beginning without it if the server lost the answers of the model
# the conversations go into the given list, so they are there if a request stops the run
def run_exam(client, args, task, starts):
    with tempfile.TemporaryDirectory() as backup:
        # the folder as the agent gets it, for a second start
        fresh = os.path.join(backup, "folder")
        shutil.copytree(args.folder, fresh)
        for with_tool in [True, False]:
            messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task}]
            starts.append(messages)
            if not run_agent(client, args, messages, with_tool):
                break
            if with_tool:
                print("the run with the tool ended with empty answers, it starts again without the tool", flush=True)
                shutil.rmtree(args.folder)
                shutil.copytree(fresh, args.folder)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=str, required=True, help="folder written by experiments.agent_exam prepare")
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--url", type=str, default="http://127.0.0.1:11434/v1", help="server with the OpenAI API")
    parser.add_argument("--python", type=str, default=sys.executable,
                        help="command that runs the code, better one without internet and other files")
    return parser.parse_args()


def main():
    args = parse_args()
    client = OpenAI(base_url=args.url, api_key=os.environ.get("MODEL_KEY", "none"), timeout=3600)
    with open(os.path.join(args.folder, "TASK.md"), encoding="utf-8") as f:
        task = f.read()

    starts = []
    try:
        run_exam(client, args, task, starts)
    finally:
        # next to the folder, the transcript shows cells of the table, a run with a second start has two conversations
        save_json(starts, args.folder.rstrip("/") + "_transcript.json")


if __name__ == "__main__":
    main()
