# results of the agent exam from the log of a task run on Kaggle
# experiments/kaggle_task.py prints one line per run of the agent, "run 1: {...}", which is the whole result of the run
# the log is the log of the task run, as Kaggle's API gives it for the id of the run, saved as a file
# python -m experiments.kaggle_runs --log ../exam/logs/late-columns-exam-sba-today_10436059.txt \
#     --task late-columns-exam-sba-today --task_version 1 --run_id 10436059
# the files go to results/agents, print_tables.py reads them, a task run that ended with an error can be given too

import argparse
import json
import os
import re

from experiments.common import save_json

RUN_LINE = re.compile(r"\brun (\d+): (\{.*\})")
NEEDED = ["pair", "agent", "mode", "rules", "n_hidden", "n_bad"]    # a run line of the task as it is now has these


# the runs of the agent in a log, with their numbers
def read_runs(text):
    runs = {}
    for line in text.splitlines():
        found = RUN_LINE.search(line)
        if found is None:
            continue
        number = int(found.group(1))
        if number in runs:
            raise ValueError(f"The log has run {number} twice, it is the log of more than one task run")
        run = json.loads(found.group(2))
        missing = [name for name in NEEDED if name not in run]
        if missing:
            raise ValueError(f"Run {number} has no {', '.join(missing)}, the log is from an older version of the task")
        runs[number] = run
    if not runs:
        raise ValueError("The log has no line of a run")
    return runs


# anthropic/claude-haiku-5-5 becomes claude-haiku-5-5
# a model can have two task runs on a task, if the first one ended with an error, so the name has the number of the task run
def get_file_name(run, run_id, number):
    model = re.sub(r"[^a-z0-9.]+", "-", run["agent"].split("/")[-1].lower()).strip("-")
    return f"{run['pair']}_{run['mode']}_{model}_{run_id}_{number}.json"


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", type=str, required=True, help="text file with the log of one task run")
    parser.add_argument("--task", type=str, required=True, help="name of the task on Kaggle, it ends with the table and the mode")
    parser.add_argument("--task_version", type=int, required=True, help="version of the task on Kaggle")
    parser.add_argument("--run_id", type=int, required=True, help="id of the task run on Kaggle, as the list of the runs of the task gives it")
    parser.add_argument("--out_dir", type=str, default="results")
    return parser.parse_args()


def main():
    args = parse_args()
    with open(args.log, encoding="utf-8") as f:
        runs = read_runs(f.read())

    paths = {}
    for number, run in sorted(runs.items()):
        # a trial on another task is no result
        if not args.task.endswith(f"-{run['pair']}-{run['mode']}"):
            raise ValueError(f"Run {number} is from the table {run['pair']} and the mode {run['mode']}, not from {args.task}")
        paths[number] = os.path.join(args.out_dir, "agents", get_file_name(run, args.run_id, number))
        if os.path.exists(paths[number]):
            raise ValueError(f"{paths[number]} already exists, the runs of a task run are written once")

    for number, run in sorted(runs.items()):
        run["where"] = {"site": "kaggle", "task": args.task, "version": args.task_version, "run_id": args.run_id, "run": number}
        save_json(run, paths[number])


if __name__ == "__main__":
    main()
