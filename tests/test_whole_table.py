# a model of the whole table, with a made-up table of races

import numpy as np
import pandas as pd

from experiments.whole_table import load_closed_rows, measure_whole_table
from late_columns.compare import compare_files
from synthetic_loans import write_copies


# the planned laps are overwritten with the laps that were run, a wet track is a weak real feature
def make_races(n, rng, is_new_season):
    is_wet = rng.random(n) < 0.5
    is_long = rng.random(n) < np.where(is_wet, 0.6, 0.3)
    planned = rng.choice([200, 300, 400], n)
    rows = pd.DataFrame({"is_wet": is_wet.astype(float), "planned_laps": planned.astype(float)})
    new_rows = rows.assign(planned_laps=planned + 5.0 * is_long)
    return (rows if is_new_season else new_rows), new_rows, is_long


def test_planned_laps_look_good_on_paper():
    rng = np.random.default_rng(0)
    closed_rows, _, closed_is_bad = make_races(800, rng, False)
    old_rows, new_rows, is_bad = make_races(200, rng, True)
    kinds = {"is_wet": "number", "planned_laps": "number"}
    excluded = {"none": [], "late_columns": ["planned_laps"]}
    results = measure_whole_table(closed_rows, closed_is_bad, old_rows, new_rows, is_bad, kinds, excluded)
    assert [results["n_closed"], results["n_new_outcomes"], results["n_bad"]] == [800, 200, int(is_bad.sum())]

    # the random split and the new values promise a score that the old values do not reach
    scores = results["excluded"]["none"]
    assert scores["paper"][0] > 0.95 and scores["new_values"][0] > 0.95
    assert scores["old_values"][0] < 0.75

    # without the late column the three scores agree
    scores = results["excluded"]["late_columns"]
    assert max(scores["paper"][0], scores["new_values"][0], scores["old_values"][0]) < 0.75
    assert scores["new_values"] == scores["old_values"]


# only rows that had their outcome in both copies, with the values of the new copy
def test_closed_rows(tmp_path):
    old_rows = [{"id": 1, "status": "paid", "term": 60}, {"id": 2, "status": "failed", "term": 60},
                {"id": 3, "status": "running", "term": 60}, {"id": 4, "status": "running", "term": 60}]
    new_rows = [{"id": 1, "status": "paid", "term": 60}, {"id": 2, "status": "failed", "term": 7},
                {"id": 3, "status": "failed", "term": 9}, {"id": 4, "status": "running", "term": 60}]
    old, new = write_copies(tmp_path, old_rows, new_rows)
    report, copies = compare_files(old, new, ["id"], "status", final=["failed", "paid"])
    dataset = {"key": ["id"], "outcome": "status", "good": ["paid"], "bad": ["failed"]}
    rows, is_bad = load_closed_rows(copies, dataset)
    assert rows["term"].tolist() == [60, 7]   # loans 1 and 2
    assert is_bad.tolist() == [False, True]
