# mcp server for agents
# python -m late_columns.mcp_server

import os

from mcp.server import MCPServer

from late_columns.compare import compare_files
from late_columns.effect import measure_effect
from late_columns.report import format_effect, format_report, get_late_columns
from late_columns.training_table import save_training_table

server = MCPServer("late-columns")


# type hints and docstrings are required here, the agent only sees these
@server.tool()
def compare_copies(old_path: str, new_path: str, key: list[str], outcome: str, good: list[str], bad: list[str]) -> str:
    """Compare two dated copies of the same table before choosing the features of a model.

    Returns the change rate of every column and a list of the late columns, which were filled in or overwritten
    with the outcome or keep changing until the outcome. The new values of late columns must not be used for training.
    old_path and new_path are .csv or .parquet files, key is the list of columns that identify a row.
    outcome is the outcome column, good and bad are its final values, for example ["paid"] and ["failed"].
    """
    report, copies = compare_files(old_path, new_path, key, outcome, final=good + bad)
    copies["con"].close()
    return format_report(report)


@server.tool()
def measure_model(old_path: str, new_path: str, key: list[str], outcome: str, good: list[str], bad: list[str]) -> str:
    """Measure the AUC of a model with and without the late columns, on the new and on the old values.

    Takes a minute or more.
    """
    report, copies = compare_files(old_path, new_path, key, outcome, final=good + bad)
    effect = measure_effect(copies, get_late_columns(report), good, bad)
    copies["con"].close()
    return format_effect(effect, bad)


@server.tool()
def write_training_table(old_path: str, new_path: str, key: list[str], outcome: str, good: list[str], bad: list[str],
                         save_path: str) -> str:
    """Write a training table without late values.

    Contains one row for every outcome that was set between the two copies, with the outcome of the new copy
    and all other values of the old copy. save_path is a new .csv or .parquet file.
    """
    if os.path.exists(save_path):
        raise ValueError(f"{save_path} already exists")
    report, copies = compare_files(old_path, new_path, key, outcome, final=good + bad)
    n_rows = save_training_table(copies, outcome, save_path)
    copies["con"].close()
    return f"Saved {n_rows} rows to {save_path}"


if __name__ == "__main__":
    server.run()
