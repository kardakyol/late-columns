# download both copies of every dataset, the urls are in datasets.json
# python -m experiments.download --datasets sba tess

import argparse
import glob
import hashlib
import os
import time
import urllib.error
import urllib.request
import zipfile

import duckdb
import numpy as np
import pandas as pd

from experiments.common import load_datasets

WAIT_SECONDS = [10, 30, 60, 120]   # GitHub allows only a few downloads per minute


def download_file(url, path):
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    print(f"Downloading {url}")
    for seconds in WAIT_SECONDS:
        try:
            urllib.request.urlretrieve(url, path + ".part")
            os.rename(path + ".part", path)
            return
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
            print(f"Too many requests, next try in {seconds} s", flush=True)
            time.sleep(seconds)
    raise RuntimeError(f"Could not download {url}, try again later")


# has to be the file that was used for the results
def check_sha256(path, expected):
    with open(path, "rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != expected:
        raise ValueError(f"{path} is not the file that was used for the results")


# SBA copies of 2026, one SAS file per year or a single parquet file
def convert_sba(paths, target):
    tables = []
    for path in paths:
        if path.endswith(".parquet"):
            tables.append(pd.read_parquet(path))
        else:
            tables.append(pd.read_sas(path, encoding="latin1"))
    loans = pd.concat(tables, ignore_index=True)
    loans["LoanStatus"] = loans["LoanStatus"].replace("P I F", "PIF")   # as in the old copies
    loans.to_parquet(target, index=False)


# Kickstarter copies, a zip with many csv files, a project can be in several of them
# rows with the same date differ in the page they were found on, sorted as text the choice is always the same
def convert_kickstarter(path, target):
    folder = target.replace(".parquet", "")
    with zipfile.ZipFile(path) as archive:
        archive.extractall(folder)

    con = duckdb.connect(config={"memory_limit": "4GB"})
    con.execute(f"""
        copy (
            select *
            from read_csv('{folder}/*.csv', all_varchar=true, union_by_name=true, quote='"', escape='"',
                          strict_mode=false, parallel=false) as project
            qualify row_number() over (partition by id order by state_changed_at desc, cast(project as varchar)) = 1
        ) to '{target}'
    """)

    for csv_path in glob.glob(os.path.join(folder, "*.csv")):
        os.remove(csv_path)
    os.rmdir(folder)


# Bondora copies have no outcome column, a loan with a default date has failed even if it was repaid later
def convert_bondora(path, target):
    loans = pd.read_csv(path, dtype=str)
    loans["Outcome"] = "running"
    loans.loc[loans["Status"] == "Repaid", "Outcome"] = "repaid"
    loans.loc[loans["DefaultDate"].notna(), "Outcome"] = "defaulted"
    loans.to_parquet(target, index=False)


# Crunchbase exports, the address of a company starts with /company/ in 2013 and with /organization/ in 2015
# only its last part is kept, the export of 2013 is not UTF-8
def convert_crunchbase(path, target):
    try:
        companies = pd.read_csv(path, dtype=str)
    except UnicodeDecodeError:
        companies = pd.read_csv(path, dtype=str, encoding="cp1252")
    companies["permalink"] = companies["permalink"].str.split("/").str[-1]
    companies.to_parquet(target, index=False)


# games of the NFL, the result is a number of points and empty until the game is played
def convert_nfl(path, target):
    games = pd.read_csv(path, dtype=str)
    points = games["result"].astype(float)
    games["winner"] = np.select([points > 0, points < 0, points == 0], ["home", "away", "tie"], default="")
    games["winner"] = games["winner"].replace("", None)
    games.to_parquet(target, index=False)


def prepare_copy(copy, data_dir):
    target = os.path.join(data_dir, copy["file"])
    if os.path.exists(target):
        return

    # csv files are used as they are
    if target.endswith(".csv"):
        download_file(copy["urls"][0], target)
        check_sha256(target, copy["sha256"])
        return

    paths = []
    for url in copy["urls"]:
        path = os.path.join(data_dir, os.path.basename(url))
        download_file(url, path)
        paths.append(path)

    if copy["file"].startswith("bondora"):
        check_sha256(paths[0], copy["sha256"])
        convert_bondora(paths[0], target)
    elif copy["file"].startswith("crunchbase"):
        check_sha256(paths[0], copy["sha256"])
        convert_crunchbase(paths[0], target)
    elif copy["file"].startswith("nfl"):
        check_sha256(paths[0], copy["sha256"])
        convert_nfl(paths[0], target)
    elif paths[0].endswith(".zip"):
        check_sha256(paths[0], copy["sha256"])
        convert_kickstarter(paths[0], target)
    else:
        convert_sba(paths, target)

    for path in paths:
        os.remove(path)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--datasets", nargs="+", default=None, help="names from datasets.json, all if not given")
    return parser.parse_args()


def main():
    args = parse_args()
    datasets = load_datasets()
    for name in args.datasets or datasets:
        prepare_copy(datasets[name]["old"], args.data_dir)
        prepare_copy(datasets[name]["new"], args.data_dir)
        print(f"{name} ready")


if __name__ == "__main__":
    main()
