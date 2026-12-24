# report of one pair of DATASETS.md, both copies are downloaded first
# python -m experiments.show_pair sba_later

import argparse

from experiments.common import compare_dataset, load_datasets
from experiments.download import prepare_copy
from late_columns.effect import measure_effect
from late_columns.report import format_effect, format_report, get_late_columns


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("pair", type=str, help="name from datasets.json")
    parser.add_argument("--data_dir", type=str, default="data")
    return parser.parse_args()


def main():
    args = parse_args()
    datasets = load_datasets()
    if args.pair not in datasets:
        print(f"{args.pair} is not in datasets.json, the names are {', '.join(datasets)}")
        return
    dataset = datasets[args.pair]

    prepare_copy(dataset["old"], args.data_dir)
    prepare_copy(dataset["new"], args.data_dir)

    # comparison
    report, copies = compare_dataset(dataset, args.data_dir)
    print(format_report(report))

    # model with and without the late columns
    try:
        effect = measure_effect(copies, report, dataset["good"], dataset["bad"])
        print(format_effect(effect, dataset["bad"], get_late_columns(report)))
    except ValueError as error:
        print(f"\n{error}")
    copies["con"].close()


if __name__ == "__main__":
    main()
