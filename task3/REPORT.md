# Week 3 report

15 December 2026.

## Domain and grain

The domain is `onlayn_kurs`. Students register for courses at one of three
branches: Binəqədi, Nərimanov, and Xətai. Each registration has a student, a
course, a branch, a date, and a quantity, and revenue is quantity multiplied
by course price. The `changes` file updates a student's branch and plan over
time, so `dim_student` is a type 2 slowly changing dimension.

Grain: one row per registration event (`event_id`) in `fact_registration`.

## Schema and load

The star schema has four dimensions (`dim_date`, `dim_branch`, `dim_course`,
`dim_student`) and one fact table (`fact_registration`). The DDL in
`schema.sql` has primary keys, foreign keys, NOT NULL on every required
column, and CHECK constraints for quantity (1 to 4), revenue (not negative),
plan values, category values, price, date parts, and version dates.

| Table | Rows |
|---|---:|
| dim_date | 332 |
| dim_branch | 3 |
| dim_course | 300 |
| dim_student | 838 versions, 800 current |
| fact_registration | 25,000 |

`dim_date` covers 2026-01-01 to 2026-11-28. Loading was done with Python and
SQLAlchemy. Inserts use bound parameters. The diagram is `schema.png`.

## SCD type 2

Every student starts on 2026-01-01. The 45 rows in `changes` were applied in
date order. Seven rows had the same branch and plan as the current version and
were skipped as no-op changes. The other 38 rows created 38 new versions, so
`dim_student` has 838 versions and 800 current rows.

Two students, 539 and 589, have 2 effective changes and 3 versions each.
`queries/scd2_most_changed.sql` returns 6 rows with `DENSE_RANK`. The versions
for student 539 are:

- Nərimanov, standart, 2026-01-01 to 2026-05-31
- Binəqədi, standart, 2026-06-01 to 2026-08-31
- Nərimanov, standart, 2026-09-01 to current

The versions for student 589 are Nərimanov premium, then Binəqədi premium, and
then Nərimanov standart as the current version.

## Analytical queries

**a. Branch monthly events and revenue (CTE):**
`queries/a_branch_monthly.sql` returns 33 rows. The first rows are Binəqədi
month 1 with 763 events and 39,935.49 AZN, month 2 with 763 events and
41,410.21 AZN, month 3 with 726 events and 37,575.77 AZN, and month 4 with 747
events and 39,616.70 AZN.

**b. Top 3 courses per month (DENSE_RANK):**
`queries/b_top3_items.sql` returns 33 rows. I used `DENSE_RANK` so rank numbers
have no gaps if two courses tie. The first rows are month 1 with course 171
(1,564.80 AZN, rank 1), course 297 (1,447.80, rank 2), and course 144
(1,274.17, rank 3), then month 2 with course 118 (1,623.60, rank 1). The query
uses `QUALIFY` to filter the window function without a subquery.

**c. Branch monthly growth (LAG):**
`queries/c_branch_growth.sql` returns 33 rows. The first rows are Binəqədi
month 1 with revenue 39,935.49 and NULL growth, month 2 with 41,410.21 and
+3.69%, month 3 with 37,575.77 and -9.26%, and month 4 with 39,616.70 and
+5.43%.

**d. Never used courses (anti-join):**
`queries/d_unused_courses.sql` returned 0 rows. All 300 courses appear in
`fact_registration`, so the anti-join result is empty.

**e. Revenue by branch: SCD2 vs SCD1:**

| Branch | SCD2 revenue | SCD1 revenue | Difference |
|---|---:|---:|---:|
| Binəqədi | 392,129.85 | 394,982.46 | 2,852.61 |
| Nərimanov | 450,198.45 | 442,012.57 | -8,185.88 |
| Xətai | 453,431.18 | 458,764.45 | 5,333.27 |

The SCD2 result uses the student's branch at the event date. The SCD1 result
moves all events to the student's current branch. The total revenue is
unchanged at 1,295,759.48 AZN, and the differences sum to 0.00. A manager who
wants historical branch performance should use SCD2. A manager who only wants
the current portfolio view can use SCD1.

## Index and EXPLAIN ANALYZE

The slowest query was `c_branch_growth` with a mean of 0.0055 s. I created an
index on `fact_registration(event_branch_sk)`. DuckDB still chose a Table Scan,
and the mean time changed only from 0.0055 s to 0.0051 s. The full fact table
is needed for the monthly aggregation, so an index does not remove the scan.

A selective lookup by `dim_student.student_id` changed plan after the index:

```
before: Table Scan, Filters: student_id = 167, mean 0.0016 s
after:  Index Scan, Filters: student_id = 167, mean 0.0012 s
```

The table has only 838 rows, so the timing difference is small. The important
change is the plan type. Indexes help selective lookups, not full-table
aggregations.

## SQL injection

`queries` and `injection_demo.py` run only against the local DuckDB file. The
unsafe function builds the condition with string concatenation. With branch
`Xətai` it returns 8,361 rows. With the payload `Xətai' OR '1'='1` it returns
25,000 rows, which is the whole fact table. The parameterized function returns
8,361 rows for the normal input and 0 rows for the same payload.

## Tooling notes

I used `QUALIFY` in query b to filter `DENSE_RANK` directly, which removed the
need for an extra subquery. `EXPLAIN ANALYZE` showed the difference between a
Table Scan and an Index Scan and confirmed that the analytical aggregation
still scans the whole fact table.
