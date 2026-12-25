# exit codes of the feature check

import os
import subprocess
import sys

import pytest

from late_columns.__main__ import main
from synthetic_loans import make_rows, write_copies


def run_check(monkeypatch, old, new, features):
    command = ["late-columns", old, new, "--key", "id", "--outcome", "status", "--features"] + features
    monkeypatch.setattr("sys.argv", command)
    with pytest.raises(SystemExit) as end:
        main()
    return end.value.code


def test_feature_check(tmp_path, monkeypatch, capsys):
    old, new = write_copies(tmp_path)
    assert run_check(monkeypatch, old, new, ["amount", "town"]) == 0
    assert "No late features" in capsys.readouterr().out

    assert run_check(monkeypatch, old, new, ["amount", "term"]) == 1
    assert "Late features: term" in capsys.readouterr().out

    # other spelling of the names
    assert run_check(monkeypatch, old, new, ["AMOUNT", "Term"]) == 1
    assert "Late features: Term" in capsys.readouterr().out

    # typing error
    assert run_check(monkeypatch, old, new, ["amount", "trem"]) == 2
    assert "Not among the compared columns: trem" in capsys.readouterr().out


# 100 failed and 5 paid loans
def test_too_few_outcomes(tmp_path, monkeypatch, capsys):
    old, new = write_copies(tmp_path, *make_rows(305))
    assert run_check(monkeypatch, old, new, ["amount", "town"]) == 2
    assert "Too few new outcomes for a check: paid" in capsys.readouterr().out


# the examples of a late column have letters that the console cannot print
def test_console_without_unicode(tmp_path):
    old_rows, new_rows = make_rows()
    for row in new_rows:
        if row["status"] == "failed":
            row["town"] = "Şişli"
    old, new = write_copies(tmp_path, old_rows, new_rows)
    command = [sys.executable, "-m", "late_columns", old, new, "--key", "id", "--outcome", "status"]
    result = subprocess.run(command, capture_output=True, env={**os.environ, "PYTHONIOENCODING": "ascii"})
    assert result.returncode == 0
    assert b"town" in result.stdout and b"Traceback" not in result.stderr


# the copies are not overwritten, also if the name is written in another way
@pytest.mark.parametrize("options", [["--save", "old.csv"], ["--json", "./new.csv"], ["--rename", "months"]])
def test_wrong_options(tmp_path, monkeypatch, capsys, options):
    old, new = write_copies(tmp_path)
    with open(old, encoding="utf-8") as f:
        content = f.read()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["late-columns", old, new, "--key", "id", "--outcome", "status"] + options)
    with pytest.raises(SystemExit) as end:
        main()
    assert end.value.code == 2
    assert "choose another file name" in capsys.readouterr().err or options[0] == "--rename"
    with open(old, encoding="utf-8") as f:
        assert f.read() == content


# running is not an outcome, 200 loans leave it
def test_running_as_outcome(tmp_path, monkeypatch, capsys):
    old, new = write_copies(tmp_path)
    command = ["late-columns", old, new, "--key", "id", "--outcome", "status"]
    monkeypatch.setattr("sys.argv", command + ["--good", "running", "--bad", "failed"])
    with pytest.raises(SystemExit):
        main()
    assert "rows still leave running, so this is not a final outcome" in capsys.readouterr().err

    # everything that has not failed yet is good
    monkeypatch.setattr("sys.argv", command + ["--bad", "failed", "--keep_open"])
    main()
    assert "300 rows, 100 failed" in capsys.readouterr().out


def test_unknown_outcome(tmp_path, monkeypatch, capsys):
    old, new = write_copies(tmp_path)
    monkeypatch.setattr("sys.argv", ["late-columns", old, new, "--key", "id", "--outcome", "status", "--final", "Paid"])
    with pytest.raises(SystemExit) as end:
        main()
    assert end.value.code == 2
    assert "Unknown outcome Paid" in capsys.readouterr().err
