# Homework

Week 1 assignment for Python for Data Engineering at AzTU, master's program,
group M656a.

Student: Rahim
Student ID: 2026201235

All work for this assignment is inside `task1/`. Later tasks will go into
`task2/`, `task3/`, and so on.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run task 1

The dataset is generated with the instructor's `gen_w1.py` and my ID. Data
files are not committed. From the repository root:

```bash
.venv/bin/python task1/agg_pure.py 2026201235
.venv/bin/python task1/bench_formats.py 2026201235
.venv/bin/python task1/agg_pandas.py 2026201235
.venv/bin/python task1/agg_duckdb.py 2026201235
.venv/bin/python task1/agg_duckdb.py 2026201235 --threads 8
.venv/bin/python task1/compare.py
```

## Links

- [Task 1 overview](task1/README.md)
- [One-page report](task1/REPORT.md)
- [Decision journal](task1/DECISIONS.md)
- [Screenshots](task1/screenshots/)
