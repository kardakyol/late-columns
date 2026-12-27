# download both copies of every dataset, the urls are in datasets.json
# python -m experiments.download --datasets sba tess

import argparse
import glob
import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
import zipfile

import duckdb
import numpy as np
import pandas as pd

from experiments.common import load_datasets, load_exam_pairs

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


# the same check for a copy that consists of several files
def check_sha256_of_all(paths, expected):
    digest = hashlib.sha256()
    for path in paths:
        with open(path, "rb") as f:
            digest.update(f.read())
    if digest.hexdigest() != expected:
        raise ValueError(f"{paths[0]} and the files after it are not the files that were used for the results")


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


# races of NASCAR, one file per season
# a race counts as run when its race time is known, the winner is missing in some old seasons
# overtime means more laps than scheduled, the cell is empty until the race is run
def convert_nascar(paths, target):
    races = pd.concat([pd.read_csv(path, dtype=str) for path in paths], ignore_index=True)
    is_run = races["total_race_time"].notna()
    more_laps = races["actual_laps"].astype(float) - races["scheduled_laps"].astype(float)
    races["finish"] = np.select([more_laps > 0, more_laps < 0], ["overtime", "shortened"], default="scheduled")
    races["finish"] = races["finish"].where(is_run)
    races.to_parquet(target, index=False)


# calendar of Formula 1 from a release of F1DB, a zip with one csv file per table
# a race counts as run when it has a result, the cell is empty until then
def convert_f1(path, target):
    with zipfile.ZipFile(path) as z:
        with z.open("f1db-races.csv") as f:
            races = pd.read_csv(f, dtype=str)
        with z.open("f1db-races-race-results.csv") as f:
            results = pd.read_csv(f, dtype=str)
    races["race"] = np.where(races["id"].isin(results["raceId"]), "run", None)
    races.to_parquet(target, index=False)


# matches of the Premier League from the game Fantasy Premier League, one file per season
# the winner is empty until the match is finished
def convert_football(paths, target):
    matches = pd.concat([pd.read_csv(path, dtype=str) for path in paths], ignore_index=True)
    is_finished = matches["finished"].str.lower() == "true"
    goals = matches["team_h_score"].astype(float) - matches["team_a_score"].astype(float)
    matches["winner"] = np.select([goals > 0, goals < 0], ["home", "away"], default="draw")
    matches["winner"] = matches["winner"].where(is_finished)
    matches.to_parquet(target, index=False)


# monthly reports of the EIA about every generator, PUDL keeps one row per change
# the copy of a month has the rows that were valid in that month
def convert_generators(path, target, date):
    changes = pd.read_parquet(path)
    month = pd.Timestamp(date).date()   # the file has dates without a time
    is_valid = (changes["report_date"] <= month) & (changes["valid_until_date"] > month)
    generators = changes[is_valid].drop(columns=["report_date", "valid_until_date", "data_maturity"])
    generators.to_parquet(target, index=False)


# one tag of a large Git repository, only the given folders and without the history
def download_tag(repo, tag, commit, folders, path):
    if not os.path.exists(path):
        os.makedirs(path)
        for command in [["init", "-q"], ["remote", "add", "origin", repo], ["sparse-checkout", "set"] + folders,
                        ["fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", f"refs/tags/{tag}:refs/tags/{tag}"],
                        ["checkout", "-q", tag]]:
            subprocess.run(["git"] + command, cwd=path, check=True)
    found = subprocess.run(["git", "rev-parse", "HEAD"], cwd=path, check=True, capture_output=True, text=True)
    if found.stdout.strip() != commit:
        raise ValueError(f"{path} is not the commit that was used for the results")


# entry of the given kind, the one of the NVD itself if there are several
def choose_primary(entries):
    for entry in entries:
        if entry.get("type") == "Primary":
            return entry
    return entries[0] if entries else {}


# one row per vulnerability with the fields that models of exploitation use
# the record is on the list of exploited vulnerabilities of CISA when cisaExploitAdd is filled
def flatten_vulnerability(record):
    metrics = record.get("metrics", {})
    cvss3_entries = metrics.get("cvssMetricV31", []) + metrics.get("cvssMetricV30", [])
    cvss3 = choose_primary(cvss3_entries)
    cvss4 = choose_primary(metrics.get("cvssMetricV40", []))
    cvss2 = choose_primary(metrics.get("cvssMetricV2", []))
    ssvc = {}
    for entry in metrics.get("ssvcV203", []):
        for option in entry.get("ssvcData", {}).get("options", []):
            ssvc.update(option)

    descriptions = [text["value"] for text in record.get("descriptions", []) if text.get("lang") == "en"]
    weaknesses = record.get("weaknesses", [])
    cwes = [text["value"] for text in choose_primary(weaknesses).get("description", [])]
    matches = [match for configuration in record.get("configurations", [])
               for node in configuration.get("nodes", []) for match in node.get("cpeMatch", [])]
    references = record.get("references", [])
    tags = [tag for reference in references for tag in reference.get("tags", [])]

    return {
        "id": record["id"],
        "source": record.get("sourceIdentifier"),
        "published": record.get("published"),
        "last_modified": record.get("lastModified"),
        "status": record.get("vulnStatus"),
        "tags": ", ".join(tag for entry in record.get("cveTags", []) for tag in entry.get("tags", [])) or None,
        "description": descriptions[0] if descriptions else None,
        "cvss3_score": cvss3.get("cvssData", {}).get("baseScore"),
        "cvss3_vector": cvss3.get("cvssData", {}).get("vectorString"),
        "cvss3_exploitability": cvss3.get("exploitabilityScore"),
        "cvss3_impact": cvss3.get("impactScore"),
        "n_cvss3_scores": len(cvss3_entries),
        "cvss4_score": cvss4.get("cvssData", {}).get("baseScore"),
        "cvss2_score": cvss2.get("cvssData", {}).get("baseScore"),
        "ssvc_exploitation": ssvc.get("exploitation"),
        "ssvc_automatable": ssvc.get("automatable"),
        "ssvc_technical_impact": ssvc.get("technicalImpact"),
        "cwe": cwes[0] if cwes else None,
        "n_weaknesses": len(weaknesses),
        "n_products": len(matches),
        "first_product": ":".join(matches[0]["criteria"].split(":")[3:5]) if matches else None,
        "n_references": len(references),
        "n_exploit_references": tags.count("Exploit"),
        "n_patch_references": tags.count("Patch"),
        "n_advisory_references": tags.count("Vendor Advisory") + tags.count("Third Party Advisory"),
        "cisa_exploit_add": record.get("cisaExploitAdd"),
        "cisa_action_due": record.get("cisaActionDue"),
        "cisa_required_action": record.get("cisaRequiredAction"),
        "cisa_vulnerability_name": record.get("cisaVulnerabilityName"),
        "exploited": "yes" if record.get("cisaExploitAdd") else "no",
    }


# a fifth of the police reports, the same ones in both copies
def convert_los_angeles(path, target):
    reports = pd.read_csv(path, dtype=str)
    is_kept = [hashlib.md5(number.encode()).digest()[0] < 51 for number in reports["DR_NO"]]
    reports[is_kept].to_parquet(target, index=False)


# animals of the shelter of San Jose, one file per fiscal year
def convert_san_jose(paths, target):
    animals = pd.concat([pd.read_csv(path, dtype=str, encoding_errors="replace") for path in paths], ignore_index=True)
    animals.to_parquet(target, index=False)


# permits of Seattle, the older copy is a csv file that a spreadsheet program saved, the newer one has types
# a date like 10/3/05 0:00 is not read as a date, so dates and numbers get the same form in both copies
def convert_seattle(path, target):
    if path.endswith(".parquet"):
        permits = pd.read_parquet(path)
        dates = ["applied_date", "issued_date", "expires_date", "completed_date"]
        numbers = ["housing_units", "housing_units_removed", "housing_units_added", "est_project_cost", "latitude", "longitude"]
        for column in dates:
            permits[column] = permits[column].dt.strftime("%Y-%m-%d")
    else:
        permits = pd.read_csv(path, dtype=str, encoding_errors="replace")
        dates = ["AppliedDate", "IssuedDate", "ExpiresDate", "CompletedDate"]
        numbers = ["HousingUnits", "HousingUnitsRemoved", "HousingUnitsAdded", "EstProjectCost", "Latitude", "Longitude"]
        for column in dates:
            permits[column] = pd.to_datetime(permits[column], format="%m/%d/%y %H:%M").dt.strftime("%Y-%m-%d")

    for column in numbers:
        permits[column] = permits[column].astype(float)
    permits.to_parquet(target, index=False)


# complaints about the police of Chicago, the older copy writes most numbers without the year of the complaint
# 1046336 of June 2011 is 2011-1046336 in the newer copy
# a finding has one result per allegation and more than a thousand mixtures, the outcome is if one of them is Sustained
def convert_chicago_complaints(path, target):
    complaints = pd.read_csv(path, dtype=str)
    has_year = complaints["LOG_NO"].str.contains("-")
    year = complaints["COMPLAINT_DATE"].str[6:10]   # 06/21/2011 05:36:46 PM
    complaints["LOG_NO"] = complaints["LOG_NO"].where(has_year, year + "-" + complaints["LOG_NO"])

    findings = complaints["FINDING_CODE"]
    parts = findings.fillna("").str.split("|")
    is_sustained = parts.apply(lambda results: any(result.strip() == "Sustained" for result in results))
    outcome = is_sustained.map({True: "sustained", False: "none sustained"})
    complaints["FINDING_CODE"] = outcome.where(findings.notna())
    complaints.to_parquet(target, index=False)


# animals of the shelter of Broward County, the older copy is UTF-8 with times in UTC, the newer one cp1252 with local times
# the older copy writes an empty number as 0, so the newer one gets the same 0, a missing date is 1900-01-01 in both
def convert_broward(path, target):
    try:
        animals = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    except UnicodeDecodeError:
        animals = pd.read_csv(path, dtype=str, encoding="cp1252")
    animals = animals.rename(columns={"Impound Number": "Impound_Number"})

    days = ["IntakeDate", "OutcomeDate", "DateofBirth", "IntakeWeightDate", "OutcomeWeightDate", "WeightDate"]
    times = ["LatestUpdate", "Extra11"]
    for column in days + times:
        is_utc = animals[column].str.endswith("+00").any()
        dates = pd.to_datetime(animals[column], format="ISO8601", utc=is_utc)
        if is_utc:
            dates = dates.dt.tz_convert("America/New_York")
        text = dates.dt.strftime("%Y-%m-%d" if column in days else "%Y-%m-%d %H:%M:%S")
        animals[column] = text.where(text.str[:10] != "1900-01-01")

    numbers = ["OutcomeFiscalYear", "OutcomeCalendarYear", "IntakeAgeInDays", "OutcomeAgeInDays", "LengthOfStay",
               "IsValidOutcome", "IsLiveRelease"]
    for column in numbers:
        animals[column] = animals[column].fillna("0")
    animals.to_parquet(target, index=False)


# animals of the shelter of Dallas, without the reports of lost and found animals and the intakes of supplies
# the older copy writes 10/08/2025, 17:16:00.0000000 and 011602 where the newer one has 2025-10-08T00:00:00.000, 17:16:00 and 11602
def convert_dallas(path, target):
    animals = pd.read_csv(path, dtype=str)
    is_kennel = animals["kennel_number"].str.startswith(("LOST", "FOUND", "RESOURCE"), na=False)
    is_subtype = animals["intake_subtype"].isin(["WEB", "LOST", "FOUND"])
    is_type = animals["intake_type"].isin(["LOST", "FOUND", "RESOURCE"])
    animals = animals[~(is_kennel | is_subtype | is_type)].reset_index(drop=True)

    for column in ["intake_date", "due_out", "outcome_date"]:
        dates = animals[column]
        has_slash = dates.str.contains("/", na=False)
        turned = dates.str[6:10] + "-" + dates.str[:2] + "-" + dates.str[3:5]
        animals[column] = turned.where(has_slash, dates.str[:10])
    for column in ["intake_time", "outcome_time"]:
        animals[column] = animals[column].str[:8]
    animals["census_tract"] = animals["census_tract"].str.lstrip("0").replace("", "0")
    animals.to_parquet(target, index=False)


# records of the NVD as the mirror of Fraunhofer FKIE keeps them, one json file per vulnerability
def convert_vulnerabilities(folder, target):
    rows = []
    for path in sorted(glob.glob(os.path.join(folder, "CVE-*", "**", "CVE-*.json"), recursive=True)):
        with open(path, encoding="utf-8") as f:
            rows.append(flatten_vulnerability(json.load(f)))
    pd.DataFrame(rows).to_parquet(target, index=False)


def prepare_copy(copy, data_dir):
    target = os.path.join(data_dir, copy["file"])
    if os.path.exists(target):
        return

    # a tag of a Git repository
    if "tag" in copy:
        folder = os.path.join(data_dir, copy["tag"])
        download_tag(copy["repo"], copy["tag"], copy["commit"], copy["folders"], folder)
        convert_vulnerabilities(folder, target)
        return

    # csv files are used as they are
    if target.endswith(".csv"):
        download_file(copy["urls"][0], target)
        check_sha256(target, copy["sha256"])
        return

    # the files of several seasons can have the same name
    paths = []
    for i, url in enumerate(copy["urls"]):
        name = os.path.basename(url) if len(copy["urls"]) == 1 else f"{i}_{os.path.basename(url)}"
        path = os.path.join(data_dir, name)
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
    elif copy["file"].startswith("generators"):
        check_sha256(paths[0], copy["sha256"])
        convert_generators(paths[0], target, copy["date"])
    elif copy["file"].startswith("nascar"):
        check_sha256_of_all(paths, copy["sha256"])
        convert_nascar(paths, target)
    elif copy["file"].startswith("football"):
        check_sha256_of_all(paths, copy["sha256"])
        convert_football(paths, target)
    elif copy["file"].startswith("los_angeles"):
        check_sha256(paths[0], copy["sha256"])
        convert_los_angeles(paths[0], target)
    elif copy["file"].startswith("san_jose"):
        check_sha256_of_all(paths, copy["sha256"])
        convert_san_jose(paths, target)
    elif copy["file"].startswith("seattle"):
        check_sha256(paths[0], copy["sha256"])
        convert_seattle(paths[0], target)
    elif copy["file"].startswith("chicago_complaints"):
        check_sha256(paths[0], copy["sha256"])
        convert_chicago_complaints(paths[0], target)
    elif copy["file"].startswith("broward"):
        check_sha256(paths[0], copy["sha256"])
        convert_broward(paths[0], target)
    elif copy["file"].startswith("dallas"):
        check_sha256(paths[0], copy["sha256"])
        convert_dallas(paths[0], target)
    elif copy["file"].startswith("f1"):
        check_sha256(paths[0], copy["sha256"])
        convert_f1(paths[0], target)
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
    datasets = load_exam_pairs()
    for name in args.datasets or load_datasets():
        prepare_copy(datasets[name]["old"], args.data_dir)
        prepare_copy(datasets[name]["new"], args.data_dir)
        print(f"{name} ready")


if __name__ == "__main__":
    main()
