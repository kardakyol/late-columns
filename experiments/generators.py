# power plants in the monthly reports of the EIA, the changelog of PUDL has every change with its month
# so this table shows what two copies cannot show, the month in which a cell got its new value
# python -m experiments.generators

import argparse
import os

import pandas as pd

from experiments.common import load_datasets, save_json
from experiments.download import check_sha256, download_file, prepare_copy
from late_columns.compare import compare_files
from late_columns.verdict import LATE_VERDICTS

KEY = ["plant_id_eia", "generator_id"]
NOT_COMPARED = KEY + ["report_date", "valid_until_date", "data_maturity", "operational_status"]
FIRST_YEAR = 2015   # the reports start in July 2015
LAST_YEAR = 2023
N_YEARS = 3


# all changes, empty cells as empty text so that two of them are equal
def load_changes(dataset, data_dir):
    copy = dataset["old"]
    path = os.path.join(data_dir, os.path.basename(copy["urls"][0]))
    download_file(copy["urls"][0], path)
    check_sha256(path, copy["sha256"])
    changes = pd.read_parquet(path).sort_values(KEY + ["report_date"], ignore_index=True)
    for column in changes.columns:
        if column not in ["report_date", "valid_until_date"]:
            changes[column] = changes[column].astype("string").fillna("").astype(object)
    return changes


def get_copy(changes, date):
    month = pd.Timestamp(date).date()
    is_valid = (changes["report_date"] <= month) & (changes["valid_until_date"] > month)
    return changes[is_valid].set_index(KEY)


# for the generators that were planned in the old copy and run in the new one
# was the last change of a cell before the first report that calls the generator existing, in it, or after it?
def count_moments(changes, old_date, new_date):
    old_copy, new_copy = get_copy(changes, old_date), get_copy(changes, new_date)
    planned = old_copy.index[old_copy["operational_status"] == "proposed"]
    built = planned.intersection(new_copy.index[new_copy["operational_status"] == "existing"])

    old_month, new_month = pd.Timestamp(old_date).date(), pd.Timestamp(new_date).date()
    history = changes[changes.set_index(KEY).index.isin(built) & (changes["report_date"] <= new_month)]
    is_existing = (history["operational_status"] == "existing") & (history["report_date"] > old_month)
    first_existing = history[is_existing].groupby(KEY)["report_date"].min()
    is_later_row = history.groupby(KEY).cumcount() > 0

    moments = {}
    for column in changes.columns:
        if column in NOT_COMPARED:
            continue
        differs = old_copy.loc[built, column] != new_copy.loc[built, column]
        changed = differs.index[differs.to_numpy()]
        if len(changed) == 0:
            continue

        # reports in which the cell differs from the report before
        is_change = is_later_row & (history[column] != history.groupby(KEY)[column].shift())
        last_change = history[is_change].groupby(KEY)["report_date"].max().reindex(changed)
        start = first_existing.reindex(changed)
        moments[column] = {
            "changed": len(changed),
            "before": round(float((last_change < start).mean()), 4),
            "same_report": round(float((last_change == start).mean()), 4),
            "after": round(float((last_change > start).mean()), 4),
        }
    return {"old": old_date, "new": new_date, "n_built": len(built), "moments": moments}


# the same comparison for every october, the verdicts should repeat
def compare_window(dataset, year, data_dir):
    copies = {}
    for side, date in [("old", f"{year}-10-01"), ("new", f"{year + N_YEARS}-10-01")]:
        copies[side] = {**dataset["old"], "date": date, "file": f"generators_{date[:7]}.parquet"}
        prepare_copy(copies[side], data_dir)

    report, loaded = compare_files(os.path.join(data_dir, copies["old"]["file"]), os.path.join(data_dir, copies["new"]["file"]),
                                   dataset["key"], dataset["outcome"], final=dataset["bad"], running=dataset["running"])
    loaded["con"].close()
    late = [result["column"] for result in report["columns"] if result["verdict"] in LATE_VERDICTS]
    return {"old": copies["old"]["date"], "new": copies["new"]["date"], "n_rows": report["n_rows"], "late": late}


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results")
    return parser.parse_args()


def main():
    args = parse_args()
    datasets = load_datasets()
    pairs = [datasets[name] for name in ["generators_2021", "generators_2026"]]
    changes = load_changes(pairs[0], args.data_dir)

    results = {"pairs": [], "windows": []}
    for dataset in pairs:
        results["pairs"].append(count_moments(changes, dataset["old"]["date"], dataset["new"]["date"]))
        print(f"{dataset['old']['date']} and {dataset['new']['date']}: {results['pairs'][-1]['n_built']} generators built")
    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        results["windows"].append(compare_window(pairs[0], year, args.data_dir))
        print(f"{year}: {len(results['windows'][-1]['late'])} late columns", flush=True)
    save_json(results, os.path.join(args.out_dir, "generators_moments.json"))


if __name__ == "__main__":
    main()
