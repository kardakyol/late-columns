# small agent for the exam, for any model behind a server with the OpenAI API
# the model writes python code into its answer, the code runs in the folder of the exam and the output goes back
# no tool calls are used, since not every model and not every server has them
# python -m experiments.simple_agent --folder ../exam/sba_1 --model gpt-oss-20b --url http://127.0.0.1:8080/v1

import argparse
import os
import re
import subprocess
import sys
import time

from openai import OpenAI

from experiments.common import save_json

MAX_STEPS = 40
MAX_REMINDERS = 2
MAX_OUTPUT = 4000   # characters of an output that the model sees
TIMEOUT = 600       # seconds per block

SYSTEM = f"""You are a data scientist. The files of the task are in the current folder. You work by running Python \
code in this folder. An answer with a block that starts with ```python and ends with ``` runs the code of the block, and \
the next message is what the code printed. Every block runs in a new Python process, so save in files what you need \
later. Only the first block of an answer is run. You have {MAX_STEPS} answers for the task, and every output ends with \
the number of answers that are left. Answer without a block when the task is finished."""

REMINDER = "The task is not finished, {files} is missing."
NO_ANSWER = "(empty answer)"

THOUGHTS = re.compile(r"<think>.*?</think>", re.DOTALL)
# a block ends with ``` at the beginning of a line, the code itself can have the three signs inside a line
BLOCK = re.compile(r"```(?:python3?|py)[ \t]*\r?\n(.*?)(?:^[ \t]*```|\Z)", re.DOTALL | re.IGNORECASE | re.MULTILINE)


# code of the first python block of an answer, None if the answer has none
# some servers put the thoughts of a model into the answer, a block in there is not run
def find_code(answer):
    block = BLOCK.search(THOUGHTS.sub("", answer or ""))
    return block.group(1) if block else None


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
        response = client.chat.completions.create(model=args.model, messages=messages)
        # an empty message in the conversation is refused by some services
        answer = response.choices[0].message.content or ""
        if not answer.strip():
            answer = NO_ANSWER
        messages.append({"role": "assistant", "content": answer})
        n_tokens = response.usage.completion_tokens if response.usage else 0
        print(f"step {step + 1}, {n_tokens} tokens in {time.time() - t0:.0f} s", flush=True)

        # finished, or an answer without the files
        code = find_code(answer)
        if code is None:
            missing = find_missing(args.folder)
            if not missing or n_reminders == MAX_REMINDERS:
                return
            messages.append({"role": "user", "content": add_count(REMINDER.format(files=" and ".join(missing)), step)})
            n_reminders += 1
            continue

        output = run_python(code, args.folder, args.python.split())
        messages.append({"role": "user", "content": add_count(output, step)})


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
