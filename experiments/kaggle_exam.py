# files of the agent exam for a task on Kaggle
# Kaggle has neither the raw copies nor this repository, so the files of the agent and the hidden rows are written here
# python -m experiments.kaggle_exam --pairs sba --out_dir ../exam/kaggle
# the folder is uploaded as a private data set, experiments/kaggle_task.py reads it
# kaggle datasets init -p ../exam/kaggle        writes the file for the name of the data set
# kaggle datasets create -p ../exam/kaggle --dir-mode zip

import argparse
import os
import shutil
import tempfile

from experiments import agent_exam
from experiments.common import load_exam_pairs, save_json
from late_columns.report import get_late_columns

MODES = ["today", "both", "tool", "report"]
SHARED = ["table.csv", "older_copy.csv", "columns.txt"]   # the same in every mode that has them


# the folder of every mode as the exam prepares it, files that repeat are kept once
def write_agent_files(pair, args):
    folder = os.path.join(args.out_dir, pair)
    for mode in MODES:
        with tempfile.TemporaryDirectory() as mode_folder:
            options = argparse.Namespace(pair=pair, folder=mode_folder, mode=mode, data_dir=args.data_dir)
            agent_exam.prepare(options)
            shutil.copy(os.path.join(mode_folder, "TASK.md"), os.path.join(folder, f"TASK_{mode}.md"))
            for name in SHARED:
                if os.path.exists(os.path.join(mode_folder, name)):
                    shutil.copy(os.path.join(mode_folder, name), os.path.join(folder, name))

            # the program of this repository, the same for every pair
            program = os.path.join(args.out_dir, "late_columns")
            if mode == "tool" and not os.path.exists(program):
                shutil.copytree(os.path.join(mode_folder, "late_columns"), program)


# the tables that the model of the agent is tested on, and the outcome of their rows
def write_hidden_rows(pair, args):
    dataset = load_exam_pairs()[pair]
    tables, is_bad, late, types = agent_exam.load_hidden_tables(dataset, args.data_dir)
    folder = os.path.join(args.out_dir, pair)
    agent_exam.join_tables(tables).to_csv(os.path.join(folder, "hidden_rows.csv"), index=False)

    # the files of the agent have half of the new outcomes, so they can show fewer late columns than the full copies
    in_folder = get_late_columns(agent_exam.compare_folder(dataset, folder))
    answers = {"is_bad": [int(value) for value in is_bad], "late": late, "late_in_folder": in_folder, "types": types,
               "changed": agent_exam.count_changed(tables)}
    save_json(answers, os.path.join(folder, "hidden.json"))
    print(f"cells of the {len(is_bad):,} hidden rows that differ on the decision day: {answers['changed']}")


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pairs", type=str, nargs="+", default=["sba"], help="names from datasets.json")
    parser.add_argument("--out_dir", type=str, required=True, help="folder of the data set, outside of this repository")
    parser.add_argument("--data_dir", type=str, default="data")
    return parser.parse_args()


def main():
    args = parse_args()
    if os.path.abspath(args.out_dir).startswith(os.path.abspath(".") + os.sep):
        raise ValueError("Choose a folder outside of this repository, the hidden rows would give the answer away")

    for pair in args.pairs:
        os.makedirs(os.path.join(args.out_dir, pair))
        write_agent_files(pair, args)
        write_hidden_rows(pair, args)


if __name__ == "__main__":
    main()
