# late columns named by a language model
# alone it sees the columns of the new copy, with --with_tool it can also call the mcp server of this repo
# python -m experiments.llm_baseline --model ministral-3:3b --with_tool --datasets sba tess

import argparse
import asyncio
import json
import os
import random
import time

from mcp import Client
from openai import OpenAI

from experiments.common import compare_dataset, load_datasets, load_json, save_json
from late_columns.effect import evaluate_new_values, load_features
from late_columns.files import quote_column
from late_columns.mcp_server import server
from late_columns.verdict import LATE_VERDICTS

MAX_TOOL_CALLS = 3

RULES = """You choose the columns for a model that predicts {question}. The model will be used {moment}.
Today's copy of the table was downloaded much later, when the outcome was already known. Some of its columns were filled \
in or changed together with the outcome or after it.
For every column, compare the value in today's copy with the value on the day when the model is used.
Answer "same" if the value was already there on that day and did not change later.
Answer "later" if it was filled in or changed later. The model must not learn from these columns."""

FILES = """
You can call a tool before you answer. These are the two copies of the table.
older copy: {old_path}
today's copy: {new_path}
columns that identify a row: {key}
outcome: {outcome}, good values are {good}, bad values are {bad}"""


# up to three values per column, from closed rows of the new copy
def sample_values(copies, dataset):
    names = ", ".join(quote_column(column) for column in copies["columns"])
    query = (f"select {names} from new_file where list_contains(?, {quote_column(dataset['outcome'])}) "
             "using sample 200 rows (reservoir, 42)")
    table = copies["con"].execute(query, [dataset["good"] + dataset["bad"]]).fetch_df()
    values = {}
    for column in copies["columns"]:
        values[column] = [str(value)[:40] for value in table[column].dropna().unique()[:3]]
    return values


def describe_columns(columns, dictionary, values):
    lines = []
    for column in columns:
        line = f"- {column}"
        if column in dictionary:
            line += f" ({dictionary[column][:200]})"
        if values[column]:
            line += f", for example {', '.join(values[column])}"
        lines.append(line)
    return "\n".join(lines)


# json schema with one answer per column, so no column can be missing
def build_response_format(columns):
    answer = {"type": "string", "enum": ["same", "later"]}
    schema = {"type": "object", "properties": {column: answer for column in columns}, "required": columns,
              "additionalProperties": False}
    return {"type": "json_schema", "json_schema": {"name": "columns", "schema": schema, "strict": True}}


# tools of the mcp server in the OpenAI format
async def get_tools():
    async with Client(server) as client:
        result = await client.list_tools()
    tools = []
    for tool in result.tools:
        function = {"name": tool.name, "description": tool.description, "parameters": tool.input_schema}
        tools.append({"type": "function", "function": function})
    return tools


async def call_tool(name, arguments):
    async with Client(server) as client:
        result = await client.call_tool(name, arguments)
    return result.content[0].text


# the model chooses the tool and its arguments
def run_tool_calls(client, model, messages, tools):
    calls = []
    for _ in range(MAX_TOOL_CALLS):
        response = client.chat.completions.create(model=model, messages=messages, temperature=0, max_tokens=600, tools=tools)
        message = response.choices[0].message
        if not message.tool_calls:
            break
        call = message.tool_calls[0]
        try:
            answer = asyncio.run(call_tool(call.function.name, json.loads(call.function.arguments)))
        except ValueError as error:
            answer = str(error)
        calls.append({"name": call.function.name, "arguments": call.function.arguments, "answer": answer[:200]})
        messages = messages + [
            {"role": "assistant", "content": "", "tool_calls": [call.model_dump()]},
            {"role": "tool", "tool_call_id": call.id, "content": answer},
        ]
        # report received
        if "Rows in both copies" in answer:
            break
    return messages, calls


# majority vote over the rounds, every round has another column order
def ask_model(client, dataset, dictionary, values, tools, args):
    votes = {column: 0 for column in values}
    all_calls = []
    t0 = time.time()
    for i in range(args.n_rounds):
        columns = list(values)
        random.Random(i).shuffle(columns)
        rules = RULES.format(**dataset)
        text = f"The columns of today's copy:\n{describe_columns(columns, dictionary, values)}"

        # rules as system message with the tool, the 3B model alone was better with a single message
        if tools:
            messages = [{"role": "system", "content": rules},
                        {"role": "user", "content": text + "\n" + FILES.format(**dataset)}]
            messages, calls = run_tool_calls(client, args.model, messages, tools)
            all_calls.append(calls)
        elif args.system_rules:
            messages = [{"role": "system", "content": rules}, {"role": "user", "content": text}]
        else:
            messages = [{"role": "user", "content": rules + "\n\n" + text}]

        response = client.chat.completions.create(model=args.model, messages=messages, temperature=0, max_tokens=3000,
                                                  response_format=build_response_format(columns))
        answers = json.loads(response.choices[0].message.content)
        for column in columns:
            if answers[column] == "later":
                votes[column] += 1
        print(f"  round {i + 1} of {args.n_rounds}, {time.time() - t0:.0f} s", flush=True)

    late = [column for column in votes if votes[column] > args.n_rounds / 2]
    seconds = (time.time() - t0) / args.n_rounds
    return {"late": late, "votes": votes, "calls": all_calls, "seconds_per_round": round(seconds, 1)}


# old copy with the column names of the new copy
def save_old_copy(copies, name, data_dir):
    path = os.path.join(data_dir, f"{name}_older.parquet")
    copies["con"].execute(f"copy old_file to '{path}'")
    return path


# path has the answers of an earlier run, they are only counted again with --saved_answers
def run_dataset(client, name, dataset, dictionary, tools, args, path):
    report, copies = compare_dataset(dataset, args.data_dir)
    features = load_features(copies, dataset["good"], dataset["bad"])
    values = sample_values(copies, dataset)
    dataset["old_path"] = save_old_copy(copies, name, args.data_dir)
    dataset["new_path"] = os.path.join(args.data_dir, dataset["new"]["file"])
    copies["con"].close()

    if args.saved_answers:
        results = load_json(path)
    else:
        results = ask_model(client, dataset, dictionary, values, tools, args)
    late = [result["column"] for result in report["columns"] if result["verdict"] in LATE_VERDICTS]
    stable = [result["column"] for result in report["columns"] if result["verdict"] == "stable"]
    results["found"] = [column for column in late if column in results["late"]]
    results["missed"] = [column for column in late if column not in results["late"]]
    results["false_alarms"] = [column for column in stable if column in results["late"]]
    results["n_stable"] = len(stable)

    # AUC without the columns that the model named, no columns left means random guessing
    if set(features["columns"]) <= set(results["late"]):
        results["effect"] = {"test_new": [0.5, 0.5, 0.5], "test_old": [0.5, 0.5, 0.5]}
    else:
        results["effect"] = evaluate_new_values(features, results["late"])
    print(f"  {len(results['found'])} of {len(late)} late columns found, "
          f"{len(results['false_alarms'])} false alarms in {len(stable)} stable columns")
    print(f"  test new {results['effect']['test_new'][0]:.3f}  test old {results['effect']['test_old'][0]:.3f}", flush=True)
    return results


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="data")
    parser.add_argument("--out_dir", type=str, default="results")
    parser.add_argument("--datasets", nargs="+", required=True, help="names from datasets.json")
    parser.add_argument("--model", type=str, default="ministral-3:3b")
    parser.add_argument("--url", type=str, default="http://127.0.0.1:11434/v1", help="server with the OpenAI API")
    parser.add_argument("--with_tool", action="store_true")
    parser.add_argument("--system_rules", action="store_true", help="rules as system message, needed for ministral-3:8b")
    parser.add_argument("--n_rounds", type=int, default=3)
    parser.add_argument("--saved_answers", action="store_true",
                        help="count the answers in results/llm again with the current reports, without a model")
    return parser.parse_args()


def main():
    args = parse_args()
    client = OpenAI(base_url=args.url, api_key=os.environ.get("MODEL_KEY", "none"), timeout=1800)
    tools = asyncio.run(get_tools()) if args.with_tool else []
    dictionaries = load_json(os.path.join("experiments", "dictionaries.json"))
    datasets = load_datasets()

    mode = "with_tool" if args.with_tool else "alone"
    model_name = args.model.replace(":", "-").replace("/", "-")
    for name in args.datasets:
        print(name, flush=True)
        dictionary = dictionaries.get(name.split("_")[0], {})
        path = os.path.join(args.out_dir, "llm", f"{name}_{model_name}_{mode}.json")
        results = run_dataset(client, name, datasets[name], dictionary, tools, args, path)
        save_json(results, path)


if __name__ == "__main__":
    main()
