# older copies of a table from the history of a Git repository
# many public tables are kept in a repository that is updated every day or every week
# python -m late_columns.git_copies https://github.com/owner/repo data/table.csv --dates 2024-09-01 2026-09-01

import argparse
import os
import subprocess
import sys
import tempfile


def run_git(arguments):
    result = subprocess.run(["git"] + arguments, capture_output=True)
    if result.returncode != 0:
        raise ValueError(result.stderr.decode(errors="replace").strip().splitlines()[-1])
    return result.stdout


# only the history, the content of a file is loaded when it is needed
def clone_history(url, folder):
    run_git(["clone", "--quiet", "--filter=blob:none", "--no-checkout", url, folder])


# last version of the file on this day or before it
def find_commit(folder, path, date):
    line = run_git(["-C", folder, "log", "-1", f"--until={date} 23:59:59 +0000", "--format=%H %cs", "--", path])
    if not line:
        raise ValueError(f"{path} is not in the repository on {date}")
    return line.decode().split()


# writes one file per date and returns their paths
def save_copies(url, path, dates, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    name, ending = os.path.splitext(os.path.basename(path))
    saved = []
    with tempfile.TemporaryDirectory() as folder:
        clone_history(url, folder)
        for date in dates:
            commit, day = find_commit(folder, path, date)
            target = os.path.join(out_dir, f"{name}_{day}{ending}")
            with open(target, "wb") as f:
                f.write(run_git(["-C", folder, "show", f"{commit}:{path}"]))
            print(f"{target}, version of {day}, commit {commit}")
            saved.append(target)
    return saved


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("url", help="address or folder of the repository")
    parser.add_argument("path", help="path of the table inside the repository")
    parser.add_argument("--dates", nargs="+", required=True, metavar="YYYY-MM-DD", help="days of the copies")
    parser.add_argument("--out_dir", default=".", help="folder for the copies")
    return parser.parse_args()


def main():
    args = parse_args()
    try:
        save_copies(args.url, args.path, args.dates, args.out_dir)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
