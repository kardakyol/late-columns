# exit codes of the feature check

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

    # typing error
    assert run_check(monkeypatch, old, new, ["amount", "trem"]) == 2
    assert "Not in both copies: trem" in capsys.readouterr().out


# 100 failed and 5 paid loans
def test_too_few_outcomes(tmp_path, monkeypatch, capsys):
    old, new = write_copies(tmp_path, *make_rows(305))
    assert run_check(monkeypatch, old, new, ["amount", "town"]) == 2
    assert "Too few new outcomes for a check: paid" in capsys.readouterr().out


def test_unknown_outcome(tmp_path, monkeypatch, capsys):
    old, new = write_copies(tmp_path)
    monkeypatch.setattr("sys.argv", ["late-columns", old, new, "--key", "id", "--outcome", "status", "--final", "Paid"])
    with pytest.raises(SystemExit) as end:
        main()
    assert end.value.code == 2
    assert "Unknown outcome Paid" in capsys.readouterr().err
