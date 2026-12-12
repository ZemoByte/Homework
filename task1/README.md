# Task 1 - Week 1 assignment

Python for Data Engineering, AzTU, master's program, group M656a.
Student: Rahim. Student ID: 2026201235.

All work for the Week 1 assignment is in this folder.

## Files

| File | Purpose |
|---|---|
| `agg_pure.py` | Streams the CSV with `csv.reader` and aggregates category x store |
| `bench_formats.py` | Converts to JSON Lines, Parquet snappy, Parquet zstd and benchmarks them |
| `agg_pandas.py` | pandas version with `chunksize=250000` |
| `agg_duckdb.py` | DuckDB SQL version, with optional `--threads` |
| `compare.py` | Checks that all methods agree and prints the comparison |
| `REPORT.md` | One-page report for questions (a), (b), (c) |
| `DECISIONS.md` | Four decisions and the alternatives I rejected |
| `screenshots/` | Five terminal screenshots |

Generated `results/` and the CSV are not committed.

## Environment

Python 3.15.2, pandas 3.1.2, pyarrow 26.0.1, DuckDB 2.0.1.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Dataset

The data was generated with the instructor's `gen_w1.py` and my ID. It has
1,179,965 rows, 5 columns, 6 categories, and 4 stores. The CSV is 51.8 MB
(51,755,784 bytes) and the total amount is 39,088,847.84 AZN. One store is
`Bakı, Nərimanov`, which contains a comma. 3,453 amounts use a decimal comma.

## Pure Python

`agg_pure.py` reads the file line by line with `csv.reader` and does not use
pandas. It tries `float(text)` first. If that fails and the text contains a
comma, it replaces the comma with a dot and tries again. It counts the fixed
rows, unparseable rows, wrong column counts, and the category and store totals.
`tracemalloc` measures the Python heap, and `/proc/self/status` gives the peak
RSS of the process.

Result: 9.25 s, 0.20 MB tracemalloc peak, 13.6 MB RSS peak. All 3,453 comma
rows were fixed and 0 rows remained unparseable.

## Formats

`bench_formats.py` parses the CSV once and writes JSON Lines and two Parquet
files. Each operation has one warm-up and three measured runs. Reads happen
after the writes, so the page cache is warm.

| Format | Size (MB) | Write (s) | Full read (s) | Amount only (s) |
|---|---:|---:|---:|---:|
| JSON Lines | 119.09 | 2.596 | 4.895 | 5.260 |
| Parquet snappy | 9.74 | 0.241 | 0.063 | 0.011 |
| Parquet zstd | 6.07 | 0.277 | 0.052 | 0.013 |

Parquet zstd is the smallest format. Its full read is slightly faster than
snappy, while snappy is slightly faster for the amount column. JSON Lines is
2.30 times larger than the CSV and much slower to read.

## pandas and DuckDB

`agg_pandas.py` reads the CSV in chunks of 250,000 rows. `agg_duckdb.py` uses
`read_csv_auto` with `all_varchar = true` and fixes the decimal comma in SQL.
The one-thread DuckDB run is the main comparison because the other methods are
single-threaded. The eight-thread run is included for reference.

| Method | Time (s) | tracemalloc (MB) | RSS (MB) |
|---|---:|---:|---:|
| Pure Python | 9.25 | 0.20 | 13.6 |
| pandas chunksize | 5.94 | 23.42 | 196.8 |
| DuckDB (1 thread) | 0.35 | 0.01 | 129.9 |
| DuckDB (8 threads) | 0.12 | 0.01 | 135.9 |

All methods produced 39,088,847.84 AZN. The largest cell difference was
2.305e-08 AZN, which is floating-point rounding.

## Run

```bash
.venv/bin/python task1/agg_pure.py 2026201235
.venv/bin/python task1/bench_formats.py 2026201235
.venv/bin/python task1/agg_pandas.py 2026201235
.venv/bin/python task1/agg_duckdb.py 2026201235
.venv/bin/python task1/agg_duckdb.py 2026201235 --threads 8
.venv/bin/python task1/compare.py
```

## Screenshots

Each screenshot starts with `whoami`, `date`, and `Student ID: 2026201235`.

- `01-environment.png`: Python version, packages, dataset size, first rows
- `02-pure-python.png`: pure-Python run
- `03-formats.png`: format benchmark
- `04-methods.png`: pandas and DuckDB runs
- `05-comparison.png`: equality check and speed and memory table
