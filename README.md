# Homework

Python for Data Engineering at AzTU, master's program, group M656a.

Student: Rahim
Student ID: 2026201235

This repository contains the individual assignments. Each task has its own
folder with code, cleaning log or benchmark results, report, decisions, and
screenshots.

- `task1/`: Week 1, environment, large CSV processing, formats, pandas and DuckDB
- `task2/`: Week 2, dirty data cleaning, merge validation, pandas and Polars

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Task 1

The data was generated with the instructor's `gen_w1.py`. Data files are not
committed.

```bash
.venv/bin/python task1/agg_pure.py 2026201235
.venv/bin/python task1/bench_formats.py 2026201235
.venv/bin/python task1/agg_pandas.py 2026201235
.venv/bin/python task1/agg_duckdb.py 2026201235
.venv/bin/python task1/agg_duckdb.py 2026201235 --threads 8
.venv/bin/python task1/compare.py
```

## Task 2

The data was generated with the instructor's `gen_w2.py`. Raw data is not
committed.

```bash
.venv/bin/python task2/inspect_data.py 2026201235 orders
.venv/bin/python task2/inspect_data.py 2026201235 customers
.venv/bin/python task2/clean_analyze.py 2026201235 log
.venv/bin/python task2/clean_analyze.py 2026201235 analysis
.venv/bin/python task2/polars_pipeline.py 2026201235
```

## Links

- [Task 1 overview](task1/README.md)
- [Task 1 report](task1/REPORT.md)
- [Task 1 decisions](task1/DECISIONS.md)
- [Task 2 overview](task2/README.md)
- [Task 2 report](task2/REPORT.md)
- [Task 2 decisions](task2/DECISIONS.md)
- [Task 2 cleaning log](task2/cleaning_log.csv)
- [Screenshots](task2/screenshots/)
