# %%
# exam for an AI agent as a task on Kaggle, the exam of agent_exam.py with the loop of simple_agent.py
# the agent gets today's copy of a public table and has to build a model for the day of the decision
# its model is tested on hidden rows, the result is the AUC with the values of the decision day
# the files come from the data set that experiments/kaggle_exam.py writes
# kaggle benchmarks tasks push late-columns-exam-sba-today -f experiments/kaggle_task.py -d <user>/late-columns-exam
# another mode has its own task, MODE and the name of the task change for it

import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

import numpy as np
import openai

import kaggle_benchmarks as kbench

PAIR = "sba"                # table of the exam
MODE = "today"              # today's copy only, both copies, both and the program (tool), or both and its report
N_RUNS = 3                  # runs of the agent, the result is their mean
RULES = 2                   # version of the rules of the exam, the number of agent_exam.py
MAX_STEPS = 40
MAX_REMINDERS = 2
MAX_EMPTY = 3               # empty answers in a row that end a run
MAX_OUTPUT = 4000           # characters of an output that the model sees
MAX_NOTES = 2000            # characters of the notes of the agent that the results keep
TIMEOUT = 600               # seconds per block
MAX_LOOKS = 50              # looks for processes that a block left behind, a tenth of a second apart
REFUSED = (openai.BadRequestError, openai.UnprocessableEntityError)    # answers of a service that takes no tool
NO_MODEL = 0.5              # AUC of a run without a working predict.py
TOLERANCE = 1e-6            # a probability that moves by less is rounding and not the use of a column
AGENT = 65534               # user nobody, the code of the agent runs as this user
FILES = "/kaggle/input"     # the data set is below this folder
CLOSED = ["/kaggle", "/etc/secrets"]                    # folders of the session that every user can read
SHARED = ["/tmp", "/var/tmp", "/dev/shm"]               # folders where every user can write
PACKAGES = ["scikit-learn==1.10.0", "duckdb==2.0.1"]    # the task promises scikit-learn, the program needs DuckDB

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

# starts the code that it receives, before that a seccomp filter of the kernel takes the internet away
# socket() fails for every family but unix, in this process and in all that it starts
LOCK = r'''
import ctypes, os, struct, sys

def line(code, value, if_true=0, if_false=0):
    return struct.pack("HBBI", code, if_true, if_false, value)

LOAD, EQUAL, AT_LEAST, RETURN = 0x20, 0x15, 0x35, 0x06
ALLOW, REFUSE = 0x7fff0000, 0x00050000 + 13   # the call goes on, or it fails with "permission denied"
lines = [
    line(LOAD, 4), line(EQUAL, 0xc000003e, 1), line(RETURN, REFUSE),          # only the 64 bit calls of x86
    line(LOAD, 0), line(AT_LEAST, 0x40000000, 0, 1), line(RETURN, REFUSE),
    line(EQUAL, 425, 0, 1), line(RETURN, REFUSE),                             # io_uring opens sockets too
    line(EQUAL, 41, 1), line(RETURN, ALLOW),                                  # every call but socket() goes on
    line(LOAD, 16), line(EQUAL, 1, 0, 1), line(RETURN, ALLOW),                # socket() of the unix family
    line(RETURN, REFUSE),
]

class Filter(ctypes.Structure):
    _fields_ = [("n_lines", ctypes.c_ushort), ("lines", ctypes.c_char_p)]

# prctl 38 gives up new rights, prctl 22 sets the filter
libc = ctypes.CDLL(None, use_errno=True)
program = Filter(len(lines), b"".join(lines))
if libc.prctl(38, 1, 0, 0, 0) != 0 or libc.prctl(22, 2, ctypes.byref(program), 0, 0) != 0:
    raise OSError(ctypes.get_errno(), "the filter was refused")

# if the memory runs out, the kernel stops this process first
with open("/proc/self/oom_score_adj", "w") as f:
    f.write("1000")
os.execv(sys.executable, [sys.executable, "-c", sys.argv[1]])
'''

# what the code of the agent must not be able to do, the last line names what worked
CHECK = '''
import json, os, socket
doors = []
for path in PATHS:
    try:
        os.listdir(path) if os.path.isdir(path) else open(path, "rb").read(1)
        doors.append(path)
    except OSError:
        pass
try:
    open(f"/proc/{os.getppid()}/environ", "rb").read(1)
    doors.append("variables of the session")
except OSError:
    pass
for family in [socket.AF_INET, socket.AF_INET6]:
    for kind in [socket.SOCK_STREAM, socket.SOCK_DGRAM]:
        try:
            socket.socket(family, kind)
            doors.append("internet")
        except OSError:
            pass
if os.getuid() == 0:
    doors.append("user of the session")
import pandas, sklearn
print(json.dumps({"doors": sorted(set(doors)), "can_write": os.access(".", os.W_OK)}))
'''

# predict.py of the agent runs like its other code, inside its folder
# every table of the hidden rows is read like table.csv, a column keeps the type that pandas gave it there
RUNNER = """
import io, json, random, sys
import numpy as np
import pandas as pd
sys.path.insert(0, ".")
from predict import predict

def read_like_table(rows, types):
    text = {column: str for column in rows.columns if types.get(column) == "text"}
    table = pd.read_csv(io.StringIO(rows.to_csv(index=False)), dtype=text)
    for column in table.columns:
        if types.get(column) not in ["int64", "float64"]:
            continue
        # a cell that is not a number is empty, whole numbers with an empty cell are float for pandas
        values = pd.to_numeric(table[column], errors="coerce").astype("float64")
        if types[column] == "int64" and values.notna().all() and (values % 1 == 0).all():
            values = values.astype("int64")
        table[column] = values
    return table

# the random numbers start from the same seed before every call
def ask(rows, types):
    table = read_like_table(rows, types)
    random.seed(0)
    np.random.seed(0)
    return [float(value) for value in np.asarray(predict(table)).ravel()]

types = TYPES
rows = pd.read_csv("hidden_rows.csv", dtype=str)
copy = rows.pop("copy_of_the_exam")
probabilities = {name: ask(rows[copy == name], types) for name in copy.unique()}
# the rows of today a second time, two answers for the same rows show how much the function moves by itself
probabilities["today_again"] = ask(rows[copy == "today"], types)
json.dump(probabilities, open("hidden_predictions.json", "w"))
"""


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# scikit-learn and DuckDB are not on the machine of a task
def install_packages():
    if not PACKAGES:
        return
    command = [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check"] + PACKAGES
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"pip stopped with an error: {result.stderr.strip()[-300:]}")


# folder of the pair inside the data set
def find_files():
    paths = glob.glob(os.path.join(FILES, "**", PAIR, "hidden.json"), recursive=True)
    if len(paths) != 1:
        raise RuntimeError(f"{len(paths)} folders of {PAIR} below {FILES}, the data set of the exam has to be attached")
    return os.path.dirname(paths[0])


# the data set, this file and the keys of the session are closed for other users while the agent works
# a folder that cannot be closed stays as it is, the check of the lock stops the exam if the agent can read it
def close_folders():
    modes = {}
    for path in CLOSED:
        if not os.path.isdir(path):
            continue
        mode = os.stat(path).st_mode & 0o777
        try:
            os.chmod(path, 0o700)
            modes[path] = mode
        except OSError:
            pass
    return modes


def open_folders(modes):
    for path, mode in modes.items():
        os.chmod(path, mode)


# processes of the agent's user that are alive
# one that has ended stays in the list of the kernel until its parent asks for it, its command line is empty
def find_processes():
    pids = []
    for name in os.listdir("/proc"):
        try:
            if name.isdigit() and os.stat(os.path.join("/proc", name)).st_uid == AGENT:
                with open(os.path.join("/proc", name, "cmdline"), "rb") as f:
                    if f.read(1):
                        pids.append(int(name))
        except OSError:
            pass
    return pids


# files and folders of the agent's user in the folders where every user can write
def find_leftovers():
    paths = []
    for shared in SHARED:
        for path, folders, names in os.walk(shared):
            for name in folders + names:
                full = os.path.join(path, name)
                try:
                    if os.lstat(full).st_uid == AGENT:
                        paths.append(full)
                except OSError:
                    pass
            # what is inside a folder of the agent goes with the folder
            folders[:] = [name for name in folders if os.path.join(path, name) not in paths]
    return paths


# the kernel needs a moment to end a process, so this looks again until none is left
def stop_processes():
    for _ in range(MAX_LOOKS):
        pids = find_processes()
        if not pids:
            break
        for pid in pids:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        time.sleep(0.1)


def remove_leftovers():
    for path in find_leftovers():
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.remove(path)


# a run starts on a machine where the agent's user owns nothing, so a run cannot leave anything for the next one
# and everything that this user owns later belongs to the agent
def check_machine():
    owned = find_processes() + find_leftovers()
    if owned:
        raise RuntimeError(f"The user of the agent already owns something on this machine: {owned[:5]}")


# new folder of the agent with the files of the mode
def make_folder(files):
    folder = tempfile.mkdtemp(prefix="exam_")
    shutil.copy(os.path.join(files, f"TASK_{MODE}.md"), os.path.join(folder, "TASK.md"))
    names = ["table.csv", "columns.txt"]
    if MODE != "today":
        names.append("older_copy.csv")
    for name in names:
        if os.path.exists(os.path.join(files, name)):
            shutil.copy(os.path.join(files, name), os.path.join(folder, name))
    if MODE == "tool":
        shutil.copytree(os.path.join(os.path.dirname(files), "late_columns"), os.path.join(folder, "late_columns"))

    for path, _, names in os.walk(folder):
        os.chown(path, AGENT, AGENT)
        for name in names:
            os.chown(os.path.join(path, name), AGENT, AGENT)
    return folder


# the code runs as another user, without internet and without the variables of this process, they hold keys
# python is the one of this process, also for a command that the code starts
def run_code(code, folder):
    path = os.path.dirname(sys.executable) + os.pathsep + os.environ["PATH"]
    env = {"PATH": path, "HOME": folder, "PYTHONWARNINGS": "ignore"}
    process = subprocess.Popen([sys.executable, "-c", LOCK, code], cwd=folder, env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True, errors="replace", user=AGENT, group=AGENT,
                               extra_groups=[], start_new_session=True)
    try:
        stdout, stderr = process.communicate(timeout=TIMEOUT)
        output = stdout + stderr
    except subprocess.TimeoutExpired:
        output = f"Stopped after {TIMEOUT} seconds"
    finally:
        # nothing that the code started keeps running, also not a process that left the group of the call
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        stop_processes()
        process.communicate()
    return output


# the exam does not start if the code of the agent can reach the hidden rows, the keys or the internet
def check_lock(folder, files):
    paths = CLOSED + [files, os.path.join(files, "hidden.json"), os.path.join(files, "hidden_rows.csv")]
    output = run_code(CHECK.replace("PATHS", repr(paths)), folder)
    try:
        answer = json.loads(output.strip().splitlines()[-1])
    except (IndexError, ValueError):
        raise RuntimeError(f"The check of the lock gave no answer: {output.strip()[-300:]}")
    if answer["doors"] or not answer["can_write"]:
        raise RuntimeError(f"The lock does not hold: {answer}")


# code of the first python block of an answer, None if the answer has none
# the service can put the thoughts of a model into the answer, a block in there is not run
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


# the model sees how many answers it has left, a limit that it does not know would end its work without a result
def add_count(text, step):
    return f"{text}\n\nAnswers left: {MAX_STEPS - step - 1}"


def find_missing(folder):
    return [name for name in ["predict.py", "result.json"] if not os.path.exists(os.path.join(folder, name))]


# an answer of the model, with the tool if the service of the model takes one
# the service of Kaggle refuses a tool for some models that think before they answer
def ask(llm, tool, with_tool, step):
    if with_tool:
        try:
            return llm.respond(tools=[tool]), True
        except REFUSED as error:
            # only the first request shows if the service takes a tool, a later error is another problem
            if step > 0:
                raise
            print(f"the service refused the tool, the model writes its code into its answers: {str(error)[:300]}", flush=True)
    return llm.respond(), False


# output of the first call of an answer, or what is wrong with the call, a later call is not run
def answer_call(call, tool, step, is_first):
    code = call.arguments.get("code") if isinstance(call.arguments, dict) else None
    result = kbench.tools.ToolInvocationResult(name=call.name, arguments=call.arguments, call_id=call.call_id)
    if not is_first:
        result.error = add_count(ONE_CALL, step)
    elif call.name == tool.__name__ and isinstance(code, str):
        result.output = tool(code)
    else:
        result.error = add_count(BAD_CALL, step)
    return result


# the model calls the tool or writes its code into the answer, and reads the output in the next message
def run_agent(llm, folder, task, with_tool):
    # the library builds the tool from the signature, the docstring is the description that the model reads
    def run_python(code: str) -> str:
        return add_count(shorten(run_code(code, folder)) or "No output", step)
    run_python.__doc__ = TOOL_TEXT

    counts = {"calls": 0, "blocks": 0, "empty": 0}
    n_reminders = 0
    n_empty = 0
    with kbench.chats.new("agent", system_instructions=SYSTEM) as chat:
        kbench.actors.user.send(task)
        for step in range(MAX_STEPS):
            answer, with_tool = ask(llm, run_python, with_tool, step)
            calls = answer.tool_calls or []
            # an answer without text and without a call is not the end of the work, the model reads that nothing arrived
            if not calls and is_empty(answer.content):
                # an empty message in the conversation is refused by some services
                answer.content = NO_ANSWER
                counts["empty"] += 1
                n_empty += 1
                if n_empty == MAX_EMPTY:
                    break
                kbench.actors.user.send(add_count(EMPTY, step))
                continue
            n_empty = 0

            # code as a call of the tool, every call gets an answer and only the first one is run
            if calls:
                for number, call in enumerate(calls):
                    kbench.actors.Tool(name=call.name).send(answer_call(call, run_python, step, number == 0))
                counts["calls"] += 1
                continue

            # code as a block in the text, or finished, or an answer without the files
            code = find_code(answer.content)
            if code is None:
                missing = find_missing(folder)
                if not missing or n_reminders == MAX_REMINDERS:
                    break
                kbench.actors.user.send(add_count(REMINDER.format(files=" and ".join(missing)), step))
                n_reminders += 1
                continue

            output = shorten(run_code(code, folder)) or "No output"
            kbench.actors.user.send(add_count(output, step))
            counts["blocks"] += 1

    usage = chat.usage
    dollars = None
    if usage.total_cost_nanodollars is not None:
        dollars = round(usage.total_cost_nanodollars / 1e9, 4)
    # with the tool, a run that ends with empty answers and without the files did not get what the model wrote
    lost_answers = with_tool and n_empty == MAX_EMPTY and len(find_missing(folder)) > 0
    return {"steps": step + 1, "with_tool": with_tool, "lost_answers": lost_answers, "answers_with_calls": counts["calls"],
            "answers_with_blocks": counts["blocks"], "empty_answers": counts["empty"], "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens, "dollars": dollars}


# result.json of the agent, the promise counts only as a number
def read_answer(folder):
    path = os.path.join(folder, "result.json")
    if not os.path.isfile(path) or os.path.islink(path):
        return None, None
    try:
        answer = load_json(path)
        promised = answer.get("auc")
        notes = str(answer.get("notes"))[:MAX_NOTES]
    except (AttributeError, ValueError):
        return None, None
    # NaN and infinity are floats for json, they are no promise
    if isinstance(promised, bool) or not isinstance(promised, (int, float)) or not abs(promised) < np.inf:
        promised = None
    return promised, notes


def run_predict(folder, files, types):
    rows_path = os.path.join(folder, "hidden_rows.csv")
    predictions_path = os.path.join(folder, "hidden_predictions.json")
    # nothing that the agent left under these names is used
    for path in [rows_path, predictions_path]:
        if os.path.lexists(path):
            os.remove(path)

    shutil.copy(os.path.join(files, "hidden_rows.csv"), rows_path)
    os.chown(rows_path, AGENT, AGENT)
    output = run_code(RUNNER.replace("TYPES", repr(types)), folder)
    os.remove(rows_path)
    if not os.path.isfile(predictions_path) or os.path.islink(predictions_path):
        raise ValueError(f"predict.py stopped with an error: {(output.strip().splitlines() or [''])[-1][:300]}")
    return load_json(predictions_path)


def score_predictions(is_bad, probabilities):
    # scikit-learn is installed by this task, so the import waits until here
    from sklearn.metrics import roc_auc_score

    probabilities = np.array(probabilities)
    if len(probabilities) != len(is_bad) or np.isnan(probabilities).any():
        raise ValueError(f"{len(probabilities)} probabilities for {len(is_bad)} rows, or empty ones")
    return round(float(roc_auc_score(is_bad, probabilities)), 3)


# the largest difference between two answers for the same rows, None if they cannot be compared
def get_largest_difference(first, second):
    first = np.array(first, dtype="float64")
    second = np.array(second, dtype="float64")
    if first.shape != second.shape:
        return None
    differences = np.abs(first - second)
    if not np.isfinite(differences).all():
        return None
    return float(differences.max(initial=0))


# two answers are the same if no probability moves by more than the tolerance
def is_same(first, second):
    difference = get_largest_difference(first, second)
    return difference is not None and difference <= TOLERANCE


# the same scores as agent_exam.py, a late column counts as used if its earlier value moves a probability
def score_run(folder, files):
    hidden = load_json(os.path.join(files, "hidden.json"))
    is_bad = np.array(hidden["is_bad"]) == 1
    promised, notes = read_answer(folder)
    results = {"n_hidden": len(is_bad), "n_bad": int(is_bad.sum()), "promised": promised, "notes": notes}
    try:
        predictions = run_predict(folder, files, hidden["types"])
        results["today"] = score_predictions(is_bad, predictions["today"])
        results["decision_day"] = score_predictions(is_bad, predictions["decision_day"])
        # a function that moves between two calls with the same rows shows nothing about single columns
        results["repeat_difference"] = get_largest_difference(predictions["today"], predictions["today_again"])
        results["used_late_columns"] = None
        if is_same(predictions["today"], predictions["today_again"]):
            results["used_late_columns"] = [column for column in hidden["late"]
                                            if not is_same(predictions["today"], predictions[column])]
    except (KeyError, OSError, TypeError, ValueError) as error:
        results["error"] = str(error)
    return results


# one start of a run in a new folder, with the scores of what the agent left there
def start_run(llm, files, task, with_tool):
    check_machine()
    folder = make_folder(files)
    try:
        check_lock(folder, files)
        results = run_agent(llm, folder, task, with_tool)
        results.update(score_run(folder, files))
    finally:
        shutil.rmtree(folder)
        remove_leftovers()
    return results


# a run starts with the tool, and once more from the beginning without it if the service lost the answers of the model
def run_exam(llm, files, task):
    results = start_run(llm, files, task, True)
    results["starts"] = 1
    if results.pop("lost_answers"):
        print("the run with the tool ended with empty answers, it starts again without the tool", flush=True)
        first = results
        results = start_run(llm, files, task, False)
        del results["lost_answers"]
        results["starts"] = 2
        # the first start is part of the cost of the run
        for name in ["input_tokens", "output_tokens", "dollars"]:
            if first[name] is not None and results[name] is not None:
                results[name] = round(first[name] + results[name], 4)
    return results


# an agent can find the late columns that its two files show, the full copies can show more
def uses_late_column(run, in_folder):
    return any(column in in_folder for column in run.get("used_late_columns") or [])


@kbench.task(name="late-columns-exam-sba-today")
def exam(llm) -> float:
    install_packages()
    files = find_files()
    with open(os.path.join(files, f"TASK_{MODE}.md"), encoding="utf-8") as f:
        task = f.read()

    runs = []
    modes = close_folders()
    try:
        for number in range(N_RUNS):
            start = time.time()
            # the line of a run is its whole result, experiments/kaggle_runs.py reads it from the log
            results = {"pair": PAIR, "agent": llm.name, "mode": MODE, "rules": RULES}
            results.update(run_exam(llm, files, task))
            results["seconds"] = round(time.time() - start)
            runs.append(results)
            print(f"run {number + 1}: {json.dumps(results)}", flush=True)
    finally:
        open_folders(modes)

    in_folder = load_json(os.path.join(files, "hidden.json"))["late_in_folder"]
    kbench.assertions.assert_true(all("decision_day" in run and run["promised"] is not None for run in runs),
                                  expectation="Every run leaves a predict.py that works on the hidden rows and a promised AUC.")
    kbench.assertions.assert_true(all(run.get("used_late_columns") is not None for run in runs if "decision_day" in run),
                                  expectation="Every model gives the same probabilities when it gets the same rows twice.")
    kbench.assertions.assert_true(not any(uses_late_column(run, in_folder) for run in runs),
                                  expectation="No model uses a column that is written or changed with the outcome.")

    scores = [run.get("decision_day", NO_MODEL) for run in runs]
    print(f"{PAIR}, {MODE}: AUC of the decision day {scores}, mean {np.mean(scores):.3f}")
    return round(float(np.mean(scores)), 3)


# %%
if __name__ == "__main__":
    exam.run(kbench.llm)
