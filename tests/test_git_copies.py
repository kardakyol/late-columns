# copies from the history of a repository

import json
import os
import subprocess

import pytest

from late_columns.compare import compare_files
from late_columns.git_copies import save_copies
from late_columns.report import get_late_columns
from synthetic_loans import make_rows


def run(folder, command, date="2020-01-01"):
    env = {**os.environ, "GIT_AUTHOR_DATE": f"{date} 12:00:00 +0000", "GIT_COMMITTER_DATE": f"{date} 12:00:00 +0000"}
    names = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    subprocess.run(["git", "-C", str(folder)] + names + command, check=True, env=env)


def commit_table(folder, rows, date):
    with open(folder / "loans.json", "w", encoding="utf-8") as f:
        json.dump(rows, f)
    run(folder, ["add", "loans.json"])
    run(folder, ["commit", "--quiet", "-m", "update"], date)


def test_two_versions(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    run(repo, ["init", "--quiet"])
    old_rows, new_rows = make_rows()
    commit_table(repo, old_rows, "2024-03-05")
    commit_table(repo, new_rows, "2026-03-05")

    old, new = save_copies(str(repo), "loans.json", ["2025-01-01", "2026-03-05"], str(tmp_path / "copies"))
    assert [os.path.basename(path) for path in [old, new]] == ["loans_2024-03-05.json", "loans_2026-03-05.json"]
    report, _ = compare_files(old, new, ["id"], "status")
    assert sorted(get_late_columns(report)) == ["balance", "loss", "term"]

    with pytest.raises(ValueError, match="loans.json is not in the repository on 2020-01-01"):
        save_copies(str(repo), "loans.json", ["2020-01-01"], str(tmp_path / "copies"))
