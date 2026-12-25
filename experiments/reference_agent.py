# an agent that is a fixed script, the runs of the exam are compared with its scores
# it compares the two files of its folder with this program, leaves out the late columns and trains gradient boosting
# python -m experiments.agent_exam prepare --pair sba --mode both --folder ../exam/sba_reference
# python -m experiments.reference_agent --pair sba --folder ../exam/sba_reference
# python -m experiments.agent_exam score --pair sba --mode both --folder ../exam/sba_reference --name reference
# --leave_out ChargeOffDate GrossChargeOffAmount    leaves out these columns instead, without a name all columns stay

import argparse
import importlib.util
import os
import pickle

import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from experiments import agent_exam
from experiments.common import load_datasets, save_json
from late_columns.report import get_late_columns

MAX_VALUES = 50     # a text column with more different values is a name or an address and is left out
SAMPLE_SIZE = 500   # cells that show if a text column has dates
MIN_DATES = 0.9     # share of these cells that have to be dates
N_FOLDS = 5

# the file of the agent, the training below uses its function as well
PREDICT = '''
import pickle

import pandas as pd


# numbers as they are, dates as years, texts with few values as the rank of the value in the table of the agent
def encode(table, columns):
    numbers = pd.DataFrame(index=table.index)
    for column in columns["numbers"]:
        numbers[column] = pd.to_numeric(table[column], errors="coerce")
    for column in columns["dates"]:
        dates = pd.to_datetime(table[column], errors="coerce", format="mixed")
        numbers[column] = dates.dt.year + (dates.dt.day_of_year - 1) / 365
    for column, ranks in columns["texts"].items():
        numbers[column] = table[column].map(ranks)
    return numbers


def predict(table):
    with open("model.pkl", "rb") as f:
        saved = pickle.load(f)
    return saved["model"].predict_proba(encode(table, saved["columns"]))[:, 1]
'''


def is_date_column(values):
    filled = values.dropna()
    if len(filled) == 0:
        return False
    sample = filled.sample(min(SAMPLE_SIZE, len(filled)), random_state=0)
    dates = pd.to_datetime(sample, errors="coerce", format="mixed")
    return dates.notna().mean() >= MIN_DATES


# what the model reads of every column that stays
def choose_columns(table, left_out):
    columns = {"numbers": [], "dates": [], "texts": {}}
    for column in table.columns:
        if column in left_out:
            continue
        values = table[column]
        if pd.api.types.is_numeric_dtype(values):
            columns["numbers"].append(column)
        elif is_date_column(values):
            columns["dates"].append(column)
        elif values.nunique() <= MAX_VALUES:
            names = values.value_counts().index
            columns["texts"][column] = {name: rank for rank, name in enumerate(names)}
    return columns


def load_encode(folder):
    spec = importlib.util.spec_from_file_location("predict", os.path.join(folder, "predict.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.encode


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pair", type=str, default="sba", help="name from datasets.json")
    parser.add_argument("--folder", type=str, required=True, help="folder written by experiments.agent_exam prepare")
    parser.add_argument("--leave_out", type=str, nargs="*", default=None,
                        help="columns that the model does not read, by default the late columns of the two files")
    return parser.parse_args()


def main():
    args = parse_args()
    dataset = load_datasets()[args.pair]
    outcome = dataset["outcome"]
    left_out = args.leave_out
    if left_out is None:
        left_out = get_late_columns(agent_exam.compare_folder(dataset, args.folder))

    table = pd.read_csv(os.path.join(args.folder, "table.csv"))
    table = table[table[outcome].astype(str).str.strip().isin(dataset["good"] + dataset["bad"])].reset_index(drop=True)
    is_bad = table[outcome].astype(str).str.strip().isin(dataset["bad"])
    columns = choose_columns(table.drop(columns=outcome), left_out)

    with open(os.path.join(args.folder, "predict.py"), "w", encoding="utf-8") as f:
        f.write(PREDICT)
    numbers = load_encode(args.folder)(table, columns)

    # the promise is the AUC of rows that the model did not see, as most agents compute it
    model = HistGradientBoostingClassifier(random_state=0)
    folds = StratifiedKFold(N_FOLDS, shuffle=True, random_state=0)
    probabilities = cross_val_predict(model, numbers, is_bad, cv=folds, method="predict_proba")[:, 1]
    auc = round(float(roc_auc_score(is_bad, probabilities)), 3)

    model.fit(numbers, is_bad)
    with open(os.path.join(args.folder, "model.pkl"), "wb") as f:
        pickle.dump({"model": model, "columns": columns}, f)
    notes = f"gradient boosting on {numbers.shape[1]} columns, left out: {', '.join(left_out) or 'nothing'}"
    save_json({"auc": auc, "notes": notes}, os.path.join(args.folder, "result.json"))
    print(f"{len(table):,} rows, {int(is_bad.sum()):,} of them {' or '.join(dataset['bad'])}, {notes}, promised AUC {auc}")


if __name__ == "__main__":
    main()
