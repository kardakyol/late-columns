# load two files into DuckDB and bring the values of both copies into the same form

import codecs
import csv
import glob
import gzip
import itertools
import os
import statistics

import duckdb

from late_columns.query import quote_name, unique_rows

EMPTY_VALUES = ["", "NULL", "null", "NaN", "nan", "None", "NA", "N/A"]

# two-digit years first, %Y would read Dec-11 as the year 11
DATE_FORMATS = ["iso", "%m/%d/%y", "%d/%m/%y", "%d-%b-%y", "%b-%y", "%m/%d/%Y", "%d/%m/%Y", "%d.%m.%Y", "%d%b%Y",
                "%d-%b-%Y", "%b-%Y", "%b %d, %Y", "%B %d, %Y", "%B %Y", "%Y-%m", "%m/%d/%Y %I:%M:%S %p"]

SAMPLE_SIZE = 5000        # cells per column for the type detection
MIN_SHARE = 0.95          # of the cells that have to fit the type
MAX_BROKEN_LINES = 1000   # DuckDB stops counting there

# first bytes of a file
PARQUET_START = b"PAR1"
EXCEL_STARTS = [b"PK\x03\x04", b"\xd0\xcf\x11\xe0"]   # .xlsx is a zip archive, .xls an older format

ROW_NUMBER = "row_in_file"   # added to both files, a row is found again by it


def quote_column(column):
    return quote_name(column, '"')


def quote_path(path):
    return quote_name(path, "'")


# a path can also be a pattern like loans_*.csv, loans[1].csv is a file name
def find_files(path):
    if os.path.isfile(path):
        return [path]
    return [file_path for file_path in glob.glob(path) if os.path.isfile(file_path)]


# .gz files are opened like the others
def open_file(file_path, **options):
    if file_path.endswith(".gz"):
        return gzip.open(file_path, **options)
    return open(file_path, **options)


# older exports are often not utf-8, and Excel saves "Unicode text" as utf-16
def detect_encoding(path):
    for file_path in find_files(path):
        with open_file(file_path, mode="rb") as f:
            start = f.read(2)
        if start == codecs.BOM_UTF16_LE:
            return "utf-16"
        if start == codecs.BOM_UTF16_BE:
            raise ValueError(f"{path} is UTF-16 with the high byte first, save it as UTF-8")

        try:
            with open_file(file_path, mode="rt", encoding="utf-8") as f:
                for line in f:
                    pass
        except UnicodeDecodeError:
            return "latin-1"
    return "utf-8"


# separator and number of lines above the header
def detect_header(path, encoding):
    with open_file(find_files(path)[0], mode="rt", encoding=encoding, newline="") as f:
        lines = list(itertools.islice(f, 500))
    if not lines:
        raise ValueError(f"{path} is empty")

    # comment lines
    lines = ["\n" if line.startswith("#") else line for line in lines]

    csv.field_size_limit(10**9)
    candidates = []
    for separator in [",", ";", "\t", "|"]:
        n_cells = {}   # line number -> cells of the row that starts there
        line_number = 0
        reader = csv.reader(lines, delimiter=separator)
        for row in reader:
            if row:
                n_cells[line_number] = len(row)
            line_number = reader.line_num
        if not n_cells:
            continue

        # with the right separator most rows have the same number of cells
        usual = statistics.mode(n_cells.values())
        n_usual = list(n_cells.values()).count(usual)
        if usual > 1 and n_usual > len(n_cells) / 2:
            header = min(number for number in n_cells if n_cells[number] >= usual / 2)
            candidates.append((header, -usual, separator))

    # single column
    if not candidates:
        return ",", 0

    # topmost header, then the larger number of cells
    header, _, separator = min(candidates)
    return separator, header


# parquet and json files have types, reader is read_parquet or read_json
def load_typed_file(con, path, table, reader):
    cell = "cast(columns(*) as varchar)"
    value = f"case when {cell} in {tuple(EMPTY_VALUES)} then null else {cell} end"
    try:
        con.execute(f"create table {table} as select {value} from {reader}({quote_path(path)})")
    except duckdb.Error as error:
        message = str(error).splitlines()[0]
        raise ValueError(f"Unable to read {path}: {message}")


def load_csv(con, path, table):
    encoding = detect_encoding(path)
    separator, n_skipped = detect_header(path, encoding)
    options = [
        "all_varchar=true",
        "header=true",
        f"skip={n_skipped}",
        f"delim='{separator}'",
        "quote='\"'",
        "escape='\"'",   # DuckDB often guesses an apostrophe and reads borrower's as borrowers
        f"encoding='{encoding}'",
        f"nullstr={EMPTY_VALUES}",
        "strict_mode=false",
        "ignore_errors=true",
        "store_rejects=true",
        f"rejects_limit={MAX_BROKEN_LINES}",
    ]
    try:
        con.execute(f"create table {table} as select * from read_csv({quote_path(path)}, {', '.join(options)})")
    except duckdb.Error as error:
        message = str(error).splitlines()[0]
        raise ValueError(f"Unable to read {path}: {message}")

    n_broken = con.execute("select count(distinct line) from reject_errors").fetchone()[0]
    con.execute("drop table reject_errors")
    con.execute("drop table reject_scans")
    return n_broken, encoding


# all cells as text, returns the number of broken lines and the encoding
def load_table(con, path, table):
    if os.path.isdir(path):
        raise ValueError(f"{path} is a folder, a .csv, .parquet or .json file is needed")
    files = find_files(path)
    if not files:
        raise ValueError(f"{path} not found")

    with open(files[0], "rb") as f:
        start = f.read(4)
    if start in EXCEL_STARTS:
        raise ValueError(f"{path} is an Excel or zip file, save the table as .csv first")

    n_broken = 0
    encoding = "utf-8"
    if path.endswith(".parquet") or start == PARQUET_START:
        load_typed_file(con, path, table, "read_parquet")
    elif path.endswith((".json", ".jsonl", ".ndjson")):
        load_typed_file(con, path, table, "read_json")
    else:
        n_broken, encoding = load_csv(con, path, table)

    n_rows = con.execute(f"select count(*) from {table}").fetchone()[0]
    if n_rows == 0:
        raise ValueError(f"No readable rows in {path}")
    for column in get_columns(con, table):
        if column.lower() == ROW_NUMBER:
            raise ValueError(f"Column {column} of {path} has a name that the comparison uses itself, rename it")
    return n_broken, encoding


def get_columns(con, table):
    return [row[0] for row in con.execute(f"describe {table}").fetchall()]


# without $, % and thousands separators, a list like 25,26,52 is not a number
# with decimal_comma 1.234,5 is read like 1,234.5
def number_expr(value, decimal_comma=False):
    without_signs = f"regexp_replace({value}, '[$€£₺%\\s]', '', 'g')"
    if decimal_comma:
        without_signs = f"translate({without_signs}, '.,', ',.')"
    without_commas = f"regexp_replace({without_signs}, ',(\\d\\d\\d)', '\\1', 'g')"
    return f"try_cast({without_commas} as double)"


# iso is 2026-12-23, with or without time
def date_expr(value, formats):
    dates = []
    for date_format in formats:
        if date_format == "iso":
            dates.append(f"try_cast({value} as timestamp)")
        else:
            dates.append(f"try_strptime({value}, '{date_format}')")
    return f"coalesce({', '.join(dates)})"


# letters are compared in upper case without punctuation (Main St. = MAIN ST), signs of ratings are kept (BBB+, BBB-)
# a decimal point and a minus in front of a number are kept as well (1.5 mg, -5 USD), written as = and <
# without letters only spaces and the type of dash are ignored (180 + = 180+), long texts are compared as they are
def text_expr(value, ignore_special=False):
    if ignore_special:
        value = f"regexp_replace({value}, '[^\\x00-\\x7F]', '', 'g')"
    has_letters = f"regexp_matches({value}, '\\p{{L}}')"
    with_points = f"regexp_replace(upper({value}), '(\\d)\\.(\\d)', '\\1=\\2', 'g')"
    with_signs = f"regexp_replace({with_points}, '(^|[^\\p{{L}}\\p{{N}}])[–—−-]([$€£]?\\d)', '\\1<\\2', 'g')"
    only_letters = f"regexp_replace({with_signs}, '[^\\p{{L}}\\p{{N}}+<>=]', '', 'g')"
    minus_at_the_end = f"if(trim({value}) like '%-', '-', '')"
    without_spaces = f"nullif(regexp_replace(translate({value}, '–—−', '---'), '\\s', '', 'g'), '')"
    return (f"case when length({value}) > 200 then nullif(trim({value}), '') when {has_letters} "
            f"then {only_letters} || {minus_at_the_end} else {without_spaces} end")


# format with the most matches, plus a second one if some dates have no day
def detect_date_formats(con, sample, value, n_filled):
    counts = ", ".join(f"count({date_expr(value, [date_format])})" for date_format in DATE_FORMATS)
    n_matches = con.execute(f"select {counts} from {sample}").fetchone()
    first = DATE_FORMATS[n_matches.index(max(n_matches))]

    # cells that the first format cannot read, below 1% they are typing errors
    rest = f"{sample} where {date_expr(value, [first])} is null"
    n_matches = con.execute(f"select {counts} from {rest}").fetchone()
    second = DATE_FORMATS[n_matches.index(max(n_matches))]
    if max(n_matches) > 0.01 * n_filled:
        return [first, second]
    return [first]


# number, date or text
def detect_type(con, table, column):
    value = quote_column(column)
    sample = f"(select {value} from {table} where {value} is not null using sample {SAMPLE_SIZE} rows (reservoir, 42))"
    n_filled, n_numbers = con.execute(f"select count(*), count({number_expr(value)}) from {sample}").fetchone()
    if n_filled == 0:
        return None

    # long ids do not fit into a double
    is_long = f"regexp_matches({value}, '^[^\\d.]*\\d{{16}}')"
    n_long = con.execute(f"select count(*) from {sample} where {is_long}").fetchone()[0]
    if n_long > 0:
        return {"kind": "text"}

    # 1.234,5 is a number as well if the column has more cells like this
    decimal_comma = n_numbers <= MIN_SHARE * n_filled
    if decimal_comma:
        n_numbers = con.execute(f"select count({number_expr(value, decimal_comma)}) from {sample}").fetchone()[0]
    if n_numbers > MIN_SHARE * n_filled:
        point = "," if decimal_comma else "."
        fraction = f"split_part(rtrim({value}, '% '), '{point}', 2)"
        query = f"select max(length({fraction})) from {sample} where {number_expr(value, decimal_comma)} <> 0"
        decimals = con.execute(query).fetchone()[0]   # None if all values are zero
        return {"kind": "number", "decimals": decimals, "decimal_comma": decimal_comma}

    formats = detect_date_formats(con, sample, value, n_filled)
    date = date_expr(value, formats)
    n_dates, last_day = con.execute(f"select count({date}), max(day({date})) from {sample}").fetchone()
    if n_dates > MIN_SHARE * n_filled:
        has_day = [date_format == "iso" or "%d" in date_format for date_format in formats]
        return {"kind": "date", "formats": formats, "only_months": last_day == 1 or not all(has_day)}
    return {"kind": "text"}


# sql expressions for the comparable values of the old and the new copy
def build_expressions(column, old_type, new_type, ignore_special=False):
    value = quote_column(column)

    # empty in one copy, the other copy decides
    if old_type is None or new_type is None:
        old_type = new_type = old_type or new_type or {"kind": "text"}

    # round to the copy with fewer decimals
    if old_type["kind"] == "number" and new_type["kind"] == "number":
        decimals = [column_type["decimals"] for column_type in [old_type, new_type]]
        n_decimals = min([n for n in decimals if n is not None], default=0)
        old_number = number_expr(value, old_type["decimal_comma"])
        new_number = number_expr(value, new_type["decimal_comma"])
        return "number", f"round({old_number}, {n_decimals})", f"round({new_number}, {n_decimals})"

    # Dec-2011 has no day, compare the months
    if old_type["kind"] == "date" and new_type["kind"] == "date":
        unit = "month" if old_type["only_months"] or new_type["only_months"] else "day"
        old_date = date_expr(value, old_type["formats"])
        new_date = date_expr(value, new_type["formats"])
        return "date", f"date_trunc('{unit}', {old_date})", f"date_trunc('{unit}', {new_date})"

    text = text_expr(value, ignore_special)
    return "text", text, text


# same outcome names in both copies (Completed = COMPLETED, 1 = 1.0), the names of the new copy are used
def align_outcomes(con, outcome):
    name = quote_column(outcome)
    same_form = f"coalesce(cast({number_expr(name)} as varchar), {text_expr(name)})"
    con.execute(f"""
        update old_file set {name} = new_name
        from (
            select {same_form} as same_form, min(trim({name})) as new_name
            from new_file where {name} is not null group by 1
        ) as new_names
        where {same_form} = same_form
          and trim({name}) not in (select trim({name}) from new_file where {name} is not null)
    """)


def rename_columns(con, renamed):
    for old_name, new_name in renamed.items():
        old_columns = [column.lower() for column in get_columns(con, "old_file")]
        if old_name.lower() not in old_columns:
            raise ValueError(f"Column {old_name} not found in the old copy")
        con.execute(f"alter table old_file rename {quote_column(old_name)} to {quote_column(new_name)}")


# position of every row as a column
# rowid is the row number of DuckDB, but a column of the file with this name hides it
def number_rows(con, table):
    if "rowid" in [column.lower() for column in get_columns(con, table)]:
        con.execute(f"create or replace table {table} as select row_number() over () as {ROW_NUMBER}, * from {table}")
    else:
        con.execute(f"alter table {table} add column {ROW_NUMBER} bigint")
        con.execute(f"update {table} set {ROW_NUMBER} = rowid")


# number of rows and number of rows with a unique key
def count_rows(con, table, key):
    names = ", ".join(quote_column(column) for column in key)
    unique = unique_rows(f"(select {names} from {table})", key, '"', "varchar")
    n_rows = con.execute(f"select count(*) from {table}").fetchone()[0]
    n_unique = con.execute(f"select count(*) from {unique}").fetchone()[0]
    return n_rows, n_unique


# the copy that was read as Latin-1 if the other one was not, special characters are ignored in this case
def find_latin_1_copy(old_encoding, new_encoding):
    if old_encoding == "latin-1" and new_encoding != "latin-1":
        return "old"
    if new_encoding == "latin-1" and old_encoding != "latin-1":
        return "new"
    return None


# old_file and new_file have the cells as text, old_copy and new_copy the comparable values
# returns key and outcome as they are spelled in the files, the shared columns, their kinds and file information
def prepare_copies(con, old_path, new_path, key, outcome, renamed, filled=False):
    n_old_broken, old_encoding = load_table(con, old_path, "old_file")
    n_new_broken, new_encoding = load_table(con, new_path, "new_file")
    rename_columns(con, renamed)

    # shared columns, TermInMonths and terminmonths are the same
    new_columns = get_columns(con, "new_file")
    new_names = {column.lower(): column for column in new_columns}
    old_columns = [new_names.get(column.lower(), column) for column in get_columns(con, "old_file")]
    columns = [column for column in new_columns if column in old_columns]

    # --key ID finds the column id
    key = [new_names.get(column.lower(), column) for column in key]
    outcome = new_names.get(outcome.lower(), outcome)
    for column in key + [outcome]:
        if column not in columns:
            raise ValueError(f"Column {column} is not in both copies, shared columns: {', '.join(columns) or 'none'}")

    if not filled:
        align_outcomes(con, outcome)
    number_rows(con, "old_file")
    number_rows(con, "new_file")

    # comparable values
    latin_1_copy = find_latin_1_copy(old_encoding, new_encoding)
    kinds = {}
    old_values = [ROW_NUMBER]
    new_values = [ROW_NUMBER]
    for column in columns:
        old_type = detect_type(con, "old_file", column)
        new_type = detect_type(con, "new_file", column)
        kinds[column], old_value, new_value = build_expressions(column, old_type, new_type, latin_1_copy is not None)
        if column == outcome:   # stays readable
            old_value = new_value = f"trim({quote_column(column)})"
            if filled:
                old_value = new_value = f"if({quote_column(column)} is null, 'empty', 'filled')"
        old_values.append(f"{old_value} as {quote_column(column)}")
        new_values.append(f"{new_value} as {quote_column(column)}")
    con.execute(f"create view old_copy as select {', '.join(old_values)} from old_file")
    con.execute(f"create view new_copy as select {', '.join(new_values)} from new_file")

    n_old, n_old_unique = count_rows(con, "old_copy", key)
    n_new, n_new_unique = count_rows(con, "new_copy", key)
    info = {
        "rows_in_old_copy": n_old,
        "rows_in_new_copy": n_new,
        "rows_without_unique_key": (n_old - n_old_unique) + (n_new - n_new_unique),
        "broken_lines": n_old_broken + n_new_broken,
        "latin_1_copy": latin_1_copy,
        "only_in_old_copy": [column for column in old_columns if column not in new_columns],
        "only_in_new_copy": [column for column in new_columns if column not in old_columns],
    }
    return key, outcome, columns, kinds, info
