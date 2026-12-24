# verdict for every column, based on the change rates of the row groups

import math
from statistics import NormalDist

MIN_ROWS = 20           # smaller groups are not judged
MIN_CHANGED = 5         # changed rows, two of 51 can be chance
MIN_DIFFERENCE = 0.01   # change rate
MIN_ODDS_RATIO = 3

LATE_VERDICTS = ["with_outcome", "until_outcome"]


# 1.96 is the 95% interval of a single comparison
# with 100 columns some differences are chance, so the intervals get wider with every comparison (Bonferroni)
def compute_z(n_comparisons):
    return NormalDist().inv_cdf(1 - 0.025 / max(n_comparisons, 1))


# Wilson interval of a proportion
def wilson_interval(count, n, z=1.96):
    p = count / n
    denominator = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominator
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return centre - margin, centre + margin


# lower bound of the Newcombe interval for the difference of two proportions
def newcombe_lower_bound(count, n, other_count, other_n, z=1.96):
    p = count / n
    other_p = other_count / other_n
    lower, _ = wilson_interval(count, n, z)
    _, other_upper = wilson_interval(other_count, other_n, z)
    return p - other_p - math.sqrt((p - lower) ** 2 + (other_upper - other_p) ** 2)


# 87% against 8% is a ratio of 77, 26% against 23% only 1.2
def odds_ratio(count, n, other_count, other_n):
    odds = (count + 0.5) / (n - count + 0.5)
    other_odds = (other_count + 0.5) / (other_n - other_count + 0.5)
    return odds / other_odds


# does column i change clearly more often in the first group?
def changes_more(group, other, i, z):
    count, n = group["changed"][i], group["n_rows"]
    other_count, other_n = other["changed"][i], other["n_rows"]

    # no reference group
    if other_n < MIN_ROWS:
        lower, _ = wilson_interval(count, n, z)
        return lower > MIN_DIFFERENCE

    difference = newcombe_lower_bound(count, n, other_count, other_n, z)
    ratio = odds_ratio(count, n, other_count, other_n)
    return difference > MIN_DIFFERENCE and ratio > MIN_ODDS_RATIO


# a column that changes in all rows can still tell the outcome with its new values
# count of the n rows with the same old value got the same new value, in the rows with the outcome and in the other rows
def new_value_differs(count, n, other_count, other_n, z):
    if n < MIN_ROWS or other_n < MIN_ROWS or count < MIN_CHANGED:
        return False
    group = {"n_rows": n, "changed": [count]}
    other = {"n_rows": other_n, "changed": [other_count]}
    return changes_more(group, other, 0, z)


# many rows arrive at a final outcome and almost none leave it
def find_final_outcomes(rows):
    n_before = {}
    n_left = {}
    n_arrived = {}
    for row in rows:
        old, new = row["old_outcome"], row["new_outcome"]
        n_before[old] = n_before.get(old, 0) + row["n_rows"]
        if old != new:
            n_left[old] = n_left.get(old, 0) + row["n_rows"]
            n_arrived[new] = n_arrived.get(new, 0) + row["n_rows"]

    outcomes = sorted({row["new_outcome"] for row in rows if row["new_outcome"] is not None})
    final = []
    for outcome in outcomes:
        left = n_left.get(outcome, 0)
        if left <= n_arrived.get(outcome, 0) and left <= 0.1 * n_before.get(outcome, 0):
            final.append(outcome)
    return final


# one group per new outcome, "open" and "closed before"
# "closed before, not failed" has the closed rows of all other outcomes
def build_groups(rows, final, running, n_columns):
    names = final + ["open", "closed before"]
    names += [f"closed before, not {outcome}" for outcome in final]
    groups = {}
    for name in names:
        groups[name] = {"n_rows": 0, "changed": [0] * n_columns, "filled": [0] * n_columns}

    for row in rows:
        old, new = row["old_outcome"], row["new_outcome"]
        if old in final:
            # skip corrected outcomes, very rare
            if old != new:
                continue
            targets = ["closed before"]
            targets += [f"closed before, not {outcome}" for outcome in final if outcome != old]
        elif running is not None and old not in running:
            continue
        elif new in final:
            targets = [new]
        else:
            targets = ["open"]

        for name in targets:
            groups[name]["n_rows"] += row["n_rows"]
            for i in range(n_columns):
                groups[name]["changed"][i] += row["changed"][i]
                groups[name]["filled"][i] += row["filled"][i]
    return groups


# with_outcome    changes when the outcome is set or shortly before it, two copies do not show the day
# until_outcome   changes while the row is open, stops with the outcome
# always          changes in closed rows as well
# stable          almost no changes
def get_verdict(groups, final, i, z):
    all_groups = [groups[name] for name in final + ["open", "closed before"]]
    n_changed = sum(group["changed"][i] for group in all_groups)
    n_rows = sum(group["n_rows"] for group in all_groups)

    verdict = "stable"
    if n_changed > MIN_DIFFERENCE * n_rows:
        verdict = "always"

    for outcome in final:
        group = groups[outcome]
        if group["n_rows"] < MIN_ROWS or group["changed"][i] < MIN_CHANGED:
            continue

        # the costs of a failed loan change for years after the outcome, those of a paid loan do not
        others = groups[f"closed before, not {outcome}"]
        more_than_others = others["n_rows"] >= MIN_ROWS and changes_more(group, others, i, z)
        more_than_closed = changes_more(group, groups["closed before"], i, z)
        more_than_open = changes_more(group, groups["open"], i, z)

        if more_than_open and (more_than_closed or more_than_others):
            return "with_outcome"
        if more_than_closed:
            verdict = "until_outcome"
    return verdict
