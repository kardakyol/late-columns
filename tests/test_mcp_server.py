# tool calls of an agent

import asyncio
import csv
import json

from mcp import Client

from late_columns.mcp_server import server
from synthetic_loans import write_copies


async def call_tool(name, arguments):
    async with Client(server) as client:
        result = await client.call_tool(name, arguments)
        return result.content[0].text, result.is_error


def test_tools(tmp_path):
    old, new = write_copies(tmp_path)
    arguments = {"old_path": old, "new_path": new, "key": ["id"], "outcome": "status", "good": ["paid"], "bad": ["failed"]}

    # the last line of the report is the list of late columns
    text, is_error = asyncio.run(call_tool("compare_copies", arguments))
    assert not is_error
    assert sorted(json.loads(text.splitlines()[-1])) == ["balance", "loss", "term"]

    save_path = str(tmp_path / "training.csv")
    arguments["save_path"] = save_path
    text, is_error = asyncio.run(call_tool("write_training_table", arguments))
    assert text == f"Saved 200 rows to {save_path}"
    with open(save_path, encoding="utf-8", newline="") as f:
        assert len(list(csv.DictReader(f))) == 200

    # existing files are not overwritten
    text, is_error = asyncio.run(call_tool("write_training_table", arguments))
    assert is_error
