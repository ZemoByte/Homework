# Task 3 - Week 3 assignment

Python for Data Engineering, AzTU, master's program.

## Domain and grain

The domain is `onlayn_kurs`. Students register for courses at one of three
branches: Binəqədi, Nərimanov, and Xətai. Each registration has a student, a
course, a branch, a date, and a quantity, and revenue is quantity multiplied
by the course price. The `changes` file updates a student's branch and plan
over time, so `dim_student` is a type 2 slowly changing dimension.

Grain: one row per registration event (`event_id`) in `fact_registration`.

## Files

| File | Purpose |
|---|---|
| `schema.sql` | DuckDB DDL for the star schema |
| `schema.png` | Schema diagram |
| `load_data.py` | Creates the schema and loads all tables with SQLAlchemy |
| `run_queries.py` | Runs the SCD2 and analytical queries and the index test |
| `injection_demo.py` | Shows unsafe concatenation and the parameterized fix |
| `queries/` | One SQL file for each required query |
| `REPORT.md` | Results, index test, injection test, and notes |
| `DECISIONS.md` | Design decisions and rejected alternatives |
| `screenshots/` | Five terminal screenshots |

Raw CSV files and the DuckDB database are not committed.

## Schema

- `dim_date`: date key in `YYYYMMDD` format, calendar fields, 332 rows
- `dim_branch`: branch surrogate key and unique branch name, 3 rows
- `dim_course`: course surrogate key, title, category, price, 300 rows
- `dim_student`: student versions with branch, plan, valid dates, current flag, 838 versions and 800 current rows
- `fact_registration`: one row per registration, foreign keys to all four dimensions, quantity and revenue, 25,000 rows

`fact_registration.event_branch_sk` is the branch recorded on the registration.
`dim_student.branch` is the student's home branch at that point in time.
Queries a and c group by the registration branch. Query e compares the student
home branch using SCD2 history and the current SCD1 value.

## Run

The data is generated with the instructor's `gen_w3.py` and the student ID.
Replace `YOUR_ID` with your ID.

```bash
.venv/bin/python task3/load_data.py YOUR_ID
.venv/bin/python task3/run_queries.py YOUR_ID scd2
.venv/bin/python task3/run_queries.py YOUR_ID ab
.venv/bin/python task3/run_queries.py YOUR_ID cde
.venv/bin/python task3/run_queries.py YOUR_ID f
.venv/bin/python task3/injection_demo.py YOUR_ID
```

## Results

- `dim_date`: 332 rows
- `dim_branch`: 3 rows
- `dim_course`: 300 rows
- `dim_student`: 838 versions, 800 current rows
- `fact_registration`: 25,000 rows
- SCD2 changes applied: 38, skipped no-op changes: 7
- Most changed students: 539 and 589, each with 3 versions
- Total revenue: 1,295,759.48 AZN
- Top month query: 33 rows for 3 branches x 11 months
- Top 3 courses per month: 33 rows
- Growth query: 33 rows
- Unused courses: 0 rows
- SCD2 vs SCD1 revenue difference: Binəqədi +2,852.61, Nərimanov -8,185.88, Xətai +5,333.27 AZN
- SQL injection: unsafe query returned 8,361 rows for normal input and 25,000 for the payload, parameterized query returned 8,361 and 0

## Queries

- `queries/scd2_most_changed.sql`
- `queries/a_branch_monthly.sql`
- `queries/b_top3_items.sql`
- `queries/c_branch_growth.sql`
- `queries/d_unused_courses.sql`
- `queries/e_scd2_vs_scd1.sql`
- `queries/f_lookup.sql`, `queries/f_index_branch.sql`, `queries/f_index_student.sql`

## Screenshots

Each screenshot starts with `whoami`, `date`, and the student ID.

- `01-load-scd2.png`: load row counts and SCD2 most changed versions
- `02-queries-ab.png`: queries a and b
- `03-queries-cde.png`: queries c, d, and e
- `04-index.png`: index test before and after
- `05-injection.png`: SQL injection test
