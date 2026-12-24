# command line
# python -m late_columns old.csv new.csv --key id --outcome status

import argparse
import json
import os
import sys

from late_columns.compare import compare_files
from late_columns.report import format_effect, format_report, get_late_columns
from late_columns.training_table import save_training_table
from late_columns.verdict import MIN_ROWS


def parse_args():
    parser = argparse.ArgumentParser(prog="late-columns")
    parser.add_argument("old", help="old copy, .csv, .parquet or .json")
    parser.add_argument("new", help="new copy of the same table")
    parser.add_argument("--key", nargs="+", required=True, help="columns that identify a row")
    parser.add_argument("--outcome", required=True, help="outcome column")
    parser.add_argument("--filled", action="store_true",
                        help="the outcome is empty until it is known, like a closing date or a price")
    parser.add_argument("--final", nargs="+", help="final outcomes, detected if not given")
    parser.add_argument("--running", nargs="+", help="only rows with this outcome in the old copy")
    parser.add_argument("--rename", nargs="+", default=[], metavar="OLD=NEW",
                        help="columns with another name in the old copy")
    parser.add_argument("--good", nargs="+", default=[], help="good outcomes, trains a small model together with --bad")
    parser.add_argument("--bad", nargs="+", help="bad outcomes, the model predicts these")
    parser.add_argument("--features", nargs="+", help="features of your model, exit code 1 if one of them is late")
    parser.add_argument("--save", metavar="FILE", help="write the training table")
    parser.add_argument("--keep_open", action="store_true",
                        help="training table and model with all rows that were open, also if they still are")
    parser.add_argument("--json", metavar="FILE", help="write the report as json")
    args = parser.parse_args()
    if args.good and not args.bad or args.bad and not args.good and not args.keep_open:
        parser.error("--good and --bad have to be used together, or --bad with --keep_open")
    for pair in args.rename:
        if "=" not in pair:
            parser.error(f"--rename needs OLD=NEW, not {pair}")

    # the copies are never overwritten
    for path in [args.save, args.json]:
        for copy in [args.old, args.new]:
            if path is not None and os.path.exists(path) and os.path.exists(copy) and os.path.samefile(path, copy):
                parser.error(f"{path} is one of the two copies, choose another file name")
    return args


# exit code for scripts, 1 for late features and 2 if they cannot be checked
def check_features(report, features, final):
    compared = [result["column"].lower() for result in report["columns"]]
    unknown = [column for column in features if column.lower() not in compared]
    if unknown:
        print(f"\nNot among the compared columns: {', '.join(unknown)}")
        return 2

    late_columns = [column.lower() for column in get_late_columns(report)]
    late = [column for column in features if column.lower() in late_columns]
    if late:
        print(f"\nLate features: {', '.join(late)}")
        return 1

    too_few = [outcome for outcome in final if report["n_rows"].get(outcome, 0) < MIN_ROWS]
    if too_few:
        print(f"\nToo few new outcomes for a check: {', '.join(too_few)}")
        return 2

    print("\nNo late features")
    return 0


def main():
    args = parse_args()
    renamed = dict(pair.split("=", 1) for pair in args.rename)
    sys.stdout.reconfigure(errors="replace")   # a Windows console cannot print every character of the files
    final = args.final
    if final is None and args.good:
        final = args.good + args.bad

    # comparison
    try:
        report, copies = compare_files(args.old, args.new, args.key, args.outcome, final=final,
                                       running=args.running, renamed=renamed, filled=args.filled)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(2)
    print(format_report(report))

    # model with and without the late columns
    if args.bad:
        from late_columns.effect import measure_effect   # scikit-learn is only needed here
        try:
            report["effect"] = measure_effect(copies, report, args.good, args.bad, args.keep_open)
            print(format_effect(report["effect"], args.bad, get_late_columns(report)))
        except ValueError as error:
            print(f"\n{error}")

    if args.save:
        n_rows = save_training_table(copies, args.save, args.keep_open)
        print(f"\nSaved {n_rows:,} rows to {args.save}")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)

    if args.features:
        sys.exit(check_features(report, args.features, final or report["final_outcomes"]))


if __name__ == "__main__":
    main()
