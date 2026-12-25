# text output of the comparison

import json

from late_columns.verdict import LATE_VERDICTS, MIN_ROWS

GROUP_INFO = {
    "open": "no final outcome yet",
    "closed before": "final outcome already in the old copy",
}
TITLES = {
    "with_outcome": "Changed with the outcome or on the way to it (late, do not train on the new values)",
    "until_outcome": "Changed until the outcome (late, use the value of the decision date)",
    "always": "Changed in all groups (the change is not caused by the outcome)",
}


def format_share(share):
    if share is None:
        return "-"
    if 0 < share < 0.01:
        return f"{100 * share:.1f}%"
    return f"{100 * share:.0f}%"


# short form of a cell for the examples
def format_value(value, max_length=24):
    if value is None:
        return "empty"
    value = " ".join(value.split()).replace(" 00:00:00", "")   # no line breaks in the table
    if value != ".0":   # some exports write zero like this
        value = value.removesuffix(".0")
    if len(value) > max_length:
        return value[:max_length - 3] + "..."
    return value


# highest change rate first
def get_late_results(report):
    late = [result for result in report["columns"] if result["verdict"] in LATE_VERDICTS]
    return sorted(late, key=lambda result: -max(result["changed"][name] for name in report["final_outcomes"]))


def get_late_columns(report):
    return [result["column"] for result in get_late_results(report)]


# one line per column, one change rate per group
def format_table(results, names):
    lines = [["Column"] + [format_value(name) for name in names] + ["Examples"]]
    for result in results:
        shares = [format_share(result["changed"].get(name)) for name in names]
        examples = [f"{format_value(old)} -> {format_value(new)}" for old, new in result.get("examples", [])]
        lines.append([result["column"]] + shares + [", ".join(examples[:2])])

    # first column left-aligned, change rates right-aligned
    widths = [max(len(line[i]) for line in lines) for i in range(len(names) + 1)]
    text = []
    for line in lines:
        cells = [line[0].ljust(widths[0])]
        for cell, width in zip(line[1:-1], widths[1:]):
            cells.append(cell.rjust(width))
        cells.append(line[-1])
        text.append("  ".join(cells).rstrip())
    return "\n".join(text)


# most common change of the rows with the outcome, and how often the other rows with that old value got it
def format_new_values(new_values):
    width = max(len(value["column"]) for value in new_values)
    lines = []
    for value in new_values:
        change = f"{format_value(value['old'])} -> {'any value' if value['any_value'] else format_value(value['new'])}"
        lines.append(f"{value['column']:<{width}}  {change} in {format_share(value['share'])} of the rows with "
                     f"{format_value(value['outcome'])}, in {format_share(value['other_share'])} of the other rows")
    return "\n".join(lines)


# a loan table without the failed loans looks better than it was
def format_missing(missing_rows, n_old):
    n_missing = sum(row["missing"] for row in missing_rows)
    groups = [f"{format_value(row['outcome'])} {row['missing']:,} of {row['n_rows']:,}" for row in missing_rows[:5]]
    return (f"Rows of the old copy that are not in the new copy: {n_missing:,} of {n_old:,}, "
            f"by old outcome: {', '.join(groups)}")


def format_report(report):
    n_rows = report["n_rows"]
    names = [name for name in report["final_outcomes"] + ["open", "closed before"] if n_rows[name] > 0]

    # groups
    text = [f"Rows in both copies: {report['rows_in_both']:,}"]
    if "rows_in_old_copy" in report:
        text[0] += f" (old copy {report['rows_in_old_copy']:,}, new copy {report['rows_in_new_copy']:,})"
    for name in names:
        info = GROUP_INFO.get(name, "outcome set between the copies")
        if name in report["final_outcomes"] and n_rows[name] < MIN_ROWS:
            info += ", too few rows for a verdict"
        text.append(f"  {format_value(name):<24} {n_rows[name]:>9,}  {info}")

    if report.get("no_new_rows"):
        text.append(f"No row received these outcomes between the copies: {', '.join(report['no_new_rows'])}")

    # a customer that is still active has no outcome yet
    if report.get("not_final"):
        text.append(f"Rows still leave these outcomes, so they are not final: {', '.join(report['not_final'])}. "
                    "If nothing happened is the good outcome, give only --bad and use --keep_open.")

    # the closed rows show which changes have nothing to do with the outcome
    if n_rows["closed before"] < MIN_ROWS:
        text.append(f"Fewer than {MIN_ROWS} rows had a final outcome in the old copy, "
                    "so a column that changes in all rows is listed as late as well.")

    # changed columns
    always = [result for result in report["columns"] if result["verdict"] == "always"]
    for verdict in TITLES:
        results = [result for result in get_late_results(report) + always if result["verdict"] == verdict]
        if results:
            text.append(f"\n{TITLES[verdict]}\n")
            text.append(format_table(results, names))

    # the number of changes says nothing about these columns, their new values do
    if report.get("new_values"):
        text.append("\nNew value depends on the outcome (changed in all groups or only in the new copy, check these "
                    "by hand)\n")
        text.append(format_new_values(report["new_values"]))
    elif "new_values" not in report and (always or report["only_in_new_copy"]):   # tables of a database
        text.append("\nThe new values of the columns that changed in all groups or are only in the new copy were not "
                    "compared. This is done for files only.")

    # remaining columns and skipped rows
    text.append("")
    stable = [result["column"] for result in report["columns"] if result["verdict"] == "stable"]
    if stable:
        text.append(f"Stable columns: {', '.join(stable)}")
    if report["only_in_new_copy"]:
        text.append(f"Only in the new copy, no old values to compare: {', '.join(report['only_in_new_copy'])}")
    if report.get("not_compared"):   # lists and other types of a database
        text.append(f"Not compared because of their type: {', '.join(report['not_compared'])}")
    if report.get("missing_rows"):
        text.append(format_missing(report["missing_rows"], report["rows_in_old_copy"]))
    if report.get("rows_without_unique_key", 0) > 0:
        text.append(f"Skipped rows with an empty or duplicate key: {report['rows_without_unique_key']:,}")
    n_broken = report.get("broken_lines", 0)
    if n_broken > 0:
        text.append(f"Skipped broken lines: {n_broken}{' or more, check the files' if n_broken >= 1000 else ''}")
    if report.get("latin_1_copy"):
        text.append(f"The {report['latin_1_copy']} copy is not UTF-8 and was read as Latin-1, special characters were "
                    "ignored. Save both copies as UTF-8 if the texts are in another alphabet.")

    # as a list, easy to copy for a person or an agent
    late = get_late_columns(report)
    if late:
        text.append("\nAll late columns\n")
        text.append(json.dumps(late, ensure_ascii=False))
    return "\n".join(text)


def format_auc(scores):
    auc, lower, upper = scores
    return f"{auc:.3f} [{lower:.3f}-{upper:.3f}]"


# the intervals of the old and the new values do not overlap
def says_more(scores):
    return scores["new"][1] > scores["old"][2]


# largest difference first, columns below 0.01 only by name
def format_single_columns(single_columns):
    differences = {column: scores["new"][0] - scores["old"][0] for column, scores in single_columns.items()}
    columns = sorted(differences, key=lambda column: -abs(differences[column]))
    shown = [column for column in columns if abs(differences[column]) >= 0.01]

    width = max([len(column) for column in shown] + [28]) + 2
    text = [f"{'changed column alone':<{width}}{'old values':<23}new values"]
    for column in shown:
        scores = single_columns[column]
        text.append(f"{column:<{width}}{format_auc(scores['old']):<23}{format_auc(scores['new'])}")
    if len(shown) < len(columns):
        text.append(f"No difference: {', '.join(column for column in columns if column not in shown)}")
    return text


# output of measure_effect in effect.py
def format_effect(effect, bad, late):
    old_values = format_auc(effect["old_values"])
    lines = [("trained on", "test on new values", "test on old values")]
    for key, title in [("all_columns", "new values"), ("without_late", "new values, no late columns")]:
        lines.append((title, format_auc(effect[key]["test_new"]), format_auc(effect[key]["test_old"])))
    lines.append(("old values", "", old_values))

    text = [f"\nModel effect, AUC with 95% interval ({effect['n_rows']:,} rows, {effect['n_bad']:,} {', '.join(bad)})\n"]
    for title, test_new, test_old in lines:
        text.append(f"{title:<30}{test_new:<23}{test_old}")

    # single columns
    single_columns = effect["single_columns"]
    if single_columns:
        text += [""] + format_single_columns(single_columns)
    hidden = [column for column in single_columns if column not in late and says_more(single_columns[column])]
    if hidden:
        text.append("Changed in all groups, but the new values know more about the outcome than the old ones, "
                    f"check these by hand: {', '.join(hidden)}")
    return "\n".join(text)
