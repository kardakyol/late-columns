# shared by the experiments

import json
import os

from late_columns.compare import compare_files


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(results, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    print(f"Saved {path}", flush=True)


def load_datasets():
    return load_json(os.path.join("experiments", "datasets.json"))


# with the tables that were only looked at for the exam, no other experiment uses them
def load_exam_pairs():
    return {**load_datasets(), **load_json(os.path.join("experiments", "searched_tables.json"))}


# report and loaded copies of one dataset
def compare_dataset(dataset, data_dir):
    old_path = os.path.join(data_dir, dataset["old"]["file"])
    new_path = os.path.join(data_dir, dataset["new"]["file"])
    return compare_files(old_path, new_path, dataset["key"], dataset["outcome"], final=dataset["good"] + dataset["bad"],
                         running=dataset.get("running"), renamed=dataset.get("renamed"))


# outcomes of the rows that a model is trained on
# with keep_open the question is which open rows get the bad outcome, so the open rows belong to them
def get_used_outcomes(dataset):
    outcomes = dataset["good"] + dataset["bad"]
    if dataset.get("keep_open"):
        outcomes = outcomes + dataset["running"]
    return outcomes
