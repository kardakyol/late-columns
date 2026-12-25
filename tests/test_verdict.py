# intervals, groups and verdicts

from late_columns.verdict import (
    build_groups,
    compute_z,
    find_final_outcomes,
    get_verdict,
    new_value_differs,
    newcombe_lower_bound,
    odds_ratio,
    wilson_interval,
)


def make_row(old_outcome, new_outcome, n_rows, changed=0):
    return {"old_outcome": old_outcome, "new_outcome": new_outcome, "n_rows": n_rows, "changed": [changed], "filled": [0]}


def test_wilson_interval():
    lower, upper = wilson_interval(0, 20)
    assert abs(lower) < 0.001
    assert round(upper, 3) == 0.161
    lower, upper = wilson_interval(10, 20)
    assert round(lower, 3) == 0.299
    assert round(upper, 3) == 0.701


# 56/70 against 48/80, example of Newcombe (1998), method 10
def test_newcombe_lower_bound():
    assert round(newcombe_lower_bound(56, 70, 48, 80), 4) == 0.0524


def test_compute_z():
    assert round(compute_z(1), 2) == 1.96
    assert round(compute_z(300), 2) == 3.76


def test_odds_ratio():
    assert odds_ratio(26, 100, 23, 100) < 2
    assert odds_ratio(87, 100, 8, 100) > 50


# count of n rows with the outcome got the new value, and other_count of other_n other rows
def test_new_value_differs():
    z = compute_z(10)
    assert new_value_differs(60, 60, 0, 900, z)
    assert new_value_differs(30, 60, 90, 900, z)
    assert not new_value_differs(60, 60, 890, 900, z)   # nearly all other rows got it too
    assert not new_value_differs(12, 60, 90, 900, z)    # odds ratio below three
    assert not new_value_differs(4, 60, 0, 900, z)      # fewer than five rows
    assert not new_value_differs(19, 19, 0, 900, z)     # too few rows with the outcome
    assert not new_value_differs(0, 0, 0, 0, z)         # column without a change


def test_final_outcomes():
    rows = [
        make_row("live", "paid", 900),
        make_row("live", "failed", 100),
        make_row("live", "live", 500),
        make_row("live", "late", 60),
        make_row("late", "failed", 50),
        make_row("late", "live", 20),
        make_row("paid", "paid", 5000),
        make_row("failed", "failed", 1000),
        make_row("failed", "paid", 20),
    ]
    assert find_final_outcomes(rows) == ["failed", "paid"]


def test_empty_outcome():
    rows = [make_row(None, "churned", 80), make_row(None, None, 900), make_row("churned", "churned", 200)]
    assert find_final_outcomes(rows) == ["churned"]
    groups = build_groups(rows, ["churned"], None, 1)
    assert groups["open"]["n_rows"] == 900
    assert groups["churned"]["n_rows"] == 80


def test_running_filter():
    rows = [make_row("draft", "paid", 10), make_row("live", "paid", 90), make_row("live", "live", 40)]
    groups = build_groups(rows, ["paid"], ["live"], 1)
    assert groups["paid"]["n_rows"] == 90


def get_verdict_of(rows, n_comparisons=2):
    groups = build_groups(rows, ["failed", "paid"], None, 1)
    return get_verdict(groups, ["failed", "paid"], 0, compute_z(n_comparisons))


# recovery costs go on after the outcome
def test_change_after_one_outcome():
    rows = [
        make_row("live", "failed", 100, changed=30),
        make_row("live", "paid", 100),
        make_row("live", "live", 100, changed=1),
        make_row("failed", "failed", 200, changed=50),
        make_row("paid", "paid", 200),
    ]
    assert get_verdict_of(rows) == "with_outcome"


def test_change_in_all_groups():
    rows = [
        make_row("live", "failed", 100, changed=30),
        make_row("live", "paid", 100, changed=30),
        make_row("live", "live", 100, changed=30),
        make_row("failed", "failed", 200, changed=50),
        make_row("paid", "paid", 200, changed=50),
    ]
    assert get_verdict_of(rows) == "always"


# only 5 closed rows with another outcome, no reference for the recovery costs
def test_too_few_closed_rows():
    rows = [
        make_row("live", "failed", 100, changed=30),
        make_row("live", "live", 100, changed=1),
        make_row("failed", "failed", 200, changed=50),
        make_row("paid", "paid", 5),
    ]
    assert get_verdict_of(rows) == "always"


# two of 51 projects were cancelled with another currency, no reason to call the column late
def test_two_changed_rows():
    rows = [
        make_row("live", "failed", 51, changed=2),
        make_row("live", "paid", 900),
        make_row("live", "live", 900),
        make_row("paid", "paid", 20000),
    ]
    assert get_verdict_of(rows) == "stable"


# 6 of 50 against 3% is enough for one column, but one of a thousand columns can look like this by chance
def test_many_columns():
    rows = [
        make_row("live", "failed", 50, changed=6),
        make_row("live", "live", 5000, changed=150),
        make_row("paid", "paid", 5000, changed=150),
    ]
    assert get_verdict_of(rows) == "with_outcome"
    assert get_verdict_of(rows, n_comparisons=2000) == "always"
