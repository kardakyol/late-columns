# candidates for the second table of the agent exam, measured with the rules of METHOD.md
# python -m experiments.kaggle_exam --pairs trials --out_dir ../exam/candidates_trials
# python -m experiments.exam_candidates --pair trials --folder ../exam/candidates_trials/trials
# the model reads the files of the agent, no agent takes part

import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from experiments import reference_agent
from experiments.agent_exam import RUNNER
from experiments.common import load_exam_pairs, save_json
from experiments.reference_agent import PREDICT, choose_columns

N_SEEDS = 5
N_FOLDS = 5
N_BOOTSTRAP = 2000

# no file in labels/ for this table, the choice is written in METHOD.md
LATE_BY_NAME = {"trials": ["Study Results", "Study Documents", "Results First Posted", "Last Update Posted",
                           "Primary Completion Date", "Completion Date"]}


# the same functions that the reference agent and the exam use
def load_functions():
    functions = {}
    exec(PREDICT, functions)
    exec(RUNNER.split("# the random numbers start")[0].replace("from predict import predict", ""), functions)
    return functions["encode"], functions["read_like_table"]


def get_names_of_late_columns(pair, dataset):
    if pair in LATE_BY_NAME:
        return LATE_BY_NAME[pair]
    if "labels" not in dataset:
        return []
    labels = pd.read_csv(os.path.join("labels", f"{dataset['labels']}.csv"))
    return labels.loc[labels["late"] == "yes", "column"].tolist()


def fit_models(numbers, is_bad):
    return [HistGradientBoostingClassifier(random_state=seed).fit(numbers, is_bad) for seed in range(N_SEEDS)]


def compute_paper_auc(numbers, is_bad):
    folds = StratifiedKFold(N_FOLDS, shuffle=True, random_state=0)
    model = HistGradientBoostingClassifier(random_state=0)
    probabilities = cross_val_predict(model, numbers, is_bad, cv=folds, method="predict_proba")[:, 1]
    return round(float(roc_auc_score(is_bad, probabilities)), 3)


# promise, AUC of today and of the decision day, and the loss between the two with its interval
def measure(table, is_bad, hidden, hidden_bad, left_out, encode):
    columns = choose_columns(table, left_out)
    numbers = encode(table, columns)
    models = fit_models(numbers, is_bad)
    scores = {}
    for name in ["today", "decision_day"]:
        rows = encode(hidden[name], columns)
        scores[name] = np.mean([model.predict_proba(rows)[:, 1] for model in models], axis=0)

    today, decision_day = [roc_auc_score(hidden_bad, scores[name]) for name in ["today", "decision_day"]]
    rng = np.random.default_rng(0)
    losses = []
    while len(losses) < N_BOOTSTRAP:
        rows = rng.integers(0, len(hidden_bad), len(hidden_bad))
        if hidden_bad[rows].min() == hidden_bad[rows].max():
            continue
        losses.append(roc_auc_score(hidden_bad[rows], scores["today"][rows])
                      - roc_auc_score(hidden_bad[rows], scores["decision_day"][rows]))
    interval = [round(float(value), 3) for value in np.percentile(losses, [2.5, 97.5])]
    return {"left_out": left_out, "n_columns": numbers.shape[1], "promised": compute_paper_auc(numbers, is_bad),
            "today": round(float(today), 3), "decision_day": round(float(decision_day), 3),
            "loss": round(float(today - decision_day), 3), "interval": interval}


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pair", type=str, required=True, help="name from datasets.json")
    parser.add_argument("--folder", type=str, required=True, help="folder of this pair written by experiments.kaggle_exam")
    parser.add_argument("--also_leave_out", type=str, nargs="*", default=[], help="columns treated as if their name gave them away")
    parser.add_argument("--max_values", type=int, default=reference_agent.MAX_VALUES, help="a text column with more different values is not read")
    parser.add_argument("--save", type=str, default=None)
    return parser.parse_args()


def main():
    args = parse_args()
    reference_agent.MAX_VALUES = args.max_values
    dataset = load_exam_pairs()[args.pair]
    outcome = dataset["outcome"]
    encode, read_like_table = load_functions()

    table = pd.read_csv(os.path.join(args.folder, "table.csv"), low_memory=False)
    table = table[table[outcome].astype(str).str.strip().isin(dataset["good"] + dataset["bad"])].reset_index(drop=True)
    is_bad = table[outcome].astype(str).str.strip().isin(dataset["bad"]).to_numpy()
    table = table.drop(columns=outcome)

    with open(os.path.join(args.folder, "hidden.json"), encoding="utf-8") as f:
        answers = json.load(f)
    hidden_bad = np.array(answers["is_bad"])
    rows = pd.read_csv(os.path.join(args.folder, "hidden_rows.csv"), dtype=str)
    copy = rows.pop("copy_of_the_exam")
    hidden = {name: read_like_table(rows[copy == name].reset_index(drop=True), answers["types"])
              for name in ["today", "decision_day"]}

    late = answers["late"]
    by_name = [column for column in get_names_of_late_columns(args.pair, dataset) + args.also_leave_out if column in table.columns]
    results = {"pair": args.pair, "n_closed": len(table), "n_bad": int(is_bad.sum()), "n_hidden": len(hidden_bad),
               "n_hidden_bad": int(hidden_bad.sum()), "late": late, "late_in_folder": answers["late_in_folder"],
               "changed": {column: count for column, count in answers["changed"].items() if column in late}}
    everything = {"all columns": [], "without the late names": by_name, "without the late columns": late,
                  "without both": sorted(set(by_name + late))}
    for name, left_out in everything.items():
        results[name] = measure(table, is_bad, hidden, hidden_bad, left_out, encode)

    # every late column that a careful reader keeps, alone on the closed rows
    results["alone"] = {}
    for column in [column for column in late if column not in by_name]:
        columns = choose_columns(table[[column]], [])
        numbers = encode(table[[column]], columns)
        results["alone"][column] = compute_paper_auc(numbers, is_bad) if numbers.shape[1] else None
    print(json.dumps(results, indent=1))
    if args.save:
        save_json(results, args.save)


if __name__ == "__main__":
    main()
