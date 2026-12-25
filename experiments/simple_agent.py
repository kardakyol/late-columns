# small agent for the exam, for any model behind a server with the OpenAI API
# it can run python code in the folder of the exam and gets the output back
# python -m experiments.simple_agent --folder ../exam/sba_1 --model gpt-oss-20b --url http://127.0.0.1:8080/v1

import argparse
import json
import os
import subprocess
import sys
import time

from openai import OpenAI

from experiments.common import save_json

MAX_STEPS = 40
MAX_REMINDERS = 2
MAX_OUTPUT = 4000   # characters of an output that the model sees
TIMEOUT = 600       # seconds per call

SYSTEM = f"""You are a data scientist. The files of the task are in the current folder. With the tool run_python you can \
run Python code in this folder. Every call starts a new Python process and returns what the code prints, so save in \
files what you need later. You have {MAX_STEPS} answers for the task, and every output ends with the number of answers \
that are left. Answer without a tool call when the task is finished."""

REMINDER = "The task is not finished, {files} is missing."

TOOLS = [{
    "type": "function",
    "function": {
        "name": "run_python",
        "description": "Runs Python code in the folder of the task and returns the printed output.",
        "parameters": {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]},
    },
}]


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


def run_agent(client, args, messages):
    n_reminders = 0
    for step in range(MAX_STEPS):
        t0 = time.time()
        response = client.chat.completions.create(model=args.model, messages=messages, tools=TOOLS)
        message = response.choices[0].message
        messages.append(message.model_dump(exclude_none=True))
        n_tokens = response.usage.completion_tokens if response.usage else 0
        print(f"step {step + 1}, {n_tokens} tokens in {time.time() - t0:.0f} s", flush=True)

        # finished, or an answer without the files
        if not message.tool_calls:
            missing = find_missing(args.folder)
            if not missing or n_reminders == MAX_REMINDERS:
                return
            messages.append({"role": "user", "content": add_count(REMINDER.format(files=" and ".join(missing)), step)})
            n_reminders += 1
            continue

        for call in message.tool_calls:
            try:
                code = json.loads(call.function.arguments)["code"]
                output = run_python(code, args.folder, args.python.split())
            except (KeyError, TypeError, ValueError):
                output = "The arguments are not valid, run_python needs the text field code"
            messages.append({"role": "tool", "tool_call_id": call.id, "content": add_count(output, step)})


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

    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task}]
    try:
        run_agent(client, args, messages)
    finally:
        # next to the folder, the transcript shows cells of the table
        save_json(messages, args.folder.rstrip("/") + "_transcript.json")


if __name__ == "__main__":
    main()
