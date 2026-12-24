# python side of the browser page, the steps of worker.js in the same order

import json
import sys

import pytest

from synthetic_loans import write_copies

sys.path.insert(0, "page")
page = pytest.importorskip("page")


def test_steps(tmp_path):
    old, new = write_copies(tmp_path)

    # possible keys and outcomes
    columns = {column["name"]: column for column in json.loads(page.inspect_files(old, new))}
    assert columns["id"]["is_key"]
    assert not columns["status"]["is_key"]
    assert dict(columns["status"]["values"])["failed"] > 0

    report = json.loads(page.run_comparison(old, new, ["id"], "status", ["paid"], ["failed"]))
    late = [result["column"] for result in report["columns"] if result["verdict"] in ["with_outcome", "until_outcome"]]
    assert sorted(late) == ["balance", "loss", "term"]
    assert report["missing_rows"] == []
    assert report["not_final"] == []

    # scores of the page, the amount alone separates the failed from the paid loans of this table
    effect = json.loads(page.run_model())
    scores = [effect["all_columns"]["test_new"], effect["without_late"]["test_old"], effect["old_values"]]
    assert all(auc > 0.95 for auc, _, _ in scores)
    assert effect["single_columns"] == {}

    path = str(tmp_path / "training.csv")
    assert page.save_table(path) == 200
