# conversion of the downloaded files, with small tables instead of the public ones

import hashlib
import json
import zipfile

import numpy as np
import pandas as pd
import pytest

from experiments.download import (check_sha256_of_all, convert_f1, convert_football, convert_generators, convert_nascar,
                                  convert_vulnerabilities, flatten_vulnerability)
from experiments.model_effect import get_used_outcomes
from late_columns.effect import evaluate_columns


def test_nascar_finish(tmp_path):
    seasons = [
        [{"race_id": 1, "scheduled_laps": 200, "actual_laps": 203, "total_race_time": "3:01:10"},
         {"race_id": 2, "scheduled_laps": 200, "actual_laps": 200, "total_race_time": "2:50:00"}],
        [{"race_id": 3, "scheduled_laps": 160, "actual_laps": 120, "total_race_time": "1:40:00"},
         {"race_id": 4, "scheduled_laps": 160, "actual_laps": 160, "total_race_time": None}],
    ]
    paths = []
    for i, races in enumerate(seasons):
        paths.append(str(tmp_path / f"{2024 + i}_schedule.csv"))
        pd.DataFrame(races).to_csv(paths[-1], index=False)

    target = str(tmp_path / "nascar.parquet")
    convert_nascar(paths, target)
    races = pd.read_parquet(target)
    assert races["finish"].tolist()[:3] == ["overtime", "scheduled", "shortened"]
    assert races["finish"].isna().tolist() == [False, False, False, True]   # the last race is not run yet


# a race counts as run when the release has results for it
def test_f1_races(tmp_path):
    path = str(tmp_path / "f1db-csv.zip")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("f1db-races.csv", "id,year,grandPrixId,laps\n1,2025,australia,57\n2,2025,china,56\n")
        z.writestr("f1db-races-race-results.csv", "raceId,positionNumber,driverId\n1,1,norris\n1,2,verstappen\n")
    target = str(tmp_path / "f1.parquet")
    convert_f1(path, target)
    races = pd.read_parquet(target)
    assert races["race"].iloc[0] == "run"
    assert races["race"].isna().tolist() == [False, True]   # the second race has no results yet
    assert races["laps"].tolist() == ["57", "56"]


def test_football_winner(tmp_path):
    header = "code,finished,team_h,team_a,team_h_score,team_a_score\n"
    seasons = [header + "1,True,1,2,2,0\n2,True,3,4,1,1\n", header + "3,True,1,3,0,3\n4,False,2,4,,\n"]
    paths = []
    for i, text in enumerate(seasons):
        paths.append(str(tmp_path / f"{i}_fixtures.csv"))
        with open(paths[-1], "w", encoding="utf-8") as f:
            f.write(text)
    target = str(tmp_path / "football.parquet")
    convert_football(paths, target)
    matches = pd.read_parquet(target)
    assert matches["winner"].tolist()[:3] == ["home", "draw", "away"]
    assert matches["winner"].isna().tolist() == [False, False, False, True]   # the last match is not played yet


def test_hash_of_several_files(tmp_path):
    paths = []
    for name, text in [("a.csv", b"one\n"), ("b.csv", b"two\n")]:
        paths.append(str(tmp_path / name))
        with open(paths[-1], "wb") as f:
            f.write(text)
    check_sha256_of_all(paths, hashlib.sha256(b"one\ntwo\n").hexdigest())
    with pytest.raises(ValueError, match="not the files"):
        check_sha256_of_all(paths[::-1], hashlib.sha256(b"one\ntwo\n").hexdigest())


def test_generators_of_a_month(tmp_path):
    day = pd.Timestamp
    changes = pd.DataFrame([
        {"report_date": day("2023-01-01").date(), "valid_until_date": day("2023-06-01").date(), "plant_id_eia": 1,
         "generator_id": "A", "operational_status": "proposed", "capacity_mw": 100.0, "data_maturity": "monthly_update"},
        {"report_date": day("2023-06-01").date(), "valid_until_date": day("2024-01-01").date(), "plant_id_eia": 1,
         "generator_id": "A", "operational_status": "existing", "capacity_mw": 96.5, "data_maturity": "monthly_update"},
    ])
    path = str(tmp_path / "changes.parquet")
    changes.to_parquet(path, index=False)

    for date, status, capacity in [("2023-05-01", "proposed", 100.0), ("2023-06-01", "existing", 96.5)]:
        target = str(tmp_path / f"{date}.parquet")
        convert_generators(path, target, date)
        generators = pd.read_parquet(target)
        assert generators[["operational_status", "capacity_mw"]].values.tolist() == [[status, capacity]]
        assert "report_date" not in generators.columns

    # no report after the last one
    convert_generators(path, str(tmp_path / "later.parquet"), "2024-01-01")
    assert len(pd.read_parquet(tmp_path / "later.parquet")) == 0


RECORD = {
    "id": "CVE-2025-0001", "sourceIdentifier": "cna@example.org", "published": "2025-03-01T10:00:00.000",
    "lastModified": "2026-05-02T10:00:00.000", "vulnStatus": "Analyzed",
    "descriptions": [{"lang": "es", "value": "texto"}, {"lang": "en", "value": "text"}],
    "metrics": {"cvssMetricV31": [
        {"type": "Secondary", "cvssData": {"baseScore": 7.5, "vectorString": "CVSS:3.1/AV:N"}, "exploitabilityScore": 3.9},
        {"type": "Primary", "cvssData": {"baseScore": 9.8, "vectorString": "CVSS:3.1/AV:N/AC:L"}, "impactScore": 5.9},
    ]},
    "weaknesses": [{"type": "Primary", "description": [{"lang": "en", "value": "CWE-79"}]}],
    "configurations": [{"nodes": [{"cpeMatch": [{"criteria": "cpe:2.3:a:vendor:product:1.0:*:*:*:*:*:*:*"}]}]}],
    "references": [{"url": "https://example.org/a", "tags": ["Exploit", "Third Party Advisory"]},
                   {"url": "https://example.org/b"}],
    "cisaExploitAdd": "2026-05-01", "cisaActionDue": "2026-05-22",
}


def test_flatten_vulnerability():
    row = flatten_vulnerability(RECORD)
    assert row["description"] == "text"
    assert row["cvss3_score"] == 9.8   # the score of the NVD, not the one of the other source
    assert row["n_cvss3_scores"] == 2
    assert row["cwe"] == "CWE-79"
    assert row["first_product"] == "vendor:product"
    assert [row["n_references"], row["n_exploit_references"], row["n_advisory_references"]] == [2, 1, 1]
    assert row["exploited"] == "yes"

    # a record with almost nothing in it
    row = flatten_vulnerability({"id": "CVE-2025-0002"})
    assert row["exploited"] == "no"
    assert row["cvss3_score"] is None and row["first_product"] is None and row["n_references"] == 0


def test_vulnerability_folders(tmp_path):
    folder = tmp_path / "CVE-2025" / "CVE-2025-00xx"
    folder.mkdir(parents=True)
    for record in [RECORD, {"id": "CVE-2025-0002"}]:
        with open(folder / f"{record['id']}.json", "w", encoding="utf-8") as f:
            json.dump(record, f)
    target = str(tmp_path / "vulnerabilities.parquet")
    convert_vulnerabilities(str(tmp_path), target)
    assert pd.read_parquet(target)["exploited"].tolist() == ["yes", "no"]


def test_used_outcomes():
    dataset = {"good": ["paid"], "bad": ["failed"], "running": ["open"]}
    assert get_used_outcomes(dataset) == ["paid", "failed"]
    assert get_used_outcomes({**dataset, "good": [], "keep_open": True}) == ["failed", "open"]


# 25 bad outcomes in 100,000 rows, a random sample of 10,000 rows would keep two or three of them
def test_rare_outcome_keeps_its_rows():
    rng = np.random.default_rng(0)
    is_bad = np.zeros(100000, dtype=bool)
    is_bad[rng.choice(100000, 25, replace=False)] = True
    old = rng.normal(size=(100000, 1))
    new = old + 5 * is_bad[:, None]
    features = {"columns": ["amount"], "old": old, "new": new, "is_category": np.array([False]), "is_bad": is_bad}
    scores = evaluate_columns(features, ["amount"])["amount"]
    assert scores["new"][0] > 0.95
    assert scores["old"][0] < 0.75
